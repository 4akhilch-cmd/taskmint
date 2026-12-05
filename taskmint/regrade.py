"""Re-grade every saved solver patch (blind solves + calibration runs) against the CURRENT hidden tests.

  python -m taskmint.regrade

Used after strengthening a task's tests: a solution that used to score 1.0 and now fails a new test is a wrong
implementation the old tests let through. The patches are unchanged, so their regression-suite result is taken
from the original grading (any regression = reward 0); only the feature tests are re-run.
Writes evidence/regrade.json.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from .grader import compute_reward, per_requirement
from .repo import CLICK, apply_patch, ensure_base, make_worktree, outcomes, reset_clean

ROOT = Path(__file__).resolve().parent.parent


def patches() -> list[tuple[str, str, Path]]:
    ev = ROOT / "evidence"
    found = [("blind", p.parent.name, p) for p in sorted((ev / "blind").glob("*/solver.patch"))]
    found += [(p.parent.parent.name, p.parent.name, p) for p in sorted((ev / "calibration").glob("*/*/solver.patch"))]
    return found


def main() -> None:
    base = ensure_base(CLICK, ROOT / "work")
    wt = make_worktree(base, ROOT / "work" / "wt-regrade", CLICK.base_commit)
    rows = []
    for run, task_name, pf in patches():
        task = ROOT / "tasks" / task_name
        if not task.exists():
            continue
        old = json.loads((pf.parent / "grading.json").read_text(encoding="utf-8"))
        row = {"run": run, "task": task_name, "old_reward": old.get("reward"),
               "old_f2p": f"{old.get('f2p_passed')}/{old.get('f2p_total')}"}
        reset_clean(wt)
        try:
            apply_patch(wt, pf.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            row.update(new_reward=0.0, note=f"patch did not apply: {e}"[:200])
            rows.append(row)
            continue
        f = next((task / "tests" / "feature").glob("*.py"))
        (wt / "tests" / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        o = outcomes(wt, CLICK, [f"tests/{f.name}"])
        f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        reward, passed, _ = compute_reward(f2p, [], o)
        if old.get("regressions"):
            reward = 0.0
        newly_failed = sorted(set(f2p) - set(passed))
        row.update(new_reward=reward, new_f2p=f"{len(passed)}/{len(f2p)}",
                   failed_tests=[t.split("::", 1)[1] for t in newly_failed][:20],
                   per_requirement=per_requirement(f2p, passed))
        rows.append(row)
        print(f"{run:12} {task_name:40} {row['old_reward']} -> {reward}  {row['new_f2p']}", flush=True)
    caught = [r for r in rows if r.get("old_reward") == 1.0 and (r.get("new_reward") or 0) < 1.0]
    out = {"regraded_at": time.strftime("%Y-%m-%d %H:%M:%S"), "solutions": len(rows),
           "previously_perfect": sum(r.get("old_reward") == 1.0 for r in rows),
           "previously_perfect_now_failing": len(caught), "rows": rows}
    (ROOT / "evidence" / "regrade.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} solutions re-graded; {out['previously_perfect']} were perfect, "
          f"{len(caught)} of those fail the strengthened tests")


if __name__ == "__main__":
    main()
