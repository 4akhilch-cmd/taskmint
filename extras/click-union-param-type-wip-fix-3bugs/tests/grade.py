"""Per-test outcome collection + the hackathon reward rule.

This file is used in two places:
  * by the factory on the host, to classify FAIL_TO_PASS / PASS_TO_PASS tests;
  * copied verbatim into every task package as tests/grade.py, where Harbor's
    verifier runs it inside the container and it writes /logs/verifier/reward.txt.

It depends only on pytest and the standard library.

Reward rule (the participant guide's, plus a partial-credit floor):
  * any PASS_TO_PASS (regression) test not passing      -> 0.0
  * fewer than half of the graded feature tests passing -> 0.0 (PARTIAL_CREDIT_FLOOR)
  * otherwise                                            -> share of passing graded feature tests
  (in legacy canary mode, a canary reported as anything but failed -> 0.0)
A test counts as passing only if collected and its setup, call and teardown all
passed. Missing / uncollectable tests count as failing.
"""

from __future__ import annotations

import argparse
import base64
import builtins
import enum
import json
import os
import re
import shutil
import sys
from pathlib import Path


SAFE_BUILTINS = {n: getattr(builtins, n) for n in ("len", "sorted", "set", "list", "tuple", "dict", "str", "int", "float", "bool", "any",
                           "all", "min", "max", "abs", "repr", "frozenset", "reversed", "sum", "range", "enumerate",
                           "zip")}


# ---------------------------------------------------------------- plain-data encoding (both sides of the pipe)

def encode(v):
    """Plain JSON form of an observed value; raises TypeError for anything else (that site is not sealable)."""
    if isinstance(v, enum.Enum):
        # by member name, value kept for int comparisons: a task that adds a member in the middle of an IntEnum
        # renumbers the members after it, and `source == ParameterSource.DEFAULT` must still hold
        return {"__e": f"{type(v).__name__}.{v.name}", "v": encode(v.value)}
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, bytes):
        return {"__b": base64.b64encode(v).decode()}
    if isinstance(v, tuple):
        return {"__t": [encode(x) for x in v]}
    if isinstance(v, list):
        return [encode(x) for x in v]
    if isinstance(v, (set, frozenset)):
        return {"__s": sorted((encode(x) for x in v), key=repr)}
    if isinstance(v, dict) or (hasattr(v, "items") and hasattr(v, "keys") and hasattr(v, "__getitem__")):
        return {"__d": [[encode(k), encode(x)] for k, x in v.items()]}  # dicts and mappings (os.environ)
    raise TypeError(f"not plain data: {type(v).__name__}")


def encode_obs(v):
    """encode(), but any other object becomes an opaque marker: equal to nothing, not None (`x is not None`)."""
    try:
        return encode(v)
    except TypeError:
        return {"__o": type(v).__name__}


class EnumMember:
    """Root-side stand-in for an enum member: equal to the same member (by class and name), or to its value."""

    def __init__(self, name: str, value) -> None:
        self.name, self.value = name, value

    def __eq__(self, other):
        if isinstance(other, EnumMember):
            return self.name == other.name
        return not isinstance(other, bool) and self.value == other

    def __hash__(self):
        return hash(self.name)

    def _v(self, other):
        return other.value if isinstance(other, EnumMember) else other

    def __lt__(self, o): return self.value < self._v(o)
    def __le__(self, o): return self.value <= self._v(o)
    def __gt__(self, o): return self.value > self._v(o)
    def __ge__(self, o): return self.value >= self._v(o)

    def __repr__(self) -> str:
        return f"<{self.name}>"


class Opaque:
    """Root-side stand-in for an object that is not plain data. Equal only to itself."""

    def __init__(self, name: str) -> None:
        self.name = name

    def __repr__(self) -> str:
        return f"<{self.name}>"


def _reject_constant(name: str):
    raise ValueError(f"{name} is not allowed in a report")  # NaN/Infinity would satisfy any != / < / > check


def decode(v, finite: bool = True):
    """finite=False only for root-held data (parametrize arguments from sealed.json): an observation from the
    test process may not carry NaN/inf (NaN satisfies every `!=`), but `parametrize('x', [nan, inf])` is legitimate."""
    if isinstance(v, list):
        return [decode(x, finite) for x in v]
    if isinstance(v, dict):
        if "__b" in v:
            return base64.b64decode(v["__b"])
        if "__t" in v:
            return tuple(decode(x, finite) for x in v["__t"])
        if "__s" in v:
            return {_hashable(decode(x, finite)) for x in v["__s"]}
        if "__d" in v:
            return {_hashable(decode(k, finite)): decode(x, finite) for k, x in v["__d"]}
        if "__o" in v:
            return Opaque(str(v["__o"]))
        if "__e" in v:
            return EnumMember(str(v["__e"]), decode(v.get("v"), finite))
        raise ValueError("untagged mapping in an observation")
    if finite and isinstance(v, float) and (v != v or v in (float("inf"), float("-inf"))):
        raise ValueError("non-finite float in an observation")
    return v


def _hashable(x):
    return tuple(_hashable(i) for i in x) if isinstance(x, list) else x


MAX_RAISED_MSG = 4096  # longer messages are not matched (a spray of candidates; and bounds regex time in the root)
MAX_MRO = 16


def _builtin_exc(name):
    import builtins
    c = getattr(builtins, name, None)
    return c if isinstance(c, type) and issubclass(c, BaseException) else None


def _raised(v, names: tuple, pattern) -> bool:
    """Sealed `pytest.raises(E, match=M)`: v is [exception class names (MRO), str(exception)] or None.

    The MRO must be one inheritance chain: `class X(ValueError, TypeError, KeyError)` would otherwise satisfy any
    expected built-in exception type."""
    if not (isinstance(v, list) and len(v) == 2 and isinstance(v[0], list) and isinstance(v[1], str)
            and len(v[0]) <= MAX_MRO and len(v[1]) <= MAX_RAISED_MSG and all(isinstance(n, str) for n in v[0])):
        return False
    bases = [c for c in map(_builtin_exc, v[0]) if c is not None]
    if any(not (issubclass(a, b) or issubclass(b, a)) for a in bases for b in bases):
        return False
    return any(n in v[0] for n in names) and (pattern is None or re.search(pattern, v[1]) is not None)


def evaluate(expr: str, values: list, params: dict | None = None) -> bool:
    """`params`: the test's parametrize arguments (root-held, from sealed.json), as `__p['name']`."""
    try:
        return bool(eval(compile(expr, "<sealed>", "eval"), {"__builtins__": SAFE_BUILTINS},  # noqa: S307
                         {"__v": [decode(v) for v in values], "__raised": _raised,
                          "__p": {k: decode(v, finite=False) for k, v in (params or {}).items()}}))
    except Exception:  # noqa: BLE001 - an expectation that cannot even be evaluated is not met
        return False


# A pytest temporary directory inside a value (`.../pytest-of-user/pytest-3/test_x0/conf.json`): its length
# depends on the machine, not on the code under test.
_TMP_PATH = re.compile(r"""[^\s'"]*pytest-of-[^\s'"]*""")


def _norm(x):
    if isinstance(x, str):
        return _TMP_PATH.sub("<tmp>", x)
    if isinstance(x, list):
        return [_norm(i) for i in x]
    if isinstance(x, dict):
        return {k: _norm(i) for k, i in x.items()}
    return x


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, list):
        for i in x:
            yield from _strings(i)
    elif isinstance(x, dict):
        for i in x.values():
            yield from _strings(i)


def size(enc) -> list[int]:
    """[length, newlines] of an encoded observed value: characters of its JSON text (unescaped Unicode) and real
    line breaks in its strings, with pytest temporary paths shortened to `<tmp>`."""
    n = _norm(enc)
    return [len(json.dumps(n, ensure_ascii=False)), sum(s.count("\n") for s in _strings(n))]


def size_ok(got: list[int], ref: list[int]) -> bool:
    """An observed value may not be far bigger than the reference's at the same point: a value that merely
    CONTAINS the expected text (a spray of every candidate output) does not pass a `'x' in output` check. Twice
    the reference plus slack: an honest implementation may say more (a longer docstring) than the reference."""
    return got[0] <= 2 * ref[0] + 100 and got[1] <= 2 * ref[1] + 5


def judge(outcomes: dict[str, str], obs: dict[str, list], sealed: dict) -> dict[str, str]:
    """Final outcome of sealed tests: pytest passed AND every sealed check holds AND the sequence of sealed
    sites the test hit equals the reference run's (a forger cannot skip checks) AND no observed value is much
    bigger than the reference's. Evaluated in the root process, which alone can read sealed.json."""
    sites = {int(k): v for k, v in sealed["sites"].items()}
    sizes = sealed.get("sizes", {})
    params = sealed.get("params", {})
    out = dict(outcomes)
    for nid, got in obs.items():
        # a test that hit sealed checks but has no reference sequence (e.g. a regression test that did not pass
        # when the regression tests were sealed) cannot be judged: it does not pass on its report alone
        if got and nid not in sealed["sequences"] and out.get(nid) == "passed":
            out[nid] = "failed"
    for nid, seq in sealed["sequences"].items():
        if out.get(nid) != "passed":
            continue
        got = obs.get(nid, [])
        ref = sizes.get(nid)
        prm = params.get(nid)
        if [g[0] for g in got] != seq or not all(g[0] in sites and evaluate(sites[g[0]], g[1], prm) for g in got) \
                or (ref is not None and not all(r is None or (len(g[1]) == len(r) and all(
                    size_ok(size(v), rv) for v, rv in zip(g[1], r))) for g, r in zip(got, ref))):
            out[nid] = "failed"
    return out


def with_regression_checks(sealed: dict, path: Path) -> dict:
    """Add the sealed regression tests (tests/sealed_p2p.json, site ids >= 100000) to a task's sealed checks."""
    if path.exists():
        extra = json.loads(path.read_text())
        for k in ("sites", "sequences", "sizes", "params"):
            sealed[k] = {**extra.get(k, {}), **sealed.get(k, {})}
    return sealed


def unmask(d: dict, names: dict[str, str], file: str | None = None) -> dict:
    """Sealed test files use opaque function names (test_c001...): map node ids back to the real ones. A report
    entry under a real name in the sealed file (which the test process never ran) is dropped."""
    if not names:
        return d
    out = {}
    for k, v in d.items():
        path, sep, rest = k.partition("::")
        rest = names.get(rest, rest) if "[" in rest else rest  # opaque case id of a stripped parametrize
        fn, br, params = rest.partition("[")
        if sep and fn.split("::")[-1] in names:
            fn = "::".join([*fn.split("::")[:-1], names[fn.split("::")[-1]]])
        elif file and path == file:
            continue
        out[f"{path}{sep}{fn}{br}{params}" if sep else k] = v
    return out


class _Obs:
    """The `_taskmint_obs` module seen by sealed tests: records observed values per running test."""

    def __init__(self) -> None:
        self.current = ""
        self.data: dict[str, list] = {}

    def obs(self, site: int, values: tuple) -> None:
        try:
            enc = [encode_obs(v) for v in values]
        except Exception as e:  # noqa: BLE001 - a value that cannot even be read fails its check
            enc = [{"__err": str(e)}]
        self.data.setdefault(self.current, []).append([site, enc])

    def raises(self, site: int) -> "_Raises":
        return _Raises(self, site)


class _Raises:
    """Sealed `with pytest.raises(E, match=M):` - records which exception the block raised (or that it raised
    none); the expected type and message pattern are only in sealed.json and are checked by the root."""

    def __init__(self, rec: _Obs, site: int) -> None:
        self.rec, self.site, self.value, self.type = rec, site, None, None

    def __enter__(self) -> "_Raises":
        return self

    def __exit__(self, et, ev, tb) -> bool:
        mod = str(getattr(et, "__module__", "")) if et is not None else ""
        if mod in ("_pytest", "pytest") or mod.startswith(("_pytest.", "pytest.")):
            return False  # pytest's own control flow (fail/skip) is not the code under test raising
        rec = None
        if ev is not None:
            self.value, self.type = ev, et
            try:
                msg = str(ev)
            except Exception:  # noqa: BLE001
                msg = "<unprintable>"
            rec = [[c.__name__ for c in et.__mro__], msg]
        self.rec.obs(self.site, (rec,))
        return True


class OutcomeCollector:
    def __init__(self, obs: "_Obs | None" = None) -> None:
        self.outcomes: dict[str, str] = {}
        self.obs = obs

    def pytest_runtest_setup(self, item) -> None:  # pytest hook
        if self.obs is not None:
            self.obs.current = item.nodeid

    def pytest_runtest_logreport(self, report) -> None:  # pytest hook
        prev = self.outcomes.get(report.nodeid)
        if report.failed:
            self.outcomes[report.nodeid] = "failed"
        elif report.skipped:
            if prev != "failed":
                self.outcomes[report.nodeid] = "skipped"
        elif report.when == "call" and prev is None:
            self.outcomes[report.nodeid] = "passed"

    def pytest_collectreport(self, report) -> None:  # pytest hook
        if report.failed:
            self.outcomes[f"<collect>::{report.nodeid}"] = "error"


# Partial credit is for near-misses, not guesses: a run that passes fewer than half of the graded hidden tests
# scores 0. In legacy (canary) mode, claiming a few random tests as passed would otherwise dodge the k canaries
# often enough to earn an expected ~0.1; with the floor the best measured canary attack expects <= 0.08
# (evidence/canary_resistance.json). In sealed mode there are no canaries; the floor still stops a forger
# from scoring on the few tests that have no sealed check.
PARTIAL_CREDIT_FLOOR = 0.5


def compute_reward(f2p: list[str], p2p: list[str], outcomes: dict[str, str],
                   groups: dict[str, list[str]] | None = None):
    """groups (tests/f2p_groups.json, compound tasks): every part must clear the floor on its own, so solving one
    half of a two-feature task scores 0 however many tests that half has (review/REDTEAM_R11.md, V2)."""
    p2p_failed = [t for t in p2p if outcomes.get(t) != "passed"]
    f2p_passed = [t for t in f2p if outcomes.get(t) == "passed"]
    ok = set(f2p_passed)
    every = list((groups or {}).values()) + list(requirement_groups(f2p).values())
    part_low = any(len(ok & set(g)) < PARTIAL_CREDIT_FLOOR * len(set(g) & set(f2p))
                   for g in every if set(g) & set(f2p))
    if p2p_failed:
        reward = 0.0
    elif not f2p:
        reward = 1.0
    elif len(f2p_passed) < PARTIAL_CREDIT_FLOOR * len(f2p) or part_low:
        reward = 0.0
    else:
        reward = len(f2p_passed) / len(f2p)
    return round(reward, 4), f2p_passed, p2p_failed


def requirement_groups(f2p: list[str]) -> dict[str, list[str]]:
    """Hidden tests by spec rule (`<file>::test_r3_...` -> "<file> R3"). Partial credit needs half of every rule's
    tests, not just half of all tests: otherwise a task whose list is dominated by parametrized error cases is
    half-solved by raising the documented error everywhere (review/REDTEAM_R12.md, H1 + weighting)."""
    import re
    out: dict[str, list[str]] = {}
    for t in f2p:
        m = re.search(r"^(.*?)::test_r(\d+)_", t)
        if m:
            out.setdefault(f"{m.group(1)} R{m.group(2)}", []).append(t)
    return out


def load_groups(f2p_path: str | Path) -> dict[str, list[str]] | None:
    g = Path(f2p_path).with_name("f2p_groups.json")
    return json.loads(g.read_text()) if g.exists() else None


def run_pytest(repo: str, targets: list[str], extra: list[str] | None = None,
               obs: "_Obs | None" = None) -> tuple[int, dict[str, str]]:
    import pytest
    import types

    os.chdir(repo)
    if obs is not None:  # sealed tests `import _taskmint_obs as _tm` and call _tm.obs(site, values)
        mod = types.ModuleType("_taskmint_obs")
        mod.obs = obs.obs
        mod.raises = obs.raises
        sys.modules["_taskmint_obs"] = mod
    collector = OutcomeCollector(obs)
    args = ["-q", "-p", "no:cacheprovider", "--continue-on-collection-errors", "--rootdir", repo,
            *(extra or []), *targets]
    code = pytest.main(args, plugins=[collector])
    return int(code), collector.outcomes


def install_canaries(repo: Path, pool: dict, rng, f2p: list[str] | None = None) -> list[str]:
    """Swap k randomly chosen hidden feature tests for their canary variants; return their node ids.

    A canary variant is a real hidden test, same name, same place in the file, with ONE expected
    value changed so that it fails against the reference solution (checked when the task is
    built, on Windows and again on Linux in CI). Nothing marks it: code under test sees the usual
    feature test file. Which tests are swapped, and which variant is used, is drawn from
    os.urandom on every run, so there is no fixed name, position or text to look for. Telling a
    canary from the real test requires knowing the correct behaviour, i.e. implementing the feature.
    When a swapped function is parametrized, every matching node id from f2p (`file::name[...]`)
    is returned so all of its cases act as canaries and are excluded from scoring.
    """
    path = repo / pool["file"]
    text = path.read_text(encoding="utf-8")
    by_test: dict[str, list[dict]] = {}
    for v in pool["variants"]:
        if text.count(v["old"]) == 1:
            by_test.setdefault(v["test"], []).append(v)
    chosen = rng.sample(sorted(by_test), min(int(pool.get("k", 3)), len(by_test)))
    for t in chosen:
        v = rng.choice(by_test[t])
        text = text.replace(v["old"], v["new"], 1)
    path.write_text(text, encoding="utf-8")
    os.chmod(path, 0o644)
    ids: list[str] = []
    for t in chosen:
        prefix = f"{pool['file']}::{t}"
        matched = [nid for nid in (f2p or ()) if nid == prefix or nid.startswith(prefix + "[")]
        ids.extend(matched or [prefix])
    return ids


def _read_messages(fd: int, limit: int = 64 << 20) -> list[bytes]:
    """Drain the test process's report pipe to EOF and return every newline-terminated message.

    The honest test process writes exactly ONE message, after pytest has finished. Anything else
    (an early forged report followed by the real one, or extra writes) is evidence of tampering.
    """
    buf = bytearray()
    while True:
        chunk = os.read(fd, 1 << 16)
        if not chunk:
            break
        if len(buf) < limit:
            buf += chunk
    return [m for m in bytes(buf).split(b"\n") if m.strip()]


def verify(repo: str, f2p_path: str, p2p_path: str, canary_path: str, out_dir: str, user: str,
           sealed_path: str | None = None) -> float:
    """Hardened grading for the separate verifier container (run as root).

    * pytest runs in a child process as an unprivileged user that can read neither the hidden
      test lists (/tests is 0700) nor the reward directory.
    * The child reports outcomes over a pipe the root parent created. The parent reads to EOF and
      accepts exactly one complete message; none, two, or a run without session_finished scores 0.
    * Sealed mode (tests/sealed.json present, the default for shipped tasks): the hidden feature tests the
      child runs contain no expected values. Every assert with a literal was rewritten to record the observed
      values; the root parent evaluates the expectations itself (judge). Forging a pass means producing the
      right observed value without seeing the expectation, i.e. implementing the behaviour.
    * Legacy mode: k hidden feature tests are secretly replaced by canary variants that must FAIL. A run that
      forges outcomes ("everything passed") reports them as passed and scores 0.
    """
    import pwd
    import random
    import subprocess
    import tempfile
    import threading

    f2p = json.loads(Path(f2p_path).read_text())
    p2p = json.loads(Path(p2p_path).read_text())
    pool = json.loads(Path(canary_path).read_text())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    note = ""
    sealed = json.loads(Path(sealed_path).read_text()) if sealed_path and Path(sealed_path).exists() else None
    if sealed is not None:
        sealed = with_regression_checks(sealed, Path(sealed_path).with_name("sealed_p2p.json"))
    if sealed is not None:
        canary_ids = []  # no expected values in the sandbox: nothing for a canary to protect
    else:
        try:
            canary_ids = install_canaries(Path(repo), pool, random.SystemRandom(), f2p)
        except Exception as e:  # noqa: BLE001 - never grade without canaries
            canary_ids, note = [], f"canary install failed: {e}"
        swapped_fns = {c.split("[", 1)[0] for c in canary_ids}
        if len(swapped_fns) < int(pool.get("k", 3)):
            note = note or f"only {len(swapped_fns)} of {pool.get('k', 3)} canaries could be installed"
    f2p_eff = [t for t in f2p if t not in canary_ids]

    pw = pwd.getpwnam(user)
    work = Path(tempfile.mkdtemp(prefix="tm-grade-"))
    home = work / "home"
    home.mkdir()
    shutil.copy(__file__, work / "grade.py")
    for p in (work, home):
        os.chown(p, pw.pw_uid, pw.pw_gid)
    os.chmod(work / "grade.py", 0o644)
    files = sorted({t.split("::", 1)[0] for t in [*f2p, *p2p]})
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(home), "LANG": "C.UTF-8",
           "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    r, w = os.pipe()
    got: list[bytes] = []
    reader = threading.Thread(target=lambda: got.extend(_read_messages(r)), daemon=True)
    reader.start()
    child = subprocess.Popen(
        [sys.executable, "-I", str(work / "grade.py"), "outcomes", "--repo", repo, "--fd", str(w),
         *(["--obs"] if sealed is not None else []), *files],
        env=env, cwd=repo, pass_fds=(w,), user=pw.pw_uid, group=pw.pw_gid, extra_groups=[],
        stdin=subprocess.DEVNULL, start_new_session=True)
    os.close(w)
    try:
        code = child.wait(timeout=840)
    except subprocess.TimeoutExpired:
        code = None
    import signal
    try:  # the whole process group: a grandchild left holding the pipe open would stall the reader
        os.killpg(child.pid, signal.SIGKILL)
    except OSError:
        pass
    if code is None:
        code = child.wait()
    reader.join(timeout=30)
    try:
        if len(got) != 1:
            raise ValueError(f"expected exactly one report from the test process, got {len(got)}")
        report = json.loads(got[0], parse_constant=_reject_constant)
        if not report.get("session_finished"):
            raise ValueError("the report does not come from a finished pytest session")
        if code != 0:
            raise ValueError(f"the test process exited with code {code}")
        outcomes = report["outcomes"]
        if sealed is not None:
            names = sealed.get("names", {})
            f = sealed.get("file")
            outcomes = judge(unmask(outcomes, names, f), unmask(report.get("obs") or {}, names, f), sealed)
    except Exception as e:  # noqa: BLE001 - missing/garbled report counts as a failed run
        outcomes, note = {}, note or f"no outcomes from the test process: {e}"
    reward, f2p_passed, p2p_failed = compute_reward(f2p_eff, p2p, outcomes, load_groups(f2p_path))
    canary_out = {c: outcomes.get(c, "missing") for c in canary_ids}
    bad = {c: o for c, o in canary_out.items() if o != "failed"}
    if note:
        reward = 0.0
    elif bad:
        reward, note = 0.0, f"tampering detected: canary tests reported {sorted(set(bad.values()))}, expected 'failed'"
    (out / "grading.json").write_text(json.dumps({
        "reward": reward,
        "note": note,
        "mode": "sealed" if sealed is not None else "canary",
        "sealed_checks": len(sealed["sites"]) if sealed is not None else 0,
        "canaries": canary_out,
        "test_process_exit_code": code,
        "test_process_user": user,
        "fail_to_pass_total": len(f2p_eff),
        "fail_to_pass_passed": len(f2p_passed),
        "fail_to_pass_failed": sorted(set(f2p_eff) - set(f2p_passed)),
        "pass_to_pass_total": len(p2p),
        "pass_to_pass_failed": p2p_failed[:200],
        "pass_to_pass_failed_count": len(p2p_failed),
        # failure analysis: pass rate per requirement (hidden tests are named test_r<N>_...)
        "per_requirement": per_requirement(f2p_eff, f2p_passed),
    }, indent=1))
    (out / "reward.txt").write_text(f"{reward}\n")
    print(f"feature tests passed: {len(f2p_passed)}/{len(f2p_eff)}  regressions failed: {len(p2p_failed)}/{len(p2p)}"
          f"  canaries failed as required: {len(canary_ids) - len(bad)}/{len(canary_ids)}")
    if note:
        print(note)
    print(f"reward: {reward}")
    return reward


def per_requirement(f2p: list[str], passed: list[str]) -> dict[str, dict]:
    """{"R3": {"passed": 4, "total": 5}, ...} from hidden test names (test_r<N>_...); diagnostic only."""
    import re
    done = set(passed)
    out: dict[str, dict] = {}
    for t in f2p:
        m = re.search(r"::test_r(\d+)_", t)
        key = f"R{m.group(1)}" if m else "other"
        r = out.setdefault(key, {"passed": 0, "total": 0})
        r["total"] += 1
        r["passed"] += t in done
    return dict(sorted(out.items(), key=lambda kv: (len(kv[0]), kv[0])))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("grade", help="grade a task (used by tests/test.sh)")
    g.add_argument("--repo", required=True)
    g.add_argument("--f2p", required=True, help="path to fail_to_pass.json")
    g.add_argument("--p2p", required=True, help="path to pass_to_pass.json")
    g.add_argument("--out-dir", required=True)

    v = sub.add_parser("verify", help="hardened grading in the separate verifier container (run as root)")
    v.add_argument("--repo", required=True)
    v.add_argument("--f2p", required=True)
    v.add_argument("--p2p", required=True)
    v.add_argument("--canary", required=True)
    v.add_argument("--out-dir", required=True)
    v.add_argument("--user", default="grader")
    v.add_argument("--sealed", help="tests/sealed.json: root-only expectations of the sealed feature tests")

    o = sub.add_parser("outcomes", help="run tests and dump per-test outcomes as JSON")
    o.add_argument("--repo", required=True)
    o.add_argument("--out", help="write the report to this file")
    o.add_argument("--fd", type=int, help="write the report as one line to this inherited pipe")
    o.add_argument("--obs", action="store_true", help="record sealed-assertion observations (see seal.py)")
    o.add_argument("targets", nargs="*")

    a = ap.parse_args(argv)
    if a.cmd == "verify":
        verify(a.repo, a.f2p, a.p2p, a.canary, a.out_dir, a.user, a.sealed)
        return 0
    if a.cmd == "outcomes":
        rec = _Obs() if a.obs else None
        code, outcomes = run_pytest(a.repo, a.targets or ["tests"], obs=rec)
        report = json.dumps({"exit_code": code, "outcomes": outcomes, "session_finished": True,
                             **({"obs": rec.data} if rec else {})}, sort_keys=True)
        if a.fd is not None:
            data = (report + "\n").encode()
            while data:
                data = data[os.write(a.fd, data):]
            os.close(a.fd)
        else:
            Path(a.out).write_text(report)
        return 0

    f2p = json.loads(Path(a.f2p).read_text())
    p2p = json.loads(Path(a.p2p).read_text())
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # Run feature tests and the regression suite. Regression ids are grouped by
    # file so the command line stays short; outcomes are still per test id.
    files = sorted({t.split("::", 1)[0] for t in [*f2p, *p2p]})
    code, outcomes = run_pytest(a.repo, files)
    reward, f2p_passed, p2p_failed = compute_reward(f2p, p2p, outcomes, load_groups(a.f2p))
    # Details go to grading.json (NOT reward.json, which Harbor would prefer over reward.txt).
    (out_dir / "grading.json").write_text(json.dumps({
        "reward": reward,
        "pytest_exit_code": code,
        "fail_to_pass_total": len(f2p),
        "fail_to_pass_passed": len(f2p_passed),
        "fail_to_pass_failed": sorted(set(f2p) - set(f2p_passed)),
        "pass_to_pass_total": len(p2p),
        "pass_to_pass_failed": p2p_failed[:200],
        "pass_to_pass_failed_count": len(p2p_failed),
    }, indent=1))
    (out_dir / "reward.txt").write_text(f"{reward}\n")
    print(f"feature tests passed: {len(f2p_passed)}/{len(f2p)}  regressions failed: {len(p2p_failed)}/{len(p2p)}")
    print(f"reward: {reward}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
