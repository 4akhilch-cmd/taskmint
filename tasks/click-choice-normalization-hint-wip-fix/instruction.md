# Choice: suggest close matches on invalid choice: finish the work in progress

> **Starting point: unfinished work.** The working tree already contains a colleague's implementation of the
> feature below, as uncommitted changes (`git diff` shows them). It is close but does not meet the specification:
> at least one requirement fails. Find what is wrong or missing and finish it so that every requirement holds.
> Keep the public interface described below.

Users who typo a choice value currently get only a bare list of valid choices. Add an opt-in `suggest` mode that appends a single actionable “Did you mean ...?” suggestion when exactly one valid choice is a close match.

## Requirements

- R1. `click.Choice(choices, suggest=False)` must preserve the existing invalid-choice message exactly. There is no wording, formatting, or ordering change when `suggest=False`.
- R2. With `suggest=True`, after conversion fails, Click computes the Levenshtein edit distance between the normalized invalid input and each normalized choice. Insertions, deletions, and substitutions each cost 1; transpositions are not used.
- R3. If exactly one normalized choice string has the minimal distance and that distance is `<= 2` (distance 1 and distance 2 both qualify), the invalid-choice message is the original message followed by a single space and `Did you mean {choice!r}?`, where `{choice}` is that normalized choice rendered with `repr()` exactly like the entries of the existing choice list (so a choice containing `'` is shown in double quotes). The suffix is its own translatable string, looked up at call time through the `_` gettext alias that `click/types.py` already uses for `Choice`'s other messages (for example `_("Did you mean {choice!r}?")`).
- R4. Ties are evaluated over the *distinct* normalized choice strings. If two or more different strings tie for the minimal distance, no suggestion is appended. If several choices normalize to the same string (e.g. `["a", "A"]` with `case_sensitive=False`), that string counts once.
- R5. If the minimal distance is `> 2`, no suggestion is appended.
- R6. Suggestions are calculated using the same normalized strings that appear in the existing invalid-choice list, i.e. both the input and the choices are normalized exactly like `Choice.normalize_choice(value, ctx)` does: this includes case folding when `case_sensitive=False` and the context's `token_normalize_func` when a context is given. The quoted input at the start of the message stays as the user typed it. With `case_sensitive=False`, `Choice(["develop", "deploy"], case_sensitive=False, suggest=True).get_invalid_choice_message("DEVELP", ctx=None)` must return exactly:
  `"'DEVELP' is not one of 'develop', 'deploy'. Did you mean 'develop'?"`
- R7. The suggestion must be part of the `BadParameter` message. In a `click.testing.CliRunner` invocation, `result.stderr` must contain the exact invalid-choice message substring, including the `Did you mean` suffix.

## Public interface

- `click.Choice(choices, case_sensitive=True, suggest: bool = False)`
  - New keyword parameter `suggest`; type `bool`; default `False`.
  - When `False`, behavior is identical to Click 8.5.1.
  - When `True`, invalid-choice messages may have the suffix described above.
- `Choice.suggest`
  - New public attribute storing the `bool` passed to `__init__`.
- `Choice.get_invalid_choice_message(value, ctx)`
  - Signature unchanged.
  - Return value is extended only when `self.suggest is True` and the rules above apply.

## Examples

### Exact method return

```python
import click

choice = click.Choice(["develop", "deploy"], suggest=True)

assert choice.get_invalid_choice_message("develp", ctx=None) == (
    "'develp' is not one of 'develop', 'deploy'. Did you mean 'develop'?"
)
```

### CLI-visible message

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

## Constraints

- With `suggest=False`, all existing behavior is unchanged.
- Existing tests must keep passing.
- Do not modify existing tests.
- No new dependencies. The distance must be the Levenshtein distance defined in R2 (for example, `difflib` similarity ratios do not satisfy R2).
- Do not change choice display, completion, missing-choice messages, metavars, or `Choice.to_info_dict` beyond the message suffix described here.
