import _taskmint_obs as _tm
import datetime as dt
import inspect
import pytest
import humanize

def test_c001():
    cases = [(dt.timedelta(days=2, hours=1, minutes=30, seconds=30), {}), (dt.timedelta(days=-2, hours=-1, minutes=-30, seconds=-30), {}), (3690, {}), (3690.75, {'format': '%0.3f'}), (dt.timedelta(days=2, hours=1, minutes=30), {'suppress': ['days']}), (dt.timedelta(seconds=5, milliseconds=250), {'minimum_unit': 'milliseconds'}), (dt.timedelta(0), {}), (None, {})]
    for value, kwargs in cases:
        expected = humanize.precisedelta(value, **kwargs)
        assert humanize.precisedelta(value, **kwargs, max_units=None) == expected
        assert humanize.time.precisedelta(value, **kwargs, max_units=None) == expected
    _tm.obs(0, ())

def test_c002():
    sig = inspect.signature(humanize.precisedelta)
    assert 'max_units' in sig.parameters
    param = sig.parameters['max_units']
    assert param.kind is inspect.Parameter.KEYWORD_ONLY
    _tm.obs(1, (param.default,))
    delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    with _tm.raises(2):
        humanize.precisedelta(delta, 'seconds', (), '%0.2f', 2)
    _tm.obs(3, ())

@pytest.mark.parametrize('bad_max_units', [0, -1, -100])
def test_c003(bad_max_units):
    delta = dt.timedelta(hours=2, minutes=15, seconds=30)
    with _tm.raises(4):
        humanize.precisedelta(delta, max_units=bad_max_units)
    _tm.obs(5, ())

@pytest.mark.parametrize('bad_max_units', [True, False, 1.0, 1.5, '2', [1], (1,)])
def test_c004(bad_max_units):
    delta = dt.timedelta(hours=2, minutes=15, seconds=30)
    with _tm.raises(6):
        humanize.precisedelta(delta, max_units=bad_max_units)
    _tm.obs(7, ())

@pytest.mark.parametrize('bad_value', [None, 'not-a-delta'])
@pytest.mark.parametrize('bad_max_units', [0, -2, True, False, '1', 2.5])
def test_c005(bad_value, bad_max_units):
    with _tm.raises(8):
        humanize.precisedelta(bad_value, max_units=bad_max_units)
    _tm.obs(9, ())

def test_c006():
    _tm.obs(10, (humanize.precisedelta(None, max_units=1), humanize.precisedelta(None, max_units=2)))
    _tm.obs(11, ())

def test_c007():

    class Custom:

        def __str__(self) -> str:
            return 'custom-token'
    _tm.obs(12, (humanize.precisedelta('abc', max_units=1), humanize.precisedelta('abc', max_units=3), humanize.precisedelta(Custom(), max_units=2)))
    _tm.obs(13, ())

def test_c008():
    delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    baseline = humanize.precisedelta(delta)
    _tm.obs(14, (baseline,))
    assert humanize.precisedelta(delta, max_units=4) == baseline
    assert humanize.precisedelta(delta, max_units=6) == baseline
    two_unit = dt.timedelta(hours=3, minutes=15)
    _tm.obs(15, (humanize.precisedelta(two_unit, max_units=2), humanize.precisedelta(two_unit, max_units=5)))
    _tm.obs(16, ())

def test_c009():
    delta = dt.timedelta(hours=1, seconds=30)
    _tm.obs(17, (humanize.precisedelta(delta, max_units=2), humanize.precisedelta(delta, max_units=1)))
    sparse = dt.timedelta(days=2, seconds=45)
    _tm.obs(18, (humanize.precisedelta(sparse, max_units=2),))
    _tm.obs(19, ())

def test_c010():
    delta = dt.timedelta(seconds=5, milliseconds=250)
    _tm.obs(20, (humanize.precisedelta(delta, minimum_unit='milliseconds', max_units=2), humanize.precisedelta(delta, minimum_unit='milliseconds', max_units=1)))
    d2 = dt.timedelta(hours=1, minutes=2, seconds=30)
    _tm.obs(21, (humanize.precisedelta(d2, minimum_unit='seconds', suppress=['seconds'], max_units=2),))
    _tm.obs(22, ())

def test_c011():
    delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    _tm.obs(23, (humanize.precisedelta(delta, max_units=1), humanize.precisedelta(delta, max_units=2), humanize.precisedelta(delta, max_units=3), humanize.precisedelta(3690, max_units=2)))
    _tm.obs(24, ())

def test_c012():
    _tm.obs(25, (humanize.precisedelta(dt.timedelta(hours=1, seconds=1), max_units=1), humanize.precisedelta(dt.timedelta(hours=1, minutes=30, seconds=15), format='%0.1f', max_units=1), humanize.precisedelta(dt.timedelta(days=2, hours=1, minutes=30), format='%d', max_units=2)))
    _tm.obs(26, ())

def test_c013():
    _tm.obs(27, (humanize.precisedelta(dt.timedelta(hours=1, minutes=59, seconds=59), format='%0.1f', max_units=2), humanize.precisedelta(dt.timedelta(days=1, minutes=59, seconds=59), format='%0.1f', max_units=2)))
    _tm.obs(28, ())

def test_c014():
    _tm.obs(29, (humanize.precisedelta(dt.timedelta(days=400), max_units=1), humanize.precisedelta(dt.timedelta(days=400), max_units=2), humanize.precisedelta(dt.timedelta(days=365001), max_units=1)))
    neg = -dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    _tm.obs(30, (humanize.precisedelta(neg, max_units=2),))
    _tm.obs(31, ())

def test_c015():
    for zero in (dt.timedelta(0), 0, 0.0):
        _tm.obs(32, (humanize.precisedelta(zero, max_units=1), humanize.precisedelta(zero, max_units=3)))
    _tm.obs(33, (humanize.precisedelta(dt.timedelta(0), minimum_unit='milliseconds', max_units=1), humanize.precisedelta(dt.timedelta(0), minimum_unit='seconds', suppress=['seconds'], max_units=1)))
    _tm.obs(34, ())

def test_c016():
    _tm.obs(35, (humanize.precisedelta(dt.timedelta(seconds=0.1), minimum_unit='minutes', max_units=1), humanize.precisedelta(dt.timedelta(seconds=0.1), minimum_unit='minutes', max_units=3)))
    _tm.obs(36, ())

def test_c017():
    delta = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    _tm.obs(37, (humanize.precisedelta(delta, suppress=['days'], max_units=2), humanize.precisedelta(delta, suppress=['days'], max_units=1)))
    _tm.obs(38, ())

def test_c018():
    delta = dt.timedelta(days=1, minutes=30, seconds=15)
    _tm.obs(39, (humanize.precisedelta(delta, suppress=['hours'], max_units=2),))
    delta2 = dt.timedelta(days=2, hours=1, minutes=30, seconds=30)
    gen = (unit for unit in ['days'])
    _tm.obs(40, (humanize.precisedelta(delta2, suppress=gen, max_units=2),))
    _tm.obs(41, ())

def test_c019():
    delta = dt.timedelta(minutes=1, seconds=50, microseconds=500000)
    _tm.obs(42, (humanize.precisedelta(delta, minimum_unit='microseconds', format='%0.6f', max_units=2),))
    _tm.obs(43, ())

def test_c020():
    ms_delta = dt.timedelta(minutes=1, seconds=1, milliseconds=999, microseconds=900)
    _tm.obs(44, (humanize.precisedelta(ms_delta, minimum_unit='microseconds', format='%0.0f', max_units=3),))
    sec_delta = dt.timedelta(hours=1, minutes=1, seconds=59, microseconds=900000)
    _tm.obs(45, (humanize.precisedelta(sec_delta, minimum_unit='milliseconds', format='%0.0f', max_units=3),))
    _tm.obs(46, ())

def test_c021():
    _tm.obs(47, (humanize.precisedelta(dt.timedelta(days=1, hours=23, minutes=59, seconds=59), format='%0.1f', max_units=2), humanize.precisedelta(dt.timedelta(days=30, hours=23, minutes=59), format='%0.1f', max_units=1), humanize.precisedelta(dt.timedelta(days=395, hours=23, minutes=59), format='%0.1f', max_units=2), humanize.precisedelta(dt.timedelta(days=364, hours=12), format='%0.0f', max_units=1)))
    _tm.obs(48, ())

def test_c022():
    _tm.obs(49, (humanize.precisedelta(dt.timedelta(minutes=1, milliseconds=999, microseconds=900), minimum_unit='microseconds', suppress=['seconds'], format='%0.0f', max_units=2), humanize.precisedelta(dt.timedelta(hours=1, seconds=59, microseconds=900000), minimum_unit='milliseconds', suppress=['minutes'], format='%0.0f', max_units=2), humanize.precisedelta(dt.timedelta(days=1, minutes=59, seconds=59), suppress=['hours'], format='%0.1f', max_units=2), humanize.precisedelta(dt.timedelta(days=1, hours=23, minutes=59, seconds=59), suppress=['days'], format='%0.1f', max_units=1), humanize.precisedelta(dt.timedelta(days=395, hours=23, minutes=59), suppress=['months'], format='%0.1f', max_units=2), humanize.precisedelta(dt.timedelta(days=364, hours=12), suppress=['years'], format='%0.0f', max_units=1)))
    _tm.obs(50, ())
