# Test Gaps Closed (`CRITIQUE_R4.md` Item 12)

Summary of new feature tests added to `tasks/*/tests/feature/test_feature_*.py` to close the known test gaps listed in `review/briefs/TESTGAPS.md`. No `instruction.md` or `solution/solution.patch` files were edited.

Every new test was verified against a clean copy of `work/click-base` (`cf19179`):
- **FAILS** on the base commit (`cf19179`).
- **PASSES** after applying the task's `solution/solution.patch` (all existing feature tests also remain green).
- **CATCHES** the targeted defective implementation when tested against injected adversarial mutations.

---

## 1. `click-cli-runner-env-reset`

File: `tasks/click-cli-runner-env-reset/tests/feature/test_feature_cli_runner_env_reset.py` (15 -> 17 tests)

| Test added | Rule | Why |
|---|---|---|
| `test_r5_invoke_reset_true_visible_to_subprocess` | R5 (and R6) | Spawns a child Python process (`subprocess.run([sys.executable, ...])`) inside `runner.invoke(..., env={"SUBPROC_SET": "yes"}, env_reset=True)` and asserts the subprocess sees `SUBPROC_HOST=unset` and `SUBPROC_SET=yes`, then spawns the same probe after `invoke` returns to verify OS-level restoration (`leak unset`). Catches implementations that rebind `os.environ = {...}` in Python without updating the C-level process environment via `putenv`/`unsetenv`. |
| `test_r6_invoke_reset_true_restores_environ_on_uncaught_exception` | R6 | Runs `runner.invoke(..., catch_exceptions=False, env_reset=True)` on a command that mutates `os.environ` and raises `RuntimeError`, asserting the exception propagates and `dict(os.environ)` is restored verbatim afterwards. Previously only caught exceptions (`catch_exceptions=True`) were tested. |

- Base commit (`cf19179`): 2/2 new tests failed.
- Reference patch: 17/17 passed.

---

## 2. `click-prompt-auto-strip-whitespace`

File: `tasks/click-prompt-auto-strip-whitespace/tests/feature/test_feature_prompt_auto_strip_whitespace.py` (19 -> 22 tests)

| Test added | Rule | Why |
|---|---|---|
| `test_r2_auto_strip_strips_unicode_and_control_whitespace` | R2 | Verifies stripping of non-breaking space (`\u00a0`) and form feed (`\x0c`) via `CliRunner` input, and leading/trailing `\n` alongside `\u00a0`/`\x0c` via Click's `visible_prompt_func` hook. Catches naive `.strip(" \t")` implementations. |
| `test_r4_default_value_not_stripped` | R4 (and R2) | Uses `default="  fallback  "` with omitted `auto_strip` (effective `True`) and verifies both whitespace-only input (`" \t\u00a0\x0c \n"`, which fails on base Click) and empty input (`"\n"`) return `"  fallback  "` verbatim without stripping the default value. |
| `test_r5_hide_input_confirmation_omitted_preserves_and_explicit_true_strips` | R5 (and R6) | Tests `hide_input=True, confirmation_prompt=True` with `auto_strip` omitted (must preserve padding and reject `"  s1  "` vs `"s1"` as a mismatch before accepting `"  s1  "` vs `"  s1  "`) alongside `hide_input=True, confirmation_prompt=True, auto_strip=True` (must strip and accept `"  s2  "` vs `"s2"` as `"s2"`, also guaranteeing failure on base commit). |

- Base commit (`cf19179`): 3/3 new tests failed.
- Reference patch: 22/22 passed.

---

## 3. `click-echo-truncate-width`

File: `tasks/click-echo-truncate-width/tests/feature/test_feature_echo_truncate_width.py` (42 -> 49 collected test cases; +4 test functions)

| Test added | Rule | Why |
|---|---|---|
| `test_r7_secho_width_below_three_raises[2, 1, 0, -5]` | R7 (and public interface) | Parametrized over `width` in `[2, 1, 0, -5]`; asserts `click.secho(..., fg="green", file=buf, max_width=width, color=True)` raises `ValueError("max_width must be at least 3.")` without writing anything to `buf`. Previously only `click.echo` was tested for `max_width < 3`. |
| `test_r3_echo_ansi_at_max_width_three` | R3 (with R2, R5) | Tests ANSI-styled lines at the minimum `max_width=3`: a styled string longer than 3 (`"abcdef"`) keeps all escape sequences in order with 0 retained visible characters plus `"..."` (accepting either `"\033[32m...\033[0m\n"` or `"...\033[32m\033[0m\n"` so the test does not over-constrain the `keep == 0` leading-escape ordering not mandated by `instruction.md`), outputs `"...\n"` with `color=False`, and leaves an exact-width 3-character styled line (`"abc"`) untruncated as `"\033[32mabc\033[0m\n"`. |
| `test_r3_echo_ansi_followed_by_plain_text` | R3 | Tests a styled prefix followed by unstyled trailing text (`click.style("abc", fg="red") + "defghijklmnop"`, `max_width=8, color=True`) producing `"\033[31mabc\033[0mde...\n"`. Covers post-ANSI plain-text truncation (untested previously because all ANSI tests ended in `\033[0m`). |
| `test_r1_echo_and_secho_docstrings_document_max_width` | R1 (and docstring constraint) | Verifies both `click.echo.__doc__` and `click.secho.__doc__` exist and mention `"max_width"`, closing the untested docstring requirement in `instruction.md`. |

- Base commit (`cf19179`): 7/7 new test cases failed.
- Reference patch: 49/49 passed.

---

## 4. `click-choice-normalization-hint`

File: `tasks/click-choice-normalization-hint/tests/feature/test_feature_choice_normalization_hint.py` (28 -> 30 tests)

| Test added | Rule | Why |
|---|---|---|
| `test_r1_to_info_dict_unchanged` | R1 (and constraint) | Verifies `Choice.to_info_dict()` returns the exact unchanged dict (`{"param_type": "Choice", "name": "choice", "choices": ("develop", "deploy"), "case_sensitive": True}`) whether `suggest` is omitted, `False`, or `True` (and does not add a `"suggest"` key). |
| `test_r3_suggestion_suffix_uses_gettext` | R3 | Monkeypatches `click.types._` and `gettext.gettext` with a spy prefixing `"[i18n]"` and verifies the `"Did you mean ..."` template string (uninterpolated, without the literal choice name) passes through `gettext` and its translated result appears in `get_invalid_choice_message(...)`. |

- Base commit (`cf19179`): 2/2 new tests failed.
- Reference patch: 30/30 passed.

---

## 5. `click-path-extension-metavar`

File: `tasks/click-path-extension-metavar/tests/feature/test_feature_path_extension_metavar.py` (24 tests, unchanged)

- Audited `instruction.md`, `solution/solution.patch`, and `test_feature_path_extension_metavar.py`. All specified rules (R1–R8) are already covered (25/25 mutation score) and verified passing on the reference patch (24/24 passed). The items noted in `CRITIQUE_R4.md` item 12 for this task (`extensions=[]`, `dir_okay=True`, uppercase metavar display casing) are unspecified in `instruction.md`, so no tests were added for them per the rule never to assert behaviour absent from `instruction.md`.

---

## Follow-up note

Per the brief's edit-scope constraint ("Only edit `tasks/*/tests/feature/*.py` and write `review/TESTGAPS_DONE.md`. Do not commit."), `tasks/*/tests/fail_to_pass.json`, `tasks/*/task.toml`, and `evidence/mutation/*.json` were not modified and should be refreshed by the pipeline/calibration step when packaging these updated test suites.
