import datetime as dt
import inspect

import freezegun
import pytest

import humanize


# ---------------------------------------------------------------------------
# R1: Default compatibility (max_delta=None) and keyword-only signature
# ---------------------------------------------------------------------------


def test_r1_default_max_delta_none_preserves_existing_behavior():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    cases = [
        (now - dt.timedelta(days=3), {"when": now}),
        (now + dt.timedelta(days=3), {"when": now}),
        (now - dt.timedelta(days=40), {"when": now, "months": False}),
        (dt.timedelta(milliseconds=500), {"when": now, "minimum_unit": "milliseconds"}),
        (3600, {"when": now, "future": False}),
        (3600, {"when": now, "future": True}),
        ("not-a-date", {"when": now}),
    ]
    for value, kwargs in cases:
        expected = humanize.naturaltime(value, **kwargs)
        assert (
            humanize.naturaltime(
                value, **kwargs, max_delta=None, fallback_format="%b %d, %Y"
            )
            == expected
        )
        assert (
            humanize.time.naturaltime(
                value, **kwargs, max_delta=None, fallback_format="%b %d, %Y"
            )
            == expected
        )


def test_r1_new_params_keyword_only_with_defaults():
    sig = inspect.signature(humanize.naturaltime)
    assert "max_delta" in sig.parameters
    assert "fallback_format" in sig.parameters
    assert sig.parameters["max_delta"].kind is inspect.Parameter.KEYWORD_ONLY
    assert sig.parameters["max_delta"].default is None
    assert sig.parameters["fallback_format"].kind is inspect.Parameter.KEYWORD_ONLY
    assert sig.parameters["fallback_format"].default == "%b %d, %Y"

    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with pytest.raises(TypeError):
        humanize.naturaltime(now, False, True, "seconds", now, dt.timedelta(days=7))


# ---------------------------------------------------------------------------
# R2: max_delta validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_max_delta",
    [
        0,
        -1,
        -0.5,
        dt.timedelta(0),
        dt.timedelta(seconds=-1),
        dt.timedelta(microseconds=-1),
        True,
        False,
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_r2_non_positive_bool_or_non_finite_max_delta_raises_value_error(bad_max_delta):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with pytest.raises(
        ValueError, match=r"^max_delta must be a positive finite duration$"
    ):
        humanize.naturaltime(now, when=now, max_delta=bad_max_delta)


@pytest.mark.parametrize("bad_type", ["7d", b"7", [10], (10,), object()])
def test_r2_invalid_type_max_delta_raises_type_error(bad_type):
    assert "max_delta" in inspect.signature(humanize.naturaltime).parameters
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with pytest.raises(TypeError):
        humanize.naturaltime(now, when=now, max_delta=bad_type)


def test_r2_valid_positive_timedelta_int_and_float_max_delta():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    assert (
        humanize.naturaltime(
            now - dt.timedelta(microseconds=1),
            when=now,
            max_delta=dt.timedelta(microseconds=1),
            fallback_format="%Y-%m-%d",
        )
        == "2026-06-15"
    )
    assert (
        humanize.naturaltime(
            10,
            when=now,
            max_delta=10,
            fallback_format="%Y-%m-%d %H:%M:%S",
        )
        == "2026-06-15 11:59:50"
    )
    assert (
        humanize.naturaltime(
            10.5,
            when=now,
            max_delta=10.5,
            fallback_format="%Y-%m-%d",
        )
        == "2026-06-15"
    )
    assert (
        humanize.naturaltime(
            10.4,
            when=now,
            max_delta=10.5,
        )
        == "10 seconds ago"
    )


# ---------------------------------------------------------------------------
# R3: Cutoff fallback formatting (abs(delta) >= max_delta)
# ---------------------------------------------------------------------------


def test_r3_datetime_below_equal_and_above_cutoff_past_and_future():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    cutoff = dt.timedelta(days=7)

    # Strictly below cutoff -> normal relative phrasing.
    assert (
        humanize.naturaltime(now - dt.timedelta(days=3), when=now, max_delta=cutoff)
        == "3 days ago"
    )
    assert (
        humanize.naturaltime(
            now - (cutoff - dt.timedelta(seconds=1)), when=now, max_delta=cutoff
        )
        == "6 days ago"
    )
    assert (
        humanize.naturaltime(now + dt.timedelta(days=3), when=now, max_delta=cutoff)
        == "3 days from now"
    )

    # Exact equality and above cutoff (past and future) -> fallback_format.
    assert (
        humanize.naturaltime(now - cutoff, when=now, max_delta=cutoff) == "Jun 08, 2026"
    )
    assert (
        humanize.naturaltime(now + cutoff, when=now, max_delta=cutoff) == "Jun 22, 2026"
    )
    assert (
        humanize.naturaltime(
            now + dt.timedelta(days=10),
            when=now,
            max_delta=cutoff,
            fallback_format="%Y-%m-%d",
        )
        == "2026-06-25"
    )


def test_r3_timedelta_past_and_future_ignores_future_flag():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    cutoff = 7 * 86400

    # Positive timedelta is past (future flag ignored); negative timedelta is future.
    assert (
        humanize.naturaltime(
            dt.timedelta(days=10),
            future=True,
            when=now,
            max_delta=cutoff,
            fallback_format="%Y-%m-%d",
        )
        == "2026-06-05"
    )
    assert (
        humanize.naturaltime(
            dt.timedelta(days=-10),
            future=False,
            when=now,
            max_delta=cutoff,
            fallback_format="%Y-%m-%d",
        )
        == "2026-06-25"
    )
    assert (
        humanize.naturaltime(dt.timedelta(days=3), when=now, max_delta=cutoff)
        == "3 days ago"
    )
    assert (
        humanize.naturaltime(dt.timedelta(days=-3), when=now, max_delta=cutoff)
        == "3 days from now"
    )


def test_r3_numeric_seconds_and_unconvertible_passthrough():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    cutoff = 7 * 86400

    assert (
        humanize.naturaltime(
            10 * 86400,
            future=False,
            when=now,
            max_delta=cutoff,
            fallback_format="%Y-%m-%d",
        )
        == "2026-06-05"
    )
    assert (
        humanize.naturaltime(
            10 * 86400,
            future=True,
            when=now,
            max_delta=cutoff,
            fallback_format="%Y-%m-%d",
        )
        == "2026-06-25"
    )
    assert (
        humanize.naturaltime(
            3 * 86400,
            future=True,
            when=now,
            max_delta=cutoff,
        )
        == "3 days from now"
    )
    assert humanize.naturaltime("not-a-date", when=now, max_delta=60) == "not-a-date"


def test_r3_timezone_aware_datetime_preserves_target_wall_time():
    utc = dt.timezone.utc
    plus5 = dt.timezone(dt.timedelta(hours=5))
    target = dt.datetime(2026, 1, 10, 23, 30, tzinfo=utc)
    when_far = dt.datetime(2026, 1, 20, 12, 0, tzinfo=plus5)
    when_near = dt.datetime(2026, 1, 11, 6, 30, tzinfo=plus5)  # 2h after target

    assert (
        humanize.naturaltime(
            target,
            when=when_far,
            max_delta=dt.timedelta(days=7),
            fallback_format="%Y-%m-%d %H:%M",
        )
        == "2026-01-10 23:30"
    )
    assert (
        humanize.naturaltime(
            target,
            when=when_near,
            max_delta=dt.timedelta(days=7),
        )
        == "2 hours ago"
    )


# ---------------------------------------------------------------------------
# R4: when=None resolution for timedelta, numeric, and datetime inputs
# ---------------------------------------------------------------------------


def test_r4_when_none_resolves_timedelta_and_numeric_against_current_time():
    with freezegun.freeze_time("2026-06-15 12:00:00"):
        assert (
            humanize.naturaltime(
                dt.timedelta(days=10),
                max_delta=dt.timedelta(days=7),
                fallback_format="%Y-%m-%d",
            )
            == "2026-06-05"
        )
        assert (
            humanize.naturaltime(
                dt.timedelta(days=-10),
                max_delta=dt.timedelta(days=7),
                fallback_format="%Y-%m-%d",
            )
            == "2026-06-25"
        )
        assert (
            humanize.naturaltime(
                10 * 86400,
                future=True,
                max_delta=7 * 86400,
                fallback_format="%Y-%m-%d",
            )
            == "2026-06-25"
        )
        assert (
            humanize.naturaltime(
                10 * 86400,
                future=False,
                max_delta=7 * 86400,
                fallback_format="%Y-%m-%d",
            )
            == "2026-06-05"
        )


def test_r4_when_none_resolves_naive_and_aware_datetime():
    with freezegun.freeze_time("2026-06-15 12:00:00"):
        assert (
            humanize.naturaltime(
                dt.datetime(2026, 6, 1, 12, 0, 0),
                max_delta=dt.timedelta(days=7),
            )
            == "Jun 01, 2026"
        )
        assert (
            humanize.naturaltime(
                dt.datetime(2026, 6, 12, 12, 0, 0),
                max_delta=dt.timedelta(days=7),
            )
            == "3 days ago"
        )
        assert (
            humanize.naturaltime(
                dt.datetime(2026, 6, 1, 23, 0, 0, tzinfo=dt.timezone.utc),
                max_delta=dt.timedelta(days=7),
            )
            == "Jun 01, 2026"
        )


# ---------------------------------------------------------------------------
# R5: Strict validation when max_delta is set
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_r5_non_finite_float_value_raises_value_error(bad_value):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with pytest.raises(ValueError, match=r"^value must be finite$"):
        humanize.naturaltime(bad_value, when=now, max_delta=60)


def test_r5_mixed_timezone_aware_and_naive_datetimes_raise_value_error():
    naive = dt.datetime(2026, 6, 15, 12, 0, 0)
    aware_far = dt.datetime(2026, 6, 1, 12, 0, 0, tzinfo=dt.timezone.utc)
    aware_near = dt.datetime(2026, 6, 14, 12, 0, 0, tzinfo=dt.timezone.utc)

    for value, when in (
        (aware_far, naive),
        (naive, aware_far),
        (aware_near, naive),
        (naive, aware_near),
    ):
        with pytest.raises(
            ValueError, match=r"^cannot mix timezone-aware and naive datetimes$"
        ):
            humanize.naturaltime(value, when=when, max_delta=dt.timedelta(days=7))


@pytest.mark.parametrize("bad_unit", ["days", "hours", "minutes", "bogus"])
def test_r5_invalid_minimum_unit_rejected_even_on_fallback_path(bad_unit):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    old = now - dt.timedelta(days=30)
    with pytest.raises(
        ValueError, match=rf"^Minimum unit '{bad_unit}' not supported$"
    ):
        humanize.naturaltime(
            old,
            when=now,
            minimum_unit=bad_unit,
            max_delta=dt.timedelta(days=7),
        )


def test_r5_valid_minimum_units_case_insensitive_with_max_delta():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    old = now - dt.timedelta(days=30)
    for unit in ("SECONDS", "Milliseconds", "MICROSECONDS"):
        assert (
            humanize.naturaltime(
                old,
                when=now,
                minimum_unit=unit,
                max_delta=dt.timedelta(days=7),
                fallback_format="%Y-%m-%d",
            )
            == "2026-05-16"
        )


# ---------------------------------------------------------------------------
# R6: fallback_format validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_fmt", ["", " ", "   ", "\t\n"])
def test_r6_empty_and_whitespace_fallback_format_raises_value_error(bad_fmt):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    for max_delta in (None, dt.timedelta(days=7), dt.timedelta(days=1)):
        with pytest.raises(
            ValueError, match=r"^fallback_format must be a non-empty string$"
        ):
            humanize.naturaltime(
                now - dt.timedelta(days=3),
                when=now,
                max_delta=max_delta,
                fallback_format=bad_fmt,
            )


@pytest.mark.parametrize("bad_fmt", [None, 123, ["%Y"], True])
def test_r6_non_string_fallback_format_raises_value_error(bad_fmt):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with pytest.raises(
        ValueError, match=r"^fallback_format must be a non-empty string$"
    ):
        humanize.naturaltime(now, when=now, fallback_format=bad_fmt)
