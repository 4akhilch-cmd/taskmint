import datetime as dt
import inspect

import pytest

import humanize


# ---------------------------------------------------------------------------
# R1: Default compatibility (max_units=None) and keyword-only signature
# ---------------------------------------------------------------------------


def test_r1_max_units_none_matches_default_across_inputs():
    cases = [
        (dt.timedelta(days=2, hours=1, minutes=30, seconds=30), {}),
        (dt.timedelta(days=-2, hours=-1, minutes=-30, seconds=-30), {}),
        (3690, {}),
        (3690.75, {"format": "%0.3f"}),
        (dt.timedelta(days=2, hours=1, minutes=30), {"suppress": ["days"]}),
        (
            dt.timedelta(seconds=5, milliseconds=250),
            {"minimum_unit": "milliseconds"},
        ),
        (dt.timedelta(0), {}),
        (None, {}),
    ]
    for value, kwargs in cases:
        expected = humanize.precisedelta(value, **kwargs)
        assert humanize.precisedelta(value, **kwargs, max_units=None) == expected
        assert humanize.time.precisedelta(value, **kwargs, max_units=None) == expected


def test_r1_max_units_is_keyword_only_with_default_none():
    sig = inspect.signature(humanize.precisedelta)
    assert "max_units" in sig.parameters
    param = sig.parameters["max_units"]
    assert param.kind is inspect.Parameter.KEYWORD_ONLY
    assert param.default is None

    delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    with pytest.raises(TypeError):
        humanize.precisedelta(delta, "seconds", (), "%0.2f", 2)


# ---------------------------------------------------------------------------
# R2: max_units validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_max_units", [0, -1, -100])
def test_r2_non_positive_integers_raise_value_error(bad_max_units):
    delta = dt.timedelta(hours=2, minutes=15, seconds=30)
    with pytest.raises(ValueError, match=r"^max_units must be a positive integer$"):
        humanize.precisedelta(delta, max_units=bad_max_units)


@pytest.mark.parametrize(
    "bad_max_units",
    [True, False, 1.0, 1.5, "2", [1], (1,)],
)
def test_r2_booleans_and_non_int_types_raise_value_error(bad_max_units):
    delta = dt.timedelta(hours=2, minutes=15, seconds=30)
    with pytest.raises(ValueError, match=r"^max_units must be a positive integer$"):
        humanize.precisedelta(delta, max_units=bad_max_units)


@pytest.mark.parametrize("bad_value", [None, "not-a-delta"])
@pytest.mark.parametrize("bad_max_units", [0, -2, True, False, "1", 2.5])
def test_r2_validation_runs_before_value_processing(bad_value, bad_max_units):
    with pytest.raises(ValueError, match=r"^max_units must be a positive integer$"):
        humanize.precisedelta(bad_value, max_units=bad_max_units)


# ---------------------------------------------------------------------------
# R3: Unconvertible inputs and None
# ---------------------------------------------------------------------------


def test_r3_none_returns_str_none_with_valid_max_units():
    assert humanize.precisedelta(None, max_units=1) == "None"
    assert humanize.precisedelta(None, max_units=2) == "None"


def test_r3_unconvertible_inputs_return_str_value():
    class Custom:
        def __str__(self) -> str:
            return "custom-token"

    assert humanize.precisedelta("abc", max_units=1) == "abc"
    assert humanize.precisedelta("abc", max_units=3) == "abc"
    assert humanize.precisedelta(Custom(), max_units=2) == "custom-token"


# ---------------------------------------------------------------------------
# R4: Counting non-zero unsuppressed units
# ---------------------------------------------------------------------------


def test_r4_fewer_or_equal_nonzero_units_unchanged():
    delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    baseline = humanize.precisedelta(delta)
    assert baseline == "2 days, 1 hour, 30 minutes and 30 seconds"
    assert humanize.precisedelta(delta, max_units=4) == baseline
    assert humanize.precisedelta(delta, max_units=6) == baseline

    two_unit = dt.timedelta(hours=3, minutes=15)
    assert humanize.precisedelta(two_unit, max_units=2) == "3 hours and 15 minutes"
    assert humanize.precisedelta(two_unit, max_units=5) == "3 hours and 15 minutes"


def test_r4_zero_intermediate_units_not_counted():
    delta = dt.timedelta(hours=1, seconds=30)
    assert humanize.precisedelta(delta, max_units=2) == "1 hour and 30 seconds"
    assert humanize.precisedelta(delta, max_units=1) == "1.01 hours"

    sparse = dt.timedelta(days=2, seconds=45)
    assert humanize.precisedelta(sparse, max_units=2) == "2 days and 45 seconds"


def test_r4_minimum_unit_applied_before_counting():
    delta = dt.timedelta(seconds=5, milliseconds=250)
    assert (
        humanize.precisedelta(delta, minimum_unit="milliseconds", max_units=2)
        == "5 seconds and 250 milliseconds"
    )
    assert (
        humanize.precisedelta(delta, minimum_unit="milliseconds", max_units=1)
        == "5.25 seconds"
    )

    # When minimum_unit itself is suppressed, it resolves upward before counting.
    d2 = dt.timedelta(hours=1, minutes=2, seconds=30)
    assert (
        humanize.precisedelta(
            d2, minimum_unit="seconds", suppress=["seconds"], max_units=2
        )
        == "1 hour and 2.50 minutes"
    )


# ---------------------------------------------------------------------------
# R5: Truncation, remainder folding, and carry-over
# ---------------------------------------------------------------------------


def test_r5_truncation_and_folding_multi_unit_delta():
    delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    assert humanize.precisedelta(delta, max_units=1) == "2.06 days"
    assert humanize.precisedelta(delta, max_units=2) == "2 days and 1.51 hours"
    assert (
        humanize.precisedelta(delta, max_units=3)
        == "2 days, 1 hour and 30.50 minutes"
    )
    assert humanize.precisedelta(3690, max_units=2) == "1 hour and 1.50 minutes"


def test_r5_custom_format_integer_fallback_and_pluralization():
    # Folded remainder rounds to exact 1.00 -> formatted as singular integer.
    assert (
        humanize.precisedelta(dt.timedelta(hours=1, seconds=1), max_units=1)
        == "1 hour"
    )

    # Fractional value between 1 and 2 uses plural and respects custom format.
    assert (
        humanize.precisedelta(
            dt.timedelta(hours=1, minutes=30, seconds=15),
            format="%0.1f",
            max_units=1,
        )
        == "1.5 hours"
    )

    # Integer format string produces integer formatting on folded last unit.
    assert (
        humanize.precisedelta(
            dt.timedelta(days=2, hours=1, minutes=30),
            format="%d",
            max_units=2,
        )
        == "2 days and 1 hour"
    )


def test_r5_carry_over_promotion_after_rounding():
    assert (
        humanize.precisedelta(
            dt.timedelta(hours=1, minutes=59, seconds=59),
            format="%0.1f",
            max_units=2,
        )
        == "2 hours"
    )
    assert (
        humanize.precisedelta(
            dt.timedelta(days=1, minutes=59, seconds=59),
            format="%0.1f",
            max_units=2,
        )
        == "1 day and 1 hour"
    )


def test_r5_years_months_intcomma_and_negative_deltas():
    assert humanize.precisedelta(dt.timedelta(days=400), max_units=1) == "1.10 years"
    assert (
        humanize.precisedelta(dt.timedelta(days=400), max_units=2)
        == "1 year and 1.15 months"
    )
    # 1,000 years and 1 day -> folds to exact integer 1,000 years with intcomma.
    assert (
        humanize.precisedelta(dt.timedelta(days=365001), max_units=1) == "1,000 years"
    )
    # Negative timedelta formats identically to its absolute value.
    neg = -dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    assert humanize.precisedelta(neg, max_units=2) == "2 days and 1.51 hours"


# ---------------------------------------------------------------------------
# R6: Zero duration
# ---------------------------------------------------------------------------


def test_r6_zero_duration_inputs_and_minimum_units():
    for zero in (dt.timedelta(0), 0, 0.0):
        assert humanize.precisedelta(zero, max_units=1) == "0 seconds"
        assert humanize.precisedelta(zero, max_units=3) == "0 seconds"

    assert (
        humanize.precisedelta(
            dt.timedelta(0), minimum_unit="milliseconds", max_units=1
        )
        == "0 milliseconds"
    )
    assert (
        humanize.precisedelta(
            dt.timedelta(0),
            minimum_unit="seconds",
            suppress=["seconds"],
            max_units=1,
        )
        == "0 minutes"
    )


def test_r6_subthreshold_duration_rounds_to_zero_minimum_unit():
    assert (
        humanize.precisedelta(
            dt.timedelta(seconds=0.1), minimum_unit="minutes", max_units=1
        )
        == "0 minutes"
    )
    assert (
        humanize.precisedelta(
            dt.timedelta(seconds=0.1), minimum_unit="minutes", max_units=3
        )
        == "0 minutes"
    )


# ---------------------------------------------------------------------------
# R7: Interaction with suppress
# ---------------------------------------------------------------------------


def test_r7_suppress_rolls_duration_before_counting():
    delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    assert (
        humanize.precisedelta(delta, suppress=["days"], max_units=2)
        == "49 hours and 30.50 minutes"
    )
    assert (
        humanize.precisedelta(delta, suppress=["days"], max_units=1)
        == "49.51 hours"
    )


def test_r7_suppress_intermediate_unit_and_generator_iterable():
    delta = dt.timedelta(days=1, minutes=30, seconds=15)
    assert (
        humanize.precisedelta(delta, suppress=["hours"], max_units=2)
        == "1 day and 30.25 minutes"
    )

    delta2 = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    gen = (unit for unit in ["days"])
    assert (
        humanize.precisedelta(delta2, suppress=gen, max_units=2)
        == "49 hours and 30.50 minutes"
    )


def test_r5_microseconds_folded_into_seconds_high_precision():
    delta = dt.timedelta(minutes=1, seconds=50, microseconds=500_000)
    assert (
        humanize.precisedelta(
            delta, minimum_unit="microseconds", format="%0.6f", max_units=2
        )
        == "1 minute and 50.500000 seconds"
    )


def test_r5_carry_over_milliseconds_and_seconds():
    # Milliseconds rounding to 1000 promotes to +1 second.
    ms_delta = dt.timedelta(minutes=1, seconds=1, milliseconds=999, microseconds=900)
    assert (
        humanize.precisedelta(
            ms_delta, minimum_unit="microseconds", format="%0.0f", max_units=3
        )
        == "1 minute and 2 seconds"
    )

    # Seconds rounding to 60 promotes to +1 minute.
    sec_delta = dt.timedelta(hours=1, minutes=1, seconds=59, microseconds=900_000)
    assert (
        humanize.precisedelta(
            sec_delta, minimum_unit="milliseconds", format="%0.0f", max_units=3
        )
        == "1 hour and 2 minutes"
    )


def test_r5_carry_over_hours_days_and_months():
    # Hours rounding to 24 promotes to +1 day.
    assert (
        humanize.precisedelta(
            dt.timedelta(days=1, hours=23, minutes=59, seconds=59),
            format="%0.1f",
            max_units=2,
        )
        == "2 days"
    )

    # Days rounding to 31 promotes to +1 month.
    assert (
        humanize.precisedelta(
            dt.timedelta(days=30, hours=23, minutes=59),
            format="%0.1f",
            max_units=1,
        )
        == "1 month"
    )
    assert (
        humanize.precisedelta(
            dt.timedelta(days=395, hours=23, minutes=59),
            format="%0.1f",
            max_units=2,
        )
        == "1 year and 1 month"
    )

    # Months rounding to 12 promotes to +1 year.
    assert (
        humanize.precisedelta(
            dt.timedelta(days=364, hours=12),
            format="%0.0f",
            max_units=1,
        )
        == "1 year"
    )


def test_r7_carry_over_respects_suppressed_parent_units():
    # Suppressed seconds blocks milliseconds -> seconds promotion.
    assert (
        humanize.precisedelta(
            dt.timedelta(minutes=1, milliseconds=999, microseconds=900),
            minimum_unit="microseconds",
            suppress=["seconds"],
            format="%0.0f",
            max_units=2,
        )
        == "1 minute and 1000 milliseconds"
    )

    # Suppressed minutes blocks seconds -> minutes promotion.
    assert (
        humanize.precisedelta(
            dt.timedelta(hours=1, seconds=59, microseconds=900_000),
            minimum_unit="milliseconds",
            suppress=["minutes"],
            format="%0.0f",
            max_units=2,
        )
        == "1 hour and 60 seconds"
    )

    # Suppressed hours blocks minutes -> hours promotion.
    assert (
        humanize.precisedelta(
            dt.timedelta(days=1, minutes=59, seconds=59),
            suppress=["hours"],
            format="%0.1f",
            max_units=2,
        )
        == "1 day and 60 minutes"
    )

    # Suppressed days, months, and years block their respective promotions.
    assert (
        humanize.precisedelta(
            dt.timedelta(days=1, hours=23, minutes=59, seconds=59),
            suppress=["days"],
            format="%0.1f",
            max_units=1,
        )
        == "48 hours"
    )
    assert (
        humanize.precisedelta(
            dt.timedelta(days=395, hours=23, minutes=59),
            suppress=["months"],
            format="%0.1f",
            max_units=2,
        )
        == "1 year and 31 days"
    )
    assert (
        humanize.precisedelta(
            dt.timedelta(days=364, hours=12),
            suppress=["years"],
            format="%0.0f",
            max_units=1,
        )
        == "12 months"
    )
