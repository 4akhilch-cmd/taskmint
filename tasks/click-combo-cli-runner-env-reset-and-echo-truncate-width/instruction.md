# Two changes in one: Support Isolated Environment Execution in CliRunner; Add a `max_width` truncation option to echo

This task ships two independent features of the same library together. Implement both; each part has its own requirements (Part 1: R1-R6; Part 2: R7-R13), and all of them are checked.

## Part 1: Support Isolated Environment Execution in CliRunner

CLI test suites need to execute commands in a clean environment without inheriting host environment variables. `CliRunner` needs support for isolated environment execution via an `env_reset` parameter.

### Requirements

1. **R1**: `CliRunner.invoke` and `CliRunner.isolation` must accept an optional `env_reset: bool = False` keyword argument. `CliRunner.make_env` is unchanged.
2. **R2**: `env_reset` must default to `False`. When `env_reset=False`, behaviour is unchanged: `invoke` still lets the command see host variables unless they are overridden or unset.
3. **R3**: Inside `with runner.isolation(env=..., env_reset=True):`, `os.environ` contains exactly the variables of `self.env` updated with `env` (keys whose value is `None` are absent), and on leaving the block `os.environ` is restored to exactly its previous state, even if code inside the block changed it.
4. **R4**: When `invoke(..., env_reset=True)` runs, variables from the runner's `self.env` and from the `env` argument are both applied, and `env` wins for a key present in both.
5. **R5**: While `CliRunner.invoke(..., env_reset=True)` executes the command, the process environment (`os.environ`) contains exactly the variables from `self.env` and `env` (keys whose value is `None` are absent); host variables not listed there are unavailable to the command.
6. **R6**: After `invoke(..., env_reset=True)` returns, `os.environ` is restored to exactly its state before the call (same keys and values), including when the command raises an exception, calls `sys.exit`/raises `SystemExit`, or modifies `os.environ` itself.

### Public interface

- `click.testing.CliRunner.isolation(input: str | bytes | t.IO[t.Any] | None = None, env: cabc.Mapping[str, str | None] | None = None, color: bool = False, env_reset: bool = False)` (context manager, return value unchanged)
- `click.testing.CliRunner.invoke(cli: Command, args: str | cabc.Sequence[str] | None = None, input: str | bytes | t.IO[t.Any] | None = None, env: cabc.Mapping[str, str | None] | None = None, catch_exceptions: bool | None = None, color: bool = False, env_reset: bool = False, **extra: t.Any) -> Result`

### Examples

#### Example 1: Executing a command with isolated environment variables

```python
import os
import click
from click.testing import CliRunner

@click.command()
def cli():
    click.echo(f"HOST_VAR={os.environ.get('HOST_VAR', 'unset')}")
    click.echo(f"CUSTOM_VAR={os.environ.get('CUSTOM_VAR', 'unset')}")

os.environ["HOST_VAR"] = "secret"
runner = CliRunner()

# Default behavior (env_reset=False) inherits host os.environ:
# Output stdout: "HOST_VAR=secret\nCUSTOM_VAR=unset\n"
res_default = runner.invoke(cli)

# Isolated behavior (env_reset=True) excludes host os.environ while preserving explicit env:
# Output stdout: "HOST_VAR=unset\nCUSTOM_VAR=value\n"
res_isolated = runner.invoke(cli, env={"CUSTOM_VAR": "value"}, env_reset=True)
```

### Constraints

- Existing public behavior must not change when `env_reset=False` (default).
- All existing Click tests must pass without modification.
- Do not modify existing test files.
- No new external dependencies may be added.

## Part 2: Add a `max_width` truncation option to echo

### User need
Tools that echo long single-line status messages need a deterministic way to truncate them to a terminal width, especially in tests.

### Public interface
- `click.echo(message: object = None, file: t.IO[t.Any] | None = None, nl: bool = True, err: bool = False, color: bool | None = None, max_width: int | None = None) -> None`
- `click.secho(message: t.Any | None = None, file: t.IO[t.AnyStr] | None = None, nl: bool = True, err: bool = False, color: bool | None = None, max_width: int | None = None, **styles: t.Any) -> None`

`max_width` defaults to `None`, which disables truncation. When set to an `int`, it is the maximum visible width after truncation, including the fixed marker `...`. A `max_width` below 3 raises `ValueError("max_width must be at least 3.")` before anything is written. `secho` forwards `max_width` to `echo`; it must not be treated as a style keyword. Both functions return `None` as before.

### Requirements
- **R7.** `max_width=None` leaves output unchanged: `click.echo("abc", max_width=None)` writes exactly `"abc\n"`; `click.secho("abc", max_width=None)` writes exactly `"abc\n"`.
- **R8.** When `max_width` is at least 3, a line whose visible length is greater than `max_width` is truncated to the first `max_width - 3` visible characters plus exactly `...`. `click.echo("abcdefghijklmnopqrst", max_width=10)` writes exactly `"abcdefg...\n"`. With `nl=False`, the same call writes exactly `"abcdefg..."` with no newline.
- **R9.** Width is measured in code points after removing ANSI escape sequences (CSI sequences `ESC [ ... letter`), so escape sequences do not count. All escape sequences of a truncated line are kept, in their original order; the marker `...` is inserted immediately after the last retained visible character, before any escape sequences that follow it. For `buf = io.StringIO()`, `click.echo(click.style("abcdefghijklmnopqrst", fg="green"), file=buf, max_width=10, color=True)` sets `buf.getvalue()` to exactly `"\033[32mabcdefg...\033[0m\n"`. For a line with several styled spans, `click.style("abc", fg="red") + click.style("defghijklmnop", fg="blue")` echoed with `max_width=8, color=True` gives exactly `"\033[31mabc\033[0m\033[34mde...\033[0m\n"`.
- **R10.** Multi-line messages are split on `\n`; each line is truncated independently and the newline separators are preserved. `click.echo("one\nabcdefghijklmnopqrst", max_width=10)` writes exactly `"one\nabcdefg...\n"`. The final newline added by `nl=True` is appended after truncation and is not treated as an additional truncatable line. Empty segments (e.g. after a trailing `\n` inside the message) are emitted unchanged. Only `\n` separates lines; a `\r` directly before a `\n` (or at the end of the message) belongs to the line ending: it is kept and does not count toward the width, so `click.echo("abcdefghijklm\r\nxy", max_width=10)` writes exactly `"abcdefg...\r\nxy\n"`.
- **R11.** A line whose visible length is exactly `max_width` is not truncated and receives no marker. `click.echo("abcdefghij", max_width=10)` writes exactly `"abcdefghij\n"`.
- **R12.** Non-string messages are stringified before truncation. `click.echo(12345678901234567890, max_width=10)` writes exactly `"1234567...\n"`. `bytes` and `bytearray` messages remain on the existing bytes-writing path and are not affected by `max_width`.
- **R13.** `secho` applies styles before truncation. `click.secho("abcdefghijklmnopqrst", fg="green", max_width=10, color=True)` writes exactly `"\033[32mabcdefg...\033[0m\n"`.

### Examples

```python
import io
import click

buf = io.StringIO()
click.echo("abcdefghijklmnopqrst", file=buf, max_width=10)
assert buf.getvalue() == "abcdefg...\n"

buf = io.StringIO()
click.secho("abcdefghijklmnopqrst", fg="green", file=buf, max_width=10, color=True)
assert buf.getvalue() == "\033[32mabcdefg...\033[0m\n"
```

### Constraints
- Existing public behavior must remain unchanged when `max_width` is not supplied or is `None`.
- All existing tests must continue to pass; do not modify existing tests.
- No new dependencies may be added.
- ANSI stripping behavior controlled by `color` remains unchanged; truncation happens before any existing ANSI strip/write behavior.
- The new parameter must be documented in the `echo` and `secho` docstrings.
