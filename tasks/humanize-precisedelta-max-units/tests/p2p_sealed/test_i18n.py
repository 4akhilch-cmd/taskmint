from __future__ import annotations
import _taskmint_obs as _tm
import datetime as dt
import gettext
import importlib
import shutil
import subprocess
from pathlib import Path
import pytest
from freezegun import freeze_time
import humanize
LOCALE_DIR = Path(humanize.i18n.__file__).parent / 'locale'
with freeze_time('2020-02-02'):
    NOW = dt.datetime.now(tz=dt.UTC)

@pytest.mark.parametrize('locale, one', [('de_DE', 'eins'), ('fr_FR', 'un')])
def test_update_translations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, locale: str, one: str) -> None:
    for command in ('bash', 'xgettext', 'msgmerge', 'msgfmt'):
        if shutil.which(command) is None:
            pytest.skip(f'Translation updates require {command}')
    root = Path(__file__).resolve().parents[1]
    source = root / 'src' / 'humanize'
    destination = tmp_path / 'src' / 'humanize'
    messages = destination / 'locale' / locale / 'LC_MESSAGES'
    messages.mkdir(parents=True)
    for path in source.glob('*.py'):
        shutil.copy2(path, destination)
    catalog = messages / 'humanize.po'
    shutil.copy2(source / 'locale' / locale / 'LC_MESSAGES' / 'humanize.po', catalog)
    binary = catalog.with_suffix('.mo')
    subprocess.run(['msgfmt', '--check', '-o', str(binary), str(catalog)], check=True)
    results = []
    try:
        for updated in (False, True):
            if updated:
                subprocess.run(['bash', str(root / 'scripts' / 'update-translations.sh')], cwd=tmp_path, check=True)
            with binary.open('rb') as stream:
                translation = gettext.GNUTranslations(stream)
            monkeypatch.setitem(humanize.i18n._TRANSLATIONS, locale, translation)
            humanize.activate(locale)
            results.append([humanize.apnumber(value) for value in range(10)] + [humanize.ordinal(value, gender=gender) for gender in ('male', 'female') for value in range(10)])
    finally:
        humanize.deactivate()
    _tm.obs(110000, (results[0][1],))
    assert results[1] == results[0]
    _tm.obs(110001, ())

@freeze_time('2020-02-02')
def test_i18n() -> None:
    three_seconds = NOW - dt.timedelta(seconds=3)
    one_min_three_seconds = dt.timedelta(milliseconds=67000)
    _tm.obs(110002, (humanize.naturaltime(three_seconds), humanize.ordinal(5), humanize.precisedelta(one_min_three_seconds)))
    try:
        humanize.i18n.activate('lv')
        _tm.obs(110003, (humanize.naturaltime(three_seconds), humanize.ordinal(5)))
        humanize.i18n.activate('ru_RU')
        _tm.obs(110004, (humanize.naturaltime(three_seconds), humanize.ordinal(5), humanize.precisedelta(one_min_three_seconds)))
        humanize.i18n.activate('si_LK')
        _tm.obs(110005, (humanize.naturaltime(three_seconds), humanize.precisedelta(one_min_three_seconds)))
        humanize.i18n.activate('bn_BD')
        _tm.obs(110006, (humanize.naturaltime(three_seconds), humanize.precisedelta(one_min_three_seconds)))
        humanize.i18n.activate('tr_TR')
        _tm.obs(110007, (humanize.naturaltime(three_seconds),))
        in_three_days = NOW + dt.timedelta(days=3)
        _tm.obs(110008, (humanize.naturaltime(in_three_days, when=NOW),))
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    finally:
        humanize.i18n.deactivate()
        _tm.obs(110009, (humanize.naturaltime(three_seconds), humanize.ordinal(5), humanize.precisedelta(one_min_three_seconds)))
    _tm.obs(110010, ())

@pytest.mark.parametrize('seconds, expected', [(-60, 'یک دقیقه پیش'), (-3, '3 ثانیه پیش'), (0, 'اکنون'), (3, '3 ثانیه دیگر'), (60, 'یک دقیقه دیگر')])
def test_naturaltime_persian(seconds: int, expected: str) -> None:
    try:
        humanize.activate('fa_IR')
        value = NOW + dt.timedelta(seconds=seconds)
        _tm.obs(110011, (humanize.naturaltime(value, when=NOW),))
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    finally:
        humanize.deactivate()
    _tm.obs(110012, ())

def test_intcomma() -> None:
    _tm.obs(110013, (humanize.intcomma(10000000),))
    try:
        humanize.i18n.activate('de_DE')
        _tm.obs(110014, (humanize.intcomma(10000000), humanize.intcomma(1234567.8901), humanize.intcomma(1234567.89), humanize.intcomma('1234567,89'), humanize.intcomma('1.234.567,89'), humanize.intcomma('1.234.567,8')))
        humanize.i18n.activate('fr_FR')
        _tm.obs(110015, (humanize.intcomma(10000000), humanize.intcomma(1234567.89), humanize.intcomma('1 234 567,89')))
        humanize.i18n.activate('pt_BR')
        _tm.obs(110016, (humanize.intcomma(10000000),))
        humanize.i18n.activate('tr_TR')
        _tm.obs(110017, (humanize.intcomma(10000000), humanize.intcomma(1234567.89), humanize.intcomma('1234567,89'), humanize.intcomma('1.234.567,89')))
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    finally:
        humanize.i18n.deactivate()
        _tm.obs(110018, (humanize.intcomma(10000000),))
    _tm.obs(110019, ())

def test_naturaldelta() -> None:
    seconds = 1234 * 365 * 24 * 60 * 60
    _tm.obs(110020, (humanize.naturaldelta(seconds),))
    try:
        humanize.i18n.activate('fr_FR')
        _tm.obs(110021, (humanize.naturaldelta(seconds),))
        humanize.i18n.activate('es_ES')
        _tm.obs(110022, (humanize.naturaldelta(seconds),))
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    finally:
        humanize.i18n.deactivate()
        _tm.obs(110023, (humanize.naturaldelta(seconds),))
    _tm.obs(110024, ())

@pytest.mark.parametrize('locale, number, expected_result', [('zh_CN', 10 ** 12, '1.0 兆'), ('zh_CN', 10 ** 15 - 1, '1.0 千万亿'), ('zh_CN', 10 ** 15, '1.0 千万亿'), ('zh_CN', 2 * 10 ** 15, '2.0 千万亿'), ('zh_CN', -10 ** 15, '-1.0 千万亿'), ('zh_CN', 10 ** 18, '1.0 百京'), ('zh_HK', 10 ** 12, '1.0 兆'), ('zh_HK', 10 ** 15 - 1, '1.0 千萬億'), ('zh_HK', 10 ** 15, '1.0 千萬億'), ('zh_HK', 2 * 10 ** 15, '2.0 千萬億'), ('zh_HK', -10 ** 15, '-1.0 千萬億'), ('zh_HK', 10 ** 18, '1.0 百京'), ('it_IT', 1000000, '1,0 milione'), ('it_IT', 1200000, '1,2 milioni'), ('it_IT', 1000000000, '1,0 miliardo'), ('it_IT', 3500000000, '3,5 miliardi'), ('tr_TR', 1000000, '1,0 milyon'), ('tr_TR', 1200000, '1,2 milyon'), ('si_LK', 1000000, '1.0 මිලියන'), ('si_LK', 1200000, '1.2 මිලියන'), ('si_LK', 3500000000, '3.5 බිලියන'), ('es_ES', 1000000, '1.0 millón'), ('es_ES', 3500000, '3.5 millones'), ('es_ES', 1000000000, '1.0 mil millones'), ('es_ES', 1200000000, '1.2 miles de millones'), ('es_ES', 1000000000000, '1.0 billón'), ('es_ES', 6700000000000, '6.7 billones'), ('lv', 1000, '1,0 tūkstotis'), ('lv', 1200, '1,2 tūkstoši'), ('lv', 2000, '2,0 tūkstoši'), ('lv', 11000, '11,0 tūkstoši'), ('lv', 21000, '21,0 tūkstotis'), ('lv', 1000000, '1,0 miljons'), ('lv', 2000000, '2,0 miljoni'), ('lv', 11000000, '11,0 miljoni'), ('lv', 21000000, '21,0 miljons'), ('bn_BD', 2000000, '2.0 মিলিয়ন'), ('bn_BD', 1000000000000000000000000000000, '1.0 ননিলিয়ন'), ('bn_BD', 1000000000000000000000000000000000, '1.0 ডেসিলিয়ন'), ('bn_BD', 10 ** 100, '1.0 গুগল'), ('fr_FR', '1_000', '1,0 mille'), ('fr_FR', '12_400', '12,4 milles'), ('fr_FR', '12_490', '12,5 milles'), ('fr_FR', '1_000_000', '1,0 million'), ('fr_FR', '-1_000_000', '-1,0 million'), ('fr_FR', '1_200_000', '1,2 millions'), ('fr_FR', '1_290_000', '1,3 millions'), ('fr_FR', '999_999_999', '1,0 milliard'), ('fr_FR', '1_000_000_000', '1,0 milliard'), ('fr_FR', '-1_000_000_000', '-1,0 milliard'), ('fr_FR', '2_000_000_000', '2,0 milliards'), ('fr_FR', '999_999_999_999', '1,0 billion'), ('fr_FR', '1_000_000_000_000', '1,0 billion'), ('fr_FR', '6_000_000_000_000', '6,0 billions'), ('fr_FR', '-6_000_000_000_000', '-6,0 billions'), ('fr_FR', '999_999_999_999_999', '1,0 billiard'), ('fr_FR', '1_000_000_000_000_000', '1,0 billiard'), ('fr_FR', '1_300_000_000_000_000', '1,3 billiards'), ('fr_FR', '-1_300_000_000_000_000', '-1,3 billiards'), ('fr_FR', '3_500_000_000_000_000_000_000', '3,5 trilliards'), ('fr_FR', '8_100_000_000_000_000_000_000_000_000_000_000', '8,1 quintilliards'), ('fr_FR', '-8_100_000_000_000_000_000_000_000_000_000_000', '-8,1 quintilliards'), ('fr_FR', 1000000000000000000000000000000000000, '1000,0 quintilliards'), ('fr_FR', 1100000000000000000000000000000000000, '1100,0 quintilliards'), ('fr_FR', 2100000000000000000000000000000000000, '2100,0 quintilliards')])
def test_intword_i18n(locale: str, number: int, expected_result: str) -> None:
    try:
        humanize.i18n.activate(locale)
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    else:
        _tm.obs(110025, (humanize.intword(number),))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(110026, ())

@pytest.mark.parametrize('locale, value, expected_result', [('fr_FR', 1, '1 octet'), ('fr_FR', 42, '42 octets'), ('fa_IR', 0, '0 بایت'), ('fa_IR', 1, '1 بایت'), ('fa_IR', -1, '-1 بایت'), ('fa_IR', 42, '42 بایت'), ('fa_IR', -42, '-42 بایت'), ('si_LK', 1, 'බයිට් 1'), ('si_LK', 42, 'බයිට් 42'), ('bn_BD', 1, '1 বাইট'), ('bn_BD', 42, '42 বাইট'), ('fr_FR', 42000, '42.0 Ko'), ('fr_FR', 42000000, '42.0 Mo'), ('fr_FR', 42000000000, '42.0 Go'), ('fr_FR', -42000, '-42.0 Ko')])
def test_naturalsize_i18n(locale: str, value: float, expected_result: str) -> None:
    try:
        humanize.i18n.activate(locale)
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    else:
        _tm.obs(110027, (humanize.naturalsize(value),))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(110028, ())

def test_naturalsize_i18n_binary() -> None:
    try:
        humanize.i18n.activate('fr_FR')
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    else:
        _tm.obs(110029, (humanize.naturalsize(3000, binary=True),))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(110030, ())

@pytest.mark.parametrize('locale, days, expected_result', [('bn_BD', 365, 'এক বছর'), ('bn_BD', 370, '1 বছর, 5 দিন'), ('bn_BD', 396, '1 বছর, 1 মাস'), ('bn_BD', 425, '1 বছর, 2 মাস')])
def test_naturaldelta_one_year_i18n(locale: str, days: int, expected_result: str) -> None:
    try:
        humanize.i18n.activate(locale)
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    else:
        _tm.obs(110031, (humanize.naturaldelta(dt.timedelta(days=days)),))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(110032, ())

@pytest.mark.parametrize('locale, expected_result', [('ar', '5 خامس'), ('ar_SA', '5 خامس'), ('fr', '5e'), ('fr_FR', '5e'), ('pt', '5º'), ('pt_BR', '5º'), ('pt_PT', '5º')])
def test_langauge_codes(locale: str, expected_result: str) -> None:
    try:
        humanize.i18n.activate(locale)
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    else:
        _tm.obs(110033, (humanize.ordinal(5),))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(110034, ())

@pytest.mark.parametrize('locale, number, gender, expected_result', [('fr_FR', 1, 'male', '1er'), ('fr_FR', 1, 'female', '1ère'), ('fr_FR', 2, 'male', '2e'), ('es_ES', 1, 'male', '1º'), ('es_ES', 5, 'female', '5ª'), ('it_IT', 3, 'male', '3º'), ('it_IT', 8, 'female', '8ª')])
def test_ordinal_genders(locale: str, number: int, gender: str, expected_result: str) -> None:
    try:
        humanize.i18n.activate(locale)
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    else:
        _tm.obs(110035, (humanize.ordinal(number, gender=gender),))
    finally:
        humanize.i18n.deactivate()
    _tm.obs(110036, ())

def test_default_locale_path_defined__spec__() -> None:
    i18n = importlib.import_module('humanize.i18n')
    _tm.obs(110037, (i18n._get_default_locale_path(),))
    _tm.obs(110038, ())

def test_default_locale_path_none__spec__(monkeypatch: pytest.MonkeyPatch) -> None:
    i18n = importlib.import_module('humanize.i18n')
    monkeypatch.setattr(i18n, '__spec__', None)
    _tm.obs(110039, (i18n._get_default_locale_path(),))
    _tm.obs(110040, ())

def test_default_locale_path_undefined__file__(monkeypatch: pytest.MonkeyPatch) -> None:
    i18n = importlib.import_module('humanize.i18n')
    monkeypatch.delattr(i18n, '__spec__')
    _tm.obs(110041, (i18n._get_default_locale_path(),))
    _tm.obs(110042, ())

class TestActivate:
    expected_msg = "Humanize cannot determinate the default location of the 'locale' folder. You need to pass the path explicitly."

    def test_default_locale_path_null__spec__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        i18n = importlib.import_module('humanize.i18n')
        monkeypatch.setattr(i18n, '__spec__', None)
        with pytest.raises(FileNotFoundError, match=self.expected_msg):
            i18n.activate('ru_RU')
        _tm.obs(110043, ())

    def test_default_locale_path_undefined__spec__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        i18n = importlib.import_module('humanize.i18n')
        monkeypatch.delattr(i18n, '__spec__')
        with pytest.raises(FileNotFoundError, match=self.expected_msg):
            i18n.activate('ru_RU')
        _tm.obs(110044, ())

    @freeze_time('2020-02-02')
    def test_en_locale(self) -> None:
        three_seconds = NOW - dt.timedelta(seconds=3)
        test_str = humanize.naturaltime(three_seconds)
        humanize.i18n.activate('en_US')
        assert test_str == humanize.naturaltime(three_seconds)
        humanize.i18n.activate('en_GB')
        assert test_str == humanize.naturaltime(three_seconds)
        humanize.i18n.deactivate()
        _tm.obs(110045, ())

    @freeze_time('2020-02-02')
    def test_none_locale(self) -> None:
        three_seconds = NOW - dt.timedelta(seconds=3)
        try:
            humanize.i18n.activate('fr')
            _tm.obs(110046, (humanize.naturaltime(three_seconds),))
            humanize.i18n.activate(None)
            test_str = humanize.naturaltime(three_seconds)
            _tm.obs(110047, (test_str,))
        except FileNotFoundError:
            pytest.skip('Generate .mo with tox -e compile-translations')
        finally:
            humanize.i18n.deactivate()
        assert test_str == humanize.naturaltime(three_seconds)
        _tm.obs(110048, ())

@pytest.mark.parametrize('locale', sorted((p.name for p in LOCALE_DIR.iterdir() if p.is_dir())))
def test_intword_unit_has_no_format_placeholder(locale: str) -> None:
    try:
        humanize.i18n.activate(locale)
        for value in (1000, 1000000, 1000000000, 10 ** 12, 10 ** 15, 10 ** 100):
            _tm.obs(110049, (humanize.intword(value),))
    except FileNotFoundError:
        pytest.skip('Generate .mo with tox -e compile-translations')
    finally:
        humanize.i18n.deactivate()
    _tm.obs(110050, ())
