from __future__ import annotations
import _taskmint_obs as _tm
import gettext
from decimal import Decimal
import pytest
import humanize
from humanize import number

def _activate_locale(monkeypatch: pytest.MonkeyPatch, locale: str) -> None:
    monkeypatch.setitem(humanize.i18n._TRANSLATIONS, locale, gettext.NullTranslations())
    humanize.i18n.activate(locale)

def test_c001() -> None:
    assert humanize.percentage is number.percentage
    with _tm.raises(0):
        _tm.obs(1, (humanize.__all__, humanize.percentage(0.1234), humanize.percentage(0.5), humanize.percentage(1), humanize.percentage(12.345)))
    _tm.obs(2, ())

def test_c002() -> None:
    with _tm.raises(3):
        _tm.obs(4, (humanize.percentage(12.34, from_ratio=False), humanize.percentage(100, from_ratio=False), humanize.percentage(Decimal('12.345'), from_ratio=False, precision=2), humanize.percentage(0.1234, precision=0), humanize.percentage(0.125, precision=0)))
    _tm.obs(5, ())

def test_c003() -> None:
    with _tm.raises(6):
        _tm.obs(7, (humanize.percentage(0.1235), humanize.percentage(0.1245), humanize.percentage(Decimal('0.1255'), precision=1), humanize.percentage(-0.1245), humanize.percentage(0.0005), humanize.percentage(0.0004)))
    _tm.obs(8, ())

def test_c004(monkeypatch: pytest.MonkeyPatch) -> None:
    try:
        _activate_locale(monkeypatch, 'fr_FR')
        with _tm.raises(9):
            _tm.obs(10, (humanize.percentage(0.1234), humanize.percentage(12.34, from_ratio=False, precision=2), humanize.percentage(0.1234, precision=0)))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(11, ())

def test_c005() -> None:
    with _tm.raises(12):
        _tm.obs(13, (humanize.percentage(0), humanize.percentage(0.0), humanize.percentage(-0.0), humanize.percentage(Decimal('0')), humanize.percentage(Decimal('-0')), humanize.percentage(0, precision=0), humanize.percentage(-0.0, strip_zeros=True), humanize.percentage(-0.0, precision=2)))
    _tm.obs(14, ())

def test_c006(monkeypatch: pytest.MonkeyPatch) -> None:
    with _tm.raises(15):
        _tm.obs(16, (humanize.percentage(-0.0001), humanize.percentage(0.0001), humanize.percentage(Decimal('-0.0004')), humanize.percentage(-0.0001, precision=0)))
    try:
        _activate_locale(monkeypatch, 'fr_FR')
        with _tm.raises(17):
            _tm.obs(18, (humanize.percentage(-0.0), humanize.percentage(-0.0, strip_zeros=True)))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(19, ())

def test_c007() -> None:
    with _tm.raises(20):
        _tm.obs(21, (humanize.percentage(1.0, strip_zeros=True), humanize.percentage(0.5, strip_zeros=True), humanize.percentage(0.125, precision=2, strip_zeros=True), humanize.percentage(Decimal('0.1200'), precision=3, strip_zeros=True), humanize.percentage(-0.5, strip_zeros=True), humanize.percentage(0.123, precision=2, strip_zeros=True)))
    _tm.obs(22, ())

def test_c008() -> None:
    with _tm.raises(23):
        _tm.obs(24, (humanize.percentage(1.0, precision=1, strip_zeros=False), humanize.percentage(1.0, precision=3, strip_zeros=False), humanize.percentage(0.125, precision=2, strip_zeros=False)))
    _tm.obs(25, ())

def test_c009() -> None:
    with _tm.raises(26):
        _tm.obs(27, (humanize.percentage(0.0004, clamp_extremes=True), humanize.percentage(0.0008, clamp_extremes=True), humanize.percentage(0.001, clamp_extremes=True), humanize.percentage(4e-05, precision=2, clamp_extremes=True), humanize.percentage(0.004, precision=0, clamp_extremes=True), humanize.percentage(0.009, precision=0, clamp_extremes=True), humanize.percentage(0.01, precision=0, clamp_extremes=True)))
    _tm.obs(28, ())

def test_c010() -> None:
    with _tm.raises(29):
        _tm.obs(30, (humanize.percentage(0.9996, clamp_extremes=True), humanize.percentage(0.9995, clamp_extremes=True), humanize.percentage(0.9994, clamp_extremes=True), humanize.percentage(0.99996, precision=2, clamp_extremes=True), humanize.percentage(0.996, precision=0, clamp_extremes=True), humanize.percentage(0.994, precision=0, clamp_extremes=True)))
    _tm.obs(31, ())

def test_c011(monkeypatch: pytest.MonkeyPatch) -> None:
    with _tm.raises(32):
        _tm.obs(33, (humanize.percentage(0, clamp_extremes=True), humanize.percentage(1.0, clamp_extremes=True), humanize.percentage(100, from_ratio=False, clamp_extremes=True), humanize.percentage(1.05, clamp_extremes=True), humanize.percentage(-0.0004, clamp_extremes=True), humanize.percentage(-0.05, clamp_extremes=True)))
    try:
        _activate_locale(monkeypatch, 'fr_FR')
        with _tm.raises(34):
            _tm.obs(35, (humanize.percentage(0.0004, clamp_extremes=True), humanize.percentage(0.9996, clamp_extremes=True)))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(36, ())

def test_c012() -> None:
    with _tm.raises(37):
        _tm.obs(38, (humanize.percentage(0.05, signed=True), humanize.percentage(1.0, strip_zeros=True, signed=True), humanize.percentage(-0.05, signed=True), humanize.percentage(0, signed=True), humanize.percentage(-0.0, signed=True), humanize.percentage(0.0001, signed=True), humanize.percentage(-0.0001, signed=True)))
    _tm.obs(39, ())

def test_c013() -> None:
    with _tm.raises(40):
        _tm.obs(41, (humanize.percentage(0.0004, clamp_extremes=True, signed=True), humanize.percentage(0.9996, clamp_extremes=True, signed=True), humanize.percentage(1.0, clamp_extremes=True, signed=True), humanize.percentage(0.5, clamp_extremes=True, signed=True), humanize.percentage(0, clamp_extremes=True, signed=True)))
    _tm.obs(42, ())

@pytest.mark.parametrize('bad_value', [True, False, None, '0.5', [0.5]])
def test_c014(bad_value: object) -> None:
    with _tm.raises(43):
        _tm.obs(44, (humanize.percentage(bad_value),))
    _tm.obs(45, ())

@pytest.mark.parametrize('non_finite', [float('nan'), float('inf'), float('-inf'), Decimal('NaN'), Decimal('Infinity'), Decimal('-Infinity')])
def test_c015(non_finite: float | Decimal) -> None:
    with _tm.raises(46):
        _tm.obs(47, (humanize.percentage(non_finite),))
    _tm.obs(48, ())

@pytest.mark.parametrize('bad_precision', [-1, -10, True, False, 1.5, '1', None])
def test_c016(bad_precision: object) -> None:
    with _tm.raises(49):
        _tm.obs(50, (humanize.percentage(0.5, precision=bad_precision),))
    _tm.obs(51, ())
