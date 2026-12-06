# Add `max_delta` cutoff fallback and strict input validation to `naturaltime`

Feeds and activity logs need `naturaltime` to switch cleanly from relative phrasing to an absolute formatted date once a timestamp is older (or further in the future) than a configurable cutoff, while explicitly rejecting invalid cutoffs, non-finite values, unsupported units, and timezone mismatches.

## Public interface

- **`humanize.naturaltime`** (also **`humanize.time.naturaltime`**):
  ```python
  def naturaltime(
      value: dt.datetime | dt.timedelta | float,
      future: bool = False,
      months: bool = True,
      minimum_unit: str = "seconds",
      when: dt.datetime | None = None,
      *,
      max_delta: dt.timedelta | float | None = None,
      fallback_format: str = "%b %d, %Y",
  ) -> str: ...
  ```
  `max_delta` and `fallback_format` are keyword-only; passing either positionally raises `TypeError`.

## Requirements

**R1. Default compatibility (`max_delta=None`).**
When `max_delta is None` and `fallback_format` is valid (default `"%b %d, %Y"`), `naturaltime` preserves exact existing behavior for all inputs (`datetime`, `timedelta`, `int`, `float`, `future`, `months`, `minimum_unit`, `when`, and unconvertible values).

**R2. `max_delta` validation.**
When `max_delta is not None`:
- It accepts a `datetime.timedelta` strictly greater than `timedelta(0)`, or a finite `int`/`float` (in seconds, excluding `bool`) strictly greater than `0`.
- Passing `bool` (`True`/`False`), `timedelta <= timedelta(0)`, `0`, negative numbers, `NaN`, or `+/-Inf` raises `ValueError` with exact message `max_delta must be a positive finite duration`.
- Passing any other type (e.g. `str`, `list`, `object`) raises `TypeError`.

**R3. Cutoff fallback formatting (`abs(delta) >= max_delta`).**
When `max_delta` is set (normalized to `timedelta(seconds=max_delta)` if numeric):
- Determine reference time `now`: `when` if provided, else current local time for naive `datetime`/`timedelta`/numeric `value`, or current time in `value.tzinfo` when `value` is a timezone-aware `datetime`.
- Resolve `(target, abs_delta)`:
  - For `datetime`: `target = value`, `abs_delta = abs(now - value)`.
  - For `timedelta`: `target = now - value`, `abs_delta = abs(value)` (`future` is ignored, matching existing `naturaltime`).
  - For finite `int`/`float` seconds: `abs_delta = timedelta(seconds=abs(value))`, `target = now + abs_delta if future else now - abs_delta`.
- If `abs_delta < max_delta`, return the normal relative `naturaltime` string.
- If `abs_delta >= max_delta` (including exact equality), return `target.strftime(fallback_format)` using `target`'s own wall time/timezone.

**R4. `when=None` resolution for `timedelta` and numeric inputs.**
When `max_delta` is set, `when is None`, and `value` is a `timedelta` or numeric value with `abs_delta >= max_delta`, `target` is resolved against the current datetime (mockable via `freezegun` or explicit `when=`) and formatted with `fallback_format`.

**R5. Strict validation when `max_delta` is set.**
When `max_delta is not None`:
- Passing a non-finite `float` (`nan`, `inf`, `-inf`) as `value` raises `ValueError` with exact message `value must be finite`.
- Passing a `datetime` for `value` and a `datetime` for `when` where one is timezone-aware (`tzinfo is not None`) and the other is naive (`tzinfo is None`) raises `ValueError` with exact message `cannot mix timezone-aware and naive datetimes`.
- `minimum_unit` must be one of `"seconds"`, `"milliseconds"`, or `"microseconds"` (case-insensitive) even when the fallback path is taken; any other string raises `ValueError` with exact message `Minimum unit '<minimum_unit>' not supported`.

**R6. `fallback_format` validation.**
`fallback_format` must be a `str` containing at least one non-whitespace character. Passing a non-`str`, `""`, or whitespace-only string raises `ValueError` with exact message `fallback_format must be a non-empty string` (even when `max_delta is None` or `abs_delta < max_delta`).

## Examples

```python
import datetime as dt
import humanize

now = dt.datetime(2026, 6, 15, 12, 0, 0)
humanize.naturaltime(now - dt.timedelta(days=3), when=now, max_delta=dt.timedelta(days=7))
# '3 days ago'
humanize.naturaltime(now - dt.timedelta(days=7), when=now, max_delta=dt.timedelta(days=7))
# 'Jun 08, 2026'
humanize.naturaltime(dt.timedelta(days=10), when=now, max_delta=7 * 86400, fallback_format="%Y-%m-%d")
# '2026-06-05'
humanize.naturaltime(10 * 86400, future=True, when=now, max_delta=7 * 86400, fallback_format="%Y-%m-%d")
# '2026-06-25'
```

## Constraints

- Preserve all existing public behaviour except as stated above.
- All existing tests in `/app/tests` must pass unmodified; do not edit existing tests.
- Add no new dependencies.
