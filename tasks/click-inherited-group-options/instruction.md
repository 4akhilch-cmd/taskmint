# Inherited Group Options Across Subcommand Hierarchies

## User Need

Users of multi-level Click CLIs expect global options declared on a parent `Group` (such as `-v/--verbose`, `--config`, or `--tag`) to work whether placed before or after a subcommand name. Click currently rejects ancestor options placed after a subcommand unless duplicated on every command. This feature adds opt-in inherited options that propagate down subcommand hierarchies with deterministic shadowing, cross-level accumulation, ancestor binding before callbacks run, help rendering, and shell completion.

## Public Interface

1. **`click.Option`** (and `click.core.Option`, accepted via `@click.option(...)`):
   - New keyword parameter `inherit: bool = False` on `Option.__init__`.
   - Stored as public boolean attribute `Option.inherit: bool`.
   - `Option.to_info_dict()` includes `"inherit": True` when `self.inherit` is `True`, and omits `"inherit"` when `self.inherit` is `False` (leaving existing `to_info_dict()` output unchanged for non-inherited options).

2. **`click.Context.get_inherited_param`** (and `click.core.Context.get_inherited_param`):
   - Signature: `def get_inherited_param(self, name: str, default: t.Any = None) -> t.Any`
   - Walks from `self` upward through `parent` contexts to the root and returns the first `ctx.params[name]` where `name in ctx.params`, or `default` if no context in the chain contains `name`.

## Requirements

**R1. Option configuration and validation.**
`Option(..., inherit=True)` stores `self.inherit = True` (default `False`). Combining `inherit=True` with `is_eager=True` raises `TypeError("Inherited options cannot be eager.")`. Declaring `inherit=True` on a plain `Command` (not a `Group`) is allowed and behaves like a regular option on that command. `Option.to_info_dict()` includes `"inherit": True` when `self.inherit` is `True` and omits `"inherit"` when `False`.

**R2. Descendant propagation.**
Any `Option` with `inherit=True` declared on a `Group` is accepted on every descendant `Command` and nested `Group` (at any nesting depth) before `--`, unless shadowed (R3). Options with `inherit=False` (the default) remain strictly local to their defining command. Inherited options respect `ctx.token_normalize_func` on both the ancestor and descendant contexts.

**R3. Shadowing across subtrees.**
If a descendant `Command` or nested `Group` defines a local `Option` whose parameter `name` matches an ancestor inherited option's `name`, OR any of whose normalized option strings (`opts` or `secondary_opts`) overlaps with any normalized option string of an ancestor inherited option, then that ancestor inherited option is completely shadowed on that descendant and throughout that descendant's entire subtree (even if the shadowing option itself has `inherit=False`). When a nested `Group` shadows an ancestor option with its own `inherit=True` option, descendants below the nested group inherit the nearer group's option.

**R4. Ancestor binding before callbacks run.**
When an inherited option is supplied after a subcommand (or nested subcommand), its parsed value is bound onto the defining ancestor `Context`'s `params` and `ParameterSource` **before** that defining ancestor group's callback is invoked (and before any intermediate group or leaf subcommand callback is invoked). The inherited option's value is NOT passed as a keyword argument to descendant callbacks that do not declare that parameter.

**R5. Cross-level merging and `ParameterSource` precedence.**
When an inherited option is provided at multiple levels (e.g. on the parent group AND on a descendant subcommand):
- **`count=True`:** Occurrences across all levels are summed in left-to-right order (e.g. `cli -v sub -vv` yields `3`).
- **`multiple=True`:** Values across all levels are concatenated in left-to-right order (e.g. `cli --tag a sub --tag b` yields `("a", "b")`).
- **Single-value options and boolean flags:** The rightmost (most deeply nested / last in left-to-right order) occurrence wins.
- **No downgrade:** If an ancestor already received a value from `ParameterSource.COMMANDLINE`, omitting that inherited option on a descendant MUST NOT overwrite the ancestor's value or downgrade its `ParameterSource` to `DEFAULT`, `DEFAULT_MAP`, or `ENVIRONMENT`. If an inherited option is provided only on a descendant, the defining ancestor's `get_parameter_source(name)` is `ParameterSource.COMMANDLINE`.

**R6. Short-option clustering and `--` boundary.**
Short inherited flags may be clustered with local short flags in any order on a descendant command (e.g. `-vx` or `-xv`, where `-v` is inherited and `-x` is local, including short options taking values such as `-vo out.txt`). Any inherited option appearing after `--` on a descendant command is treated strictly as a positional argument and is not parsed as an inherited option.

**R7. Chained groups (`chain=True`).**
In a `Group(chain=True)`, inherited options declared on the chained group (or its ancestors) may appear on any of the chained subcommands (unless locally shadowed by that subcommand) and are accumulated across all chained stages onto the defining ancestor `Context` before the ancestor group's callback runs, following R5's merging rules (`count` summed, `multiple` concatenated in stage order, scalar rightmost-wins).

**R8. Validation, callbacks, and `--help` isolation.**
Type conversion, validation errors (`BadParameter`, `UsageError`), and option `callback` functions for an inherited option execute with the defining ancestor `Context` as the active context (and propagate normally under `standalone_mode=False`, or exit with code `2` under `standalone_mode=True`). Invoking a descendant with `--help` prints the descendant's help and exits with code `0` without running ancestor callbacks or requiring missing required options.

**R9. Help rendering (`Inherited Options` section).**
When formatting `--help` for a descendant command or nested group, any non-shadowed, non-hidden (`hidden=False`) ancestor inherited options are rendered in a separate help section titled `Inherited Options` (formatted with the standard Click section header `Inherited Options:` and option definition list). Options are ordered from nearest ancestor group to root group, preserving declaration order within each ancestor group. If a descendant has no visible non-shadowed inherited options, the `Inherited Options` section is omitted.

**R10. Shell completion (`ShellComplete`).**
On a descendant command or nested group (under `resilient_parsing=True`), `ShellComplete.get_completions(args, incomplete)`:
- Suggests non-shadowed, non-hidden inherited option names when completing an option prefix (before `--`), suppressing any non-multiple, non-count inherited option whose defining ancestor's `ParameterSource` is already `ParameterSource.COMMANDLINE` (whether set before or after the subcommand).
- Completes option values (using the inherited option's type / `shell_complete`) when the preceding token in `args` is an inherited option that expects a value (e.g. `["sub", "--format"]` with `incomplete="j"` completes `"json"`).

**R11. `Context.get_inherited_param`.**
`ctx.get_inherited_param(name, default=None)` walks `ctx`, `ctx.parent`, `ctx.parent.parent`, ... up to the root context and returns `cur.params[name]` for the first context where `name in cur.params`, even when that value is `None`, `False`, `0`, or `""`. If no context in the chain has `name` in `params`, it returns `default`.

## Examples

### Example 1: Post-subcommand binding, short-option clustering, and `get_inherited_param`
```python
import click
from click.testing import CliRunner

@click.group()
@click.option("-v", "--verbose", count=True, inherit=True, help="Increase verbosity.")
@click.pass_context
def cli(ctx, verbose):
    click.echo(f"group:v={verbose}")

@cli.command()
@click.option("-x", is_flag=True)
@click.pass_context
def run(ctx, x):
    click.echo(f"run:x={x},v={ctx.get_inherited_param('verbose')}")

r = CliRunner().invoke(cli, ["-v", "run", "-vx"])
assert r.exit_code == 0
assert r.output == "group:v=2\nrun:x=True,v=2\n"
```

### Example 2: Shadowing and `Inherited Options` help section
```python
@click.group()
@click.option("--format", "fmt", default="text", inherit=True, help="Output format.")
def cli(fmt):
    pass

@cli.command()
def show():
    pass

@cli.command()
@click.option("--format", "fmt", default="raw", help="Local format.")
def raw(fmt):
    click.echo(fmt)

runner = CliRunner()
assert "Inherited Options:" in runner.invoke(cli, ["show", "--help"]).output
assert "Inherited Options:" not in runner.invoke(cli, ["raw", "--help"]).output
assert runner.invoke(cli, ["raw", "--format", "csv"]).output == "csv\n"
```

### Example 3: Shell completion for inherited option names and values
```python
from click.shell_completion import ShellComplete

@click.group()
@click.option("--format", type=click.Choice(["json", "yaml"]), inherit=True)
def cli(format):
    pass

@cli.command()
def export():
    pass

comp = ShellComplete(cli, {}, "cli", "_CLI_COMPLETE")
assert [i.value for i in comp.get_completions(["export"], "--f")] == ["--format"]
assert [i.value for i in comp.get_completions(["export", "--format"], "j")] == ["json"]
assert comp.get_completions(["--format", "json", "export"], "--f") == []
```

## Constraints

- Existing public behavior must remain unchanged when `inherit=False` (the default).
- All existing tests must continue to pass without modifying existing test files.
- No new third-party dependencies may be added.
- Pytest treats warnings as errors; the implementation must not emit warnings.
