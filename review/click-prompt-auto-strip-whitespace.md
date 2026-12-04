# Review: click-prompt-auto-strip-whitespace

Files reviewed: `instruction.md`, `solution/solution.patch`, `tests/feature/test_feature_prompt_auto_strip_whitespace.py` (17 tests), `tests/fail_to_pass.json` (17 ids), `task.toml`, `tests/test.sh`. Upstream behaviour checked against the installed click 8.5.0 `termui.py`/`core.py`.

## 1. Spec completeness (most important)

The spec mostly covers what the tests assert. Gaps:

| # | Test line(s) | What the spec is missing |
|---|---|---|
| 1 | `test_r3_auto_strip_false_fails_choice_match`: `assert "Error: '  foo  ' is not one of 'foo', 'bar'." in result.output` and `assert "VAL:foo:END" in result.output` | This checks an exact existing click error string and relies on the existing "re-prompt after a conversion error" loop. Neither is stated. It's acceptable because both are unchanged upstream behaviour, but the test breaks if the agent changes how errors are formatted. The constraint "existing public behavior must not change" only covers this implicitly. |
| 2 | `test_r6_confirmation_prompt_mismatch_when_auto_strip_false`: `assert "Error: The two entered values do not match." in result.output` | Same situation: an existing exact string that the spec never mentions. |
| 3 | `test_r4_auto_strip_false_whitespace_only_keeps_spaces`: `assert "VAL:   :END" in result.output` (with `default="fallback"`) | R4 only covers the `auto_strip=True` case. The spec never says that with `auto_strip=False` a whitespace-only input counts as **non-empty** and wins over `default`. You can infer it from R3 + existing behaviour, but it should be stated because this test's whole purpose is that edge case. |
| 4 | `test_r6_confirmation_prompt_auto_strip_true_matches`: input `"  secret123  \nsecret123  \n"` | R6 says the rule "applies to the confirmation prompt input". It doesn't say that the **comparison** is between the two stripped values. An implementation could strip only the returned value and compare raw inputs. The test assumes stripped-vs-stripped. |
| 5 | (untested) | The spec doesn't say whether `default` is stripped (e.g. `default="  x  "`), or whether `Option(prompt=True)` / `prompt_for_value` should pass `auto_strip` or expose it. Today `Option.prompt_for_value` (core.py ~L3504) calls `prompt(...)` without `auto_strip`, so with the reference **every option prompt now strips by default**. That is a big behaviour change the spec never mentions. |
| 6 | (spec contradiction) | The public-interface block says the implementation signature must be `auto_strip: bool = True`. With a literal `True` default, R5 can't be implemented, because explicit `auto_strip=True` can't be told apart from the default when `hide_input=True`. The reference uses a private sentinel `_AUTO_STRIP_DEFAULT` with `# type: ignore`, which contradicts the interface the spec tells the agent to write. |

## 2. Solution leakage

Mild to moderate:
- R2 says "(via `val.strip()`) prior to checking whether the input is empty and before type conversion or `value_proc` execution". That is the patch in one sentence: put `value = value.strip()` right after `prompt_func(...)` and before `if value:`.
- R6 tells the agent to repeat this for `value2`, which is the second hunk.
- No private helper names leak. The sentinel is **not** mentioned, and the interface actually points away from it.

## 3. Alternative-solution fairness

Good. All tests are black-box through `CliRunner.invoke(..., input=...)` and look only at `result.output`/`exit_code`. Other designs pass, e.g. `auto_strip: bool | None = None`, a sentinel, or stripping inside `prompt_func`. Small risk: tests use `in result.output` with the existing error strings, so an agent that rewords error messages would fail. That is acceptable.

## 4. Realism

- Not in click in any version I know of. 8.5.0 has no `auto_strip` and `prompt()` never strips. `confirm()` already does `.lower().strip()` (termui.py L330), which is a reasonable precedent.
- Not a bug fix. It is an intentional behaviour change (`task_type = "behaviour_change"`).
- **I doubt a maintainer would accept the default.** Making stripping the default changes existing behaviour for every `click.prompt` call and, through `Option.prompt_for_value`, for every `@click.option(prompt=True)`. Pallets usually refuses silent default changes in a minor release. An opt-in `auto_strip=False` default, or a deprecation cycle, is what would realistically land. The `hide_input` exception shows the generator knew the change was risky (passwords with spaces). The magic default that depends on another argument is also not a pattern click uses.

## 5. Test strength (wrong implementations that would pass)

1. **R5 is completely untested.** Lines 169–171 of the test file are blank where a `test_r5_hide_input_defaults_to_no_strip` test obviously used to be. An implementation that ignores R5 (strips hidden input by default too) passes all 17 tests. That is exactly what you get by following the stated signature `auto_strip: bool = True`. The instruction's own third example (`secret -> "  secret  "`) is not checked.
2. Stripping the `default` value as well (`default="  x  "` → `"x"`) is not caught.
3. Stripping option prompts vs not (`@click.option("--name", prompt=True)`) is not checked either way.
4. Only spaces and `\t` are used. `.strip(" \t")` passes, though R2 says `str.strip()` (which also strips `\r`, `\x0b`, `\x0c`, NBSP and other Unicode whitespace). No test uses e.g. `"\u00a0alice\u00a0"` or `"\x0c"`.
5. With `auto_strip=False`, int/float conversion already tolerates surrounding whitespace, so a typed (non-Choice) prompt can't tell stripping apart from not stripping. Fine as is, but don't add such tests expecting a difference.
6. `mutation_score = 0.8333`, so about 17% of mutants survive. The R5 gap above explains most of them.

## 6. Verdict: **FIX**. Score **6/10**

Proposed edits:

**instruction.md**
- Change the public interface to match R5:
  `auto_strip: bool | None = None` with the docstring "*`None` (default) means `True`, unless `hide_input=True`, in which case it means `False`.*" Then update R1/R5 to match. Alternatively keep `bool = True` in the overloads but say explicitly that the implementation must be able to detect whether the argument was passed.
- Add to R4: *"When `auto_strip` is `False`, a whitespace-only input is non-empty and is returned as-is even if `default` is set."*
- Add to R6: *"The primary and confirmation inputs are both stripped (if applicable) before they are compared."*
- Add: *"`default` is never stripped. `Option` prompts (`@click.option(..., prompt=True)`) use `prompt()`'s default `auto_strip` behaviour."* (Or say they are unaffected, and change the patch to match.)
- Replace "(via `val.strip()`) prior to checking whether the input is empty" with the observable requirement: *"stripped of leading/trailing whitespace as defined by `str.strip()`; the stripped value is what is checked for emptiness, compared with the confirmation, converted, and returned."*

**tests** (add to the file and to `fail_to_pass.json`):
```python
def test_r5_hide_input_defaults_to_no_strip():
    @click.command()
    def cli():
        click.echo(f"VAL:{click.prompt('Secret', hide_input=True)}:END")
    r = CliRunner().invoke(cli, input="  my_secret  \n")
    assert r.exit_code == 0 and "VAL:  my_secret  :END" in r.output

def test_r5_hide_input_confirmation_defaults_to_no_strip():
    @click.command()
    def cli():
        click.echo(f"VAL:{click.prompt('P', hide_input=True, confirmation_prompt=True)}:END")
    r = CliRunner().invoke(cli, input=" s \n s \n")
    assert "VAL: s :END" in r.output

def test_r2_strips_unicode_whitespace():
    @click.command()
    def cli():
        click.echo(f"VAL:{click.prompt('N')}:END")
    r = CliRunner().invoke(cli, input="\u00a0\x0calice\u00a0\n")
    assert "VAL:alice:END" in r.output

def test_default_value_not_stripped():
    @click.command()
    def cli():
        click.echo(f"VAL:{click.prompt('N', default='  d  ')}:END")
    r = CliRunner().invoke(cli, input="\n")
    assert "VAL:  d  :END" in r.output
```
Plus one test that pins down the `@click.option(prompt=True)` behaviour, whichever way the spec decides it. Update `fail_to_pass_count`.
