# Two changes in one: Inherited Group Options Across Subcommand Hierarchies; Disjunctive `UnionType` Parameter Types and Python `T1 | T2` Support

This task ships two independent features of the same library together. Implement both; each part has its own requirements (Part 1: R1-R11; Part 2: R12-R21), and all of them are checked.

## Part 1: Inherited Group Options Across Subcommand Hierarchies

### User Need

Users of multi-level Click CLIs expect global options declared on a parent `Group` (such as `-v/--verbose`, `--config`, or `--tag`) to work whether placed before or after a subcommand name. Click currently rejects ancestor options placed after a subcommand unless duplicated on every command. This feature adds opt-in inherited options that propagate down subcommand hierarchies with deterministic shadowing, cross-level accumulation, ancestor binding before callbacks run, help rendering, and shell completion.

### Public Interface

1. **`click.Option`** (and `click.core.Option`, accepted via `@click.option(...)`):
   - New keyword parameter `inherit: bool = False` on `Option.__init__`.
   - Stored as public boolean attribute `Option.inherit: bool`.
   - `Option.to_info_dict()` includes `"inherit": True` when `self.inherit` is `True`, and omits `"inherit"` when `self.inherit` is `False` (leaving existing `to_info_dict()` output unchanged for non-inherited options).

2. **`click.Context.get_inherited_param`** (and `click.core.Context.get_inherited_param`):
   - Signature: `def get_inherited_param(self, name: str, default: t.Any = None) -> t.Any`
   - Walks from `self` upward through `parent` contexts to the root and returns the first `ctx.params[name]` where `name in ctx.params`, or `default` if no context in the chain contains `name`.

### Requirements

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

### Examples

#### Example 1: Post-subcommand binding, short-option clustering, and `get_inherited_param`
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

#### Example 2: Shadowing and `Inherited Options` help section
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

#### Example 3: Shell completion for inherited option names and values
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

### Constraints

- Existing public behavior must remain unchanged when `inherit=False` (the default).
- All existing tests must continue to pass without modifying existing test files.
- No new third-party dependencies may be added.
- Pytest treats warnings as errors; the implementation must not emit warnings.

## Part 2: Disjunctive `UnionType` Parameter Types and Python `T1 | T2` Support

### User need

CLI parameters often accept values of multiple types—for instance, an `IntRange(1, 65535)` or `"auto"`, a two-token `(int, int)` or `(str, float)` pair, or a path that also accepts literal keywords. Click currently lacks a disjunctive parameter type, forcing developers to hand-roll custom `ParamType` subclasses for ordered conversion, metavars, help ranges, prompting, resource rollback, and completion. Adding `click.UnionType`, `|` composition, and Python union conversion makes disjunctive types first-class across Click.

### Public interface

- **`click.UnionType(types: collections.abc.Sequence[typing.Any], name: str | None = None)`** (exported at `click.UnionType` and `click.types.UnionType`; subclasses `click.ParamType`, **not** `click.types.CompositeParamType`):
  - `types: tuple[ParamType[Any], ...]` — flattened, converted member `ParamType`s in declaration order.
  - `name: str` — explicit `name` if not `None`, else `"|".join(dict.fromkeys(ty.name for ty in self.types))`.
  - `arity: int` (read-only property) — common member `arity`.
  - `is_composite: bool` (read-only property) — `True` iff `arity > 1`.
  - `envvar_list_splitter: str | None` (read-only property) — first non-`None` member `envvar_list_splitter`, else `None`.
  - Methods: `convert(value, param, ctx)`, `get_metavar(param, ctx) -> str`, `split_envvar_value(rv: str) -> Sequence[str]`, `shell_complete(ctx, param, incomplete) -> list[CompletionItem]`, `to_info_dict() -> dict[str, Any]`.
- **`click.ParamType.__or__(self, other: Any) -> UnionType`** and **`click.ParamType.__ror__(self, other: Any) -> UnionType`**: compose a `ParamType` with another `ParamType`, Python `type`, PEP 604 union, `typing.Union`, `tuple` of types, or callable into a flattened `UnionType`, preserving order.
- **`click.types.convert_type(ty: Any | None = None, default: Any | None = None) -> ParamType[Any]`**: resolves PEP 604 `types.UnionType` and `typing.Union[...]` to a flattened `click.UnionType`, rejecting `None`/`NoneType` with `TypeError`.

### Requirements

**R12. Construction, flattening, and validation.**
`UnionType(types, name=None)` processes `types` left-to-right:
- Any `None` or `type(None)`—directly or nested inside PEP 604 `T | None`, `typing.Union`, or `typing.Optional`—raises `TypeError("UnionType does not accept None or NoneType; use required=False or default=None instead.")`.
- Nested `UnionType`, PEP 604 `T1 | T2`, and `typing.Union` members flatten recursively in place, preserving order.
- Leaf members convert via `click.types.convert_type` (supporting Python types, `(t1, t2)` tuples, callables, and `ParamType` instances; uninstantiated `ParamType` subclasses retain Click's debug `AssertionError`).
- Fewer than two flattened members raises `TypeError("UnionType requires at least two types.")`.
- Differing member arities (e.g. `int` with `Tuple([int, int])`, or `Tuple`s of differing lengths) raise `TypeError("All UnionType members must have the same arity.")`.
- `name` defaults to `"|".join(dict.fromkeys(ty.name for ty in self.types))` when `None`.

**R13. `|` composition and `convert_type`.**
- `ParamType.__or__(other)` returns `UnionType([self, other])` and `ParamType.__ror__(other)` returns `UnionType([other, self])`, flattening chained expressions (`click.INT | click.Choice(["a"]) | click.FLOAT`).
- `click.INT | click.Choice(["a"])`, `int | click.Choice(["a"])`, `click.Choice(["a"]) | int`, `(int | float) | click.Choice(["a"])`, `int | float`, `typing.Union[int, float]`, and `typing.Union[int, float] | click.Choice(["a"])` resolve via `convert_type` (and as `type=` in `Option`, `Argument`, `Parameter`, and `click.prompt`) to a flattened `UnionType` in declaration order.
- `ParamType | None`, `None | ParamType`, `ParamType | type(None)`, `type(None) | ParamType`, `convert_type(int | None)`, and `convert_type(typing.Optional[int])` raise `TypeError` with the R12 `None`/`NoneType` message.
- Unsupported operands to `|` (not a `ParamType`, `type`, union, `tuple`, callable, or `None`, e.g. `click.INT | 42` or `42 | click.INT`) return `NotImplemented`, causing Python to raise `TypeError`.

**R14. Uniform arity, `nargs`, `multiple`, and `--`.**
- `arity` equals the common member `arity`; `is_composite` is `True` iff `arity > 1`.
- For `arity == 1`, `Option` and `Argument` default to `nargs=1`, allow `Argument(..., nargs=-1)`, `nargs=k > 1`, and `multiple=True` (converting each token independently), and accept negative/hyphen-prefixed values after `--`.
- For `arity == k > 1`, `nargs=None` infers `nargs=k`, explicit `nargs=k` succeeds, any `nargs != k` (including `1` or `-1`) raises `ValueError(f"'nargs' must be {u.arity} (or None) for type {u!r}, but it was {nargs}.")`, and `multiple=True` returns a tuple of converted `k`-tuples.

**R15. Ordered conversion, error aggregation, and context.**
- Calling `union(None, param, ctx)` returns `None` without calling members.
- `convert(value, param, ctx)` tries members in order and returns the first successful result (short-circuiting; e.g. `(click.INT | click.FLOAT).convert("42", None, None)` returns `42`, `"3.14"` returns `3.14`).
- Only `click.BadParameter` advances to the next member; other exceptions (`RuntimeError`, `click.Abort`, `KeyboardInterrupt`) propagate immediately.
- If all members raise `BadParameter`, `UnionType.convert` raises `click.BadParameter` (bound to `param` and `ctx`) with `.message == "; ".join(messages)` in declaration order. Under default CLI mode (`CliRunner` / `standalone_mode=True`), Click prints `Error: Invalid value for ...: <msg1>; <msg2>` to stderr and exits with code `2`; under `standalone_mode=False`, `BadParameter` propagates directly.
- `ctx` and `param` (including `None`) forward to members, preserving `ctx.token_normalize_func`, `Choice.case_sensitive`, `ParameterSource` (`COMMANDLINE`, `ENVIRONMENT`, `DEFAULT_MAP`, `DEFAULT`, `PROMPT`), and `default_map`.

**R16. Transactional `Context` resource rollback.**
- When `ctx is not None` and a branch raises `BadParameter` (or any exception), all callbacks registered via `ctx.call_on_close(...)` and context managers entered via `ctx.with_resource(...)` during that attempt close/exit immediately in LIFO order before the next branch starts (or the exception propagates), and do not re-run on `ctx.close()`.
- A `click.File` opened earlier in a failing `Tuple` branch (e.g. `Tuple([File("r"), INT]) | Tuple([STRING, STRING])`) must already be closed before the next branch begins.
- Pre-existing `ctx` resources, parent-context resources (including `Group` and `chain=True`), and succeeding-branch resources stay open until their context closes.

**R17. Metavar synthesis and `Option` help ranges.**
- `get_metavar(param, ctx)` evaluates `ty.get_metavar(param=param, ctx=ctx)` per member (falling back to `ty.name.upper()` if `None`), deduplicates preserving order, and joins with `"|"` (respecting `Option.show_choices`, `ctx.token_normalize_func`, and `Argument` brackets; e.g. `IntRange(1, 65535) | Choice(["auto", "none"])` yields `"INTEGER RANGE|[auto|none]"` or `"INTEGER RANGE|[TEXT]"` with `show_choices=False`). Explicit parameter `metavar=` still takes precedence.
- `Option.get_help_extra(ctx)` includes `"range"` when a `UnionType` has `IntRange` or `FloatRange` members (including subclasses): it collects each standard Click range description (e.g. `1<=x<=10`, `x>=0`, `0<x<1`), deduplicates in order, and joins multiple ranges with `" | "`; otherwise `"range"` is omitted.

**R18. Environment-variable splitting.**
- `envvar_list_splitter` is the first non-`None` member `envvar_list_splitter` in declaration order, else `None`.
- `split_envvar_value(rv)` returns `(rv or "").split(self.envvar_list_splitter)` (whitespace when `None`; `os.path.pathsep` for `click.INT | click.Path()`), governing multi-value `envvar`, `auto_envvar_prefix`, and string `default_map` inputs.

**R19. `click.prompt()` choice display.**
- When `show_choices=True` and `type` in `click.prompt()` or `@click.option(..., prompt=True)` is a `UnionType` (or PEP 604 / `typing.Union` resolving to one) with `Choice` members having choices, append flattened, `str`-converted, deduplicated (in order) choices as ` ({c1}, {c2}, ...)` after `text` and before any `[default]` preview and `prompt_suffix`.
- When `show_choices=False` or no choices exist, omit `(...)`. Invalid input echoes `Error: <combined message>` and re-prompts.

**R20. Shell completion merging and ordering.**
- `shell_complete(ctx, param, incomplete)` invokes each member's `shell_complete` in order, deduplicates `CompletionItem`s by `(item.type, item.value)` keeping the first occurrence (with its `help` and metadata), and stably orders all `item.type == "plain"` items before all `item.type != "plain"` items (`"dir"`, `"file"`, etc.).
- Works with `ShellComplete` (`BashComplete`, `ZshComplete`, `FishComplete`) under `resilient_parsing=True`; parameter-level `shell_complete` callbacks keep precedence.

**R21. Introspection via `to_info_dict()`.**
- `UnionType.to_info_dict()` returns `{"param_type": "UnionType", "name": self.name, "types": [ty.to_info_dict() for ty in self.types]}` in flattened order, propagating through `Parameter`, `Command`, and `Context` `to_info_dict()`.

### Examples

#### 1. Range + Choice option: conversion, help, prompt, and errors
```python
import click
from click.testing import CliRunner

@click.command()
@click.option("--port", type=click.IntRange(1, 65535) | click.Choice(["auto", "none"]), prompt="Port")
def serve(port):
    click.echo(f"{type(port).__name__}:{port}")

runner = CliRunner()
assert runner.invoke(serve, ["--port", "8080"]).output == "int:8080\n"
assert runner.invoke(serve, ["--port", "auto"]).output == "str:auto\n"

bad = runner.invoke(serve, ["--port", "0"])
assert bad.exit_code == 2
assert "0 is not in the range 1<=x<=65535.; '0' is not one of 'auto', 'none'." in bad.output

help_out = runner.invoke(serve, ["--help"]).output
assert "--port INTEGER RANGE|[auto|none]" in help_out and "[1<=x<=65535]" in help_out

prompted = runner.invoke(serve, input="auto\n")
assert "Port (auto, none): " in prompted.output and "str:auto\n" in prompted.output
```

#### 2. Composite union with transactional `File` rollback
```python
import click
from click.testing import CliRunner

opened = []

class TrackingFile(click.File):
    def convert(self, value, param, ctx):
        fh = super().convert(value, param, ctx)
        opened.append(fh)
        return fh

@click.command()
@click.option("--target", type=click.Tuple([TrackingFile("r"), click.INT]) | click.Tuple([click.STRING, click.STRING]))
def run(target):
    click.echo(f"{target!r} closed={opened[0].closed}")

runner = CliRunner()
with runner.isolated_filesystem():
    with open("a.txt", "w") as f:
        f.write("hi")
    res = runner.invoke(run, ["--target", "a.txt", "not-an-int"])
    assert res.exit_code == 0 and res.output == "('a.txt', 'not-an-int') closed=True\n"
```

#### 3. Shell completion plain-before-file ordering and deduplication
```python
import click
from click.shell_completion import ShellComplete

@click.command()
@click.argument("src", type=click.File() | click.Path() | click.Choice(["stdin", "stderr"]))
def ingest(src):
    pass

items = ShellComplete(ingest, {}, "ingest", "INGEST_COMPLETE").get_completions([], "st")
assert [(i.type, i.value) for i in items] == [("plain", "stdin"), ("plain", "stderr"), ("file", "st")]
```

### Constraints

- Preserve existing Click public behavior except where specified above.
- All existing tests in `/app/tests` must pass unmodified.
- No new dependencies; emit no warnings under pytest (`-W error`).
