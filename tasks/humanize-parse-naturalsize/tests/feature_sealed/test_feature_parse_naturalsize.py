from __future__ import annotations
import _taskmint_obs as _tm
import pytest
import humanize
from humanize import filesize

def test_c001() -> None:
    assert humanize.parse_size is filesize.parse_size
    _tm.obs(0, (humanize.__all__, humanize.parse_size('1.5 kB'), humanize.parse_size('250kB'), humanize.parse_size('  +1.5  kB  '), humanize.parse_size('-2 KiB'), humanize.parse_size('\t0 Bytes\n')))
    _tm.obs(1, ())

def test_c002() -> None:
    _tm.obs(2, (humanize.parse_size('.5 kB'), humanize.parse_size('5. kB'), humanize.parse_size('512'), humanize.parse_size('-10'), humanize.parse_size('0'), humanize.parse_size('512', binary=True), humanize.parse_size('512', binary=False)))
    _tm.obs(3, ())

@pytest.mark.parametrize('text', ['1 B', '1 b', '1 Byte', '1 byte', '1 Bytes', '1 BYTES'])
@pytest.mark.parametrize('binary', [None, True, False])
def test_c003(text: str, binary: bool | None) -> None:
    _tm.obs(4, (humanize.parse_size(text, binary=binary),))
    _tm.obs(5, ())

@pytest.mark.parametrize('unit, exp', [('kB', 1), ('KB', 1), ('kb', 1), ('MB', 2), ('mb', 2), ('GB', 3), ('TB', 4), ('PB', 5), ('EB', 6), ('ZB', 7), ('YB', 8), ('RB', 9), ('QB', 10), ('qb', 10)])
def test_c004(unit: str, exp: int) -> None:
    _tm.obs(6, (humanize.parse_size(f'1 {unit}'),))
    _tm.obs(7, ())

@pytest.mark.parametrize('unit, exp', [('KiB', 1), ('kib', 1), ('KIB', 1), ('MiB', 2), ('mib', 2), ('GiB', 3), ('TiB', 4), ('PiB', 5), ('EiB', 6), ('ZiB', 7), ('YiB', 8), ('RiB', 9), ('QiB', 10), ('qib', 10)])
def test_c005(unit: str, exp: int) -> None:
    _tm.obs(8, (humanize.parse_size(f'1 {unit}'),))
    _tm.obs(9, ())

def test_c006() -> None:
    _tm.obs(10, (humanize.parse_size('2 KiB', binary=None), humanize.parse_size('2 KiB', binary=True), humanize.parse_size('2 kB', binary=None), humanize.parse_size('2 kB', binary=False)))
    _tm.obs(11, ())

def test_c007() -> None:
    with _tm.raises(12):
        humanize.parse_size('1 KiB', binary=False)
    with _tm.raises(13):
        humanize.parse_size('2 mib', binary=False)
    with _tm.raises(14):
        humanize.parse_size('1 kB', binary=True)
    with _tm.raises(15):
        humanize.parse_size('2 MB', binary=True)
    _tm.obs(16, ())

@pytest.mark.parametrize('unit, exp', list(zip('KMGTPEZYRQ', range(1, 11))) + [('k', 1), ('m', 2), ('q', 10)])
def test_c008(unit: str, exp: int) -> None:
    _tm.obs(17, (humanize.parse_size(f'2{unit}'), humanize.parse_size(f'2{unit}', binary=False)))
    _tm.obs(18, ())

@pytest.mark.parametrize('unit, exp', list(zip('KMGTPEZYRQ', range(1, 11))) + [('k', 1), ('m', 2), ('q', 10)])
def test_c009(unit: str, exp: int) -> None:
    _tm.obs(19, (humanize.parse_size(f'2{unit}', binary=True),))
    _tm.obs(20, ())

def test_c010() -> None:
    qb = humanize.parse_size('1 QB')
    qib = humanize.parse_size('1 QiB')
    assert type(qb) is int
    assert type(qib) is int
    _tm.obs(21, (qb, qib, humanize.parse_size('1.5 QiB'), humanize.parse_size(f"{'123456789012345678901234567890'} B")))
    _tm.obs(22, ())

def test_c011() -> None:
    _tm.obs(23, (humanize.parse_size('2.5 B'), humanize.parse_size('3.5 B'), humanize.parse_size('-2.5 B'), humanize.parse_size('-3.5 B'), humanize.parse_size('0.5'), humanize.parse_size('1.5'), humanize.parse_size('1.49 B'), humanize.parse_size('1.51 B')))
    _tm.obs(24, ())

@pytest.mark.parametrize('bad_input', [None, 123, 1.5, b'1 kB', ['1 kB']])
def test_c012(bad_input: object) -> None:
    with _tm.raises(25):
        humanize.parse_size(bad_input)
    _tm.obs(26, ())

@pytest.mark.parametrize('empty_input', ['', '   ', '\t\n'])
def test_c013(empty_input: str) -> None:
    with _tm.raises(27):
        humanize.parse_size(empty_input)
    _tm.obs(28, ())

@pytest.mark.parametrize('malformed', ['1.2.3 kB', '1e3 kB', '1e3', '1_000 B', 'kB', '--1 kB', '+ 1 kB', '.', '10 B B'])
def test_c014(malformed: str) -> None:
    with _tm.raises(29):
        humanize.parse_size(malformed)
    _tm.obs(30, ())

@pytest.mark.parametrize('non_finite', ['nan', 'NaN', 'NaN kB', 'inf', '-inf', '+inf', 'infinity', '-Infinity MB'])
def test_c015(non_finite: str) -> None:
    with _tm.raises(31):
        humanize.parse_size(non_finite)
    _tm.obs(32, ())

@pytest.mark.parametrize('unknown', ['10 XB', '10 KBps', '10 foo', '10 Ki', '10 Bps'])
def test_c016(unknown: str) -> None:
    with _tm.raises(33):
        humanize.parse_size(unknown)
    _tm.obs(34, ())
