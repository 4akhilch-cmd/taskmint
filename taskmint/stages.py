"""The task factory stages.

  ideate  -> novelty gate -> diversity selection
  spec    -> instruction.md with numbered, testable rules
  implement (reference patch, repair loop against the regression suite)
  tests   (written blind from the spec; never sees the patch)
  reconcile (spec-is-truth arbitration between tests and implementation)
  F2P / P2P classification on the host
  mutation testing on the patch lines, survivors fed back to the test writer

Every LLM proposal is checked by deterministic gates; only gates decide.
"""

from __future__ import annotations

import json
import math
import re
import textwrap
import time
from collections import Counter
from dataclasses import dataclass, field, asdict
from pathlib import Path

from . import llm, mutate
from .repo import (RepoConfig, apply_patch, diff, git, make_worktree, outcomes, read_files,
                   repo_map, reset_clean, run_tests_cmd, test_env)

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"

AXES = {
    "param-types": "parameter types & value conversion/validation (ParamType, Choice, Path, File, ranges)",
    "command-dispatch": "command/group structure, subcommand resolution and invocation flow",
    "help-output": "help pages, usage lines, formatting and text output",
    "context-state": "Context, defaults, parameter sources, environment variables, callbacks",
    "termui-testing": "prompts, confirmation, echo/style utilities and the CliRunner testing helper",
    "errors-exit": "error reporting, exceptions, exit codes and messages",
}

STD_SCOPE = "5. Implementable as a focused patch of roughly 25-150 lines in 1-3 files under src/click/, keeping every existing test passing (unless the candidate is a behaviour change, in which case list exactly which observable behaviour changes; it must not require editing existing tests)."
HARD_SCOPE = ("5. HARD task: needs a coordinated patch of roughly 140-300 non-docstring lines across 2-4 substantive "
              "modules under src/click/ (decorators.py pass-throughs and __init__.py re-exports do not count), with "
              "interacting rules where a naive single-function change fails several tests. Every existing test keeps "
              "passing (a behaviour change lists exactly which observable behaviour changes and must not require "
              "editing existing tests).")
HARD_EXTRA = ("Difficulty: these tasks are used to separate strong coding agents from weak ones. Prefer features "
              "whose correct implementation requires understanding how click's pieces interact (Context lifecycle, "
              "parameter processing order, command resolution, chained groups, help rendering, error propagation), "
              "with edge cases that a quick implementation gets wrong. Still realistic, still fully specifiable.\n")

# Hard mode also gates the reference implementation itself: a "hard" task that turns out tiny, or that is one
# change plus pass-through edits, is rejected. It needs real logic in >= 2 modules (>= 15 added code lines each;
# __init__.py re-exports never count) and >= 80 added code lines in total, or one very large change (>= 150).
# Lines alone do not make a task hard (review/HARD_R7.md); real difficulty is MEASURED by solve rates.
HARD_MIN_FILES = 2
HARD_MIN_LINES_PER_FILE = 15
HARD_MIN_MULTIFILE_LINES = 80
HARD_MIN_ADDED_LINES = 150


def _added_per_file(patch: str) -> dict[str, int]:
    per: dict[str, int] = {}
    cur = None
    for l in patch.splitlines():
        if l.startswith("+++ "):
            cur = l[6:] if l.startswith("+++ b/src/") else None
        elif cur and l.startswith("+") and l[1:].strip() and not l[1:].strip().startswith("#"):
            per[cur] = per.get(cur, 0) + 1
    return per


def complexity_gate(patch: str, st: "Settings") -> tuple[bool, str]:
    per = _added_per_file(patch)
    added = sum(per.values())
    if st.difficulty != "hard":
        return True, f"{len(per)} files, {added} added lines"
    subst = sorted(f for f, n in per.items() if n >= HARD_MIN_LINES_PER_FILE and not f.endswith("__init__.py"))
    ok = added >= HARD_MIN_ADDED_LINES or (len(subst) >= HARD_MIN_FILES and added >= HARD_MIN_MULTIFILE_LINES)
    return ok, (f"{len(per)} files ({len(subst)} substantive: {', '.join(subst) or '-'}), {added} added lines "
                f"(hard mode needs >= {HARD_MIN_FILES} modules with >= {HARD_MIN_LINES_PER_FILE} lines each and "
                f">= {HARD_MIN_MULTIFILE_LINES} in total, or >= {HARD_MIN_ADDED_LINES} lines)")


SYSTEM = ("You are an expert Python engineer and a meticulous benchmark designer. "
          "You follow output format instructions exactly.")


def prompt(name: str, cfg: RepoConfig | None = None, **kw) -> str:
    """prompts/<repo>/<name>.md when the repository has its own version, else prompts/<name>.md (click's)."""
    own = PROMPTS / cfg.name / f"{name}.md" if cfg is not None else None
    return (own if own is not None and own.exists() else PROMPTS / f"{name}.md").read_text(encoding="utf-8").format(**kw)


@dataclass
class Settings:
    gen_model: str = "gemini:gemini-3.6-flash"
    test_model: str = "gemini:gemini-3.5-flash"
    judge_model: str = "gemini:gemini-3.5-flash"
    solver_model: str = "gemini:gemini-3.5-flash"
    ideate_model: str = ""
    n_tasks: int = 5
    n_candidates: int = 12
    n_behaviour_change: int = 2
    seed: str = "s1"
    impl_rounds: int = 4
    reconcile_rounds: int = 3
    mutation_rounds: int = 2
    mutation_threshold: float = 0.8
    difficulty: str = "standard"        # "standard" | "hard"
    axes: list = field(default_factory=list)   # restrict ideation to these axis ids (empty = all)
    avoid: list = field(default_factory=list)  # titles of already-shipped tasks, never re-proposed


@dataclass
class TaskState:
    slug: str
    candidate: dict
    status: str = "pending"  # pending|ok|rejected
    reject_reason: str = ""
    instruction: str = ""
    patch: str = ""
    tests: str = ""
    f2p: list = field(default_factory=list)
    p2p_count: int = 0
    mutation: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    timings: dict = field(default_factory=dict)

    def log(self, stage: str, msg: str) -> None:
        line = f"[{time.strftime('%H:%M:%S')}] {stage}: {msg}"
        self.history.append(line)
        print(f"  [{self.slug}] {stage}: {msg}", flush=True)


# ----------------------------------------------------------------------------- ideation

def ideate(cfg: RepoConfig, base: Path, st: Settings) -> list[dict]:
    pr = profile(cfg)
    p = prompt(
        "ideate_hard" if st.difficulty == "hard" else "ideate", cfg,
        base_ref=cfg.base_ref,
        base_commit=cfg.base_commit,
        repo_map=repo_map(base, cfg),
        n_candidates=st.n_candidates,
        axes="\n".join(f"- {k}: {v}" for k, v in pr["axes"].items() if not st.axes or k in st.axes),
        n_behaviour_change=st.n_behaviour_change,
        scope_rule=pr["hard_scope"] if st.difficulty == "hard" else pr["scope"],
        extra_rules=(pr["hard_extra"] if st.difficulty == "hard" else "")
        + ("Already shipped, do not propose anything similar: " + "; ".join(st.avoid) + "\n" if st.avoid else ""),
    )
    data = llm.extract_json(llm.complete(st.ideate_model or st.gen_model, SYSTEM, p, role="ideate", temperature=0.9,
                                         json_mode=True, salt=st.seed))
    cands = data["candidates"] if isinstance(data, dict) else data
    out = []
    seen = set()
    for c in cands:
        slug = re.sub(r"[^a-z0-9-]+", "-", str(c.get("slug", "")).lower()).strip("-")[:40]
        if not slug or slug in seen:
            continue
        seen.add(slug)
        c["slug"] = slug
        out.append(c)
    return out


def _module_path(mod: str) -> str:
    """'click.termui', 'click/termui.py' or 'src/click/termui.py' -> 'src/click/termui.py'."""
    mod = mod.strip().replace("\\", "/")
    if mod.endswith(".py"):
        mod = mod[:-3]
    if mod.startswith("src/"):
        mod = mod[4:]
    return "src/" + mod.replace(".", "/") + ".py"


def _signatures(src: str) -> dict[str, set[str]]:
    """qualname -> set of parameter names, for every function/method in a module source."""
    import ast
    out: dict[str, set[str]] = {}

    def walk(node, prefix):
        for ch in getattr(node, "body", []):
            if isinstance(ch, ast.ClassDef):
                out.setdefault(prefix + ch.name, set())
                walk(ch, prefix + ch.name + ".")
            elif isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                a = ch.args
                out[prefix + ch.name] = {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs}
            elif prefix and isinstance(ch, (ast.Assign, ast.AnnAssign)):  # class attributes / enum members
                for tgt in (ch.targets if isinstance(ch, ast.Assign) else [ch.target]):
                    if isinstance(tgt, ast.Name):
                        out.setdefault(prefix + tgt.id, set())
    walk(ast.parse(src), "")
    return out


def _module_src(base: Path, ref: str, rel: str) -> str:
    return git(["show", f"{ref}:{rel}"], base, check=False)


def novelty_gate(cfg: RepoConfig, base: Path, cand: dict) -> tuple[bool, str]:
    """Static pre-filter. A candidate is rejected only when a declared API change already
    exists, in the base commit or in upstream main, at the exact place it targets:
      - new parameter P on function F  -> F already has a parameter named P
      - new symbol S (function/class/method) -> S already defined in that module
    The decisive novelty check is behavioural and runs later: the hidden feature tests
    must also fail on upstream main (see upstream_gate)."""
    changes = [c for c in cand.get("api_changes", []) if isinstance(c, dict)]
    if not changes:
        return True, "no structural API change declared (behaviour-only); left to the behavioural upstream gate"
    notes = []
    for ref, label in ((cfg.base_commit, "base"), (f"origin/{cfg.upstream_branch}", "upstream main")):
        cache: dict[str, dict] = {}
        for c in changes:
            rel = _module_path(str(c.get("module", "")))
            if rel not in cache:
                srcs = _module_src(base, ref, rel)
                cache[rel] = _signatures(srcs) if srcs.strip() else {}
            sigs = cache[rel]
            target, param, symbol = c.get("target", ""), c.get("new_param", ""), c.get("new_symbol", "")
            if param and target:
                if param in sigs.get(target, set()):
                    return False, f"{label}: {rel}:{target} already has parameter '{param}'"
                notes.append(f"{target}({param})")
            if symbol:
                if symbol in sigs:
                    return False, f"{label}: {rel} already defines '{symbol}'"
                notes.append(symbol)
    return True, "new in base and upstream: " + ", ".join(sorted(set(notes)))


def upstream_gate(cfg: RepoConfig, base: Path, work: Path, t: "TaskState") -> tuple[bool, str]:
    """Behavioural novelty: run the hidden feature tests against the newest upstream main.
    If upstream already satisfies them, the feature exists upstream -> reject."""
    from .repo import make_worktree, upstream_head
    up = upstream_head(cfg, base)
    wt = make_worktree(base, work / "wt" / f"{t.slug}-upstream", up)
    rel = _install_tests(wt, t)
    o = outcomes(wt, cfg, [rel])
    f2p = set(t.f2p)
    passed = sorted(k for k, v in o.items() if k in f2p and v == "passed")
    share = len(passed) / len(f2p) if f2p else 1.0
    t.candidate["upstream_pass_share"] = round(share, 3)
    if share >= 0.5:
        return False, f"{len(passed)}/{len(f2p)} feature tests already pass on upstream main {up[:12]}"
    return True, f"{len(passed)}/{len(f2p)} feature tests pass on upstream main {up[:12]} (feature absent upstream)"


def _tokens(s: str) -> Counter:
    return Counter(re.findall(r"[a-z]{3,}", s.lower()))


def _cos(a: Counter, b: Counter) -> float:
    num = sum(a[k] * b[k] for k in a.keys() & b.keys())
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def candidate_distance(a: dict, b: dict) -> float:
    """0..1, higher = more different. Mixes axis, mechanism, files and text."""
    d = 0.0
    d += 0.30 * (a.get("axis") != b.get("axis"))
    d += 0.20 * (a.get("mechanism", "").lower() != b.get("mechanism", "").lower())
    fa, fb = set(a.get("primary_files", [])), set(b.get("primary_files", []))
    d += 0.20 * (1 - (len(fa & fb) / len(fa | fb) if fa | fb else 0))
    ta = _tokens(a.get("summary", "") + " " + " ".join(a.get("rules", [])))
    tb = _tokens(b.get("summary", "") + " " + " ".join(b.get("rules", [])))
    d += 0.30 * (1 - _cos(ta, tb))
    return round(d, 4)


def select_diverse(cands: list[dict], n: int, n_behaviour: int) -> list[dict]:
    """Greedy max-min selection, honouring a behaviour-change quota."""
    chosen: list[dict] = []
    pool = list(cands)
    beh = [c for c in pool if c.get("kind") == "behaviour_change"]
    # seed with the behaviour-change candidates first (as many as the quota)
    for c in beh[:n_behaviour]:
        chosen.append(c)
        pool.remove(c)
    while pool and len(chosen) < n:
        best = max(pool, key=lambda c: min([candidate_distance(c, x) for x in chosen] or [1.0]))
        chosen.append(best)
        pool.remove(best)
    return chosen


# ----------------------------------------------------------------------------- spec

def write_spec(cfg: RepoConfig, base: Path, t: TaskState, st: Settings) -> None:
    files = t.candidate.get("primary_files", [])[:5]
    p = prompt("spec_hard" if st.difficulty == "hard" else "spec", cfg, base_ref=cfg.base_ref, candidate=json.dumps(t.candidate, indent=1),
               sources=read_files(base, files, max_chars=200000, focus=json.dumps(t.candidate)))
    text = llm.complete(st.gen_model, SYSTEM, p, role="spec", temperature=0.2, salt=st.seed)
    text = re.sub(r"^```(?:markdown|md)?\s*|\s*```$", "", text.strip())
    t.instruction = text.strip() + "\n"
    t.log("spec", f"{len(t.instruction.split())} words, {len(set(re.findall(r'\bR(\d+)\b', t.instruction)))} rules")


# ----------------------------------------------------------------------------- implementation

def _apply_edits(repo: Path, edits: list[dict]) -> list[str]:
    errors = []
    for e in edits:
        rel = str(e.get("file", "")).replace("\\", "/")
        if not rel.startswith("src/"):
            errors.append(f"edit to {rel!r} refused: only src/ may be edited")
            continue
        path = repo / rel
        search, replace = e.get("search", ""), e.get("replace", "")
        if not path.exists():
            if search.strip():
                errors.append(f"{rel}: file does not exist")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(replace, encoding="utf-8", newline="\n")
            continue
        body = path.read_text(encoding="utf-8")
        if e.get("symbol"):
            out, err = _symbol_edit(body, str(e["symbol"]), replace, str(e.get("mode", "replace")))
            if err:
                errors.append(f"{rel}: {err}")
            else:
                path.write_text(out, encoding="utf-8", newline="\n")
            continue
        n = body.count(search)
        if n != 1:
            # tolerate trailing-whitespace differences
            norm = lambda s: "\n".join(l.rstrip() for l in s.splitlines())
            nb, ns = norm(body), norm(search)
            if ns and nb.count(ns) == 1:
                body, search = nb + "\n", ns
            elif n == 0 and (win := _fuzzy_window(body, search)) is not None:
                search = win
            else:
                hint = _closest_hint(body, search)
                errors.append(f"{rel}: search text found {n} times (must be exactly once): {search[:200]!r}"
                              + (f"\nThe closest actual text in the file is:\n{hint}" if hint else ""))
                continue
        path.write_text(body.replace(search, replace, 1), encoding="utf-8", newline="\n")
    return errors


def _symbol_edit(body: str, symbol: str, text: str, mode: str = "replace") -> tuple[str, str]:
    """Replace (or insert after) a whole function / method / class found by name ("Group.__init__",
    "Context", "_expand_args"), located with ast so the model never has to copy long signatures verbatim.
    Decorators belong to the symbol. `text` is re-indented to the symbol's indentation."""
    import ast
    import textwrap
    try:
        tree = ast.parse(body)
    except SyntaxError as exc:
        return body, f"file does not parse: {exc}"
    node, scope = None, tree.body
    for part in symbol.split("."):
        node = next((n for n in scope if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and n.name == part), None)
        if node is None:
            names = sorted(n.name for n in scope if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))
            return body, f"symbol {symbol!r} not found (no {part!r} here; available: {', '.join(names[:60])})"
        scope = node.body
    lines = body.splitlines(keepends=True)
    start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
    end = node.end_lineno
    new = textwrap.indent(textwrap.dedent(text).strip("\n") + "\n", " " * node.col_offset)
    new = "".join(l if l.strip() else "\n" for l in new.splitlines(keepends=True))
    if mode == "insert_after":
        return "".join(lines[:end]) + "\n" + new + "".join(lines[end:]), ""
    if mode == "insert_before":
        return "".join(lines[:start]) + new + "\n" + "".join(lines[start:]), ""
    if mode != "replace":
        return body, f"unknown mode {mode!r} (replace | insert_after | insert_before)"
    return "".join(lines[:start]) + new + "".join(lines[end:]), ""


def _fuzzy_window(body: str, search: str, threshold: float = 0.93) -> str | None:
    """Find a unique block of the same number of lines that is near-identical to `search`
    (model copied the source with tiny differences). Returns the actual text, or None."""
    import difflib
    blines, slines = body.splitlines(keepends=True), search.splitlines(keepends=True)
    k = len(slines)
    if k == 0 or k > len(blines):
        return None
    target = "".join(slines).strip()
    scored = []
    first = slines[0].strip()
    for i in range(len(blines) - k + 1):
        # cheap prefilter on the first line
        if difflib.SequenceMatcher(None, blines[i].strip(), first).quick_ratio() < 0.6:
            continue
        cand = "".join(blines[i:i + k])
        r = difflib.SequenceMatcher(None, cand.strip(), target).ratio()
        if r >= threshold:
            scored.append((r, cand))
    if len(scored) == 1 or (len(scored) > 1 and sorted(scored)[-1][0] - sorted(scored)[-2][0] > 0.03):
        return max(scored)[1]
    return None


def _closest_hint(body: str, search: str) -> str:
    """The block of the file most similar to the WHOLE search text (not just its first line, which
    for `def __init__(` matches the wrong class), with line numbers."""
    import difflib
    blines, slines = body.splitlines(), search.splitlines()
    if not slines:
        return ""
    k = len(slines)
    target = "\n".join(l.strip() for l in slines)
    anchors = {l.strip() for l in slines if len(l.strip()) > 12}
    best, best_i = 0.0, -1
    for i in range(0, max(1, len(blines) - k + 1)):
        window = blines[i:i + k]
        if anchors and not any(w.strip() in anchors for w in window):
            continue
        r = difflib.SequenceMatcher(None, "\n".join(l.strip() for l in window), target).ratio()
        if r > best:
            best, best_i = r, i
    if best_i < 0 or best < 0.4:
        return ""
    lo, hi = max(0, best_i - 2), min(len(blines), best_i + k + 2)
    return "\n".join(f"{n + 1:5d}| {blines[n]}" for n in range(lo, hi))


def _compile_check(repo: Path, cfg: RepoConfig) -> str:
    import py_compile
    errs = []
    for py in (repo / cfg.src_dir).rglob("*.py"):
        try:
            py_compile.compile(str(py), doraise=True)
        except py_compile.PyCompileError as e:
            errs.append(str(e))
    return "\n".join(errs)


def implement(cfg: RepoConfig, base: Path, wt: Path, t: TaskState, st: Settings, baseline_pass: set[str],
              extra_feedback: str = "", model: str | None = None, salt_extra: str = "") -> bool:
    """Generate the reference patch; iterate until it compiles and the full regression suite passes."""
    files = t.candidate.get("primary_files", [])[:5]
    feedback = extra_feedback
    keep = False  # True: the previous round's applied edits stay, only the failed ones are redone
    for rnd in range(st.impl_rounds):
        if not keep:
            reset_clean(wt)
        keep = False
        p = prompt("implement", cfg, base_ref=cfg.base_ref, instruction=t.instruction,
                   sources=read_files(wt, files, max_chars=300000, focus=t.instruction),
                   feedback=("FEEDBACK FROM THE PREVIOUS ATTEMPT (fix these problems):\n" + feedback) if feedback else "")
        try:
            data = llm.extract_json(llm.complete(model or st.gen_model, SYSTEM, p, role="implement", temperature=0.2,
                                                 json_mode=True, salt=f"{st.seed}{salt_extra}:r{rnd}"))
        except Exception as e:  # noqa: BLE001
            feedback = f"Your previous answer was not valid JSON ({e}). Return only the JSON object."
            continue
        if data.get("patch"):  # a coding agent may answer with a whole unified diff of src/ (see llm fileq)
            from .repo import apply_patch
            bad = [ln for ln in data["patch"].splitlines() if ln.startswith(("+++ b/", "--- a/"))
                   and not ln[6:].startswith("src/")]
            try:
                if bad:
                    raise ValueError(f"the patch touches files outside src/: {bad[:3]}")
                reset_clean(wt)
                apply_patch(wt, data["patch"])
            except Exception as e:  # noqa: BLE001
                feedback = f"Your patch could not be applied: {str(e)[:1500]}"
                t.log("implement", f"round {rnd}: patch did not apply")
                continue
            edits, errs = [], []
        else:
            edits = data.get("edits", [])
            errs = _apply_edits(wt, edits)
        if errs:
            applied = len(edits) - len(errs)
            if applied > 0 and rnd < st.impl_rounds - 1:
                keep = True
                feedback = (f"{applied} of your {len(edits)} edits were applied and are ALREADY in the files shown "
                            f"below. These {len(errs)} could not be applied. Return ONLY the edits still needed to "
                            f"finish the change (do not repeat applied edits; copy search text from the files "
                            f"below):\n" + "\n".join(errs))
            else:
                feedback = "Some edits could not be applied:\n" + "\n".join(errs)
            t.log("implement", f"round {rnd}: {len(errs)} edit errors ({applied} applied"
                               f"{', kept' if keep else ''})")
            t.history.append("edit errors: " + " | ".join(errs)[:1500])
            continue
        cerr = _compile_check(wt, cfg)
        if cerr:
            feedback = "The code does not compile:\n" + cerr[:3000]
            t.log("implement", f"round {rnd}: compile error")
            continue
        import subprocess
        try:
            res = outcomes(wt, cfg, [cfg.tests_dir], timeout=600)
        except subprocess.TimeoutExpired:
            feedback = ("The full test suite did not finish within 10 minutes with your change: it hangs. Look for an "
                        "infinite loop, a recursion without a base case, or code that now waits for input (stdin, "
                        "a prompt or a pager) on paths the existing tests use.")
            t.log("implement", f"round {rnd}: test suite hung")
            continue
        broken = sorted(k for k in baseline_pass if res.get(k) != "passed")
        if broken:
            fails = "\n".join(broken[:15])
            feedback = (f"{len(broken)} existing tests now fail (they must keep passing; do not change existing "
                        f"behaviour beyond the spec):\n{fails}\n" + _failure_details(wt, cfg, broken[:5]))
            t.log("implement", f"round {rnd}: {len(broken)} regressions")
            continue
        t.patch = diff(wt, [cfg.src_dir])
        if not t.patch.strip():
            feedback = "Your edits produced no change."
            continue
        t.log("implement", f"round {rnd}: ok, patch {len(t.patch.splitlines())} lines, regression suite green")
        return True
    return False


def _failure_details(wt: Path, cfg: RepoConfig, tests: list[str], limit: int = 6000) -> str:
    from .repo import sh
    import sys
    # parametrized ids can hold regex / repr text that pytest cannot select again: select the function instead
    tests = list(dict.fromkeys(t.split("[", 1)[0] for t in tests))
    proc = sh([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "--tb=short", "--rootdir", str(wt),
               *tests], cwd=wt, env=test_env(wt, cfg), check=False, timeout=600)
    out = proc.stdout
    return out[-limit:]


# ----------------------------------------------------------------------------- tests

STYLE_SNIPPET = '''import pytest
import click
from click.testing import CliRunner


def test_choice_option(runner):
    @click.command()
    @click.option("--method", type=click.Choice(["foo", "bar", "baz"]))
    def cli(method):
        click.echo(method)

    result = runner.invoke(cli, ["--method=foo"])
    assert not result.exception
    assert result.output == "foo\\n"

    result = runner.invoke(cli, ["--method=meh"])
    assert result.exit_code == 2
    assert "Invalid value for '--method': 'meh' is not one of 'foo', 'bar', 'baz'." in result.output
'''


# Per-repository knobs. click's are the module-level constants above (its prompts are prompts/*.md);
# another repository brings its own axes, scope rules, test style and prompts (prompts/<repo>/*.md).
HUMANIZE_STYLE = """import datetime as dt

import pytest

import humanize


@pytest.mark.parametrize(
    "test_input, expected",
    [
        (100, "100"),
        (1000, "1,000"),
        (10123, "10,123"),
        ("1000000", "1,000,000"),
    ],
)
def test_intcomma(test_input, expected):
    assert humanize.intcomma(test_input) == expected


def test_naturalsize_binary():
    assert humanize.naturalsize(3000000, binary=True) == "2.9 MiB"
"""

PROFILES = {
    "humanize": {
        "axes": {
            "numbers": "number formatting: intcomma, intword, apnumber, ordinal, fractional, scientific, clamp, metric",
            "filesize": "file sizes: naturalsize, binary/GNU suffixes, precision and units",
            "time": "dates and durations: naturaltime, naturaldelta, naturaldate, precisedelta, units and rounding",
            "lists": "list joining: natural_list and similar text assembly",
            "i18n": "localisation: activate/deactivate, translated output, locale-aware separators",
            "api-validation": "argument validation, error messages, edge values (negative, zero, None, inf, NaN)",
        },
        "scope": "5. Implementable as a focused patch of roughly 25-150 lines in 1-3 files under src/humanize/, keeping every existing test passing (unless the candidate is a behaviour change, in which case list exactly which observable behaviour changes; it must not require editing existing tests).",
        "hard_scope": ("5. HARD task: needs a coordinated patch of roughly 140-300 non-docstring lines across 2-4 "
                       "substantive modules under src/humanize/ (__init__.py re-exports do not count), with interacting "
                       "rules where a naive single-function change fails several tests. Every existing test keeps "
                       "passing."),
        "hard_extra": ("Difficulty: these tasks are used to separate strong coding agents from weak ones. Prefer features "
                       "whose correct implementation requires understanding how humanize's pieces interact (rounding "
                       "and unit selection, plural and translation handling, shared helpers between number, filesize and "
                       "time formatting), with edge cases that a quick implementation gets wrong. Still realistic, still "
                       "fully specifiable.\n"),
        "style": HUMANIZE_STYLE,
    },
}


def profile(cfg: RepoConfig) -> dict:
    return PROFILES.get(cfg.name) or {"axes": AXES, "scope": STD_SCOPE, "hard_scope": HARD_SCOPE,
                                      "hard_extra": HARD_EXTRA, "style": STYLE_SNIPPET}


def test_file_rel(t: TaskState) -> str:
    return f"tests/test_feature_{t.slug.replace('-', '_')}.py"


def write_tests(cfg: RepoConfig, t: TaskState, st: Settings, feedback: str = "", rnd: int = 0) -> None:
    p = prompt("tests", cfg, base_ref=cfg.base_ref, instruction=t.instruction, style=profile(cfg)["style"],
               feedback=feedback)
    text = llm.complete(st.test_model, SYSTEM, p, role="tests", temperature=0.2, salt=f"{st.seed}:t{rnd}")
    text = re.sub(r"^```(?:python)?\s*|\s*```$", "", text.strip())
    t.tests = text.strip() + "\n"


def _install_tests(wt: Path, t: TaskState) -> str:
    rel = test_file_rel(t)
    (wt / rel).write_text(t.tests, encoding="utf-8", newline="\n")
    return rel


def classify(cfg: RepoConfig, base: Path, wt_base: Path, wt_gold: Path, t: TaskState) -> tuple[dict, dict]:
    """Run the feature test module on the base and on the gold patch."""
    rel = _install_tests(wt_base, t)
    o_base = outcomes(wt_base, cfg, [rel])
    (wt_base / rel).unlink(missing_ok=True)
    rel = _install_tests(wt_gold, t)
    o_gold = outcomes(wt_gold, cfg, [rel])
    return o_base, o_gold


def reconcile(cfg: RepoConfig, base: Path, wt_base: Path, wt_gold: Path, t: TaskState, st: Settings,
              baseline_pass: set[str]) -> bool:
    """Make tests and implementation agree, with the spec as the source of truth."""
    for rnd in range(st.reconcile_rounds + 1):
        o_base, o_gold = classify(cfg, base, wt_base, wt_gold, t)
        collected = [k for k in o_gold if not k.startswith("<collect>")]
        if not collected:
            feedback = "The test module could not be collected (syntax/import error). Return a valid module."
            t.log("tests", f"round {rnd}: collection failed")
            write_tests(cfg, t, st, feedback=feedback, rnd=rnd + 1)
            continue
        gold_fail = [k for k in collected if o_gold.get(k) != "passed"]
        base_pass = [k for k in collected if o_base.get(k) == "passed"]
        t.log("tests", f"round {rnd}: {len(collected)} tests, {len(gold_fail)} fail on gold, {len(base_pass)} pass on base")
        if not gold_fail:
            # drop tests that already pass on base (not FAIL_TO_PASS)
            if base_pass:
                t.tests = _drop_tests(t.tests, [k.split("::")[-1] for k in base_pass])
                continue
            t.f2p = sorted(collected)
            return len(t.f2p) >= 6
        if rnd == st.reconcile_rounds:
            break
        details = _failure_details(wt_gold, cfg, gold_fail[:6])
        p = prompt("arbitrate", cfg, base_ref=cfg.base_ref, instruction=t.instruction, patch=t.patch[:30000],
                   tests=t.tests, failures=details)
        verdict = llm.extract_json(llm.complete(st.gen_model, SYSTEM, p, role="arbitrate", temperature=0.1,
                                                json_mode=True, salt=f"{st.seed}:a{rnd}"))
        blames = Counter(v.get("blame") for v in verdict.get("verdicts", []))
        t.log("reconcile", f"round {rnd}: blame {dict(blames)}")
        t.history.append(json.dumps(verdict.get("verdicts", []))[:3000])
        if verdict.get("spec_additions"):
            t.instruction = t.instruction.rstrip() + "\n\n## Clarifications\n\n" + "\n".join(
                f"- {s}" for s in verdict["spec_additions"]) + "\n"
        if verdict.get("fixed_tests", "").strip():
            t.tests = re.sub(r"^```(?:python)?\s*|\s*```$", "", verdict["fixed_tests"].strip()) + "\n"
        if verdict.get("impl_feedback", "").strip():
            ok = implement(cfg, base, wt_gold, t, st, baseline_pass, extra_feedback=verdict["impl_feedback"],
                           salt_extra=f":fix{rnd}")
            if not ok:
                return False
    return False


def _drop_tests(src: str, names: list[str]) -> str:
    """Remove top-level test functions (and their decorators) by name."""
    import ast
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    kill: list[tuple[int, int]] = []
    base_names = {n.split("[")[0] for n in names}
    def consider(node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in base_names:
            start = min([d.lineno for d in node.decorator_list] + [node.lineno]) - 1
            kill.append((start, node.end_lineno))

    for node in tree.body:
        consider(node)
        if isinstance(node, ast.ClassDef):  # test methods inside Test* classes
            for ch in node.body:
                consider(ch)
    for s, e in sorted(kill, reverse=True):
        del lines[s:e]
    return "".join(lines)


# ----------------------------------------------------------------------------- mutation

def mutation_stage(cfg: RepoConfig, wt_gold: Path, t: TaskState, st: Settings) -> None:
    rel = _install_tests(wt_gold, t)
    for rnd in range(st.mutation_rounds + 1):
        results = mutate.run_mutation(wt_gold, t.patch, run_tests_cmd(wt_gold, cfg, [rel]), timeout=120,
                                       env=test_env(wt_gold, cfg))
        summary = mutate.summarize(results)
        t.mutation = summary
        t.log("mutation", f"round {rnd}: {summary['killed']}/{summary['total']} killed (score {summary['score']})")
        if summary["score"] is None or summary["score"] >= st.mutation_threshold or rnd == st.mutation_rounds:
            return
        def _src_line(s):
            try:
                return (wt_gold / s["file"]).read_text(encoding="utf-8").splitlines()[s["line"] - 1].strip()
            except Exception:  # noqa: BLE001
                return ""
        surv = "\n".join(f"- line `{_src_line(s)}` mutated by {s['description']} -> no test failed"
                         for s in summary["survivors"][:25])
        feedback = ("A previous version of these tests let the following deliberately broken implementations pass "
                    "(mutants on the implementation lines). Add tests that pin down the SPECIFIED behaviour these "
                    "mutants break; only test what the specification states.\n" + surv +
                    "\n\nPrevious tests (keep them, add new ones):\n```python\n" + t.tests + "\n```")
        old = t.tests
        write_tests(cfg, t, st, feedback=feedback, rnd=10 + rnd)
        # the new tests must still be F2P-valid; otherwise revert
        _install_tests(wt_gold, t)
        o = outcomes(wt_gold, cfg, [rel])
        collected = [k for k in o if not k.startswith("<")]
        bad = [k for k in collected if o[k] != "passed"]
        if not collected or len(bad) > len(collected) // 2:
            t.log("mutation", "strengthened tests unusable on gold; reverting")
            t.tests = old
            _install_tests(wt_gold, t)
            return
        if bad:
            # keep the useful new tests; drop only those contradicting the reference
            t.tests = _drop_tests(t.tests, [k.split("::")[-1] for k in bad])
            _install_tests(wt_gold, t)
            t.log("mutation", f"dropped {len(bad)} new tests that fail on gold")


def state_path(run_dir: Path, slug: str) -> Path:
    return run_dir / "tasks" / slug / "state.json"


def save(run_dir: Path, t: TaskState) -> None:
    p = state_path(run_dir, t.slug)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(asdict(t), indent=1), encoding="utf-8")


def load(run_dir: Path, slug: str) -> TaskState:
    return TaskState(**json.loads(state_path(run_dir, slug).read_text(encoding="utf-8")))
