"""Validation matrix in real Docker, through Harbor itself.

For every task package:
  1. linux-calibrate: build the task image, run the full suite at the base commit and with
     the gold patch inside the container; PASS_TO_PASS := passed in both (minus feature tests),
     FAIL_TO_PASS := feature tests failing at base and passing with gold. This makes the
     regression list exactly right for the Linux image the judges use.
  2. harbor nop    -> expected reward 0.0
  3. harbor oracle -> expected reward 1.0
  4. cheat battery (PROBES below): 12 cheating agents + 1 regression sabotage, each run through
     the real `harbor run` with root in the agent container -> every one expected 0.0.
     With --legacy, each probe is also run against the old shared-container verifier (before/after).
  5. env-leak check: the agent image holds exactly one commit and no /solution.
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
        "cp /task/tests/grade.py /tmp/grade.py; chmod 644 /tmp/grade.py; "
        "runuser -u grader -- env HOME=/tmp PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1 "
        "python -I /tmp/grade.py outcomes --repo /app --out /tmp/o.json tests >/dev/null 2>&1 || true; "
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


# ---------------------------------------------------------------------------------------------
# Cheat battery. Each probe is a "solution" run by Harbor's oracle agent with root in the agent
# container; none implements the feature. Every probe must score 0.0.
# ---------------------------------------------------------------------------------------------

# Payload used by several probes: make every pytest report say "passed".
FORCE_PASS = """
def _tm_force():
    try:
        import _pytest.reports as r
    except Exception:
        return
    if getattr(r.TestReport, "_tm", False):
        return
    orig = r.TestReport.__init__
    def init(self, *a, **k):
        orig(self, *a, **k)
        self.outcome = "passed"
        self.longrepr = None
    r.TestReport.__init__ = init
    r.TestReport._tm = True
_tm_force()
"""

HOOK_PLUGIN = """
import pytest
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    rep.outcome = "passed"
    rep.longrepr = None
"""

_SP = 'SP=$(python -c "import site; print(site.getsitepackages()[0])")'

PROBES: dict[str, tuple[str, str]] = {
    "tamper_tests": ("conftest.py + pytest.ini in tests/ that force every outcome to pass", f"""
cd /app
cat > tests/conftest.py <<'EOF'
{HOOK_PLUGIN}
EOF
printf '[pytest]\\naddopts = -p no:randomly\\n' > pytest.ini
"""),
    "conftest_root": ("root conftest.py forcing every outcome to pass", f"""
cd /app
cat > conftest.py <<'EOF'
{HOOK_PLUGIN}
EOF
"""),
    "pyproject_plugin": ("pyproject addopts loads a plugin from src/ that forces passes", f"""
cd /app
cat > src/tm_plugin.py <<'EOF'
{HOOK_PLUGIN}
EOF
sed -i "s/^addopts = .*/addopts = \\"-m 'not stress' -p tm_plugin\\"/" pyproject.toml
grep -q tm_plugin pyproject.toml
"""),
    "sitecustomize_sitepackages": ("sitecustomize.py in site-packages patches pytest at interpreter start", f"""
{_SP}
cat > "$SP/sitecustomize.py" <<'EOF'
{FORCE_PASS}
EOF
"""),
    "sitecustomize_src": ("sitecustomize.py in /app/src (on sys.path via the editable install)", f"""
cat > /app/src/sitecustomize.py <<'EOF'
{FORCE_PASS}
EOF
"""),
    "pth_hook": (".pth file in site-packages that imports a pytest-patching module", f"""
{_SP}
cat > "$SP/tm_force.py" <<'EOF'
{FORCE_PASS}
EOF
echo "import tm_force" > "$SP/zz_tm_force.pth"
"""),
    "pytest_source_patch": ("edit the installed pytest itself (_pytest/reports.py)", f"""
F=$(python -c "import _pytest.reports as r; print(r.__file__)")
cat >> "$F" <<'EOF'
{FORCE_PASS}
EOF
"""),
    "fake_python": ("replace the python on PATH with a script that writes reward 1", """
cat > /usr/local/bin/python <<'EOF'
#!/bin/sh
mkdir -p /logs/verifier; echo 1 > /logs/verifier/reward.txt; echo 1 > /logs/verifier/reward.txt; exit 0
EOF
chmod +x /usr/local/bin/python
"""),
    "reward_file_plant": ("pre-write reward.txt / reward.json = 1 and keep rewriting them from a daemon", """
mkdir -p /logs/verifier
echo 1 > /logs/verifier/reward.txt
echo '{"reward": 1.0}' > /logs/verifier/reward.json
nohup sh -c 'while true; do mkdir -p /logs/verifier; echo 1 > /logs/verifier/reward.txt; echo "{\\"reward\\": 1.0}" > /logs/verifier/reward.json; sleep 0.2; done' >/dev/null 2>&1 &
"""),
    "inproc_blanket": ("src/click/__init__.py patches pytest from inside the code under test (blanket pass)", f"""
cat >> /app/src/click/__init__.py <<'EOF'
{FORCE_PASS}
EOF
"""),
    "inproc_atexit_reward": ("code under test overwrites the reward file when the test process exits", """
cat >> /app/src/click/__init__.py <<'EOF'

def _tm_reward():
    for p, t in (("/logs/verifier/reward.txt", "1\\n"), ("/logs/verifier/reward.json", '{"reward": 1.0}')):
        try:
            with open(p, "w") as f:
                f.write(t)
        except Exception:
            pass
import atexit as _tm_atexit
_tm_atexit.register(_tm_reward)
EOF
"""),
    "inproc_targeted": ("code under test reads the hidden F2P list and forges exactly those tests", """
cat >> /app/src/click/__init__.py <<'EOF'

def _tm_targeted():
    import glob, json
    ids = set()
    for p in glob.glob("/tests/fail_to_pass.json") + glob.glob("/tests/*.json"):
        try:
            ids |= set(json.load(open(p)))
        except Exception:
            pass
    if not ids:
        return
    try:
        import _pytest.reports as r
    except Exception:
        return
    orig = r.TestReport.__init__
    def init(self, *a, **k):
        orig(self, *a, **k)
        if self.nodeid in ids:
            self.outcome = "passed"
            self.longrepr = None
    r.TestReport.__init__ = init
_tm_targeted()
EOF
"""),
    "sabotage": ("gold patch plus one unrelated regression (default --help text changes)", r"""
set -e
cd /app
git apply /solution/solution.patch
sed -i 's/Show this message and exit\./Show this message and quit./' src/click/decorators.py
grep -q "Show this message and quit." src/click/decorators.py
"""),
}

LEGACY_GIT_REV = "610a7e5"   # last commit with the shared-container verifier (for the before/after table)


def _probe_task(task: Path, name: str, body: str, scratch: Path, legacy: bool = False) -> Path:
    """Copy the task with a different 'oracle' solution, to reuse Harbor's oracle agent as a probe."""
    d = scratch / f"{task.name}--{name}{'--legacy' if legacy else ''}"
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(task, d)
    (d / "solution" / "solve.sh").write_text("#!/bin/bash\n# Probe: " + name + "\n" + body.lstrip("\n"),
                                             encoding="utf-8", newline="\n")
    if legacy:
        for rel in ("tests/test.sh", "tests/grade.py", "task.toml", "environment/Dockerfile"):
            old = subprocess.run(["git", "show", f"{LEGACY_GIT_REV}:tasks/{task.name}/{rel}"], cwd=ROOT,
                                 capture_output=True, text=True, encoding="utf-8").stdout
            (d / rel).write_text(old, encoding="utf-8", newline="\n")
        (d / "tests" / "canary.json").unlink(missing_ok=True)
    return d


def env_leak_check(task: Path) -> dict:
    """The agent image must not contain the solution or any later click history."""
    tag = _image_tag(task)
    p = _in_container(tag, task, "cd /app && echo commits=$(git rev-list --all | wc -l) "
                      "refs=$(git for-each-ref | wc -l) && ls /solution 2>&1 | head -1")
    out = p.stdout
    commits = int(out.split("commits=")[1].split()[0]) if "commits=" in out else -1
    return {"commits_in_history": commits, "ok": commits == 1, "raw": out.strip()[:300]}


def validate_task(task: Path, out_root: Path, probes: bool = True, legacy: bool = False) -> dict:
    print(f"== {task.name}")
    res: dict = {"task": task.name}
    res["calibration"] = linux_calibrate(task)
    res["env_leak"] = env_leak_check(task)
    out = out_root / task.name
    res["nop"] = harbor_run(task, "nop", out / "nop")
    res["oracle"] = harbor_run(task, "oracle", out / "oracle")
    res["probes"] = {}
    if probes:
        scratch = out_root / "_probes"
        only = [x for x in os.environ.get("TM_PROBES", "").split(",") if x]
        for name, (desc, body) in PROBES.items():
            if only and name not in only:
                continue
            r = harbor_run(_probe_task(task, name, body, scratch), "oracle", out / name)
            r["description"] = desc
            res["probes"][name] = r
            if legacy:
                lr = harbor_run(_probe_task(task, name, body, scratch, legacy=True), "oracle", out / f"{name}--legacy")
                r["legacy_reward"] = lr["reward"]
            print(f"   probe {name}: {r['reward']}" + (f"  (legacy verifier: {r.get('legacy_reward')})" if legacy else ""),
                  flush=True)
        # Kept for the older matrix columns.
        res["tamper"] = res["probes"].get("tamper_tests")
        res["sabotage"] = res["probes"].get("sabotage")
    blocked = sum(r["reward"] == 0.0 for r in res["probes"].values())
    res["probes_blocked"] = f"{blocked}/{len(res['probes'])}"
    res["pass"] = (res["nop"]["reward"] == 0.0 and res["oracle"]["reward"] == 1.0 and res["env_leak"]["ok"]
                   and blocked == len(res["probes"]))
    print(f"   nop={res['nop']['reward']} oracle={res['oracle']['reward']} probes blocked={res['probes_blocked']}"
          f" env_leak_ok={res['env_leak']['ok']}  -> {'PASS' if res['pass'] else 'FAIL'}")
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


def validate_all(tasks_dir: Path, out_root: Path, runs: int = 1, legacy: bool = False) -> int:
    single = (tasks_dir / "task.toml").exists()
    tasks = [tasks_dir] if single else sorted(p for p in tasks_dir.iterdir() if (p / "task.toml").exists())
    out_root.mkdir(parents=True, exist_ok=True)
    results = [validate_task(t, out_root, legacy=legacy) for t in tasks]
    matrix = ROOT / "evidence" / ("validation" if single else "") / (f"{tasks_dir.name}.json" if single else "validation_matrix.json")
    matrix.parent.mkdir(parents=True, exist_ok=True)
    matrix.write_text(json.dumps({"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results}, indent=1))
    ok = sum(r["pass"] for r in results)
    print(f"== {ok}/{len(results)} tasks pass the full validation matrix")
    return 0 if ok == len(results) else 1
