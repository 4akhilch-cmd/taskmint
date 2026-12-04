# Review: click-runner-capture-raw-args

Files reviewed: `instruction.md`, `solution/solution.patch`, `tests/feature/test_feature_runner_capture_raw_args.py` (23 tests), `tests/fail_to_pass.json` (23 ids, matches the file), `task.toml`, `environment/Dockerfile`. I probed base behaviour by running `CliRunner.invoke` with non-`str` argv items on the installed click 8.5.0.

## 1. Spec completeness (most important)

| # | Test line(s) | What the spec is missing |
|---|---|---|
| 1 | `test_r2_non_string_items_converted`: `invoke(cli, [1, 2])` → `result.args == ["1", "2"]`, and `test_r2_non_string_mixed_with_strings`: `["--n", 5, 7]` → `["--n", "5", "7"]` | **The spec never says whether the *command* receives the `str()`-converted values.** R1 says `result.args` equals "the final argv handed to the command", which implies the command gets strings. But the constraints say the feature "must not alter … command execution behavior". **On base click, `invoke(cli, [3])` crashes with `TypeError("object of type 'int' has no len()")`** (I verified it: exit 1). The reference converts *before* calling `main`, so `[3]` now **runs successfully**. That is a change in execution behaviour, which the spec forbids and then requires in the same document. Two readings are equally valid: (a) convert only for recording and leave execution alone (follows the constraint), or (b) convert and pass the result on (follows R1 and the reference). The tests only check `result.args`, never `exit_code`, so both pass. That's why the spec is incoherent rather than "wrong". |
| 2 | (untested; regression) | **`bytes` argv items.** Base click accepts `invoke(cli, [b"abc"])`: the command receives `'abc'` (verified, exit 0). The reference applies `str()` to every item, so the command now receives **`"b'abc'"`**. That is a silent regression in existing public behaviour, and it happens **even with `record_args=False`** because the conversion isn't gated. R2 ("converted with `str()`") literally requires this regression. Nothing tests it. |
| 3 | `test_r6_args_on_parse_error`, `test_r6_args_on_missing_argument_error` | R6 says "the fully resolved argv that was attempted before the command was called". "Fully resolved" and the summary's phrase "without reimplementing expansion logic" suggest some kind of **expansion** (glob/`~`/env expansion, like click's Windows `_expand_args`). The reference does nothing beyond `shlex.split` + `str()`. The tests only ever expect the input echoed back. An agent that adds expansion would fail on Windows-style inputs. Say "no expansion is performed". |
| 4 | `test_r1_args_is_list_of_str`: `isinstance(result.args, list)` | Covered by R1 ("is a `list`"). OK. Tuples and generators as input (both work on base; verified) aren't mentioned. A generator can only be iterated once, so an implementation that records by iterating `args` before passing it on breaks generator input. Untested. |
| 5 | Title: "Record the argv" / folder name `capture-raw-args` | The folder says **raw** args, but the spec requires the **normalized** args (`shlex.split` + `str()`). That's a contradiction in naming, not in the assertions. |

The `Result.__init__` tests (`runner=None`, keyword `args=`) match the stated public interface. OK.

## 2. Solution leakage

Low. The spec doesn't name internals. "after `CliRunner.invoke` normalizes and coerces arguments" hints where to hook in, but that is unavoidable.

## 3. Alternative-solution fairness

Good for the tests as written. Everything is black-box through `invoke`/`Result`. These would all pass:
- exposing `args` as a property backed by another field,
- making the `Result` parameter keyword-only,
- recording inside `isolation()`.

The unfairness is in the **spec**, not the tests (item 1): a careful agent that keeps execution unchanged gets full marks too, so the task doesn't measure what it claims.

## 4. Realism

- Not in click. `Result` has no `args` attribute (I verified the `inspect.signature` of `Result.__init__` on 8.5.0).
- It is a feature, not a bug fix. However, the hidden part of the reference (coercing non-`str` argv so `[3]` works) is arguably a **bug fix or behaviour change** smuggled into an "additive" task.
- **A maintainer would very likely reject it.** The test author already has `args` in hand. The only non-trivial information `result.args` adds is `shlex.split(args)` for string input, which is one stdlib call. `record_args=False` exists only to opt out of storing a short list of strings and has no real use case. Pallets is conservative about growing `CliRunner`'s API surface, and this adds a parameter plus an attribute for something test code can trivially compute.
- `task.toml`: `mutation_score = 1.0` is suspicious for such shallow tests. Most likely the mutants were generated only inside the ~6 added lines, which says nothing about missing behaviour (see section 5).

## 5. Test strength (wrong implementations that would pass)

1. **Not passing converted args to the command** (record only) passes. So does passing them on (the reference). Execution behaviour for non-`str` args is never asserted (no `exit_code`/`output` check in either R2 test).
2. **Converting `bytes` with `str()`** (the reference's own regression, item 2) passes. So would `os.fsdecode`. Untested.
3. **Recording before `shlex.split`.** Caught by `test_r5_string_args_split_like_shell`. Good.
4. **`record_args=False` still changing execution** (the conversion runs anyway) isn't checked.
5. **R6 adds no strength.** The argv is known before `main` is called, so any implementation that computes `result.args` up front trivially satisfies all four R6 tests. `test_r4_args_excludes_program_name` (`"cli" not in result.args`) is equally trivial.
6. **Aliasing**: storing the same list object passed to `main`. Click's `main` copies (`list(args)`), so it's harmless today, and it isn't tested if that ever changes.

## 6. Verdict: **REJECT**. Score **3/10**

The feature has almost no value over what the test author already holds, and the reference introduces an undocumented execution-behaviour change: `int` args now work and `bytes` args are now corrupted into `"b'…'"`. That contradicts the task's own constraints. If the generator wants to keep it anyway, these are the minimum fixes:

**instruction.md**
- Decide the execution semantics explicitly. Either *"The command receives exactly the list recorded in `result.args`; non-`str` items are converted with `str()`, except `bytes`/`bytearray`, which are decoded with `os.fsdecode`"* (and remove the "must not alter command execution behavior" constraint), **or** *"Conversion applies only to the recorded copy; the command receives `args` exactly as before."*
- R6: replace "fully resolved argv" with *"the argv after `shlex.split` (for string input) and item conversion; no globbing, `~` or environment-variable expansion is performed"*.
- Rename the task to `click-runner-record-args` ("raw" is wrong).

**solution.patch**: special-case `bytes`/`bytearray` (or skip conversion for them) so `invoke(cli, [b"abc"])` keeps working. Gate the conversion according to whichever semantics the spec chooses.

**tests**
```python
def test_r2_command_receives_converted_args():
    @click.command()
    @click.argument("n", type=int)
    def cli(n):
        click.echo(n + 1)
    r = CliRunner().invoke(cli, [41])
    assert r.exit_code == 0 and r.output == "42\n"   # pins the chosen semantics

def test_bytes_args_still_work():
    @click.command()
    @click.argument("v")
    def cli(v):
        click.echo(v)
    r = CliRunner().invoke(cli, [b"abc"])
    assert r.output == "abc\n"
    assert r.args == ["abc"]

def test_generator_args():
    r = CliRunner().invoke(_make_cli(), (x for x in ["g"]))
    assert r.output == "g\n" and r.args == ["g"]
```
Drop or merge the trivial R6/R4 tests so partial credit reflects the real behaviour.
