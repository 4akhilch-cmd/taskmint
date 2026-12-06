# Context-Aware `HelpTheme` Styling and SGR-Preserving ANSI Line Wrapping

## User need

Styled CLI help and error text currently bleeds ANSI codes across wrapped lines and fails to preserve cumulative attributes across partial resets or long-word breaks. Click also lacks a context-inherited theming API that styles help sections, options, metavars, deprecation labels, commands, and errors while preserving exact column alignment and color gating. Adding `click.HelpTheme`, themed `HelpFormatter`/`Context` integration, and SGR-preserving wrapping delivers consistent styled output across Click.

## Public interface

- **`click.HelpTheme(heading=None, usage=None, option=None, metavar=None, command=None, deprecated=None, extra=None, error=None)`** (exported at `click.HelpTheme` and `click.formatting.HelpTheme`):
  - Eight optional attributes, each `collections.abc.Mapping[str, typing.Any] | None = None`, holding keyword arguments for `click.style(...)` (`fg`, `bg`, `bold`, `dim`, `underline`, `overline`, `italic`, `blink`, `reverse`, `strikethrough`).
- **`click.HelpFormatter(indent_increment: int = 2, width: int | None = None, max_width: int | None = None, theme: HelpTheme | None = None, color: bool | None = None)`**: exposes `theme` and `color`.
- **`click.Context(..., help_theme: HelpTheme | None = None)`**: exposes `help_theme`, inherited from `parent.help_theme` when `None` and forwarded by `Context.make_formatter()`.
- **`click.wrap_text(text: str, width: int = 78, initial_indent: str = "", subsequent_indent: str = "", preserve_paragraphs: bool = False) -> str`**: signature unchanged; enhanced with SGR-preserving wrapping.

## Requirements

**R1. Defaults, compatibility, and `HelpTheme` validation.**
- When `theme=None` / `help_theme=None` (or all `HelpTheme` slots are `None` or `{}`), help, usage, wrapping, and error output remain byte-for-byte identical to Click 8.5.1.
- At `HelpTheme(...)` construction, each non-`None` slot must be a `Mapping` of valid `click.style` kwargs: non-mappings or unknown kwargs (including `"text"`) raise `TypeError`; invalid color values (unknown names, out-of-range palette indices, booleans, malformed RGB tuples) raise `ValueError`. Empty mappings `{}` are valid unstyled no-ops.
- Non-`HelpTheme` non-`None` values for `HelpFormatter(theme=...)` or `Context(help_theme=...)` raise `TypeError`.

**R2. SGR-preserving wrapping in `wrap_text`.**
- Before every line break where SGR state is non-empty, append `\x1b[0m`; on the continuation line, emit `subsequent_indent` unstyled and immediately re-emit the active SGR sequence after it.
- Indent whitespace (`initial_indent`, `subsequent_indent`) is never styled by the body's active SGR state.
- Empty lines (including paragraph separators under `preserve_paragraphs=True` and empty lines inside `\b` blocks) stay completely empty with zero ANSI codes.
- SGR state is tracked across the whole text passed to `wrap_text`, not per paragraph or per `\b` block: a style still open at a paragraph separator or at a newline inside a `\b` block is closed with `\x1b[0m` before that break (as in the first bullet) and re-emitted after the indent of the next non-empty line.
- When no SGR attribute is active at a break (or text does not wrap), insert no extra `\x1b[0m` or reopen code.

**R3. Cumulative SGR state, partial resets, and non-SGR CSI.**
- Track cumulative SGR state across tokens: foreground (`30`–`37`, `90`–`97`, `38;5;<n>`, `38;2;<r>;<g>;<b>`), background (`40`–`47`, `100`–`107`, `48;5;<n>`, `48;2;<r>;<g>;<b>`), and attributes (`1` bold, `2` dim, `3` italic, `4` underline, `5`/`6` blink, `7` reverse, `8` conceal, `9` strikethrough, `53` overline).
- Handle resets: `0` or empty `\x1b[m` clears all state; `39` clears foreground only; `49` clears background only; `22` clears both `1` and `2`; `23` clears `3`; `24` clears `4`; `25` clears `5`/`6`; `27` clears `7`; `28` clears `8`; `29` clears `9`; `55` clears `53`.
- Non-SGR CSI sequences (e.g. `\x1b[2K`, `\x1b[1A`, `\x1b[?25l`) do not alter SGR state, are not re-emitted on wrapped lines, add zero visible width, and stay intact inline.

**R4. `HelpFormatter` themed headings, usage prefix, and visible-width alignment.**
- Styling is active iff `theme is not None and color is not False`.
- When active: `write_heading(heading)` styles `f"{heading}:"` with `theme.heading` (indent and trailing `\n` unstyled); `write_usage(prog, args="", prefix=None)` styles `prefix.rstrip(" ")` (e.g. `"Usage:"`) with `theme.usage` (indent, trailing space, `prog`, and `args` unstyled).
- `write_usage` and `write_dl` compute column widths, padding, long-prefix fallback, and wrap widths strictly from visible character widths (excluding ANSI escapes), so `click.unstyle(formatter.getvalue())` matches unstyled output byte-for-byte.

**R5. Context inheritance and `color` gating.**
- Child `Context`s (including `Group` subcommands and `chain=True`) inherit `parent.help_theme` when `help_theme is None`; an explicit child `HelpTheme` overrides it for that child and descendants. `Context.make_formatter()` forwards `theme=self.help_theme` and `color=self.color`.
- When `color=False` (on `HelpFormatter` or `Context`), emit zero ANSI sequences from `HelpTheme` anywhere (`formatter.getvalue()`, `ctx.get_help()`, `ctx.get_usage()`, `ClickException.show()`), even under `CliRunner.invoke(..., color=True)`.
- When `Context.color is None`, styled output is gated by `click.echo` / `CliRunner.invoke(..., color=...)` (kept when `color=True`, stripped when `color=False`); `Context(..., color=True)` forces ANSI output. `Context.to_info_dict()` stays unchanged and unstyled.

**R6. Themed help elements.**
When `ctx.help_theme is not None and ctx.color is not False`:
- Option spellings in `Option.get_help_record(ctx)` (primary/secondary option groups, leaving `" / "` or `"; "` and spaces unstyled) use `theme.option`.
- Non-flag, non-count option metavars and `Argument.get_help_record(ctx)` metavars use `theme.metavar`.
- Option extra brackets `f"[{extra_str}]"` (envvar/default/range/required) use `theme.extra` (preceding `"  "` unstyled).
- Deprecation labels `(DEPRECATED)` / `(DEPRECATED: <reason>)` on commands (body and subcommand short help), options, and arguments use `theme.deprecated` without mutating `param.help`.
- Subcommand names in `Group` `Commands:` listings use `theme.command`, with short-help truncation limits computed from visible subcommand width.
- `click.unstyle(ctx.get_help())` is byte-for-byte identical to unstyled help.

**R7. `Option.get_help_spec(ctx)` plain contract.**
- Calling `Option.get_help_spec(ctx)` directly always returns the plain, unstyled option spec (zero ANSI sequences from `HelpTheme`), regardless of `ctx.help_theme`, `ctx.color`, or `option.hidden`.

**R8. `ClickException` and `UsageError` theme snapshotting and `show()`.**
- `ClickException` and `UsageError` (and subclasses like `BadParameter`, `MissingParameter`, `NoSuchOption`, `NoSuchCommand`) snapshot the active `HelpTheme` and color setting at `__init__` (preferring `ctx.help_theme` / `ctx.color` on `UsageError` when `ctx` is given, else the active context stack), so styling still applies in `show()` after `Command.main` pops the context. Under `standalone_mode=False`, exceptions still propagate directly.
- When active (`theme is not None` and effective color is not `False`), `show(file=None)` styles `"Error:"` with `theme.error` (leaving `" "` and `format_message()` unstyled), styles `Usage:` via `ctx.get_usage()` (`theme.usage`), and styles `{command} {option}` inside `Try '{command} {option}' for help.` with `theme.command` (leaving `Try '` and `' for help.` unstyled). Exit codes stay unchanged (`1` / `2`).

**R9. Compound SGR decomposition and canonical re-emission.**
- Compound SGR codes (e.g. `\x1b[1;31;44m`, `\x1b[1;38;2;255;1;5;44m`, `\x1b[;32m`) decompose cleanly, consuming `38;5;<n>`, `38;2;<r>;<g>;<b>`, `48;5;<n>`, `48;2;<r>;<g>;<b>` atomically so color parameters never trigger attributes (`1` bold, `2` dim, `5` blink). Partial resets (e.g. `\x1b[39m` after `\x1b[1;31;44m`) clear only the target attribute while preserving the rest across wraps.
- Re-emitted SGR state after `subsequent_indent` is a single sequence `\x1b[<codes>m` with active attributes in ascending numeric order (`1`, `2`, `3`, `4`, `5`, `6`, `7`, `8`, `9`, `53`), then active foreground, then active background, joined by `;` (e.g. `\x1b[1;44m`, `\x1b[1;38;2;255;1;5;44m`).

**R10. Long-word breaking inside styled spans.**
- When a single word exceeds available visible width, `wrap_text` cuts only between visible characters—never inside an ANSI escape—closing active SGR with `\x1b[0m` at each break and reopening after `subsequent_indent`, without emitting empty or escape-only trailing lines.
- If a full SGR reset (`\x1b[0m` or `\x1b[m`) sits exactly at a cut point, it stays at the end of the earlier line, so the continuation line starts unstyled (no reopen-then-reset pair). Example: `wrap_text("\x1b[31mab\x1b[0mcd", width=2)` returns `"\x1b[31mab\x1b[0m\ncd"`.

## Examples

### 1. Compound SGR partial reset and 24-bit RGB long-word wrapping
```python
import click

s = "\x1b[1;31;44mhello \x1b[39mworld again\x1b[0m"
wrapped = click.wrap_text(s, width=12, subsequent_indent="  ")
assert wrapped == "\x1b[1;31;44mhello \x1b[39mworld\x1b[0m\n  \x1b[1;44magain\x1b[0m"
assert click.unstyle(wrapped) == "hello world\n  again"

rgb = "\x1b[38;2;255;1;5mabcdefgh\x1b[0m"
assert click.wrap_text(rgb, width=4, subsequent_indent=" ") == (
    "\x1b[38;2;255;1;5mabcd\x1b[0m\n \x1b[38;2;255;1;5mefg\x1b[0m\n \x1b[38;2;255;1;5mh\x1b[0m"
)
```

### 2. Inherited `HelpTheme`, alignment, color gating, and `get_help_spec`
```python
import click
from click.testing import CliRunner

theme = click.HelpTheme(
    heading={"fg": "cyan", "bold": True},
    usage={"fg": "yellow"},
    option={"fg": "green"},
    metavar={"fg": "magenta"},
    extra={"dim": True},
    deprecated={"fg": "red"},
)

@click.group(context_settings={"help_theme": theme})
def cli():
    pass

@cli.command()
@click.option("-n", "--num", type=int, default=1, show_default=True, help="Count.", deprecated="use -c")
def run(num):
    pass

runner = CliRunner()
colored = runner.invoke(cli, ["run", "--help"], color=True)
plain = runner.invoke(cli, ["run", "--help"], color=False)
assert click.style("Options:", fg="cyan", bold=True) in colored.output
assert click.style("-n, --num", fg="green") in colored.output
assert click.style("INTEGER", fg="magenta") in colored.output
assert click.style("[default: 1]", dim=True) in colored.output
assert click.style("(DEPRECATED: use -c)", fg="red") in colored.output
assert "\x1b[" not in plain.output and click.unstyle(colored.output) == plain.output

with click.Context(run, help_theme=theme, color=True) as ctx:
    assert run.params[0].get_help_spec(ctx) == "-n, --num INTEGER"
```

### 3. Post-context-pop `ClickException` and `UsageError` styling
```python
import click
from click.testing import CliRunner

theme = click.HelpTheme(error={"fg": "red", "bold": True}, usage={"fg": "yellow"}, command={"fg": "cyan"})

@click.command(context_settings={"help_theme": theme})
def app():
    raise click.ClickException("boom")

runner = CliRunner()
err = runner.invoke(app, [], color=True)
assert err.exit_code == 1 and f"{click.style('Error:', fg='red', bold=True)} boom" in err.output

bad = runner.invoke(app, ["--unknown"], color=True)
assert bad.exit_code == 2
assert click.style("Usage:", fg="yellow") in bad.output
assert f"Try '{click.style('app --help', fg='cyan')}' for help." in bad.output
assert click.style("Error:", fg="red", bold=True) in bad.output
```

## Constraints

- Preserve existing Click public behavior except where specified above.
- All existing tests in `/app/tests` must pass unmodified.
- No new dependencies; emit no warnings under pytest (`-W error`).
