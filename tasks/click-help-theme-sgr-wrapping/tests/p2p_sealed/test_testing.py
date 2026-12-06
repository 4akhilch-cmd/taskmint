import _taskmint_obs as _tm
import faulthandler
import io
import os
import pdb
import sys
from io import BytesIO
import pytest
import click
from click.exceptions import ClickException
from click.testing import CliRunner
from click.utils import _get_binary_stream

def test_runner():

    @click.command()
    def test():
        i = _get_binary_stream('stdin')
        o = _get_binary_stream('stdout')
        while True:
            chunk = i.read(4096)
            if not chunk:
                break
            o.write(chunk)
            o.flush()
        _tm.obs(310000, ())
    runner = CliRunner()
    result = runner.invoke(test, input='Hello World!\n')
    assert not result.exception
    _tm.obs(310001, (result.exit_code, result.output, result.stdout))
    _tm.obs(310002, ())

def test_echo_stdin_stream():

    @click.command()
    def test():
        i = _get_binary_stream('stdin')
        o = _get_binary_stream('stdout')
        while True:
            chunk = i.read(4096)
            if not chunk:
                break
            o.write(chunk)
            o.flush()
        _tm.obs(310003, ())
    runner = CliRunner(echo_stdin=True)
    result = runner.invoke(test, input='Hello World!\n')
    assert not result.exception
    _tm.obs(310004, (result.exit_code, result.output, result.stdout))
    _tm.obs(310005, ())

def test_echo_stdin_prompts():

    @click.command()
    def test_python_input():
        foo = input('Foo: ')
        click.echo(f'foo={foo}')
        _tm.obs(310006, ())
    runner = CliRunner(echo_stdin=True)
    result = runner.invoke(test_python_input, input='bar bar\n')
    assert not result.exception
    _tm.obs(310007, (result.exit_code, result.output, result.stdout))

    @click.command()
    @click.option('--foo', prompt=True)
    def test_prompt(foo):
        click.echo(f'foo={foo}')
        _tm.obs(310008, ())
    result = runner.invoke(test_prompt, input='bar bar\n')
    assert not result.exception
    _tm.obs(310009, (result.exit_code, result.output, result.stdout))

    @click.command()
    @click.option('--foo', prompt=True, hide_input=True)
    def test_hidden_prompt(foo):
        click.echo(f'foo={foo}')
        _tm.obs(310010, ())
    result = runner.invoke(test_hidden_prompt, input='bar bar\n')
    assert not result.exception
    _tm.obs(310011, (result.exit_code, result.output, result.stdout))

    @click.command()
    @click.option('--foo', prompt=True)
    @click.option('--bar', prompt=True)
    def test_multiple_prompts(foo, bar):
        click.echo(f'foo={foo}, bar={bar}')
        _tm.obs(310012, ())
    result = runner.invoke(test_multiple_prompts, input='one\ntwo\n')
    assert not result.exception
    _tm.obs(310013, (result.exit_code, result.output, result.stdout))
    _tm.obs(310014, ())

def test_runner_with_stream():

    @click.command()
    def test():
        i = _get_binary_stream('stdin')
        o = _get_binary_stream('stdout')
        while True:
            chunk = i.read(4096)
            if not chunk:
                break
            o.write(chunk)
            o.flush()
        _tm.obs(310015, ())
    runner = CliRunner()
    result = runner.invoke(test, input=BytesIO(b'Hello World!\n'))
    assert not result.exception
    _tm.obs(310016, (result.exit_code, result.output, result.stdout))
    runner = CliRunner(echo_stdin=True)
    result = runner.invoke(test, input=BytesIO(b'Hello World!\n'))
    assert not result.exception
    _tm.obs(310017, (result.exit_code, result.output, result.stdout))
    _tm.obs(310018, ())

def test_prompts():

    @click.command()
    @click.option('--foo', prompt=True)
    def test(foo):
        click.echo(f'foo={foo}')
        _tm.obs(310019, ())
    runner = CliRunner()
    result = runner.invoke(test, input='wau wau\n')
    assert not result.exception
    _tm.obs(310020, (result.exit_code, result.output, result.stdout))

    @click.command()
    @click.option('--foo', prompt=True, hide_input=True)
    def test(foo):
        click.echo(f'foo={foo}')
        _tm.obs(310021, ())
    runner = CliRunner()
    result = runner.invoke(test, input='wau wau\n')
    assert not result.exception
    _tm.obs(310022, (result.exit_code, result.output, result.stdout))
    _tm.obs(310023, ())

def test_getchar():

    @click.command()
    def continue_it():
        click.echo(click.getchar())
    runner = CliRunner()
    result = runner.invoke(continue_it, input='y')
    assert not result.exception
    _tm.obs(310024, (result.exit_code, result.output, result.stdout))
    runner = CliRunner(echo_stdin=True)
    result = runner.invoke(continue_it, input='y')
    assert not result.exception
    _tm.obs(310025, (result.exit_code, result.output, result.stdout))

    @click.command()
    def getchar_echo():
        click.echo(click.getchar(echo=True))
    runner = CliRunner()
    result = runner.invoke(getchar_echo, input='y')
    assert not result.exception
    _tm.obs(310026, (result.exit_code, result.output, result.stdout))
    runner = CliRunner(echo_stdin=True)
    result = runner.invoke(getchar_echo, input='y')
    assert not result.exception
    _tm.obs(310027, (result.exit_code, result.output, result.stdout))
    _tm.obs(310028, ())

def test_catch_exceptions():

    class CustomError(Exception):
        pass

    @click.command()
    def cli():
        raise CustomError(1)
    runner = CliRunner()
    result = runner.invoke(cli)
    assert isinstance(result.exception, CustomError)
    assert type(result.exc_info) is tuple
    _tm.obs(310029, (len(result.exc_info),))
    with _tm.raises(310030):
        runner.invoke(cli, catch_exceptions=False)
    CustomError = SystemExit
    result = runner.invoke(cli)
    _tm.obs(310031, (result.exit_code, result.output, result.stdout))
    _tm.obs(310032, ())

def test_catch_exceptions_cli_runner():

    class CustomError(Exception):
        pass

    @click.command()
    def cli():
        raise CustomError(1)
    runner = CliRunner(catch_exceptions=False)
    result = runner.invoke(cli, catch_exceptions=True)
    assert isinstance(result.exception, CustomError)
    assert type(result.exc_info) is tuple
    _tm.obs(310033, (len(result.exc_info),))
    with _tm.raises(310034):
        runner.invoke(cli)
    _tm.obs(310035, ())

def test_with_color():

    @click.command()
    def cli():
        click.secho('hello world', fg='blue')
    runner = CliRunner()
    result = runner.invoke(cli)
    _tm.obs(310036, (result.exit_code, result.output, result.stdout))
    assert not result.exception
    result = runner.invoke(cli, color=True)
    _tm.obs(310037, (click.style('hello world', fg='blue'), result.exit_code, result.output, result.stdout))
    assert not result.exception
    _tm.obs(310038, ())

def test_with_color_errors():

    class CLIError(ClickException):

        def format_message(self) -> str:
            return click.style(self.message, fg='red')

    @click.command()
    def cli():
        raise CLIError('Red error')
    runner = CliRunner()
    result = runner.invoke(cli)
    _tm.obs(310039, (result.exit_code, result.output, result.stdout))
    assert result.exception
    result = runner.invoke(cli, color=True)
    _tm.obs(310040, (click.style('Red error', fg='red'), result.exit_code, result.output, result.stdout))
    assert result.exception
    _tm.obs(310041, ())

def test_with_color_but_pause_not_blocking():

    @click.command()
    def cli():
        click.pause()
    runner = CliRunner()
    result = runner.invoke(cli, color=True)
    assert not result.exception
    _tm.obs(310042, (result.exit_code, result.output, result.stdout))
    _tm.obs(310043, ())

def test_with_echo_via_pager():

    @click.command()
    def cli():
        click.echo_via_pager('Hello, Click!')
    runner = CliRunner()
    result = runner.invoke(cli)
    assert not result.exception
    _tm.obs(310044, (result.exit_code, result.output, result.stdout))
    _tm.obs(310045, ())

def test_exit_code_and_output_from_sys_exit():

    @click.command()
    def cli_string():
        click.echo('hello world')
        sys.exit('error')

    @click.command()
    @click.pass_context
    def cli_string_ctx_exit(ctx):
        click.echo('hello world')
        ctx.exit('error')

    @click.command()
    def cli_int():
        click.echo('hello world')
        sys.exit(1)

    @click.command()
    @click.pass_context
    def cli_int_ctx_exit(ctx):
        click.echo('hello world')
        ctx.exit(1)

    @click.command()
    def cli_float():
        click.echo('hello world')
        sys.exit(1.0)

    @click.command()
    @click.pass_context
    def cli_float_ctx_exit(ctx):
        click.echo('hello world')
        ctx.exit(1.0)

    @click.command()
    def cli_no_error():
        click.echo('hello world')
    runner = CliRunner()
    result = runner.invoke(cli_string)
    _tm.obs(310046, (result.exit_code, result.output, result.stdout))
    result = runner.invoke(cli_string_ctx_exit)
    _tm.obs(310047, (result.exit_code, result.output, result.stdout))
    result = runner.invoke(cli_int)
    _tm.obs(310048, (result.exit_code, result.output, result.stdout))
    result = runner.invoke(cli_int_ctx_exit)
    _tm.obs(310049, (result.exit_code, result.output, result.stdout))
    result = runner.invoke(cli_float)
    _tm.obs(310050, (result.exit_code, result.output, result.stdout))
    result = runner.invoke(cli_float_ctx_exit)
    _tm.obs(310051, (result.exit_code, result.output, result.stdout))
    result = runner.invoke(cli_no_error)
    _tm.obs(310052, (result.exit_code, result.output, result.stdout))
    _tm.obs(310053, ())

def test_env():

    @click.command()
    def cli_env():
        click.echo(f"ENV={os.environ['TEST_CLICK_ENV']}")
    runner = CliRunner()
    env_orig = dict(os.environ)
    env = dict(env_orig)
    _tm.obs(310054, (env,))
    env['TEST_CLICK_ENV'] = 'some_value'
    result = runner.invoke(cli_env, env=env)
    _tm.obs(310055, (result.exit_code, result.output, result.stdout))
    assert os.environ == env_orig
    _tm.obs(310056, ())

def test_stderr():

    @click.command()
    def cli_stderr():
        click.echo('1 - stdout')
        click.echo('2 - stderr', err=True)
        click.echo('3 - stdout')
        click.echo('4 - stderr', err=True)
    runner_mix = CliRunner()
    result_mix = runner_mix.invoke(cli_stderr)
    _tm.obs(310057, (result_mix.stderr, result_mix.output, result_mix.stdout))

    @click.command()
    def cli_empty_stderr():
        click.echo('stdout')
    runner = CliRunner()
    result = runner.invoke(cli_empty_stderr)
    _tm.obs(310058, (result.stderr, result.exit_code, result.output, result.stdout))
    _tm.obs(310059, ())

@pytest.mark.parametrize('args, expected_output', [(None, 'bar\n'), ([], 'bar\n'), ('', 'bar\n'), (['--foo', 'one two'], 'one two\n'), ('--foo "one two"', 'one two\n')])
def test_args(args, expected_output):

    @click.command()
    @click.option('--foo', default='bar')
    def cli_args(foo):
        click.echo(foo)
    runner = CliRunner()
    result = runner.invoke(cli_args, args=args)
    _tm.obs(310060, (result.exit_code, result.output, result.stdout))
    _tm.obs(310061, ())

def test_setting_prog_name_in_extra():

    @click.command()
    def cli():
        click.echo('ok')
    runner = CliRunner()
    result = runner.invoke(cli, prog_name='foobar')
    assert not result.exception
    _tm.obs(310062, (result.exit_code, result.output, result.stdout))
    _tm.obs(310063, ())

def test_command_standalone_mode_returns_value():

    @click.command()
    def cli():
        click.echo('ok')
        return 'Hello, World!'
    runner = CliRunner()
    result = runner.invoke(cli, standalone_mode=False)
    _tm.obs(310064, (result.return_value, result.exit_code, result.output, result.stdout))
    _tm.obs(310065, ())

def test_file_stdin_attrs(runner):

    @click.command()
    @click.argument('f', type=click.File())
    def cli(f):
        click.echo(f.name)
        click.echo(f.mode, nl=False)
    result = runner.invoke(cli, ['-'])
    _tm.obs(310066, (result.exit_code, result.output, result.stdout))
    _tm.obs(310067, ())

@pytest.mark.filterwarnings("ignore:'isolated_filesystem':DeprecationWarning")
def test_isolated_runner(runner):
    with runner.isolated_filesystem() as d:
        assert os.path.exists(d)
    assert not os.path.exists(d)
    _tm.obs(310068, ())

@pytest.mark.filterwarnings("ignore:'isolated_filesystem':DeprecationWarning")
def test_isolated_runner_custom_tempdir(runner, tmp_path):
    with runner.isolated_filesystem(temp_dir=tmp_path) as d:
        assert os.path.exists(d)
    assert os.path.exists(d)
    os.rmdir(d)
    _tm.obs(310069, ())

def test_tempdir_replacement_pattern(runner, tmp_path):

    @click.command()
    @click.argument('path', type=click.Path())
    def write_marker(path):
        with open(path, 'w') as f:
            f.write('written')
    target = tmp_path / 'marker.txt'
    result = runner.invoke(write_marker, [str(target)])
    _tm.obs(310070, (target.read_text(), result.exit_code, result.output, result.stdout))
    _tm.obs(310071, ())

def test_tempdir_isolation_is_thread_safe():
    import tempfile
    import threading
    workers = 8
    cwd_before = os.path.realpath(os.getcwd())
    results: list[tuple[str, str, str]] = []
    barrier = threading.Barrier(workers)
    lock = threading.Lock()

    def worker(index):
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, 'data.txt')
            barrier.wait(timeout=10)
            with open(target, 'w') as f:
                f.write(f'payload-{index}')
            with open(target) as f:
                content = f.read()
            with lock:
                results.append((os.path.realpath(d), os.path.realpath(os.getcwd()), content))
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    _tm.obs(310072, (len(results), {d for d, _, _ in results}))
    assert {cwd for _, cwd, _ in results} == {cwd_before}
    _tm.obs(310073, (results,))
    _tm.obs(310074, ())

def test_isolation_stderr_errors():
    runner = CliRunner()
    with runner.isolation() as (_, err, _):
        click.echo('\udce2', err=True, nl=False)
        _tm.obs(310075, (err.getvalue(),))
    _tm.obs(310076, ())

def test_isolation_flushes_unflushed_stderr():
    runner = CliRunner()
    with runner.isolation() as (_, err, _):
        click.echo('\udce2', err=True, nl=False)
        _tm.obs(310077, (err.getvalue(),))

    @click.command()
    def cli():
        print('gyarados gyarados gyarados', file=sys.stderr, end='', flush=False)
    result = runner.invoke(cli)
    _tm.obs(310078, (result.stderr,))
    _tm.obs(310079, ())

def test_pdb_uses_real_streams():

    @click.command()
    def cli():
        debugger = pdb.Pdb()
        assert debugger.stdin is sys.__stdin__
        assert debugger.stdout is sys.__stdout__
        click.echo('after debugger')
    runner = CliRunner()
    result = runner.invoke(cli, catch_exceptions=False)
    _tm.obs(310080, (result.exit_code, result.output, result.stdout))
    _tm.obs(310081, ())

def test_pdb_explicit_streams_honored():

    @click.command()
    def cli():
        custom_in = sys.stdin
        custom_out = sys.stdout
        debugger = pdb.Pdb(stdin=custom_in, stdout=custom_out)
        assert debugger.stdin is custom_in
        assert debugger.stdout is custom_out
    runner = CliRunner()
    runner.invoke(cli, catch_exceptions=False)
    _tm.obs(310082, ())

def test_pdb_init_restored_after_invoke():
    original = pdb.Pdb.__init__

    @click.command()
    def cli():
        pass
    runner = CliRunner()
    runner.invoke(cli)
    assert pdb.Pdb.__init__ is original
    _tm.obs(310083, ())
needs_fd_capture = pytest.mark.skipif(sys.platform == 'win32', reason='fd capture not supported on Windows')

def test_capture_invalid_mode():
    with _tm.raises(310084):
        CliRunner(capture='invalid')
    _tm.obs(310085, ())

@pytest.mark.skipif(sys.platform != 'win32', reason='Windows-only test')
def test_capture_fd_windows_error():
    with _tm.raises(310086):
        CliRunner(capture='fd')
    _tm.obs(310087, ())

@needs_fd_capture
def test_capture_fd_os_write():

    @click.command()
    def cli():
        click.echo('python stdout')
        os.write(1, b'fd stdout\n')
        os.write(2, b'fd stderr\n')
    runner = CliRunner(capture='fd')
    result = runner.invoke(cli)
    _tm.obs(310088, (result.stderr, result.exit_code, result.output, result.stdout))
    _tm.obs(310089, ())

@needs_fd_capture
def test_capture_fd_stale_reference():
    stale_stdout = open(1, 'w', closefd=False)

    @click.command()
    def cli():
        stale_stdout.write('stale write\n')
        stale_stdout.flush()
        click.echo('normal write')
    runner = CliRunner(capture='fd')
    result = runner.invoke(cli)
    _tm.obs(310090, (result.exit_code, result.output, result.stdout))
    _tm.obs(310091, ())

@needs_fd_capture
def test_capture_fd_logging_handler(tmp_path):
    import logging
    stale_stderr = open(2, 'w', closefd=False)
    handler = logging.StreamHandler(stale_stderr)
    handler.setFormatter(logging.Formatter('%(message)s'))
    logger = logging.getLogger(f'click_test_{tmp_path.name}')
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    @click.command()
    def cli():
        logger.info('log from stale handler')
        click.echo('normal echo')
    runner_sys = CliRunner(capture='sys')
    result_sys = runner_sys.invoke(cli)
    _tm.obs(310092, (result_sys.output,))
    runner_fd = CliRunner(capture='fd')
    result_fd = runner_fd.invoke(cli)
    _tm.obs(310093, (result_fd.output,))
    logger.removeHandler(handler)
    _tm.obs(310094, ())

@needs_fd_capture
def test_capture_fd_faulthandler():

    @click.command()
    def cli():
        faulthandler.enable()
        click.echo('after faulthandler')
    runner = CliRunner(capture='fd')
    result = runner.invoke(cli)
    _tm.obs(310095, (result.exit_code, result.output, result.stdout))
    _tm.obs(310096, ())

def test_capture_sys_fileno_raises():

    @click.command()
    def cli():
        with pytest.raises(io.UnsupportedOperation):
            sys.stdout.fileno()
        with pytest.raises(io.UnsupportedOperation):
            sys.stderr.fileno()
        click.echo('ok')
    runner = CliRunner(capture='sys')
    result = runner.invoke(cli)
    _tm.obs(310097, (result.exit_code, result.output, result.stdout))
    _tm.obs(310098, ())

@needs_fd_capture
def test_capture_fd_stderr_separation():

    @click.command()
    def cli():
        click.echo('py-out')
        click.echo('py-err', err=True)
        os.write(1, b'fd-out\n')
        os.write(2, b'fd-err\n')
    runner = CliRunner(capture='fd')
    result = runner.invoke(cli)
    _tm.obs(310099, (result.stderr, result.exit_code, result.output, result.stdout))
    _tm.obs(310100, ())

@needs_fd_capture
def test_capture_fd_nesting():

    @click.command('inner')
    def inner_cli():
        click.echo('inner')

    @click.command('outer')
    def outer_cli():
        click.echo('outer')
        os.write(1, b'outer fd\n')
        inner_runner = CliRunner(capture='fd')
        inner_result = inner_runner.invoke(inner_cli)
        click.echo(f'inner captured: {inner_result.stdout.strip()}')
    runner = CliRunner(capture='fd')
    result = runner.invoke(outer_cli)
    _tm.obs(310101, (result.exit_code, result.output, result.stdout))
    _tm.obs(310102, ())

@needs_fd_capture
@pytest.mark.parametrize('runner_capture', ['sys', 'fd'])
@pytest.mark.parametrize('pytest_fixture', ['capsys', 'capfd'])
def test_capture_pytest_matrix(request: pytest.FixtureRequest, runner_capture: str, pytest_fixture: str) -> None:
    pytest_cap = request.getfixturevalue(pytest_fixture)

    @click.command()
    def cli() -> None:
        click.echo('inside-stdout')
        click.echo('inside-stderr', err=True)
    runner = CliRunner(capture=runner_capture)
    result = runner.invoke(cli)
    _tm.obs(310103, (result.stderr, result.exit_code, result.output, result.stdout))
    print('post-invoke-stdout')
    print('post-invoke-stderr', file=sys.stderr)
    captured = pytest_cap.readouterr()
    _tm.obs(310104, (captured.out, captured.err))
    _tm.obs(310105, ())
