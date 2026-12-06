from __future__ import annotations
import _taskmint_obs as _tm
import pytest
import humanize
from humanize import filesize

def test_c001() -> None:
    assert humanize.naturalrate is filesize.naturalrate
    _tm.obs(0, (humanize.__all__, humanize.naturalrate(1500), humanize.naturalrate('1500'), humanize.naturalrate(1000000), humanize.naturalrate(1000 ** 3), humanize.naturalrate(1000 ** 10), humanize.naturalrate(1000 ** 11)))
    _tm.obs(1, ())

@pytest.mark.parametrize('exp, suffix', list(enumerate(('kB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB', 'RB', 'QB'), start=1)))
def test_c002(exp: int, suffix: str) -> None:
    _tm.obs(2, (humanize.naturalrate(1000 ** exp),))
    _tm.obs(3, ())

@pytest.mark.parametrize('exp, suffix', list(enumerate(('KiB', 'MiB', 'GiB', 'TiB', 'PiB', 'EiB', 'ZiB', 'YiB', 'RiB', 'QiB'), start=1)))
def test_c003(exp: int, suffix: str) -> None:
    _tm.obs(4, (humanize.naturalrate(1024 ** exp, binary=True),))
    _tm.obs(5, ())

def test_c004() -> None:
    _tm.obs(6, (humanize.naturalrate(1536, binary=True), humanize.naturalrate(1024 ** 2, binary=True), humanize.naturalrate(1024 ** 10, binary=True), humanize.naturalrate(999999), humanize.naturalrate(1024 * 1024 - 1, binary=True)))
    _tm.obs(7, ())

@pytest.mark.parametrize('exp, suffix', list(enumerate(('kb', 'Mb', 'Gb', 'Tb', 'Pb', 'Eb', 'Zb', 'Yb', 'Rb', 'Qb'), start=1)))
def test_c005(exp: int, suffix: str) -> None:
    _tm.obs(8, (humanize.naturalrate(1000 ** exp / 8, bits=True),))
    _tm.obs(9, ())

@pytest.mark.parametrize('exp, suffix', list(enumerate(('Kib', 'Mib', 'Gib', 'Tib', 'Pib', 'Eib', 'Zib', 'Yib', 'Rib', 'Qib'), start=1)))
def test_c006(exp: int, suffix: str) -> None:
    _tm.obs(10, (humanize.naturalrate(1024 ** exp / 8, bits=True, binary=True),))
    _tm.obs(11, ())

def test_c007() -> None:
    _tm.obs(12, (humanize.naturalrate(10, bits=True), humanize.naturalrate(124, bits=True), humanize.naturalrate(127, bits=True, binary=True)))
    _tm.obs(13, ())

def test_c008() -> None:
    _tm.obs(14, (humanize.naturalrate(100, per='s'), humanize.naturalrate(1, per='min'), humanize.naturalrate(100, per='min'), humanize.naturalrate(1, per='h', format='%.3f'), humanize.naturalrate(1000, per='h'), humanize.naturalrate(10, bits=True, per='min'), humanize.naturalrate(1024, binary=True, per='h')))
    _tm.obs(15, ())

@pytest.mark.parametrize('bad_per', ['ms', 'd', 'hour', 'sec', '', 60, None])
def test_c009(bad_per: object) -> None:
    with _tm.raises(16):
        humanize.naturalrate(100, per=bad_per)
    _tm.obs(17, ())

@pytest.mark.parametrize('zero_val', [0, 0.0, -0.0, '0', '-0.0'])
def test_c010(zero_val: float | str) -> None:
    _tm.obs(18, (humanize.naturalrate(zero_val), humanize.naturalrate(zero_val, bits=True, per='h'), humanize.naturalrate(zero_val, binary=True, per='min')))
    _tm.obs(19, ())

def test_c011() -> None:
    _tm.obs(20, (humanize.naturalrate(-1500), humanize.naturalrate(-512), humanize.naturalrate(-125, bits=True), humanize.naturalrate(-100, per='min')))
    _tm.obs(21, ())

def test_c012() -> None:
    _tm.obs(22, (humanize.naturalrate(512), humanize.naturalrate(1), humanize.naturalrate(999.9, format='%.3f'), humanize.naturalrate(1023, binary=True, format='%.2f')))
    _tm.obs(23, ())

def test_c013() -> None:
    _tm.obs(24, (humanize.naturalrate(1500, format='%.2f'), humanize.naturalrate(1024, binary=True, format='%.3f'), humanize.naturalrate(125, bits=True, format='%.0f')))
    _tm.obs(25, ())

@pytest.mark.parametrize('bad_value', [True, False, None, [100], {'rate': 1}])
def test_c014(bad_value: object) -> None:
    with _tm.raises(26):
        humanize.naturalrate(bad_value)
    _tm.obs(27, ())

@pytest.mark.parametrize('bad_str', ['abc', '', '1.5 kB/s'])
def test_c015(bad_str: str) -> None:
    with _tm.raises(28):
        humanize.naturalrate(bad_str)
    _tm.obs(29, ())

@pytest.mark.parametrize('non_finite', [float('nan'), float('inf'), float('-inf'), 'nan', 'inf', '-inf'])
def test_c016(non_finite: float | str) -> None:
    with _tm.raises(30):
        humanize.naturalrate(non_finite)
    _tm.obs(31, ())

def test_c017() -> None:
    with _tm.raises(32):
        humanize.naturalrate(1e+308, bits=True, per='h')
    _tm.obs(33, ())
