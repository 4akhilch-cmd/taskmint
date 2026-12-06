from __future__ import annotations
import _taskmint_obs as _tm
import pytest
import humanize
from humanize import filesize

def test_c001() -> None:
    assert humanize.parse_size is filesize.parse_size
    with _tm.raises(0):
        _tm.obs(1, (humanize.__all__, humanize.parse_size('1.5 kB'), humanize.parse_size('250kB'), humanize.parse_size('  +1.5  kB  '), humanize.parse_size('-2 KiB'), humanize.parse_size('\t0 Bytes\n')))
    _tm.obs(2, ())

def test_c002() -> None:
    with _tm.raises(3):
        _tm.obs(4, (humanize.parse_size('.5 kB'), humanize.parse_size('5. kB'), humanize.parse_size('512'), humanize.parse_size('-10'), humanize.parse_size('0'), humanize.parse_size('512', binary=True), humanize.parse_size('512', binary=False)))
    _tm.obs(5, ())

@pytest.mark.parametrize('text', ['1 B', '1 b', '1 Byte', '1 byte', '1 Bytes', '1 BYTES'])
@pytest.mark.parametrize('binary', [None, True, False])
def test_c003(text: str, binary: bool | None) -> None:
    with _tm.raises(6):
        _tm.obs(7, (humanize.parse_size(text, binary=binary),))
    _tm.obs(8, ())

@pytest.mark.parametrize('unit', ['kB', 'KB', 'kb', 'MB', 'mb', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB', 'RB', 'QB', 'qb'], ids=['k0', 'k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'k7', 'k8', 'k9', 'k10', 'k11', 'k12', 'k13'])
def test_c004(unit: str) -> None:
    with _tm.raises(9):
        _tm.obs(10, (humanize.parse_size(f'1 {unit}'),))
    _tm.obs(11, ())

@pytest.mark.parametrize('unit', ['KiB', 'kib', 'KIB', 'MiB', 'mib', 'GiB', 'TiB', 'PiB', 'EiB', 'ZiB', 'YiB', 'RiB', 'QiB', 'qib'], ids=['k0', 'k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'k7', 'k8', 'k9', 'k10', 'k11', 'k12', 'k13'])
def test_c005(unit: str) -> None:
    with _tm.raises(12):
        _tm.obs(13, (humanize.parse_size(f'1 {unit}'),))
    _tm.obs(14, ())

def test_c006() -> None:
    with _tm.raises(15):
        _tm.obs(16, (humanize.parse_size('2 KiB', binary=None), humanize.parse_size('2 KiB', binary=True), humanize.parse_size('2 kB', binary=None), humanize.parse_size('2 kB', binary=False)))
    _tm.obs(17, ())

def test_c007() -> None:
    with _tm.raises(18):
        _tm.obs(19, (humanize.parse_size('1 KiB', binary=False),))
    with _tm.raises(20):
        _tm.obs(21, (humanize.parse_size('2 mib', binary=False),))
    with _tm.raises(22):
        _tm.obs(23, (humanize.parse_size('1 kB', binary=True),))
    with _tm.raises(24):
        _tm.obs(25, (humanize.parse_size('2 MB', binary=True),))
    _tm.obs(26, ())

@pytest.mark.parametrize('unit', ['K', 'M', 'G', 'T', 'P', 'E', 'Z', 'Y', 'R', 'Q', 'k', 'm', 'q'], ids=['k0', 'k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'k7', 'k8', 'k9', 'k10', 'k11', 'k12'])
def test_c008(unit: str) -> None:
    with _tm.raises(27):
        _tm.obs(28, (humanize.parse_size(f'2{unit}'), humanize.parse_size(f'2{unit}', binary=False)))
    _tm.obs(29, ())

@pytest.mark.parametrize('unit', ['K', 'M', 'G', 'T', 'P', 'E', 'Z', 'Y', 'R', 'Q', 'k', 'm', 'q'], ids=['k0', 'k1', 'k2', 'k3', 'k4', 'k5', 'k6', 'k7', 'k8', 'k9', 'k10', 'k11', 'k12'])
def test_c009(unit: str) -> None:
    with _tm.raises(30):
        _tm.obs(31, (humanize.parse_size(f'2{unit}', binary=True),))
    _tm.obs(32, ())

def test_c010() -> None:
    qb = humanize.parse_size('1 QB')
    qib = humanize.parse_size('1 QiB')
    assert type(qb) is int
    assert type(qib) is int
    with _tm.raises(33):
        _tm.obs(34, (qb, qib, humanize.parse_size('1.5 QiB'), humanize.parse_size(f"{'123456789012345678901234567890'} B")))
    _tm.obs(35, ())

def test_c011() -> None:
    with _tm.raises(36):
        _tm.obs(37, (humanize.parse_size('2.5 B'), humanize.parse_size('3.5 B'), humanize.parse_size('-2.5 B'), humanize.parse_size('-3.5 B'), humanize.parse_size('0.5'), humanize.parse_size('1.5'), humanize.parse_size('1.49 B'), humanize.parse_size('1.51 B')))
    _tm.obs(38, ())

@pytest.mark.parametrize('bad_input', [None, 123, 1.5, b'1 kB', ['1 kB']])
def test_c012(bad_input: object) -> None:
    with _tm.raises(39):
        _tm.obs(40, (humanize.parse_size(bad_input),))
    _tm.obs(41, ())

@pytest.mark.parametrize('empty_input', ['', '   ', '\t\n'])
def test_c013(empty_input: str) -> None:
    with _tm.raises(42):
        _tm.obs(43, (humanize.parse_size(empty_input),))
    _tm.obs(44, ())

@pytest.mark.parametrize('malformed', ['1.2.3 kB', '1e3 kB', '1e3', '1_000 B', 'kB', '--1 kB', '+ 1 kB', '.', '10 B B'])
def test_c014(malformed: str) -> None:
    with _tm.raises(45):
        _tm.obs(46, (humanize.parse_size(malformed),))
    _tm.obs(47, ())

@pytest.mark.parametrize('non_finite', ['nan', 'NaN', 'NaN kB', 'inf', '-inf', '+inf', 'infinity', '-Infinity MB'])
def test_c015(non_finite: str) -> None:
    with _tm.raises(48):
        _tm.obs(49, (humanize.parse_size(non_finite),))
    _tm.obs(50, ())

@pytest.mark.parametrize('unknown', ['10 XB', '10 KBps', '10 foo', '10 Ki', '10 Bps'])
def test_c016(unknown: str) -> None:
    with _tm.raises(51):
        _tm.obs(52, (humanize.parse_size(unknown),))
    _tm.obs(53, ())
