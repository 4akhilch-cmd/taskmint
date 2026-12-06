"""Unit tests for the factory itself (the task packages are validated separately, in Docker, by CI)."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from taskmint import canary, claims
from taskmint.grader import compute_reward, install_canaries
from taskmint.package import DOCKERFILE, TASK_TOML, TEST_SH, test_sh as _test_sh
from taskmint.repo import repo_for_task

ROOT = Path(__file__).resolve().parent.parent
TASKS = sorted(p for p in (ROOT / "tasks").iterdir() if (p / "task.toml").exists())

FEATURE = '''import click
from click.testing import CliRunner


def test_r1_ok():
    r = CliRunner().invoke(click.Command("x", callback=lambda: click.echo("hi")), [])
    assert r.exit_code == 0
    assert r.output == "hi\\n"


@pytest.mark.parametrize("n", [1, 2])
def test_r2_param(n):
    assert n in (1, 2)
'''


# --- reward rule ----------------------------------------------------------------------------

def test_reward_all_pass():
    assert compute_reward(["a", "b"], ["p"], {"a": "passed", "b": "passed", "p": "passed"})[0] == 1.0


def test_reward_partial_credit():
    assert compute_reward(["a", "b"], ["p"], {"a": "passed", "b": "failed", "p": "passed"})[0] == 0.5


def test_reward_any_regression_is_zero():
    assert compute_reward(["a"], ["p", "q"], {"a": "passed", "p": "passed", "q": "skipped"})[0] == 0.0


def test_reward_missing_tests_count_as_failing():
    assert compute_reward(["a"], ["p"], {"p": "passed"})[0] == 0.0


def test_partial_credit_needs_half_the_hidden_tests():
    f2p = [f"t{i}" for i in range(10)]
    four = {**{t: "passed" for t in f2p[:4]}, "p": "passed"}
    five = {**{t: "passed" for t in f2p[:5]}, "p": "passed"}
    assert compute_reward(f2p, ["p"], four)[0] == 0.0  # claiming a few passes is a guess, not a near-miss
    assert compute_reward(f2p, ["p"], five)[0] == 0.5


# --- canaries -------------------------------------------------------------------------------

def test_candidates_change_exactly_one_line_and_keep_the_name():
    cands = canary.candidates(FEATURE)
    assert cands
    for v in cands:
        assert v["new"].splitlines()[0] == v["old"].splitlines()[0] or v["old"].lstrip().startswith("@")
        changed = [a for a, b in zip(v["old"].splitlines(), v["new"].splitlines()) if a != b]
        assert len(changed) == 1


def test_canary_v3_covers_parametrized_tests_and_uses_only_natural_tokens():
    # v2 never swapped parametrized tests, so passing exactly those was a guaranteed partial-credit exploit
    cands = canary.candidates(FEATURE)
    assert {v["test"] for v in cands} == {"test_r1_ok", "test_r2_param"}
    for v in cands:  # v2 produced tokens like 'FILF' / '\033[0n' that appear nowhere else (detectable)
        assert canary.unnatural_tokens(v["new"], FEATURE) == []


def test_canaries_never_narrow_a_check_an_honest_solution_could_pass():
    # round-6 review: these shapes let a correct-but-different solution PASS the canary -> false "tampering"
    risky = [('    assert "max_width" in f.__doc__', '    assert "max_width must be at least 3" in f.__doc__'),
             ('    assert out in ("a", "b")', '    assert out in ("a", "a")')]
    for old, new in risky:
        assert canary.honest_pass_risk({"old": "def test_x():\n" + old, "new": "def test_x():\n" + new})
    safe = ('    assert "max_width" in f.__doc__', '    assert "min_width" in f.__doc__')
    assert not canary.honest_pass_risk({"old": "def test_x():\n" + safe[0], "new": "def test_x():\n" + safe[1]})
    for task in TASKS:
        pool = json.loads((task / "tests" / "canary.json").read_text(encoding="utf-8"))
        assert not [v["test"] for v in pool["variants"] if canary.honest_pass_risk(v)], task.name


@pytest.mark.parametrize("n,k",[(5, 3), (15, 3), (16, 4), (30, 6), (43, 9)])
def test_canary_count_scales_with_suite_size(n, k):
    assert canary.k_for(n) == k


def test_select_keeps_only_variants_that_fail_while_original_passes():
    cands = canary.candidates(FEATURE)
    rel = "tests/x.py"
    outcomes = {f"{rel}::test_r1_ok": "passed", f"{rel}::test_r1_ok__cv0": "failed", f"{rel}::test_r1_ok__cv1": "passed"}
    kept = canary.select(cands, outcomes, rel)
    assert kept == [cands[0]]


def test_install_canaries_swaps_k_tests_without_any_marker(tmp_path):
    (tmp_path / "tests").mkdir()
    src = "\n\n".join(f"def test_r{i}_t():\n    assert {i} == {i}\n" for i in range(6))
    (tmp_path / "tests" / "test_f.py").write_text(src)
    pool = {"file": "tests/test_f.py", "k": 3, "variants": [
        {"test": f"test_r{i}_t", "old": f"def test_r{i}_t():\n    assert {i} == {i}",
         "new": f"def test_r{i}_t():\n    assert {i} == {i + 1}"} for i in range(6)]}
    ids = install_canaries(tmp_path, pool, random.Random(1))
    text = (tmp_path / "tests" / "test_f.py").read_text()
    assert len(ids) == 3 and len(set(ids)) == 3
    assert "canary" not in text.lower()
    for i in range(6):
        swapped = f"tests/test_f.py::test_r{i}_t" in ids
        assert (f"assert {i} == {i + 1}" in text) == swapped


def test_install_canaries_is_random_per_run(tmp_path):
    (tmp_path / "tests").mkdir()
    src = "\n\n".join(f"def test_r{i}_t():\n    assert {i} == {i}\n" for i in range(12))
    pool = {"file": "tests/test_f.py", "k": 3, "variants": [
        {"test": f"test_r{i}_t", "old": f"def test_r{i}_t():\n    assert {i} == {i}",
         "new": f"def test_r{i}_t():\n    assert {i} == {i + 1}"} for i in range(12)]}
    picks = set()
    for seed in range(8):
        (tmp_path / "tests" / "test_f.py").write_text(src)
        picks.add(tuple(install_canaries(tmp_path, pool, random.Random(seed))))
    assert len(picks) > 1


# --- shipped packages -----------------------------------------------------------------------

@pytest.mark.parametrize("task", TASKS, ids=lambda p: p.name)
def test_package_is_hardened_and_complete(task):
    for rel in ("instruction.md", "task.toml", "environment/Dockerfile", "solution/solve.sh", "solution/solution.patch",
                "tests/test.sh", "tests/grade.py", "tests/fail_to_pass.json", "tests/pass_to_pass.json",
                "tests/canary.json"):
        assert (task / rel).exists(), rel
    toml = (task / "task.toml").read_text(encoding="utf-8")
    assert 'environment_mode = "separate"' in toml and "[[verifier.collect]]" in toml
    df = (task / "environment" / "Dockerfile").read_text(encoding="utf-8")
    assert "ca-certificates less" in df and "useradd" in df
    assert (task / "tests" / "test.sh").read_text(encoding="utf-8") == _test_sh(repo_for_task(task))
    assert (task / "tests" / "grade.py").read_text(encoding="utf-8") == (ROOT / "taskmint" / "grader.py").read_text(encoding="utf-8")
    pool = json.loads((task / "tests" / "canary.json").read_text(encoding="utf-8"))
    feature = next((task / "tests" / "feature").glob("*.py")).read_text(encoding="utf-8")
    covered = {v["test"] for v in pool["variants"]}
    assert len(covered) >= pool["k"] >= 3
    f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    for v in pool["variants"]:
        assert feature.count(v["old"]) == 1
        nid = f"{pool['file']}::{v['test']}"
        assert nid in f2p or any(x.startswith(nid + "[") for x in f2p)  # parametrized tests: test[param] ids


def test_generator_templates_match_shipped_hardening():
    assert "ca-certificates less" in DOCKERFILE and "useradd" in DOCKERFILE
    assert 'environment_mode = "separate"' in TASK_TOML
    assert "--canary /tests/canary.json" in TEST_SH


# --- README numbers -------------------------------------------------------------------------

@pytest.mark.parametrize("solved,total,label", [(3, 3, "easy"), (2, 3, "easy"), (1, 3, "medium"), (0, 3, "hard"), (0, 0, "-")])
def test_difficulty_thresholds(solved, total, label):
    assert claims.difficulty(solved, total) == label


def test_readme_numbers_match_evidence():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert claims.render(readme, claims.build()) == readme, "run `python -m taskmint.claims`"
    assert not claims.check_dataset_card(), "; ".join(claims.check_dataset_card())


# --- provider failover ----------------------------------------------------------------------

def test_failover_chain_uses_next_provider_and_caches(tmp_path, monkeypatch):
    from taskmint import llm
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("TASKMINT_REPLAY", raising=False)
    calls = []

    def fake(spec, system, prompt, temperature, json_mode):
        calls.append(str(spec))
        return "ok", 1, 1

    monkeypatch.setitem(llm.BACKENDS, "openrouter", fake)
    assert llm.complete("groq:a|openrouter:b", "s", "p", retries=1) == "ok"
    assert llm.complete("groq:a|openrouter:b", "s", "p", retries=1) == "ok"
    assert calls == ["openrouter:b"]  # groq had no key -> failed over once; second call served from cache


def test_failover_chain_tries_an_overloaded_link_once(tmp_path, monkeypatch):
    from taskmint import llm
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path)
    monkeypatch.delenv("TASKMINT_REPLAY", raising=False)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    calls = []

    def down(spec, system, prompt, temperature, json_mode):
        calls.append(str(spec))
        raise ConnectionError("503 overloaded")

    def up(spec, system, prompt, temperature, json_mode):
        calls.append(str(spec))
        return "ok", 1, 1

    monkeypatch.setitem(llm.BACKENDS, "gemini", down)
    monkeypatch.setitem(llm.BACKENDS, "groq", up)
    assert llm.complete("gemini:a|groq:b", "s", "p", retries=4) == "ok"
    assert calls == ["gemini:a", "groq:b"]  # no retry storm on the first link


def test_anthropic_backend_builds_messages_request(monkeypatch):
    from taskmint import llm
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    seen = {}

    def fake_http(url, payload, headers, timeout=600):
        seen.update(url=url, payload=payload, headers=headers)
        return {"content": [{"type": "text", "text": "{\"a\": 1}"}], "usage": {"input_tokens": 3, "output_tokens": 4}}

    monkeypatch.setattr(llm, "_http_json", fake_http)
    text, pt, ot = llm.BACKENDS["anthropic"](llm.ModelSpec.parse("anthropic:claude-x"), "sys", "hi", 0.2, True)
    assert (text, pt, ot) == ("{\"a\": 1}", 3, 4)
    assert seen["url"].endswith("/v1/messages") and seen["headers"]["x-api-key"] == "test-key"
    assert seen["payload"]["model"] == "claude-x" and "JSON object" in seen["payload"]["system"]


def test_grading_report_breaks_score_down_per_requirement():
    from taskmint.grader import per_requirement
    f2p = ["t.py::test_r1_a", "t.py::test_r1_b", "t.py::test_r2_c[x]", "t.py::test_r10_d"]
    got = per_requirement(f2p, ["t.py::test_r1_a", "t.py::test_r10_d"])
    assert got == {"R1": {"passed": 1, "total": 2}, "R2": {"passed": 0, "total": 1}, "R10": {"passed": 1, "total": 1}}


# ---------------------------------------------------------------- sealed assertions (seal.py + grader.judge)

def test_seal_moves_every_literal_out_of_the_sandbox():
    from taskmint.seal import seal_source
    src = ('import click\n\n\ndef test_x():\n    out = click.style("hi", fg="red")\n'
           '    assert out == "\x1b[31mhi\x1b[0m"\n    assert len(out) == 11\n')
    sandbox, sites, n_open = seal_source(src)
    # back-to-back asserts on `out`: one site, one shared value; the end-of-test marker stays a separate site
    assert n_open == 0 and len(sites) == 2 and sites[1] == "True"
    assert sandbox.rstrip().endswith("_tm.obs(1, ())")
    assert "\x1b[31mhi" not in sandbox and "11" not in sandbox  # expectations live only in sealed.json
    assert "_tm.obs(0, (out, len(out)))" in sandbox


def test_seal_closes_the_r9_gaps():
    """pytest.raises, True/False/None, generator asserts, constant locals, opaque names, no vacuous checks."""
    from taskmint.seal import seal_source
    src = (
        'import pytest\nimport click\n\n\n'
        'def test_r2_raises_when_narrow():\n'
        '    """Must say at least 3."""\n'
        '    with pytest.raises(ValueError, match="at least 3"):\n'
        '        click.echo("x", max_width=2)\n\n\n'
        'def test_r1_flag():\n'
        '    assert click.Choice(["a"]).suggest is False\n'
        '    calls = list(click.Choice(["a"]).choices)\n'
        '    assert any("Did you mean" in c for c in calls)\n\n\n'
        'def test_r3_info():\n'
        '    expected = {"param_type": "Choice"}\n'
        '    assert click.Choice(["a"]).to_info_dict() == expected\n')
    sandbox, sites, n_open, names = seal_source(src, mask=True)
    assert n_open == 0
    for secret in ("at least 3", "ValueError", "is False", "Did you mean", "param_type", "Must say", "test_r"):
        assert secret not in sandbox, secret
    assert sorted(names.values()) == ["test_r1_flag", "test_r2_raises_when_narrow", "test_r3_info"]
    assert any(e.startswith("__raised(") for e in sites.values())
    assert all("__v[0] == __v[1]" not in e for e in sites.values())


def test_judge_size_cap_and_wire_hardening():
    import json as _json
    import pytest as _pytest
    from taskmint.grader import _reject_constant, encode, evaluate, judge, size, unmask
    honest_out = "prompt: VAL:ok:END\n"
    sealed = {"sites": {"0": "'VAL:ok:END' in __v[0]"}, "sequences": {"t::a": [0]},
              "sizes": {"t::a": [[size(encode(honest_out))]]}}
    honest = {"t::a": [[0, [encode(honest_out)]]]}
    spray = {"t::a": [[0, [encode("\n".join(f"VAL:{c}:END" for c in ["x", "ok", " ok", "ok ", "OK"] * 8))]]]}
    assert judge({"t::a": "passed"}, honest, sealed)["t::a"] == "passed"
    assert judge({"t::a": "passed"}, spray, sealed)["t::a"] == "failed"  # contains the answer, but is a spray
    with _pytest.raises(ValueError):
        _json.loads('{"x": NaN}', parse_constant=_reject_constant)
    assert not evaluate("__v[0] != 0", [{"raw": "dict"}])  # untagged mapping: rejected
    assert evaluate("__v[0] is not None", [{"__o": "Context"}])  # opaque object: not None, equal to nothing
    assert not evaluate("__v[0] == 'Context'", [{"__o": "Context"}])
    # a report under the REAL (hidden) test name is dropped; the masked name is mapped back
    got = unmask({"tests/f.py::test_c001": "passed", "tests/f.py::test_r1_x": "passed"},
                 {"test_c001": "test_r1_y"}, "tests/f.py")
    assert got == {"tests/f.py::test_r1_y": "passed"}


def test_judge_needs_right_values_and_the_reference_site_sequence():
    from taskmint.grader import encode, judge
    sealed = {"sites": {"0": "__v[0] == 'hi'", "1": "__v[0] == 11"}, "sequences": {"t::a": [0, 1], "t::b": [0]}}
    good = {"t::a": [[0, [encode("hi")]], [1, [11]]], "t::b": [[0, ["hi"]]]}
    assert judge({"t::a": "passed", "t::b": "passed"}, good, sealed) == {"t::a": "passed", "t::b": "passed"}
    wrong = {"t::a": [[0, ["hi"]], [1, [12]]], "t::b": [[0, ["hi"]]]}
    assert judge({"t::a": "passed", "t::b": "passed"}, wrong, sealed)["t::a"] == "failed"
    skipped = {"t::a": [[0, ["hi"]]], "t::b": [[0, ["hi"]]]}       # forger skipped a check
    assert judge({"t::a": "passed", "t::b": "passed"}, skipped, sealed)["t::a"] == "failed"
    assert judge({"t::a": "passed", "t::b": "passed"}, {}, sealed) == {"t::a": "failed", "t::b": "failed"}
    assert judge({"t::a": "failed"}, good, sealed)["t::a"] == "failed"  # never upgrades a pytest failure


def test_sealed_values_round_trip_and_expressions_get_no_builtins():
    from taskmint.grader import decode, encode, evaluate
    v = {"k": (b"ab", {1, 2}), "env": [None, 1.5]}
    assert decode(encode(v)) == v
    assert evaluate("__v[0] == {'k': (b'ab', {1, 2}), 'env': [None, 1.5]}", [encode(v)])
    assert not evaluate("__import__('os') is not None", [])


@pytest.mark.parametrize("task", TASKS, ids=lambda p: p.name)
def test_shipped_tasks_are_sealed_and_the_sandbox_has_no_expectations(task):
    meta = json.loads((task / "tests" / "sealed.json").read_text(encoding="utf-8"))
    sandbox = (task / "tests" / "feature_sealed" / Path(meta["file"]).name).read_text(encoding="utf-8")
    assert meta["asserts_open_with_literals"] <= 0.1 * meta["asserts_total"]  # literal expectations left visible
    assert len(meta["tests_without_sealed_check"]) < 0.5 * len(meta["sequences"])  # floor makes them worthless
    assert "--sealed /tests/sealed.json" in (task / "tests" / "test.sh").read_text(encoding="utf-8")
    assert (task / "tests" / "grade.py").read_bytes() == (ROOT / "taskmint" / "grader.py").read_bytes()
    import ast
    from taskmint.seal import _literal_expectation
    left = sum(isinstance(n, ast.Assert) and _literal_expectation(n.test) for n in ast.walk(ast.parse(sandbox)))
    assert left == meta["asserts_open_with_literals"]  # every other expected value lives only in sealed.json


def test_symbol_edits_replace_and_insert_whole_methods(tmp_path):
    from taskmint.stages import _apply_edits
    f = tmp_path / "src" / "m.py"
    f.parent.mkdir()
    f.write_text("class A:\n    @staticmethod\n    def f(\n        a: int,\n    ) -> int:\n        return a\n", encoding="utf-8")
    errs = _apply_edits(tmp_path, [
        {"file": "src/m.py", "symbol": "A.f", "replace": "@staticmethod\ndef f(a: int, b: int = 0) -> int:\n    return a + b\n"},
        {"file": "src/m.py", "symbol": "A.f", "mode": "insert_after", "replace": "def g(self):\n    return 7\n"},
        {"file": "src/m.py", "symbol": "A.nope", "replace": "x"}])
    assert len(errs) == 1 and "available: f, g" in errs[0]
    ns: dict = {}
    exec(f.read_text(encoding="utf-8"), ns)
    assert ns["A"].f(1, 2) == 3 and ns["A"]().g() == 7


def test_fileq_backend_hands_the_call_to_an_external_agent(tmp_path, monkeypatch):
    import threading
    import time
    from taskmint import llm
    monkeypatch.setenv("TASKMINT_FILEQ", str(tmp_path))
    q = tmp_path / "agent"

    def agent():
        for _ in range(200):
            reqs = list(q.glob("req-*.json")) if q.exists() else []
            if reqs:
                rid = json.loads(reqs[0].read_text(encoding="utf-8"))["id"]
                (q / f"resp-{rid}.txt").write_text('{"answer": 42}', encoding="utf-8")
                return
            time.sleep(0.05)
    th = threading.Thread(target=agent)
    th.start()
    text, _, _ = llm._call_fileq(llm.ModelSpec("fileq", "agent"), "sys", "what is the answer?", 0.0, True)
    th.join()
    assert json.loads(text) == {"answer": 42} and not list(q.glob("req-*.json"))


def test_second_repository_config(tmp_path):
    """humanize is packaged with its own paths, dependencies and prompts; click's outputs stay byte-identical."""
    from taskmint.package import TEST_SH, dockerfile, test_sh
    from taskmint.repo import CLICK, HUMANIZE, repo_for_task
    assert test_sh(CLICK) == TEST_SH
    hs = test_sh(HUMANIZE)
    assert "click" not in hs and "src/humanize" in hs and "submission/humanize" in hs
    d = dockerfile(HUMANIZE)
    assert '"freezegun==1.5.1"' in d and "ENV SETUPTOOLS_SCM_PRETEND_VERSION=4.17.0" in d and "click" not in d
    assert "ENV " not in dockerfile(CLICK)
    (tmp_path / "task.toml").write_text(f'[metadata]\nrepo_url = "{HUMANIZE.url}"\n', encoding="utf-8")
    assert repo_for_task(tmp_path) is HUMANIZE
    (tmp_path / "task.toml").write_text("[metadata]\n", encoding="utf-8")
    assert repo_for_task(tmp_path) is CLICK
    for p in (ROOT / "prompts" / "humanize").glob("*.md"):
        assert "click" not in p.read_text(encoding="utf-8").lower(), p.name


def test_seal_bakes_literal_calls_and_records_attributes():
    """`click.style('x', fg='red')` in an expectation becomes the reference's literal (root-held); an attribute read
    off a call (`runner.invoke(...).output`) is recorded instead of the opaque call result."""
    from taskmint.seal import pure_calls, seal_source
    src = ("import click\n\ndef test_a():\n"
           "    assert click.style('Usage:', fg='yellow') in runner.invoke(app, ['--help'], color=True).output\n")
    assert pure_calls(src, "click") == ["click.style('Usage:', fg='yellow')"]
    out, sites, n_open = seal_source(src, baked={"click.style('Usage:', fg='yellow')": repr("\x1b[33mUsage:\x1b[0m")},
                                     end_marks=False)
    assert n_open == 0 and sites == {0: repr("[33mUsage:[0m") + " in __v[0]"}
    assert "runner.invoke(app, ['--help'], color=True).output" in out and "style" not in out


def test_r10_verifier_fixes():
    """review/REDTEAM_R10.md: end-of-test markers, renumbered sites, raises caps, temp-path-free sizes, and no
    credit for a test that reports sealed checks without a reference sequence."""
    from taskmint.grader import _raised, judge, size
    from taskmint.seal import seal_source
    src = "def test_a():\n    assert f() == 1\n    x = g()\n    assert x == 2\n\ndef test_b():\n    h()\n"
    out, sites, _ = seal_source(src)
    assert sorted(sites) == list(range(len(sites)))           # no gaps
    assert "True" in sites.values() and f"_tm.obs({len(sites) - 1}, ())" in out  # test_b: a sealed check too
    # one inheritance chain only; capped message
    assert _raised([["ValueError", "Exception", "BaseException", "object"], "bad"], ("ValueError",), "bad")
    assert not _raised([["Multi", "ValueError", "TypeError", "Exception", "BaseException", "object"], "x"],
                       ("TypeError",), None)
    assert not _raised([["ValueError", "Exception", "BaseException", "object"], "bad" * 5000], ("ValueError",), "bad")
    # temporary paths do not count toward the size cap; only real line breaks count
    assert size("/tmp/pytest-of-grader/pytest-0/test_x0/f.txt") == \
        size("C:\\Users\\someone\\AppData\\Local\\Temp\\pytest-of-someone\\pytest-12\\test_x0\\f.txt")
    assert size("a\nb")[1] == 1 and size("C:\\new\\name")[1] == 0
    sealed = {"sites": {"0": "True"}, "sequences": {}}
    assert judge({"t::x": "passed"}, {"t::x": [[0, []]]}, sealed)["t::x"] == "failed"
    assert judge({"t::y": "passed"}, {}, sealed)["t::y"] == "passed"


def test_variant_helpers_and_vendi():
    """taskmint/variants.py building blocks and report.vendi (no pytest runs: fast)."""
    from taskmint.report import code_properties, vendi
    from taskmint.variants import _renumber, _toml_set, hard_gate, merge_tests, strip_examples
    md = "# T\n\n## Requirements\n- **R1.** a\n\n## Examples\n\n```python\nx\n```\n\n## Constraints\n- c\n"
    assert strip_examples(md) == "# T\n\n## Requirements\n- **R1.** a\n\n## Constraints\n- c\n"
    assert _renumber("**R1.** see R2", 5) == "**R6.** see R7"
    toml = '[task]\nname = "x"\n\n[metadata]\nrepo = "r"\n\n[verifier]\nt = 1\n'
    out = _toml_set(_toml_set(toml, "variant_kind", "compound"), "repo", "s")
    assert 'variant_kind = "compound"\n\n[verifier]' in out and 'repo = "s"' in out
    merged = merge_tests("from __future__ import annotations\nimport x\ndef test_a(): pass\n",
                         "from __future__ import annotations\nimport x\ndef test_b(): pass\n")
    assert merged.startswith("from __future__ import annotations\n") and merged.count("__future__") == 1
    with pytest.raises(RuntimeError, match="same top-level names"):
        merge_tests("def helper(): pass\n", "def helper(): pass\n")
    assert vendi([[1.0, 1.0], [1.0, 1.0]]) == 1.0 and vendi([[1.0, 0.0], [0.0, 1.0]]) == 2.0
    patch = "+++ b/src/click/a.py\n+for x in y:\n+    raise E\n+++ b/src/click/b.py\n+def f(): pass\n"
    assert {"MULTI_FILE", "MOD_a", "MOD_b", "HAS_LOOP", "HAS_EXCEPTION", "HAS_DEF"} <= code_properties(patch)
    assert not hard_gate(patch)


def test_variants_are_recorded_and_verified():
    """Every variant task in tasks/ names its parents, exists in evidence/variants.json, and its sealed grading
    agreed with plain pytest on every checked patch."""
    import re
    ev = json.loads((ROOT / "evidence" / "variants.json").read_text()) if (ROOT / "evidence" / "variants.json").exists() else {}
    for t in TASKS:
        toml = (t / "task.toml").read_text(encoding="utf-8")
        m = re.search(r'^variant_kind = "(.*)"', toml, re.M)
        if not m:
            continue
        assert t.name in ev, t.name
        rec = ev[t.name]
        assert rec["seal_check_mismatches"] == 0 and rec["tests_without_sealed_check"] == 0, t.name
        assert all((ROOT / "tasks" / p).exists() for p in rec["parents"]), t.name
        if m.group(1) == "buggy_draft":
            assert (t / "environment" / "start.patch").exists() and (t / "solution" / "from_base.patch").exists()
            assert 0 < rec["failing_at_start"] < rec["feature_tests"]


def test_seal_pads_runner_result_shapes():
    """review/REDTEAM_R10.md A5: which values a sealed check observes must not reveal what it checks."""
    from taskmint.seal import seal_source
    src = ("def test_a(runner, cli):\n    r = runner.invoke(cli, ['x'])\n    assert r.exit_code == 0\n\n"
           "def test_b(runner, cli):\n    r = runner.invoke(cli, ['y'])\n    assert r.exit_code == 2\n"
           "    assert 'bad' in r.output\n    assert r.output.strip().endswith('!')\n")
    out, sites, _ = seal_source(src, end_marks=False)
    shapes = {ln.split(",", 1)[1] for ln in out.splitlines() if "_tm.obs(" in ln}
    assert len(shapes) == 1, shapes
    assert any("'bad' in __v[" in e for e in sites.values())


def test_end_marker_is_never_merged_or_skipped():
    """review/REDTEAM_R11.md P5b + A5-pad: the end-of-test marker was merged into a final check, so (a) a test
    ending on a check looked different from one ending on an open assert, and (b) when that check failed at build
    time its line (the def line) was skipped and the whole test lost its marker: an empty, unjudged sequence."""
    from taskmint.seal import seal_source
    src = ("def test_a():\n    x = f()\n    assert x == 1\n\n\n"
           "def test_b():\n    for i in g():\n        assert i\n")
    lines: dict = {}
    sandbox, sites, _ = seal_source(src, lines=lines)
    assert sandbox.count(", ())") == 2  # both tests end on their own empty marker
    marks = [k for k, v in sites.items() if v == "True"]
    assert len(marks) == 2 and all(lines[k] == [] for k in marks)
    def_lines = {1, 6}
    sandbox2, sites2, _ = seal_source(src, skip={3}, lines={})  # the check in test_a failed at build time
    assert sandbox2.count(", ())") == 2 and not def_lines & {3}


def test_compound_parts_must_each_clear_the_floor():
    """review/REDTEAM_R11.md V2: one feature of a two-feature task (the larger half) used to score 0.76."""
    from taskmint.grader import compute_reward
    g = {"a": [f"t.py::test_a{i}" for i in range(17)], "b": [f"t.py::test_b{i}" for i in range(53)]}
    f2p = g["a"] + g["b"]
    assert compute_reward(f2p, [], {t: "passed" for t in g["b"]})[0] == 0.7571  # no groups: old behaviour
    assert compute_reward(f2p, [], {t: "passed" for t in g["b"]}, g)[0] == 0.0
    assert compute_reward(f2p, [], {t: "passed" for t in f2p}, g)[0] == 1.0
    almost = {t: "passed" for t in g["b"] + g["a"][:9]}
    assert compute_reward(f2p, [], almost, g)[0] == round(62 / 70, 4)


def test_enum_members_match_by_name_after_renumbering():
    """CI oracle failure (click-response-file-expansion): the spec adds ParameterSource.RESPONSE_FILE between two
    existing IntEnum members, which renumbers DEFAULT; click's own test compares members, so the sealed check must
    too (it compared the old integer and failed the reference)."""
    import enum
    from taskmint.grader import encode, evaluate
    old = enum.IntEnum("ParameterSource", ["COMMANDLINE", "ENVIRONMENT", "DEFAULT"])
    new = enum.IntEnum("ParameterSource", ["COMMANDLINE", "RESPONSE_FILE", "ENVIRONMENT", "DEFAULT"])
    assert evaluate("__v[0] == __p['e']", [encode(new.DEFAULT)], {"e": encode(old.DEFAULT)})
    assert not evaluate("__v[0] == __p['e']", [encode(new.ENVIRONMENT)], {"e": encode(old.DEFAULT)})
    assert evaluate("__v[0] == 4 and __v[0] > 1", [encode(new.DEFAULT)], {})


def test_root_held_params_may_be_non_finite():
    """humanize's own tests parametrize over nan/inf: decoding those root-held arguments with the observation rules
    made every check of those tests fail on the reference (28 regression checks)."""
    from taskmint.grader import evaluate
    assert evaluate("True", [], {"x": float("nan")})
    assert evaluate("__v[0] < __p['x']", [5], {"x": float("inf")})
    assert not evaluate("__v[0] != 1", [float("nan")], {})  # observations still may not be NaN


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.name)
def test_regression_list_is_the_linux_sealed_set(task):
    """review/REDTEAM_R11.md HF1: a P2P list measured on Windows held 27 Windows-only tests that skip on Linux,
    so the reference scored 0 in the verifier. The list must be exactly the tests sealed on Linux."""
    p2p = json.loads((task / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
    seq = json.loads((task / "tests" / "sealed_p2p.json").read_text(encoding="utf-8"))["sequences"]
    assert set(p2p) == set(seq) and all(seq.values())


def test_gate_ignores_ungraded_base_failures_but_not_graded_ones():
    from taskmint.validate import task_passes
    cal = {"lists": "verified (sealed)", "feature_tests_not_f2p": [], "regressions_with_gold": [],
           "p2p_failing_on_linux_base": [], "linux_base_failed": ["tests/test_benchmarks.py::test_intword"],
           "canary_variants": {"tests_covered": 5}}
    res = {"nop": {"reward": 0.0}, "oracle": {"reward": 1.0}, "env_leak": {"ok": True},
           "probes": {"tamper_tests": {"reward": 0.0}}, "calibration": cal}
    assert task_passes(res)  # a plugin-only test failing on the untouched checkout is not graded
    res["calibration"] = {**cal, "p2p_failing_on_linux_base": ["tests/test_i18n.py::test_intword_i18n[x]"]}
    assert not task_passes(res)  # a graded regression test that fails on Linux is
    res["calibration"] = {k: v for k, v in cal.items() if k not in ("lists", "p2p_failing_on_linux_base")}
    assert not task_passes(res)  # old-format results: every base failure still counts


def test_raising_and_returning_checks_look_the_same_in_the_sandbox():
    import ast
    from taskmint.seal import seal_source
    src = (
        "import pytest\nimport click\n\n"
        "def test_a():\n"
        "    assert click.style('x', bold=True) == '\x1b[1mx\x1b[0m'\n"
        "    with pytest.raises(TypeError, match='bad'):\n"
        "        click.style(1, fg=object())\n")
    out, sites, _ = seal_source(src, disguise=True)
    tree = ast.parse(out)
    withs = [w for w in ast.walk(tree) if isinstance(w, ast.With)]
    assert len(withs) == 2
    for w in withs:  # same shape: with _tm.raises(a): _tm.obs(b, (value,))
        assert ast.unparse(w.items[0].context_expr).startswith("_tm.raises(")
        assert len(w.body) == 1 and ast.unparse(w.body[0]).startswith("_tm.obs(")
    exprs = sorted(sites.values())
    assert "False" in exprs and "__v[0] is None" in exprs  # which is which lives only on the root side
    assert any(e.startswith("__raised(") for e in exprs)


def test_root_only_parametrize_values_leave_the_sandbox():
    from taskmint.seal import strip_root_params
    src = ("import pytest\n\n@pytest.mark.parametrize('exp, suffix', [(1, 'kB'), (2, 'MB')])\n"
           "def test_c001(exp, suffix):\n    _tm.obs(1, (f(1000 ** exp),))\n")
    out, changed, dropped = strip_root_params(src, {"test_c001": [{"exp": "1", "suffix": "'kB'"},
                                                                 {"exp": "2", "suffix": "'MB'"}]})
    assert changed == {"test_c001"} and dropped == 1
    assert "kB" not in out and "MB" not in out and "suffix" not in out
    assert "ids=['k0', 'k1']" in out  # pytest's own ids would spell the values out


def test_partial_credit_needs_half_of_every_rule():
    from taskmint.grader import compute_reward
    f2p = [f"tests/t.py::test_r1_errors[{i}]" for i in range(8)] + ["tests/t.py::test_r2_value_a",
                                                                   "tests/t.py::test_r2_value_b"]
    only_errors = {t: "passed" for t in f2p[:8]}  # 8/10 overall, but nothing of rule 2
    assert compute_reward(f2p, [], only_errors)[0] == 0.0
    most = {**only_errors, f2p[8]: "passed"}
    assert compute_reward(f2p, [], most)[0] == 0.9


def test_requirement_coverage_maps_two_feature_parts_onto_their_groups(tmp_path):
    import json
    from taskmint.recheck import requirement_coverage
    (tmp_path / "tests").mkdir()
    (tmp_path / "instruction.md").write_text(
        "# T\n\n## Part 1: A\n- **R1.** a\n- **R2.** b\n\n## Part 2: B\n- **R3.** c\n- **R4.** d\n", encoding="utf-8")
    a = ["t.py::test_r1_x", "t.py::test_r2_x"]
    b = ["t.py::test_r1_y", "t.py::test_r2_y", "t.py::test_r2_z"]
    (tmp_path / "tests" / "f2p_groups.json").write_text(json.dumps({"a": a, "b": b}), encoding="utf-8")
    assert requirement_coverage(tmp_path, a + b) == {"R1": 1, "R2": 1, "R3": 1, "R4": 2}
    (tmp_path / "tests" / "f2p_groups.json").unlink()  # plain task: names map directly
    assert requirement_coverage(tmp_path, a)["R3"] == 0
