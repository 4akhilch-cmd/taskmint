from __future__ import annotations
import _taskmint_obs as _tm
import gc
import io
import logging
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
import pytest
import click
from click.testing import _NamedTextIOWrapper
from click.testing import BytesIOCopy
from click.testing import CliRunner
from click.testing import StreamMixer

def test_wrapper_close_does_not_close_underlying_buffer():
    buf = io.BytesIO()
    wrapper = _NamedTextIOWrapper(buf, encoding='utf-8', name='t', mode='w')
    wrapper.write('hello')
    wrapper.flush()
    wrapper.close()
    assert not buf.closed
    _tm.obs(290000, (buf.getvalue(),))
    _tm.obs(290001, ())

def test_wrapper_del_does_not_close_underlying_buffer():
    buf = io.BytesIO()
    wrapper = _NamedTextIOWrapper(buf, encoding='utf-8', name='t', mode='w')
    wrapper.write('world')
    wrapper.flush()
    del wrapper
    gc.collect()
    assert not buf.closed
    _tm.obs(290002, (buf.getvalue(),))
    _tm.obs(290003, ())

def test_multiple_wrappers_same_buffer():
    buf = io.BytesIO()
    w1 = _NamedTextIOWrapper(buf, encoding='utf-8', name='a', mode='w')
    w2 = _NamedTextIOWrapper(buf, encoding='utf-8', name='b', mode='w')
    w1.write('one')
    w1.flush()
    w1.close()
    w2.write('two')
    w2.flush()
    w2.close()
    assert not buf.closed
    _tm.obs(290004, (buf.getvalue(),))
    _tm.obs(290005, ())

def test_wrapper_preserves_name_and_mode():
    buf = io.BytesIO()
    wrapper = _NamedTextIOWrapper(buf, encoding='utf-8', name='<stdout>', mode='w')
    _tm.obs(290006, (wrapper.name, wrapper.mode))
    _tm.obs(290007, ())

def test_mixer_buffers_survive_wrapper_gc():
    mixer = StreamMixer()
    out_w = _NamedTextIOWrapper(mixer.stdout, encoding='utf-8', name='<stdout>', mode='w')
    err_w = _NamedTextIOWrapper(mixer.stderr, encoding='utf-8', name='<stderr>', mode='w')
    out_w.write('out')
    out_w.flush()
    err_w.write('err')
    err_w.flush()
    del out_w, err_w
    gc.collect()
    assert not mixer.stdout.closed
    assert not mixer.stderr.closed
    assert not mixer.output.closed
    _tm.obs(290008, (mixer.stdout.getvalue(), mixer.stderr.getvalue(), mixer.output.getvalue()))
    _tm.obs(290009, ())

def test_getvalue_after_isolation_exit():
    runner = CliRunner()

    @click.command()
    def cli():
        click.echo('stdout-msg')
        click.echo('stderr-msg', err=True)
    result = runner.invoke(cli)
    _tm.obs(290010, (result.stderr, result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290011, ())

def test_no_streammixer_del():
    has_del = hasattr(StreamMixer, '__del__')
    if has_del:
        assert StreamMixer.__del__ is object.__del__
    _tm.obs(290012, ())

def test_bytesiocopy_writes_to_both():
    target = io.BytesIO()
    copier = BytesIOCopy(copy_to=target)
    copier.write(b'data')
    copier.flush()
    _tm.obs(290013, (copier.getvalue(), target.getvalue()))
    _tm.obs(290014, ())

def test_bytesiocopy_flush_propagates():
    target = io.BytesIO()
    copier = BytesIOCopy(copy_to=target)
    copier.write(b'abc')
    copier.flush()
    _tm.obs(290015, (target.getvalue(),))
    _tm.obs(290016, ())

def test_invoke_with_logger_warning():
    logger = logging.getLogger('test_invoke_with_logger_warning')

    @click.command()
    def cli():
        logger.warning('a warning')
        click.echo('done')
    runner = CliRunner()
    result = runner.invoke(cli)
    _tm.obs(290017, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290018, ())

def test_invoke_with_logger_and_prompt():
    logger = logging.getLogger('test_invoke_with_logger_and_prompt')

    @click.command()
    @click.option('--name', prompt='Your name')
    def hello(name):
        logger.warning('greeting %s', name)
        click.echo(f'Hello, {name}!')
    runner = CliRunner()
    result = runner.invoke(hello, input='Peter')
    _tm.obs(290019, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290020, ())

def test_sequential_invokes_with_logging():
    logger = logging.getLogger('test_sequential_invokes_with_logging')

    @click.command()
    @click.argument('msg')
    def cli(msg):
        logger.warning('log: %s', msg)
        click.echo(msg)
    runner = CliRunner()
    for i in range(5):
        result = runner.invoke(cli, [f'msg-{i}'])
        _tm.obs(290021, (i, result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290022, ())

def test_invoke_with_stream_handler_on_stderr():
    logger = logging.getLogger('test_stream_handler_stderr')
    logger.setLevel(logging.DEBUG)
    handler = logging.StreamHandler(sys.stderr)
    logger.addHandler(handler)
    try:

        @click.command()
        def cli():
            logger.info('message from inside invoke')
            click.echo('ok')
        runner = CliRunner()
        result = runner.invoke(cli)
        _tm.obs(290023, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    finally:
        logger.removeHandler(handler)
    _tm.obs(290024, ())

def test_logging_with_cli_log_level():
    root_logger = logging.getLogger()
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(logging.WARNING)
    root_logger.addHandler(handler)
    original_level = root_logger.level
    root_logger.setLevel(logging.WARNING)
    try:

        @click.command()
        def cli():
            logging.warning('live log message')
            click.echo('output')
        runner = CliRunner()
        result = runner.invoke(cli)
        _tm.obs(290025, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    finally:
        root_logger.removeHandler(handler)
        root_logger.setLevel(original_level)
    _tm.obs(290026, ())

def test_invoke_with_thread_pool():

    @click.command()
    def cli():
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(lambda x: x * 2, i) for i in range(4)]
            results = [f.result() for f in futures]
        click.echo(f'results={results}')
    runner = CliRunner()
    result = runner.invoke(cli)
    _tm.obs(290027, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290028, ())

def test_invoke_with_threads_writing_to_streams():

    @click.command()
    def cli():
        barrier = threading.Barrier(3)

        def worker(n):
            barrier.wait(timeout=5)
            click.echo(f'worker-{n}')
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)
        click.echo('main-done')
    runner = CliRunner()
    result = runner.invoke(cli)
    _tm.obs(290029, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290030, ())

def test_invoke_with_thread_pool_and_exit():

    @click.command()
    @click.argument('args', nargs=-1)
    def cli(**_kw):
        with ThreadPoolExecutor() as executor:
            executor.submit(lambda: None).result()
        raise SystemExit(1)
    runner = CliRunner()
    result = runner.invoke(cli, ['test'])
    _tm.obs(290031, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290032, ())

def test_sequential_threaded_invokes():

    @click.command()
    @click.argument('n', type=int)
    def cli(n):
        with ThreadPoolExecutor(max_workers=2) as pool:
            val = pool.submit(lambda x: x + 1, n).result()
        click.echo(str(val))
    runner = CliRunner()
    for i in range(10):
        result = runner.invoke(cli, [str(i)])
        _tm.obs(290033, (i, result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290034, ())

def test_output_isolation_across_invokes():

    @click.command()
    @click.argument('msg')
    def cli(msg):
        click.echo(msg)
    runner = CliRunner()
    for word in ('alpha', 'beta', 'gamma'):
        result = runner.invoke(cli, [word])
        _tm.obs(290035, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
        assert result.output.strip() == word
    _tm.obs(290036, ())

def test_stderr_isolation_across_invokes():

    @click.command()
    @click.argument('msg')
    def cli(msg):
        click.echo(msg, err=True)
    runner = CliRunner()
    for word in ('err1', 'err2', 'err3'):
        result = runner.invoke(cli, [word])
        _tm.obs(290037, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
        assert result.stderr.strip() == word
        _tm.obs(290038, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290039, ())

def test_mixed_output_order_preserved():

    @click.command()
    def cli():
        click.echo('out1')
        click.echo('err1', err=True)
        click.echo('out2')
        click.echo('err2', err=True)
    runner = CliRunner()
    result = runner.invoke(cli)
    _tm.obs(290040, (result.stderr, result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290041, ())

def test_exception_does_not_corrupt_next_invoke():
    call_count = 0

    @click.command()
    def cli():
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise RuntimeError('intentional')
        click.echo(f'call-{call_count}')
    runner = CliRunner()
    r1 = runner.invoke(cli)
    _tm.obs(290042, (r1.exit_code, r1.output))
    r2 = runner.invoke(cli)
    _tm.obs(290043, (r2.exit_code,))
    assert isinstance(r2.exception, RuntimeError)
    r3 = runner.invoke(cli)
    _tm.obs(290044, (r3.exit_code, r3.output))
    _tm.obs(290045, ())

def test_sys_streams_restored_after_invoke():
    original_stdout = sys.stdout
    original_stderr = sys.stderr
    original_stdin = sys.stdin

    @click.command()
    def cli():
        click.echo('inside')
    runner = CliRunner()
    runner.invoke(cli)
    assert sys.stdout is original_stdout
    assert sys.stderr is original_stderr
    assert sys.stdin is original_stdin
    _tm.obs(290046, ())

def test_sys_streams_restored_after_exception():
    original_stdout = sys.stdout
    original_stderr = sys.stderr

    @click.command()
    def cli():
        raise RuntimeError('boom')
    runner = CliRunner()
    runner.invoke(cli)
    assert sys.stdout is original_stdout
    assert sys.stderr is original_stderr
    _tm.obs(290047, ())

@pytest.mark.stress
@pytest.mark.parametrize('_', range(10000))
def test_stress_thread_pool_with_exit(_):

    @click.command()
    @click.argument('args', nargs=-1)
    def cli(**_kw):
        with ThreadPoolExecutor() as executor:
            executor.submit(lambda: None).result()
        raise SystemExit(1)
    runner = CliRunner()
    result = runner.invoke(cli, ['test'])
    _tm.obs(290048, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290049, ())

@pytest.mark.stress
@pytest.mark.parametrize('_', range(10000))
def test_stress_logging_sequential_invocations(_):
    logger = logging.getLogger('stress_sequential')

    @click.command()
    def cli():
        logger.warning('msg')
        click.echo('ok')
    runner = CliRunner()
    result = runner.invoke(cli)
    _tm.obs(290050, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    _tm.obs(290051, ())

@pytest.mark.stress
@pytest.mark.parametrize('_', range(10000))
def test_stress_gc_between_invocations(_):

    @click.command()
    def cli():
        click.echo('output')
        click.echo('error', err=True)
    runner = CliRunner()
    result = runner.invoke(cli)
    _tm.obs(290052, (result.exit_code, result.output, result.output.strip(), result.stdout, result.stdout.strip()))
    gc.collect()
    _tm.obs(290053, ())
