# Support auto-stripping whitespace in interactive prompts

CLI users often accidentally enter leading or trailing whitespace when typing interactive prompt inputs. CLI authors need `click.prompt` to automatically strip this whitespace by default while providing a way to preserve it when raw input is required.

## Requirements

R1. `click.prompt()` must accept a new `auto_strip` parameter, annotated as `bool` and shown with a public default of `True` in type overloads.
R2. When `auto_strip` evaluates to `True`, user input string values must be stripped of leading and trailing whitespace before checking whether the input is empty and before type conversion or `value_proc` execution.
R3. When `auto_strip` evaluates to `False`, leading and trailing whitespace in user input strings must be preserved.
R4. If stripping whitespace from input produces an empty string (`""`) and a `default` value is provided, `click.prompt()` must treat the input as empty and return the default value.
R5. When `hide_input=True`, `auto_strip` must default to `False` unless `auto_strip=True` is explicitly passed.
R6. When `confirmation_prompt` is enabled, the `auto_strip` rule must apply to the confirmation prompt input in addition to the primary prompt input.

## Public interface

`click.prompt` must accept an `auto_strip` parameter. The public type overloads show `auto_strip: bool = True`. The implementation must distinguish an omitted `auto_strip` argument from an explicit `auto_strip=True` so that when `hide_input=True` and `auto_strip` is omitted, the effective value is `False`.

```python
def prompt(
    text: str,
    default: V | str | None = None,
    hide_input: bool = False,
    confirmation_prompt: bool | str = False,
    type: ParamType[V, str] | type[V] | None = None,
    value_proc: t.Callable[[str], V] | None = None,
    prompt_suffix: str = ": ",
    show_default: bool | str = True,
    err: bool = False,
    show_choices: bool = True,
    auto_strip: bool = True,
) -> V:
    ...
```

## Examples

```python
import click

# Default behavior: auto_strip=True strips leading and trailing whitespace
# User inputs: "  alice  \n"
name = click.prompt("Username")
# name -> "alice"

# Preserve whitespace explicitly with auto_strip=False
# User inputs: "  alice  \n"
raw_name = click.prompt("Username", auto_strip=False)
# raw_name -> "  alice  "

# Password prompt with hide_input=True defaults to auto_strip=False
# User inputs: "  secret  \n"
secret = click.prompt("Password", hide_input=True)
# secret -> "  secret  "
```

## Constraints

- Existing public behavior must not change except as specified above.
- All existing tests in the test suite must continue to pass without modification.
- Do not modify existing test files; add new test cases in appropriate test files.
- No new external dependencies may be added.

## Clarifications
- When `auto_strip` is omitted, its effective value is `True` unless `hide_input=True`, in which case it is `False`.
- Whitespace-only input after stripping is treated as empty for all purposes: if a default is provided, `click.prompt()` returns it; otherwise, `click.prompt()` repeats the input request.
- The code example in the Public interface section is a public type overload; the runtime implementation may use an internal mechanism to detect whether `auto_strip` was provided.
