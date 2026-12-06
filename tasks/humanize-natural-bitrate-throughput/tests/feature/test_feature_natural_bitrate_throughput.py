from __future__ import annotations

import pytest

import humanize
from humanize import filesize


def test_r1_public_export_and_si_byte_rates() -> None:
    assert humanize.naturalrate is filesize.naturalrate
    assert "naturalrate" in humanize.__all__
    assert humanize.naturalrate(1500) == "1.5 kB/s"
    assert humanize.naturalrate("1500") == "1.5 kB/s"
    assert humanize.naturalrate(1_000_000) == "1.0 MB/s"
    assert humanize.naturalrate(1000**3) == "1.0 GB/s"
    assert humanize.naturalrate(1000**10) == "1.0 QB/s"
    assert humanize.naturalrate(1000**11) == "1000.0 QB/s"


@pytest.mark.parametrize(
    "exp, suffix",
    list(enumerate(("kB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB", "RB", "QB"), start=1)),
)
def test_r1_all_si_byte_suffixes(exp: int, suffix: str) -> None:
    assert humanize.naturalrate(1000**exp) == f"1.0 {suffix}/s"


@pytest.mark.parametrize(
    "exp, suffix",
    list(
        enumerate(
            ("KiB", "MiB", "GiB", "TiB", "PiB", "EiB", "ZiB", "YiB", "RiB", "QiB"),
            start=1,
        )
    ),
)
def test_r1_all_iec_binary_byte_suffixes(exp: int, suffix: str) -> None:
    assert humanize.naturalrate(1024**exp, binary=True) == f"1.0 {suffix}/s"


def test_r1_iec_binary_byte_rates_and_rounding_step_up() -> None:
    assert humanize.naturalrate(1536, binary=True) == "1.5 KiB/s"
    assert humanize.naturalrate(1024**2, binary=True) == "1.0 MiB/s"
    assert humanize.naturalrate(1024**10, binary=True) == "1.0 QiB/s"
    assert humanize.naturalrate(999_999) == "1.0 MB/s"
    assert humanize.naturalrate(1024 * 1024 - 1, binary=True) == "1.0 MiB/s"


@pytest.mark.parametrize(
    "exp, suffix",
    list(enumerate(("kb", "Mb", "Gb", "Tb", "Pb", "Eb", "Zb", "Yb", "Rb", "Qb"), start=1)),
)
def test_r2_all_si_bit_suffixes(exp: int, suffix: str) -> None:
    assert humanize.naturalrate((1000**exp) / 8, bits=True) == f"1.0 {suffix}/s"


@pytest.mark.parametrize(
    "exp, suffix",
    list(
        enumerate(
            ("Kib", "Mib", "Gib", "Tib", "Pib", "Eib", "Zib", "Yib", "Rib", "Qib"),
            start=1,
        )
    ),
)
def test_r2_all_iec_binary_bit_suffixes(exp: int, suffix: str) -> None:
    assert (
        humanize.naturalrate((1024**exp) / 8, bits=True, binary=True)
        == f"1.0 {suffix}/s"
    )


def test_r2_sub_unit_bit_rates() -> None:
    assert humanize.naturalrate(10, bits=True) == "80 b/s"
    assert humanize.naturalrate(124, bits=True) == "992 b/s"
    assert humanize.naturalrate(127, bits=True, binary=True) == "1016 b/s"


def test_r3_time_interval_scaling() -> None:
    assert humanize.naturalrate(100, per="s") == "100 B/s"
    assert humanize.naturalrate(1, per="min") == "60 B/min"
    assert humanize.naturalrate(100, per="min") == "6.0 kB/min"
    assert humanize.naturalrate(1, per="h", format="%.3f") == "3.600 kB/h"
    assert humanize.naturalrate(1000, per="h") == "3.6 MB/h"
    assert humanize.naturalrate(10, bits=True, per="min") == "4.8 kb/min"
    assert humanize.naturalrate(1024, binary=True, per="h") == "3.5 MiB/h"


@pytest.mark.parametrize("bad_per", ["ms", "d", "hour", "sec", "", 60, None])
def test_r3_invalid_per_raises_value_error(bad_per: object) -> None:
    with pytest.raises(ValueError, match=r"^per must be one of 's', 'min', 'h'$"):
        humanize.naturalrate(100, per=bad_per)  # type: ignore[arg-type]


@pytest.mark.parametrize("zero_val", [0, 0.0, -0.0, "0", "-0.0"])
def test_r4_zero_rates_normalized(zero_val: float | str) -> None:
    assert humanize.naturalrate(zero_val) == "0 B/s"
    assert humanize.naturalrate(zero_val, bits=True, per="h") == "0 b/h"
    assert humanize.naturalrate(zero_val, binary=True, per="min") == "0 B/min"


def test_r4_negative_rates() -> None:
    assert humanize.naturalrate(-1500) == "-1.5 kB/s"
    assert humanize.naturalrate(-512) == "-512 B/s"
    assert humanize.naturalrate(-125, bits=True) == "-1.0 kb/s"
    assert humanize.naturalrate(-100, per="min") == "-6.0 kB/min"


def test_r5_sub_unit_integer_formatting() -> None:
    assert humanize.naturalrate(512) == "512 B/s"
    assert humanize.naturalrate(1) == "1 B/s"
    assert humanize.naturalrate(999.9, format="%.3f") == "999 B/s"
    assert humanize.naturalrate(1023, binary=True, format="%.2f") == "1023 B/s"


def test_r5_scaled_custom_format() -> None:
    assert humanize.naturalrate(1500, format="%.2f") == "1.50 kB/s"
    assert humanize.naturalrate(1024, binary=True, format="%.3f") == "1.000 KiB/s"
    assert humanize.naturalrate(125, bits=True, format="%.0f") == "1 kb/s"


@pytest.mark.parametrize("bad_value", [True, False, None, [100], {"rate": 1}])
def test_r6_invalid_value_type_raises_type_error(bad_value: object) -> None:
    with pytest.raises(TypeError):
        humanize.naturalrate(bad_value)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_str", ["abc", "", "1.5 kB/s"])
def test_r6_non_numeric_str_raises_value_error(bad_str: str) -> None:
    with pytest.raises(ValueError):
        humanize.naturalrate(bad_str)


@pytest.mark.parametrize(
    "non_finite",
    [float("nan"), float("inf"), float("-inf"), "nan", "inf", "-inf"],
)
def test_r6_non_finite_value_raises_value_error(non_finite: float | str) -> None:
    with pytest.raises(ValueError, match=r"^value must be finite$"):
        humanize.naturalrate(non_finite)


def test_r6_overflow_on_scaling_raises_value_error() -> None:
    with pytest.raises(ValueError, match=r"^value must be finite$"):
        humanize.naturalrate(1e308, bits=True, per="h")
