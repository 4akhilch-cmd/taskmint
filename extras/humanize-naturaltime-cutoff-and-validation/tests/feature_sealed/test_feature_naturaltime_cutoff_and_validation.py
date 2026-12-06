import _taskmint_obs as _tm
import datetime as dt
import inspect
import freezegun
import pytest
import humanize

def test_c001():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    cases = [(now - dt.timedelta(days=3), {'when': now}), (now + dt.timedelta(days=3), {'when': now}), (now - dt.timedelta(days=40), {'when': now, 'months': False}), (dt.timedelta(milliseconds=500), {'when': now, 'minimum_unit': 'milliseconds'}), (3600, {'when': now, 'future': False}), (3600, {'when': now, 'future': True}), ('not-a-date', {'when': now})]
    for value, kwargs in cases:
        expected = humanize.naturaltime(value, **kwargs)
        assert humanize.naturaltime(value, **kwargs, max_delta=None, fallback_format='%b %d, %Y') == expected
        assert humanize.time.naturaltime(value, **kwargs, max_delta=None, fallback_format='%b %d, %Y') == expected
    _tm.obs(0, ())

def test_c002():
    sig = inspect.signature(humanize.naturaltime)
    with _tm.raises(1):
        _tm.obs(2, (list(sig.parameters), list(sig.parameters), sig.parameters['max_delta'].kind.name, sig.parameters['max_delta'].default, sig.parameters['fallback_format'].kind.name, sig.parameters['fallback_format'].default))
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with _tm.raises(3):
        _tm.obs(4, (humanize.naturaltime(now, False, True, 'seconds', now, dt.timedelta(days=7)),))
    _tm.obs(5, ())

@pytest.mark.parametrize('bad_max_delta', [0, -1, -0.5, dt.timedelta(0), dt.timedelta(seconds=-1), dt.timedelta(microseconds=-1), True, False, float('nan'), float('inf'), float('-inf')])
def test_c003(bad_max_delta):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with _tm.raises(6):
        _tm.obs(7, (humanize.naturaltime(now, when=now, max_delta=bad_max_delta),))
    _tm.obs(8, ())

@pytest.mark.parametrize('bad_type', ['7d', b'7', [10], (10,), object()])
def test_c004(bad_type):
    with _tm.raises(9):
        _tm.obs(10, (list(inspect.signature(humanize.naturaltime).parameters),))
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with _tm.raises(11):
        _tm.obs(12, (humanize.naturaltime(now, when=now, max_delta=bad_type),))
    _tm.obs(13, ())

def test_c005():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with _tm.raises(14):
        _tm.obs(15, (humanize.naturaltime(now - dt.timedelta(microseconds=1), when=now, max_delta=dt.timedelta(microseconds=1), fallback_format='%Y-%m-%d'), humanize.naturaltime(10, when=now, max_delta=10, fallback_format='%Y-%m-%d %H:%M:%S'), humanize.naturaltime(10.5, when=now, max_delta=10.5, fallback_format='%Y-%m-%d'), humanize.naturaltime(10.4, when=now, max_delta=10.5)))
    _tm.obs(16, ())

def test_c006():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    cutoff = dt.timedelta(days=7)
    with _tm.raises(17):
        _tm.obs(18, (humanize.naturaltime(now - dt.timedelta(days=3), when=now, max_delta=cutoff), humanize.naturaltime(now - (cutoff - dt.timedelta(seconds=1)), when=now, max_delta=cutoff), humanize.naturaltime(now + dt.timedelta(days=3), when=now, max_delta=cutoff), humanize.naturaltime(now - cutoff, when=now, max_delta=cutoff), humanize.naturaltime(now + cutoff, when=now, max_delta=cutoff), humanize.naturaltime(now + dt.timedelta(days=10), when=now, max_delta=cutoff, fallback_format='%Y-%m-%d')))
    _tm.obs(19, ())

def test_c007():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    cutoff = 7 * 86400
    with _tm.raises(20):
        _tm.obs(21, (humanize.naturaltime(dt.timedelta(days=10), future=True, when=now, max_delta=cutoff, fallback_format='%Y-%m-%d'), humanize.naturaltime(dt.timedelta(days=-10), future=False, when=now, max_delta=cutoff, fallback_format='%Y-%m-%d'), humanize.naturaltime(dt.timedelta(days=3), when=now, max_delta=cutoff), humanize.naturaltime(dt.timedelta(days=-3), when=now, max_delta=cutoff)))
    _tm.obs(22, ())

def test_c008():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    cutoff = 7 * 86400
    with _tm.raises(23):
        _tm.obs(24, (humanize.naturaltime(10 * 86400, future=False, when=now, max_delta=cutoff, fallback_format='%Y-%m-%d'), humanize.naturaltime(10 * 86400, future=True, when=now, max_delta=cutoff, fallback_format='%Y-%m-%d'), humanize.naturaltime(3 * 86400, future=True, when=now, max_delta=cutoff), humanize.naturaltime('not-a-date', when=now, max_delta=60)))
    _tm.obs(25, ())

def test_c009():
    utc = dt.timezone.utc
    plus5 = dt.timezone(dt.timedelta(hours=5))
    target = dt.datetime(2026, 1, 10, 23, 30, tzinfo=utc)
    when_far = dt.datetime(2026, 1, 20, 12, 0, tzinfo=plus5)
    when_near = dt.datetime(2026, 1, 11, 6, 30, tzinfo=plus5)
    with _tm.raises(26):
        _tm.obs(27, (humanize.naturaltime(target, when=when_far, max_delta=dt.timedelta(days=7), fallback_format='%Y-%m-%d %H:%M'), humanize.naturaltime(target, when=when_near, max_delta=dt.timedelta(days=7))))
    _tm.obs(28, ())

def test_c010():
    with freezegun.freeze_time('2026-06-15 12:00:00'):
        with _tm.raises(29):
            _tm.obs(30, (humanize.naturaltime(dt.timedelta(days=10), max_delta=dt.timedelta(days=7), fallback_format='%Y-%m-%d'), humanize.naturaltime(dt.timedelta(days=-10), max_delta=dt.timedelta(days=7), fallback_format='%Y-%m-%d'), humanize.naturaltime(10 * 86400, future=True, max_delta=7 * 86400, fallback_format='%Y-%m-%d'), humanize.naturaltime(10 * 86400, future=False, max_delta=7 * 86400, fallback_format='%Y-%m-%d')))
    _tm.obs(31, ())

def test_c011():
    with freezegun.freeze_time('2026-06-15 12:00:00'):
        with _tm.raises(32):
            _tm.obs(33, (humanize.naturaltime(dt.datetime(2026, 6, 1, 12, 0, 0), max_delta=dt.timedelta(days=7)), humanize.naturaltime(dt.datetime(2026, 6, 12, 12, 0, 0), max_delta=dt.timedelta(days=7)), humanize.naturaltime(dt.datetime(2026, 6, 1, 23, 0, 0, tzinfo=dt.timezone.utc), max_delta=dt.timedelta(days=7))))
    _tm.obs(34, ())

@pytest.mark.parametrize('bad_value', [float('nan'), float('inf'), float('-inf')])
def test_c012(bad_value):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with _tm.raises(35):
        _tm.obs(36, (humanize.naturaltime(bad_value, when=now, max_delta=60),))
    _tm.obs(37, ())

def test_c013():
    naive = dt.datetime(2026, 6, 15, 12, 0, 0)
    aware_far = dt.datetime(2026, 6, 1, 12, 0, 0, tzinfo=dt.timezone.utc)
    aware_near = dt.datetime(2026, 6, 14, 12, 0, 0, tzinfo=dt.timezone.utc)
    for value, when in ((aware_far, naive), (naive, aware_far), (aware_near, naive), (naive, aware_near)):
        with _tm.raises(38):
            _tm.obs(39, (humanize.naturaltime(value, when=when, max_delta=dt.timedelta(days=7)),))
    _tm.obs(40, ())

@pytest.mark.parametrize('bad_unit', ['days', 'hours', 'minutes', 'bogus'])
def test_c014(bad_unit):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    old = now - dt.timedelta(days=30)
    with pytest.raises(ValueError, match=f"^Minimum unit '{bad_unit}' not supported$"):
        humanize.naturaltime(old, when=now, minimum_unit=bad_unit, max_delta=dt.timedelta(days=7))
    _tm.obs(41, ())

def test_c015():
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    old = now - dt.timedelta(days=30)
    for unit in ('SECONDS', 'Milliseconds', 'MICROSECONDS'):
        with _tm.raises(42):
            _tm.obs(43, (humanize.naturaltime(old, when=now, minimum_unit=unit, max_delta=dt.timedelta(days=7), fallback_format='%Y-%m-%d'),))
    _tm.obs(44, ())

@pytest.mark.parametrize('bad_fmt', ['', ' ', '   ', '\t\n'])
def test_c016(bad_fmt):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    for max_delta in (None, dt.timedelta(days=7), dt.timedelta(days=1)):
        with _tm.raises(45):
            _tm.obs(46, (humanize.naturaltime(now - dt.timedelta(days=3), when=now, max_delta=max_delta, fallback_format=bad_fmt),))
    _tm.obs(47, ())

@pytest.mark.parametrize('bad_fmt', [None, 123, ['%Y'], True])
def test_c017(bad_fmt):
    now = dt.datetime(2026, 6, 15, 12, 0, 0)
    with _tm.raises(48):
        _tm.obs(49, (humanize.naturaltime(now, when=now, fallback_format=bad_fmt),))
    _tm.obs(50, ())
