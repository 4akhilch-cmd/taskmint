import _taskmint_obs as _tm
import inspect
import pytest
import humanize

def test_c001():
    cases = [([], ''), (['one'], 'one'), (['one', 'two'], 'one and two'), (['one', 'two', 'three'], 'one, two and three'), (['a', 'b', 'c', 'd'], 'a, b, c and d')]
    for items, expected in cases:
        assert humanize.natural_list(items) == expected
        assert humanize.natural_list(items, conjunction=None, oxford_comma=False, max_items=None, overflow_format='{count} more') == expected
        assert humanize.lists.natural_list(items, conjunction=None, oxford_comma=False, max_items=None, overflow_format='{count} more') == expected
    _tm.obs(0, ())

def test_c002():
    sig = inspect.signature(humanize.natural_list)
    expected_defaults = {'conjunction': None, 'oxford_comma': False, 'max_items': None, 'overflow_format': '{count} more'}
    for name, default in expected_defaults.items():
        assert name in sig.parameters
        param = sig.parameters[name]
        assert param.kind is inspect.Parameter.KEYWORD_ONLY
        assert param.default == default
    with _tm.raises(1):
        _tm.obs(2, (humanize.natural_list(['a', 'b'], 'or'),))
    _tm.obs(3, ())

def test_c003():

    class SinglePassIterable:

        def __init__(self, data):
            self._data = data
            self.iter_calls = 0

        def __iter__(self):
            self.iter_calls += 1
            return iter(self._data)

    class Label:

        def __init__(self, text):
            self._text = text

        def __str__(self):
            return self._text
    single = SinglePassIterable([1, 2, Label('three')])
    with _tm.raises(4):
        _tm.obs(5, (humanize.natural_list(single, oxford_comma=True), single.iter_calls))
    gen = (x for x in ('alpha', 'beta', 'gamma'))
    with _tm.raises(6):
        _tm.obs(7, (humanize.natural_list(gen, conjunction='or'), humanize.natural_list({'only'}, oxford_comma=True)))
    _tm.obs(8, ())

def test_c004():
    for empty in ([], (), (x for x in ())):
        with _tm.raises(9):
            _tm.obs(10, (humanize.natural_list(empty, conjunction='or', oxford_comma=True, max_items=1, overflow_format='{count} others'),))
    for single in ([42], (42,), (x for x in [42])):
        with _tm.raises(11):
            _tm.obs(12, (humanize.natural_list(single, conjunction='or', oxford_comma=True, max_items=1, overflow_format='{count} others'),))
    _tm.obs(13, ())

def test_c005():
    with _tm.raises(14):
        _tm.obs(15, (humanize.natural_list(['a', 'b'], conjunction='or'), humanize.natural_list(['a', 'b', 'c'], conjunction='or'), humanize.natural_list(['a', 'b', 'c', 'd'], conjunction='nor'), humanize.natural_list(['a', 'b', 'c'], conjunction='&'), humanize.natural_list(['a', 'b', 'c'], conjunction=None)))
    _tm.obs(16, ())

@pytest.mark.parametrize('bad_conj', ['', ' ', '   ', '\t\n', 123, True, ['or']])
def test_c006(bad_conj):
    with _tm.raises(17):
        _tm.obs(18, (humanize.natural_list(['a', 'b'], conjunction=bad_conj),))
    with _tm.raises(19):
        _tm.obs(20, (humanize.natural_list([], conjunction=bad_conj),))
    _tm.obs(21, ())

def test_c007():
    with _tm.raises(22):
        _tm.obs(23, (humanize.natural_list(['a', 'b', 'c'], oxford_comma=True), humanize.natural_list(['a', 'b', 'c', 'd'], oxford_comma=True), humanize.natural_list(['a', 'b', 'c'], conjunction='or', oxford_comma=True), humanize.natural_list(['a', 'b', 'c'], oxford_comma=False)))
    _tm.obs(24, ())

def test_c008():
    with _tm.raises(25):
        _tm.obs(26, (humanize.natural_list(['a', 'b'], oxford_comma=True), humanize.natural_list(['a', 'b'], conjunction='or', oxford_comma=True)))
    _tm.obs(27, ())

def test_c009():
    with _tm.raises(28):
        _tm.obs(29, (humanize.natural_list(['a', 'b', 'c', 'd', 'e'], max_items=2), humanize.natural_list(['a', 'b', 'c', 'd', 'e'], max_items=3), humanize.natural_list(['a', 'b'], max_items=1), humanize.natural_list(['a', 'b', 'c', 'd', 'e'], max_items=2, overflow_format='{count} others'), humanize.natural_list(['a', 'b', 'c', 'd', 'e'], max_items=2, overflow_format='others')))
    _tm.obs(30, ())

def test_c010():
    with _tm.raises(31):
        _tm.obs(32, (humanize.natural_list(['a', 'b', 'c', 'd', 'e'], max_items=2, oxford_comma=True), humanize.natural_list(['a', 'b', 'c'], max_items=1, oxford_comma=True)))
    assert humanize.natural_list((x for x in ['Alice', 'Bob', 'Cara', 'Dan']), conjunction='or', oxford_comma=True, max_items=2, overflow_format='{count} others') == 'Alice, Bob, or 2 others'
    _tm.obs(33, ())

def test_c011():
    with _tm.raises(34):
        _tm.obs(35, (humanize.natural_list(['a', 'b', 'c'], max_items=3), humanize.natural_list(['a', 'b', 'c'], max_items=5), humanize.natural_list(['a', 'b', 'c'], max_items=3, oxford_comma=True), humanize.natural_list(['a', 'b'], max_items=2)))
    _tm.obs(36, ())

@pytest.mark.parametrize('bad_max', [0, -1, -50, True, False, 1.5, 2.0, '2', [1]])
def test_c012(bad_max):
    with _tm.raises(37):
        _tm.obs(38, (humanize.natural_list(['a', 'b', 'c'], max_items=bad_max),))
    with _tm.raises(39):
        _tm.obs(40, (humanize.natural_list([], max_items=bad_max),))
    _tm.obs(41, ())

@pytest.mark.parametrize('bad_fmt', [None, 123, '{count', '{}', '{other}', '{count} {extra}'])
def test_c013(bad_fmt):
    with _tm.raises(42):
        _tm.obs(43, (humanize.natural_list(['a', 'b'], overflow_format=bad_fmt),))
    with _tm.raises(44):
        _tm.obs(45, (humanize.natural_list(['a', 'b'], max_items=5, overflow_format=bad_fmt),))
    _tm.obs(46, ())

def test_c014():

    def exploding():
        raise RuntimeError('items should not have been iterated')
        yield 'x'
    with _tm.raises(47):
        _tm.obs(48, (humanize.natural_list(exploding(), conjunction=''),))
    with _tm.raises(49):
        _tm.obs(50, (humanize.natural_list(exploding(), max_items=0),))
    with _tm.raises(51):
        _tm.obs(52, (humanize.natural_list(exploding(), overflow_format='{missing}'),))
    _tm.obs(53, ())
