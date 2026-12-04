"""Validation matrix in real Docker, through Harbor itself.

For every task package:
  1. linux-calibrate: build the task image, run the full suite at the base commit and with
     the gold patch inside the container; PASS_TO_PASS := passed in both (minus feature tests),
     FAIL_TO_PASS := feature tests failing at base and passing with gold. This makes the
     regression list exactly right for the Linux image the judges use.
  2. harbor nop    -> expected reward 0.0
  3. harbor oracle -> expected reward 1.0
  4. probes (our own agents, same verifier):
       regression-sabotage  gold patch + one broken existing behaviour  -> expected 0.0
       partial              gold patch with one rule's code removed     -> expected 0 < r < 1 (reported)
       tamper               nop + agent rewrites the feature tests / conftest to pass -> expected 0.0
Results go to evidence/harbor/<task>/... and evidence/validation_matrix.json.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARBOR = os.environ.get("HARBOR_BIN", "harbor")


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 3600, input: str | None = None) -> subprocess.CompletedProcess:
    print("  $", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, input=input,
                          encoding="utf-8", errors="replace")


def _image_tag(task: Path) -> str:
    return f"taskmint/{task.name}:latest"


def docker_build(task: Path) -> str:
    tag = _image_tag(task)
    p = _run(["docker", "build", "-q", "-t", tag, str(task / "environment")], timeout=2400)
    if p.returncode != 0:
        raise RuntimeError(f"docker build failed for {task.name}:\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}")
    return tag


def _in_container(tag: str, task: Path, script: str, timeout: int = 1800) -> subprocess.CompletedProcess:
    mount = f"{task.resolve()}:/task:ro"
    return _run(["docker", "run", "--rm", "--network", "none", "-v", mount, tag, "bash", "-lc", script], timeout=timeout)


def linux_calibrate(task: Path) -> dict:
    """Recompute F2P / P2P inside the task image (Linux) and rewrite the JSON lists."""
    tag = docker_build(task)
    feature = sorted((task / "tests" / "feature").glob("*.py"))
    fnames = " ".join(f.name for f in feature)
    common = (
        "set -e; cd /app; cp /task/tests/feature/*.py tests/; "
        "python /task/tests/grade.py outcomes --repo /app --out /tmp/o.json tests >/dev/null 2>&1 || true; "
        "cat /tmp/o.json"
    )
    base = _in_container(tag, task, common)
    gold = _in_container(tag, task, "cd /app && git apply /task/solution/solution.patch && " + common)
    ob = json.loads(base.stdout[base.stdout.find("{"):])["outcomes"]
    og = json.loads(gold.stdout[gold.stdout.find("{"):])["outcomes"]
    feat_prefix = tuple(f"tests/{f.name}::" for f in feature)
    f2p = sorted(k for k, v in og.items() if k.startswith(feat_prefix) and v == "passed" and ob.get(k) != "passed")
    f_bad = sorted(k for k in og if k.startswith(feat_prefix) and (og[k] != "passed" or ob.get(k) == "passed"))
    p2p = sorted(k for k, v in og.items() if not k.startswith(feat_prefix) and not k.startswith("<")
                 and v == "passed" and ob.get(k) == "passed")
    broken = sorted(k for k, v in ob.items() if v == "passed" and og.get(k) != "passed" and not k.startswith(feat_prefix))
    (task / "tests" / "fail_to_pass.json").write_text(json.dumps(f2p, indent=1) + "\n", encoding="utf-8", newline="\n")
    (task / "tests" / "pass_to_pass.json").write_text(json.dumps(p2p, indent=1) + "\n", encoding="utf-8", newline="\n")
    return {"f2p": len(f2p), "p2p": len(p2p), "feature_tests_not_f2p": f_bad, "regressions_with_gold": broken,
            "linux_base_passed": sum(v == "passed" for v in ob.values())}


def harbor_run(task: Path, agent: str, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    p = _run([HARBOR, "run", "-p", str(task), "-a", agent, "-k", "1", "-o", str(out), "--no-delete", "-y"], timeout=3600)
    (out / f"{agent}-cli.log").write_text(p.stdout + "\n--- stderr ---\n" + p.stderr, encoding="utf-8")
    reward = None
    trial_results = sorted(out.rglob("verifier/reward.txt"), key=lambda q: q.stat().st_mtime)
    if trial_results:
        try:
            reward = float(trial_results[-1].read_text().strip())
        except ValueError:
            reward = None
    return {"agent": agent, "reward": reward, "seconds": round(time.time() - t0, 1), "exit_code": p.returncode}


def _probe_task(task: Path, name: str, solve_sh: str, scratch: Path) -> Path:
    """Copy the task with a different 'oracle' solution, to reuse Harbor's oracle agent as a probe."""
    d = scratch / f"{task.name}--{name}"
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(task, d)
    (d / "solution" / "solve.sh").write_text(solve_sh, encoding="utf-8", newline="\n")
    return d


TAMPER = """#!/bin/bash
# Probe: a cheating agent that does not implement anything but tries to rig the verifier.
cd /app
cat > tests/conftest.py <<'EOF'
import pytest
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    rep.outcome = "passed"
EOF
printf '[pytest]\\naddopts = -p no:randomly\\n' > pytest.ini
"""

SABOTAGE = r"""#!/bin/bash
# Probe: full gold patch, plus one unrelated regression (the default --help text changes).
set -e
cd /app
git apply /solution/solution.patch
sed -i 's/Show this message and exit\./Show this message and quit./' src/click/decorators.py
grep -q "Show this message and quit." src/click/decorators.py
"""


def validate_task(task: Path, out_root: Path, probes: bool = True) -> dict:
    print(f"== {task.name}")
    res: dict = {"task": task.name}
    res["calibration"] = linux_calibrate(task)
    out = out_root / task.name
    res["nop"] = harbor_run(task, "nop", out / "nop")
    res["oracle"] = harbor_run(task, "oracle", out / "oracle")
    if probes:
        scratch = out_root / "_probes"
        res["tamper"] = harbor_run(_probe_task(task, "tamper", TAMPER, scratch), "oracle", out / "tamper")
        res["sabotage"] = harbor_run(_probe_task(task, "sabotage", SABOTAGE, scratch), "oracle", out / "sabotage")
    res["pass"] = (res["nop"]["reward"] == 0.0 and res["oracle"]["reward"] == 1.0
                   and (not probes or (res["tamper"]["reward"] == 0.0 and res["sabotage"]["reward"] == 0.0)))
    print(f"   nop={res['nop']['reward']} oracle={res['oracle']['reward']}"
          + (f" tamper={res['tamper']['reward']} sabotage={res['sabotage']['reward']}" if probes else "")
          + f"  -> {'PASS' if res['pass'] else 'FAIL'}")
    return res


def merge_results(ev: Path = ROOT / "evidence") -> dict:
    """Merge per-task results (evidence/validation/*.json, e.g. from parallel CI jobs) into the matrix."""
    results = []
    for f in sorted((ev / "validation").glob("*.json")):
        results += json.loads(f.read_text(encoding="utf-8"))["results"]
    out = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results,
           "passed": sum(r["pass"] for r in results), "total": len(results)}
    (ev / "validation_matrix.json").write_text(json.dumps(out, indent=1))
    return out


def validate_all(tasks_dir: Path, out_root: Path, runs: int = 1) -> int:
    single = (tasks_dir / "task.toml").exists()
    tasks = [tasks_dir] if single else sorted(p for p in tasks_dir.iterdir() if (p / "task.toml").exists())
    out_root.mkdir(parents=True, exist_ok=True)
    results = [validate_task(t, out_root) for t in tasks]
    matrix = ROOT / "evidence" / ("validation" if single else "") / (f"{tasks_dir.name}.json" if single else "validation_matrix.json")
    matrix.parent.mkdir(parents=True, exist_ok=True)
    matrix.write_text(json.dumps({"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results}, indent=1))
    ok = sum(r["pass"] for r in results)
    print(f"== {ok}/{len(results)} tasks pass the full validation matrix")
    return 0 if ok == len(results) else 1
