import inspect

import pytest

import humanize


# ---------------------------------------------------------------------------
# R1: Default compatibility and keyword-only signature
# ---------------------------------------------------------------------------


def test_r1_explicit_defaults_match_existing_output():
    cases = [
        ([], ""),
        (["one"], "one"),
        (["one", "two"], "one and two"),
        (["one", "two", "three"], "one, two and three"),
        (["a", "b", "c", "d"], "a, b, c and d"),
    ]
    for items, expected in cases:
        assert humanize.natural_list(items) == expected
        assert (
            humanize.natural_list(
                items,
                conjunction=None,
                oxford_comma=False,
                max_items=None,
                overflow_format="{count} more",
            )
            == expected
        )
        assert (
            humanize.lists.natural_list(
                items,
                conjunction=None,
                oxford_comma=False,
                max_items=None,
                overflow_format="{count} more",
            )
            == expected
        )


def test_r1_new_parameters_are_keyword_only_with_expected_defaults():
    sig = inspect.signature(humanize.natural_list)
    expected_defaults = {
        "conjunction": None,
        "oxford_comma": False,
        "max_items": None,
        "overflow_format": "{count} more",
    }
    for name, default in expected_defaults.items():
        assert name in sig.parameters
        param = sig.parameters[name]
        assert param.kind is inspect.Parameter.KEYWORD_ONLY
        assert param.default == default

    with pytest.raises(TypeError):
        humanize.natural_list(["a", "b"], "or")


# ---------------------------------------------------------------------------
# R2: Iterable handling and string conversion
# ---------------------------------------------------------------------------


def test_r2_iterable_types_single_pass_and_str_conversion():
    class SinglePassIterable:
        def __init__(self, data):
            self._data = data
            self.iter_calls = 0

        def __iter__(self):
            self.iter_calls += 1
            return iter(self._data)

    class Label:
        def __init__(self, text):
            self._text = text

        def __str__(self):
            return self._text

    single = SinglePassIterable([1, 2, Label("three")])
    assert (
        humanize.natural_list(single, oxford_comma=True) == "1, 2, and three"
    )
    assert single.iter_calls == 1

    gen = (x for x in ("alpha", "beta", "gamma"))
    assert humanize.natural_list(gen, conjunction="or") == "alpha, beta or gamma"

    assert humanize.natural_list({"only"}, oxford_comma=True) == "only"


def test_r2_empty_and_single_item_ignore_formatting_options():
    for empty in ([], (), (x for x in ())):
        assert (
            humanize.natural_list(
                empty,
                conjunction="or",
                oxford_comma=True,
                max_items=1,
                overflow_format="{count} others",
            )
            == ""
        )

    for single in ([42], (42,), (x for x in [42])):
        assert (
            humanize.natural_list(
                single,
                conjunction="or",
                oxford_comma=True,
                max_items=1,
                overflow_format="{count} others",
            )
            == "42"
        )


# ---------------------------------------------------------------------------
# R3: Custom conjunction
# ---------------------------------------------------------------------------


def test_r3_custom_conjunction_two_and_more_items():
    assert humanize.natural_list(["a", "b"], conjunction="or") == "a or b"
    assert humanize.natural_list(["a", "b", "c"], conjunction="or") == "a, b or c"
    assert (
        humanize.natural_list(["a", "b", "c", "d"], conjunction="nor")
        == "a, b, c nor d"
    )
    assert humanize.natural_list(["a", "b", "c"], conjunction="&") == "a, b & c"
    assert humanize.natural_list(["a", "b", "c"], conjunction=None) == "a, b and c"


@pytest.mark.parametrize("bad_conj", ["", " ", "   ", "\t\n", 123, True, ["or"]])
def test_r3_invalid_conjunction_raises_value_error(bad_conj):
    with pytest.raises(ValueError, match=r"^conjunction must be a non-empty string$"):
        humanize.natural_list(["a", "b"], conjunction=bad_conj)
    with pytest.raises(ValueError, match=r"^conjunction must be a non-empty string$"):
        humanize.natural_list([], conjunction=bad_conj)


# ---------------------------------------------------------------------------
# R4: Serial comma (oxford_comma)
# ---------------------------------------------------------------------------


def test_r4_oxford_comma_three_or_more_tokens():
    assert humanize.natural_list(["a", "b", "c"], oxford_comma=True) == "a, b, and c"
    assert (
        humanize.natural_list(["a", "b", "c", "d"], oxford_comma=True)
        == "a, b, c, and d"
    )
    assert (
        humanize.natural_list(["a", "b", "c"], conjunction="or", oxford_comma=True)
        == "a, b, or c"
    )
    assert humanize.natural_list(["a", "b", "c"], oxford_comma=False) == "a, b and c"


def test_r4_oxford_comma_two_tokens_has_no_comma():
    assert humanize.natural_list(["a", "b"], oxford_comma=True) == "a and b"
    assert (
        humanize.natural_list(["a", "b"], conjunction="or", oxford_comma=True)
        == "a or b"
    )


# ---------------------------------------------------------------------------
# R5: Overflow truncation (max_items and overflow_format)
# ---------------------------------------------------------------------------


def test_r5_max_items_truncates_with_default_and_custom_overflow_format():
    items = ["a", "b", "c", "d", "e"]
    assert humanize.natural_list(items, max_items=2) == "a, b and 3 more"
    assert humanize.natural_list(items, max_items=3) == "a, b, c and 2 more"
    assert humanize.natural_list(["a", "b"], max_items=1) == "a and 1 more"
    assert (
        humanize.natural_list(items, max_items=2, overflow_format="{count} others")
        == "a, b and 3 others"
    )
    assert (
        humanize.natural_list(items, max_items=2, overflow_format="others")
        == "a, b and others"
    )


def test_r5_max_items_combined_with_oxford_comma_and_conjunction():
    assert (
        humanize.natural_list(
            ["a", "b", "c", "d", "e"], max_items=2, oxford_comma=True
        )
        == "a, b, and 3 more"
    )
    # max_items=1 yields 2 rendered tokens -> no serial comma even with oxford_comma=True.
    assert (
        humanize.natural_list(["a", "b", "c"], max_items=1, oxford_comma=True)
        == "a and 2 more"
    )
    assert (
        humanize.natural_list(
            (x for x in ["Alice", "Bob", "Cara", "Dan"]),
            conjunction="or",
            oxford_comma=True,
            max_items=2,
            overflow_format="{count} others",
        )
        == "Alice, Bob, or 2 others"
    )


def test_r5_max_items_equal_or_larger_than_length_no_overflow():
    items = ["a", "b", "c"]
    assert humanize.natural_list(items, max_items=3) == "a, b and c"
    assert humanize.natural_list(items, max_items=5) == "a, b and c"
    assert (
        humanize.natural_list(items, max_items=3, oxford_comma=True) == "a, b, and c"
    )
    assert humanize.natural_list(["a", "b"], max_items=2) == "a and b"


# ---------------------------------------------------------------------------
# R6: Parameter validation for max_items and overflow_format
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad_max", [0, -1, -50, True, False, 1.5, 2.0, "2", [1]])
def test_r6_invalid_max_items_raises_value_error(bad_max):
    with pytest.raises(ValueError, match=r"^max_items must be a positive integer$"):
        humanize.natural_list(["a", "b", "c"], max_items=bad_max)
    with pytest.raises(ValueError, match=r"^max_items must be a positive integer$"):
        humanize.natural_list([], max_items=bad_max)


@pytest.mark.parametrize(
    "bad_fmt",
    [None, 123, "{count", "{}", "{other}", "{count} {extra}"],
)
def test_r6_invalid_overflow_format_raises_value_error(bad_fmt):
    # Invalid overflow_format raises even when max_items is None or does not trigger overflow.
    with pytest.raises(
        ValueError, match=r"^overflow_format must be a valid format string$"
    ):
        humanize.natural_list(["a", "b"], overflow_format=bad_fmt)
    with pytest.raises(
        ValueError, match=r"^overflow_format must be a valid format string$"
    ):
        humanize.natural_list(["a", "b"], max_items=5, overflow_format=bad_fmt)


def test_r6_validation_runs_before_iterating_items():
    def exploding():
        raise RuntimeError("items should not have been iterated")
        yield "x"

    with pytest.raises(ValueError, match=r"^conjunction must be a non-empty string$"):
        humanize.natural_list(exploding(), conjunction="")
    with pytest.raises(ValueError, match=r"^max_items must be a positive integer$"):
        humanize.natural_list(exploding(), max_items=0)
    with pytest.raises(
        ValueError, match=r"^overflow_format must be a valid format string$"
    ):
        humanize.natural_list(exploding(), overflow_format="{missing}")
