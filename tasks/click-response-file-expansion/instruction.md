# Response-File (`@file`) Argument Expansion

## User Need

Large CLI invocations often exceed shell line-length limits or reuse shared flag sets across runs. Click needs opt-in response-file (`@file`) expansion that supports nested relative includes, cycle and depth protection, `--` end-of-options boundaries, `Group` subcommand boundaries, parameter source attribution, and shell completion.

## Public Interface

1. **`click.Context.__init__`** (and `click.core.Context.__init__`) accepts two new optional keyword parameters:
   - `response_file_prefix: str | None = None`
   - `max_response_file_depth: int | None = None`
   Both are exposed as public attributes on `Context`:
   - `ctx.response_file_prefix: str | None`
   - `ctx.max_response_file_depth: int` (defaults to `8` when `None` and no parent context is provided).
   When response files are configured on the context (`response_file_prefix` is not `None`, or `max_response_file_depth` is not `8`), `Context.to_info_dict()` also includes `"response_file_prefix": self.response_file_prefix` and `"max_response_file_depth": self.max_response_file_depth`; otherwise its output is unchanged, so existing `to_info_dict()` results stay exactly as they are.

2. **`click.ParameterSource.RESPONSE_FILE`** (and `click.core.ParameterSource.RESPONSE_FILE`):
   - New member of the `ParameterSource` `IntEnum`, ordered strictly between `COMMANDLINE` and `ENVIRONMENT`:
     `PROMPT < COMMANDLINE < RESPONSE_FILE < ENVIRONMENT < DEFAULT_MAP < DEFAULT`.

3. **`click.ResponseFileError`** (exported from both `click` and `click.exceptions`):
   - Subclass of `click.UsageError` (inherits `exit_code = 2`).
   - Signature:
     ```python
     class ResponseFileError(UsageError):
         filename: str
         chain: tuple[str, ...]

         def __init__(
             self,
             message: str,
             filename: str = "",
             chain: cabc.Sequence[str] = (),
             ctx: Context | None = None,
         ) -> None: ...
     ```
   - Stores `self.filename = filename`, `self.chain = tuple(chain)`, and passes `message` and `ctx` to `UsageError.__init__`.
   - Under `standalone_mode=False`, `ResponseFileError` propagates directly; under `standalone_mode=True` (including `CliRunner`), Click prints the formatted error to stderr and exits with code `2`.

## Requirements

**R1. Configuration validation and opt-in default.**
When `response_file_prefix` is `None` (the default), Click performs no response-file expansion or unescaping and all existing parsing behavior is preserved unchanged. If `response_file_prefix` is not `None`, it must be a non-empty `str` containing no whitespace characters; otherwise `Context.__init__` raises `ValueError("response_file_prefix must be a non-empty string without whitespace.")`. If `max_response_file_depth` is not `None`, it must be an `int` (not a `bool`) `>= 1`; otherwise `Context.__init__` raises `ValueError("max_response_file_depth must be an integer >= 1.")`.

**R2. Context inheritance and metadata.**
A child `Context` created with a `parent` inherits `parent.response_file_prefix` when `response_file_prefix` is `None`, and inherits `parent.max_response_file_depth` when `max_response_file_depth` is `None`. Passing an explicit non-`None` value (including via a subcommand's `context_settings`) overrides the inherited setting for that context and its descendants. When response files are configured (as defined in Public Interface item 1), `Context.to_info_dict()` reports the context's effective `"response_file_prefix"` and `"max_response_file_depth"`.

**R3. Prefix matching, escaping, and `--` boundary.**
Let `P = ctx.response_file_prefix` (when not `None`). For each token before a `--` end-of-options sentinel is encountered:
- A token equal to `P` (bare prefix) is kept literally as `P`.
- A token starting with `P + P` (escaped prefix, e.g. `"@@literal"` or `"@@"` when `P == "@"`) is unescaped once by stripping one leading `P`, yielding `token[len(P):]` as a literal token without expansion. Unescaping also applies inside response files and does not trigger re-expansion.
- Any other token starting with `P` treats `token[len(P):]` as a response-file path and expands its tokens in place. This applies to any standalone token starting with `P` before `--` (including a token immediately following an option flag such as `--name @name.rsp`), while inline `--opt=@val` tokens do not start with `P` and are untouched.
- Once `--` is encountered, `--` ends option parsing as usual and no subsequent token is expanded or unescaped (`@file` stays `@file`, `@@file` stays `@@file`).

**R4. Response-file syntax and quoting.**
Response files are read as UTF-8 text (`encoding="utf-8"`) line by line. Lines whose left-stripped content is empty or starts with `#` are ignored as blank or comment lines. Every other line is split into tokens using POSIX shell quoting (`shlex.split(line, comments=False, posix=True)`), so `#` characters inside non-comment lines (e.g. `--color #ff0000`) are preserved as literal data. If `shlex.split` raises `ValueError` (such as an unclosed quote), parsing raises `ResponseFileError` with `filename` set to the offending file's path, `chain` set to the active canonical include chain ending at that file, `ctx` set to the active `Context`, and message ``f"Invalid syntax in response file {filename!r}: {reason}"`` (where `reason` is `str(exc)`).

**R5. Relative nested include resolution.**
A response file referenced from the command line is resolved relative to the current working directory. A response file referenced from inside another response file `parent_file` is resolved relative to `parent_file`'s directory (`os.path.dirname(os.path.abspath(parent_file))`) when the nested path is relative; absolute paths are used as-is.

**R6. Cycle detection, depth limit, and I/O errors.**
Canonical paths (`os.path.realpath`) are tracked along the active include stack (`chain` is the tuple of canonical paths from outermost to innermost, including the failing target at the end). Checks occur in this order before opening a target file:
1. **Cycle:** If the target's canonical path is already in the active ancestor stack, raise `ResponseFileError` with `filename=target_path`, `chain`, `ctx`, and message ``f"Circular response file include detected: {' -> '.join(chain)}"``.
2. **Depth limit:** A top-level CLI response file has depth `1`; a file included from depth `d` has depth `d + 1`. If `depth > ctx.max_response_file_depth`, raise `ResponseFileError` with `filename=target_path`, `chain`, `ctx`, and message ``f"Maximum response file depth ({ctx.max_response_file_depth}) exceeded while including {filename!r}."``.
3. **Read/decode failure:** If opening or reading the file raises `OSError` (e.g. missing file, directory, permission denied) or `UnicodeDecodeError`, raise `ResponseFileError` with `filename=target_path`, `chain`, `ctx`, and message ``f"Could not read response file {filename!r}: {reason}"`` (where `reason` is `exc.strerror or str(exc)` for `OSError` and `str(exc)` for `UnicodeDecodeError`).
Including the same file twice as siblings (non-nested, e.g. `["@a.rsp", "@a.rsp"]`) is valid and is not a cycle.

**R7. `--` inside a response file.**
If a `--` token is produced by expanding a response file, it immediately terminates option parsing and disables response-file expansion and `P + P` unescaping for all remaining tokens—including later tokens in that response file, remaining tokens in any enclosing parent response files, and all remaining tokens from the command line.

**R8. `Group` boundaries and subcommand delegation.**
In a `Group` with `allow_interspersed_args=False` (the default for `Group`), once the subcommand name token is encountered (whether from the CLI or expanded from a response file), option parsing and response-file expansion for the group stop immediately. All remaining tokens (from the current response file, enclosing response files, and the CLI) are forwarded unexpanded to the subcommand, where they are parsed and expanded under the subcommand's own `Context` (respecting any overridden `response_file_prefix` or `max_response_file_depth` in the subcommand's `context_settings`, and resolving forwarded relative paths against CWD). In a `Group` with `chain=True`, each chained subcommand receives and expands its own tokens before its own `--`. In a `Group` with `allow_interspersed_args=True`, group-level expansion continues across the stream until `--` or end of input.

**R9. `ParameterSource.RESPONSE_FILE` and precedence.**
Parameters populated from response files record `ParameterSource.RESPONSE_FILE` via `ctx.get_parameter_source(name)`, overriding `ENVIRONMENT`, `DEFAULT_MAP`, and `DEFAULT`.
- **Single-value options:** Left-to-right token order determines the winning value, and `get_parameter_source` reflects the winning occurrence's source (`["@a.rsp", "--opt", "cli"]` -> `COMMANDLINE`; `["--opt", "cli", "@a.rsp"]` -> `RESPONSE_FILE`). If an option's flag and value come from different sources, that occurrence's source is `COMMANDLINE` if either came from the CLI, else `RESPONSE_FILE`.
- **Multi-value options (`multiple=True`, `count=True`) and multi-value arguments (`nargs > 1` or `nargs == -1`):** Values accumulate in left-to-right order; the source is `RESPONSE_FILE` if all contributing tokens came from response files, and `COMMANDLINE` if any contributing token came from the CLI.
- **Single-value arguments (`nargs=1`):** Source matches the token's origin (`RESPONSE_FILE` or `COMMANDLINE`).
- Expanded option names respect `ctx.token_normalize_func` identically to CLI tokens.

**R10. `resilient_parsing=True` behavior.**
When `ctx.resilient_parsing` is `True`, any condition that would raise `ResponseFileError` (missing/unreadable file, cycle, depth limit, or invalid quoting) does not raise; the offending response-file token is skipped (producing no tokens) and parsing continues with remaining tokens, while valid preceding and subsequent response files still expand normally.

**R11. Shell completion integration.**
When `ShellComplete.get_completions(args, incomplete)` runs against a resolved context whose `response_file_prefix` is `P` (not `None`):
- Preceding `args` are parsed under `resilient_parsing=True`, so valid response files in `args` expand (affecting subcommand resolution and `--` detection) while broken response files are silently skipped.
- If `--` has not appeared (neither directly in `args` nor via expansion of a valid response file in `args`) and `incomplete` starts with `P` and does not start with `P + P`, `get_completions` returns `[CompletionItem(incomplete[len(P):], type="file")]`.
- Otherwise (after `--`, when `incomplete` starts with `P + P`, or when `response_file_prefix` is `None`), normal Click completion behavior applies.

## Examples

### Example 1: Nested relative includes, escaping, and source precedence
```python
from pathlib import Path
import click
from click.testing import CliRunner

@click.command(context_settings={"response_file_prefix": "@"})
@click.option("--mode", default="dev")
@click.option("--tag", multiple=True)
@click.argument("target")
@click.pass_context
def build(ctx, mode, tag, target):
    click.echo(f"{mode}:{ctx.get_parameter_source('mode').name}")
    click.echo(f"{list(tag)}:{ctx.get_parameter_source('tag').name}")
    click.echo(target)

runner = CliRunner()
with runner.isolated_filesystem():
    Path("sub").mkdir()
    Path("sub/base.rsp").write_text("# shared\n--mode prod\n--tag v1\n", encoding="utf-8")
    Path("sub/top.rsp").write_text("@base.rsp\n--tag v2\n", encoding="utf-8")
    res = runner.invoke(build, ["@sub/top.rsp", "--tag", "cli", "@@literal"])
    assert res.exit_code == 0
    assert res.output == "prod:RESPONSE_FILE\n['v1', 'v2', 'cli']:COMMANDLINE\n@literal\n"
```

### Example 2: Group boundary with subcommand prefix override
```python
@click.group(context_settings={"response_file_prefix": "@"})
@click.option("--verbose", is_flag=True)
def cli(verbose):
    pass

@cli.command(context_settings={"response_file_prefix": "+"})
@click.argument("items", nargs=-1)
def run(items):
    click.echo(" ".join(items))

# Invoking cli with ["@group.rsp"] where group.rsp contains:
#   --verbose run @not-expanded +sub.rsp
# stops group expansion at "run" and forwards ["@not-expanded", "+sub.rsp"] to `run`,
# which keeps "@not-expanded" literal and expands "+sub.rsp".
```

### Example 3: Shell completion with `@` prefix and resilient parsing
```python
from click.shell_completion import ShellComplete

comp = ShellComplete(build, {}, "build", "_BUILD_COMPLETE")
items = comp.get_completions(["@missing.rsp"], "@sub/b")
assert len(items) == 1 and items[0].type == "file" and items[0].value == "sub/b"

# After --, response-file completion is disabled:
assert comp.get_completions(["--"], "@sub/b") != items
```

## Constraints

- Existing public behavior must remain unchanged when `response_file_prefix` is `None`.
- All existing tests must continue to pass without modifying existing test files.
- No new third-party dependencies may be added.
- Pytest treats warnings as errors; the implementation must not emit warnings.
