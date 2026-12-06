"""Model access with a content-addressed replay cache.

Every request is hashed (backend, model, system, prompt, temperature). The response
is stored under `.cache/llm/<hash>.json`. With TASKMINT_REPLAY=1 every call is served
from that cache and a call it does not hold raises ReplayMiss, so a stage re-run with the
same prompts needs no API key and no network. The prompts were edited between the shipped
runs, so the cache holds the calls as they were made, not one end-to-end replay of the final
prompts (see TECHNICAL.md, Reproducibility). With TASKMINT_REPLAY=0 (default) cached answers
are still reused, so re-running a stage is free.

Backends:
  gemini   - Google Generative Language REST API (GEMINI_API_KEY)
  openai   - any OpenAI-compatible chat endpoint (OPENAI_API_KEY, OPENAI_BASE_URL),
             e.g. DeepSeek, OpenRouter, local vLLM
No third-party SDK is needed: plain urllib keeps the install surface tiny.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = Path(os.environ.get("TASKMINT_CACHE", ROOT / ".cache" / "llm"))


def load_dotenv(path: Path = ROOT / ".env") -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_dotenv()


class ReplayMiss(RuntimeError):
    pass


@dataclass
class Usage:
    calls: int = 0
    cached: int = 0
    prompt_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    by_role: dict = field(default_factory=dict)

    def add(self, role: str, pt: int, ot: int, secs: float, cached: bool) -> None:
        self.calls += 1
        self.cached += int(cached)
        self.prompt_tokens += pt
        self.output_tokens += ot
        self.seconds += secs
        r = self.by_role.setdefault(role, {"calls": 0, "cached": 0, "prompt_tokens": 0, "output_tokens": 0})
        r["calls"] += 1
        r["cached"] += int(cached)
        r["prompt_tokens"] += pt
        r["output_tokens"] += ot


USAGE = Usage()


@dataclass
class ModelSpec:
    backend: str
    model: str

    @classmethod
    def parse(cls, s: str) -> "ModelSpec":
        backend, _, model = s.partition(":")
        if not model:
            backend, model = "gemini", backend
        return cls(backend, model)

    def __str__(self) -> str:
        return f"{self.backend}:{self.model}"


def _key(spec: ModelSpec, system: str, prompt: str, temperature: float, salt: str) -> str:
    h = hashlib.sha256()
    for part in (str(spec), system, prompt, f"{temperature:.3f}", salt):
        h.update(part.encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()[:32]


def _http_json(url: str, payload: dict, headers: dict, timeout: int = 600) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "taskmint/1.0", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _call_gemini(spec: ModelSpec, system: str, prompt: str, temperature: float, json_mode: bool) -> tuple[str, int, int]:
    n = spec.backend[len("gemini"):]  # gemini, gemini2, gemini3, ... -> GEMINI_API_KEY, GEMINI_API_KEY_2, ...
    key = (os.environ.get(f"GEMINI_API_KEY_{n}") if n
           else os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set (put it in .env)")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{spec.model}:generateContent"
    gen = {"temperature": temperature, "maxOutputTokens": 65536}
    if json_mode:
        gen["responseMimeType"] = "application/json"
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": gen,
    }
    out = _http_json(url, payload, {"x-goog-api-key": key})
    cands = out.get("candidates") or []
    if not cands:
        raise RuntimeError(f"Gemini returned no candidates: {json.dumps(out)[:500]}")
    parts = cands[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    um = out.get("usageMetadata", {})
    return text, um.get("promptTokenCount", 0), um.get("candidatesTokenCount", 0)


def _call_openai(spec: ModelSpec, system: str, prompt: str, temperature: float, json_mode: bool) -> tuple[str, int, int]:
    # Key and endpoint follow the model's backend, never whichever variable happens to be set.
    family, n = _numbered(spec.backend)
    if family in OPENAI_COMPATIBLE:
        env, base = OPENAI_COMPATIBLE[family]
        env = f"{env}_{n}" if n else env   # openrouter2 -> OPENROUTER_API_KEY_2
        key = os.environ.get(env)
    else:
        env = "OPENAI_API_KEY"
        key = os.environ.get(env)
        base = os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    if not key:
        raise RuntimeError(f"{env} is not set (needed for {spec})")
    payload = {
        "model": spec.model,
        "temperature": temperature,
        "max_tokens": int(os.environ.get("TASKMINT_MAX_TOKENS", "65536" if "pro" in spec.model else "32768")),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    if "flash" in spec.model and os.environ.get("TASKMINT_FLASH_THINKING") != "1":
        # flash is used for bulk roles; its hidden reasoning can exhaust max_tokens on big prompts
        payload["thinking"] = {"type": "disabled"}
    # Stream (SSE): long reasoning responses otherwise sit idle on the socket and get reset.
    payload["stream"] = True
    payload["stream_options"] = {"include_usage": True}
    import urllib.request
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}",
                 "User-Agent": "taskmint/1.0"}, method="POST")
    parts: list[str] = []
    finish = None
    u: dict = {}
    with urllib.request.urlopen(req, timeout=600) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            ev = json.loads(data)
            if ev.get("usage"):
                u = ev["usage"]
            for ch in ev.get("choices") or []:
                delta = ch.get("delta") or {}
                if delta.get("content"):
                    parts.append(delta["content"])
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
    text = "".join(parts)
    if not text.strip():
        raise ValueError(f"empty content (finish_reason={finish})")
    return text, u.get("prompt_tokens", 0), u.get("completion_tokens", 0)


def _call_geminicli(spec: ModelSpec, system: str, prompt: str, temperature: float, json_mode: bool) -> tuple[str, int, int]:
    """Gemini CLI in headless mode (`gemini -p`), authenticated with a Google account: zero API cost.
    Runs in an empty scratch directory in read-only `plan` mode, so the agent has nothing to act on;
    the prompt goes in on stdin. GEMINI_CLI_HOME (optional) selects a per-account config dir."""
    import shutil
    import subprocess
    import tempfile
    exe = shutil.which("gemini") or shutil.which("gemini.cmd")
    if not exe:
        raise RuntimeError("gemini CLI not found (npm install -g @google/gemini-cli)")
    full = (f"{system}\n\n{prompt}\n\nAnswer directly in this message. Do not use any tools."
            + ("\nReturn ONLY the JSON object." if json_mode else ""))
    with tempfile.TemporaryDirectory(prefix="tm-gcli-") as scratch:
        proc = subprocess.run(
            [exe, "-m", spec.model, "-o", "json", "--approval-mode", "plan", "--skip-trust", "-p", " "],
            input=full, capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=scratch, timeout=1200)
    raw = proc.stdout.strip()
    try:
        out = json.loads(raw[raw.find("{"):]) if "{" in raw else {}
    except ValueError:
        out = {}
    text = out.get("response") or ""
    if not text.strip():
        err = (out.get("error") or {}).get("message") if isinstance(out.get("error"), dict) else out.get("error")
        msg = str(err or proc.stderr.strip()[-300:] or raw[-300:])
        if "quota" in msg.lower() or "429" in msg or "rate" in msg.lower():
            raise urllib.error.URLError(f"gemini-cli quota: {msg}")
        raise ValueError(f"gemini-cli empty response (rc={proc.returncode}): {msg}")
    pt = ot = 0
    for m in ((out.get("stats") or {}).get("models") or {}).values():
        tk = m.get("tokens", {})
        pt += tk.get("prompt", 0)
        ot += tk.get("candidates", 0)
    return text, pt, ot


def _call_fileq(spec: ModelSpec, system: str, prompt: str, temperature: float, json_mode: bool) -> tuple[str, int, int]:
    """File-queue backend: `fileq:<name>` hands the call to an external agent (e.g. an IDE coding agent working
    under its own subscription) through a folder. The request is written to $TASKMINT_FILEQ/<name>/req-<id>.json;
    the agent writes resp-<id>.txt (atomically: resp-<id>.tmp, then rename). Same prompts, same parsing, same
    gates and the same replay cache as every other backend; only the transport differs."""
    import hashlib
    import time as _t
    root = Path(os.environ.get("TASKMINT_FILEQ", Path(__file__).resolve().parent.parent / "work" / "fileq")) / spec.model
    root.mkdir(parents=True, exist_ok=True)
    rid = hashlib.sha256((system + "\x00" + prompt).encode()).hexdigest()[:16]
    req, resp = root / f"req-{rid}.json", root / f"resp-{rid}.txt"
    if not resp.exists():
        tmp = root / f"req-{rid}.tmp"
        tmp.write_text(json.dumps({"id": rid, "system": system, "prompt": prompt, "json_mode": json_mode,
                                   "instructions": "Answer the prompt exactly as a model would. "
                                   + ("Return ONLY the JSON object the prompt asks for." if json_mode else "")},
                                  indent=1), encoding="utf-8")
        tmp.replace(req)
    deadline = _t.time() + float(os.environ.get("TASKMINT_FILEQ_TIMEOUT", "3600"))
    while not resp.exists():
        if _t.time() > deadline:
            raise urllib.error.URLError(f"fileq {spec.model}: no answer for {rid} within the timeout")
        _t.sleep(5)
    text = resp.read_text(encoding="utf-8")
    req.unlink(missing_ok=True)
    return text, len(prompt) // 4, len(text) // 4


def _numbered(backend: str) -> tuple[str, str]:
    """'openrouter3' -> ('openrouter', '3'); extra keys of one provider are separate backends in a chain."""
    m = re.fullmatch(r"([a-z]+?)(\d*)", backend)
    return (m.group(1), m.group(2)) if m else (backend, "")


# OpenAI-compatible providers: backend name -> (API key variable, base URL).
def _call_anthropic(spec: ModelSpec, system: str, prompt: str, temperature: float, json_mode: bool) -> tuple[str, int, int]:
    """Anthropic Messages API (ANTHROPIC_API_KEY), e.g. --gen-model anthropic:claude-sonnet-5-5."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(f"ANTHROPIC_API_KEY is not set (needed for {spec})")
    if json_mode:
        system = system + "\n\nAnswer with one JSON object only, no prose and no code fence."
    payload = {"model": spec.model, "max_tokens": int(os.environ.get("TASKMINT_MAX_TOKENS", "32000")),
               "temperature": temperature, "system": system,
               "messages": [{"role": "user", "content": prompt}]}
    r = _http_json(os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/") + "/v1/messages",
                   payload, {"x-api-key": key, "anthropic-version": "2023-06-01"})
    text = "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
    if not text.strip():
        raise ValueError(f"empty content (stop_reason={r.get('stop_reason')})")
    u = r.get("usage") or {}
    return text, u.get("input_tokens", 0), u.get("output_tokens", 0)


OPENAI_COMPATIBLE = {
    "deepseek": ("DEEPSEEK_API_KEY", "https://api.deepseek.com"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1"),
    "cerebras": ("CEREBRAS_API_KEY", "https://api.cerebras.ai/v1"),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1"),
}
BACKENDS = {"gemini": _call_gemini, "gemini2": _call_gemini, "openai": _call_openai, "geminicli": _call_geminicli, "fileq": _call_fileq, "anthropic": _call_anthropic,
            **{b: _call_openai for b in OPENAI_COMPATIBLE}}


def parse_chain(spec) -> list[ModelSpec]:
    """'gemini:x|groq:y|deepseek:z' -> failover chain, tried in order."""
    if isinstance(spec, ModelSpec):
        return [spec]
    return [ModelSpec.parse(x.strip()) for x in str(spec).split("|") if x.strip()]


FAILOVER_LOG: list[dict] = []


def complete(
    spec: ModelSpec | str,
    system: str,
    prompt: str,
    *,
    role: str = "generic",
    temperature: float = 0.2,
    json_mode: bool = False,
    salt: str = "",
    retries: int = 4,
) -> str:
    """Return model text for the request, using/filling the replay cache.

    `spec` may be a failover chain ("gemini:a|groq:b|deepseek:c"): a cached answer from any link is
    reused; otherwise each provider is tried in order (with its own retries) until one answers.
    Every switch is recorded in FAILOVER_LOG and the cache record names the model that answered.
    """
    chain = parse_chain(spec)
    if len(chain) > 1:
        for s_ in chain:  # cache hit on any link
            if (CACHE_DIR / f"{_key(s_, system, prompt, temperature, salt)}.json").exists():
                return complete(s_, system, prompt, role=role, temperature=temperature, json_mode=json_mode,
                                salt=salt, retries=retries)
        errors = []
        for i, s_ in enumerate(chain):
            try:
                # an overloaded link fails over after one try; only the last link keeps the full retry budget
                return complete(s_, system, prompt, role=role, temperature=temperature, json_mode=json_mode,
                                salt=salt, retries=retries if i + 1 == len(chain) else 1)
            except ReplayMiss:
                raise
            except Exception as e:  # noqa: BLE001 - provider down / over quota: fail over
                errors.append(f"{s_}: {str(e)[:200]}")
                if i + 1 < len(chain):
                    import sys
                    FAILOVER_LOG.append({"role": role, "from": str(s_), "to": str(chain[i + 1]), "error": str(e)[:300],
                                         "ts": time.time()})
                    print(f"   [llm failover role={role}] {s_} -> {chain[i + 1]}", file=sys.stderr, flush=True)
        raise RuntimeError(f"every provider failed for role={role}: " + " || ".join(errors))
    spec = chain[0]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    k = _key(spec, system, prompt, temperature, salt)
    cpath = CACHE_DIR / f"{k}.json"
    if cpath.exists():
        rec = json.loads(cpath.read_text(encoding="utf-8"))
        USAGE.add(role, rec.get("prompt_tokens", 0), rec.get("output_tokens", 0), 0.0, True)
        return rec["text"]
    if os.environ.get("TASKMINT_REPLAY") == "1":
        raise ReplayMiss(f"replay cache miss for role={role} key={k}")
    fn = BACKENDS.get(spec.backend) or BACKENDS[_numbered(spec.backend)[0]]
    last: Exception | None = None
    for attempt in range(retries):
        t0 = time.time()
        try:
            text, pt, ot = fn(spec, system, prompt, temperature, json_mode)
            if json_mode:
                extract_json(text)  # validate before caching
            secs = time.time() - t0
            cpath.write_text(
                json.dumps({"model": str(spec), "role": role, "text": text, "prompt_tokens": pt,
                            "output_tokens": ot, "seconds": round(secs, 2), "ts": time.time()}, indent=1),
                encoding="utf-8",
            )
            USAGE.add(role, pt, ot, secs, False)
            return text
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:400]
            last = RuntimeError(f"HTTP {e.code}: {body}")
            wait = 20 * (attempt + 1) if e.code in (429, 500, 502, 503, 504) else 0
            import sys
            print(f"   [llm http {e.code} role={role}] {body[:200]}", file=sys.stderr, flush=True)
            if not wait:
                break
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, ValueError, OSError, ConnectionError) as e:  # incl. resets
            last = e
            import sys
            print(f"   [llm retry {attempt+1}/{retries} role={role} {spec}] {type(e).__name__}: {str(e)[:200]}", file=sys.stderr, flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"LLM call failed for role={role}: {last}")


def extract_json(text: str):
    """Parse JSON from a model answer, tolerating ```json fences and surrounding prose."""
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        start = min([i for i in (t.find("{"), t.find("[")) if i >= 0], default=-1)
        if start < 0:
            raise ValueError("no JSON found in model output")
        end = max(t.rfind("}"), t.rfind("]"))
        return json.loads(t[start : end + 1])
