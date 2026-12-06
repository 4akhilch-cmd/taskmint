import _taskmint_obs as _tm
import os
import pathlib
import platform
import subprocess
import sys
import tempfile
import typing as t
import pytest
import click

def test_path_dash_no_byteswarning():
    program = "import click\nconvert = click.Path(allow_dash=True).convert\nfor value in ('-', '', b'-', b''):\n    convert(value, None, None)\n"
    result = subprocess.run([sys.executable, '-bb', '-c', program], capture_output=True, text=True)
    _tm.obs(380000, (result.returncode, result.stderr))
    _tm.obs(380001, ())

def _symlinks_supported():
    with tempfile.TemporaryDirectory(prefix='click-pytest-') as tempdir:
        target = os.path.join(tempdir, 'target')
        open(target, 'w').close()
        link = os.path.join(tempdir, 'link')
        try:
            os.symlink(target, link)
            return True
        except OSError:
            return False

@pytest.mark.skipif(not _symlinks_supported(), reason="The current OS or FS doesn't support symlinks.")
def test_path_resolve_symlink(tmp_path, runner):
    test_file = tmp_path / 'file'
    test_file_str = os.fspath(test_file)
    test_file.write_text('')
    path_type = click.Path(resolve_path=True)
    param = click.Argument(['a'], type=path_type)
    ctx = click.Context(click.Command('cli', params=[param]))
    test_dir = tmp_path / 'dir'
    test_dir.mkdir()
    abs_link = test_dir / 'abs'
    abs_link.symlink_to(test_file)
    abs_rv = path_type.convert(os.fspath(abs_link), param, ctx)
    assert abs_rv == test_file_str
    rel_link = test_dir / 'rel'
    rel_link.symlink_to(pathlib.Path('..') / 'file')
    rel_rv = path_type.convert(os.fspath(rel_link), param, ctx)
    assert rel_rv == test_file_str
    _tm.obs(380002, ())

def _non_utf8_filenames_supported():
    with tempfile.TemporaryDirectory(prefix='click-pytest-') as tempdir:
        try:
            f = open(os.path.join(tempdir, '\udcff'), 'w')
        except OSError:
            return False
        f.close()
        return True

@pytest.mark.skipif(not _non_utf8_filenames_supported(), reason="The current OS or FS doesn't support non-UTF-8 filenames.")
def test_path_surrogates(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    type = click.Path(exists=True)
    path = pathlib.Path('\udcff')
    with _tm.raises(380003):
        type.convert(path, None, None)
    type = click.Path(file_okay=False)
    path.touch()
    with _tm.raises(380004):
        type.convert(path, None, None)
    path.unlink()
    type = click.Path(dir_okay=False)
    path.mkdir()
    with _tm.raises(380005):
        type.convert(path, None, None)
    path.rmdir()

    def no_access(*args, **kwargs):
        """Test environments may be running as root, so we have to fake the result of
        the access tests that use os.access
        """
        p = args[0]
        assert p == path, f'unexpected os.access call on file not under test: {p!r}'
        return False
    path.touch()
    type = click.Path(readable=True)
    with _tm.raises(380006):
        with monkeypatch.context() as m:
            m.setattr(os, 'access', no_access)
            type.convert(path, None, None)
    type = click.Path(readable=False, writable=True)
    with _tm.raises(380007):
        with monkeypatch.context() as m:
            m.setattr(os, 'access', no_access)
            type.convert(path, None, None)
    type = click.Path(readable=False, executable=True)
    with _tm.raises(380008):
        with monkeypatch.context() as m:
            m.setattr(os, 'access', no_access)
            type.convert(path, None, None)
    path.unlink()
    _tm.obs(380009, ())

def _non_utf8_filenames_supported():
    with tempfile.TemporaryDirectory(prefix='click-pytest-') as tempdir:
        try:
            f = open(os.path.join(tempdir, '\udcff'), 'w')
        except OSError:
            return False
        f.close()
        return True

@pytest.mark.skipif(platform.system() == 'Windows', reason='Filepath syntax differences.')
def test_invalid_path_with_esc_sequence():
    with _tm.raises(380010) as exc_info:
        with tempfile.TemporaryDirectory(prefix='my\ndir') as tempdir:
            click.Path(dir_okay=False).convert(tempdir, None, None)
    _tm.obs(380011, (exc_info.value.message,))
    _tm.obs(380012, ())

@pytest.mark.parametrize(('cls', 'expect'), [(None, 'a/b/c.txt'), (str, 'a/b/c.txt'), (bytes, b'a/b/c.txt'), (pathlib.Path, pathlib.Path('a', 'b', 'c.txt'))])
def test_path_type(runner, cls, expect):
    cli = click.Command('cli', params=[click.Argument(['p'], type=click.Path(path_type=cls))], callback=lambda p: p)
    result = runner.invoke(cli, ['a/b/c.txt'], standalone_mode=False)
    assert result.exception is None
    assert result.return_value == expect
    _tm.obs(380013, ())

def test_path_converted_type_parameter_at_runtime():
    assert t.get_args(click.Path[pathlib.Path]) == (pathlib.Path,)
    _tm.obs(380014, ())
