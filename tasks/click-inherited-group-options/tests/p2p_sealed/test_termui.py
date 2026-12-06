import _taskmint_obs as _tm
import contextlib
import gc
import io
import os
import pathlib
import platform
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch
import pytest
import click
import click._termui_impl
from click._compat import WIN
from click._termui_impl import Editor
from click._utils import UNSET
from click.exceptions import BadParameter
from click.exceptions import MissingParameter

class FakeClock:

    def __init__(self):
        self.now = time.time()

    def advance_time(self, seconds=1):
        self.now += seconds

    def time(self):
        return self.now

def _create_progress(length=10, **kwargs):
    progress = click.progressbar(tuple(range(length)))
    for key, value in kwargs.items():
        setattr(progress, key, value)
    return progress

def test_progressbar_strip_regression(runner, monkeypatch):
    label = '    padded line'

    @click.command()
    def cli():
        with _create_progress(label=label) as progress:
            for _ in progress:
                pass
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    _tm.obs(300000, (runner.invoke(cli, [], standalone_mode=False, catch_exceptions=False).output,))
    _tm.obs(300001, ())

def test_progressbar_length_hint(runner, monkeypatch):

    class Hinted:

        def __init__(self, n):
            self.items = list(range(n))

        def __length_hint__(self):
            return len(self.items)

        def __iter__(self):
            return self

        def __next__(self):
            if self.items:
                return self.items.pop()
            else:
                raise StopIteration
        next = __next__

    @click.command()
    def cli():
        with click.progressbar(Hinted(10), label='test') as progress:
            for _ in progress:
                pass
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    result = runner.invoke(cli, [])
    _tm.obs(300002, (result.exception,))
    _tm.obs(300003, ())

def test_progressbar_no_tty(runner, monkeypatch):

    @click.command()
    def cli():
        with _create_progress(label='working') as progress:
            for _ in progress:
                pass
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: False)
    _tm.obs(300004, (runner.invoke(cli, []).output,))
    _tm.obs(300005, ())

def test_progressbar_hidden_manual(runner, monkeypatch):

    @click.command()
    def cli():
        with _create_progress(label='see nothing', hidden=True) as progress:
            for _ in progress:
                pass
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    _tm.obs(300006, (runner.invoke(cli, []).output,))
    _tm.obs(300007, ())

@pytest.mark.parametrize('update_min_steps', [1, 2, 3, 7, 20, 25])
@pytest.mark.parametrize('drive', ['iterate', 'update'])
def test_progressbar_lands_on_final_position(monkeypatch, update_min_steps, drive):
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    stream = io.StringIO()
    if drive == 'iterate':
        with click.progressbar(range(20), show_pos=True, update_min_steps=update_min_steps, file=stream) as bar:
            for _ in bar:
                pass
    else:
        with click.progressbar(length=20, show_pos=True, update_min_steps=update_min_steps, file=stream) as bar:
            for _ in range(20):
                bar.update(1)
    _tm.obs(300008, (bar.pos,))
    assert bar.finished
    _tm.obs(300009, (stream.getvalue(),))
    _tm.obs(300010, ())

@pytest.mark.parametrize('avg, expected', [([], 0.0), ([1, 4], 2.5)])
def test_progressbar_time_per_iteration(runner, avg, expected):
    with _create_progress(2, avg=avg) as progress:
        _tm.obs(300011, (progress.time_per_iteration,))
    _tm.obs(300012, ())

@pytest.mark.parametrize('finished, expected', [(False, 5), (True, 0)])
def test_progressbar_eta(runner, finished, expected):
    with _create_progress(2, finished=finished, avg=[1, 4]) as progress:
        _tm.obs(300013, (progress.eta,))
    _tm.obs(300014, ())

@pytest.mark.parametrize('eta, expected', [(0, '00:00:00'), (30, '00:00:30'), (90, '00:01:30'), (900, '00:15:00'), (9000, '02:30:00'), (99999999999, '1157407d 09:46:39'), (None, '')])
def test_progressbar_format_eta(runner, eta, expected):
    with _create_progress(1, eta_known=eta is not None, avg=[eta]) as progress:
        _tm.obs(300015, (progress.format_eta(),))
    _tm.obs(300016, ())

@pytest.mark.parametrize('pos, length', [(0, 5), (-1, 1), (5, 5), (6, 5), (4, 0)])
def test_progressbar_format_pos(runner, pos, length):
    with _create_progress(length, pos=pos) as progress:
        result = progress.format_pos()
        _tm.obs(300017, (result,))
    _tm.obs(300018, ())

@pytest.mark.parametrize('length, finished, pos, avg, expected', [(8, False, 7, 0, '#######-'), (0, True, 8, 0, '########')])
def test_progressbar_format_bar(runner, length, finished, pos, avg, expected):
    with _create_progress(length, width=8, pos=pos, finished=finished, avg=[avg]) as progress:
        _tm.obs(300019, (progress.format_bar(),))
    _tm.obs(300020, ())

@pytest.mark.parametrize('length, show_percent, show_pos, pos, expected', [(0, True, True, 0, '  [--------]  0/0    0%'), (0, False, True, 0, '  [--------]  0/0'), (0, False, False, 0, '  [--------]'), (0, False, False, 0, '  [--------]'), (8, True, True, 8, '  [########]  8/8  100%')])
def test_progressbar_format_progress_line(runner, length, show_percent, show_pos, pos, expected):
    with _create_progress(length, width=8, show_percent=show_percent, pos=pos, show_pos=show_pos) as progress:
        _tm.obs(300021, (progress.format_progress_line(),))
    _tm.obs(300022, ())

@pytest.mark.parametrize('test_item', ['test', None])
def test_progressbar_format_progress_line_with_show_func(runner, test_item):

    def item_show_func(item):
        return item
    with _create_progress(item_show_func=item_show_func, current_item=test_item) as progress:
        if test_item:
            assert progress.format_progress_line().endswith(test_item)
        else:
            assert progress.format_progress_line().endswith(progress.format_pct())
    _tm.obs(300023, ())

def test_progressbar_init_exceptions(runner):
    with _tm.raises(300024):
        click.progressbar()
    _tm.obs(300025, ())

def test_progressbar_iter_outside_with_exceptions(runner):
    progress = click.progressbar(length=2)
    with _tm.raises(300026):
        iter(progress)
    _tm.obs(300027, ())

def test_progressbar_is_iterator(runner, monkeypatch):

    @click.command()
    def cli():
        with click.progressbar(range(10), label='test') as progress:
            while True:
                try:
                    next(progress)
                except StopIteration:
                    break
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    result = runner.invoke(cli, [])
    _tm.obs(300028, (result.exception,))
    _tm.obs(300029, ())

def test_choices_list_in_prompt(runner, monkeypatch):

    @click.command()
    @click.option('-g', type=click.Choice(['none', 'day', 'week', 'month']), prompt=True)
    def cli_with_choices(g):
        pass

    @click.command()
    @click.option('-g', type=click.Choice(['none', 'day', 'week', 'month']), prompt=True, show_choices=False)
    def cli_without_choices(g):
        pass
    result = runner.invoke(cli_with_choices, [], input='none')
    _tm.obs(300030, (result.exit_code, result.output, result.stdout))
    result = runner.invoke(cli_without_choices, [], input='none')
    _tm.obs(300031, (result.exit_code, result.output, result.stdout))
    _tm.obs(300032, ())

@pytest.mark.parametrize('file_kwargs', [{'mode': 'rt'}, {'mode': 'rb'}, {'lazy': True}])
def test_file_prompt_default_format(runner, file_kwargs):

    @click.command()
    @click.option('-f', default=__file__, prompt='file', type=click.File(**file_kwargs))
    def cli(f):
        click.echo(f.name)
    result = runner.invoke(cli, input='\n')
    _tm.obs(300033, (__file__, result.exit_code, result.output, result.stdout))
    _tm.obs(300034, ())

def test_secho(runner):
    with runner.isolation() as outstreams:
        click.secho(None, nl=False)
        bytes = outstreams[0].getvalue()
        _tm.obs(300035, (bytes,))
    _tm.obs(300036, ())

@pytest.mark.skipif(platform.system() == 'Windows', reason='No style on Windows.')
@pytest.mark.parametrize(('value', 'expect'), [(123, b'\x1b[45m123\x1b[0m'), (b'test', b'test')])
def test_secho_non_text(runner, value, expect):
    with runner.isolation() as (out, _, _):
        click.secho(value, nl=False, color=True, bg='magenta')
        result = out.getvalue()
        _tm.obs(300037, (result,))
    _tm.obs(300038, ())

def test_progressbar_yields_all_items(runner):
    with click.progressbar(range(3)) as progress:
        _tm.obs(300039, (len(list(progress)),))
    _tm.obs(300040, ())

def test_progressbar_update(runner, monkeypatch):
    fake_clock = FakeClock()

    @click.command()
    def cli():
        with click.progressbar(range(4)) as progress:
            for _ in progress:
                fake_clock.advance_time()
                print('')
    monkeypatch.setattr(time, 'time', fake_clock.time)
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    output = runner.invoke(cli, []).output
    lines = [line for line in output.split('\n') if '[' in line]
    _tm.obs(300041, (lines[0], lines[1], lines))
    _tm.obs(300042, ())

def test_progressbar_item_show_func(runner, monkeypatch):

    @click.command()
    def cli():
        with click.progressbar(range(3), item_show_func=lambda x: str(x)) as progress:
            for item in progress:
                click.echo(f' item {item}')
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    lines = runner.invoke(cli).output.splitlines()
    for i, line in enumerate((x for x in lines if 'item' in x)):
        _tm.obs(300043, (i, line))
    _tm.obs(300044, ())

def test_progressbar_update_with_item_show_func(runner, monkeypatch):

    @click.command()
    def cli():
        with click.progressbar(length=6, item_show_func=lambda x: f'Custom {x}') as progress:
            while not progress.finished:
                progress.update(2, progress.pos)
                click.echo()
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    output = runner.invoke(cli, []).output
    lines = [line for line in output.split('\n') if '[' in line]
    _tm.obs(300045, (lines[0], lines[1], lines))
    _tm.obs(300046, ())

def test_progress_bar_update_min_steps(runner):
    bar = _create_progress(update_min_steps=5)
    bar.update(3)
    _tm.obs(300047, (bar._completed_intervals, bar.pos))
    bar.update(2)
    _tm.obs(300048, (bar._completed_intervals, bar.pos))
    _tm.obs(300049, ())

@pytest.mark.parametrize('key_char', ('h', 'H', 'é', 'À', ' ', '字', 'àH', 'àR'))
@pytest.mark.parametrize('echo', [True, False])
@pytest.mark.skipif(not WIN, reason='Tests user-input using the msvcrt module.')
def test_getchar_windows(runner, monkeypatch, key_char, echo):
    monkeypatch.setattr(click._termui_impl.msvcrt, 'getwche', lambda: key_char)
    monkeypatch.setattr(click._termui_impl.msvcrt, 'getwch', lambda: key_char)
    monkeypatch.setattr(click.termui, '_getchar', None)
    _tm.obs(300050, (click.getchar(echo),))
    _tm.obs(300051, ())

@pytest.mark.parametrize('special_key_char, key_char', [('\x00', 'a'), ('\x00', 'b'), ('à', 'c')])
@pytest.mark.skipif(not WIN, reason='Tests special character inputs using the msvcrt module.')
def test_getchar_special_key_windows(runner, monkeypatch, special_key_char, key_char):
    ordered_inputs = [key_char, special_key_char]
    monkeypatch.setattr(click._termui_impl.msvcrt, 'getwch', lambda: ordered_inputs.pop())
    monkeypatch.setattr(click.termui, '_getchar', None)
    _tm.obs(300052, (click.getchar(),))
    _tm.obs(300053, ())

@pytest.mark.parametrize(('key_char', 'exc'), [('\x03', KeyboardInterrupt), ('\x1a', EOFError)])
@pytest.mark.skipif(not WIN, reason='Tests user-input using the msvcrt module.')
def test_getchar_windows_exceptions(runner, monkeypatch, key_char, exc):
    monkeypatch.setattr(click._termui_impl.msvcrt, 'getwch', lambda: key_char)
    monkeypatch.setattr(click.termui, '_getchar', None)
    with _tm.raises(300054):
        click.getchar()
    _tm.obs(300055, ())

@pytest.mark.skipif(WIN, reason='No sed on Windows.')
def test_fast_edit(runner):
    result = click.edit('a\nb', editor="sed -i~ 's/$/Test/'")
    _tm.obs(300056, (result,))
    _tm.obs(300057, ())

@pytest.mark.skipif(WIN, reason='No sed on Windows.')
def test_edit(runner):
    with tempfile.NamedTemporaryFile(mode='w') as named_tempfile:
        named_tempfile.write('a\nb\n')
        named_tempfile.flush()
        result = click.edit(filename=named_tempfile.name, editor="sed -i~ 's/$/Test/'")
        _tm.obs(300058, (result,))
        with open(named_tempfile.name) as reopened_file:
            _tm.obs(300059, (reopened_file.read(),))
    _tm.obs(300060, ())

@pytest.mark.skipif(WIN, reason='No sed on Windows.')
@pytest.mark.parametrize('use_iterable', [False, True], ids=['single', 'iterable'])
def test_edit_pathlib(runner, tmp_path, use_iterable):
    file_path = tmp_path / 'file.txt'
    file_path.write_text('a\nb\n', encoding='UTF-8')
    filename = [file_path] if use_iterable else file_path
    result = click.edit(filename=filename, editor="sed -i~ 's/$/Test/'")
    _tm.obs(300061, (result, file_path.read_text(encoding='UTF-8')))
    _tm.obs(300062, ())

@pytest.mark.parametrize(('editor_cmd', 'filenames', 'expected_args'), [pytest.param('myeditor --wait --flag', ['file1.txt', 'file2.txt'], ['myeditor', '--wait', '--flag', 'file1.txt', 'file2.txt'], id='editor with args'), pytest.param('vi', ['file"; rm -rf / ; echo "'], ['vi', 'file"; rm -rf / ; echo "'], id='shell metacharacters in filename'), pytest.param('"C:\\Program Files\\Sublime Text 3\\sublime_text.exe"', ['f.txt'], ['C:\\Program Files\\Sublime Text 3\\sublime_text.exe', 'f.txt'], id='quoted windows path with spaces'), pytest.param('less -FRSX', ['f.txt'], ['less', '-FRSX', 'f.txt'], id='command with flags'), pytest.param('"my command" --option value arg', ['f.txt'], ['my command', '--option', 'value', 'arg', 'f.txt'], id='quoted command with args'), pytest.param('/usr/bin/vim', ['f.txt'], ['/usr/bin/vim', 'f.txt'], id='unix absolute path'), pytest.param('/Applications/Sublime\\ Text.app/Contents/SharedSupport/bin/subl', ['f.txt'], ['/Applications/Sublime Text.app/Contents/SharedSupport/bin/subl', 'f.txt'], id='escaped space in unix path'), pytest.param('  vim  ', ['f.txt'], ['vim', 'f.txt'], id='leading and trailing whitespace'), pytest.param('vim\tf.txt', [], ['vim', 'f.txt'], id='tab-separated tokens'), pytest.param("'/Applications/My Editor.app/Contents/MacOS/editor'", ['f.txt'], ['/Applications/My Editor.app/Contents/MacOS/editor', 'f.txt'], id='single-quoted path with spaces'), pytest.param('"my editor" --wait --new-window', ['file 1.txt', 'file 2.txt'], ['my editor', '--wait', '--new-window', 'file 1.txt', 'file 2.txt'], id='quoted editor with multiple flags and filenames with spaces'), pytest.param('vim -u NONE -N', ['f.txt'], ['vim', '-u', 'NONE', '-N', 'f.txt'], id='multiple short flags'), pytest.param('editor', ['file"name.txt'], ['editor', 'file"name.txt'], id='filename with double quote'), pytest.param('editor', ["file'name.txt"], ['editor', "file'name.txt"], id='filename with single quote')])
def test_editor_path_normalization(editor_cmd, filenames, expected_args):
    with patch('subprocess.Popen') as mock_popen:
        mock_popen.return_value.wait.return_value = 0
        Editor(editor=editor_cmd).edit_files(filenames)
        mock_popen.assert_called_once()
        args = mock_popen.call_args[1].get('args') or mock_popen.call_args[0][0]
        _tm.obs(300063, (args, mock_popen.call_args[1]))
    _tm.obs(300064, ())

@pytest.mark.skipif(not WIN, reason='Windows-specific editor paths')
@pytest.mark.parametrize(('editor_cmd', 'expected_cmd'), [pytest.param('notepad', ['notepad'], id='plain notepad'), pytest.param('"C:\\Program Files\\Sublime Text 3\\sublime_text.exe" --wait', ['C:\\Program Files\\Sublime Text 3\\sublime_text.exe', '--wait'], id='quoted path with flag')])
def test_editor_windows_path_normalization(editor_cmd, expected_cmd):
    with patch('subprocess.Popen') as mock_popen:
        mock_popen.return_value.wait.return_value = 0
        Editor(editor=editor_cmd).edit_files(['f.txt'])
        args = mock_popen.call_args[1].get('args') or mock_popen.call_args[0][0]
        _tm.obs(300065, (args, mock_popen.call_args[1]))
    _tm.obs(300066, ())

def test_editor_env_passed_through():
    with patch('subprocess.Popen') as mock_popen:
        mock_popen.return_value.wait.return_value = 0
        Editor(editor='vi', env={'MY_VAR': '1'}).edit_files(['f.txt'])
        env = mock_popen.call_args[1].get('env')
        _tm.obs(300067, (env, env['MY_VAR']))
    _tm.obs(300068, ())

def test_editor_failure_exception():
    with patch('subprocess.Popen') as mock_popen:
        mock_popen.return_value.wait.return_value = 1
        with _tm.raises(300069):
            Editor(editor='vi').edit_files(['f.txt'])
    _tm.obs(300070, ())

def test_editor_nonexistent_exception():
    with patch('subprocess.Popen', side_effect=OSError('not found')):
        with _tm.raises(300071):
            Editor(editor='nonexistent').edit_files(['f.txt'])
    _tm.obs(300072, ())

@pytest.mark.parametrize(('pager_env', 'expected_parts'), [pytest.param('cat', ['cat'], id='simple command'), pytest.param('less', ['less'], id='less'), pytest.param('less -FRSX', ['less', '-FRSX'], id='command with flags'), pytest.param('', [], id='empty string'), pytest.param('   ', [], id='whitespace only'), pytest.param('  less  ', ['less'], id='leading and trailing spaces'), pytest.param('less\t-R', ['less', '-R'], id='tab as separator'), pytest.param('"C:\\Program Files\\Git\\usr\\bin\\less.exe"', ['C:\\Program Files\\Git\\usr\\bin\\less.exe'], id='quoted windows path with spaces'), pytest.param('"C:\\Program Files\\Git\\usr\\bin\\less.exe" -R', ['C:\\Program Files\\Git\\usr\\bin\\less.exe', '-R'], id='quoted windows path with flag'), pytest.param("'/usr/local/bin/my pager'", ['/usr/local/bin/my pager'], id='single-quoted path with spaces'), pytest.param('/usr/bin/less', ['/usr/bin/less'], id='unix absolute path'), pytest.param('/usr/bin/my\\ pager', ['/usr/bin/my pager'], id='escaped space in unix path'), pytest.param('C:\\path\\to\\exe /test other\\path', ['C:pathtoexe', '/test', 'otherpath'], id='unquoted backslashes eaten in POSIX mode')])
def test_pager_shlex_split(pager_env, expected_parts):
    _tm.obs(300073, (shlex.split(pager_env),))
    _tm.obs(300074, ())

def _get_real_pager_command() -> str:
    """Return a real pager binary path used to exercise the pipe pager branch.

    ..warning::
        Unix-only for now: ``more.com`` on Windows is interactive and goes
        through ``_tempfilepager`` rather than ``_pipepager``.
    """
    pager_path = shutil.which('cat')
    _tm.obs(300075, (pager_path,))
    return pager_path

def _run_get_pager_file_with_real_pager(monkeypatch, capfd, writer, color=False):
    """Run through the pipe pager backend selected by ``PAGER``."""
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    monkeypatch.setitem(click._termui_impl.os.environ, 'PAGER', _get_real_pager_command())
    with click.get_pager_file(color=color) as pager:
        writer(pager)
    out, err = capfd.readouterr()
    _tm.obs(300076, (err,))
    return out

def _write_pager_from_multiple_sites(pager):
    pager.write('prefix\n')
    click.echo('middle', file=pager)
    pager.write('suffix\n')

@pytest.mark.skipif(WIN, reason='Exercises the pipe pager path; Windows uses _tempfilepager.')
@pytest.mark.parametrize(('writer', 'color', 'expected'), [pytest.param(_write_pager_from_multiple_sites, False, 'prefix\nmiddle\nsuffix\n', id='multiple write sites'), pytest.param(lambda pager: pager.write('hello\n'), False, 'hello\n', id='plain text'), pytest.param(lambda pager: pager.write(click.style('hello', fg='red') + '\n'), False, 'hello\n', id='strip ansi'), pytest.param(lambda pager: pager.write(click.style('hello', fg='red') + '\n'), True, click.style('hello', fg='red') + '\n', id='preserve ansi'), pytest.param(lambda pager: pager.write(''), False, '', id='empty string')])
def test_get_pager_file_with_real_pager_binary_stream(monkeypatch, capfd, writer, color, expected):
    output = _run_get_pager_file_with_real_pager(monkeypatch, capfd, writer, color=color)
    _tm.obs(300077, (output,))
    _tm.obs(300078, ())

@pytest.mark.skipif(WIN, reason='Exercises the pipe pager path; Windows uses _tempfilepager.')
@pytest.mark.parametrize(('color', 'expected'), [pytest.param(False, 'hello\n', id='strip ansi'), pytest.param(True, click.style('hello', fg='red') + '\n', id='preserve ansi')])
def test_echo_via_pager_real_pager_handles_ansi(monkeypatch, capfd, color, expected):
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    monkeypatch.setitem(click._termui_impl.os.environ, 'PAGER', _get_real_pager_command())
    click.echo_via_pager(click.style('hello', fg='red'), color=color)
    out, err = capfd.readouterr()
    _tm.obs(300079, (err, out))
    _tm.obs(300080, ())

@pytest.mark.skipif(WIN, reason='The fake pager is a shell script.')
@pytest.mark.parametrize(('pager_name', 'expected_color'), [pytest.param('less', True, id='less'), pytest.param('less.exe', True, id='less.exe'), pytest.param('LESS.EXE', False, id='upper case stays unmatched on POSIX'), pytest.param('cat', False, id='not less')])
def test_pipepager_less_detection_matches_stem(monkeypatch, tmp_path, pager_name, expected_color):
    fake_pager = tmp_path / pager_name
    fake_pager.write_text('#!/bin/sh\ncat\n', encoding='UTF-8')
    fake_pager.chmod(493)
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    monkeypatch.setitem(click._termui_impl.os.environ, 'PAGER', str(fake_pager))
    monkeypatch.delitem(click._termui_impl.os.environ, 'LESS', raising=False)
    with click.get_pager_file() as pager:
        _tm.obs(300081, (pager.color,))
    _tm.obs(300082, ())

@pytest.mark.skipif(WIN, reason='The fake pager is a shell script.')
def test_pipepager_less_detection_case_insensitive_on_windows(monkeypatch, tmp_path):
    fake_pager = tmp_path / 'LESS.EXE'
    fake_pager.write_text('#!/bin/sh\ncat\n', encoding='UTF-8')
    fake_pager.chmod(493)
    monkeypatch.setattr(click._termui_impl, 'WIN', True)
    monkeypatch.delitem(click._termui_impl.os.environ, 'LESS', raising=False)
    with click._termui_impl._pipepager(fake_pager, []) as (_, color):
        _tm.obs(300083, (color,))
    _tm.obs(300084, ())

class _FakePagerProcess:
    """Stand-in for :class:`subprocess.Popen` recording argv and env without
    launching a process."""

    def __init__(self, argv, *, env=None, **kwargs):
        self.argv = argv
        self.env = env
        self.returncode = 0
        self.stdin = io.StringIO()

    def terminate(self):
        pass

    def wait(self):
        return 0

@pytest.mark.parametrize(('cmd_parts', 'less_env', 'expected_color', 'expected_less'), [pytest.param(['less'], None, True, '-R', id='no flags: inject LESS=-R'), pytest.param(['less', '-R'], None, True, None, id='explicit -R'), pytest.param(['less', '-rX'], None, True, None, id='bundled short flags'), pytest.param(['less'], '-R', True, '-R', id='LESS env var'), pytest.param(['less', '--RAW-CONTROL-CHARS'], None, True, None, id='long option'), pytest.param(['less', '-X'], None, None, None, id='unrelated flag'), pytest.param(['less'], '--prompt=resume', None, '--prompt=resume', id='long option with r substring'), pytest.param(['less', 'README.md'], None, None, None, id='filename with R'), pytest.param(['less', 'requirements.txt'], None, None, None, id='filename with r'), pytest.param(['less', '--', 'README.md'], None, None, None, id='option terminator shields filenames'), pytest.param(['less', '--raw-control-chars=x'], None, None, None, id='long option with value'), pytest.param(['less'], '-R "', True, '-R "', id='unparsable LESS')])
def test_pipepager_less_raw_mode_detection(monkeypatch, cmd_parts, less_env, expected_color, expected_less):
    if less_env is None:
        monkeypatch.delitem(click._termui_impl.os.environ, 'LESS', raising=False)
    else:
        monkeypatch.setitem(click._termui_impl.os.environ, 'LESS', less_env)
    processes: list[_FakePagerProcess] = []

    def fake_popen(*args, **kwargs):
        process = _FakePagerProcess(*args, **kwargs)
        processes.append(process)
        return process
    monkeypatch.setattr(subprocess, 'Popen', fake_popen)
    cmd_path = pathlib.Path('/tests/less')
    with click._termui_impl._pipepager(cmd_path, cmd_parts[1:]) as (_, color):
        pass
    _tm.obs(300085, (color,))
    process, = processes
    if expected_less is None:
        _tm.obs(300086, (process.env,))
    else:
        _tm.obs(300087, (process.env['LESS'],))
    _tm.obs(300088, ())

def test_echo_via_pager_streams_each_write(monkeypatch):
    calls = []

    class RecordingStream(io.StringIO):

        def __init__(self):
            super().__init__()
            self.color = None

        def write(self, s):
            calls.append('write')
            return super().write(s)

        def flush(self):
            calls.append('flush')
    stream = RecordingStream()
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: False)
    monkeypatch.setattr(click._termui_impl, '_default_text_stdout', lambda: stream)

    def generate():
        yield 'a\n'
        yield 'b\n'
        yield 'c\n'
    click.echo_via_pager(generate())
    assert not any((calls[i] == 'write' and calls[i + 1] == 'write' for i in range(len(calls) - 1)))
    assert calls.count('write') == 4
    assert stream.getvalue() == 'a\nb\nc\n\n'
    _tm.obs(300089, ())

def test_get_pager_file_pager_missing_binary_falls_back(monkeypatch, tmp_path):
    pager_out = tmp_path / 'pager_out.txt'
    monkeypatch.setitem(click._termui_impl.os.environ, 'PAGER', 'click-tests-nonexistent-pager-9b3f2')
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    with pager_out.open('w', encoding='utf-8') as text_stream:
        monkeypatch.setattr(click._termui_impl, '_default_text_stdout', lambda: text_stream)
        with click.get_pager_file() as pager:
            pager.write('hello\n')
    _tm.obs(300090, (pager_out.read_text(encoding='utf-8'),))
    _tm.obs(300091, ())

def test_get_pager_file_pager_unset_falls_back_when_no_default(monkeypatch, tmp_path):
    pager_out = tmp_path / 'pager_out.txt'
    monkeypatch.delitem(click._termui_impl.os.environ, 'PAGER', raising=False)
    monkeypatch.delitem(click._termui_impl.os.environ, 'TERM', raising=False)
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    monkeypatch.setattr(shutil, 'which', lambda _name: None)
    with pager_out.open('w', encoding='utf-8') as text_stream:
        monkeypatch.setattr(click._termui_impl, '_default_text_stdout', lambda: text_stream)
        with click.get_pager_file() as pager:
            pager.write('hello\n')
    _tm.obs(300092, (pager_out.read_text(encoding='utf-8'),))
    _tm.obs(300093, ())

def test_get_pager_file_missing_pager_keeps_borrowed_stream_open(monkeypatch):
    buffer = io.BytesIO()
    stream = io.TextIOWrapper(buffer, encoding='utf-8')
    monkeypatch.setitem(click._termui_impl.os.environ, 'PAGER', 'click-tests-nonexistent-pager-9b3f2')
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    monkeypatch.setattr(click._termui_impl, '_default_text_stdout', lambda: stream)
    with click.get_pager_file() as pager:
        pager.write('hello\n')
    del pager
    gc.collect()
    assert not buffer.closed
    assert not stream.closed
    _tm.obs(300094, (buffer.getvalue(),))
    _tm.obs(300095, ())

def test_echo_via_pager_tty_pager_missing(runner, monkeypatch):
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    monkeypatch.setitem(click._termui_impl.os.environ, 'PAGER', 'click-tests-nonexistent-pager-9b3f2')

    @click.command()
    def cli():
        click.echo_via_pager('Hello, Click!')
    result = runner.invoke(cli)
    assert not result.exception
    _tm.obs(300096, (result.exit_code, result.output, result.stdout))
    _tm.obs(300097, ())

@pytest.mark.parametrize(('color', 'expected'), [pytest.param(False, 'hello\n', id='strip ansi'), pytest.param(True, click.style('hello', fg='red') + '\n', id='preserve ansi')])
def test_get_pager_file_nullpager_wraps_textio_stream(monkeypatch, tmp_path, color, expected):
    pager_out = tmp_path / 'pager_out.txt'
    with pager_out.open('w', encoding='utf-8') as text_stream:
        monkeypatch.setattr(click._termui_impl, '_default_text_stdout', lambda: text_stream)
        monkeypatch.setattr(click._termui_impl, 'isatty', lambda stream: stream is not sys.stdin)
        with click.get_pager_file(color=color) as pager:
            pager.write(click.style('hello', fg='red') + '\n')
    _tm.obs(300098, (pager_out.read_text(encoding='utf-8'),))
    _tm.obs(300099, ())

def test_get_pager_file_nullpager_keeps_stringio_stream(monkeypatch):
    stream = io.StringIO()
    monkeypatch.setattr(sys, 'stdout', None)
    monkeypatch.setattr(click._termui_impl, 'StringIO', lambda: stream)
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: False)
    with click.get_pager_file(color=False) as pager:
        pager.write(click.style('hello', fg='red'))
    assert not stream.closed
    _tm.obs(300100, (stream.getvalue(),))
    _tm.obs(300101, ())

def test_get_pager_file_flushes_stream_on_exception(monkeypatch):

    class FlushableTextStream(io.StringIO):

        def __init__(self):
            super().__init__()
            self.flush_calls = 0

        def flush(self):
            self.flush_calls += 1
    stream = FlushableTextStream()

    @contextlib.contextmanager
    def pager_contextmanager(color=None):
        yield (stream, False)
    monkeypatch.setattr(click._termui_impl, '_pager_contextmanager', pager_contextmanager)
    with _tm.raises(300102):
        with click.get_pager_file() as pager:
            pager.write('partial')
            raise RuntimeError('boom')
    _tm.obs(300103, (stream.flush_calls, stream.getvalue()))
    _tm.obs(300104, ())

def test_get_pager_file_close_does_not_close_borrowed_stream(monkeypatch):
    stream = io.StringIO()
    monkeypatch.setattr(click._termui_impl, '_default_text_stdout', lambda: stream)
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    monkeypatch.setitem(click._termui_impl.os.environ, 'PAGER', 'click-tests-nonexistent-pager-9b3f2')
    with click.get_pager_file() as pager:
        pager.write('hello\n')
        pager.close()
        assert not stream.closed
    assert not stream.closed
    _tm.obs(300105, (stream.getvalue(),))
    _tm.obs(300106, ())

def _force_tempfile_pager(monkeypatch, pager_cmd='cat'):
    """Route ``get_pager_file`` through the ``_tempfilepager`` backend.

    That backend is only reachable on Windows, so the platform flag and the tty
    probes are faked to exercise it from any runner.

    ``PAGER`` is set to the bare command name, not to the path :func:`shutil.which`
    resolves it to. ``_pager_contextmanager()`` splits ``PAGER`` with
    :func:`shlex.split` in POSIX mode, where a Windows path loses its backslashes and
    splits on the space in ``C:\\Program Files``, leaving a command that resolves to
    nothing. Click resolves the bare name itself.
    """
    cmd = shlex.split(pager_cmd)[0]
    _tm.obs(300107, (shutil.which(cmd),))
    monkeypatch.setattr(click._termui_impl, 'isatty', lambda _: True)
    monkeypatch.setattr(click._termui_impl, 'WIN', True)
    monkeypatch.setitem(click._termui_impl.os.environ, 'PAGER', pager_cmd)

def _page_with_get_pager_file():
    with click.get_pager_file() as pager:
        pager.write('hello\n')

def _page_with_echo_via_pager():
    click.echo_via_pager('hello')

@pytest.mark.skipif(shutil.which('cat') is None, reason='cat not available')
@pytest.mark.parametrize('page', [pytest.param(_page_with_get_pager_file, id='get_pager_file'), pytest.param(_page_with_echo_via_pager, id='echo_via_pager')])
def test_tempfile_pager_accepts_text(monkeypatch, capfd, page):
    _force_tempfile_pager(monkeypatch)
    page()
    out, err = capfd.readouterr()
    _tm.obs(300108, (err, out))
    _tm.obs(300109, ())

@pytest.mark.skipif(shutil.which('cat') is None, reason='cat not available')
@pytest.mark.parametrize(('color', 'expected'), [pytest.param(False, 'hello\n', id='strip ansi'), pytest.param(True, click.style('hello', fg='red') + '\n', id='preserve ansi')])
def test_tempfile_pager_handles_ansi(monkeypatch, capfd, color, expected):
    _force_tempfile_pager(monkeypatch)
    click.echo_via_pager(click.style('hello', fg='red'), color=color)
    out, err = capfd.readouterr()
    _tm.obs(300110, (err, out))
    _tm.obs(300111, ())

@pytest.mark.skipif(shutil.which('head') is None, reason='head not available')
def test_tempfile_pager_passes_pager_params(monkeypatch, capfd):
    _force_tempfile_pager(monkeypatch, pager_cmd='head -n 1')
    click.echo_via_pager('line one\nline two\n')
    out, err = capfd.readouterr()
    _tm.obs(300112, (err, out))
    _tm.obs(300113, ())

@pytest.mark.skipif(shutil.which('cat') is None, reason='cat not available')
def test_tempfile_pager_closes_file_before_unlink(monkeypatch):
    _force_tempfile_pager(monkeypatch)
    temp_files = []
    real_named_temporary_file = tempfile.NamedTemporaryFile

    def record(*args, **kwargs):
        f = real_named_temporary_file(*args, **kwargs)
        temp_files.append(f)
        return f
    monkeypatch.setattr(tempfile, 'NamedTemporaryFile', record)
    closed_at_unlink = []
    real_unlink = os.unlink

    def spy_unlink(path, **kwargs):
        closed_at_unlink.append([f.closed for f in temp_files])
        return real_unlink(path, **kwargs)
    monkeypatch.setattr(os, 'unlink', spy_unlink)
    try:
        with _tm.raises(300114):
            with click.get_pager_file():
                raise RuntimeError('boom')
    finally:
        for f in temp_files:
            if not f.closed:
                f.close()
    assert temp_files, 'the temp file pager backend was not used'
    _tm.obs(300115, (closed_at_unlink,))
    _tm.obs(300116, ())

def test_editor_unclosed_quote():
    with _tm.raises(300117):
        Editor(editor='"unclosed').edit_files(['f.txt'])
    _tm.obs(300118, ())

@pytest.mark.parametrize(('prompt_required', 'required', 'args', 'expect'), [(True, False, None, 'prompt'), (True, False, ['-v'], "Option '-v' requires an argument."), (False, True, None, 'prompt'), (False, True, ['-v'], 'prompt')])
def test_prompt_required_with_required(runner, prompt_required, required, args, expect):

    @click.command()
    @click.option('-v', prompt=True, prompt_required=prompt_required, required=required)
    def cli(v):
        click.echo(str(v))
    result = runner.invoke(cli, args, input='prompt')
    _tm.obs(300119, (result.exit_code, result.output, result.stdout))
    _tm.obs(300120, ())

@pytest.mark.parametrize(('args', 'expect'), [pytest.param(None, None, id='no flag'), pytest.param(['-v', 'value'], 'value', id='short sep value'), pytest.param(['--value', 'value'], 'value', id='long sep value'), pytest.param(['-vvalue'], 'value', id='short join value'), pytest.param(['--value=value'], 'value', id='long join value'), pytest.param(['-v'], 'prompt', id='short no value'), pytest.param(['--value'], 'prompt', id='long no value'), pytest.param(['-v', '-o', '42'], ('prompt', '42'), id='no value opt')])
def test_prompt_required_false(runner, args, expect):

    @click.command()
    @click.option('-v', '--value', prompt=True, prompt_required=False)
    @click.option('-o')
    def cli(value, o):
        if o is not None:
            return (value, o)
        return value
    result = runner.invoke(cli, args=args, input='prompt', standalone_mode=False)
    _tm.obs(300121, (result.exception, result.return_value))
    _tm.obs(300122, ())

@pytest.mark.parametrize(('prompt', 'input', 'default', 'expect'), [(True, 'password\npassword', None, 'password'), ('Confirm Password', 'password\npassword\n', None, 'password'), (True, '\n\n', '', ''), (False, None, None, None)])
def test_confirmation_prompt(runner, prompt, input, default, expect):

    @click.command()
    @click.option('--password', prompt=prompt, hide_input=True, default=default, confirmation_prompt=prompt)
    def cli(password):
        return password
    result = runner.invoke(cli, input=input, standalone_mode=False)
    _tm.obs(300123, (result.exception, result.return_value))
    if prompt == 'Confirm Password':
        _tm.obs(300124, (result.exit_code, result.output, result.stdout))
    _tm.obs(300125, ())

@pytest.mark.parametrize(('call', 'user_input', 'color', 'expect'), [pytest.param(lambda: click.confirm(click.style('Hello World!', fg='green')), 'y', False, 'Hello World! [y/N]: y\n', id='confirm-no-color'), pytest.param(lambda: click.confirm(click.style('Hello World!', fg='green')), 'y', True, '\x1b[32mHello World!\x1b[0m [y/N]: y\n', id='confirm-color'), pytest.param(lambda: click.prompt(click.style('Name', fg='green')), 'Bob', False, 'Name: Bob\n', id='prompt-no-color'), pytest.param(lambda: click.prompt(click.style('Name', fg='green')), 'Bob', True, '\x1b[32mName\x1b[0m: Bob\n', id='prompt-color')])
def test_prompt_and_confirm_ansi_respects_color(runner, call, user_input, color, expect):

    @click.command()
    def cli():
        call()
    result = runner.invoke(cli, input=user_input, color=color)
    _tm.obs(300126, (result.exit_code, result.output, result.stdout))
    _tm.obs(300127, ())

def test_false_show_default_cause_no_default_display_in_prompt(runner):

    @click.command()
    @click.option('--arg1', show_default=False, prompt=True, default='my-default-value')
    def cmd(arg1):
        pass
    result = runner.invoke(cmd, input='my-input', standalone_mode=False)
    _tm.obs(300128, (result.exit_code, result.output, result.stdout))
    _tm.obs(300129, ())

@pytest.mark.parametrize(('show_default', 'default', 'user_input', 'in_prompt', 'not_in_prompt'), [('custom', 'actual', '\n', '(custom)', 'actual'), ('custom label', 'actual', '\n', '(custom label)', 'actual'), ('∞', '0', '\n', '(∞)', None), ('unlimited', 42, '\n', '(unlimited)', '42'), ('computed at runtime', None, 'value\n', '(computed at runtime)', None), ('computed at runtime', UNSET, 'value\n', '(computed at runtime)', None), ('', 'actual', '\n', None, 'actual')], ids=['simple-string', 'string-with-spaces', 'unicode', 'numeric-default', 'default-is-none', 'default-is-unset', 'empty-string-is-falsy'])
def test_string_show_default_in_prompt(runner, show_default, default, user_input, in_prompt, not_in_prompt):
    option_kwargs = {'show_default': show_default, 'prompt': True}
    if default is not UNSET:
        option_kwargs['default'] = default

    @click.command()
    @click.option('--arg1', **option_kwargs)
    def cmd(arg1):
        click.echo(arg1)
    result = runner.invoke(cmd, input=user_input, standalone_mode=False)
    prompt_line = result.output.split('\n')[0]
    if in_prompt is not None:
        _tm.obs(300130, (prompt_line,))
    if not_in_prompt is not None:
        _tm.obs(300131, (prompt_line,))
    _tm.obs(300132, ())
REPEAT = object()
'Sentinel value to indicate that the prompt is expected to be repeated.\n\nI.e. the value provided by the user is not satisfactory and need to be re-prompted.\n'
INVALID = object()
'Sentinel value to indicate that the prompt is expected to be invalid.\n\nOn invalid input, Click will output an error message and re-prompt the user.\n'
BOOLEAN_FLAG_PROMPT_CASES = [({'prompt': True}, [], '[y/N]', 'y', True), ({'prompt': True}, [], '[y/N]', 'n', False), ({'prompt': True}, [], '[y/N]', '', False), ({'prompt': True, 'default': True}, [], '[Y/n]', '', True), ({'prompt': True, 'default': True}, [], '[Y/n]', 'y', True), ({'prompt': True, 'default': True}, [], '[Y/n]', 'n', False), ({'prompt': True, 'default': False}, [], '[y/N]', '', False), ({'prompt': True, 'default': False}, [], '[y/N]', 'y', True), ({'prompt': True, 'default': False}, [], '[y/N]', 'n', False), ({'prompt': True, 'default': None}, [], '[y/n]', 'y', True), ({'prompt': True, 'default': None}, [], '[y/n]', 'n', False), ({'prompt': True, 'default': 'foo'}, [], '[Y/n]', '', True), ({'prompt': True, 'default': 'foo'}, [], '[Y/n]', 'y', True), ({'prompt': True, 'default': 'foo'}, [], '[Y/n]', 'n', False), ({'required': True}, [], None, None, MissingParameter), ({'required': True, 'default': True}, [], None, None, True), ({'required': True, 'default': False}, [], None, None, False), ({'required': True, 'default': None}, [], None, None, None), ({'required': True, 'default': 'on'}, [], None, None, True), ({'required': True, 'default': 'off'}, [], None, None, False), ({'required': True, 'default': 'foo'}, [], None, None, BadParameter), ({'prompt': True}, ['--flag'], None, None, True), ({'prompt': True}, ['--no-flag'], None, None, False), ({'prompt': True, 'default': None}, ['--flag'], None, None, True), ({'prompt': True, 'default': None}, ['--no-flag'], None, None, False), ({'prompt': True, 'default': True}, ['--flag'], None, None, True), ({'prompt': True, 'default': True}, ['--no-flag'], None, None, False), ({'prompt': True, 'default': False}, ['--flag'], None, None, True), ({'prompt': True, 'default': False}, ['--no-flag'], None, None, False), ({'prompt': True, 'default': 'foo'}, ['--flag'], None, None, True), ({'prompt': True, 'default': 'foo'}, ['--no-flag'], None, None, False), ({'required': True}, ['--flag'], None, None, True), ({'required': True}, ['--no-flag'], None, None, False), ({'required': True, 'default': None}, ['--flag'], None, None, True), ({'required': True, 'default': None}, ['--no-flag'], None, None, False), ({'required': True, 'default': True}, ['--flag'], None, None, True), ({'required': True, 'default': True}, ['--no-flag'], None, None, False), ({'required': True, 'default': False}, ['--flag'], None, None, True), ({'required': True, 'default': False}, ['--no-flag'], None, None, False), ({'required': True, 'default': 'foo'}, ['--flag'], None, None, True), ({'required': True, 'default': 'foo'}, ['--no-flag'], None, None, False)]
FLAG_VALUE_PROMPT_CASES = [({'prompt': True}, [], '', '', REPEAT), ({'prompt': True}, [], '', 'y', 'y'), ({'prompt': True}, [], '', 'n', 'n'), ({'prompt': True}, [], '', 'foo', 'foo'), ({'prompt': True, 'flag_value': True}, [], '[y/N]', '', False), ({'prompt': True, 'flag_value': True}, [], '[y/N]', 'y', True), ({'prompt': True, 'flag_value': True}, [], '[y/N]', 'n', False), ({'prompt': True, 'flag_value': False}, [], '[y/N]', '', False), ({'prompt': True, 'flag_value': False}, [], '[y/N]', 'y', True), ({'prompt': True, 'flag_value': False}, [], '[y/N]', 'n', False), ({'prompt': True, 'flag_value': None}, [], '', '', REPEAT), ({'prompt': True, 'flag_value': None}, [], '', 'y', 'y'), ({'prompt': True, 'flag_value': None}, [], '', 'n', 'n'), ({'prompt': True, 'flag_value': 'foo'}, [], '', '', REPEAT), ({'prompt': True, 'flag_value': 'foo'}, [], '', 'y', 'y'), ({'prompt': True, 'flag_value': 'foo'}, [], '', 'n', 'n'), ({'prompt': True, 'default': True, 'flag_value': True}, [], '[Y/n]', '', True), ({'prompt': True, 'default': True, 'flag_value': True}, [], '[Y/n]', 'y', True), ({'prompt': True, 'default': True, 'flag_value': True}, [], '[Y/n]', 'n', False), ({'prompt': True, 'default': True, 'flag_value': False}, [], '[Y/n]', '', True), ({'prompt': True, 'default': True, 'flag_value': False}, [], '[Y/n]', 'y', True), ({'prompt': True, 'default': True, 'flag_value': False}, [], '[Y/n]', 'n', False), ({'prompt': True, 'default': False, 'flag_value': True}, [], '[y/N]', '', False), ({'prompt': True, 'default': False, 'flag_value': True}, [], '[y/N]', 'y', True), ({'prompt': True, 'default': False, 'flag_value': True}, [], '[y/N]', 'n', False), ({'prompt': True, 'default': False, 'flag_value': False}, [], '[y/N]', '', False), ({'prompt': True, 'default': False, 'flag_value': False}, [], '[y/N]', 'y', True), ({'prompt': True, 'default': False, 'flag_value': False}, [], '[y/N]', 'n', False), ({'prompt': True, 'default': None, 'flag_value': True}, [], '[y/n]', '', INVALID), ({'prompt': True, 'default': None, 'flag_value': True}, [], '[y/n]', 'y', True), ({'prompt': True, 'default': None, 'flag_value': True}, [], '[y/n]', 'n', False), ({'prompt': True, 'default': None, 'flag_value': False}, [], '[y/n]', '', INVALID), ({'prompt': True, 'default': None, 'flag_value': False}, [], '[y/n]', 'y', True), ({'prompt': True, 'default': None, 'flag_value': False}, [], '[y/n]', 'n', False), ({'prompt': True, 'default': True, 'flag_value': None}, [], '', '', REPEAT), ({'prompt': True, 'default': True, 'flag_value': None}, [], '', 'y', 'y'), ({'prompt': True, 'default': True, 'flag_value': None}, [], '', 'n', 'n'), ({'prompt': True, 'default': False, 'flag_value': None}, [], '[False]', '', 'False'), ({'prompt': True, 'default': False, 'flag_value': None}, [], '[False]', 'y', 'y'), ({'prompt': True, 'default': False, 'flag_value': None}, [], '[False]', 'n', 'n'), ({'prompt': True, 'default': None, 'flag_value': None}, [], '', '', REPEAT), ({'prompt': True, 'default': None, 'flag_value': None}, [], '', 'y', 'y'), ({'prompt': True, 'default': None, 'flag_value': None}, [], '', 'n', 'n')]

@pytest.mark.parametrize(('opt_decls', 'opt_params', 'args', 'prompt', 'input', 'expected'), [('--flag/--no-flag', *case_params) for case_params in BOOLEAN_FLAG_PROMPT_CASES] + [('--flag', *case_params) for case_params in FLAG_VALUE_PROMPT_CASES])
def test_flag_value_prompt(runner, opt_decls, opt_params, args, prompt, input, expected):

    @click.command()
    @click.option(opt_decls, **opt_params)
    def cli(flag):
        click.echo(repr(flag))
    invoke_options = {'standalone_mode': False}
    if input is not None:
        assert isinstance(input, str)
        invoke_options['input'] = f'{input}\n'
    result = runner.invoke(cli, args, **invoke_options)
    if expected in (MissingParameter, BadParameter):
        assert isinstance(result.exception, expected)
        assert not result.output
        _tm.obs(300133, (result.exit_code, result.output, result.stdout))
    else:
        expected_output = ''
        if prompt is not None:
            assert isinstance(prompt, str)
            expected_prompt = f'Flag {prompt}: ' if prompt else 'Flag: '
            assert isinstance(input, str)
            expected_output += f'{expected_prompt}{input}\n'
            if expected is INVALID:
                expected_output += 'Error: invalid input\n'
            if expected in (REPEAT, INVALID):
                expected_output += expected_prompt
        if expected not in (REPEAT, INVALID):
            expected_output += f'{expected!r}\n'
        assert result.output == expected_output
        assert not result.stderr
        assert result.exit_code == 0 if expected not in (REPEAT, INVALID) else 1
    _tm.obs(300134, ())

class _CustomTypeNoValue(click.ParamType):
    name = 'custom'

    def convert(self, value, param, ctx):
        if len(value) < 4:
            self.fail('Password must be at least 4 characters', param, ctx)
        return value

class _CustomTypeWithRawValue(click.ParamType):
    name = 'custom_raw'

    def convert(self, value, param, ctx):
        if value == 'bad':
            self.fail(f'rejected: {value}', param, ctx)
        return value

class _PasswordLengthType(click.ParamType):
    """A password validator that puts the typed value, unquoted, in its error
    message.
    """
    name = 'password'

    def convert(self, value, param, ctx):
        if len(value) < 10:
            self.fail(f'{value} is too short', param, ctx)
        return value

class _MixedQuotedAndRawType(click.ParamType):
    """Custom type that mentions the user input both quoted (built-in
    pattern) and raw within the same message.
    """
    name = 'mixed'

    def convert(self, value, param, ctx):
        self.fail(f'got {value!r} which is the same as {value}', param, ctx)

class _StaticMessageType(click.ParamType):
    """Custom type whose error message never references the value."""
    name = 'static'

    def convert(self, value, param, ctx):
        self.fail('Authentication failed for this account', param, ctx)

class _RejectAllRawType(click.ParamType):
    """Always rejects, with the raw value (unquoted) in the message."""
    name = 'reject_all_raw'

    def convert(self, value, param, ctx):
        self.fail(f'rejected: {value}', param, ctx)

class _MultiRawType(click.ParamType):
    """Mentions the raw value multiple times in the same message."""
    name = 'multi_raw'

    def convert(self, value, param, ctx):
        self.fail(f'got {value} but {value} is bad', param, ctx)

class _MultiReprType(click.ParamType):
    """Mentions ``repr(value)`` multiple times in the same message."""
    name = 'multi_repr'

    def convert(self, value, param, ctx):
        self.fail(f'got {value!r} and {value!r}', param, ctx)

class _ApostropheReprType(click.ParamType):
    """Custom type whose ``repr(value)`` switches to double quotes when
    the value itself contains a single quote.
    """
    name = 'apostrophe_repr'

    def convert(self, value, param, ctx):
        self.fail(f'rejected {value!r}', param, ctx)

@pytest.mark.parametrize(('type', 'user_input', 'expected_fragment', 'unexpected_fragment'), [pytest.param(click.INT, 'bad', "'***' is not a valid integer", 'bad', id='builtin-int-masks-repr-value'), pytest.param(_CustomTypeNoValue(), 'bad', 'Password must be at least 4 characters', None, id='custom-no-value-shows-message'), pytest.param(_CustomTypeWithRawValue(), 'bad', "rejected: '***'", 'bad', id='custom-raw-value-masked'), pytest.param(_PasswordLengthType(), 'PASSWORD', "'***' is too short", 'PASSWORD', id='unquoted-custom-message-should-mask-not-fallback'), pytest.param(_MixedQuotedAndRawType(), 'leakybits', "got '***' which is the same as '***'", 'leakybits', id='mixed-quoted-and-raw-both-masked-at-source'), pytest.param(click.IntRange(min=10, max=99), '1', 'is not in the range', None, id='intrange-numeric-substring-not-masked'), pytest.param(_StaticMessageType(), 'ent', 'Authentication failed for this account', None, id='partial-word-match-not-masked'), pytest.param(_RejectAllRawType(), 'secret', "rejected: '***'", 'secret', id='raw-value-should-be-masked-not-fallback'), pytest.param(_MultiRawType(), 'secret', "got '***' but '***' is bad", 'secret', id='multi-occurrence-raw-mask-all'), pytest.param(_MultiReprType(), 'secret', "got '***' and '***'", 'secret', id='multi-occurrence-repr-mask-all'), pytest.param(_PasswordLengthType(), 'a.b*c+', "'***' is too short", 'a.b*c+', id='regex-special-chars-must-be-escaped'), pytest.param(_PasswordLengthType(), 'пароль', "'***' is too short", 'пароль', id='unicode-value-masked'), pytest.param(_ApostropheReprType(), "it's", "rejected '***'", "it's", id='apostrophe-in-value-uses-double-quote-repr'), pytest.param(_MixedQuotedAndRawType(), 'leakybits', "got '***' which is the same as '***'", 'leakybits', id='mixed-quoted-and-raw-mask-both')])
def test_hide_input_error_message(runner, type, user_input, expected_fragment, unexpected_fragment):

    @click.command()
    @click.option('--password', prompt=True, hide_input=True, type=type)
    def cli(password):
        click.echo(password)
    result = runner.invoke(cli, input=user_input)
    _tm.obs(300135, (result.exit_code, result.output, result.stdout))
    if unexpected_fragment is not None:
        _tm.obs(300136, (result.exit_code, result.output, result.stdout))
    _tm.obs(300137, ())

def test_hide_input_confirmation_prompt_mismatch_unaffected(runner):

    @click.command()
    @click.option('--password', prompt=True, confirmation_prompt=True, hide_input=True)
    def cli(password):
        click.echo(f'got: {password}')
    result = runner.invoke(cli, input='firstone\nsecondone\nfinalone\nfinalone\n')
    _tm.obs(300138, (result.exit_code, result.output, result.stdout))
    _tm.obs(300139, ())

def test_hide_input_value_never_leaks_when_err_true(runner):

    @click.command()
    def cli():
        value = click.prompt('Password', hide_input=True, type=_PasswordLengthType(), err=True)
        click.echo(value)
    result = runner.invoke(cli, input='leaky\n', mix_stderr=False)
    _tm.obs(300140, (result.stderr, result.exit_code, result.output, result.stdout))
    _tm.obs(300141, ())
