import _taskmint_obs as _tm
import humanize
import pytest

def test_c001():
    cases = [(0, '%.1f', '0'), (100, '%.1f', '100'), (12400, '%.1f', '12.4 thousand'), (1000000, '%.1f', '1.0 million'), (-2300000, '%.1f', '-2.3 million'), (999950, '%.1f', '1.0 million'), (10 ** 24 - 1, '%.1f', '1.0 septillion'), (10 ** 100, '%.1f', '1.0 googol'), ('1234000', '%0.3f', '1.234 million'), (float('inf'), '%.1f', '+Inf'), (float('-inf'), '%.1f', '-Inf'), (float('nan'), '%.1f', 'NaN'), (None, '%.1f', 'None'), ('invalid', '%.1f', 'invalid')]
    for value, fmt, expected in cases:
        assert humanize.intword(value, fmt, compact=False, strip_zeros=False) == expected
        assert humanize.intword(value, fmt, compact=False, strip_zeros=False) == humanize.intword(value, fmt)
    _tm.obs(0, ())

def test_c002():
    assert humanize.intword is humanize.number.intword
    _tm.obs(1, (humanize.intword(1500, compact=True, strip_zeros=False),))
    with _tm.raises(2):
        humanize.intword(1500, '%.1f', True)
    with _tm.raises(3):
        humanize.intword(1500, '%.1f', False, True)
    _tm.obs(4, ())

def test_c003():
    expected_suffixes = [(3, 'K'), (6, 'M'), (9, 'B'), (12, 'T'), (15, 'Qa'), (18, 'Qi'), (21, 'Sx'), (24, 'Sp'), (27, 'Oc'), (30, 'No'), (33, 'Dc')]
    for exp, suffix in expected_suffixes:
        _tm.obs(5, (humanize.intword(10 ** exp, compact=True), suffix, humanize.intword(25 * 10 ** (exp - 1), compact=True)))
    _tm.obs(6, (humanize.intword(1500, compact=True), humanize.intword('1500', compact=True), humanize.intword(1500, '%.2f', compact=True), humanize.intword(12345678, '%.3f', compact=True)))
    _tm.obs(7, ())

def test_c004():
    _tm.obs(8, (humanize.intword(0, compact=True), humanize.intword(1, compact=True), humanize.intword(42, compact=True), humanize.intword(999, compact=True), humanize.intword(999.9, compact=True), humanize.intword('500', compact=True), humanize.intword(-1, compact=True), humanize.intword(-500, compact=True), humanize.intword(-999, compact=True)))
    res = humanize.intword(1000, compact=True)
    _tm.obs(9, (res,))
    _tm.obs(10, ())

def test_c005(monkeypatch):
    monkeypatch.setattr(humanize.i18n, 'decimal_separator', lambda: ',')
    monkeypatch.setattr(humanize.number, 'decimal_separator', lambda: ',')
    _tm.obs(11, (humanize.intword(1500000, compact=True), humanize.intword(-2300, compact=True), humanize.intword(1250, '%.2f', compact=True)))
    _tm.obs(12, ())

def test_c006():
    _tm.obs(13, (humanize.intword(-1000, compact=True), humanize.intword(-1500, compact=True), humanize.intword(-2300000, compact=True), humanize.intword(-10 ** 9, compact=True), humanize.intword(-10 ** 33, compact=True), humanize.intword('-4500', compact=True)))
    _tm.obs(14, ())

def test_c007():
    for val in (0, 0.0, -0.0, '0'):
        _tm.obs(15, (humanize.intword(val, compact=True), humanize.intword(val, compact=True, strip_zeros=True)))
    _tm.obs(16, ())

def test_c008():
    _tm.obs(17, (humanize.intword(999950, compact=True), humanize.intword(999950, compact=True, strip_zeros=True), humanize.intword(-999950, compact=True), humanize.intword(-999950, compact=True, strip_zeros=True), humanize.intword(999950000, compact=True), humanize.intword(999995, '%.2f', compact=True), humanize.intword(999995, '%.2f', compact=True, strip_zeros=True), humanize.intword(10 ** 24 - 1, compact=True), humanize.intword(10 ** 33 - 1, compact=True)))
    _tm.obs(18, ())

def test_c009():
    _tm.obs(19, (humanize.intword(999949, compact=True), humanize.intword(10 ** 36 - 1, compact=True), humanize.intword(10 ** 36 - 1, compact=True, strip_zeros=True)))
    _tm.obs(20, ())

def test_c010():
    _tm.obs(21, (humanize.intword(2000000, strip_zeros=True), humanize.intword(1000000, strip_zeros=True), humanize.intword(1500000, '%.2f', strip_zeros=True), humanize.intword(1500, '%.2f', compact=True, strip_zeros=True), humanize.intword(2000, '%.3f', compact=True, strip_zeros=True), humanize.intword(1250, '%.3f', compact=True, strip_zeros=True), humanize.intword(-2000000, compact=True, strip_zeros=True)))
    _tm.obs(22, ())

def test_c011():
    _tm.obs(23, (humanize.intword(10000, '%.0f', compact=True, strip_zeros=True), humanize.intword(10000, '%.1f', compact=True, strip_zeros=True), humanize.intword(100000, '%.2f', compact=True, strip_zeros=True), humanize.intword(10000000, '%.0f', strip_zeros=True), humanize.intword(100000000, '%.1f', strip_zeros=True), humanize.intword(10 ** 36, compact=True, strip_zeros=True)))
    _tm.obs(24, ())

def test_c012(monkeypatch):
    monkeypatch.setattr(humanize.i18n, 'decimal_separator', lambda: ',')
    monkeypatch.setattr(humanize.number, 'decimal_separator', lambda: ',')
    _tm.obs(25, (humanize.intword(2000000, compact=True, strip_zeros=True), humanize.intword(1500000, '%.2f', compact=True, strip_zeros=True), humanize.intword(10000, '%.1f', compact=True, strip_zeros=True), humanize.intword(2000000, strip_zeros=True), humanize.intword(1500000, '%.2f', strip_zeros=True)))
    _tm.obs(26, ())

def test_c013():
    _tm.obs(27, (humanize.intword(10 ** 36, compact=True), humanize.intword(10 ** 36, compact=True, strip_zeros=True), humanize.intword(-10 ** 36, compact=True), humanize.intword(5 * 10 ** 39, compact=True), humanize.intword(5 * 10 ** 39, compact=True, strip_zeros=True)))
    _tm.obs(28, ())

def test_c014():
    res = humanize.intword(10 ** 100, compact=True)
    _tm.obs(29, (res, humanize.intword(10 ** 100, compact=False, strip_zeros=True)))
    _tm.obs(30, ())

def test_c015():
    for compact in (False, True):
        for strip_zeros in (False, True):
            _tm.obs(31, (humanize.intword(float('nan'), compact=compact, strip_zeros=strip_zeros), humanize.intword(float('inf'), compact=compact, strip_zeros=strip_zeros), humanize.intword(float('-inf'), compact=compact, strip_zeros=strip_zeros), humanize.intword('nan', compact=compact, strip_zeros=strip_zeros), humanize.intword('inf', compact=compact, strip_zeros=strip_zeros), humanize.intword('-inf', compact=compact, strip_zeros=strip_zeros)))
    _tm.obs(32, ())

def test_c016():
    for bad in (None, 'abc', 'invalid', '', [1, 2]):
        assert humanize.intword(bad, compact=True) == str(bad)
        assert humanize.intword(bad, strip_zeros=True) == str(bad)
        assert humanize.intword(bad, compact=True, strip_zeros=True) == str(bad)
    _tm.obs(33, ())
