# Review: click-cli-runner-env-reset

Files reviewed: `instruction.md`, `solution/solution.patch`, `tests/feature/test_feature_cli_runner_env_reset.py` (21 tests), `tests/fail_to_pass.json` (20 ids), `task.toml`, `environment/Dockerfile`, `tests/test.sh`, `tests/grade.py`. I checked the claims about upstream behaviour against the installed click 8.5.0 `testing.py`/`core.py`. 8.5.1 is the same in these areas.

## 1. Spec completeness (most important)

| # | Test line(s) | What the spec is missing |
|---|---|---|
| 1 | `test_r5_make_env_reset_true_preserves_default_testing_env`: `assert env.get("PYTHONDONTWRITEBYTECODE") == "1"` and `test_r5_invoke_reset_true_preserves_default_testing_env`: `assert result.output == "PYTHONDONTWRITEBYTECODE=1\nHOST_VAR=unset\n"` | **R5 is based on something that isn't true.** It talks about "default testing environment variables set by `CliRunner` (such as `PYTHONDONTWRITEBYTECODE`)", but CliRunner sets no default env vars. `grep PYTHONDONTWRITEBYTECODE src/click` finds nothing. The `"1"` comes from the `ENV PYTHONDONTWRITEBYTECODE=1` line in the **Dockerfile**. The reference patch copies it out of the host `os.environ` (`if "PYTHONDONTWRITEBYTECODE" in os.environ: rv[...] = os.environ[...]`), which breaks R3 ("without copying key-value pairs from host `os.environ`"). If an agent reads the source, sees CliRunner has no defaults and treats R5 as a no-op, it fails 2 of the 20 tests even though its code is correct. The tests also pass or fail depending on the image, not the code: run them outside this Docker image and the reference fails. |
| 2 | `test_r3_*`, `test_r4_*`: `assert "HOST_VAR_R3" not in env` (on the return value of `make_env(env_reset=True)`) | The spec never says what shape `make_env(env_reset=True)` returns. Today `make_env` returns **overrides** (docstring: "Returns the environment overrides"), where `None` means "unset". The most natural design that fits this API is `{k: None for k in os.environ} \| self.env \| overrides`, which unsets every host key. That design is correct: the command sees no host vars and the existing restore loop puts them back. But it fails every `"X" not in env` assertion. The spec needs to say that host keys must not appear in the result at all, not even with value `None`. |
| 3 | `test_r6_invoke_reset_true_restores_host_environ_when_cli_modifies_environ`: `assert os.environ.get("HOST_EXISTING") == "original_value"` / `assert "NEWLY_ADDED" not in os.environ` | R6 only says "host `os.environ` is restored". The test needs a **full snapshot restore** that also undoes changes the *command* made. That is stricter than the default mode, which only restores the keys listed in `env` and leaves the command's own edits in place. An agent that reuses the existing keyed-restore loop (restoring every cleared host key) leaves `NEWLY_ADDED` behind and fails. State it explicitly. |
| 4 | `test_r6_..._on_command_exception`, `test_r6_..._on_system_exit` | The spec doesn't say restoration must also happen when the command raises or calls `sys.exit`. Most agents will use `try/finally` anyway, but the spec should still say it. |
| 5 | `test_r2_make_env_default_false_inherits_host_env`: `assert "TEST_R2_VAR" not in default_env` | The test name says "inherits host env" but it asserts the host var is **absent** from `make_env()`. That's correct for current click (overrides only), but it contradicts R2's wording ("standard environment variable inheritance") and will confuse anyone reading R2 as "make_env returns the inherited env". |
| 6 | (untested) | The spec doesn't cover `None` values in `self.env`/`env` when `env_reset=True`. The reference silently drops them. No test, so any behaviour is accepted. |
| 7 | `test_r5_invoke_reset_true_allows_overriding_default_testing_env` | The precedence order (defaults < `self.env` < `env`) is only implied. R4 says overrides "are still applied" but doesn't say they win over the R5 defaults. |

## 2. Solution leakage

Moderate. R3 says "`CliRunner.make_env` constructs the environment starting from an empty state". That tells the agent where the logic goes (`make_env`) and how (empty dict, then update), which is basically the patch's first hunk. The public-interface block is fine. No private helpers are named.

## 3. Alternative-solution fairness

Poor. The tests effectively require the reference's design:
- The "None-map overrides" design (see item 2) is correct but fails roughly 10 `make_env` assertions.
- Doing the reset in `isolation()`/`invoke()` and leaving `make_env` unchanged is ruled out by the `make_env(env_reset=True)` tests plus the PYTHONDONTWRITEBYTECODE requirement. The PYTHONDONTWRITEBYTECODE part only works because of an environment accident.
- An implementation that follows R3 to the letter and hard-excludes host vars fails R5 unless it hardcodes `"1"`. So a spec-pure solution has to guess a magic constant or break R3 the way the reference does.
- Keyed restore vs snapshot restore (item 3): only snapshot restore passes.

## 4. Realism

- Not in click in any version I know of. No `env_reset` in 8.5.0. Nothing similar in 8.x `testing.py`.
- Not a bug fix. It is a new feature.
- A pallets maintainer would most likely reject it. The same effect is already a one-liner: `runner.invoke(cli, env={k: None for k in os.environ})`, or `monkeypatch.delenv`. Clearing the real `os.environ` in-process is also dangerous. It removes `PATH`, `HOME`, `LANG`/`LC_*`, `TERM`, `COLUMNS`, and on Windows `SYSTEMROOT`. That breaks `click.edit`, `click.launch`, `get_app_dir`, locale/encoding detection and any subprocess, and it is not thread-safe. The name copies sudo's `env_reset` but does a different thing (sudo keeps a whitelist).
- `task.toml` keywords say "additive" and the requirement wording is fine, but the motivation is weak.

## 5. Test strength (wrong implementations that would pass)

1. **Hardcoding** `PYTHONDONTWRITEBYTECODE="1"` in reset mode passes everything, as does copying *any* chosen host var. Nothing checks that the reset is complete beyond the specific `HOST_*` names the tests set.
2. **Rebinding `os.environ`** (`os.environ = {...}`, then putting the original object back) instead of mutating it. All tests read through `os.environ.get`, so they pass. But `putenv`/`unsetenv` never run, so subprocesses still see the host env, which defeats the whole point. No test spawns a subprocess or checks `os.environ` identity.
3. **Whitelist leak**: an implementation that keeps `PATH`, `HOME` etc. "for safety" passes, because only the test's own `HOST_*` vars are checked.
4. `None` handling in reset mode is not tested at all (raise, drop, or store `"None"`).
5. `test_r1_make_env_accepts_env_reset_kwarg` is close to useless: `isinstance(env, dict) or hasattr(env, "get")`.
6. `test_r6_invoke_reset_true_restores_environ_on_system_exit` exists in the file but **is not in `fail_to_pass.json`** (21 tests vs 20 ids; `task.toml` says `fail_to_pass_count = 20`). It runs but is never graded.
7. `mutation_score = 0.7097` in `task.toml` confirms about 29% of mutants survive.

## 6. Verdict: **FIX**. Score **4/10**

Proposed edits:

**instruction.md**
- Replace R5 with: *"R5: When `env_reset=True`, the environment built by `make_env` always contains `PYTHONDONTWRITEBYTECODE="1"`. CliRunner adds this constant itself and does not read it from the host. Values from `self.env` and then from `env`/`overrides` take precedence over it, in that order."* Or delete R5 and the two R5 tests entirely, which is cleaner.
- Add to R3: *"`make_env(env_reset=True)` returns the complete environment for the command. Keys that come only from the host `os.environ` must not appear in the returned mapping, not even with a `None` value. Entries whose value is `None` are omitted."*
- Replace the end of R6 with: *"...and after `invoke` returns (also if the command raises an exception or calls `sys.exit`), `os.environ` is restored to exactly the state it had before `invoke`, discarding any changes the command made."*
- Remove "starting from an empty state" from R3 (it leaks the implementation). Keep the observable requirement.

**solution.patch**: replace the host copy with `rv: dict[str, str | None] = {"PYTHONDONTWRITEBYTECODE": "1"}` so the reference satisfies R3.

**tests**
- Add `"tests/test_feature_cli_runner_env_reset.py::test_r6_invoke_reset_true_restores_environ_on_system_exit"` to `fail_to_pass.json`, and set `fail_to_pass_count = 21`.
- Add a test with `monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)` that still expects `"1"`. This catches environment-dependent references.
- Add a subprocess test that catches the rebinding implementation:
  ```python
  def test_r6_reset_visible_to_subprocess(monkeypatch):
      monkeypatch.setenv("SUBPROC_HOST", "leak")
      @click.command()
      def cli():
          import subprocess, sys
          out = subprocess.run([sys.executable, "-c",
              "import os;print(os.environ.get('SUBPROC_HOST','unset'))"],
              capture_output=True, text=True).stdout
          click.echo(out.strip())
      assert CliRunner().invoke(cli, env_reset=True).output == "unset\n"
  ```
- Add a reset-completeness test: `assert set(runner.make_env(env_reset=True)) <= {"PYTHONDONTWRITEBYTECODE"}` for a runner with empty `env`.
- Rename `test_r2_make_env_default_false_inherits_host_env` to `test_r2_make_env_default_returns_overrides_only`, and replace the `isinstance/hasattr` check in `test_r1_make_env_accepts_env_reset_kwarg` with a real equality check.
