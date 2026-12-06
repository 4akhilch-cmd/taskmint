import _taskmint_obs as _tm
import datetime as dt
import inspect
import pytest
import humanize

def test_c001():
    with _tm.raises(0):
        _tm.obs(1, (hasattr(humanize, 'naturalrange'),))
    assert humanize.naturalrange is humanize.time.naturalrange
    with _tm.raises(2):
        _tm.obs(3, (humanize.__all__, humanize.time.__all__))
    sig = inspect.signature(humanize.naturalrange)
    with _tm.raises(4):
        _tm.obs(5, (sig.parameters['separator'].kind.name, sig.parameters['separator'].default, sig.parameters['include_time'].kind.name, sig.parameters['include_time'].default, sig.parameters['include_year'].kind.name, sig.parameters['include_year'].default))
    with _tm.raises(6):
        _tm.obs(7, (humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12), '-'),))
    _tm.obs(8, ())

def test_c002():
    with _tm.raises(9):
        _tm.obs(10, (humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 5)), humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 5), include_year=False), humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 5, 17, 30)), humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 5, 17, 30), include_year=False), humanize.naturalrange(dt.date(2026, 3, 5), dt.datetime(2026, 3, 5, 14, 0))))
    _tm.obs(11, ())

def test_c003():
    with _tm.raises(12):
        _tm.obs(13, (humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12)), humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12), include_year=False), humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 4, 2)), humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 4, 2), include_year=False), humanize.naturalrange(dt.date(2026, 3, 5), dt.datetime(2026, 3, 12, 10, 0))))
    _tm.obs(14, ())

def test_c004():
    with _tm.raises(15):
        _tm.obs(16, (humanize.naturalrange(dt.date(2025, 12, 28), dt.date(2026, 1, 3)), humanize.naturalrange(dt.date(2025, 12, 28), dt.date(2026, 1, 3), include_year=False)))
    expected_months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    for month_num, abbr in enumerate(expected_months, start=1):
        d = dt.date(2026, month_num, 1)
        with _tm.raises(17):
            _tm.obs(18, (humanize.naturalrange(d, d), abbr))
    _tm.obs(19, ())

def test_c005():
    with _tm.raises(20):
        _tm.obs(21, (humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 5, 17, 30), include_time=True), humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 5, 17, 30), include_time=True, include_year=False), humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0, 10, 5), dt.datetime(2026, 3, 5, 9, 0, 55, 999), include_time=True), humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 5, 9, 0), include_time=True, include_year=False)))
    _tm.obs(22, ())

def test_c006():
    with _tm.raises(23):
        _tm.obs(24, (humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 6, 17, 30), include_time=True), humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 6, 17, 30), include_time=True, include_year=False), humanize.naturalrange(dt.datetime(2025, 12, 31, 22, 0), dt.datetime(2026, 1, 1, 2, 0), include_time=True, include_year=False)))
    _tm.obs(25, ())

def test_c007():
    with _tm.raises(26):
        _tm.obs(27, (humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12), include_time=True),))
    _tm.obs(28, ())

def test_c008():
    with _tm.raises(29):
        _tm.obs(30, (humanize.naturalrange(dt.date(2026, 3, 5), dt.datetime(2026, 3, 12, 9, 0), include_time=True),))
    with _tm.raises(31):
        _tm.obs(32, (humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.date(2026, 3, 12), include_time=True),))
    _tm.obs(33, ())

def test_c009():
    invalid_pairs = [(dt.date(2026, 3, 12), dt.date(2026, 3, 5), False), (dt.datetime(2026, 3, 5, 17, 0), dt.datetime(2026, 3, 5, 9, 0), False), (dt.datetime(2026, 3, 5, 17, 0), dt.datetime(2026, 3, 5, 9, 0), True), (dt.date(2026, 3, 12), dt.datetime(2026, 3, 5, 9, 0), False), (dt.datetime(2026, 3, 12, 9, 0), dt.date(2026, 3, 5), False)]
    for start, end, inc_time in invalid_pairs:
        with _tm.raises(34):
            _tm.obs(35, (humanize.naturalrange(start, end, include_time=inc_time),))
    _tm.obs(36, ())

def test_c010():
    naive = dt.datetime(2026, 3, 5, 9, 0)
    aware = dt.datetime(2026, 3, 6, 9, 0, tzinfo=dt.timezone.utc)
    for start, end in ((naive, aware), (aware, naive)):
        for inc_time in (False, True):
            with _tm.raises(37):
                _tm.obs(38, (humanize.naturalrange(start, end, include_time=inc_time),))
    utc_start = dt.datetime(2026, 3, 5, 9, 0, tzinfo=dt.timezone.utc)
    utc_end = dt.datetime(2026, 3, 5, 17, 30, tzinfo=dt.timezone.utc)
    with _tm.raises(39):
        _tm.obs(40, (humanize.naturalrange(utc_start, utc_end, include_time=True),))
    _tm.obs(41, ())

@pytest.mark.parametrize('start, end', [(None, dt.date(2026, 3, 5)), (dt.date(2026, 3, 5), None), ('2026-03-05', dt.date(2026, 3, 6)), (dt.date(2026, 3, 5), '2026-03-06'), (123, 456)])
def test_c011(start, end):
    with _tm.raises(42):
        _tm.obs(43, (hasattr(humanize, 'naturalrange'),))
    with _tm.raises(44):
        _tm.obs(45, (humanize.naturalrange(start, end),))
    _tm.obs(46, ())

def test_c012():
    with _tm.raises(47):
        _tm.obs(48, (humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12), separator='-'), humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 4, 2), separator='-'), humanize.naturalrange(dt.date(2025, 12, 28), dt.date(2026, 1, 3), separator='to'), humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 5, 17, 30), separator='-', include_time=True), humanize.naturalrange(dt.datetime(2026, 3, 5, 9, 0), dt.datetime(2026, 3, 6, 17, 30), separator='to', include_time=True)))
    for bad_sep in ('', None, 123, ['-']):
        with _tm.raises(49):
            _tm.obs(50, (humanize.naturalrange(dt.date(2026, 3, 5), dt.date(2026, 3, 12), separator=bad_sep),))
    _tm.obs(51, ())
