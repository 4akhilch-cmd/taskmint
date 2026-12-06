# Disjunctive `UnionType` Parameter Types and Python `T1 | T2` Support: fix the work in progress

> **Starting point: unfinished work.** The working tree already contains a colleague's implementation of the
> feature below, as uncommitted changes (`git diff` shows them). It does not meet the specification: it has
> 3 independent defects, in different parts of the implementation, and each one breaks at least one requirement.
> Find and fix all of them so that every requirement holds. Keep the public interface described below.

## User need

CLI parameters often accept values of multiple types—for instance, an `IntRange(1, 65535)` or `"auto"`, a two-token `(int, int)` or `(str, float)` pair, or a path that also accepts literal keywords. Click currently lacks a disjunctive parameter type, forcing developers to hand-roll custom `ParamType` subclasses for ordered conversion, metavars, help ranges, prompting, resource rollback, and completion. Adding `click.UnionType`, `|` composition, and Python union conversion makes disjunctive types first-class across Click.

## Public interface

- **`click.UnionType(types: collections.abc.Sequence[typing.Any], name: str | None = None)`** (exported at `click.UnionType` and `click.types.UnionType`; subclasses `click.ParamType`, **not** `click.types.CompositeParamType`):
  - `types: tuple[ParamType[Any], ...]` — flattened, converted member `ParamType`s in declaration order.
  - `name: str` — explicit `name` if not `None`, else `"|".join(dict.fromkeys(ty.name for ty in self.types))`.
  - `arity: int` (read-only property) — common member `arity`.
  - `is_composite: bool` (read-only property) — `True` iff `arity > 1`.
  - `envvar_list_splitter: str | None` (read-only property) — first non-`None` member `envvar_list_splitter`, else `None`.
  - Methods: `convert(value, param, ctx)`, `get_metavar(param, ctx) -> str`, `split_envvar_value(rv: str) -> Sequence[str]`, `shell_complete(ctx, param, incomplete) -> list[CompletionItem]`, `to_info_dict() -> dict[str, Any]`.
- **`click.ParamType.__or__(self, other: Any) -> UnionType`** and **`click.ParamType.__ror__(self, other: Any) -> UnionType`**: compose a `ParamType` with another `ParamType`, Python `type`, PEP 604 union, `typing.Union`, `tuple` of types, or callable into a flattened `UnionType`, preserving order.
- **`click.types.convert_type(ty: Any | None = None, default: Any | None = None) -> ParamType[Any]`**: resolves PEP 604 `types.UnionType` and `typing.Union[...]` to a flattened `click.UnionType`, rejecting `None`/`NoneType` with `TypeError`.

## Requirements

**R1. Construction, flattening, and validation.**
`UnionType(types, name=None)` processes `types` left-to-right:
- Any `None` or `type(None)`—directly or nested inside PEP 604 `T | None`, `typing.Union`, or `typing.Optional`—raises `TypeError("UnionType does not accept None or NoneType; use required=False or default=None instead.")`.
- Nested `UnionType`, PEP 604 `T1 | T2`, and `typing.Union` members flatten recursively in place, preserving order.
- Leaf members convert via `click.types.convert_type` (supporting Python types, `(t1, t2)` tuples, callables, and `ParamType` instances; uninstantiated `ParamType` subclasses retain Click's debug `AssertionError`).
- Fewer than two flattened members raises `TypeError("UnionType requires at least two types.")`.
- Differing member arities (e.g. `int` with `Tuple([int, int])`, or `Tuple`s of differing lengths) raise `TypeError("All UnionType members must have the same arity.")`.
- `name` defaults to `"|".join(dict.fromkeys(ty.name for ty in self.types))` when `None`.

**R2. `|` composition and `convert_type`.**
- `ParamType.__or__(other)` returns `UnionType([self, other])` and `ParamType.__ror__(other)` returns `UnionType([other, self])`, flattening chained expressions (`click.INT | click.Choice(["a"]) | click.FLOAT`).
- `click.INT | click.Choice(["a"])`, `int | click.Choice(["a"])`, `click.Choice(["a"]) | int`, `(int | float) | click.Choice(["a"])`, `int | float`, `typing.Union[int, float]`, and `typing.Union[int, float] | click.Choice(["a"])` resolve via `convert_type` (and as `type=` in `Option`, `Argument`, `Parameter`, and `click.prompt`) to a flattened `UnionType` in declaration order.
- `ParamType | None`, `None | ParamType`, `ParamType | type(None)`, `type(None) | ParamType`, `convert_type(int | None)`, and `convert_type(typing.Optional[int])` raise `TypeError` with the R1 `None`/`NoneType` message.
- Unsupported operands to `|` (not a `ParamType`, `type`, union, `tuple`, callable, or `None`, e.g. `click.INT | 42` or `42 | click.INT`) return `NotImplemented`, causing Python to raise `TypeError`.

**R3. Uniform arity, `nargs`, `multiple`, and `--`.**
- `arity` equals the common member `arity`; `is_composite` is `True` iff `arity > 1`.
- For `arity == 1`, `Option` and `Argument` default to `nargs=1`, allow `Argument(..., nargs=-1)`, `nargs=k > 1`, and `multiple=True` (converting each token independently), and accept negative/hyphen-prefixed values after `--`.
- For `arity == k > 1`, `nargs=None` infers `nargs=k`, explicit `nargs=k` succeeds, any `nargs != k` (including `1` or `-1`) raises `ValueError(f"'nargs' must be {u.arity} (or None) for type {u!r}, but it was {nargs}.")`, and `multiple=True` returns a tuple of converted `k`-tuples.

**R4. Ordered conversion, error aggregation, and context.**
- Calling `union(None, param, ctx)` returns `None` without calling members.
- `convert(value, param, ctx)` tries members in order and returns the first successful result (short-circuiting; e.g. `(click.INT | click.FLOAT).convert("42", None, None)` returns `42`, `"3.14"` returns `3.14`).
- Only `click.BadParameter` advances to the next member; other exceptions (`RuntimeError`, `click.Abort`, `KeyboardInterrupt`) propagate immediately.
- If all members raise `BadParameter`, `UnionType.convert` raises `click.BadParameter` (bound to `param` and `ctx`) with `.message == "; ".join(messages)` in declaration order. Under default CLI mode (`CliRunner` / `standalone_mode=True`), Click prints `Error: Invalid value for ...: <msg1>; <msg2>` to stderr and exits with code `2`; under `standalone_mode=False`, `BadParameter` propagates directly.
- `ctx` and `param` (including `None`) forward to members, preserving `ctx.token_normalize_func`, `Choice.case_sensitive`, `ParameterSource` (`COMMANDLINE`, `ENVIRONMENT`, `DEFAULT_MAP`, `DEFAULT`, `PROMPT`), and `default_map`.

**R5. Transactional `Context` resource rollback.**
- When `ctx is not None` and a branch raises `BadParameter` (or any exception), all callbacks registered via `ctx.call_on_close(...)` and context managers entered via `ctx.with_resource(...)` during that attempt close/exit immediately in LIFO order before the next branch starts (or the exception propagates), and do not re-run on `ctx.close()`.
- A `click.File` opened earlier in a failing `Tuple` branch (e.g. `Tuple([File("r"), INT]) | Tuple([STRING, STRING])`) must already be closed before the next branch begins.
- Pre-existing `ctx` resources, parent-context resources (including `Group` and `chain=True`), and succeeding-branch resources stay open until their context closes.

**R6. Metavar synthesis and `Option` help ranges.**
- `get_metavar(param, ctx)` evaluates `ty.get_metavar(param=param, ctx=ctx)` per member (falling back to `ty.name.upper()` if `None`), deduplicates preserving order, and joins with `"|"` (respecting `Option.show_choices`, `ctx.token_normalize_func`, and `Argument` brackets; e.g. `IntRange(1, 65535) | Choice(["auto", "none"])` yields `"INTEGER RANGE|[auto|none]"` or `"INTEGER RANGE|[TEXT]"` with `show_choices=False`). Explicit parameter `metavar=` still takes precedence.
- `Option.get_help_extra(ctx)` includes `"range"` when a `UnionType` has `IntRange` or `FloatRange` members (including subclasses): it collects each standard Click range description (e.g. `1<=x<=10`, `x>=0`, `0<x<1`), deduplicates in order, and joins multiple ranges with `" | "`; otherwise `"range"` is omitted.

**R7. Environment-variable splitting.**
- `envvar_list_splitter` is the first non-`None` member `envvar_list_splitter` in declaration order, else `None`.
- `split_envvar_value(rv)` returns `(rv or "").split(self.envvar_list_splitter)` (whitespace when `None`; `os.path.pathsep` for `click.INT | click.Path()`), governing multi-value `envvar`, `auto_envvar_prefix`, and string `default_map` inputs.

**R8. `click.prompt()` choice display.**
- When `show_choices=True` and `type` in `click.prompt()` or `@click.option(..., prompt=True)` is a `UnionType` (or PEP 604 / `typing.Union` resolving to one) with `Choice` members having choices, append flattened, `str`-converted, deduplicated (in order) choices as ` ({c1}, {c2}, ...)` after `text` and before any `[default]` preview and `prompt_suffix`.
- When `show_choices=False` or no choices exist, omit `(...)`. Invalid input echoes `Error: <combined message>` and re-prompts.

**R9. Shell completion merging and ordering.**
- `shell_complete(ctx, param, incomplete)` invokes each member's `shell_complete` in order, deduplicates `CompletionItem`s by `(item.type, item.value)` keeping the first occurrence (with its `help` and metadata), and stably orders all `item.type == "plain"` items before all `item.type != "plain"` items (`"dir"`, `"file"`, etc.).
- Works with `ShellComplete` (`BashComplete`, `ZshComplete`, `FishComplete`) under `resilient_parsing=True`; parameter-level `shell_complete` callbacks keep precedence.

**R10. Introspection via `to_info_dict()`.**
- `UnionType.to_info_dict()` returns `{"param_type": "UnionType", "name": self.name, "types": [ty.to_info_dict() for ty in self.types]}` in flattened order, propagating through `Parameter`, `Command`, and `Context` `to_info_dict()`.

## Examples

### 1. Range + Choice option: conversion, help, prompt, and errors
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

### 2. Composite union with transactional `File` rollback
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

### 3. Shell completion plain-before-file ordering and deduplication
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

## Constraints

- Preserve existing Click public behavior except where specified above.
- All existing tests in `/app/tests` must pass unmodified.
- No new dependencies; emit no warnings under pytest (`-W error`).
