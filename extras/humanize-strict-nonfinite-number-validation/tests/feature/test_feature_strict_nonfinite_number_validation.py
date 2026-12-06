from decimal import Decimal
import inspect

import pytest

import humanize


def _all_formatters():
    return (
        humanize.intcomma,
        humanize.intword,
        humanize.metric,
        humanize.scientific,
    )


# ---------------------------------------------------------------------------
# R1: Default compatibility (strict=False) and keyword-only signature
# ---------------------------------------------------------------------------


def test_r1_strict_false_matches_default_across_all_four_functions():
    intcomma_inputs = [1234567, 1234.5, "1,000", "abc", None, True, float("nan"), float("inf"), float("-inf")]
    for val in intcomma_inputs:
        assert humanize.intcomma(val, strict=False) == humanize.intcomma(val)
        assert humanize.number.intcomma(val, strict=False) == humanize.intcomma(val)

    intword_inputs = [1_200_000, "1000000", "abc", None, True, float("nan"), float("inf"), float("-inf")]
    for val in intword_inputs:
        assert humanize.intword(val, strict=False) == humanize.intword(val)
        assert humanize.number.intword(val, strict=False) == humanize.intword(val)

    metric_inputs = [1500, 0, -220e-6, float("nan"), float("inf"), float("-inf")]
    for val in metric_inputs:
        assert humanize.metric(val, "V", strict=False) == humanize.metric(val, "V")
        assert humanize.number.metric(val, "V", strict=False) == humanize.metric(val, "V")

    sci_inputs = [500, -1000, "99", "foo", None, True, float("nan"), float("inf"), float("-inf")]
    for val in sci_inputs:
        assert humanize.scientific(val, strict=False) == humanize.scientific(val)
        assert humanize.number.scientific(val, strict=False) == humanize.scientific(val)


def test_r1_strict_is_keyword_only_with_default_false():
    for fn in _all_formatters():
        sig = inspect.signature(fn)
        assert "strict" in list(sig.parameters)
        param = sig.parameters["strict"]
        assert param.kind.name == 'KEYWORD_ONLY'
        assert param.default is False

    with pytest.raises(TypeError):
        humanize.intcomma(1000, None, True)
    with pytest.raises(TypeError):
        humanize.intword(1000, "%.1f", True)
    with pytest.raises(TypeError):
        humanize.metric(1000, "", 3, True)
    with pytest.raises(TypeError):
        humanize.scientific(1000, 2, True)


# ---------------------------------------------------------------------------
# R2: Rejection of None, bool, and non-numeric types (strict=True)
# ---------------------------------------------------------------------------


def test_r2_none_raises_type_error_with_exact_message():
    for fn in _all_formatters():
        assert "strict" in list(inspect.signature(fn).parameters)
        with pytest.raises(
            TypeError, match=r"^value must be a real number, not bool or None$"
        ):
            fn(None, strict=True)


@pytest.mark.parametrize("flag", [True, False])
def test_r2_booleans_raise_type_error_with_exact_message(flag):
    for fn in _all_formatters():
        assert "strict" in list(inspect.signature(fn).parameters)
        with pytest.raises(
            TypeError, match=r"^value must be a real number, not bool or None$"
        ):
            fn(flag, strict=True)


@pytest.mark.parametrize("bad_obj", [[1], {"a": 1}, complex(1, 2), object()])
def test_r2_other_non_numeric_types_raise_type_error(bad_obj):
    for fn in _all_formatters():
        assert "strict" in list(inspect.signature(fn).parameters)
        with pytest.raises(TypeError):
            fn(bad_obj, strict=True)


# ---------------------------------------------------------------------------
# R3: Rejection of non-finite values (strict=True)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_float", [float("nan"), float("inf"), float("-inf")])
def test_r3_non_finite_floats_raise_value_error(bad_float):
    for fn in _all_formatters():
        with pytest.raises(ValueError, match=r"^value must be a finite number$"):
            fn(bad_float, strict=True)


@pytest.mark.parametrize(
    "bad_decimal",
    [
        Decimal("NaN"),
        Decimal("sNaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_r3_non_finite_decimals_raise_value_error(bad_decimal):
    for fn in _all_formatters():
        with pytest.raises(ValueError, match=r"^value must be a finite number$"):
            fn(bad_decimal, strict=True)


@pytest.mark.parametrize(
    "bad_str",
    [
        "nan",
        "NaN",
        "inf",
        "+inf",
        "-inf",
        "Infinity",
        "-Infinity",
        "  nan  ",
        " -Inf ",
    ],
)
def test_r3_non_finite_strings_raise_value_error(bad_str):
    for fn in _all_formatters():
        with pytest.raises(ValueError, match=r"^value must be a finite number$"):
            fn(bad_str, strict=True)


# ---------------------------------------------------------------------------
# R4: Rejection of unparseable strings (strict=True)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_str", ["abc", "", "   ", "12.34.56"])
def test_r4_unparseable_strings_raise_value_error(bad_str):
    for fn in _all_formatters():
        with pytest.raises(ValueError) as exc_info:
            fn(bad_str, strict=True)
        assert str(exc_info.value).strip() != ""


def test_r4_non_integer_decimal_string_rejected_in_intword():
    with pytest.raises(ValueError) as exc_info:
        humanize.intword("123.45", strict=True)
    assert str(exc_info.value).strip() != ""


# ---------------------------------------------------------------------------
# R5: Rejection of negative precision / ndigits (strict=True)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("neg", [-1, -5])
def test_r5_negative_precision_and_ndigits_raise_value_error(neg):
    with pytest.raises(ValueError, match=r"^precision must be non-negative$"):
        humanize.intcomma(1000, ndigits=neg, strict=True)
    with pytest.raises(ValueError, match=r"^precision must be non-negative$"):
        humanize.metric(1500, precision=neg, strict=True)
    with pytest.raises(ValueError, match=r"^precision must be non-negative$"):
        humanize.scientific(500, precision=neg, strict=True)


def test_r5_zero_precision_and_none_ndigits_remain_valid():
    assert humanize.intcomma(1234.56, ndigits=0, strict=True) == "1,235"
    assert humanize.intcomma(1234, ndigits=None, strict=True) == "1,234"
    assert humanize.metric(1500, "V", precision=0, strict=True) == humanize.metric(
        1500, "V", precision=0
    )
    assert humanize.scientific(500, precision=0, strict=True) == "5 x 10²"


# ---------------------------------------------------------------------------
# R6: Valid finite inputs (strict=True)
# ---------------------------------------------------------------------------


def test_r6_valid_ints_floats_decimals_match_strict_false():
    for val in (0, -0.0, -12345, 1_234_567, 1234.56, Decimal("1234.5")):
        assert humanize.intcomma(val, strict=True) == humanize.intcomma(val)

    for val in (0, -0.0, -1_200_000, 1_200_000, Decimal("1200000")):
        assert humanize.intword(val, strict=True) == humanize.intword(val)

    for val in (0, -0.0, -1500, 1500, 220e-6, Decimal("1500")):
        assert humanize.metric(val, "V", strict=True) == humanize.metric(val, "V")

    for val in (0, -0.0, -1000, 500, 0.3, Decimal("500")):
        assert humanize.scientific(val, strict=True) == humanize.scientific(val)


def test_r6_very_large_integers_supported_in_intcomma_and_intword():
    assert (
        humanize.intcomma(10**40, strict=True)
        == "10,000,000,000,000,000,000,000,000,000,000,000,000,000"
    )
    assert humanize.intcomma(10**400, strict=True) == humanize.intcomma(10**400)
    assert humanize.intword(10**100, strict=True) == "1.0 googol"


def test_r6_valid_numeric_strings_across_all_four_functions():
    assert humanize.intcomma("1000", strict=True) == "1,000"
    assert humanize.intcomma("1,234.50", ndigits=2, strict=True) == "1,234.50"
    assert humanize.intword("1000000", strict=True) == "1.0 million"
    assert humanize.scientific("99", strict=True) == "9.90 x 10¹"
    assert humanize.metric("1500", "V", strict=True) == "1.50 kV"
    assert humanize.metric("-0.0022", "F", strict=True) == humanize.metric(
        -0.0022, "F"
    )


def test_r1_strict_false_exact_outputs_all_four_functions():
    class NonNumeric:
        def __str__(self) -> str:
            return "non-numeric-obj"

    # intcomma strict=False exact values (strings, floats, non-finite, unparseable)
    assert humanize.intcomma(1_234_567, strict=False) == "1,234,567"
    assert humanize.intcomma("1,234", strict=False) == "1,234"
    assert humanize.intcomma("1,234.5", strict=False) == "1,234.5"
    assert humanize.intcomma("nan", strict=False) == "NaN"
    assert humanize.intcomma("inf", strict=False) == "+Inf"
    assert humanize.intcomma("-inf", strict=False) == "-Inf"
    assert humanize.intcomma(float("nan"), strict=False) == "NaN"
    assert humanize.intcomma(float("inf"), strict=False) == "+Inf"
    assert humanize.intcomma(float("-inf"), strict=False) == "-Inf"
    assert humanize.intcomma("abc", strict=False) == "abc"
    assert humanize.intcomma(None, strict=False) == "None"
    assert humanize.intcomma(NonNumeric(), strict=False) == "non-numeric-obj"

    # intword strict=False exact values
    assert humanize.intword(1_200_000, strict=False) == "1.2 million"
    assert humanize.intword(float("nan"), strict=False) == "NaN"
    assert humanize.intword(float("inf"), strict=False) == "+Inf"
    assert humanize.intword(float("-inf"), strict=False) == "-Inf"
    assert humanize.intword("abc", strict=False) == "abc"
    assert humanize.intword(None, strict=False) == "None"

    # scientific strict=False exact values
    assert humanize.scientific(500, strict=False) == "5.00 x 10²"
    assert humanize.scientific("99", strict=False) == "9.90 x 10¹"
    assert humanize.scientific(float("nan"), strict=False) == "NaN"
    assert humanize.scientific(float("inf"), strict=False) == "+Inf"
    assert humanize.scientific(float("-inf"), strict=False) == "-Inf"
    assert humanize.scientific("foo", strict=False) == "foo"
    assert humanize.scientific(None, strict=False) == "None"

    # metric strict=False exact values
    assert humanize.metric(1500, "V", strict=False) == "1.50 kV"
    assert humanize.metric(float("nan"), strict=False) == "NaN"
    assert humanize.metric(float("inf"), strict=False) == "+Inf"
    assert humanize.metric(float("-inf"), strict=False) == "-Inf"


@pytest.mark.parametrize("bad_val", [float("nan"), float("inf"), float("-inf")])
def test_r3_custom_real_like_non_finite_raises_value_error(bad_val):
    class FloatLike:
        def __init__(self, v: float) -> None:
            self._v = v

        def __float__(self) -> float:
            return self._v

    for fn in _all_formatters():
        with pytest.raises(ValueError, match=r"^value must be a finite number$"):
            fn(FloatLike(bad_val), strict=True)


def test_r6_custom_float_like_finite_value_accepted():
    from fractions import Fraction

    val = Fraction(3000, 2)  # 1500.0
    assert humanize.intcomma(val, ndigits=1, strict=True) == "1,500.0"
    assert humanize.intword(val, strict=True) == "1.5 thousand"
    assert humanize.metric(val, "V", strict=True) == "1.50 kV"
    assert humanize.scientific(val, strict=True) == "1.50 x 10³"
