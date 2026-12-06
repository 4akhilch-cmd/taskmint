# Two changes in one: Choice: suggest close matches on invalid choice; Add a `max_width` truncation option to echo

This task ships two independent features of the same library together. Implement both; each part has its own requirements (Part 1: R1-R7; Part 2: R8-R14), and all of them are checked.

## Part 1: Choice: suggest close matches on invalid choice

Users who typo a choice value currently get only a bare list of valid choices. Add an opt-in `suggest` mode that appends a single actionable “Did you mean ...?” suggestion when exactly one valid choice is a close match.

### Requirements

- R1. `click.Choice(choices, suggest=False)` must preserve the existing invalid-choice message exactly. There is no wording, formatting, or ordering change when `suggest=False`.
- R2. With `suggest=True`, after conversion fails, Click computes the Levenshtein edit distance between the normalized invalid input and each normalized choice. Insertions, deletions, and substitutions each cost 1; transpositions are not used.
- R3. If exactly one normalized choice string has the minimal distance and that distance is `<= 2` (distance 1 and distance 2 both qualify), the invalid-choice message is the original message followed by a single space and `Did you mean {choice!r}?`, where `{choice}` is that normalized choice rendered with `repr()` exactly like the entries of the existing choice list (so a choice containing `'` is shown in double quotes). The suffix is its own translatable string, looked up at call time through the `_` gettext alias that `click/types.py` already uses for `Choice`'s other messages (for example `_("Did you mean {choice!r}?")`).
- R4. Ties are evaluated over the *distinct* normalized choice strings. If two or more different strings tie for the minimal distance, no suggestion is appended. If several choices normalize to the same string (e.g. `["a", "A"]` with `case_sensitive=False`), that string counts once.
- R5. If the minimal distance is `> 2`, no suggestion is appended.
- R6. Suggestions are calculated using the same normalized strings that appear in the existing invalid-choice list, i.e. both the input and the choices are normalized exactly like `Choice.normalize_choice(value, ctx)` does: this includes case folding when `case_sensitive=False` and the context's `token_normalize_func` when a context is given. The quoted input at the start of the message stays as the user typed it. With `case_sensitive=False`, `Choice(["develop", "deploy"], case_sensitive=False, suggest=True).get_invalid_choice_message("DEVELP", ctx=None)` must return exactly:
  `"'DEVELP' is not one of 'develop', 'deploy'. Did you mean 'develop'?"`
- R7. The suggestion must be part of the `BadParameter` message. In a `click.testing.CliRunner` invocation, `result.stderr` must contain the exact invalid-choice message substring, including the `Did you mean` suffix.

### Public interface

- `click.Choice(choices, case_sensitive=True, suggest: bool = False)`
  - New keyword parameter `suggest`; type `bool`; default `False`.
  - When `False`, behavior is identical to Click 8.5.1.
  - When `True`, invalid-choice messages may have the suffix described above.
- `Choice.suggest`
  - New public attribute storing the `bool` passed to `__init__`.
- `Choice.get_invalid_choice_message(value, ctx)`
  - Signature unchanged.
  - Return value is extended only when `self.suggest is True` and the rules above apply.

### Examples

#### Exact method return

```python
import click

choice = click.Choice(["develop", "deploy"], suggest=True)

assert choice.get_invalid_choice_message("develp", ctx=None) == (
    "'develp' is not one of 'develop', 'deploy'. Did you mean 'develop'?"
)
```

#### CLI-visible message

```python
import click
from click.testing import CliRunner

@click.command()
@click.option("--env", type=click.Choice(["develop", "deploy"], suggest=True))
def cli(env):
    pass

result = CliRunner().invoke(cli, ["--env", "develp"])
assert "Did you mean 'develop'?" in result.stderr
```

### Constraints

- With `suggest=False`, all existing behavior is unchanged.
- Existing tests must keep passing.
- Do not modify existing tests.
- No new dependencies. The distance must be the Levenshtein distance defined in R2 (for example, `difflib` similarity ratios do not satisfy R2).
- Do not change choice display, completion, missing-choice messages, metavars, or `Choice.to_info_dict` beyond the message suffix described here.

## Part 2: Add a `max_width` truncation option to echo

### User need
Tools that echo long single-line status messages need a deterministic way to truncate them to a terminal width, especially in tests.

### Public interface
- `click.echo(message: object = None, file: t.IO[t.Any] | None = None, nl: bool = True, err: bool = False, color: bool | None = None, max_width: int | None = None) -> None`
- `click.secho(message: t.Any | None = None, file: t.IO[t.AnyStr] | None = None, nl: bool = True, err: bool = False, color: bool | None = None, max_width: int | None = None, **styles: t.Any) -> None`

`max_width` defaults to `None`, which disables truncation. When set to an `int`, it is the maximum visible width after truncation, including the fixed marker `...`. A `max_width` below 3 raises `ValueError("max_width must be at least 3.")` before anything is written. `secho` forwards `max_width` to `echo`; it must not be treated as a style keyword. Both functions return `None` as before.

### Requirements
- **R8.** `max_width=None` leaves output unchanged: `click.echo("abc", max_width=None)` writes exactly `"abc\n"`; `click.secho("abc", max_width=None)` writes exactly `"abc\n"`.
- **R9.** When `max_width` is at least 3, a line whose visible length is greater than `max_width` is truncated to the first `max_width - 3` visible characters plus exactly `...`. `click.echo("abcdefghijklmnopqrst", max_width=10)` writes exactly `"abcdefg...\n"`. With `nl=False`, the same call writes exactly `"abcdefg..."` with no newline.
- **R10.** Width is measured in code points after removing ANSI escape sequences (CSI sequences `ESC [ ... letter`), so escape sequences do not count. All escape sequences of a truncated line are kept, in their original order; the marker `...` is inserted immediately after the last retained visible character, before any escape sequences that follow it. For `buf = io.StringIO()`, `click.echo(click.style("abcdefghijklmnopqrst", fg="green"), file=buf, max_width=10, color=True)` sets `buf.getvalue()` to exactly `"\033[32mabcdefg...\033[0m\n"`. For a line with several styled spans, `click.style("abc", fg="red") + click.style("defghijklmnop", fg="blue")` echoed with `max_width=8, color=True` gives exactly `"\033[31mabc\033[0m\033[34mde...\033[0m\n"`.
- **R11.** Multi-line messages are split on `\n`; each line is truncated independently and the newline separators are preserved. `click.echo("one\nabcdefghijklmnopqrst", max_width=10)` writes exactly `"one\nabcdefg...\n"`. The final newline added by `nl=True` is appended after truncation and is not treated as an additional truncatable line. Empty segments (e.g. after a trailing `\n` inside the message) are emitted unchanged. Only `\n` separates lines; a `\r` directly before a `\n` (or at the end of the message) belongs to the line ending: it is kept and does not count toward the width, so `click.echo("abcdefghijklm\r\nxy", max_width=10)` writes exactly `"abcdefg...\r\nxy\n"`.
- **R12.** A line whose visible length is exactly `max_width` is not truncated and receives no marker. `click.echo("abcdefghij", max_width=10)` writes exactly `"abcdefghij\n"`.
- **R13.** Non-string messages are stringified before truncation. `click.echo(12345678901234567890, max_width=10)` writes exactly `"1234567...\n"`. `bytes` and `bytearray` messages remain on the existing bytes-writing path and are not affected by `max_width`.
- **R14.** `secho` applies styles before truncation. `click.secho("abcdefghijklmnopqrst", fg="green", max_width=10, color=True)` writes exactly `"\033[32mabcdefg...\033[0m\n"`.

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
