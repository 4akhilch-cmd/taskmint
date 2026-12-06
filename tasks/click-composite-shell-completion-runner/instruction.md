# Positional-Aware Composite Shell Completion and `CliRunner.complete()` Multi-Shell Harness

## User need

Click's `Tuple` and multi-value (`nargs > 1`) parameters currently provide no per-slot shell completion, making it impossible for composite options or arguments to suggest type-appropriate values for each positional slot. In addition, developers have no deterministic `CliRunner` helper to exercise completion directly or across Click's Bash, Zsh, Fish, and PowerShell wire protocols without hand-crafting environment variables and parsers. Adding `Context.completion_index`, `Tuple.shell_complete`, `CompletionResult`, and `CliRunner.complete()` closes both gaps end-to-end.

## Public interface

- **`click.Context.completion_index: int`**:
  - Zero-based positional slot index currently being completed (`0` by default outside multi-value slot completion).
- **`click.types.Tuple.shell_complete(self, ctx: Context, param: Parameter, incomplete: str) -> list[CompletionItem]`**:
  - Delegates completion to the member `ParamType` at `ctx.completion_index`, or returns `[]` if out of range.
- **`click.testing.CompletionResult`** (exported from `click.testing`):
  - `items: list[CompletionItem]` — completion suggestions (direct items or parsed from wire stdout).
  - `values: list[str]` — `[item.value for item in items]`.
  - `formatted: str | None` — `None` when `shell is None`; raw UTF-8 wire stdout string when `shell` is set.
  - `exit_code: int` — exit code (`0` in direct mode or CLI completion exit code in wire mode).
  - `shell: str | None` — the `shell` argument passed (`None` or shell name).
- **`click.testing.CliRunner.complete(self, cli: Command, args: str | collections.abc.Sequence[str] | None = None, incomplete: str = "", *, shell: str | None = None, env: collections.abc.Mapping[str, str | None] | None = None, prog_name: str | None = None, **extra: Any) -> CompletionResult`**:
  - Executes shell completion in an isolated environment directly (`shell=None`) or end-to-end through a shell wire protocol (`shell="bash" | "zsh" | "fish" | "powershell"`).

## Requirements

**R1. `Context.completion_index` and `Tuple.shell_complete`.**
- `Context.completion_index` is an `int` defaulting to `0` on any new `Context` and is readable by `ParamType.shell_complete` and parameter-level `shell_complete` callbacks.
- `Tuple.shell_complete(ctx, param, incomplete)` reads `slot = ctx.completion_index`; if `0 <= slot < len(self.types)`, it returns `self.types[slot].shell_complete(ctx, param, incomplete)`; if `slot < 0` or `slot >= len(self.types)` (including empty `Tuple([])`), it returns `[]`.

**R2. Multi-value option slot tracking (`nargs > 1`, `multiple=True`, `--opt=val`).**
- For a non-flag, non-count `Option` with `nargs = k >= 1`, completion tracks how many values have been supplied for the option's most recent occurrence (including across `multiple=True` repetitions and `token_normalize_func`-equivalent option spellings):
  - `["--pair"]` with `incomplete=""` completes slot `0`; `["--pair", "a"]` completes slot `1`; once `k` values are supplied (`["--pair", "a", "1"]` for `k=2`), completion advances past the option.
  - Inline `--opt=val` counts as both the option and its first value (slot `0`): for `k=2`, `args=["--pair=a"]` completes slot `1`, and `args=["--pair=a", "1"]` advances past the option; for `k=1`, `args=["--pair=a"]` is already complete and advances.
  - Passing `incomplete="--pair=a"` splits at `"="` and completes slot `0` with `incomplete="a"`.

**R3. Multi-value (`nargs > 1`) and variadic (`nargs = -1`) argument slot tracking.**
- For an `Argument` with `nargs = k > 1`, even when fewer than `k` tokens cause type conversion failure during `resilient_parsing=True`, completion tracks the count `m` (`0 <= m < k`) of command-line tokens already consumed for that argument and sets `ctx.completion_index = m`. Once `k` tokens are consumed, completion advances to the next `Argument` (with `completion_index = 0`) or to `ctx.command`.
- For a variadic `Argument` (`nargs = -1`), `ctx.completion_index` equals the count `m` of command-line tokens already consumed (`0, 1, 2, ...`).
- Arguments populated only from `default`, `default_map`, or `envvar` (not `ParameterSource.COMMANDLINE`) remain eligible for completion at `completion_index = 0`.
- If positional parsing did not run (for example an unknown option aborted option parsing under `resilient_parsing=True`), slot tracking falls back to the context: an argument whose `ctx.get_parameter_source(name)` is `ParameterSource.COMMANDLINE` counts as having consumed 1 value when `nargs == 1`, or `len(ctx.params[name])` values when `nargs != 1` and that value is a `tuple` or `list` (0 otherwise). Example: if an eager option callback set `ctx.params["pair"] = ("p1",)` with source `COMMANDLINE` for a `nargs=2` argument, completion stays on `pair` with `ctx.completion_index = 1`.

**R4. Normalized option matching and non-multiple option suppression.**
- When `ctx.token_normalize_func` is set, option name completion compares `norm(opt_name).startswith(norm(incomplete))` across both primary and secondary option spellings and returns each matched option's declared spelling.
- Any non-`multiple` option already supplied on the command line—via primary spelling, secondary spelling (e.g. `--no-flag` for `--flag/--no-flag`), inline `--opt=val`, or a normalized spelling, including an option whose name was given but which has not yet received all of its `nargs` values (e.g. `--pair a` for a two-value option)—has all of its spellings suppressed from further option completions, while `multiple=True` options continue to be suggested.

**R5. `--` sentinel and `Group(chain=True)` transitions.**
- Once `"--"` appears in `args`, option name completion stops (even when `incomplete` starts with `"-"`) and option value lookback stops at `"--"`; tokens after `"--"` are treated strictly as positional argument tokens advancing argument slots.
- In a `Group(chain=True)`, once a subcommand's fixed-`nargs` arguments are filled, completion transitions to suggesting remaining chained sibling subcommands; after another chained subcommand name is entered, completion resolves into that subcommand's parameters.

**R6. `CliRunner.complete(..., shell=None)` direct mode.**
- Accepts `args` as `None` (empty), a `Sequence[str]`, or a shell-formatted `str` split with `shlex.split`; defaults `prog_name` to the command's default runner name; forwards `**extra` as context arguments (e.g. `obj`, `default_map`, `token_normalize_func`).
- Runs inside `CliRunner` isolation and returns `CompletionResult(items=items, formatted=None, exit_code=0, shell=None)` with `values == [item.value for item in items]`.

**R7. `CliRunner.complete(..., shell=name)` wire-protocol mode.**
- Validates `shell` against `"bash"`, `"zsh"`, `"fish"`, and `"powershell"`. Any other non-`None` value raises `ValueError` with message `f"Unsupported shell {shell!r}. Expected one of: 'bash', 'fish', 'powershell', 'zsh'."`.
- Derives Click's completion environment variable from `prog_name` (uppercase, `-` and `.` replaced with `_`, prefixed with `_` and suffixed with `_COMPLETE`), sets it to `f"{shell}_complete"`, sets shell-specific `COMP_WORDS` and `COMP_CWORD` (Fish receives the quoted `incomplete` string—or `""` when empty—in `COMP_CWORD`; Bash, Zsh, and PowerShell receive the integer index `str(len(args) + 1)` in `COMP_CWORD`), and invokes `cli.main` end-to-end inside isolation.

**R8. Multi-shell wire stdout parsing.**
- Wire mode captures raw stdout into `CompletionResult.formatted` and parses it back into `list[CompletionItem]` according to each shell's exact Click protocol (returning `[]` when no items are emitted):
  - **bash**: one `type,value` line per item (`help=None`).
  - **zsh**: 3-line records `type`, `value`, `help` where `help == "_"` decodes to `help=None` and leaves `value` verbatim (no colon unescaping), while `help != "_"` unescapes `\:` back to `:` in `value`.
  - **fish**: one `type,value` or `type,value\thelp` line per item, unescaping `\n` back to newline in `help` (or `help=None` when no tab is present).
  - **powershell**: 3-line records `type`, `value`, `help` where `help == "_"` decodes to `help=None` and otherwise preserves `help`.

**R9. Quoting and space-containing tokens across all four shells.**
- Arguments in `args` and `incomplete` values containing spaces (e.g. `"my file"`, `"hello world"`) are properly shell-quoted into `COMP_WORDS` (and Fish's `COMP_CWORD`) so they round-trip identically through `CliRunner.complete(..., shell=...)` across `bash`, `zsh`, `fish`, and `powershell`.

**R10. Environment merging and clean teardown.**
- `CliRunner.complete` merges `env` over `self.env` (respecting `None` entries to unset keys) and always restores `os.environ` upon exit (even if an exception occurs), never leaking `COMP_WORDS`, `COMP_CWORD`, or the completion instruction variable.
- In both modes, an exception raised while computing completions (for example by a parameter's `shell_complete` callback) propagates to the caller of `CliRunner.complete`; it is not caught into a `CompletionResult` exit code, unlike `CliRunner.invoke`.

**R11. Backward compatibility.**
- All existing `shell_completion` public classes, functions, wire output formats, and tests remain unchanged.

## Examples

### 1. Composite `Tuple` option and argument slot completion
```python
import click
from click.testing import CliRunner

@click.command()
@click.option("--pair", type=(click.Choice(["read", "write"]), click.Choice(["json", "yaml"])), multiple=True)
@click.argument("target", type=(click.Choice(["dev", "prod"]), click.Choice(["us", "eu"])))
def deploy(pair, target):
    pass

runner = CliRunner()
assert runner.complete(deploy, ["--pair"]).values == ["read", "write"]
assert runner.complete(deploy, ["--pair", "read"]).values == ["json", "yaml"]
assert runner.complete(deploy, ["--pair=read"]).values == ["json", "yaml"]
assert runner.complete(deploy, ["--pair=read", "json"]).values == ["dev", "prod"]
assert runner.complete(deploy, ["--pair=read", "json", "dev"]).values == ["us", "eu"]
```

### 2. Multi-shell wire round-trip with Zsh conditional colon escaping and Fish newlines
```python
import click
from click.shell_completion import CompletionItem
from click.testing import CliRunner

def complete_zsh(ctx, param, incomplete):
    return [CompletionItem("host:80", help="with help"), CompletionItem(r"raw\:val")]

def complete_fish(ctx, param, incomplete):
    return [CompletionItem("my file", help="line1\nline2")] if "my file".startswith(incomplete) else []

@click.command()
@click.argument("item", shell_complete=complete_zsh)
def zsh_cli(item):
    pass

@click.command()
@click.argument("item", shell_complete=complete_fish)
def fish_cli(item):
    pass

runner = CliRunner()
zsh = runner.complete(zsh_cli, [], "", shell="zsh")
assert [(i.value, i.help) for i in zsh.items] == [("host:80", "with help"), (r"raw\:val", None)]
fish = runner.complete(fish_cli, [], "my ", shell="fish")
assert [(i.value, i.help) for i in fish.items] == [("my file", "line1\nline2")]
```

### 3. `Group(chain=True)` fixed-argument transition and `--` boundary
```python
import click
from click.testing import CliRunner

@click.group(chain=True)
def cli():
    pass

@cli.command()
@click.argument("pair", type=(click.Choice(["a", "b"]), click.Choice(["1", "2"])))
def first(pair):
    pass

@cli.command()
def second():
    pass

runner = CliRunner()
assert runner.complete(cli, ["first", "a"]).values == ["1", "2"]
assert runner.complete(cli, ["first", "a", "1"]).values == ["second"]
```

## Constraints

- Preserve existing Click public behavior except where specified above.
- All existing tests in `/app/tests` must pass unmodified.
- No new dependencies; emit no warnings under pytest (`-W error`).
