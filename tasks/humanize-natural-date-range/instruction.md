# Add `naturalrange` to format concise date and datetime intervals

Event calendars and reporting tools need a concise date-range formatter that elides redundant month or year components shared by start and end dates, and optionally includes timestamps for `datetime` intervals.

## Public interface

Add **`naturalrange`** in **`humanize.time`** and re-export it at **`humanize.naturalrange`** (listed in both modules' `__all__`):

```python
def naturalrange(
    start: dt.date | dt.datetime,
    end: dt.date | dt.datetime,
    *,
    separator: str = "–",
    include_time: bool = False,
    include_year: bool = True,
) -> str: ...
```

Default `separator` is `"–"` (`"–"`). `separator`, `include_time`, and `include_year` are keyword-only; passing any positionally raises `TypeError`. Dates use English abbreviated months (`Jan`–`Dec`), unpadded days (`1`–`31`), 4-digit years, and 24-hour zero-padded times (`HH:MM`).

## Requirements

**R1. Same-day collapse (`include_time=False`).**
When `start` and `end` share `(year, month, day)` and `include_time=False`, collapse to a single date: `"{Mon} {day}, {year}"` (`"Mar 5, 2026"`) when `include_year=True`, or `"{Mon} {day}"` (`"Mar 5"`) when `include_year=False`.

**R2. Multi-day component elision (`include_time=False`).**
When `start` and `end` are on different calendar dates and `include_time=False`:
- Same month and year: join days tightly without spaces around `separator`: `"{Mon} {d1}{sep}{d2}, {year}"` (`"Mar 5–12, 2026"`), or `"{Mon} {d1}{sep}{d2}"` (`"Mar 5–12"`) when `include_year=False`.
- Same year, different months: omit the first year, joining with spaces around `separator`: `"{Mon1} {d1} {sep} {Mon2} {d2}, {year}"` (`"Mar 5 – Apr 2, 2026"`), or `"{Mon1} {d1} {sep} {Mon2} {d2}"` (`"Mar 5 – Apr 2"`) when `include_year=False`.
- Different years: always show both years even when `include_year=False`: `"{Mon1} {d1}, {y1} {sep} {Mon2} {d2}, {y2}"` (`"Dec 28, 2025 – Jan 3, 2026"`).

**R3. Timestamp intervals (`include_time=True`).**
When `include_time=True` on `datetime` inputs:
- Same calendar date and identical `(hour, minute)` (even if seconds/microseconds differ): collapse to `"{date}, {HH:MM}"` (`"Mar 5, 2026, 09:00"`, or `"Mar 5, 09:00"` when `include_year=False`).
- Same calendar date with different `(hour, minute)`: collapse the shared date and join times tightly: `"{date}, {t1}{sep}{t2}"` (`"Mar 5, 2026, 09:00–17:30"`, or `"Mar 5, 09:00–17:30"` when `include_year=False`).
- Different calendar dates: render both dates and times joined by `" {sep} "`, omitting years only when `start.year == end.year` and `include_year=False` (`"Mar 5, 2026, 09:00 – Mar 6, 2026, 17:30"`, `"Mar 5, 09:00 – Mar 6, 17:30"`, or `"Dec 31, 2025, 22:00 – Jan 1, 2026, 02:00"`).

**R4. `include_time` type restriction.**
Passing `include_time=True` when either `start` or `end` is a plain `datetime.date` (not `datetime.datetime`) raises `TypeError` with exact message `include_time requires datetime objects`.

**R5. Ordering and timezone validation.**
- Mixing a timezone-aware `datetime` (`tzinfo is not None`) with a naive `datetime` (`tzinfo is None`) raises `ValueError` with exact message `cannot mix timezone-aware and naive datetimes` (regardless of `include_time`).
- If `end < start` (comparing as `datetime` when both are `datetime`, or as calendar `date` when either is a plain `date` with `include_time=False`), raise `ValueError` with exact message `end must not be earlier than start`.

**R6. Input type and `separator` validation.**
- Passing any non-`date`/non-`datetime` value (including `None`, `str`, `int`) for `start` or `end` raises `TypeError`.
- Passing a non-`str` or empty `""` `separator` raises `ValueError` with exact message `separator must be a non-empty string`. Custom separators apply across all tight (`{a}{sep}{b}`) and spaced (`{a} {sep} {b}`) formats.

## Examples

```python
import datetime as dt
import humanize

humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 5))                    # 'Mar 5, 2026'
humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12))                   # 'Mar 5–12, 2026'
humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 4, 2), separator="-")     # 'Mar 5 - Apr 2, 2026'
humanize.naturalrange(dt.date(2025, 12, 28), dt.date(2026, 1, 3), include_year=False)  # 'Dec 28, 2025 – Jan 3, 2026'
humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 5, 17, 30), include_time=True)  # 'Mar 5, 2026, 09:00–17:30'
humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 6, 17, 30), include_time=True)  # 'Mar 5, 2026, 09:00 – Mar 6, 2026, 17:30'
```

## Constraints

- Preserve all existing public behaviour except as stated above.
- All existing tests in `/app/tests` must pass unmodified; do not edit existing tests.
- Add no new dependencies.
