import datetime as dt
import inspect

import pytest

import humanize


# ---------------------------------------------------------------------------
# R1: Public export, signature, and same-day collapse (include_time=False)
# ---------------------------------------------------------------------------


def test_r1_exports_and_keyword_only_signature():
    assert hasattr(humanize, "naturalrange")
    assert humanize.naturalrange is humanize.time.naturalrange
    assert "naturalrange" in humanize.__all__
    assert "naturalrange" in humanize.time.__all__

    sig = inspect.signature(humanize.naturalrange)
    assert sig.parameters["separator"].kind is inspect.Parameter.KEYWORD_ONLY
    assert sig.parameters["separator"].default == "\u2013"
    assert sig.parameters["include_time"].kind is inspect.Parameter.KEYWORD_ONLY
    assert sig.parameters["include_time"].default is False
    assert sig.parameters["include_year"].kind is inspect.Parameter.KEYWORD_ONLY
    assert sig.parameters["include_year"].default is True

    with pytest.raises(TypeError):
        humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12), "-")


def test_r1_same_day_collapse_date_and_datetime():
    assert (
        humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 5))
        == "Mar 5, 2026"
    )
    assert (
        humanize.naturalrange(
            dt.date(2026, 3, 5), dt.date(2026, 3, 5), include_year=False
        )
        == "Mar 5"
    )
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 5, 17, 30)
        )
        == "Mar 5, 2026"
    )
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0),
            dt.datetime(2026, 3, 5, 17, 30),
            include_year=False,
        )
        == "Mar 5"
    )
    # Mixed plain date and datetime on the same calendar day collapse cleanly.
    assert (
        humanize.naturalrange(dt.date(2026, 3, 5), dt.datetime(2026, 3, 5, 14, 0))
        == "Mar 5, 2026"
    )


# ---------------------------------------------------------------------------
# R2: Multi-day component elision (include_time=False)
# ---------------------------------------------------------------------------


def test_r2_same_month_and_same_year_different_month_elision():
    assert (
        humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12))
        == "Mar 5\u201312, 2026"
    )
    assert (
        humanize.naturalrange(
            dt.date(2026, 3, 5), dt.date(2026, 3, 12), include_year=False
        )
        == "Mar 5\u201312"
    )
    assert (
        humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 4, 2))
        == "Mar 5 \u2013 Apr 2, 2026"
    )
    assert (
        humanize.naturalrange(
            dt.date(2026, 3, 5), dt.date(2026, 4, 2), include_year=False
        )
        == "Mar 5 \u2013 Apr 2"
    )
    # Mixed date and datetime across days when include_time=False.
    assert (
        humanize.naturalrange(dt.date(2026, 3, 5), dt.datetime(2026, 3, 12, 10, 0))
        == "Mar 5\u201312, 2026"
    )


def test_r2_cross_year_always_shows_both_years_and_all_months():
    assert (
        humanize.naturalrange(dt.date(2025, 12, 28), dt.date(2026, 1, 3))
        == "Dec 28, 2025 \u2013 Jan 3, 2026"
    )
    assert (
        humanize.naturalrange(
            dt.date(2025, 12, 28), dt.date(2026, 1, 3), include_year=False
        )
        == "Dec 28, 2025 \u2013 Jan 3, 2026"
    )
    # Verify English month abbreviations across all 12 months with unpadded day 1.
    expected_months = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ]
    for month_num, abbr in enumerate(expected_months, start=1):
        d = dt.date(2026, month_num, 1)
        assert humanize.naturalrange(d, d) == f"{abbr} 1, 2026"


# ---------------------------------------------------------------------------
# R3: Timestamp intervals (include_time=True)
# ---------------------------------------------------------------------------


def test_r3_same_day_timestamps_and_minute_collapse():
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0),
            dt.datetime(2026, 3, 5, 17, 30),
            include_time=True,
        )
        == "Mar 5, 2026, 09:00\u201317:30"
    )
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0),
            dt.datetime(2026, 3, 5, 17, 30),
            include_time=True,
            include_year=False,
        )
        == "Mar 5, 09:00\u201317:30"
    )
    # Identical (hour, minute) collapses even when seconds/microseconds differ.
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0, 10, 5),
            dt.datetime(2026, 3, 5, 9, 0, 55, 999),
            include_time=True,
        )
        == "Mar 5, 2026, 09:00"
    )
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0),
            dt.datetime(2026, 3, 5, 9, 0),
            include_time=True,
            include_year=False,
        )
        == "Mar 5, 09:00"
    )


def test_r3_multi_day_and_cross_year_timestamps():
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0),
            dt.datetime(2026, 3, 6, 17, 30),
            include_time=True,
        )
        == "Mar 5, 2026, 09:00 \u2013 Mar 6, 2026, 17:30"
    )
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0),
            dt.datetime(2026, 3, 6, 17, 30),
            include_time=True,
            include_year=False,
        )
        == "Mar 5, 09:00 \u2013 Mar 6, 17:30"
    )
    assert (
        humanize.naturalrange(
            dt.datetime(2025, 12, 31, 22, 0),
            dt.datetime(2026, 1, 1, 2, 0),
            include_time=True,
            include_year=False,
        )
        == "Dec 31, 2025, 22:00 \u2013 Jan 1, 2026, 02:00"
    )


# ---------------------------------------------------------------------------
# R4: include_time type restriction
# ---------------------------------------------------------------------------


def test_r4_include_time_with_plain_dates_raises_type_error():
    with pytest.raises(TypeError, match=r"^include_time requires datetime objects$"):
        humanize.naturalrange(
            dt.date(2026, 3, 5), dt.date(2026, 3, 12), include_time=True
        )


def test_r4_include_time_with_one_plain_date_and_one_datetime_raises_type_error():
    with pytest.raises(TypeError, match=r"^include_time requires datetime objects$"):
        humanize.naturalrange(
            dt.date(2026, 3, 5), dt.datetime(2026, 3, 12, 9, 0), include_time=True
        )
    with pytest.raises(TypeError, match=r"^include_time requires datetime objects$"):
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0), dt.date(2026, 3, 12), include_time=True
        )


# ---------------------------------------------------------------------------
# R5: Ordering and timezone validation
# ---------------------------------------------------------------------------


def test_r5_end_earlier_than_start_raises_value_error():
    invalid_pairs = [
        (dt.date(2026, 3, 12), dt.date(2026, 3, 5), False),
        (dt.datetime(2026, 3, 5, 17, 0), dt.datetime(2026, 3, 5, 9, 0), False),
        (dt.datetime(2026, 3, 5, 17, 0), dt.datetime(2026, 3, 5, 9, 0), True),
        (dt.date(2026, 3, 12), dt.datetime(2026, 3, 5, 9, 0), False),
        (dt.datetime(2026, 3, 12, 9, 0), dt.date(2026, 3, 5), False),
    ]
    for start, end, inc_time in invalid_pairs:
        with pytest.raises(
            ValueError, match=r"^end must not be earlier than start$"
        ):
            humanize.naturalrange(start, end, include_time=inc_time)


def test_r5_mixed_aware_and_naive_datetimes_raise_value_error():
    naive = dt.datetime(2026, 3, 5, 9, 0)
    aware = dt.datetime(2026, 3, 6, 9, 0, tzinfo=dt.timezone.utc)

    for start, end in ((naive, aware), (aware, naive)):
        for inc_time in (False, True):
            with pytest.raises(
                ValueError, match=r"^cannot mix timezone-aware and naive datetimes$"
            ):
                humanize.naturalrange(start, end, include_time=inc_time)

    # Matching aware datetimes succeed cleanly (including across UTC offsets).
    utc_start = dt.datetime(2026, 3, 5, 9, 0, tzinfo=dt.timezone.utc)
    utc_end = dt.datetime(2026, 3, 5, 17, 30, tzinfo=dt.timezone.utc)
    assert (
        humanize.naturalrange(utc_start, utc_end, include_time=True)
        == "Mar 5, 2026, 09:00\u201317:30"
    )


# ---------------------------------------------------------------------------
# R6: Input type and separator validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "start, end",
    [
        (None, dt.date(2026, 3, 5)),
        (dt.date(2026, 3, 5), None),
        ("2026-03-05", dt.date(2026, 3, 6)),
        (dt.date(2026, 3, 5), "2026-03-06"),
        (123, 456),
    ],
)
def test_r6_non_date_inputs_raise_type_error(start, end):
    assert hasattr(humanize, "naturalrange")
    with pytest.raises(TypeError):
        humanize.naturalrange(start, end)


def test_r6_custom_separator_and_invalid_separator_validation():
    # Custom separator in both tight and spaced range forms.
    assert (
        humanize.naturalrange(
            dt.date(2026, 3, 5), dt.date(2026, 3, 12), separator="-"
        )
        == "Mar 5-12, 2026"
    )
    assert (
        humanize.naturalrange(
            dt.date(2026, 3, 5), dt.date(2026, 4, 2), separator="-"
        )
        == "Mar 5 - Apr 2, 2026"
    )
    assert (
        humanize.naturalrange(
            dt.date(2025, 12, 28), dt.date(2026, 1, 3), separator="to"
        )
        == "Dec 28, 2025 to Jan 3, 2026"
    )
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0),
            dt.datetime(2026, 3, 5, 17, 30),
            separator="-",
            include_time=True,
        )
        == "Mar 5, 2026, 09:00-17:30"
    )
    assert (
        humanize.naturalrange(
            dt.datetime(2026, 3, 5, 9, 0),
            dt.datetime(2026, 3, 6, 17, 30),
            separator="to",
            include_time=True,
        )
        == "Mar 5, 2026, 09:00 to Mar 6, 2026, 17:30"
    )

    # Empty or non-string separator raises ValueError.
    for bad_sep in ("", None, 123, ["-"]):
        with pytest.raises(
            ValueError, match=r"^separator must be a non-empty string$"
        ):
            humanize.naturalrange(
                dt.date(2026, 3, 5), dt.date(2026, 3, 12), separator=bad_sep
            )
