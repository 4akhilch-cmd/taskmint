# Support auto-stripping whitespace in interactive prompts

CLI users often accidentally enter leading or trailing whitespace when typing interactive prompt inputs. CLI authors need `click.prompt` to automatically strip this whitespace by default while providing a way to preserve it when raw input is required.

## Requirements

R1. `click.prompt()` must accept a new keyword parameter `auto_strip: bool | None = None`.
R2. When the effective `auto_strip` value is `True`, user input string values must be stripped of leading and trailing whitespace before checking whether the input is empty and before type conversion or `value_proc` execution.
R3. When the effective `auto_strip` value is `False`, leading and trailing whitespace in user input strings must be preserved.
R4. If stripping whitespace from input produces an empty string (`""`) and a `default` value is provided, `click.prompt()` must treat the input as empty and return the default value.
R5. When `auto_strip` is `None` (omitted), its effective value is `True`, except when `hide_input=True`, where it is `False`. An explicit `True` or `False` always wins.
R6. When `confirmation_prompt` is enabled, the `auto_strip` rule must apply to the confirmation prompt input in addition to the primary prompt input.

## Public interface

`click.prompt` (and its type overloads) gain one keyword parameter, `auto_strip: bool | None = None`.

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
    auto_strip: bool | None = None,
) -> V:
    ...
```

## Examples

```python
import click

# Default behavior (auto_strip omitted) strips leading and trailing whitespace
# User inputs: "  alice  \n"
name = click.prompt("Username")
# name -> "alice"

# Preserve whitespace explicitly with auto_strip=False
# User inputs: "  alice  \n"
raw_name = click.prompt("Username", auto_strip=False)
# raw_name -> "  alice  "

# With hide_input=True, an omitted auto_strip does not strip
# User inputs: "  secret  \n"
secret = click.prompt("Password", hide_input=True)
# secret -> "  secret  "
```

## Constraints

- Existing public behavior must not change except as specified above.
- All existing tests in the test suite must continue to pass without modification.
- No new external dependencies may be added.

## Clarifications
- Whitespace-only input after stripping is treated as empty for all purposes: if a default is provided, `click.prompt()` returns it; otherwise, `click.prompt()` repeats the input request.
- With `confirmation_prompt` and an effective `auto_strip=True`, whitespace-only confirmation input is empty (the confirmation request is repeated, no mismatch error). When the default was used for the first input, the confirmation input is compared with the default after stripping it the same way (typing `fallback` or `  fallback  ` confirms `default="  fallback  "`); the returned value is still the unstripped default.
