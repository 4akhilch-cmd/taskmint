# Add Compact Suffixes and Trailing-Zero Trimming to `intword`: finish the work in progress

> **Starting point: unfinished work.** The working tree already contains a colleague's implementation of the
> feature below, as uncommitted changes (`git diff` shows them). It is close but does not meet the specification:
> at least one requirement fails. Find what is wrong or missing and finish it so that every requirement holds.
> Keep the public interface described below.

Dashboard and telemetry developers frequently need compact abbreviated numbers such as `"1.5K"` or `"2M"` without maintaining custom suffix tables. Extending `humanize.intword` with opt-in compact suffix formatting and trailing-zero trimming provides concise, locale-aware abbreviations while preserving existing defaults.

## Public interface

- `humanize.intword(value: NumberOrString, format: str = "%.1f", *, compact: bool = False, strip_zeros: bool = False) -> str` (defined in `humanize.number` and re-exported as `humanize.intword`):
  - `compact: bool = False` — keyword-only flag enabling attached short unit suffixes.
  - `strip_zeros: bool = False` — keyword-only flag stripping insignificant trailing fractional zeros and any dangling decimal separator.

## Requirements

**R1. Default compatibility.**
When `compact=False` and `strip_zeros=False`, `intword` produces exact existing output for all inputs, including standard word suffixes, spaces, locale separators, non-finite values, and unparseable values.

**R2. Compact suffix scale and formatting.**
When `compact=True`:
- Finite numeric inputs with `abs(int(value)) < 1000` return `str(int(value))` with no suffix (e.g. `0` -> `"0"`, `999` -> `"999"`, `-500` -> `"-500"`).
- Values with `abs(int(value)) >= 1000` scale by powers of `1000` using attached suffixes with no intervening space: `K` (`10^3`), `M` (`10^6`), `B` (`10^9`), `T` (`10^12`), `Qa` (`10^15`), `Qi` (`10^18`), `Sx` (`10^21`), `Sp` (`10^24`), `Oc` (`10^27`), `No` (`10^30`), and `Dc` (`10^33`).
- Numeric formatting uses `format` and the active locale's `decimal_separator()` (e.g. `"1,5M"` when the decimal separator is `","`).

**R3. Sign and zero handling.**
In compact mode, negative values retain a leading `"-"` sign (e.g. `-2_300_000` -> `"-2.3M"`), while `0` and `-0.0` return `"0"`.

**R4. Rounding-boundary rollover.**
In compact mode, when rounding `abs(int(value)) / power` with `format` produces a value equal to `1000` (the ratio to the next power) and a higher compact suffix exists, the result promotes to `1.0` of the next suffix (e.g. `999_950` with `format="%.1f"` -> `"1.0M"`, or `"1M"` with `strip_zeros=True`). Rollover does not advance past `"Dc"`.

**R5. Trailing-zero trimming.**
When `strip_zeros=True` (in either standard or compact mode), if the formatted numeric portion contains the active locale's decimal separator, trailing `"0"` digits after that separator are removed, followed by the decimal separator itself if no fractional digits remain (e.g. `"2.0"` -> `"2"`, `"1.50"` -> `"1.5"`, `"2,0"` -> `"2"`). Integer-part trailing zeros are never stripped (e.g. `intword(10_000, "%.0f", compact=True, strip_zeros=True)` -> `"10K"`, `intword(10_000_000, "%.0f", strip_zeros=True)` -> `"10 million"`).

**R6. Very large values in compact mode.**
Values with `abs(int(value)) >= 10^36` (including `10^100`) scale against the highest compact suffix `"Dc"` (`10^33`) without raising `IndexError` and without switching to `"googol"` (e.g. `10**36` -> `"1000.0Dc"`, or `"1000Dc"` with `strip_zeros=True`).

**R7. Non-finite and non-numeric inputs.**
Non-finite floats (`NaN`, `+Inf`, `-Inf`) return `"NaN"`, `"+Inf"`, and `"-Inf"` respectively regardless of `compact` or `strip_zeros`. Inputs that cannot be converted to a finite integer (such as `"abc"` or `None`) return `str(value)`.

## Examples

```python
import humanize

assert humanize.intword(1_500, compact=True) == "1.5K"
assert humanize.intword(-2_300_000, compact=True) == "-2.3M"
assert humanize.intword(999_950, compact=True) == "1.0M"
assert humanize.intword(999_950, compact=True, strip_zeros=True) == "1M"
assert humanize.intword(1_500, "%.2f", compact=True, strip_zeros=True) == "1.5K"
assert humanize.intword(2_000_000, strip_zeros=True) == "2 million"
assert humanize.intword(10**36, compact=True, strip_zeros=True) == "1000Dc"
assert humanize.intword("invalid", compact=True) == "invalid"
```

## Constraints

- Existing public behavior must not change except as specified above.
- All existing tests must continue to pass without modifying any existing tests.
- Introduce no new runtime dependencies.
