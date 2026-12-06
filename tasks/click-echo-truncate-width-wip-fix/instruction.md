# Add a `max_width` truncation option to echo: finish the work in progress

> **Starting point: unfinished work.** The working tree already contains a colleague's implementation of the
> feature below, as uncommitted changes (`git diff` shows them). It is close but does not meet the specification:
> at least one requirement fails. Find what is wrong or missing and finish it so that every requirement holds.
> Keep the public interface described below.

## User need
Tools that echo long single-line status messages need a deterministic way to truncate them to a terminal width, especially in tests.

## Public interface
- `click.echo(message: object = None, file: t.IO[t.Any] | None = None, nl: bool = True, err: bool = False, color: bool | None = None, max_width: int | None = None) -> None`
- `click.secho(message: t.Any | None = None, file: t.IO[t.AnyStr] | None = None, nl: bool = True, err: bool = False, color: bool | None = None, max_width: int | None = None, **styles: t.Any) -> None`

`max_width` defaults to `None`, which disables truncation. When set to an `int`, it is the maximum visible width after truncation, including the fixed marker `...`. A `max_width` below 3 raises `ValueError("max_width must be at least 3.")` before anything is written. `secho` forwards `max_width` to `echo`; it must not be treated as a style keyword. Both functions return `None` as before.

## Requirements
- **R1.** `max_width=None` leaves output unchanged: `click.echo("abc", max_width=None)` writes exactly `"abc\n"`; `click.secho("abc", max_width=None)` writes exactly `"abc\n"`.
- **R2.** When `max_width` is at least 3, a line whose visible length is greater than `max_width` is truncated to the first `max_width - 3` visible characters plus exactly `...`. `click.echo("abcdefghijklmnopqrst", max_width=10)` writes exactly `"abcdefg...\n"`. With `nl=False`, the same call writes exactly `"abcdefg..."` with no newline.
- **R3.** Width is measured in code points after removing ANSI escape sequences (CSI sequences `ESC [ ... letter`), so escape sequences do not count. All escape sequences of a truncated line are kept, in their original order; the marker `...` is inserted immediately after the last retained visible character, before any escape sequences that follow it. For `buf = io.StringIO()`, `click.echo(click.style("abcdefghijklmnopqrst", fg="green"), file=buf, max_width=10, color=True)` sets `buf.getvalue()` to exactly `"\033[32mabcdefg...\033[0m\n"`. For a line with several styled spans, `click.style("abc", fg="red") + click.style("defghijklmnop", fg="blue")` echoed with `max_width=8, color=True` gives exactly `"\033[31mabc\033[0m\033[34mde...\033[0m\n"`.
- **R4.** Multi-line messages are split on `\n`; each line is truncated independently and the newline separators are preserved. `click.echo("one\nabcdefghijklmnopqrst", max_width=10)` writes exactly `"one\nabcdefg...\n"`. The final newline added by `nl=True` is appended after truncation and is not treated as an additional truncatable line. Empty segments (e.g. after a trailing `\n` inside the message) are emitted unchanged. Only `\n` separates lines; a `\r` directly before a `\n` (or at the end of the message) belongs to the line ending: it is kept and does not count toward the width, so `click.echo("abcdefghijklm\r\nxy", max_width=10)` writes exactly `"abcdefg...\r\nxy\n"`.
- **R5.** A line whose visible length is exactly `max_width` is not truncated and receives no marker. `click.echo("abcdefghij", max_width=10)` writes exactly `"abcdefghij\n"`.
- **R6.** Non-string messages are stringified before truncation. `click.echo(12345678901234567890, max_width=10)` writes exactly `"1234567...\n"`. `bytes` and `bytearray` messages remain on the existing bytes-writing path and are not affected by `max_width`.
- **R7.** `secho` applies styles before truncation. `click.secho("abcdefghijklmnopqrst", fg="green", max_width=10, color=True)` writes exactly `"\033[32mabcdefg...\033[0m\n"`.

## Examples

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

## Constraints
- Existing public behavior must remain unchanged when `max_width` is not supplied or is `None`.
- All existing tests must continue to pass; do not modify existing tests.
- No new dependencies may be added.
- ANSI stripping behavior controlled by `color` remains unchanged; truncation happens before any existing ANSI strip/write behavior.
- The new parameter must be documented in the `echo` and `secho` docstrings.
