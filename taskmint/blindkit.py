"""Blind-solve kits for external agents (e.g. Antigravity / any IDE agent).

  python -m taskmint.blindkit make  [tasks_dir] [kits_dir]   # one clean click checkout per task + TASK.md
  python -m taskmint.blindkit grade [tasks_dir] [kits_dir]   # diff each kit vs base, grade with hidden tests

The kit contains ONLY the repository at the base commit and the task's instruction.md, so the
solver never sees the reference patch or the hidden tests. Grading applies the solver's diff to
a fresh worktree and runs the exact Harbor reward rule (feature tests + full regression suite).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tarfile
import io
from pathlib import Path

from .grader import compute_reward, load_groups
from .repo import apply_patch, ensure_base, git, make_worktree, outcomes, repo_for_task, reset_clean, start_patch

ROOT = Path(__file__).resolve().parent.parent


def make(tasks_dir: Path, kits: Path) -> None:
    archives: dict[str, bytes] = {}
    kits.mkdir(parents=True, exist_ok=True)
    for t in sorted(p for p in tasks_dir.iterdir() if (p / "task.toml").exists()):
        d = kits / t.name
        if d.exists():
            print("exists, skipping", d)
            continue
        cfg = repo_for_task(t)
        if cfg.name not in archives:
            base = ensure_base(cfg, ROOT / "work")
            archives[cfg.name] = subprocess.run(["git", "archive", "--format=tar", cfg.base_commit], cwd=base,
                                                capture_output=True).stdout
        data = archives[cfg.name]
        d.mkdir()
        tarfile.open(fileobj=io.BytesIO(data)).extractall(d)
        shutil.copy(t / "instruction.md", d / "TASK.md")
        git(["init", "-q"], d)
        git(["config", "core.autocrlf", "false"], d)
        git(["add", "-A"], d)
        git(["-c", "user.email=kit@x", "-c", "user.name=kit", "commit", "-qm", "base"], d)
        if start_patch(t):  # buggy-draft variant: the colleague's WIP, uncommitted (as in the task image)
            apply_patch(d, start_patch(t))
        print("kit", d)


def grade(tasks_dir: Path, kits: Path, run: str | None = None) -> None:
    """Grade every kit; with run=<name>, write evidence/calibration/<name>.json instead of blind_solves."""
    from .pipeline import baseline_pass
    envs: dict[str, tuple] = {}
    results = {}
    for d in sorted(p for p in kits.iterdir() if (p / "TASK.md").exists()):
        task = tasks_dir / d.name
        if not task.exists():
            continue
        cfg = repo_for_task(task)
        if cfg.name not in envs:
            base = ensure_base(cfg, ROOT / "work")
            envs[cfg.name] = (make_worktree(base, ROOT / "work" / f"wt-blindgrade-{cfg.name}", cfg.base_commit),
                              sorted(baseline_pass(ROOT / "work", cfg)))
        wt, bpass = envs[cfg.name]
        patch = git(["diff", "HEAD", "--", "src"], d)
        git(["add", "-A", "-N", "src"], d)
        patch = git(["diff", "HEAD", "--", "src"], d)
        reset_clean(wt)
        res = {"patch_lines": len(patch.splitlines())}
        if not patch.strip():
            print(d.name, "no solver changes yet, skipped")
            continue
        else:
            res["instruction_matches_current"] = (d / "TASK.md").read_text(encoding="utf-8") == (
                task / "instruction.md").read_text(encoding="utf-8")
            res["graded_at_tasks_commit"] = git(["rev-parse", "--short", "HEAD"], ROOT).strip()
            try:
                apply_patch(wt, patch)
            except Exception as e:  # noqa: BLE001
                res.update(reward=0.0, note=f"patch did not apply: {e}"[:300])
                results[d.name] = res
                continue
            f = next((task / "tests" / "feature").glob("*.py"))
            (wt / "tests" / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
            o = outcomes(wt, cfg, ["tests"])
            f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text())
            reward, passed, p2p_failed = compute_reward(f2p, bpass, o, load_groups(task / "tests" / "fail_to_pass.json"))
            res.update(reward=reward, f2p_passed=len(passed), f2p_total=len(f2p), regressions=len(p2p_failed),
                       failed_feature_tests=sorted(set(f2p) - set(passed))[:30])
        results[d.name] = res
        ev = ROOT / "evidence" / ("calibration/" + run if run else "blind") / d.name
        ev.mkdir(parents=True, exist_ok=True)
        (ev / "solver.patch").write_text(patch, encoding="utf-8", newline="\n")
        (ev / "grading.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(d.name, res.get("reward"), res.get("note", ""))
    out = ROOT / "evidence" / (f"calibration/{run}.json" if run else "blind_solves.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    prev = json.loads(out.read_text()) if out.exists() else {}
    prev.update(results)
    out.write_text(json.dumps(prev, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    tasks = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "tasks"
    kits = Path(sys.argv[3]) if len(sys.argv) > 3 else ROOT / "work" / "blind-kits"
    if cmd == "make":
        make(tasks, kits)
    else:
        grade(tasks, kits, sys.argv[4] if len(sys.argv) > 4 else None)
