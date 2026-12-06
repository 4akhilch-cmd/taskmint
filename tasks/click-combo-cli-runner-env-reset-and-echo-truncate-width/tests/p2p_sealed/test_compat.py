from __future__ import annotations
import _taskmint_obs as _tm
import re
import sys
import pytest
import click
from click._compat import _ansi_re
from click._compat import strip_ansi
from click._compat import term_len
from click._textwrap import _truncate_visible
ESC = '\x1b'
CLICK_EMITTED = [f'{ESC}[30m', f'{ESC}[37m', f'{ESC}[40m', f'{ESC}[47m', f'{ESC}[38;5;200m', f'{ESC}[48;5;91m', f'{ESC}[38;2;255;12;128m', f'{ESC}[48;2;135;0;175m', f'{ESC}[1m', f'{ESC}[22m', f'{ESC}[4m', f'{ESC}[24m', f'{ESC}[53m', f'{ESC}[55m', f'{ESC}[9m', f'{ESC}[29m', f'{ESC}[0m', f'{ESC}[2J', f'{ESC}[1;1H', f'{ESC}[?25l', f'{ESC}[?25h']
CSI_FOREIGN = [f'{ESC}[38:2:255:0:0m', f'{ESC}[38:5:200m', f'{ESC}[1;38:2::255:0:0m', f'{ESC}[<0;30;40M', f'{ESC}[<0;30;40m', f'{ESC}[?1049h', f'{ESC}[?1049l', f'{ESC}[0 q', f'{ESC}[2 q', f'{ESC}[1;24r', f'{ESC}[3~', f'{ESC}[200~', f'{ESC}[m']
_LEGACY_ANSI_RE = re.compile('\\033\\[[;?0-9]*[a-zA-Z]')

def test_is_jupyter_kernel_output():

    class JupyterKernelFakeStream:
        pass
    JupyterKernelFakeStream.__module__ = 'ipykernel.faked'
    assert click._compat._is_jupyter_kernel_output(stream=JupyterKernelFakeStream())
    _tm.obs(160000, ())

@pytest.mark.parametrize('stream', [None, sys.stdin, sys.stderr, sys.stdout])
@pytest.mark.parametrize(('color', 'expected_override'), [(True, False), (False, True), (None, None)])
@pytest.mark.parametrize(('isatty', 'is_jupyter', 'expected'), [(True, False, False), (False, True, False), (False, False, True)])
def test_should_strip_ansi(monkeypatch, stream, color: bool | None, expected_override: bool | None, isatty: bool, is_jupyter: bool, expected: bool) -> None:
    monkeypatch.setattr(click._compat, 'isatty', lambda x: isatty)
    monkeypatch.setattr(click._compat, '_is_jupyter_kernel_output', lambda x: is_jupyter)
    if expected_override is not None:
        expected = expected_override
    assert click._compat.should_strip_ansi(stream=stream, color=color) == expected
    _tm.obs(160001, ())

@pytest.mark.parametrize('seq', CLICK_EMITTED + CSI_FOREIGN)
def test_strip_ansi_removes_full_sequence(seq):
    _tm.obs(160002, (strip_ansi(seq), strip_ansi(f'a{seq}b'), term_len(f'a{seq}b')))
    _tm.obs(160003, ())

@pytest.mark.parametrize('final', ['m', 'H', 'J', 'A', 'z'])
@pytest.mark.parametrize('params', ['', '0', '1;2', ';', '?25', '0;0;0'])
def test_strip_ansi_is_superset_of_legacy(params, final):
    seq = f'{ESC}[{params}{final}'
    _tm.obs(160004, (_LEGACY_ANSI_RE.fullmatch(seq), strip_ansi(seq), strip_ansi(f'a{seq}b')))
    _tm.obs(160005, ())

@pytest.mark.parametrize(('text', 'expected'), [(f'{ESC}[31mred{ESC}[0m', 'red'), (f'a{ESC}[38:2:1:2:3mb{ESC}[0mc', 'abc'), (f'{ESC}[?25l{ESC}[2Jhidden{ESC}[?25h', 'hidden'), (f'{ESC}[<0;1;1Mclick{ESC}[<0;1;1m', 'click'), (f'{ESC}[1m{ESC}[31mA{ESC}[0m {ESC}[32mB{ESC}[0m', 'A B'), (f'{ESC}[0m{ESC}[1;36mart{ESC}[46;34mÜ', 'artÜ'), (f'ls\r\n{ESC}[00m{ESC}[01;31mfile.zip{ESC}[00m\r\n{ESC}[01;31m', 'ls\r\nfile.zip\r\n'), (f'\t{ESC}[0;35mIP{ESC}[0m\t{ESC}[0;36m192.1.0.2{ESC}[0m', '\tIP\t192.1.0.2'), (f'╒══════╕\n│ {ESC}[1mCell{ESC}[0m │\n╘══════╛', '╒══════╕\n│ Cell │\n╘══════╛'), (f'(╯°□°)╯︵ {ESC}[1m┻━┻{ESC}[0m', '(╯°□°)╯︵ ┻━┻')])
def test_strip_ansi_mixed_content(text, expected):
    _tm.obs(160006, (strip_ansi(text),))
    assert term_len(text) == len(expected)
    _tm.obs(160007, ())

def test_strip_ansi_stops_at_final_byte():
    _tm.obs(160008, (strip_ansi(f'{ESC}[31mX{ESC}[0mY'), strip_ansi(f'{ESC}[1m{ESC}[31mZ'), strip_ansi(f'{ESC}[m;1m')))
    _tm.obs(160009, ())

@pytest.mark.parametrize('text', ['', 'plain text', '100% [done]', 'array[0] = 1', 'a;b;c', '[38;5;200m not an escape', '[0m'])
def test_strip_ansi_leaves_plain_text(text):
    _tm.obs(160010, (strip_ansi(text),))
    assert term_len(text) == len(text)
    _tm.obs(160011, ())

@pytest.mark.parametrize('text', [f'{ESC}', f'{ESC}[', f'{ESC}[31', f'{ESC}[38:2:1', f'{ESC}[0 '])
def test_strip_ansi_leaves_incomplete_sequences(text):
    _tm.obs(160012, (strip_ansi(text),))
    _tm.obs(160013, ())

def test_strip_ansi_is_idempotent():
    text = f'{ESC}[38:2:1:2:3mhi{ESC}[0m {ESC}[<0;1;1mthere{ESC}[?25h'
    once = strip_ansi(text)
    _tm.obs(160014, (once,))
    assert strip_ansi(once) == once
    _tm.obs(160015, ())

@pytest.mark.parametrize(('text', 'visible'), [('', 0), ('plain', 5), (f'{ESC}[31mred{ESC}[0m', 3), (f'{ESC}[38;2;1;2;3mrgb{ESC}[0m', 3), (f'{ESC}[38:2:1:2:3mrgb{ESC}[0m', 3), (f'{ESC}[<0;1;1Mx{ESC}[<0;1;1m', 1), (f'{ESC}[0 qq', 1), (f'{ESC}[?25lvisible{ESC}[?25h', 7), (f'{ESC}[1m{ESC}[4m{ESC}[31mhello{ESC}[0m', 5)])
def test_term_len(text, visible):
    _tm.obs(160016, (term_len(text),))
    _tm.obs(160017, ())

@pytest.mark.parametrize('seq', CLICK_EMITTED + CSI_FOREIGN)
def test_ansi_re_matches_whole_sequence(seq):
    m = _ansi_re.match(seq)
    _tm.obs(160018, (m, m.start()))
    assert m.end() == len(seq)
    _tm.obs(160019, ())

@pytest.mark.parametrize(('text', 'n', 'expected'), [('abcdef', 3, 'abc'), ('abc', 10, 'abc'), ('abc', 0, ''), ('abc', -1, ''), (f'{ESC}[31mabcdef{ESC}[0m', 3, f'{ESC}[31mabc'), (f'{ESC}[38:2:1:2:3mabcdef', 3, f'{ESC}[38:2:1:2:3mabc'), (f'{ESC}[31mabc{ESC}[0m', 3, f'{ESC}[31mabc')])
def test_truncate_visible(text, n, expected):
    out = _truncate_visible(text, n)
    _tm.obs(160020, (out, term_len(out)))
    _tm.obs(160021, ())
