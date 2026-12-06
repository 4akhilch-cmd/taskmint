# Multi-Error Validation Collection Mode with `MultiUsageError`

## User need

By default, Click aborts parsing on the very first unknown option, invalid type, missing required parameter, or callback error, forcing users of complex CLIs to fix problems one invocation at a time. Developers need an opt-in context mode that collects all parser, parameter, composite-type, callback, and extra-argument usage errors in a single pass while preserving eager `--help` short-circuiting, prompt safety, and single-error compatibility. Adding `Context(collect_errors=...)` and `click.MultiUsageError` delivers deterministic multi-error reporting across Click.

## Public interface

- **`click.Context(..., collect_errors: bool | None = None)`**:
  - New optional boolean parameter and `collect_errors: bool` attribute defaulting to `False` on root contexts and inheriting `parent.collect_errors` when `None` on child contexts.
- **`click.MultiUsageError(errors: collections.abc.Sequence[UsageError], ctx: Context | None = None)`** (exported at `click.MultiUsageError` and `click.exceptions.MultiUsageError`; subclasses `click.UsageError`, `exit_code = 2`):
  - `errors: tuple[UsageError, ...]` — immutable tuple of collected `UsageError` instances in order.
  - `ctx: Context | None` — `ctx` if given, else `errors[0].ctx`.
  - `format_message() -> str` — formatted summary header plus indented bullet lines.
  - `show(file: IO[Any] | None = None) -> None` — prints usage and help hint once, then the formatted error block.

## Requirements

**R1. Default behavior, inheritance, and `Context.to_info_dict()`.**
- `Context.collect_errors` defaults to `False` on a root context, inherits `parent.collect_errors` when `None` on child contexts (including `Group` subcommands and `chain=True`), and may be explicitly overridden with `True` or `False` per child context.
- `Context.to_info_dict()` includes `"collect_errors": True` when `collect_errors` is enabled and omits the key when `False`, preserving existing `to_info_dict()` output.
- When `collect_errors` is `False`, all Click parsing and exception behavior remains unchanged.

**R2. Error-count raising semantics (`0` / `1` / `>= 2`).**
When `collect_errors=True` (and `resilient_parsing=False`):
- `0` collected errors: the command executes normally.
- Exactly `1` collected error: raises that original `UsageError` subclass instance unchanged (e.g. `NoSuchOption`, `BadOptionUsage`, `BadParameter`, `MissingParameter`, `BadArgumentUsage`, or `UsageError`)—never wrapped in `MultiUsageError`.
- `2` or more collected errors: raises `click.MultiUsageError(errors, ctx=ctx)`.

**R3. Eager options short-circuit cleanly.**
- Eager options (including `--help`, `--version`, and custom `is_eager=True` options whose callbacks call `ctx.exit()`) still execute before non-eager parameters and exit cleanly even when unknown options, bad values, missing required parameters, or extra arguments are also present in `argv` (e.g. `["--unknown", "--port", "bad", "--help"]` prints help and exits with code `0`).

**R4. Non-aborting parser recovery and mixed short-option clusters.**
When `collect_errors=True`:
- Parser errors—`NoSuchOption` (including fuzzy suggestions), `BadOptionUsage` (missing option argument(s) or unexpected `=value` on a flag), and `BadArgumentUsage` (partially supplied fixed-`nargs` argument)—are recorded in left-to-right `argv` order without aborting parsing of subsequent tokens.
- Mixed short-option clusters such as `-xvy` (where `-v` is valid and `-x`, `-y` are unknown) record `NoSuchOption` for `-x`, still apply valid `-v`, and record `NoSuchOption` for `-y` in cluster order; valid value-taking short options inside a mixed cluster still consume their argument(s) or record `BadOptionUsage` if missing.
- When a multi-value option (`nargs > 1`) records `BadOptionUsage` because fewer than `nargs` values remain, it still consumes its attached value (`--opt=value`, or the rest of a short-option cluster such as `-q1`) and any following non-option tokens up to its `nargs`; those tokens are not re-parsed as options and are not reported as unexpected extra arguments.
- When an option or argument already recorded a parser `BadOptionUsage` or `BadArgumentUsage` for missing values, do not emit a duplicate `MissingParameter` for that same parameter.
- Respects `--` end-of-options sentinel, `ignore_unknown_options`, and `token_normalize_func`.

**R5. Parameter error recovery, callback safety, and feature-switch preservation.**
- When a parameter's type conversion or required check raises a `UsageError`, record the error, skip calling that parameter's `callback`, and continue validating remaining parameters.
- When a parameter's `callback` itself raises a `UsageError` (including via `ctx.fail(...)`), record it and continue validating remaining parameters. Non-`UsageError` exceptions (`Exit`, `Abort`, `RuntimeError`, etc.) propagate immediately.
- For feature-switch options sharing a destination name, a failing option must not overwrite a valid winning option's value or `ParameterSource`, nor corrupt slot arbitration.

**R6. Per-occurrence `multiple=True`, multi-token `nargs`, and per-slot `Tuple` collection.**
- For `multiple=True` options (and non-composite `nargs > 1` or `nargs = -1` parameters), every failing occurrence/token records its own `BadParameter` (bound to `param` and `ctx`) in occurrence/token order instead of stopping at the first failure.
- For `click.Tuple`, when `ctx is not None and ctx.collect_errors` is `True` and input length matches `Tuple.arity`, every slot is validated in declaration order and each failing slot records its own `BadParameter` (wrong input length still fails with Click's length `BadParameter`). Combining `multiple=True` with `Tuple` collects all failing slots across all occurrences in occurrence-then-slot order.
- The same collection applies when `Parameter.type_cast_value(ctx, value)` or `Tuple.convert(value, param, ctx)` is called directly with `ctx.collect_errors` true: exactly one failing element/slot raises that single `BadParameter`; two or more raise `MultiUsageError` whose `errors` are those `BadParameter`s in order. Unbound errors are bound to `ctx` and `param`; errors that already carry their own `ctx`/`param` keep them.

**R7. Extra arguments and prompt suppression.**
- When unexpected extra positional arguments remain (and `not ctx.allow_extra_args`), Click's standard extra-argument `UsageError` (`"Got unexpected extra argument ({args})"` / `"Got unexpected extra arguments ({args})"`) is appended to the collected errors.
- Once at least one error has been collected (from the parser or an earlier parameter), any subsequent `prompt=True` / `prompt="..."` option skips interactive prompting (preventing stdin deadlocks); if required and missing a value, it records `MissingParameter` without prompting, otherwise it skips cleanly. With zero prior errors, prompting works normally.

**R8. `resilient_parsing=True` and `standalone_mode`.**
- When `ctx.resilient_parsing=True` (including `ShellComplete`), all errors are suppressed even when `collect_errors=True`.
- Under `standalone_mode=False`, `MultiUsageError` (for `>= 2` errors) or the single `UsageError` propagates directly; under `standalone_mode=True` (`CliRunner` default), Click prints to stderr and exits with code `2`.

**R9. `MultiUsageError` validation and formatting.**
- `MultiUsageError(errors, ctx=None)` raises `ValueError("MultiUsageError requires at least one error.")` when `errors` is empty, and `TypeError` if any item is not a `UsageError`.
- `format_message()` returns:
  ```text
  Multiple usage errors (N):
    - <error_1.format_message()>
    - <error_2.format_message()>
  ```
  where `N = len(self.errors)` and each bullet uses two leading spaces before `- `.
- `show(file=None)` emits `Usage:` and `Try '<command> <help_opt>' for help.` once (when `ctx` is present), followed by `Error: Multiple usage errors (N):` and the indented bullets.

**R10. Deterministic error ordering.**
Collected errors are always ordered in three phases:
1. Parser errors in left-to-right `argv` (and short-cluster) order;
2. Parameter validation errors in Click's parameter processing order (eager first, then invocation order, then uninvoked parameters in declaration order; within a parameter, occurrence order and slot/token order);
3. Unexpected extra-arguments error last.

## Examples

### 1. Collecting parser, type, missing-option, and extra-argument errors in one pass
```python
import click
from click.testing import CliRunner

@click.command(context_settings={"collect_errors": True})
@click.option("--port", type=int)
@click.option("--host", required=True)
@click.option("-v", is_flag=True)
def serve(port, host, v):
    click.echo(f"{host}:{port}")

runner = CliRunner()
res = runner.invoke(serve, ["-xvy", "--port", "abc", "extra"])
assert res.exit_code == 2
assert res.output.count("Usage:") == 1
assert "Error: Multiple usage errors (5):" in res.output
assert "  - No such option '-x'." in res.output
assert "  - No such option '-y'." in res.output
assert "  - Invalid value for '--port': 'abc' is not a valid integer." in res.output
assert "  - Missing option '--host'." in res.output
assert "  - Got unexpected extra argument (extra)" in res.output

# Eager --help still short-circuits cleanly despite invalid args.
help_res = runner.invoke(serve, ["--unknown", "--port", "abc", "--help"])
assert help_res.exit_code == 0 and "Usage:" in help_res.output
```

### 2. Single-error passthrough, `Tuple`/`multiple` collection, and prompt suppression
```python
import pytest
import click
from click.testing import CliRunner

@click.command(context_settings={"collect_errors": True})
@click.option("--pair", type=(int, click.Choice(["a", "b"])), multiple=True)
@click.option("--token", prompt="Token", required=True)
def cmd(pair, token):
    pass

# Single error passes through as the original UsageError subclass.
with pytest.raises(click.BadParameter):
    cmd.main(["--pair", "bad", "a", "--token", "secret"], standalone_mode=False)

# Multiple slot failures suppress interactive prompt and raise MultiUsageError.
with pytest.raises(click.MultiUsageError) as exc_info:
    cmd.main(["--pair", "bad", "z"], standalone_mode=False)
assert len(exc_info.value.errors) == 3  # 2 Tuple slot errors + MissingParameter for --token
```

## Constraints

- Preserve existing Click public behavior except where specified above.
- All existing tests in `/app/tests` must pass unmodified.
- No new dependencies; emit no warnings under pytest (`-W error`).
