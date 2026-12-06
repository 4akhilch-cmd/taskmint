from __future__ import annotations

import gettext
from decimal import Decimal

import pytest

import humanize
from humanize import number


def _activate_locale(monkeypatch: pytest.MonkeyPatch, locale: str) -> None:
    monkeypatch.setitem(
        humanize.i18n._TRANSLATIONS, locale, gettext.NullTranslations()
    )
    humanize.i18n.activate(locale)


def test_r1_public_export_and_ratio_scaling() -> None:
    assert humanize.percentage is number.percentage
    assert "percentage" in humanize.__all__
    assert humanize.percentage(0.1234) == "12.3%"
    assert humanize.percentage(0.5) == "50.0%"
    assert humanize.percentage(1) == "100.0%"
    assert humanize.percentage(12.345) == "1234.5%"


def test_r1_from_ratio_false_and_precision_zero() -> None:
    assert humanize.percentage(12.34, from_ratio=False) == "12.3%"
    assert humanize.percentage(100, from_ratio=False) == "100.0%"
    assert humanize.percentage(Decimal("12.345"), from_ratio=False, precision=2) == "12.35%"
    assert humanize.percentage(0.1234, precision=0) == "12%"
    assert humanize.percentage(0.125, precision=0) == "13%"


def test_r1_decimal_round_half_up() -> None:
    assert humanize.percentage(0.1235) == "12.4%"
    assert humanize.percentage(0.1245) == "12.5%"
    assert humanize.percentage(Decimal("0.1255"), precision=1) == "12.6%"
    assert humanize.percentage(-0.1245) == "-12.5%"
    assert humanize.percentage(0.0005) == "0.1%"
    assert humanize.percentage(0.0004) == "0.0%"


def test_r1_locale_decimal_separator(monkeypatch: pytest.MonkeyPatch) -> None:
    try:
        _activate_locale(monkeypatch, "fr_FR")
        assert humanize.percentage(0.1234) == "12,3%"
        assert humanize.percentage(12.34, from_ratio=False, precision=2) == "12,34%"
        assert humanize.percentage(0.1234, precision=0) == "12%"
    finally:
        humanize.i18n.deactivate()


def test_r2_zero_and_negative_zero() -> None:
    assert humanize.percentage(0) == "0.0%"
    assert humanize.percentage(0.0) == "0.0%"
    assert humanize.percentage(-0.0) == "0.0%"
    assert humanize.percentage(Decimal("0")) == "0.0%"
    assert humanize.percentage(Decimal("-0")) == "0.0%"
    assert humanize.percentage(0, precision=0) == "0%"
    assert humanize.percentage(-0.0, strip_zeros=True) == "0%"
    assert humanize.percentage(-0.0, precision=2) == "0.00%"


def test_r2_rounding_to_zero_and_locale(monkeypatch: pytest.MonkeyPatch) -> None:
    assert humanize.percentage(-0.0001) == "0.0%"
    assert humanize.percentage(0.0001) == "0.0%"
    assert humanize.percentage(Decimal("-0.0004")) == "0.0%"
    assert humanize.percentage(-0.0001, precision=0) == "0%"
    try:
        _activate_locale(monkeypatch, "fr_FR")
        assert humanize.percentage(-0.0) == "0,0%"
        assert humanize.percentage(-0.0, strip_zeros=True) == "0%"
    finally:
        humanize.i18n.deactivate()


def test_r3_strip_zeros_true() -> None:
    assert humanize.percentage(1.0, strip_zeros=True) == "100%"
    assert humanize.percentage(0.5, strip_zeros=True) == "50%"
    assert humanize.percentage(0.125, precision=2, strip_zeros=True) == "12.5%"
    assert humanize.percentage(Decimal("0.1200"), precision=3, strip_zeros=True) == "12%"
    assert humanize.percentage(-0.5, strip_zeros=True) == "-50%"
    assert humanize.percentage(0.123, precision=2, strip_zeros=True) == "12.3%"


def test_r3_strip_zeros_false_retains_digits() -> None:
    assert humanize.percentage(1.0, precision=1, strip_zeros=False) == "100.0%"
    assert humanize.percentage(1.0, precision=3, strip_zeros=False) == "100.000%"
    assert humanize.percentage(0.125, precision=2, strip_zeros=False) == "12.50%"


def test_r4_clamp_lower_extreme() -> None:
    assert humanize.percentage(0.0004, clamp_extremes=True) == "<0.1%"
    assert humanize.percentage(0.0008, clamp_extremes=True) == "<0.1%"
    assert humanize.percentage(0.001, clamp_extremes=True) == "0.1%"
    assert humanize.percentage(0.00004, precision=2, clamp_extremes=True) == "<0.01%"
    assert humanize.percentage(0.004, precision=0, clamp_extremes=True) == "<1%"
    assert humanize.percentage(0.009, precision=0, clamp_extremes=True) == "<1%"
    assert humanize.percentage(0.01, precision=0, clamp_extremes=True) == "1%"


def test_r4_clamp_upper_extreme() -> None:
    assert humanize.percentage(0.9996, clamp_extremes=True) == ">99.9%"
    assert humanize.percentage(0.9995, clamp_extremes=True) == ">99.9%"
    assert humanize.percentage(0.9994, clamp_extremes=True) == "99.9%"
    assert humanize.percentage(0.99996, precision=2, clamp_extremes=True) == ">99.99%"
    assert humanize.percentage(0.996, precision=0, clamp_extremes=True) == ">99%"
    assert humanize.percentage(0.994, precision=0, clamp_extremes=True) == "99%"


def test_r4_clamp_non_clamped_boundaries_and_locale(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert humanize.percentage(0, clamp_extremes=True) == "0.0%"
    assert humanize.percentage(1.0, clamp_extremes=True) == "100.0%"
    assert humanize.percentage(100, from_ratio=False, clamp_extremes=True) == "100.0%"
    assert humanize.percentage(1.05, clamp_extremes=True) == "105.0%"
    assert humanize.percentage(-0.0004, clamp_extremes=True) == "0.0%"
    assert humanize.percentage(-0.05, clamp_extremes=True) == "-5.0%"
    try:
        _activate_locale(monkeypatch, "fr_FR")
        assert humanize.percentage(0.0004, clamp_extremes=True) == "<0,1%"
        assert humanize.percentage(0.9996, clamp_extremes=True) == ">99,9%"
    finally:
        humanize.i18n.deactivate()


def test_r5_signed_positive_negative_zero() -> None:
    assert humanize.percentage(0.05, signed=True) == "+5.0%"
    assert humanize.percentage(1.0, strip_zeros=True, signed=True) == "+100%"
    assert humanize.percentage(-0.05, signed=True) == "-5.0%"
    assert humanize.percentage(0, signed=True) == "0.0%"
    assert humanize.percentage(-0.0, signed=True) == "0.0%"
    assert humanize.percentage(0.0001, signed=True) == "0.0%"
    assert humanize.percentage(-0.0001, signed=True) == "0.0%"


def test_r5_signed_with_clamped_extremes() -> None:
    assert humanize.percentage(0.0004, clamp_extremes=True, signed=True) == "<0.1%"
    assert humanize.percentage(0.9996, clamp_extremes=True, signed=True) == ">99.9%"
    assert humanize.percentage(1.0, clamp_extremes=True, signed=True) == "+100.0%"
    assert humanize.percentage(0.5, clamp_extremes=True, signed=True) == "+50.0%"
    assert humanize.percentage(0, clamp_extremes=True, signed=True) == "0.0%"


@pytest.mark.parametrize("bad_value", [True, False, None, "0.5", [0.5]])
def test_r6_invalid_value_type(bad_value: object) -> None:
    with pytest.raises(TypeError):
        humanize.percentage(bad_value)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "non_finite",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_r6_non_finite_value(non_finite: float | Decimal) -> None:
    with pytest.raises(ValueError, match=r"^value must be finite$"):
        humanize.percentage(non_finite)


@pytest.mark.parametrize("bad_precision", [-1, -10, True, False, 1.5, "1", None])
def test_r6_invalid_precision(bad_precision: object) -> None:
    with pytest.raises(ValueError, match=r"^precision must be a non-negative integer$"):
        humanize.percentage(0.5, precision=bad_precision)  # type: ignore[arg-type]
