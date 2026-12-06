from __future__ import annotations

import pytest

import humanize
from humanize import filesize


def test_r1_public_export_and_whitespace_signs() -> None:
    assert humanize.parse_size is filesize.parse_size
    assert "parse_size" in humanize.__all__
    assert humanize.parse_size("1.5 kB") == 1500
    assert humanize.parse_size("250kB") == 250000
    assert humanize.parse_size("  +1.5  kB  ") == 1500
    assert humanize.parse_size("-2 KiB") == -2048
    assert humanize.parse_size("\t0 Bytes\n") == 0


def test_r1_decimal_forms_and_unitless() -> None:
    assert humanize.parse_size(".5 kB") == 500
    assert humanize.parse_size("5. kB") == 5000
    assert humanize.parse_size("512") == 512
    assert humanize.parse_size("-10") == -10
    assert humanize.parse_size("0") == 0
    assert humanize.parse_size("512", binary=True) == 512
    assert humanize.parse_size("512", binary=False) == 512


@pytest.mark.parametrize("text", ["1 B", "1 b", "1 Byte", "1 byte", "1 Bytes", "1 BYTES"])
@pytest.mark.parametrize("binary", [None, True, False])
def test_r2_byte_units_case_insensitive(text: str, binary: bool | None) -> None:
    assert humanize.parse_size(text, binary=binary) == 1


@pytest.mark.parametrize(
    "unit, exp",
    [
        ("kB", 1),
        ("KB", 1),
        ("kb", 1),
        ("MB", 2),
        ("mb", 2),
        ("GB", 3),
        ("TB", 4),
        ("PB", 5),
        ("EB", 6),
        ("ZB", 7),
        ("YB", 8),
        ("RB", 9),
        ("QB", 10),
        ("qb", 10),
    ],
)
def test_r2_decimal_si_units_case_insensitive(unit: str, exp: int) -> None:
    assert humanize.parse_size(f"1 {unit}") == 1000**exp


@pytest.mark.parametrize(
    "unit, exp",
    [
        ("KiB", 1),
        ("kib", 1),
        ("KIB", 1),
        ("MiB", 2),
        ("mib", 2),
        ("GiB", 3),
        ("TiB", 4),
        ("PiB", 5),
        ("EiB", 6),
        ("ZiB", 7),
        ("YiB", 8),
        ("RiB", 9),
        ("QiB", 10),
        ("qib", 10),
    ],
)
def test_r2_binary_iec_units_case_insensitive(unit: str, exp: int) -> None:
    assert humanize.parse_size(f"1 {unit}") == 1024**exp


def test_r3_iec_and_si_compatible_binary_flags() -> None:
    assert humanize.parse_size("2 KiB", binary=None) == 2048
    assert humanize.parse_size("2 KiB", binary=True) == 2048
    assert humanize.parse_size("2 kB", binary=None) == 2000
    assert humanize.parse_size("2 kB", binary=False) == 2000


def test_r3_conflicting_binary_flags() -> None:
    with pytest.raises(
        ValueError, match=r"^binary=False conflicts with IEC binary unit$"
    ):
        humanize.parse_size("1 KiB", binary=False)
    with pytest.raises(
        ValueError, match=r"^binary=False conflicts with IEC binary unit$"
    ):
        humanize.parse_size("2 mib", binary=False)
    with pytest.raises(
        ValueError, match=r"^binary=True conflicts with decimal SI unit$"
    ):
        humanize.parse_size("1 kB", binary=True)
    with pytest.raises(
        ValueError, match=r"^binary=True conflicts with decimal SI unit$"
    ):
        humanize.parse_size("2 MB", binary=True)


@pytest.mark.parametrize(
    "unit, exp",
    list(zip("KMGTPEZYRQ", range(1, 11))) + [("k", 1), ("m", 2), ("q", 10)],
)
def test_r4_gnu_units_default_and_false(unit: str, exp: int) -> None:
    assert humanize.parse_size(f"2{unit}") == 2 * (1000**exp)
    assert humanize.parse_size(f"2{unit}", binary=False) == 2 * (1000**exp)


@pytest.mark.parametrize(
    "unit, exp",
    list(zip("KMGTPEZYRQ", range(1, 11))) + [("k", 1), ("m", 2), ("q", 10)],
)
def test_r4_gnu_units_binary_true(unit: str, exp: int) -> None:
    assert humanize.parse_size(f"2{unit}", binary=True) == 2 * (1024**exp)


def test_r5_large_exact_decimal_precision() -> None:
    qb = humanize.parse_size("1 QB")
    qib = humanize.parse_size("1 QiB")
    assert type(qb) is int
    assert type(qib) is int
    assert qb == 1000**10
    assert qib == 1024**10
    assert humanize.parse_size("1.5 QiB") == 1536 * (1024**9)
    huge = "123456789012345678901234567890"
    assert humanize.parse_size(f"{huge} B") == int(huge)


def test_r5_half_to_even_rounding() -> None:
    assert humanize.parse_size("2.5 B") == 2
    assert humanize.parse_size("3.5 B") == 4
    assert humanize.parse_size("-2.5 B") == -2
    assert humanize.parse_size("-3.5 B") == -4
    assert humanize.parse_size("0.5") == 0
    assert humanize.parse_size("1.5") == 2
    assert humanize.parse_size("1.49 B") == 1
    assert humanize.parse_size("1.51 B") == 2


@pytest.mark.parametrize("bad_input", [None, 123, 1.5, b"1 kB", ["1 kB"]])
def test_r6_non_str_raises_type_error(bad_input: object) -> None:
    with pytest.raises(TypeError, match=r"^text must be a str$"):
        humanize.parse_size(bad_input)  # type: ignore[arg-type]


@pytest.mark.parametrize("empty_input", ["", "   ", "\t\n"])
def test_r6_empty_and_whitespace_raises_value_error(empty_input: str) -> None:
    with pytest.raises(ValueError, match=r"^size string cannot be empty$"):
        humanize.parse_size(empty_input)


@pytest.mark.parametrize(
    "malformed",
    [
        "1.2.3 kB",
        "1e3 kB",
        "1e3",
        "1_000 B",
        "kB",
        "--1 kB",
        "+ 1 kB",
        ".",
        "10 B B",
    ],
)
def test_r6_malformed_numbers_raise_value_error(malformed: str) -> None:
    with pytest.raises(ValueError, match=r"^invalid size string$"):
        humanize.parse_size(malformed)


@pytest.mark.parametrize(
    "non_finite",
    ["nan", "NaN", "NaN kB", "inf", "-inf", "+inf", "infinity", "-Infinity MB"],
)
def test_r6_non_finite_raises_value_error(non_finite: str) -> None:
    with pytest.raises(ValueError, match=r"^invalid size string$"):
        humanize.parse_size(non_finite)


@pytest.mark.parametrize("unknown", ["10 XB", "10 KBps", "10 foo", "10 Ki", "10 Bps"])
def test_r6_unknown_unit_raises_value_error(unknown: str) -> None:
    with pytest.raises(ValueError, match=r"^unknown size unit$"):
        humanize.parse_size(unknown)
