import _taskmint_obs as _tm
import gettext
import pathlib
import struct
import threading
import pytest
import humanize
from humanize import i18n

def _write_mo(mo_path: pathlib.Path, catalog: dict[str, str]) -> None:
    """Create a minimal valid GNU gettext .mo catalogue file."""
    items = sorted(catalog.items())
    ids = b''
    strs = b''
    offsets = []
    for key, val in items:
        kb = key.encode('utf-8')
        vb = val.encode('utf-8')
        offsets.append((len(kb), len(ids), len(vb), len(strs)))
        ids += kb + b'\x00'
        strs += vb + b'\x00'
    count = len(items)
    keystart = 7 * 4
    valstart = keystart + 8 * count
    id_base = valstart + 8 * count
    str_base = id_base + len(ids)
    koffsets = []
    voffsets = []
    for kl, ko, vl, vo in offsets:
        koffsets.extend((kl, id_base + ko))
        voffsets.extend((vl, str_base + vo))
    header = struct.pack('Iiiiiii', 2500072158, 0, count, keystart, valstart, 0, 0)
    data = header + struct.pack(f'{2 * count}i', *koffsets) + struct.pack(f'{2 * count}i', *voffsets) + ids + strs
    mo_path.parent.mkdir(parents=True, exist_ok=True)
    mo_path.write_bytes(data)

@pytest.fixture
def locale_dir(tmp_path: pathlib.Path) -> pathlib.Path:
    for loc, word_and in [('fr_FR', 'et'), ('de_DE', 'und'), ('it_IT', 'e')]:
        _write_mo(tmp_path / loc / 'LC_MESSAGES' / 'humanize.mo', {'': 'Content-Type: text/plain; charset=UTF-8\n', 'and': word_and})
    i18n.deactivate()
    try:
        yield tmp_path
    finally:
        i18n.deactivate()

def test_c001(locale_dir):
    assert {'activate', 'deactivate', 'decimal_separator', 'get_locale', 'override', 'thousands_separator'}.issubset(set(i18n.__all__))
    with _tm.raises(0):
        _tm.obs(1, (i18n.get_locale(),))
    seen = []

    def check_fresh():
        seen.append(i18n.get_locale())
    t = threading.Thread(target=check_fresh)
    t.start()
    t.join()
    with _tm.raises(2):
        _tm.obs(3, (seen,))
    i18n.activate('fr_FR', path=locale_dir)
    with _tm.raises(4):
        _tm.obs(5, (i18n.get_locale(),))
    i18n.deactivate()
    with _tm.raises(6):
        _tm.obs(7, (i18n.get_locale(),))
    _tm.obs(8, ())

def test_c002(locale_dir):
    i18n.activate('de_DE', path=locale_dir)
    with _tm.raises(9):
        _tm.obs(10, (i18n.get_locale(),))
    i18n.activate('en')
    with _tm.raises(11):
        _tm.obs(12, (i18n.get_locale(),))
    i18n.activate('fr_FR', path=locale_dir)
    with _tm.raises(13):
        _tm.obs(14, (i18n.get_locale(),))
    i18n.activate('en_US')
    with _tm.raises(15):
        _tm.obs(16, (i18n.get_locale(),))
    i18n.activate('fr_FR', path=locale_dir)
    i18n.activate(None)
    with _tm.raises(17):
        _tm.obs(18, (i18n.get_locale(),))
    _tm.obs(19, ())

def test_c003(locale_dir):
    with i18n.override('fr_FR', path=locale_dir) as trans:
        with _tm.raises(20):
            _tm.obs(21, (i18n.get_locale(),))
        assert trans is i18n.get_translation()
        assert isinstance(trans, gettext.GNUTranslations)
        with _tm.raises(22):
            _tm.obs(23, (i18n.decimal_separator(), i18n.thousands_separator(), humanize.intcomma(1000)))
    with _tm.raises(24):
        _tm.obs(25, (i18n.get_locale(),))
    _tm.obs(26, ())

def test_c004(locale_dir):
    i18n.activate('fr_FR', path=locale_dir)
    with _tm.raises(27):
        _tm.obs(28, (i18n.get_locale(),))
    with i18n.override(None) as trans_none:
        with _tm.raises(29):
            _tm.obs(30, (i18n.get_locale(),))
        assert trans_none is i18n.get_translation()
        assert isinstance(trans_none, gettext.NullTranslations)
        with _tm.raises(31):
            _tm.obs(32, (i18n.decimal_separator(), i18n.thousands_separator(), humanize.intcomma(1000)))
    with _tm.raises(33):
        _tm.obs(34, (i18n.get_locale(),))
    with i18n.override('en_GB') as trans_en:
        with _tm.raises(35):
            _tm.obs(36, (i18n.get_locale(),))
        assert trans_en is i18n.get_translation()
        with _tm.raises(37):
            _tm.obs(38, (i18n.decimal_separator(), i18n.thousands_separator()))
    with _tm.raises(39):
        _tm.obs(40, (i18n.get_locale(),))
    _tm.obs(41, ())

def test_c005(locale_dir):
    with i18n.override('de_DE', path=str(locale_dir)) as trans_str:
        with _tm.raises(42):
            _tm.obs(43, (i18n.get_locale(),))
        assert trans_str is i18n.get_translation()
        with _tm.raises(44):
            _tm.obs(45, (i18n.thousands_separator(),))
    with _tm.raises(46):
        _tm.obs(47, (i18n.get_locale(),))
    with i18n.override('it_IT', path=locale_dir) as trans_path:
        with _tm.raises(48):
            _tm.obs(49, (i18n.get_locale(),))
        assert trans_path is i18n.get_translation()
        with _tm.raises(50):
            _tm.obs(51, (i18n.thousands_separator(),))
    with _tm.raises(52):
        _tm.obs(53, (i18n.get_locale(),))
    _tm.obs(54, ())

def test_c006(locale_dir):
    with _tm.raises(55):
        _tm.obs(56, (i18n.get_locale(),))
    with i18n.override('fr_FR', path=locale_dir):
        with _tm.raises(57):
            _tm.obs(58, (i18n.get_locale(),))
    with _tm.raises(59):
        _tm.obs(60, (i18n.get_locale(), i18n.decimal_separator()))
    fr_trans = i18n.activate('fr_FR', path=locale_dir)
    with i18n.override('de_DE', path=locale_dir) as de_trans:
        with _tm.raises(61):
            _tm.obs(62, (i18n.get_locale(),))
        assert i18n.get_translation() is de_trans
        with _tm.raises(63):
            _tm.obs(64, (i18n.thousands_separator(),))
    with _tm.raises(65):
        _tm.obs(66, (i18n.get_locale(),))
    assert i18n.get_translation() is fr_trans
    with _tm.raises(67):
        _tm.obs(68, (i18n.thousands_separator(),))
    _tm.obs(69, ())

def test_c007(locale_dir):
    i18n.activate('fr_FR', path=locale_dir)
    with i18n.override('de_DE', path=locale_dir):
        i18n.deactivate()
        with _tm.raises(70):
            _tm.obs(71, (i18n.get_locale(),))
    with _tm.raises(72):
        _tm.obs(73, (i18n.get_locale(),))
    with i18n.override('de_DE', path=locale_dir):
        i18n.activate('it_IT', path=locale_dir)
        with _tm.raises(74):
            _tm.obs(75, (i18n.get_locale(),))
    with _tm.raises(76):
        _tm.obs(77, (i18n.get_locale(),))
    i18n.deactivate()
    with i18n.override('de_DE', path=locale_dir):
        i18n.activate('fr_FR', path=locale_dir)
        with _tm.raises(78):
            _tm.obs(79, (i18n.get_locale(),))
    with _tm.raises(80):
        _tm.obs(81, (i18n.get_locale(),))
    _tm.obs(82, ())

def test_c008(locale_dir):
    with _tm.raises(83):
        _tm.obs(84, (i18n.get_locale(),))
    with i18n.override('fr_FR', path=locale_dir):
        with _tm.raises(85):
            _tm.obs(86, (i18n.get_locale(), i18n.thousands_separator()))
        with i18n.override('de_DE', path=locale_dir):
            with _tm.raises(87):
                _tm.obs(88, (i18n.get_locale(), i18n.thousands_separator()))
            with i18n.override(None):
                with _tm.raises(89):
                    _tm.obs(90, (i18n.get_locale(), i18n.thousands_separator()))
                with i18n.override('it_IT', path=locale_dir):
                    with _tm.raises(91):
                        _tm.obs(92, (i18n.get_locale(), i18n.thousands_separator()))
                with _tm.raises(93):
                    _tm.obs(94, (i18n.get_locale(),))
            with _tm.raises(95):
                _tm.obs(96, (i18n.get_locale(), i18n.thousands_separator()))
        with _tm.raises(97):
            _tm.obs(98, (i18n.get_locale(), i18n.thousands_separator()))
    with _tm.raises(99):
        _tm.obs(100, (i18n.get_locale(),))
    _tm.obs(101, ())

def test_c009(locale_dir):
    i18n.activate('fr_FR', path=locale_dir)
    with _tm.raises(102):
        with i18n.override('de_DE', path=locale_dir):
            _tm.obs(103, (i18n.get_locale(),))
            raise RuntimeError('inner failure')
    with _tm.raises(104):
        _tm.obs(105, (i18n.get_locale(), i18n.thousands_separator()))
    _tm.obs(106, ())

def test_c010(locale_dir):
    with _tm.raises(107):
        _tm.obs(108, (i18n.get_locale(),))
    with i18n.override('fr_FR', path=locale_dir):
        with _tm.raises(109):
            _tm.obs(110, (i18n.get_locale(),))
        with _tm.raises(111):
            with i18n.override('de_DE', path=locale_dir):
                _tm.obs(112, (i18n.get_locale(),))
                raise KeyError('missing')
        with _tm.raises(113):
            _tm.obs(114, (i18n.get_locale(), i18n.thousands_separator()))
    with _tm.raises(115):
        _tm.obs(116, (i18n.get_locale(),))
    _tm.obs(117, ())

def test_c011(locale_dir):
    barrier = threading.Barrier(2)
    observed: dict[str, object] = {}

    def worker(name: str, loc: str) -> None:
        observed[f'{name}_before'] = i18n.get_locale()
        with i18n.override(loc, path=locale_dir) as trans:
            barrier.wait()
            observed[f'{name}_during'] = (i18n.get_locale(), i18n.thousands_separator(), trans is i18n.get_translation())
            barrier.wait()
        observed[f'{name}_after'] = i18n.get_locale()
    t1 = threading.Thread(target=worker, args=('t1', 'fr_FR'))
    t2 = threading.Thread(target=worker, args=('t2', 'de_DE'))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    with _tm.raises(118):
        _tm.obs(119, (i18n.get_locale(), observed))
    _tm.obs(120, ())

def test_c012(locale_dir):
    i18n.activate('fr_FR', path=locale_dir)
    child_states: list[str | None] = []

    def child() -> None:
        child_states.append(i18n.get_locale())
        with i18n.override('de_DE', path=locale_dir):
            child_states.append(i18n.get_locale())
        child_states.append(i18n.get_locale())
    t = threading.Thread(target=child)
    t.start()
    t.join()
    with _tm.raises(121):
        _tm.obs(122, (child_states, i18n.get_locale(), i18n.thousands_separator()))
    _tm.obs(123, ())

def test_c013(locale_dir):
    entered = False
    with _tm.raises(124):
        with i18n.override('zz_NONEXISTENT', path=locale_dir):
            entered = True
    with _tm.raises(125):
        _tm.obs(126, (entered, i18n.get_locale()))
    _tm.obs(127, ())

def test_c014(locale_dir):
    fr_trans = i18n.activate('fr_FR', path=locale_dir)
    entered = False
    with _tm.raises(128):
        with i18n.override('zz_NONEXISTENT', path=locale_dir):
            entered = True
    with _tm.raises(129):
        _tm.obs(130, (entered, i18n.get_locale()))
    assert i18n.get_translation() is fr_trans
    with _tm.raises(131):
        _tm.obs(132, (i18n.decimal_separator(), i18n.thousands_separator()))
    with i18n.override('de_DE', path=locale_dir) as de_trans:
        with _tm.raises(133):
            with i18n.override('zz_NONEXISTENT', path=locale_dir):
                entered = True
        with _tm.raises(134):
            _tm.obs(135, (entered, i18n.get_locale()))
        assert i18n.get_translation() is de_trans
    with _tm.raises(136):
        _tm.obs(137, (i18n.get_locale(),))
    _tm.obs(138, ())
