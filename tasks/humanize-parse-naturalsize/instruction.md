# Add parse_size to convert human-readable file sizes back to bytes

Applications accepting human-readable size limits in configuration files or CLI options need a deterministic inverse to `naturalsize` that parses strings such as `'1.5 MiB'` or `'250kB'` into exact integer byte counts. Add a `parse_size` function to `humanize.filesize` and re-export it from the top-level `humanize` package.

## Public interface

Add the following function to `humanize.filesize` and re-export it in `humanize` (including `humanize.__all__`):

```python
def parse_size(text: str, *, binary: bool | None = None) -> int:
```

## Requirements

R1. **Syntax and whitespace.** Accept optional leading and trailing whitespace, an optional leading `'+'` or `'-'` sign (immediately preceding the number), an integer or decimal number (`\d+`, `\d+\.\d*`, or `\.\d+`; no underscores or scientific notation), optional whitespace between the number and the unit suffix, and an optional unit suffix. Unitless numbers (e.g., `'512'`, `'-10'`, `'0'`) are treated as bytes (multiplier `1`) for any `binary` setting.

R2. **Supported units (case-insensitive).** Match unit suffixes case-insensitively across all `naturalsize` units:
- Byte units (multiplier `1`): empty suffix, `'B'`, `'Byte'`, `'Bytes'`. Valid for any `binary` value (`None`, `True`, `False`).
- Decimal SI units (exponents `1`..`10`, base `1000`): `'kB'`, `'MB'`, `'GB'`, `'TB'`, `'PB'`, `'EB'`, `'ZB'`, `'YB'`, `'RB'`, `'QB'`.
- Binary IEC units (exponents `1`..`10`, base `1024`): `'KiB'`, `'MiB'`, `'GiB'`, `'TiB'`, `'PiB'`, `'EiB'`, `'ZiB'`, `'YiB'`, `'RiB'`, `'QiB'`.
- GNU single-letter units (exponents `1`..`10`): `'K'`, `'M'`, `'G'`, `'T'`, `'P'`, `'E'`, `'Z'`, `'Y'`, `'R'`, `'Q'`.

R3. **Explicit IEC and decimal SI bases.** Explicit IEC suffixes (`KiB`..`QiB`) always multiply by `1024 ** exp`. Explicit decimal SI suffixes (`kB`..`QB`) always multiply by `1000 ** exp`. Passing `binary=False` with an IEC suffix raises `ValueError` with exact message `'binary=False conflicts with IEC binary unit'`. Passing `binary=True` with a decimal SI suffix raises `ValueError` with exact message `'binary=True conflicts with decimal SI unit'`.

R4. **GNU single-letter suffix base.** GNU single-letter suffixes (`K`..`Q`) multiply by `1000 ** exp` when `binary` is `False` or `None`, and by `1024 ** exp` when `binary` is `True`.

R5. **Exact Decimal arithmetic and rounding.** Parse the numeric value as a `Decimal`, multiply by the exact integer unit factor, and round fractional byte counts half-to-even (`round()`) to an exact Python `int`. Large values (through `QB` / `QiB`) must preserve exact integer precision without binary floating-point loss (e.g., `'1 QB'` -> `1000**10`, `'1 QiB'` -> `1024**10`, `'2.5 B'` -> `2`, `'3.5 B'` -> `4`).

R6. **Validation.**
- If `text` is not an instance of `str`, raise `TypeError` with exact message `'text must be a str'`.
- If `text` is empty or contains only whitespace, raise `ValueError` with exact message `'size string cannot be empty'`.
- If the numeric part is missing, malformed (e.g., `'1.2.3 kB'`, `'1e3 kB'`, `'1_000 B'`, `'kB'`), or non-finite (`'nan'`, `'inf'`, `'-inf'`, `'+inf'`, `'infinity'`, case-insensitive), raise `ValueError` with exact message `'invalid size string'`.
- If the numeric part is valid but the unit suffix is not recognized (e.g., `'10 XB'`, `'10 KBps'`), raise `ValueError` with exact message `'unknown size unit'`.

## Examples

```python
>>> import humanize
>>> humanize.parse_size("1.5 kB")
1500
>>> humanize.parse_size("-2 KiB")
-2048
>>> humanize.parse_size("250kB")
250000
>>> humanize.parse_size("2K")
2000
>>> humanize.parse_size("2K", binary=True)
2048
>>> humanize.parse_size("0 Bytes")
0
```

## Constraints

- Existing public behaviour in `humanize` must not change except for adding `parse_size`.
- All existing tests must continue to pass; do not modify existing tests.
- Do not add any new runtime dependencies.
