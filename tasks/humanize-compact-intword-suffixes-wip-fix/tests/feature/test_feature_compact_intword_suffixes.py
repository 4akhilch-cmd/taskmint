import humanize
import pytest


# ---------------------------------------------------------------------------
# R1: Default compatibility and public interface
# ---------------------------------------------------------------------------


def test_r1_explicit_defaults_match_standard_output():
    cases = [
        (0, "%.1f", "0"),
        (100, "%.1f", "100"),
        (12_400, "%.1f", "12.4 thousand"),
        (1_000_000, "%.1f", "1.0 million"),
        (-2_300_000, "%.1f", "-2.3 million"),
        (999_950, "%.1f", "1.0 million"),
        (10**24 - 1, "%.1f", "1.0 septillion"),
        (10**100, "%.1f", "1.0 googol"),
        ("1234000", "%0.3f", "1.234 million"),
        (float("inf"), "%.1f", "+Inf"),
        (float("-inf"), "%.1f", "-Inf"),
        (float("nan"), "%.1f", "NaN"),
        (None, "%.1f", "None"),
        ("invalid", "%.1f", "invalid"),
    ]
    for value, fmt, expected in cases:
        assert humanize.intword(value, fmt, compact=False, strip_zeros=False) == expected
        assert humanize.intword(value, fmt, compact=False, strip_zeros=False) == humanize.intword(value, fmt)


def test_r1_keyword_only_signature_and_reexport():
    assert humanize.intword is humanize.number.intword
    assert humanize.intword(1_500, compact=True, strip_zeros=False) == "1.5K"

    with pytest.raises(TypeError):
        humanize.intword(1_500, "%.1f", True)  # type: ignore[misc]

    with pytest.raises(TypeError):
        humanize.intword(1_500, "%.1f", False, True)  # type: ignore[misc]


# ---------------------------------------------------------------------------
# R2: Compact suffix scale and formatting
# ---------------------------------------------------------------------------


def test_r2_compact_all_eleven_suffixes():
    expected_suffixes = [
        (3, "K"),
        (6, "M"),
        (9, "B"),
        (12, "T"),
        (15, "Qa"),
        (18, "Qi"),
        (21, "Sx"),
        (24, "Sp"),
        (27, "Oc"),
        (30, "No"),
        (33, "Dc"),
    ]
    for exp, suffix in expected_suffixes:
        assert humanize.intword(10**exp, compact=True) == f"1.0{suffix}"
        assert humanize.intword(25 * 10 ** (exp - 1), compact=True) == f"2.5{suffix}"

    assert humanize.intword(1_500, compact=True) == "1.5K"
    assert humanize.intword("1500", compact=True) == "1.5K"
    assert humanize.intword(1_500, "%.2f", compact=True) == "1.50K"
    assert humanize.intword(12_345_678, "%.3f", compact=True) == "12.346M"


def test_r2_compact_below_thousand_and_no_space():
    assert humanize.intword(0, compact=True) == "0"
    assert humanize.intword(1, compact=True) == "1"
    assert humanize.intword(42, compact=True) == "42"
    assert humanize.intword(999, compact=True) == "999"
    assert humanize.intword(999.9, compact=True) == "999"
    assert humanize.intword("500", compact=True) == "500"
    assert humanize.intword(-1, compact=True) == "-1"
    assert humanize.intword(-500, compact=True) == "-500"
    assert humanize.intword(-999, compact=True) == "-999"

    res = humanize.intword(1_000, compact=True)
    assert res == "1.0K"
    assert " " not in res


def test_r2_compact_locale_decimal_separator(monkeypatch):
    monkeypatch.setattr(humanize.i18n, "decimal_separator", lambda: ",")
    monkeypatch.setattr(humanize.number, "decimal_separator", lambda: ",")
    assert humanize.intword(1_500_000, compact=True) == "1,5M"
    assert humanize.intword(-2_300, compact=True) == "-2,3K"
    assert humanize.intword(1_250, "%.2f", compact=True) == "1,25K"


# ---------------------------------------------------------------------------
# R3: Sign and zero handling
# ---------------------------------------------------------------------------


def test_r3_compact_negative_values():
    assert humanize.intword(-1_000, compact=True) == "-1.0K"
    assert humanize.intword(-1_500, compact=True) == "-1.5K"
    assert humanize.intword(-2_300_000, compact=True) == "-2.3M"
    assert humanize.intword(-10**9, compact=True) == "-1.0B"
    assert humanize.intword(-10**33, compact=True) == "-1.0Dc"
    assert humanize.intword("-4500", compact=True) == "-4.5K"


def test_r3_compact_zero_and_negative_zero():
    for val in (0, 0.0, -0.0, "0"):
        assert humanize.intword(val, compact=True) == "0"
        assert humanize.intword(val, compact=True, strip_zeros=True) == "0"


# ---------------------------------------------------------------------------
# R4: Rounding-boundary rollover
# ---------------------------------------------------------------------------


def test_r4_compact_rounding_rollover_promotes_unit():
    assert humanize.intword(999_950, compact=True) == "1.0M"
    assert humanize.intword(999_950, compact=True, strip_zeros=True) == "1M"
    assert humanize.intword(-999_950, compact=True) == "-1.0M"
    assert humanize.intword(-999_950, compact=True, strip_zeros=True) == "-1M"
    assert humanize.intword(999_950_000, compact=True) == "1.0B"
    assert humanize.intword(999_995, "%.2f", compact=True) == "1.00M"
    assert humanize.intword(999_995, "%.2f", compact=True, strip_zeros=True) == "1M"
    assert humanize.intword(10**24 - 1, compact=True) == "1.0Sp"
    assert humanize.intword(10**33 - 1, compact=True) == "1.0Dc"


def test_r4_compact_non_rollover_and_dc_ceiling():
    assert humanize.intword(999_949, compact=True) == "999.9K"
    assert humanize.intword(10**36 - 1, compact=True) == "1000.0Dc"
    assert humanize.intword(10**36 - 1, compact=True, strip_zeros=True) == "1000Dc"


# ---------------------------------------------------------------------------
# R5: Trailing-zero trimming
# ---------------------------------------------------------------------------


def test_r5_strip_zeros_standard_and_compact():
    assert humanize.intword(2_000_000, strip_zeros=True) == "2 million"
    assert humanize.intword(1_000_000, strip_zeros=True) == "1 million"
    assert humanize.intword(1_500_000, "%.2f", strip_zeros=True) == "1.5 million"
    assert humanize.intword(1_500, "%.2f", compact=True, strip_zeros=True) == "1.5K"
    assert humanize.intword(2_000, "%.3f", compact=True, strip_zeros=True) == "2K"
    assert humanize.intword(1_250, "%.3f", compact=True, strip_zeros=True) == "1.25K"
    assert humanize.intword(-2_000_000, compact=True, strip_zeros=True) == "-2M"


def test_r5_strip_zeros_preserves_integer_zeros():
    assert humanize.intword(10_000, "%.0f", compact=True, strip_zeros=True) == "10K"
    assert humanize.intword(10_000, "%.1f", compact=True, strip_zeros=True) == "10K"
    assert humanize.intword(100_000, "%.2f", compact=True, strip_zeros=True) == "100K"
    assert humanize.intword(10_000_000, "%.0f", strip_zeros=True) == "10 million"
    assert humanize.intword(100_000_000, "%.1f", strip_zeros=True) == "100 million"
    assert humanize.intword(10**36, compact=True, strip_zeros=True) == "1000Dc"


def test_r5_strip_zeros_locale_decimal_separator(monkeypatch):
    monkeypatch.setattr(humanize.i18n, "decimal_separator", lambda: ",")
    monkeypatch.setattr(humanize.number, "decimal_separator", lambda: ",")
    assert humanize.intword(2_000_000, compact=True, strip_zeros=True) == "2M"
    assert humanize.intword(1_500_000, "%.2f", compact=True, strip_zeros=True) == "1,5M"
    assert humanize.intword(10_000, "%.1f", compact=True, strip_zeros=True) == "10K"
    assert humanize.intword(2_000_000, strip_zeros=True) == "2 million"
    assert humanize.intword(1_500_000, "%.2f", strip_zeros=True) == "1,5 million"


# ---------------------------------------------------------------------------
# R6: Very large values in compact mode
# ---------------------------------------------------------------------------


def test_r6_compact_very_large_scales_against_dc():
    assert humanize.intword(10**36, compact=True) == "1000.0Dc"
    assert humanize.intword(10**36, compact=True, strip_zeros=True) == "1000Dc"
    assert humanize.intword(-10**36, compact=True) == "-1000.0Dc"
    assert humanize.intword(5 * 10**39, compact=True) == "5000000.0Dc"
    assert humanize.intword(5 * 10**39, compact=True, strip_zeros=True) == "5000000Dc"


def test_r6_compact_googol_uses_dc_not_googol():
    res = humanize.intword(10**100, compact=True)
    assert res.endswith("Dc")
    assert "googol" not in res
    assert humanize.intword(10**100, compact=False, strip_zeros=True) == "1 googol"


# ---------------------------------------------------------------------------
# R7: Non-finite and non-numeric inputs
# ---------------------------------------------------------------------------


def test_r7_non_finite_floats_across_flags():
    for compact in (False, True):
        for strip_zeros in (False, True):
            assert humanize.intword(float("nan"), compact=compact, strip_zeros=strip_zeros) == "NaN"
            assert humanize.intword(float("inf"), compact=compact, strip_zeros=strip_zeros) == "+Inf"
            assert humanize.intword(float("-inf"), compact=compact, strip_zeros=strip_zeros) == "-Inf"
            assert humanize.intword("nan", compact=compact, strip_zeros=strip_zeros) == "NaN"
            assert humanize.intword("inf", compact=compact, strip_zeros=strip_zeros) == "+Inf"
            assert humanize.intword("-inf", compact=compact, strip_zeros=strip_zeros) == "-Inf"


def test_r7_non_numeric_and_none_return_str():
    for bad in (None, "abc", "invalid", "", [1, 2]):
        assert humanize.intword(bad, compact=True) == str(bad)  # type: ignore[arg-type]
        assert humanize.intword(bad, strip_zeros=True) == str(bad)  # type: ignore[arg-type]
        assert humanize.intword(bad, compact=True, strip_zeros=True) == str(bad)  # type: ignore[arg-type]
