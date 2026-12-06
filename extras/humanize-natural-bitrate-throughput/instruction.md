# Add naturalrate to format byte and bit throughput rates

Network utilities, downloaders, and telemetry displays need a dedicated formatter for data transfer rates in bytes or bits per time interval across SI decimal and IEC binary prefixes. Add a `naturalrate` function to `humanize.filesize` and re-export it from the top-level `humanize` package.

## Public interface

Add the following function to `humanize.filesize` and re-export it in `humanize` (including `humanize.__all__`):

```python
def naturalrate(
    value: float | str,
    *,
    bits: bool = False,
    binary: bool = False,
    per: str = "s",
    format: str = "%.1f",
) -> str:
```

## Requirements

R1. **Byte-rate SI and IEC binary prefixes.** Treat `value` as a rate in bytes per second (`int`, `float`, or numeric `str`). When `bits=False`:
- With `binary=False` (default), use base `1000` and SI prefixes: `B`, `kB`, `MB`, `GB`, `TB`, `PB`, `EB`, `ZB`, `YB`, `RB`, `QB` followed by `/{per}`.
- With `binary=True`, use base `1024` and IEC binary prefixes: `B`, `KiB`, `MiB`, `GiB`, `TiB`, `PiB`, `EiB`, `ZiB`, `YiB`, `RiB`, `QiB` followed by `/{per}`.
- If formatting the scaled mantissa with `format` rounds its absolute value to `>= base` and a larger suffix exists, step up one suffix (e.g., `999_999` renders `'1.0 MB/s'`). Values beyond the largest suffix remain at `QB` or `QiB`.

R2. **Bit-rate formatting.** When `bits=True`, multiply the byte rate by `8` before prefix selection and use bit suffixes:
- With `binary=False`: `b`, `kb`, `Mb`, `Gb`, `Tb`, `Pb`, `Eb`, `Zb`, `Yb`, `Rb`, `Qb` followed by `/{per}`.
- With `binary=True`: `b`, `Kib`, `Mib`, `Gib`, `Tib`, `Pib`, `Eib`, `Zib`, `Yib`, `Rib`, `Qib` followed by `/{per}`.

R3. **Time-interval scaling.** Support `per='s'` (multiplier `1`, suffix `'/s'`), `per='min'` (multiplier `60`, suffix `'/min'`), and `per='h'` (multiplier `3600`, suffix `'/h'`). Apply the `per` multiplier (and the `8` multiplier when `bits=True`) before choosing the unit prefix. Any other `per` value raises `ValueError` with exact message `"per must be one of 's', 'min', 'h'"`.

R4. **Zero and negative rates.** Zero (`0`, `0.0`, `-0.0`, `'0'`, `'-0.0'`) returns `'0 B/{per}'` when `bits=False` and `'0 b/{per}'` when `bits=True`, without a minus sign. Negative values preserve a leading `'-'` sign (e.g., `-1500` -> `'-1.5 kB/s'`, `-512` -> `'-512 B/s'`).

R5. **Sub-unit vs scaled formatting.** Let `scaled` be the numeric rate after applying `bits` and `per`. When `abs(scaled) < base` (`1000` decimal or `1024` binary), format as an exact integer (`int(scaled)`) with no decimal places (e.g., `512` -> `'512 B/s'`, `1` -> `'1 B/s'`), ignoring `format`. When `abs(scaled) >= base`, apply `format % (scaled / (base ** exp))` followed by a single space and `{unit}/{per}`.

R6. **Validation.**
- If `value` is a `bool` or `None` (or another type not accepted by `float()`), raise `TypeError`.
- If `value` is a non-numeric `str`, raise `ValueError`.
- If the numeric value (or scaled value) is non-finite (`NaN`, `+inf`, `-inf`), raise `ValueError` with exact message `'value must be finite'`.

## Examples

```python
>>> import humanize
>>> humanize.naturalrate(1500)
'1.5 kB/s'
>>> humanize.naturalrate(1536, binary=True)
'1.5 KiB/s'
>>> humanize.naturalrate(125, bits=True)
'1.0 kb/s'
>>> humanize.naturalrate(100, per="min")
'6.0 kB/min'
>>> humanize.naturalrate(512)
'512 B/s'
>>> humanize.naturalrate(0, bits=True, per="h")
'0 b/h'
```

## Constraints

- Existing public behaviour in `humanize` must not change except for adding `naturalrate`.
- All existing tests must continue to pass; do not modify existing tests.
- Do not add any new runtime dependencies.
