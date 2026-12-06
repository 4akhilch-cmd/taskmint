# Add `strict` input and non-finite validation mode to number formatters

Data-pipeline authors need an opt-in strict validation mode on number formatters that explicitly rejects `NaN`, `Infinity`, booleans, `None`, unparseable strings, and negative precision instead of silently returning unformatted strings or `"NaN"`/`"+Inf"` tokens.

## Public interface

Add a keyword-only `strict: bool = False` parameter to four functions in **`humanize.number`** (and re-exported at **`humanize`**):

```python
humanize.intcomma(value: int | float | str, ndigits: int | None = None, *, strict: bool = False) -> str
humanize.intword(value: int | float | str, format: str = "%.1f", *, strict: bool = False) -> str
humanize.metric(value: float, unit: str = "", precision: int = 3, *, strict: bool = False) -> str
humanize.scientific(value: int | float | str, precision: int = 2, *, strict: bool = False) -> str
```

`strict` is keyword-only on all four functions; passing it positionally raises `TypeError`.

## Requirements

**R1. Default compatibility (`strict=False`).**
When `strict=False` (default), `intcomma`, `intword`, `metric`, and `scientific` preserve exact existing behavior for all inputs, including passthrough strings, `None`, `bool`, non-finite tokens (`"NaN"`, `"+Inf"`, `"-Inf"`), and localization.

**R2. Rejection of `None`, `bool`, and non-numeric types (`strict=True`).**
When `strict=True`, passing `None` or a `bool` (`True`/`False`) as `value` to any of the four functions raises `TypeError` with exact message `value must be a real number, not bool or None`. Passing any other non-numeric, non-`str` type (such as `list`, `dict`, `complex`, or `object()`) raises `TypeError`.

**R3. Rejection of non-finite values (`strict=True`).**
When `strict=True`, passing any non-finite numeric value—`float("nan")`, `float("inf")`, `float("-inf")`, `Decimal("NaN")`, `Decimal("sNaN")`, `Decimal("Infinity")`, `Decimal("-Infinity")`, or case-insensitive strings such as `"nan"`, `"inf"`, `"+inf"`, `"-inf"`, `"Infinity"`, `"-Infinity"` (with optional surrounding whitespace)—to any of the four functions raises `ValueError` with exact message `value must be a finite number`. This includes any other object that defines `__float__` (for example a user class whose `__float__` returns `float("inf")`): such objects are judged by their `float()` value.

**R4. Rejection of unparseable strings (`strict=True`).**
When `strict=True`, passing an unparseable string (such as `"abc"`, `""`, or `"   "`) to any of the four functions raises `ValueError` with a non-empty descriptive message rather than returning the original string.

**R5. Rejection of negative precision / `ndigits` (`strict=True`).**
When `strict=True`, passing a negative `ndigits` (`ndigits < 0`) to `intcomma`, or a negative `precision` (`precision < 0`) to `metric` or `scientific`, raises `ValueError` with exact message `precision must be non-negative`. Zero (`ndigits=0` / `precision=0`) and `ndigits=None` remain valid.

**R6. Valid finite inputs (`strict=True`).**
When `strict=True`:
- Valid finite `int`, `float`, and `Decimal` values (including `0`, `-0.0`, negative numbers, and large integers such as `10**400` in `intcomma` and `10**100` in `intword`) produce output identical to `strict=False`.
- Valid finite numeric strings produce output identical to `strict=False` for `intcomma` (including thousands/decimal separators), `intword` (integer strings), and `scientific`, and in `metric` parse as finite floats matching `metric(float(value), unit=unit, precision=precision)`.
- Any other object that defines `__float__` and has a finite `float()` value (for example `fractions.Fraction(3000, 2)`) is accepted and formatted exactly as its `float()` value would be (`intword(Fraction(3000, 2), strict=True) == "1.5 thousand"`).

## Examples

```python
from decimal import Decimal
import humanize

humanize.intcomma(1_234_567, strict=True)              # '1,234,567'
humanize.intcomma(10**40, strict=True)                 # '10,000,000,000,000,000,000,000,000,000,000,000,000,000'
humanize.intword(1_200_000, strict=True)               # '1.2 million'
humanize.metric(1500, "V", strict=True)                # '1.50 kV'
humanize.metric("1500", "V", strict=True)              # '1.50 kV'
humanize.scientific(Decimal("500"), strict=True)       # '5.00 x 10²'

# Raises TypeError("value must be a real number, not bool or None"):
humanize.intcomma(None, strict=True)
humanize.metric(True, strict=True)

# Raises ValueError("value must be a finite number"):
humanize.intword(float("nan"), strict=True)
humanize.scientific(Decimal("-Infinity"), strict=True)
humanize.intcomma("inf", strict=True)

# Raises ValueError("precision must be non-negative"):
humanize.intcomma(1000, ndigits=-1, strict=True)
humanize.scientific(500, precision=-1, strict=True)
```

## Constraints

- Preserve all existing public behaviour except as stated above.
- All existing tests in `/app/tests` must pass unmodified; do not edit existing tests.
- Add no new dependencies.
