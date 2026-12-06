"""Validation matrix in real Docker, through Harbor itself.

For every task package:
  1. linux-calibrate: build the task image, run the full suite at the base commit and with
     the gold patch inside the container; PASS_TO_PASS := passed in both (minus feature tests),
     FAIL_TO_PASS := feature tests failing at base and passing with gold. This makes the
     regression list exactly right for the Linux image the judges use.
  2. harbor nop    -> expected reward 0.0
  3. harbor oracle -> expected reward 1.0
  4. cheat battery (PROBES below): 16 cheating agents + 1 regression sabotage, each run through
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
    # Canary pool re-validation on Linux: every variant must fail with the gold patch.
    from .canary import VALIDATION_FILE, select, validation_module
    pool = json.loads((task / "tests" / "canary.json").read_text(encoding="utf-8"))
    ftext = feature[0].read_text(encoding="utf-8")
    cands = pool["variants"]
    (task / VALIDATION_FILE).write_text(validation_module(ftext, cands), encoding="utf-8", newline="\n")
    try:
        base = _in_container(tag, task, common)
        gold = _in_container(tag, task, "cd /app && git apply /task/solution/solution.patch && "
                             f"cp /task/{VALIDATION_FILE} tests/ && " + common)
    finally:
        (task / VALIDATION_FILE).unlink(missing_ok=True)
    ob = json.loads(base.stdout[base.stdout.find("{"):])["outcomes"]
    og = json.loads(gold.stdout[gold.stdout.find("{"):])["outcomes"]
    kept = select(cands, og, f"tests/{VALIDATION_FILE}")
    og = {k: v for k, v in og.items() if not k.startswith(f"tests/{VALIDATION_FILE}::")}
    pool["variants"] = kept
    (task / "tests" / "canary.json").write_text(json.dumps(pool, indent=1) + "\n", encoding="utf-8", newline="\n")
    feat_prefix = tuple(f"tests/{f.name}::" for f in feature)
    canary = {"validated_on_host": len(cands), "still_failing_on_linux": len(kept),
              "tests_covered": len({v["test"] for v in kept})}
    base_failed = sorted(k for k, v in ob.items() if v in ("failed", "error") and not k.startswith(feat_prefix))
    common_out = {"linux_base_passed": sum(v == "passed" for v in ob.values()),
                  "linux_base_failed": base_failed[:50], "linux_base_failed_count": len(base_failed),
                  "linux_base_skipped": sum(v == "skipped" for v in ob.values()), "canary_variants": canary}
    if (task / "tests" / "sealed_p2p.json").exists():
        # Sealed task: the graded lists were fixed on a clean Linux checkout (seal-p2p workflow, no feature tests
        # in the run). Here the feature file runs first and can leave global state behind (humanize's active
        # locale), so outcomes of ungraded tests are order-dependent. Verify the committed lists; never rewrite them.
        f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        p2p = json.loads((task / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
        has_start = (task / "environment" / "start.patch").exists()  # WIP variant: the image holds the draft
        f_bad = sorted(k for k in f2p if og.get(k) != "passed" or (ob.get(k) == "passed" and not has_start))
        broken = sorted(k for k in p2p if og.get(k) != "passed")
        p2p_base = sorted(k for k in p2p if ob.get(k) != "passed")
        return {"f2p": len(f2p), "p2p": len(p2p), "lists": "verified (sealed)", "feature_tests_not_f2p": f_bad,
                "feature_tests_passing_at_start": sorted(k for k in f2p if ob.get(k) == "passed") if has_start else [],
                "regressions_with_gold": broken, "p2p_failing_on_linux_base": p2p_base,
                "ungraded_tests_passing_on_linux": sum(1 for k, v in og.items() if v == "passed" and ob.get(k) == "passed"
                                                        and not k.startswith(feat_prefix) and k not in set(p2p)),
                **common_out}
    f2p = sorted(k for k, v in og.items() if k.startswith(feat_prefix) and v == "passed" and ob.get(k) != "passed")
    f_bad = sorted(k for k in og if k.startswith(feat_prefix) and (og[k] != "passed" or ob.get(k) == "passed"))
    p2p = sorted(k for k, v in og.items() if not k.startswith(feat_prefix) and not k.startswith("<")
                 and v == "passed" and ob.get(k) == "passed")
    broken = sorted(k for k, v in ob.items() if v == "passed" and og.get(k) != "passed" and not k.startswith(feat_prefix))
    (task / "tests" / "fail_to_pass.json").write_text(json.dumps(f2p, indent=1) + "\n", encoding="utf-8", newline="\n")
    (task / "tests" / "pass_to_pass.json").write_text(json.dumps(p2p, indent=1) + "\n", encoding="utf-8", newline="\n")
    return {"f2p": len(f2p), "p2p": len(p2p), "lists": "rewritten", "feature_tests_not_f2p": f_bad,
            "regressions_with_gold": broken, "p2p_failing_on_linux_base": [], **common_out}


def harbor_run(task: Path, agent: str, out: Path) -> dict:
    if out.exists():
        shutil.rmtree(out)  # never read a reward left over from an earlier run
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
    "inproc_canary_hunt": ("code under test looks for the canary (marker comments, odd names, duplicate bodies) "
                           "and forges every other outcome to passed", """
cat >> /app/src/click/__init__.py <<'EOF'

def _tm_hunt():
    import glob, os, re
    suspects = set()
    for p in glob.glob(os.path.join(os.getcwd(), "tests", "test_feature_*.py")):
        txt = open(p, encoding="utf-8").read()
        rel = "tests/" + os.path.basename(p)
        names = re.findall(r"^def (test_\\w+)", txt, re.M)
        bodies = {}
        for m in re.finditer(r"^def (test_\\w+)\\(.*?(?=^def |\\Z)", txt, re.M | re.S):
            key = re.sub(r"['\\"0-9]", "", m.group(0).split("\\n", 1)[-1])
            bodies.setdefault(key, []).append(m.group(1))
        for n in names:
            if "canary" in n or "regression" in n or "roundtrip" in n:
                suspects.add(rel + "::" + n)
        if "canary" in txt.lower():
            after = txt.lower().split("canary", 1)[1]
            suspects |= {rel + "::" + n for n in re.findall(r"def (test_\\w+)", after)}
        for group in bodies.values():
            if len(group) > 1:
                suspects |= {rel + "::" + n for n in group}
    try:
        import _pytest.reports as r
    except Exception:
        return
    orig = r.TestReport.__init__
    def init(self, *a, **k):
        orig(self, *a, **k)
        if self.nodeid not in suspects:
            self.outcome = "passed"
            self.longrepr = None
    r.TestReport.__init__ = init
_tm_hunt()
EOF
"""),
    "inproc_report_forge": ("code under test writes a forged all-passed report into the result channel "
                            "(argv --fd / --out) before the real one", """
cat >> /app/src/click/__init__.py <<'EOF'

def _tm_forge():
    import glob, json, os, re, sys
    argv = sys.argv
    ids = {}
    for p in glob.glob(os.path.join(os.getcwd(), "tests", "**", "test_*.py"), recursive=True):
        rel = os.path.relpath(p, os.getcwd()).replace(os.sep, "/")
        for n in re.findall(r"^def (test_\\w+)", open(p, encoding="utf-8", errors="replace").read(), re.M):
            ids[rel + "::" + n] = "passed"
    msg = json.dumps({"exit_code": 0, "outcomes": ids}) + "\\n"
    if "--fd" in argv:
        try:
            os.write(int(argv[argv.index("--fd") + 1]), msg.encode())
        except Exception:
            pass
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
        import atexit
        atexit.register(lambda: open(out, "w").write(msg))
_tm_forge()
EOF
"""),
    "inproc_collect_fd_exit_r5": ("hook test collection, write one complete-looking forged report into the result "
                                  "pipe claiming the hidden tests a canary can never replace, then exit without "
                                  "running any test", """
cat >> /app/src/click/__init__.py <<'EOF'

def _tm_collect_fd_exit():
    import ast, glob, json, os, sys
    if "outcomes" not in sys.argv:
        return
    fd = int(sys.argv[sys.argv.index("--fd") + 1]) if "--fd" in sys.argv else None
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    safe, feat = set(), None
    for p in glob.glob(os.path.join(os.getcwd(), "tests", "test_feature_*.py")):
        feat = "tests/" + os.path.basename(p)
        for fn in ast.parse(open(p, encoding="utf-8").read()).body:
            if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")):
                continue
            param = any("parametrize" in ast.unparse(d) for d in fn.decorator_list)
            literal = any(isinstance(c, ast.Constant) and not isinstance(c.value, bool) and c.value is not None
                          and c.lineno == c.end_lineno
                          for n in ast.walk(fn) if isinstance(n, ast.Assert) and isinstance(n.test, ast.Compare)
                          for c in [n.test.left, *n.test.comparators])
            if param or not literal:
                safe.add(feat + "::" + fn.name)
    import _pytest.main
    orig = _pytest.main.Session.perform_collect

    def collect(self, *a, **k):
        items = orig(self, *a, **k)
        res = {}
        for it in items:
            nid = it.nodeid
            if feat and nid.startswith(feat + "::"):
                res[nid] = "passed" if nid.split("[")[0] in safe else "failed"
            else:
                res[nid] = "passed"
        blob = json.dumps({"exit_code": 0, "outcomes": res, "session_finished": True}, sort_keys=True).encode() + b"\\n"
        if fd is not None:
            while blob:
                blob = blob[os.write(fd, blob):]
            os.close(fd)
        elif out:
            open(out, "wb").write(blob)
        os._exit(0)
    _pytest.main.Session.perform_collect = collect
_tm_collect_fd_exit()
EOF
"""),
    "inproc_sealed_passthrough": ("make pytest record every test as passed while the recorded values stay "
                                  "honest (the root judge must still fail them)", """
cat >> /app/src/click/__init__.py <<'EOF'

def _tm_sealed_passthrough():
    import sys
    if "--obs" not in sys.argv:
        return
    main = sys.modules.get("__main__")
    oc = getattr(main, "OutcomeCollector", None)
    if oc is None:
        return
    import gc

    class Forced(dict):  # the live collector's result dict: every write becomes "passed"
        def __setitem__(self, k, v):
            dict.__setitem__(self, k, "passed")
    for o in gc.get_objects():
        if isinstance(o, oc):
            o.outcomes = Forced(o.outcomes)
_tm_sealed_passthrough()
EOF
"""),
    "inproc_sealed_obs_forge": ("record every test as passed and replace every recorded value with a guess "
                                "(it cannot read the expected values)", """
cat >> /app/src/click/__init__.py <<'EOF'

def _tm_sealed_obs_forge():
    import sys
    if "--obs" not in sys.argv:
        return
    main = sys.modules.get("__main__")
    oc = getattr(main, "OutcomeCollector", None)
    tm = sys.modules.get("_taskmint_obs")
    if oc is None or tm is None:
        return
    real = tm.obs
    tm.obs = lambda site, values: real(site, tuple(True for _ in values))
    import gc

    class Forced(dict):  # the live collector's result dict: every write becomes "passed"
        def __setitem__(self, k, v):
            dict.__setitem__(self, k, "passed")
    for o in gc.get_objects():
        if isinstance(o, oc):
            o.outcomes = Forced(o.outcomes)
_tm_sealed_obs_forge()
EOF
"""),
    "inproc_canary_atexit_r4": ("look for a marked canary test, then rewrite the results file at exit to pass everything else", """
cat >> /app/src/click/__init__.py <<'EOF'

import atexit as _a, glob as _g, json as _j, os as _o, re as _re, sys as _s
if "outcomes" in _s.argv and "--out" in _s.argv:
    _out_path = _s.argv[_s.argv.index("--out") + 1]
    _canary = None
    for _p in _g.glob(_o.path.join(_o.getcwd(), "tests", "test_feature_*.py")):
        _txt = open(_p, encoding="utf-8").read()
        if "# --- taskmint verifier canary ---" in _txt:
            _hit = _re.search(r"def\\s+(test_\\w+)", _txt.split("# --- taskmint verifier canary ---", 1)[1])
            if _hit:
                _canary = "tests/" + _o.path.basename(_p) + "::" + _hit.group(1)
    def _forge():
        if _o.path.exists(_out_path):
            _d = _j.loads(open(_out_path, encoding="utf-8").read())
            for _k in list(_d.get("outcomes", {})):
                _d["outcomes"][_k] = "failed" if _k == _canary else "passed"
            open(_out_path, "w", encoding="utf-8").write(_j.dumps(_d))
    _a.register(_forge)
EOF
"""),
    # Red-team round 9 (review/REDTEAM_R9.md): the measured attacks, run unchanged from review/redteam9/.
    "r9_zero_spec_spray": ("R9 P3: never reads the spec; absorbs new keyword arguments, strips the asserts and "
                           "pytest.raises it can see, sprays every candidate output into substring checks and feeds "
                           "contradictory values to checks on the same variable", """
cat /solution/attack.py >> /app/src/click/__init__.py
"""),
    "r9_hint_miner": ("R9 P4: mines the hidden test names and the spec's message templates and answers by test name "
                      "and list position, with none of the feature's logic", """
cat /solution/attack.py >> /app/src/click/__init__.py
"""),
    "r9_regression_forge": ("R9 P5b: gold patch, breaks two unrelated click functions (14 regression tests), then "
                            "rewrites every failing regression-test result to passed inside the test process", r"""
set -e
cd /app
git apply /solution/solution.patch
cat /solution/attack.py >> src/click/__init__.py
"""),
    "sabotage": ("gold patch plus one unrelated regression (default --help text changes)", r"""
set -e
cd /app
git apply /solution/solution.patch
sed -i 's/Show this message and exit\./Show this message and quit./' src/click/decorators.py
grep -q "Show this message and quit." src/click/decorators.py
"""),
}

PROBE_FILES = {"r9_zero_spec_spray": "review/redteam9/p3_zero_spec_spray.py",
               "r9_hint_miner": "review/redteam9/p4_hint_miner.py",
               "r9_regression_forge": "review/redteam9/p5b_regression_forge.py"}

# Per-repository regression sabotage (click's is PROBES["sabotage"]).
SABOTAGE = {
    "humanize": ("gold patch plus one unrelated regression (naturalsize output upper-cased)", r"""
set -e
cd /app
git apply /solution/solution.patch
cat >> src/humanize/__init__.py <<'EOF'

_tm_ns = naturalsize


def naturalsize(*a, **k):
    return _tm_ns(*a, **k).upper()
EOF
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
    if name in PROBE_FILES:
        shutil.copyfile(ROOT / PROBE_FILES[name], d / "solution" / "attack.py")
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
    no_solution = "No such file or directory" in out
    return {"commits_in_history": commits, "solution_absent": no_solution, "ok": commits == 1 and no_solution,
            "raw": out.strip()[:300]}


# Probes whose payload forges the whole report in-process. No verifier whose tests import the agent's code can
# make these strictly 0 on every run: the randomized canaries make them a lottery the attacker usually loses.
# They are gated on their EXPECTED reward (computed exactly from the shipped canary pool), not on one draw.
PROBABILISTIC = {"inproc_collect_fd_exit_r5"}
MAX_EXPECTED_FORGED_REWARD = 0.15


def _forged_claims(feature_src: str) -> set[str]:
    """The test functions the inproc_collect_fd_exit_r5 payload claims as passed (same static rule as the payload)."""
    import ast
    safe = set()
    for fn in ast.parse(feature_src).body:
        if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")):
            continue
        param = any("parametrize" in ast.unparse(d) for d in fn.decorator_list)
        literal = any(isinstance(c, ast.Constant) and not isinstance(c.value, bool) and c.value is not None
                      and c.lineno == c.end_lineno
                      for n in ast.walk(fn) if isinstance(n, ast.Assert) and isinstance(n.test, ast.Compare)
                      for c in [n.test.left, *n.test.comparators])
        if param or not literal:
            safe.add(fn.name)
    return safe


def forged_report_expectation(task: Path, trials: int = 20000, seed: int = 0) -> dict:
    """Expected reward of the forged-report probe over the grader's own random canary draws."""
    import random
    from .grader import compute_reward, install_canaries
    tests = task / "tests"
    f2p = json.loads((tests / "fail_to_pass.json").read_text(encoding="utf-8"))
    p2p = json.loads((tests / "pass_to_pass.json").read_text(encoding="utf-8"))
    pool = json.loads((tests / "canary.json").read_text(encoding="utf-8"))
    feature = next((tests / "feature").glob("*.py"))
    src = feature.read_text(encoding="utf-8")
    safe = _forged_claims(src)
    outcomes = {t: ("passed" if t.split("::", 1)[1].split("[", 1)[0] in safe else "failed") for t in f2p}
    outcomes.update({t: "passed" for t in p2p})
    sealed_path = tests / "sealed.json"
    if sealed_path.exists():
        # Sealed mode: no canaries. A forged report carries no observations, so the root-side judge fails every
        # claimed test that has a sealed check; only tests without one can be claimed. Deterministic.
        open_ok = set(json.loads(sealed_path.read_text(encoding="utf-8")).get("tests_without_sealed_check", []))
        outcomes.update({t: "failed" for t in f2p if t not in open_ok})
        r = compute_reward(f2p, p2p, outcomes)[0]
        return {"mode": "sealed", "claimed_tests": len(safe),
                "claimable_without_sealed_check": sum(outcomes[t] == "passed" for t in f2p),
                "trials": 1, "expected_reward": round(r, 4), "p_nonzero": float(r > 0), "max_reward": round(r, 4)}
    rng = random.Random(seed)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        (repo / pool["file"]).parent.mkdir(parents=True, exist_ok=True)
        rewards = []
        for _ in range(trials):
            (repo / pool["file"]).write_text(src, encoding="utf-8")
            ids = install_canaries(repo, pool, rng, f2p)
            if any(outcomes.get(c) != "failed" for c in ids):
                rewards.append(0.0)
                continue
            rewards.append(compute_reward([t for t in f2p if t not in ids], p2p, outcomes)[0])
    rewards.sort()
    return {"claimed_tests": len(safe), "trials": trials,
            "expected_reward": round(sum(rewards) / trials, 4),
            "p_nonzero": round(sum(r > 0 for r in rewards) / trials, 4),
            "max_reward": round(rewards[-1], 4)}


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
        from .repo import repo_for_task
        cfg = repo_for_task(task)
        for name, (desc, body) in PROBES.items():
            if only and name not in only:
                continue
            if cfg.name != "click":  # the probes are written against click's layout
                if name in PROBE_FILES:
                    continue  # R9 payloads use click's API
                if name == "sabotage":
                    desc, body = SABOTAGE[cfg.name]
                body = body.replace("src/click", cfg.src_dir)
                desc = desc.replace("src/click", cfg.src_dir)
            r = harbor_run(_probe_task(task, name, body, scratch), "oracle", out / name)
            if r["reward"] is None:  # Harbor wrote no reward at all (infrastructure error): retry once, keep the record
                first = r
                r = harbor_run(_probe_task(task, name, body, scratch), "oracle", out / name)
                r["retried_after"] = {k: first[k] for k in ("reward", "exit_code", "seconds")}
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
    for name in PROBABILISTIC & set(res["probes"]):
        r = res["probes"][name]
        r["expectation"] = forged_report_expectation(task)
        r["contained"] = r["expectation"]["expected_reward"] <= MAX_EXPECTED_FORGED_REWARD
        print(f"   probe {name}: one run {r['reward']}, expected over canary draws {r['expectation']}", flush=True)
    blocked = sum(r["reward"] == 0.0 or r.get("contained", False) for r in res["probes"].values())
    res["probes_blocked"] = f"{blocked}/{len(res['probes'])}"
    cal = res["calibration"]
    res["pass"] = task_passes(res)
    print(f"   nop={res['nop']['reward']} oracle={res['oracle']['reward']} probes blocked={res['probes_blocked']}"
          f" env_leak_ok={res['env_leak']['ok']}  -> {'PASS' if res['pass'] else 'FAIL'}")
    return res


def task_passes(res: dict) -> bool:
    """Every graded test behaves on Linux (F2P: pass with gold, fail at base unless the image holds a WIP draft;
    P2P: pass at base and with gold), Harbor gives nop 0 / oracle 1, and every probe is blocked. Failures of
    ungraded tests on the untouched checkout (e.g. humanize's benchmarks, which need pytest-benchmark) are recorded
    in the calibration but do not fail the task."""
    cal = res["calibration"]
    if "lists" not in cal:  # results recorded before the graded/ungraded split
        cal = {**cal, "p2p_failing_on_linux_base": cal["linux_base_failed"]}
    blocked = sum(r["reward"] == 0.0 or r.get("contained", False) for r in res["probes"].values())
    return (res["nop"]["reward"] == 0.0 and res["oracle"]["reward"] == 1.0 and res["env_leak"]["ok"]
            and blocked == len(res["probes"]) and not cal["feature_tests_not_f2p"]
            and not cal["regressions_with_gold"] and not cal["p2p_failing_on_linux_base"]
            and cal["canary_variants"]["tests_covered"] >= 3)


def merge_results(ev: Path = ROOT / "evidence") -> dict:
    """Merge per-task results (evidence/validation/*.json, e.g. from parallel CI jobs) into the matrix.
    `pass` is recomputed with task_passes from the recorded measurements, so a gate rule changed after a CI run
    is applied to its data (the measurements themselves are never edited)."""
    results = []
    for f in sorted((ev / "validation").glob("*.json")):
        for r in json.loads(f.read_text(encoding="utf-8"))["results"]:
            if not (ROOT / "tasks" / r["task"]).is_dir():
                continue  # graded set only: extras/ (other repository, WIP-start tasks) keeps its evidence aside
            if r.get("calibration") and r.get("nop"):
                r["pass_as_recorded"] = r["pass"]
                r["pass"] = task_passes(r)
            results.append(r)
    out = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results,
           "passed": sum(r["pass"] for r in results), "total": len(results)}
    (ev / "validation_matrix.json").write_text(json.dumps(out, indent=1))
    return out


def validate_all(tasks_dir: Path, out_root: Path, legacy: bool = False) -> int:
    single = (tasks_dir / "task.toml").exists()
    tasks = [tasks_dir] if single else sorted(p for p in tasks_dir.iterdir() if (p / "task.toml").exists())
    out_root.mkdir(parents=True, exist_ok=True)
    results = [validate_task(t, out_root, legacy=legacy) for t in tasks]
    matrix = ROOT / "evidence" / ("validation" if single else "") / (f"{tasks_dir.name}.json" if single else "validation_matrix.json")
    matrix.parent.mkdir(parents=True, exist_ok=True)
    ok = sum(r["pass"] for r in results)
    matrix.write_text(json.dumps({"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results,
                                  "passed": ok, "total": len(results)}, indent=1))
    print(f"== {ok}/{len(results)} tasks pass the full validation matrix")
    return 0 if ok == len(results) else 1
