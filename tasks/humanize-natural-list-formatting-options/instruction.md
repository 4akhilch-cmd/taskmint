# Add `conjunction`, `oxford_comma`, and overflow truncation to `natural_list`

UI authors formatting human-readable lists need support for custom conjunctions (such as `"or"`), optional Oxford (serial) commas, and compact overflow summaries (such as `"Alice, Bob, and 3 more"`). Extending `natural_list` with opt-in keyword-only formatting options provides these capabilities while preserving default output.

## Public interface

- **`humanize.natural_list`** (also **`humanize.lists.natural_list`**):
  ```python
  def natural_list(
      items: Iterable[Any],
      *,
      conjunction: str | None = None,
      oxford_comma: bool = False,
      max_items: int | None = None,
      overflow_format: str = "{count} more",
  ) -> str: ...
  ```
  All four new parameters are keyword-only; passing any of them positionally raises `TypeError`.

## Requirements

**R1. Default compatibility.**
When all keyword arguments are omitted or left at their defaults (`conjunction=None`, `oxford_comma=False`, `max_items=None`, `overflow_format="{count} more"`), `natural_list` preserves exact existing output using `"and"` without a serial comma for 0, 1, 2, and 3+ items.

**R2. Iterable handling and string conversion.**
`items` may be any `Iterable[Any]` (lists, tuples, generators, sets, or custom iterables) and is consumed in a single pass with each element converted via `str(item)`. Empty input returns `""`; single-item input returns `str(item)` regardless of `conjunction`, `oxford_comma`, `max_items`, or `overflow_format`.

**R3. Custom `conjunction`.**
When `conjunction is None`, the joining word defaults to `"and"`. When `conjunction` is provided, it must be a `str` containing at least one non-whitespace character, and replaces `"and"` in the final join (e.g. `conjunction="or"` yields `"a or b"` and `"a, b or c"`). Passing a non-`str`, `""`, or whitespace-only string raises `ValueError` with exact message `conjunction must be a non-empty string`.

**R4. Serial comma (`oxford_comma`).**
When `oxford_comma=True`, outputs with 3 or more rendered tokens place a comma before the conjunction (`", ".join(tokens[:-1]) + f", {conj} {tokens[-1]}"`, e.g. `"a, b, and c"` or `"a, b, or c"`). Outputs with 2 rendered tokens never include a comma (`"a and b"`). When `oxford_comma=False`, outputs with 3 or more tokens omit the serial comma (`"a, b and c"`).

**R5. Overflow truncation (`max_items` and `overflow_format`).**
When `max_items is not None` and the input contains more than `max_items` items, only the first `max_items` stringified items are kept and one overflow token—produced by `overflow_format.format(count=len(items) - max_items)`—is appended as the final token before joining:
- The resulting `max_items + 1` tokens follow R3 and R4 (e.g. `max_items=1` on 3 items yields 2 rendered tokens `"a and 2 more"`, even with `oxford_comma=True`; `max_items=2` on 5 items yields 3 rendered tokens `"a, b and 3 more"`, or `"a, b, and 3 more"` with `oxford_comma=True`).
- When `len(items) <= max_items`, no overflow token is appended and all items are joined normally.

**R6. Parameter validation for `max_items` and `overflow_format`.**
All parameter validation runs before iterating `items` (so invalid arguments fail even on empty iterables):
- When `max_items is not None`, it must be an `int` (not `bool`) strictly greater than `0`; passing `bool` (`True`/`False`), non-`int`, `0`, or a negative integer raises `ValueError` with exact message `max_items must be a positive integer`.
- `overflow_format` must be a `str` that formats cleanly with `overflow_format.format(count=1)`; passing a non-`str`, malformed format syntax (e.g. `"{count"`), positional placeholder (e.g. `"{}"`), or unknown field name (e.g. `"{other}"`) raises `ValueError` with exact message `overflow_format must be a valid format string`.

## Examples

```python
import humanize

humanize.natural_list(["a", "b", "c"])
# 'a, b and c'
humanize.natural_list(["a", "b", "c"], conjunction="or")
# 'a, b or c'
humanize.natural_list(["a", "b", "c"], oxford_comma=True)
# 'a, b, and c'
humanize.natural_list(["a", "b"], oxford_comma=True)
# 'a and b'
humanize.natural_list(["a", "b", "c", "d", "e"], max_items=2)
# 'a, b and 3 more'
humanize.natural_list(["a", "b", "c", "d", "e"], max_items=2, oxford_comma=True)
# 'a, b, and 3 more'
humanize.natural_list(["a", "b", "c"], max_items=1, oxford_comma=True)
# 'a and 2 more'
humanize.natural_list(
    (x for x in ["Alice", "Bob", "Cara", "Dan"]),
    conjunction="or",
    oxford_comma=True,
    max_items=2,
    overflow_format="{count} others",
)
# 'Alice, Bob, or 2 others'
```

## Constraints

- Preserve all existing public behaviour except as stated above.
- All existing tests in `/app/tests` must pass unmodified; do not edit existing tests.
- Add no new dependencies.
