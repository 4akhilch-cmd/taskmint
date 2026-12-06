import _taskmint_obs as _tm
import os
import pathlib
import stat
import pytest
import click
from click._compat import WIN

def test_open_file(runner, tmp_path):

    @click.command()
    @click.argument('filename')
    def cli(filename):
        with click.open_file(filename) as f:
            click.echo(f.read())
        click.echo('meep')
    hello = tmp_path / 'hello.txt'
    hello.write_text('Cool stuff')
    result = runner.invoke(cli, [str(hello)])
    _tm.obs(490000, (result.exception, result.output))
    result = runner.invoke(cli, ['-'], input='foobar')
    _tm.obs(490001, (result.exception, result.output))
    _tm.obs(490002, ())

def test_open_file_pathlib_dash(runner):

    @click.command()
    @click.argument('filename', type=click.Path(allow_dash=True, path_type=pathlib.Path))
    def cli(filename):
        click.echo(str(type(filename)))
        with click.open_file(filename) as f:
            click.echo(f.read())
        result = runner.invoke(cli, ['-'], input='value')
        _tm.obs(490003, (result.exception, result.output))
    _tm.obs(490004, ())

def test_open_file_ignore_errors_stdin(runner):

    @click.command()
    @click.argument('filename')
    def cli(filename):
        with click.open_file(filename, errors='ignore') as f:
            click.echo(f.read())
    result = runner.invoke(cli, ['-'], input=os.urandom(16))
    _tm.obs(490005, (result.exception,))
    _tm.obs(490006, ())

def test_open_file_respects_ignore(tmp_path):
    path = tmp_path / 'test.txt'
    path.write_text('Hello world!')
    with click.open_file(str(path), encoding='utf8', errors='ignore') as f:
        _tm.obs(490007, (f.errors,))
    _tm.obs(490008, ())

def test_open_file_ignore_invalid_utf8(tmp_path):
    path = tmp_path / 'test.txt'
    path.write_bytes(b'\xe2(\xa1')
    with click.open_file(str(path), encoding='utf8', errors='ignore') as f:
        f.read()
    _tm.obs(490009, ())

def test_open_file_ignore_no_encoding(tmp_path):
    path = tmp_path / 'test.bin'
    path.write_bytes(os.urandom(16))
    with click.open_file(str(path), errors='ignore') as f:
        f.read()
    _tm.obs(490010, ())

@pytest.mark.skipif(WIN, reason='os.chmod() is not fully supported on Windows.')
@pytest.mark.parametrize('permissions', [256, 292, 384, 420])
def test_open_file_atomic_permissions_existing_file(runner, tmp_path, permissions):
    existing = tmp_path / 'existing.txt'
    existing.write_text('content')
    os.chmod(existing, permissions)

    @click.command()
    @click.argument('filename')
    def cli(filename):
        click.open_file(filename, 'w', atomic=True).close()
    result = runner.invoke(cli, [str(existing)])
    _tm.obs(490011, (result.exception, stat.S_IMODE(os.stat(existing).st_mode)))
    _tm.obs(490012, ())

@pytest.mark.skipif(WIN, reason='os.stat() is not fully supported on Windows.')
def test_open_file_atomic_permissions_new_file(runner, tmp_path):

    @click.command()
    @click.argument('filename')
    def cli(filename):
        click.open_file(filename, 'w', atomic=True).close()
    probe = tmp_path / 'test.txt'
    with open(probe, 'w'):
        pass
    permissions = stat.S_IMODE(os.stat(probe).st_mode)
    new = tmp_path / 'new.txt'
    result = runner.invoke(cli, [str(new)])
    _tm.obs(490013, (result.exception,))
    assert stat.S_IMODE(os.stat(new).st_mode) == permissions
    _tm.obs(490014, ())
