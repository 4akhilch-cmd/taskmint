"""Re-run diff-scoped mutation testing on a packaged task (no model calls).

  python -m taskmint.remutate [-j N] tasks/<task> [...]

Applies the reference implementation to a fresh base worktree of the task's repository, installs its feature
tests, checks that they pass unmutated (otherwise the task is skipped: a crash would count every mutant as
killed), mutates only the lines the reference adds, and writes evidence/mutation/<task>.json plus
`mutation_score` in task.toml.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import mutate
from .repo import apply_patch, ensure_base, make_worktree, reference_patch, repo_for_task, run_tests_cmd, test_env

ROOT = Path(__file__).resolve().parent.parent


def remutate(task: Path, work: Path) -> dict | None:
    cfg = repo_for_task(task)
    base = ensure_base(cfg, work)
    wt = make_worktree(base, work / "wt" / f"{task.name}-mut", cfg.base_commit)
    patch = reference_patch(task)
    apply_patch(wt, patch)
    rels = []
    for feat in sorted((task / "tests" / "feature").glob("*.py")):
        rel = f"{cfg.tests_dir}/{feat.name}"
        (wt / rel).write_text(feat.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        rels.append(rel)
    env = test_env(wt, cfg)
    ok = subprocess.run(run_tests_cmd(wt, cfg, rels), cwd=wt, capture_output=True, text=True, env=env, timeout=600)
    if ok.returncode != 0:
        print(f"!! {task.name}: feature tests do not pass on the reference here; skipped\n{ok.stdout[-1500:]}")
        return None
    results = mutate.run_mutation(wt, patch, run_tests_cmd(wt, cfg, rels), timeout=120, env=env)
    summary = mutate.summarize(results)
    # The verifier also runs the repository's own suite (P2P), so a mutant that breaks existing behaviour gets
    # reward 0. Second score: feature tests + the existing test module of each changed source file.
    pkg = re.escape(cfg.src_dir)
    mods = sorted(set(re.findall(rf"^\+\+\+ b/{pkg}/(\w+)\.py", patch, re.M)))
    existing = [r for m in mods for r in (f"{cfg.tests_dir}/test_{m}.py", f"{cfg.tests_dir}/test_{m}")
                if (wt / r).exists()]
    res2 = mutate.run_mutation(wt, patch, run_tests_cmd(wt, cfg, [*rels, *existing]), timeout=300, env=env)
    s2 = mutate.summarize(res2)
    summary = {"feature_tests_only": summary, "with_module_regression_tests": s2 | {"extra_tests": existing},
               "score": summary["score"], "score_with_regression": s2["score"],
               "killed": summary["killed"], "total": summary["total"]}
    out = ROOT / "evidence" / "mutation" / f"{task.name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1, default=str), encoding="utf-8")
    toml = (task / "task.toml").read_text(encoding="utf-8")
    if re.search(r"mutation_score = [-0-9.]+", toml):
        toml = re.sub(r"mutation_score = [-0-9.]+", f"mutation_score = {summary['score']}", toml)
        if "mutation_score_with_regression" in toml:
            toml = re.sub(r"mutation_score_with_regression = [-0-9.]+",
                          f"mutation_score_with_regression = {s2['score']}", toml)
        else:
            toml = re.sub(r"(mutation_score = [-0-9.]+)", rf"\1\nmutation_score_with_regression = {s2['score']}", toml)
        (task / "task.toml").write_text(toml, encoding="utf-8", newline="\n")
    print(f"== {task.name}: feature tests {summary['killed']}/{summary['total']} (score {summary['score']}); "
          f"with {existing}: {s2['killed']}/{s2['total']} (score {s2['score']})", flush=True)
    return summary


if __name__ == "__main__":
    args = sys.argv[1:]
    jobs = 1
    if args[:1] == ["-j"]:
        jobs, args = int(args[1]), args[2:]
    def one(a: str) -> None:
        try:
            remutate(Path(a), ROOT / "work")
        except Exception as e:  # one task's failure must not stop the others
            print(f"!! {Path(a).name}: {type(e).__name__}: {str(e)[:300]}", flush=True)

    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(one, args))
