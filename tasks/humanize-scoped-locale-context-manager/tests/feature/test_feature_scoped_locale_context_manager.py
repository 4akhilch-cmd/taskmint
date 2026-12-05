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
    ids = b""
    strs = b""
    offsets = []
    for key, val in items:
        kb = key.encode("utf-8")
        vb = val.encode("utf-8")
        offsets.append((len(kb), len(ids), len(vb), len(strs)))
        ids += kb + b"\x00"
        strs += vb + b"\x00"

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

    header = struct.pack("Iiiiiii", 0x950412DE, 0, count, keystart, valstart, 0, 0)
    data = (
        header
        + struct.pack(f"{2 * count}i", *koffsets)
        + struct.pack(f"{2 * count}i", *voffsets)
        + ids
        + strs
    )
    mo_path.parent.mkdir(parents=True, exist_ok=True)
    mo_path.write_bytes(data)


@pytest.fixture
def locale_dir(tmp_path: pathlib.Path) -> pathlib.Path:
    for loc, word_and in [("fr_FR", "et"), ("de_DE", "und"), ("it_IT", "e")]:
        _write_mo(
            tmp_path / loc / "LC_MESSAGES" / "humanize.mo",
            {"": "Content-Type: text/plain; charset=UTF-8\n", "and": word_and},
        )
    i18n.deactivate()
    try:
        yield tmp_path
    finally:
        i18n.deactivate()


# ---------------------------------------------------------------------------
# R1: Inspecting the active locale with get_locale()
# ---------------------------------------------------------------------------


def test_r1_get_locale_exports_initial_and_deactivate(locale_dir):
    assert {
        "activate",
        "deactivate",
        "decimal_separator",
        "get_locale",
        "override",
        "thousands_separator",
    }.issubset(set(i18n.__all__))
    assert i18n.get_locale() is None

    seen = []

    def check_fresh():
        seen.append(i18n.get_locale())

    t = threading.Thread(target=check_fresh)
    t.start()
    t.join()
    assert seen == [None]

    i18n.activate("fr_FR", path=locale_dir)
    assert i18n.get_locale() == "fr_FR"
    i18n.deactivate()
    assert i18n.get_locale() is None


def test_r1_get_locale_after_activate_non_english_and_english(locale_dir):
    i18n.activate("de_DE", path=locale_dir)
    assert i18n.get_locale() == "de_DE"

    i18n.activate("en")
    assert i18n.get_locale() is None

    i18n.activate("fr_FR", path=locale_dir)
    assert i18n.get_locale() == "fr_FR"

    i18n.activate("en_US")
    assert i18n.get_locale() is None

    i18n.activate("fr_FR", path=locale_dir)
    i18n.activate(None)
    assert i18n.get_locale() is None


# ---------------------------------------------------------------------------
# R2: Scoped activation and yielded translation
# ---------------------------------------------------------------------------


def test_r2_override_activates_locale_yields_translation_and_separators(locale_dir):
    with i18n.override("fr_FR", path=locale_dir) as trans:
        assert i18n.get_locale() == "fr_FR"
        assert trans is i18n.get_translation()
        assert isinstance(trans, gettext.GNUTranslations)
        assert i18n.decimal_separator() == ","
        assert i18n.thousands_separator() == " "
        assert humanize.intcomma(1000) == "1 000"

    assert i18n.get_locale() is None


def test_r2_override_none_and_english_temporarily_deactivates(locale_dir):
    i18n.activate("fr_FR", path=locale_dir)
    assert i18n.get_locale() == "fr_FR"

    with i18n.override(None) as trans_none:
        assert i18n.get_locale() is None
        assert trans_none is i18n.get_translation()
        assert isinstance(trans_none, gettext.NullTranslations)
        assert i18n.decimal_separator() == "."
        assert i18n.thousands_separator() == ","
        assert humanize.intcomma(1000) == "1,000"

    assert i18n.get_locale() == "fr_FR"

    with i18n.override("en_GB") as trans_en:
        assert i18n.get_locale() is None
        assert trans_en is i18n.get_translation()
        assert i18n.decimal_separator() == "."
        assert i18n.thousands_separator() == ","

    assert i18n.get_locale() == "fr_FR"


def test_r2_override_accepts_str_and_pathlike_path(locale_dir):
    with i18n.override("de_DE", path=str(locale_dir)) as trans_str:
        assert i18n.get_locale() == "de_DE"
        assert trans_str is i18n.get_translation()
        assert i18n.thousands_separator() == "."

    assert i18n.get_locale() is None

    with i18n.override("it_IT", path=locale_dir) as trans_path:
        assert i18n.get_locale() == "it_IT"
        assert trans_path is i18n.get_translation()
        assert i18n.thousands_separator() == "."

    assert i18n.get_locale() is None


# ---------------------------------------------------------------------------
# R3: Restoration on normal exit and manual inner changes
# ---------------------------------------------------------------------------


def test_r3_override_restores_none_and_prior_custom_path_locale(locale_dir):
    assert i18n.get_locale() is None
    with i18n.override("fr_FR", path=locale_dir):
        assert i18n.get_locale() == "fr_FR"
    assert i18n.get_locale() is None
    assert i18n.decimal_separator() == "."

    fr_trans = i18n.activate("fr_FR", path=locale_dir)
    with i18n.override("de_DE", path=locale_dir) as de_trans:
        assert i18n.get_locale() == "de_DE"
        assert i18n.get_translation() is de_trans
        assert i18n.thousands_separator() == "."

    assert i18n.get_locale() == "fr_FR"
    assert i18n.get_translation() is fr_trans
    assert i18n.thousands_separator() == " "


def test_r3_override_restores_pre_entry_locale_after_manual_inner_changes(locale_dir):
    i18n.activate("fr_FR", path=locale_dir)
    with i18n.override("de_DE", path=locale_dir):
        i18n.deactivate()
        assert i18n.get_locale() is None
    assert i18n.get_locale() == "fr_FR"

    with i18n.override("de_DE", path=locale_dir):
        i18n.activate("it_IT", path=locale_dir)
        assert i18n.get_locale() == "it_IT"
    assert i18n.get_locale() == "fr_FR"

    i18n.deactivate()
    with i18n.override("de_DE", path=locale_dir):
        i18n.activate("fr_FR", path=locale_dir)
        assert i18n.get_locale() == "fr_FR"
    assert i18n.get_locale() is None


# ---------------------------------------------------------------------------
# R4: Arbitrary nesting and exception safety
# ---------------------------------------------------------------------------


def test_r4_nested_overrides_restore_in_lifo_order(locale_dir):
    assert i18n.get_locale() is None
    with i18n.override("fr_FR", path=locale_dir):
        assert i18n.get_locale() == "fr_FR"
        assert i18n.thousands_separator() == " "
        with i18n.override("de_DE", path=locale_dir):
            assert i18n.get_locale() == "de_DE"
            assert i18n.thousands_separator() == "."
            with i18n.override(None):
                assert i18n.get_locale() is None
                assert i18n.thousands_separator() == ","
                with i18n.override("it_IT", path=locale_dir):
                    assert i18n.get_locale() == "it_IT"
                    assert i18n.thousands_separator() == "."
                assert i18n.get_locale() is None
            assert i18n.get_locale() == "de_DE"
            assert i18n.thousands_separator() == "."
        assert i18n.get_locale() == "fr_FR"
        assert i18n.thousands_separator() == " "
    assert i18n.get_locale() is None


def test_r4_exception_inside_override_propagates_and_restores_locale(locale_dir):
    i18n.activate("fr_FR", path=locale_dir)
    with pytest.raises(RuntimeError, match="^inner failure$"):
        with i18n.override("de_DE", path=locale_dir):
            assert i18n.get_locale() == "de_DE"
            raise RuntimeError("inner failure")
    assert i18n.get_locale() == "fr_FR"
    assert i18n.thousands_separator() == " "


def test_r4_nested_exception_caught_in_outer_block_preserves_outer_locale(locale_dir):
    assert i18n.get_locale() is None
    with i18n.override("fr_FR", path=locale_dir):
        assert i18n.get_locale() == "fr_FR"
        with pytest.raises(KeyError):
            with i18n.override("de_DE", path=locale_dir):
                assert i18n.get_locale() == "de_DE"
                raise KeyError("missing")
        assert i18n.get_locale() == "fr_FR"
        assert i18n.thousands_separator() == " "
    assert i18n.get_locale() is None


# ---------------------------------------------------------------------------
# R5: Thread isolation
# ---------------------------------------------------------------------------


def test_r5_override_is_thread_local_across_concurrent_threads(locale_dir):
    barrier = threading.Barrier(2)
    observed: dict[str, object] = {}

    def worker(name: str, loc: str) -> None:
        observed[f"{name}_before"] = i18n.get_locale()
        with i18n.override(loc, path=locale_dir) as trans:
            barrier.wait()
            observed[f"{name}_during"] = (
                i18n.get_locale(),
                i18n.thousands_separator(),
                trans is i18n.get_translation(),
            )
            barrier.wait()
        observed[f"{name}_after"] = i18n.get_locale()

    t1 = threading.Thread(target=worker, args=("t1", "fr_FR"))
    t2 = threading.Thread(target=worker, args=("t2", "de_DE"))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert i18n.get_locale() is None
    assert observed == {
        "t1_before": None,
        "t2_before": None,
        "t1_during": ("fr_FR", " ", True),
        "t2_during": ("de_DE", ".", True),
        "t1_after": None,
        "t2_after": None,
    }


def test_r5_child_thread_override_does_not_affect_main_thread(locale_dir):
    i18n.activate("fr_FR", path=locale_dir)
    child_states: list[str | None] = []

    def child() -> None:
        child_states.append(i18n.get_locale())
        with i18n.override("de_DE", path=locale_dir):
            child_states.append(i18n.get_locale())
        child_states.append(i18n.get_locale())

    t = threading.Thread(target=child)
    t.start()
    t.join()

    assert child_states == [None, "de_DE", None]
    assert i18n.get_locale() == "fr_FR"
    assert i18n.thousands_separator() == " "


# ---------------------------------------------------------------------------
# R6: Error handling on invalid locales
# ---------------------------------------------------------------------------


def test_r6_invalid_locale_raises_file_not_found_without_entering_body(locale_dir):
    entered = False
    with pytest.raises(FileNotFoundError):
        with i18n.override("zz_NONEXISTENT", path=locale_dir):
            entered = True

    assert entered is False
    assert i18n.get_locale() is None


def test_r6_invalid_locale_preserves_previously_active_locale(locale_dir):
    fr_trans = i18n.activate("fr_FR", path=locale_dir)
    entered = False
    with pytest.raises(FileNotFoundError):
        with i18n.override("zz_NONEXISTENT", path=locale_dir):
            entered = True

    assert entered is False
    assert i18n.get_locale() == "fr_FR"
    assert i18n.get_translation() is fr_trans
    assert i18n.decimal_separator() == ","
    assert i18n.thousands_separator() == " "

    # Also verify inside an outer override block.
    with i18n.override("de_DE", path=locale_dir) as de_trans:
        with pytest.raises(FileNotFoundError):
            with i18n.override("zz_NONEXISTENT", path=locale_dir):
                entered = True
        assert entered is False
        assert i18n.get_locale() == "de_DE"
        assert i18n.get_translation() is de_trans

    assert i18n.get_locale() == "fr_FR"
