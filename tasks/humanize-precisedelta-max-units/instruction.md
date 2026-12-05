# Add `max_units` truncation and rounding to `precisedelta`

Users rendering long durations in logs and UI badges need `precisedelta` to cap output to the top *N* most significant non-zero units instead of emitting every unit down to `minimum_unit`. Adding an opt-in keyword-only `max_units` parameter bounds the unit count while folding omitted smaller units into the last kept unit.

## Public interface

- **`humanize.precisedelta`** (also **`humanize.time.precisedelta`**):
  ```python
  def precisedelta(
      value: dt.timedelta | float | None,
      minimum_unit: str = "seconds",
      suppress: Iterable[str] = (),
      format: str = "%0.2f",
      *,
      max_units: int | None = None,
  ) -> str: ...
  ```
  `max_units` is keyword-only with default `None`; passing it positionally raises `TypeError`.

## Requirements

**R1. Default compatibility (`max_units=None`).**
When `max_units is None`, `precisedelta` preserves exact existing behavior for all inputs (`timedelta`, `int`, `float`, negative durations, `minimum_unit`, `suppress`, `format`, i18n/pluralization, and unconvertible inputs).

**R2. `max_units` validation.**
When `max_units is not None`, it must be an `int` (not `bool`) greater than `0`. Passing `bool` (`True`/`False`), non-`int` types (`float`, `str`, etc.), `0`, or any negative integer raises `ValueError` with the exact message `max_units must be a positive integer`. Validation occurs before processing `value`, so invalid `max_units` raises `ValueError` even for `None` or unconvertible inputs.

**R3. Unconvertible inputs and `None`.**
After `max_units` validation succeeds, values that cannot be converted to a delta—including `None` (returning `"None"`) and invalid strings (e.g. `"abc"` returning `"abc"`)—continue to return `str(value)`.

**R4. Counting non-zero unsuppressed units.**
Only non-zero units remaining after applying `suppress` and the resolved `minimum_unit` (the next higher unsuppressed unit if `minimum_unit` itself is suppressed) count toward `max_units`; zero-valued intermediate units are skipped. If the count of non-zero unsuppressed units is `<= max_units`, the output is identical to calling `precisedelta` with `max_units=None`.

**R5. Truncation, remainder folding, and carry-over.**
When more than `max_units` non-zero unsuppressed units exist, `precisedelta` emits at most the first `max_units` most significant non-zero units and folds all smaller omitted units into the `max_units`-th kept unit—producing the exact same result as evaluating `precisedelta` with that kept unit as the effective `minimum_unit` under the same `suppress` and `format`:
- The folded unit rounds according to `format`. If its rounded value has a non-zero fractional part, format with `format` and existing pluralization (`1 < v < 2` uses plural, e.g. `"1.50 hours"`). If its rounded value has zero fractional part (e.g. `1.00` or integer `format="%d"`), format as an integer (`"1 hour"`, `"2 days"`).
- Existing carry-over promotion applies after rounding (e.g. `59.98` minutes rounded under `"%0.1f"` to `60.0` promotes to `+1` hour and drops the zero minutes), as do `intcomma` for integer years, `", "` / `" and "` joining, and absolute-value handling of negative durations.

**R6. Zero duration.**
For zero duration (`dt.timedelta(0)`, `0`, `0.0`) or durations that round to zero at the resolved `minimum_unit`, `precisedelta` returns `"0 <resolved minimum_unit>"` (e.g. `"0 seconds"`, `"0 milliseconds"`, or `"0 minutes"` when `seconds` is suppressed) for any `max_units >= 1`.

**R7. Interaction with `suppress`.**
Units in `suppress` are excluded and rolled into remaining unsuppressed units before selecting the top `max_units` non-zero units (e.g. `suppress=["days"]` converts days to hours before counting).

## Examples

```python
import datetime as dt
import humanize

delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
humanize.precisedelta(delta, max_units=1)                       # '2.06 days'
humanize.precisedelta(delta, max_units=2)                       # '2 days and 1.51 hours'
humanize.precisedelta(delta, max_units=3)                       # '2 days, 1 hour and 30.50 minutes'
humanize.precisedelta(delta, max_units=4)                       # '2 days, 1 hour, 30 minutes and 30 seconds'
humanize.precisedelta(delta, suppress=["days"], max_units=2)    # '49 hours and 30.50 minutes'
humanize.precisedelta(dt.timedelta(hours=1, seconds=1), max_units=1)  # '1 hour'
humanize.precisedelta(dt.timedelta(hours=1, minutes=59, seconds=59), format="%0.1f", max_units=2)  # '2 hours'
humanize.precisedelta(dt.timedelta(0), minimum_unit="milliseconds", max_units=1)  # '0 milliseconds'
humanize.precisedelta(None, max_units=2)                        # 'None'
```

## Constraints

- Preserve all existing public behaviour except as stated above.
- All existing tests in `/app/tests` must pass unmodified; do not edit existing tests.
- Add no new dependencies.
