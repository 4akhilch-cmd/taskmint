# Add percentage formatter with boundary clamping and locale support

Analytics and progress displays need a percentage formatter that converts numeric ratios or percentage values into localized percentage strings without misleadingly rounding tiny positive values to `0.0%` or near-complete values to `100.0%`. Add a `percentage` helper to `humanize.number` and re-export it from the top-level `humanize` package.

## Public interface

Add the following function to `humanize.number` and re-export it in `humanize` (including `humanize.__all__`):

```python
def percentage(
    value: int | float | Decimal,
    *,
    precision: int = 1,
    from_ratio: bool = True,
    strip_zeros: bool = False,
    clamp_extremes: bool = False,
    signed: bool = False,
) -> str:
```

## Requirements

R1. **Scaling, Decimal rounding, and locale formatting.** Convert `int` and `float` inputs via `Decimal(str(value))` and use `Decimal` inputs directly. Multiply by `100` when `from_ratio=True` and use the value as-is when `from_ratio=False`. Quantize to `precision` decimal places using `Decimal` `ROUND_HALF_UP`, append `%`, and replace `.` with the active locale's `humanize.i18n.decimal_separator()`. Do not insert thousands separators. When `precision == 0`, emit no decimal separator or fractional digits.

R2. **Zero normalization.** Exact `0`, `-0.0`, `Decimal("-0")`, and any non-zero value that rounds to zero (when not clamped by `R4`) format as positive zero without a leading `-` sign: `'0.0%'` for `precision=1`, `'0%'` when `precision=0` or `strip_zeros=True`, and using the active locale's decimal separator when fractional digits are shown.

R3. **Trailing zero stripping.** When `strip_zeros=True` and `precision > 0`, strip trailing `'0'` digits from the fractional part and strip the decimal separator if no fractional digits remain (e.g., `1.0` -> `'100%'`, `0.125` with `precision=2` -> `'12.5%'`). When `strip_zeros=False`, always retain exactly `precision` fractional digits.

R4. **Extreme boundary clamping.** When `clamp_extremes=True`, let `pct` be the exact scaled percentage (`value * 100` if `from_ratio=True`, else `value`) and let `step = Decimal(10) ** -precision`:
- If `0 < pct < step`, return `f"<{step_str}%"` where `step_str` is `step` formatted at `precision` decimal places with the active locale's decimal separator (e.g., `'<0.1%'` for `precision=1`, `'<0.01%'` for `precision=2`, `'<1%'` for `precision=0`).
- If `pct < 100` and `pct` rounded at `precision` equals `100`, return `f">{upper_str}%"` where `upper_str` is `100 - step` formatted at `precision` decimal places with the active locale's decimal separator (e.g., `'>99.9%'` for `precision=1`, `'>99%'` for `precision=0`).
- Exact `0`, exact `100%`, negative values (`pct < 0`), and values strictly above `100%` (`pct > 100`) are never clamped.

R5. **Explicit sign.** When `signed=True`, prefix strictly positive non-clamped formatted results with `'+'` (e.g., `0.05` -> `'+5.0%'`), keep `'-'` for negative formatted results, omit any sign on zero-normalized results (`R2`), and do not add `'+'` to clamped `<...%` or `>...%` results (`R4`).

R6. **Validation.**
- If `value` is a `bool`, `None`, or not an instance of `(int, float, Decimal)`, raise `TypeError`.
- If `value` is non-finite (`NaN`, `+inf`, `-inf` for either `float` or `Decimal`), raise `ValueError` with exact message `'value must be finite'`.
- If `precision` is a `bool`, not an `int`, or `< 0`, raise `ValueError` with exact message `'precision must be a non-negative integer'`.

## Examples

```python
>>> import humanize
>>> humanize.percentage(0.1234)
'12.3%'
>>> humanize.percentage(12.34, from_ratio=False)
'12.3%'
>>> humanize.percentage(0.0004, clamp_extremes=True)
'<0.1%'
>>> humanize.percentage(0.9996, clamp_extremes=True)
'>99.9%'
>>> humanize.percentage(1.0, strip_zeros=True)
'100%'
>>> humanize.percentage(0.05, signed=True)
'+5.0%'
```

## Constraints

- Existing public behaviour in `humanize` must not change except for adding `percentage`.
- All existing tests must continue to pass; do not modify existing tests.
- Do not add any new runtime dependencies.
