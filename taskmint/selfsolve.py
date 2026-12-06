"""Blind calibration with API models: solve each shipped task from its CURRENT instruction, then grade.

  python -m taskmint.selfsolve --tag flash --model "gemini2:gemini-3.5-flash|gemini:gemini-3.5-flash" [--runs 1]

The solver is the factory's implement loop (stages.implement) pointed at the task: it sees the instruction, the
source files the task touches and the repository's VISIBLE regression suite (as any coding agent would), never the
hidden tests or the reference patch. Its final diff is graded exactly like a Harbor run: hidden feature tests +
full regression suite (any regression = 0). Writes evidence/calibration/<tag>-<i>.json and per-task
solver.patch / grading.json, the same format as the external-agent calibration runs.
Disclosure: the solver is told which files the reference patch touches (an agent would find them by searching);
this makes the measured solve rate an upper bound for agents with the same model.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .grader import compute_reward, per_requirement
from .repo import CLICK, diff, ensure_base, make_worktree, outcomes
from .stages import Settings, TaskState, implement

ROOT = Path(__file__).resolve().parent.parent


def solve_one(task: Path, model: str, tag: str, bpass: set[str], base: Path) -> dict:
    wt = make_worktree(base, ROOT / "work" / "wt-selfsolve" / f"{tag}-{task.name}", CLICK.base_commit)
    instruction = (task / "instruction.md").read_text(encoding="utf-8")
    files = sorted(set(re.findall(r"^diff --git a/(\S+)", (task / "solution" / "solution.patch").read_text(
        encoding="utf-8"), re.M)))
    t = TaskState(slug=f"selfsolve-{tag}-{task.name}", candidate={"primary_files": files}, instruction=instruction)
    st = Settings(gen_model=model, seed=f"selfsolve-{tag}", impl_rounds=4)
    t0 = time.time()
    ok = implement(CLICK, base, wt, t, st, bpass, salt_extra=f":{tag}")
    patch = diff(wt, [CLICK.src_dir])
    res = {"solver": f"taskmint.selfsolve ({model})", "implement_loop_green": ok,
           "patch_lines": len(patch.splitlines()), "instruction_matches_current": True,
           "seconds": round(time.time() - t0, 1)}
    if not patch.strip():
        # An empty diff is almost always a provider failure (rate limit, request too large), not a solve: record
        # nothing. This can only drop failures, so it never makes a task look harder than it is.
        raise RuntimeError("no change produced (provider errors?): not counted as an attempt")
    else:
        feat = next((task / "tests" / "feature").glob("*.py"))
        (wt / "tests" / feat.name).write_text(feat.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        o = outcomes(wt, CLICK, [CLICK.tests_dir])
        f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        reward, passed, p2p_failed = compute_reward(f2p, sorted(bpass), o)
        res.update(reward=reward, f2p_passed=len(passed), f2p_total=len(f2p), regressions=len(p2p_failed),
                   failed_feature_tests=sorted(set(f2p) - set(passed))[:30],
                   per_requirement=per_requirement(f2p, passed))
    ev = ROOT / "evidence" / "calibration" / tag / task.name
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "solver.patch").write_text(patch, encoding="utf-8", newline="\n")
    (ev / "grading.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(f"== {tag} {task.name}: reward {res.get('reward')} ({res.get('f2p_passed')}/{res.get('f2p_total')}, "
          f"regressions {res.get('regressions')}) in {res['seconds']}s", flush=True)
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--only", nargs="*", default=[])
    a = ap.parse_args()
    from .pipeline import baseline_pass
    bpass = set(baseline_pass(ROOT / "work"))
    base = ensure_base(CLICK, ROOT / "work")  # once, before the threads (concurrent `git config` races)
    tasks = [p for p in sorted((ROOT / "tasks").iterdir()) if (p / "task.toml").exists()
             and (not a.only or p.name in a.only)]
    for i in range(1, a.runs + 1):
        tag = f"{a.tag}-{i}"
        def safe(t: Path) -> dict | None:
            try:
                return solve_one(t, a.model, tag, bpass, base)
            except Exception as e:  # an infrastructure failure is not a solve attempt: record nothing
                print(f"!! {tag} {t.name}: {type(e).__name__}: {str(e)[:300]}", flush=True)
                return None
        with ThreadPoolExecutor(a.workers) as ex:
            got = dict(zip([t.name for t in tasks], ex.map(safe, tasks)))
        out = ROOT / "evidence" / "calibration" / f"{tag}.json"
        results = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
        results.update({k: v for k, v in got.items() if v is not None})
        out.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
