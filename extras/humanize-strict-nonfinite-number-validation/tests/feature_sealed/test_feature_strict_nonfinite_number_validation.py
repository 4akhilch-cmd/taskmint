import _taskmint_obs as _tm
from decimal import Decimal
import inspect
import pytest
import humanize

def _all_formatters():
    return (humanize.intcomma, humanize.intword, humanize.metric, humanize.scientific)

def test_c001():
    intcomma_inputs = [1234567, 1234.5, '1,000', 'abc', None, True, float('nan'), float('inf'), float('-inf')]
    for val in intcomma_inputs:
        assert humanize.intcomma(val, strict=False) == humanize.intcomma(val)
        assert humanize.number.intcomma(val, strict=False) == humanize.intcomma(val)
    intword_inputs = [1200000, '1000000', 'abc', None, True, float('nan'), float('inf'), float('-inf')]
    for val in intword_inputs:
        assert humanize.intword(val, strict=False) == humanize.intword(val)
        assert humanize.number.intword(val, strict=False) == humanize.intword(val)
    metric_inputs = [1500, 0, -0.00022, float('nan'), float('inf'), float('-inf')]
    for val in metric_inputs:
        assert humanize.metric(val, 'V', strict=False) == humanize.metric(val, 'V')
        assert humanize.number.metric(val, 'V', strict=False) == humanize.metric(val, 'V')
    sci_inputs = [500, -1000, '99', 'foo', None, True, float('nan'), float('inf'), float('-inf')]
    for val in sci_inputs:
        assert humanize.scientific(val, strict=False) == humanize.scientific(val)
        assert humanize.number.scientific(val, strict=False) == humanize.scientific(val)
    _tm.obs(0, ())

def test_c002():
    for fn in _all_formatters():
        sig = inspect.signature(fn)
        with _tm.raises(1):
            _tm.obs(2, (list(sig.parameters),))
        param = sig.parameters['strict']
        with _tm.raises(3):
            _tm.obs(4, (param.kind.name, param.default))
    with _tm.raises(5):
        _tm.obs(6, (humanize.intcomma(1000, None, True),))
    with _tm.raises(7):
        _tm.obs(8, (humanize.intword(1000, '%.1f', True),))
    with _tm.raises(9):
        _tm.obs(10, (humanize.metric(1000, '', 3, True),))
    with _tm.raises(11):
        _tm.obs(12, (humanize.scientific(1000, 2, True),))
    _tm.obs(13, ())

def test_c003():
    for fn in _all_formatters():
        with _tm.raises(14):
            _tm.obs(15, (list(inspect.signature(fn).parameters),))
        with _tm.raises(16):
            _tm.obs(17, (fn(None, strict=True),))
    _tm.obs(18, ())

@pytest.mark.parametrize('flag', [True, False])
def test_c004(flag):
    for fn in _all_formatters():
        with _tm.raises(19):
            _tm.obs(20, (list(inspect.signature(fn).parameters),))
        with _tm.raises(21):
            _tm.obs(22, (fn(flag, strict=True),))
    _tm.obs(23, ())

@pytest.mark.parametrize('bad_obj', [[1], {'a': 1}, complex(1, 2), object()])
def test_c005(bad_obj):
    for fn in _all_formatters():
        with _tm.raises(24):
            _tm.obs(25, (list(inspect.signature(fn).parameters),))
        with _tm.raises(26):
            _tm.obs(27, (fn(bad_obj, strict=True),))
    _tm.obs(28, ())

@pytest.mark.parametrize('bad_float', [float('nan'), float('inf'), float('-inf')])
def test_c006(bad_float):
    for fn in _all_formatters():
        with _tm.raises(29):
            _tm.obs(30, (fn(bad_float, strict=True),))
    _tm.obs(31, ())

@pytest.mark.parametrize('bad_decimal', [Decimal('NaN'), Decimal('sNaN'), Decimal('Infinity'), Decimal('-Infinity')])
def test_c007(bad_decimal):
    for fn in _all_formatters():
        with _tm.raises(32):
            _tm.obs(33, (fn(bad_decimal, strict=True),))
    _tm.obs(34, ())

@pytest.mark.parametrize('bad_str', ['nan', 'NaN', 'inf', '+inf', '-inf', 'Infinity', '-Infinity', '  nan  ', ' -Inf '])
def test_c008(bad_str):
    for fn in _all_formatters():
        with _tm.raises(35):
            _tm.obs(36, (fn(bad_str, strict=True),))
    _tm.obs(37, ())

@pytest.mark.parametrize('bad_str', ['abc', '', '   ', '12.34.56'])
def test_c009(bad_str):
    for fn in _all_formatters():
        with _tm.raises(38) as exc_info:
            _tm.obs(39, (fn(bad_str, strict=True),))
        with _tm.raises(40):
            _tm.obs(41, (str(exc_info.value).strip(),))
    _tm.obs(42, ())

def test_c010():
    with _tm.raises(43) as exc_info:
        _tm.obs(44, (humanize.intword('123.45', strict=True),))
    with _tm.raises(45):
        _tm.obs(46, (str(exc_info.value).strip(),))
    _tm.obs(47, ())

@pytest.mark.parametrize('neg', [-1, -5])
def test_c011(neg):
    with _tm.raises(48):
        _tm.obs(49, (humanize.intcomma(1000, ndigits=neg, strict=True),))
    with _tm.raises(50):
        _tm.obs(51, (humanize.metric(1500, precision=neg, strict=True),))
    with _tm.raises(52):
        _tm.obs(53, (humanize.scientific(500, precision=neg, strict=True),))
    _tm.obs(54, ())

def test_c012():
    with _tm.raises(55):
        _tm.obs(56, (humanize.intcomma(1234.56, ndigits=0, strict=True), humanize.intcomma(1234, ndigits=None, strict=True)))
    assert humanize.metric(1500, 'V', precision=0, strict=True) == humanize.metric(1500, 'V', precision=0)
    with _tm.raises(57):
        _tm.obs(58, (humanize.scientific(500, precision=0, strict=True),))
    _tm.obs(59, ())

def test_c013():
    for val in (0, -0.0, -12345, 1234567, 1234.56, Decimal('1234.5')):
        assert humanize.intcomma(val, strict=True) == humanize.intcomma(val)
    for val in (0, -0.0, -1200000, 1200000, Decimal('1200000')):
        assert humanize.intword(val, strict=True) == humanize.intword(val)
    for val in (0, -0.0, -1500, 1500, 0.00022, Decimal('1500')):
        assert humanize.metric(val, 'V', strict=True) == humanize.metric(val, 'V')
    for val in (0, -0.0, -1000, 500, 0.3, Decimal('500')):
        assert humanize.scientific(val, strict=True) == humanize.scientific(val)
    _tm.obs(60, ())

def test_c014():
    with _tm.raises(61):
        _tm.obs(62, (humanize.intcomma(10 ** 40, strict=True),))
    assert humanize.intcomma(10 ** 400, strict=True) == humanize.intcomma(10 ** 400)
    with _tm.raises(63):
        _tm.obs(64, (humanize.intword(10 ** 100, strict=True),))
    _tm.obs(65, ())

def test_c015():
    with _tm.raises(66):
        _tm.obs(67, (humanize.intcomma('1000', strict=True), humanize.intcomma('1,234.50', ndigits=2, strict=True), humanize.intword('1000000', strict=True), humanize.scientific('99', strict=True), humanize.metric('1500', 'V', strict=True), humanize.metric(-0.0022, 'F')))
    _tm.obs(68, ())

def test_c016():

    class NonNumeric:

        def __str__(self) -> str:
            return 'non-numeric-obj'
    with _tm.raises(69):
        _tm.obs(70, (humanize.intcomma(1234567, strict=False), humanize.intcomma('1,234', strict=False), humanize.intcomma('1,234.5', strict=False), humanize.intcomma('nan', strict=False), humanize.intcomma('inf', strict=False), humanize.intcomma('-inf', strict=False), humanize.intcomma(float('nan'), strict=False), humanize.intcomma(float('inf'), strict=False), humanize.intcomma(float('-inf'), strict=False), humanize.intcomma('abc', strict=False), humanize.intcomma(None, strict=False), humanize.intcomma(NonNumeric(), strict=False), humanize.intword(1200000, strict=False), humanize.intword(float('nan'), strict=False), humanize.intword(float('inf'), strict=False), humanize.intword(float('-inf'), strict=False), humanize.intword('abc', strict=False), humanize.intword(None, strict=False), humanize.scientific(500, strict=False), humanize.scientific('99', strict=False), humanize.scientific(float('nan'), strict=False), humanize.scientific(float('inf'), strict=False), humanize.scientific(float('-inf'), strict=False), humanize.scientific('foo', strict=False), humanize.scientific(None, strict=False), humanize.metric(1500, 'V', strict=False), humanize.metric(float('nan'), strict=False), humanize.metric(float('inf'), strict=False), humanize.metric(float('-inf'), strict=False)))
    _tm.obs(71, ())

@pytest.mark.parametrize('bad_val', [float('nan'), float('inf'), float('-inf')])
def test_c017(bad_val):

    class FloatLike:

        def __init__(self, v: float) -> None:
            self._v = v

        def __float__(self) -> float:
            return self._v
    for fn in _all_formatters():
        with _tm.raises(72):
            _tm.obs(73, (fn(FloatLike(bad_val), strict=True),))
    _tm.obs(74, ())

def test_c018():
    from fractions import Fraction
    val = Fraction(3000, 2)
    with _tm.raises(75):
        _tm.obs(76, (humanize.intcomma(val, ndigits=1, strict=True), humanize.intword(val, strict=True), humanize.metric(val, 'V', strict=True), humanize.scientific(val, strict=True)))
    _tm.obs(77, ())
