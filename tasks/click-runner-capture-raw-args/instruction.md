# Record the argv passed to CliRunner.invoke

Test authors need the exact argument list a command saw, after `CliRunner.invoke` normalizes and coerces arguments, for asserting argument-handling behavior without reimplementing expansion logic.

## Requirements

- `R1.` For every `Result` returned by `CliRunner.invoke`, `result.args` is a `list` of `str` values equal, in order, to the final argv handed to the command. If `args` is `None`, an empty string, or an empty sequence, `result.args` must be `[]`.
- `R2.` Non-string items in the supplied `args` are converted with `str()`. For example, invoking with `[1, 2]` makes `result.args == ["1", "2"]`.
- `R3.` When `invoke` is called with `record_args=False`, `result.args` is `None`, regardless of whether the command succeeds, returns a nonzero exit, or raises a caught exception.
- `R4.` `result.args` is independent of captured output. It must not include the program name and must not be affected by `result.output`, `result.stdout`, or `result.stderr`.
- `R5.` Quoting or escaping performed by the caller or the shell is not undone and not re-applied. If `args` is the string `"--name 'a b'"`, `result.args == ["--name", "a b"]`. If `args` is the sequence `["--name", "a b"]`, `result.args` is exactly `["--name", "a b"]`.
- `R6.` When `invoke` returns a `Result` after `SystemExit` or a caught exception during parsing, `result.args` still contains the fully resolved argv that was attempted before the command was called.

## Public interface

- `click.testing.CliRunner.invoke` gains a new keyword argument: `record_args: bool = True`.
- `click.testing.Result` gains an attribute: `args: list[str] | None`.
- `click.testing.Result.__init__` gains a trailing parameter: `args: list[str] | None = None`.
- Existing parameters, defaults, and behavior of `invoke` remain otherwise unchanged.

## Examples

```python
import click
from click.testing import CliRunner

@click.command()
@click.argument("value")
def cli(value):
    click.echo(value)

runner = CliRunner()

result = runner.invoke(cli, ["3"])
assert result.args == ["3"]

result = runner.invoke(cli, [3])
assert result.args == ["3"]

result = runner.invoke(cli, [], record_args=False)
assert result.args is None

try:
    runner.invoke(cli, ["ok"], catch_exceptions=False)
except Exception:
    pass
# No Result is returned when an exception is re-raised.
```

## Constraints

- Existing public behavior must not change except as stated in this document.
- All existing tests must keep passing.
- Do not modify existing tests.
- No new dependencies may be added.
- `Result.args` must be available on every `Result` object, even when `record_args=False` (`args` is `None` in that case).
- The newly recorded `args` value must not alter any existing `Result` attributes or command execution behavior.
