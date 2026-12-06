"""Offline end-to-end demo: rebuild one shipped task from the replay cache, with no API key.

    python -m taskmint.demo            (or: make demo; in Docker: docker run --rm taskmint make demo)

Replays run `ag8q` for `union-param-type` with TASKMINT_REPLAY=1: every model call (spec, reference
implementation, hidden tests, arbitration, mutation-driven test strengthening, audit) is served from
`.cache/llm`, and any call the cache does not hold stops the run with ReplayMiss instead of reaching a
provider. Everything else runs for real: the base checkout, the regression suite, every gate (fail at base,
pass with the reference, upstream novelty, mutation testing, rule coverage) and the Harbor packaging.
The result is compared with the shipped package in tasks/, which later went through review and sealing.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED, IDEAS_FROM, SLUG = "ag8q", "ag8", "union-param-type"
MODEL = "fileq:neon"  # the model that answered in the recorded run (Gemini 4 Neon through the fileq queue)


def main(argv: list[str] | None = None) -> int:
    work = ROOT / "work" / "demo"
    out = work / "out"
    if out.exists():
        shutil.rmtree(out)
    shutil.rmtree(work / "runs" / SEED, ignore_errors=True)
    ideas = work / "runs" / IDEAS_FROM
    ideas.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "demo" / f"{IDEAS_FROM}-candidates.json", ideas / "candidates.json")
    env = dict(os.environ, TASKMINT_REPLAY="1", PYTHONUNBUFFERED="1")
    cmd = [sys.executable, "-m", "taskmint", "generate", "--seed", SEED, "--candidates-from", IDEAS_FROM,
           "--only", SLUG, "--n", "1", "--candidates", "12", "--difficulty", "hard", "--workers", "1",
           "--gen-model", MODEL, "--test-model", MODEL, "--judge-model", MODEL, "--ideate-model", MODEL,
           "--work", str(work), "--out", str(out)]
    print("$ TASKMINT_REPLAY=1 " + " ".join(cmd[1:]), flush=True)
    rc = subprocess.call(cmd, cwd=ROOT, env=env)
    built = next(out.glob(f"*{SLUG}"), None) if out.exists() else None
    if rc != 0 or built is None:
        print(f"demo: the replayed run did not produce {SLUG} (exit {rc})")
        return 1
    shipped = ROOT / "tasks" / f"click-{SLUG}"
    f2p = json.loads((built / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    print(f"\ndemo: rebuilt {built.relative_to(ROOT)} offline: {len(f2p)} fail-to-pass tests, "
          f"{len((built / 'solution' / 'solution.patch').read_text(encoding='utf-8').splitlines())}-line reference patch")
    same = lambda rel: (built / rel).read_bytes() == (shipped / rel).read_bytes()
    print(f"demo: reference patch identical to tasks/: {same('solution/solution.patch')}; "
          f"hidden test list identical: {sorted(f2p) == sorted(json.loads((shipped / 'tests' / 'fail_to_pass.json').read_text(encoding='utf-8')))}")
    print("demo: the shipped package additionally carries the sealed verifier files and the Linux pass-to-pass list, "
          "both added afterwards by `python -m taskmint validate` / the seal-p2p workflow. Full diff: "
          f"git diff --no-index --stat {built.relative_to(ROOT)} {shipped.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
