"""Regression tests for prompt source assembly (repo.read_files) and the edit loop helpers."""

from __future__ import annotations

from pathlib import Path

from taskmint.repo import focused_view, read_files
from taskmint.stages import _apply_edits, _closest_hint, _module_path


def _big_module(n: int = 400) -> str:
    funcs = "\n\n".join(f"def helper_{i}(x):\n    y = x + {i}\n    return y * 2\n" for i in range(n))
    return ("import os\n\n\nclass Group:\n    def resolve_command(self, ctx, args):\n"
            "        name = args[0]\n        return name\n\n\n" + funcs)


def test_read_files_never_drops_a_file_that_is_over_budget(tmp_path):
    # regression: an over-budget first file used to make read_files return NOTHING
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "core.py").write_text(_big_module(300), encoding="utf-8")
    (tmp_path / "src" / "small.py").write_text("def tiny():\n    return 1\n", encoding="utf-8")
    out = read_files(tmp_path, ["src/core.py", "src/small.py"], max_chars=12000, focus="resolve_command Group")
    assert "===== FILE: src/core.py" in out and "===== FILE: src/small.py" in out
    assert "def tiny():\n    return 1" in out          # small file whole
    assert "name = args[0]" in out                      # focused body shown
    assert "omitted (lines" in out and len(out) < 14000


def test_focused_view_shows_only_verbatim_lines():
    src = _big_module(200)
    view = focused_view("src/core.py", src, 5000, "resolve_command")
    for line in view.splitlines()[1:]:
        assert not line.strip() or "omitted (lines" in line or line in src.splitlines()


def test_read_files_whole_when_it_fits(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    assert read_files(tmp_path, ["a.py"]) == "===== FILE: a.py =====\nx = 1\n\n"


def test_closest_hint_matches_the_whole_block_not_the_first_line():
    body = ("class Context:\n    def __init__(\n        self,\n        command,\n    ):\n        pass\n\n"
            "class Group:\n    def __init__(\n        self,\n        name=None,\n        commands=None,\n    ):\n        pass\n")
    search = "    def __init__(\n        self,\n        name: str | None = None,\n        commands=None,\n    ):\n"
    hint = _closest_hint(body, search)
    assert "commands=None" in hint and "command,\n" not in hint


def test_apply_edits_reports_failures_and_keeps_successes(tmp_path):
    (tmp_path / "src").mkdir()
    f = tmp_path / "src" / "m.py"
    f.write_text("a = 1\nb = 2\n", encoding="utf-8")
    errs = _apply_edits(tmp_path, [{"file": "src/m.py", "search": "a = 1", "replace": "a = 10"},
                                   {"file": "src/m.py", "search": "zzz = 9", "replace": "q"}])
    assert len(errs) == 1 and "a = 10" in f.read_text(encoding="utf-8")


def test_module_path_normalisation():
    for m in ("click.termui", "click/termui.py", "src/click/termui.py"):
        assert _module_path(m) == "src/click/termui.py"
