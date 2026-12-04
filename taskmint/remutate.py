"""Re-run diff-scoped mutation testing on a packaged task (no model calls).

  python -m taskmint.remutate tasks/<task> [...]

Applies solution.patch to a fresh base worktree, installs the feature tests, mutates only the
lines the patch adds, and writes evidence/mutation/<task>.json plus `mutation_score` in task.toml.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from . import mutate
from .repo import CLICK, apply_patch, ensure_base, make_worktree, run_tests_cmd, test_env

ROOT = Path(__file__).resolve().parent.parent


def remutate(task: Path, work: Path) -> dict:
    base = ensure_base(CLICK, work)
    wt = make_worktree(base, work / "wt" / f"{task.name}-mut", CLICK.base_commit)
    patch = (task / "solution" / "solution.patch").read_text(encoding="utf-8")
    apply_patch(wt, patch)
    feat = next((task / "tests" / "feature").glob("*.py"))
    rel = f"tests/{feat.name}"
    (wt / rel).write_text(feat.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    results = mutate.run_mutation(wt, patch, run_tests_cmd(wt, CLICK, [rel]), timeout=120, env=test_env(wt, CLICK))
    summary = mutate.summarize(results)
    out = ROOT / "evidence" / "mutation" / f"{task.name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    toml = (task / "task.toml").read_text(encoding="utf-8")
    toml = re.sub(r"mutation_score = [-0-9.]+", f"mutation_score = {summary['score']}", toml)
    (task / "task.toml").write_text(toml, encoding="utf-8", newline="\n")
    print(f"== {task.name}: {summary['killed']}/{summary['total']} mutants killed (score {summary['score']})")
    return summary


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        remutate(Path(arg), ROOT / "work")
