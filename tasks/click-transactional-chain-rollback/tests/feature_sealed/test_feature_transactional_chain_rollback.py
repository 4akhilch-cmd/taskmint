import _taskmint_obs as _tm
import os
import pytest
import click
from click.testing import CliRunner

def test_c001():
    for bad in (None, 'invalid', 'ABORT', 123, True):
        with pytest.raises(ValueError, match=f"^chain_error_policy must be 'abort' or 'continue', not {bad!r}\\.$"):
            click.Group(chain_error_policy=bad)
    _tm.obs(0, ())

def test_c002():
    with _tm.raises(1):
        _tm.obs(2, (click.Group(chain=False, chain_error_policy='continue'),))
    opt_arg = click.Argument(['x'], required=False)
    with _tm.raises(3):
        _tm.obs(4, (click.Group(chain=False, chain_error_policy='bad', params=[opt_arg]),))
    with _tm.raises(5):
        _tm.obs(6, (click.Group(chain=False, chain_error_policy='continue', params=[opt_arg]),))
    with _tm.raises(7):
        _tm.obs(8, (click.Group(chain=True, chain_error_policy='continue', params=[opt_arg]),))
    _tm.obs(9, ())

def test_c003():
    g = click.Group(chain=False, chain_error_policy='abort')
    with _tm.raises(10):
        _tm.obs(11, (g.chain_error_policy,))

    @click.group(chain=True, chain_error_policy='continue')
    def g2():
        pass
    with _tm.raises(12):
        _tm.obs(13, (g2.chain_error_policy,))
    with click.Context(g2) as ctx:
        info = g2.to_info_dict(ctx)
        with _tm.raises(14):
            _tm.obs(15, (info['chain_error_policy'],))

    @g.group(chain=True, chain_error_policy='abort')
    def g3():
        pass
    with _tm.raises(16):
        _tm.obs(17, (g3.chain_error_policy,))
    with click.Context(g3) as ctx3:
        with _tm.raises(18):
            _tm.obs(19, (g3.to_info_dict(ctx3)['chain_error_policy'],))
    cc = click.CommandCollection(chain=True, chain_error_policy='continue')
    with _tm.raises(20):
        _tm.obs(21, (cc.chain_error_policy,))
    _tm.obs(22, ())

def test_c004():
    runner = CliRunner()

    @click.command()
    @click.option('--code', type=int, default=0)
    @click.pass_context
    def cli(ctx, code):
        ctx.call_on_close(lambda: click.echo('close'))

        @ctx.call_on_rollback
        def rb1():
            click.echo('rb1')
        f2 = ctx.call_on_rollback(lambda: click.echo('rb2'))
        assert callable(rb1) and callable(f2)
        ctx.exit(code)
    r1 = runner.invoke(cli, ['--code', '1'])
    with _tm.raises(23):
        _tm.obs(24, (r1.exit_code, r1.output))
    r0 = runner.invoke(cli, ['--code', '0'])
    with _tm.raises(25):
        _tm.obs(26, (r0.exit_code, r0.output))
    _tm.obs(27, ())

def test_c005():
    order = []
    cmd = click.Command('t')
    ctx = click.Context(cmd)
    ctx.call_on_close(lambda: order.append('close1'))
    ctx.call_on_close(lambda: order.append('close2'))
    ctx.call_on_rollback(lambda: order.append('rb1'))

    def bad_rb():
        order.append('rb2_bad')
        raise ValueError('rb boom')
    ctx.call_on_rollback(bad_rb)
    ctx.call_on_rollback(lambda: order.append('rb3'))
    with _tm.raises(28):
        with ctx:
            raise RuntimeError('orig')
    with _tm.raises(29):
        _tm.obs(30, (order,))
    order.clear()
    ctx.close()
    with _tm.raises(31):
        _tm.obs(32, (order,))
    _tm.obs(33, ())

def test_c006():
    called = []
    cmd = click.Command('t')
    ctx1 = click.Context(cmd)
    ctx1.call_on_rollback(lambda: called.append('rb1'))
    ctx1.close()
    with _tm.raises(34):
        _tm.obs(35, (called,))
    ctx2 = click.Context(cmd)
    ctx2.call_on_rollback(lambda: called.append('rb2'))
    with _tm.raises(36):
        with ctx2:
            raise click.exceptions.Exit(0)
    with _tm.raises(37):
        _tm.obs(38, (called,))
    ctx3 = click.Context(cmd)
    ctx3.call_on_rollback(lambda: called.append('rb3'))
    with _tm.raises(39):
        with ctx3:
            raise KeyboardInterrupt()
    with _tm.raises(40):
        _tm.obs(41, (called,))
    _tm.obs(42, ())

def test_c007():
    order = []

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_close(lambda: order.append('g_close'))
        ctx.call_on_rollback(lambda: order.append('g_rb'))

    @cli.command()
    @click.pass_context
    def sub(ctx):
        ctx.call_on_close(lambda: order.append('sub_close'))
        ctx.call_on_rollback(lambda: order.append('sub_rb'))
        raise click.ClickException('sub failed')
    r = CliRunner().invoke(cli, ['sub'])
    with _tm.raises(43):
        _tm.obs(44, (order, r.exit_code, r.output))
    _tm.obs(45, ())

def test_c008(tmp_path):
    order = []

    @click.command()
    @click.pass_context
    def inner(ctx):
        ctx.call_on_rollback(lambda: order.append('inner_rb'))
        raise ValueError('inner fail')

    @click.command()
    @click.pass_context
    def outer(ctx):
        ctx.call_on_rollback(lambda: order.append('outer_rb'))
        try:
            ctx.invoke(inner)
        except ValueError:
            order.append('caught')
    r = CliRunner().invoke(outer, [])
    with _tm.raises(46):
        _tm.obs(47, (order, r.exit_code, r.output))
    from click.shell_completion import ShellComplete
    target = tmp_path / 'out.txt'

    @click.command()
    @click.argument('out', type=click.File('w', atomic=True, lazy=False))
    def wr(out):
        out.write('data')
    comp = ShellComplete(wr, {}, 'wr', '_WR_COMPLETE')
    comp.get_completions([str(target)], '')
    assert not target.exists()
    with _tm.raises(48):
        _tm.obs(49, (list(tmp_path.iterdir()),))
    rb_called = []
    ctx = click.Context(wr, resilient_parsing=True)
    ctx.call_on_rollback(lambda: rb_called.append(True))
    with _tm.raises(50):
        with ctx:
            raise RuntimeError('boom')
    with _tm.raises(51):
        _tm.obs(52, (rb_called,))
    _tm.obs(53, ())

def test_c009(tmp_path):
    target = tmp_path / 'out.txt'
    target.write_text('old', encoding='utf-8')
    events = []

    @click.command()
    @click.argument('out', type=click.File('w', atomic=True))
    @click.pass_context
    def cmd(ctx, out):
        out.write('new')
        ctx.call_on_rollback(lambda: events.append(len(list(tmp_path.iterdir()))))
        raise click.ClickException('fail')
    r = CliRunner().invoke(cmd, [str(target)])
    with _tm.raises(54):
        _tm.obs(55, (events, target.read_text(encoding='utf-8'), [p.name for p in tmp_path.iterdir()], r.exit_code, r.output))
    _tm.obs(56, ())

def test_c010(tmp_path):
    for lazy in (False, True):
        target = tmp_path / f'f_{lazy}.txt'
        target.write_text('orig', encoding='utf-8')
        with _tm.raises(57):
            with click.open_file(str(target), 'w', atomic=True, lazy=lazy) as fh:
                fh.write('partial')
                raise RuntimeError('abort')
        with _tm.raises(58):
            _tm.obs(59, (target.read_text(encoding='utf-8'),))
    committed = tmp_path / 'committed.txt'
    with click.open_file(str(committed), 'w', atomic=True) as fh:
        fh.write('ok')
        fh.close()
    with _tm.raises(60):
        _tm.obs(61, (committed.read_text(encoding='utf-8'),))
    never_dir = tmp_path / 'never'
    never_dir.mkdir()
    never_file = never_dir / 'absent.txt'

    @click.command()
    @click.argument('out', type=click.File('w', atomic=True, lazy=True))
    def cmd(out):
        raise click.ClickException('boom')
    r = CliRunner().invoke(cmd, [str(never_file)])
    with _tm.raises(62):
        _tm.obs(63, (r.exit_code, r.output))
    assert not never_file.exists()
    with _tm.raises(64):
        _tm.obs(65, (list(never_dir.iterdir()),))
    _tm.obs(66, ())

def test_c011(tmp_path):
    f1 = tmp_path / 'f1.txt'
    f2 = tmp_path / 'f2.txt'
    f1.write_text('old1', encoding='utf-8')
    f2.write_text('old2', encoding='utf-8')
    events = []

    @click.group(chain=True)
    def cli():
        pass

    @cli.result_callback()
    def done(results):
        events.append(('rc', f1.read_text(), f2.read_text(), results))

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    @click.pass_context
    def s1(ctx, out):
        ctx.call_on_close(lambda: events.append('s1_close'))
        ctx.call_on_rollback(lambda: events.append('s1_rb'))
        out.write('new1')
        return 10

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    @click.pass_context
    def s2(ctx, out):
        events.append(('s2_sees_f1', f1.read_text()))
        ctx.call_on_close(lambda: events.append('s2_close'))
        ctx.call_on_rollback(lambda: events.append('s2_rb'))
        out.write('new2')
        return 20
    r = CliRunner().invoke(cli, ['s1', str(f1), 's2', str(f2)])
    with _tm.raises(67):
        _tm.obs(68, (events, r.exit_code, r.output))
    _tm.obs(69, ())

def test_c012(tmp_path):
    f1 = tmp_path / 'f1.txt'
    f1.write_text('old', encoding='utf-8')
    events = []

    @click.group(chain=True)
    @click.pass_context
    def cli(ctx):
        ctx.call_on_rollback(lambda: events.append('group_rb'))

    @cli.result_callback()
    def done(results):
        raise click.ClickException('rc failed')

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    def s1(out):
        out.write('committed')
        return 1
    r = CliRunner().invoke(cli, ['s1', str(f1)])
    with _tm.raises(70):
        _tm.obs(71, (f1.read_text(encoding='utf-8'), events, r.exit_code, r.output))
    _tm.obs(72, ())

def test_c013(tmp_path):
    f1 = tmp_path / 'f1.txt'
    f3 = tmp_path / 'f3.txt'
    f1.write_text('old1', encoding='utf-8')
    events = []

    @click.group(chain=True)
    @click.pass_context
    def cli(ctx):
        ctx.call_on_rollback(lambda: events.append('g_rb'))

    @cli.result_callback()
    def done(results):
        events.append('rc_should_not_run')

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    @click.pass_context
    def s1(ctx, out):
        out.write('new1')
        ctx.call_on_close(lambda: events.append('s1_close'))
        ctx.call_on_rollback(lambda: events.append('s1_rb'))

    @cli.command()
    @click.pass_context
    def s2(ctx):
        ctx.call_on_close(lambda: events.append('s2_close'))
        ctx.call_on_rollback(lambda: events.append('s2_rb'))
        raise click.ClickException('disk full')

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True, lazy=False))
    def s3(out):
        events.append('s3_ran')
    r = CliRunner().invoke(cli, ['s1', str(f1), 's2', 's3', str(f3)])
    with _tm.raises(73):
        _tm.obs(74, (f1.read_text(encoding='utf-8'), r.exit_code, r.output))
    assert not f3.exists()
    with _tm.raises(75):
        _tm.obs(76, ([p.name for p in tmp_path.iterdir()], events))
    _tm.obs(77, ())

def test_c014(tmp_path):
    f1 = tmp_path / 'f1.txt'
    ran = []

    @click.group(chain=True)
    def cli():
        pass

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True, lazy=False))
    def s1(out):
        ran.append('s1')
    r = CliRunner().invoke(cli, ['s1', str(f1), 'nonexistent'])
    with _tm.raises(78):
        _tm.obs(79, (ran, list(tmp_path.iterdir()), r.exit_code, r.output))
    _tm.obs(80, ())

def test_c015(tmp_path):
    f1 = tmp_path / 'f1.txt'
    f1.write_text('old', encoding='utf-8')
    events = []

    @click.group(chain=True)
    @click.pass_context
    def cli(ctx):
        ctx.call_on_rollback(lambda: events.append('g_rb'))

    @cli.result_callback()
    def done(results):
        events.append('rc')

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    @click.pass_context
    def s1(ctx, out):
        out.write('new')
        ctx.call_on_rollback(lambda: events.append('s1_rb'))

    @cli.command()
    @click.pass_context
    def s2(ctx):
        ctx.call_on_rollback(lambda: events.append('s2_rb'))
        ctx.exit(0)

    @cli.command()
    def s3():
        events.append('s3')
    r = CliRunner().invoke(cli, ['s1', str(f1), 's2', 's3'])
    with _tm.raises(81):
        _tm.obs(82, (f1.read_text(encoding='utf-8'), events, r.exit_code, r.output))
    _tm.obs(83, ())

def test_c016():

    @click.group(chain=True, chain_error_policy='continue')
    def cli():
        pass

    @cli.command()
    def ok():
        return 'v'

    @cli.command()
    def bad():
        raise click.ClickException('boom')

    @cli.command()
    @click.pass_context
    def quit0(ctx):
        ctx.exit(0)
    r = CliRunner().invoke(cli, ['ok', 'bad', 'quit0', 'ok'], standalone_mode=False)
    assert isinstance(r.exception, click.ChainError)
    with _tm.raises(84):
        _tm.obs(85, (r.exception.results, len(r.exception.failures), r.exception.failures[0][:2]))
    _tm.obs(86, ())

def test_c017(tmp_path):
    f1 = tmp_path / 'f1.txt'
    f2 = tmp_path / 'f2.txt'
    f3 = tmp_path / 'f3.txt'
    f1.write_text('old1', encoding='utf-8')
    f2.write_text('old2', encoding='utf-8')
    f3.write_text('old3', encoding='utf-8')
    events = []

    @click.group(chain=True, chain_error_policy='continue')
    @click.pass_context
    def cli(ctx):
        ctx.call_on_rollback(lambda: events.append('g_rb'))

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    def s1(out):
        out.write('new1')
        return 1

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    @click.pass_context
    def s2(ctx, out):
        out.write('new2')
        ctx.call_on_rollback(lambda: events.append('s2_rb'))
        ctx.call_on_close(lambda: events.append('s2_close'))
        raise click.UsageError('bad s2')

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    def s3(out):
        events.append('s3_ran')
        out.write('new3')
        return 3
    r = CliRunner().invoke(cli, ['s1', str(f1), 's2', str(f2), 's3', str(f3)], standalone_mode=False)
    assert isinstance(r.exception, click.ChainError)
    with _tm.raises(87):
        _tm.obs(88, (f1.read_text(encoding='utf-8'), f2.read_text(encoding='utf-8'), f3.read_text(encoding='utf-8'), events))
    _tm.obs(89, ())

def test_c018(tmp_path):
    f1 = tmp_path / 'f1.txt'
    f1.write_text('old1', encoding='utf-8')
    events = []

    @click.group(chain=True, chain_error_policy='continue')
    def cli():
        pass

    @cli.command()
    @click.argument('out', type=click.File('w', atomic=True))
    @click.pass_context
    def s1(ctx, out):
        out.write('new1')
        ctx.call_on_rollback(lambda: events.append('s1_rb'))

    @cli.command()
    def s2():
        raise click.ClickException('recoverable')

    @cli.command()
    def s3():
        raise RuntimeError('fatal')
    r = CliRunner().invoke(cli, ['s1', str(f1), 's2', 's3'], standalone_mode=False)
    assert isinstance(r.exception, RuntimeError)
    with _tm.raises(90):
        _tm.obs(91, (str(r.exception), f1.read_text(encoding='utf-8'), events))
    _tm.obs(92, ())

def test_c019():
    e1 = click.ChainError([(2, 'bad', click.UsageError('bad input')), (3, 'ab', click.Abort())], [(1, 'ok', 42)])
    with _tm.raises(93):
        _tm.obs(94, (e1.results, e1.message, str(e1), e1.format_message(), e1.exit_code))
    e2 = click.ChainError([(1, 'stop', click.exceptions.Exit(7))], [])
    with _tm.raises(95):
        _tm.obs(96, (e2.format_message(), e2.exit_code))
    e3 = click.ChainError([(1, 'ab', click.Abort())], [])
    with _tm.raises(97):
        _tm.obs(98, (e3.exit_code,))
    _tm.obs(99, ())

def test_c020():

    @click.group(chain=True, chain_error_policy='continue', context_settings={'token_normalize_func': str.lower})
    def cli():
        pass

    @cli.command()
    def bad():
        raise click.ClickException('oops')
    r = CliRunner().invoke(cli, ['BAD'], standalone_mode=False)
    assert isinstance(r.exception, click.ChainError)
    with _tm.raises(100):
        _tm.obs(101, (r.exception.failures[0][:2], r.exception.format_message()))
    _tm.obs(102, ())

def test_c021():

    @click.group(chain=True, chain_error_policy='continue')
    def cli():
        pass

    @cli.result_callback()
    def done(results):
        click.echo('never printed')

    @cli.command()
    def ok():
        return 1

    @cli.command()
    def bad():
        raise click.UsageError('bad input')

    @cli.command()
    @click.pass_context
    def stop(ctx):
        ctx.exit(3)
    runner = CliRunner()
    r = runner.invoke(cli, ['ok', 'bad', 'stop', 'ok'])
    with _tm.raises(103):
        _tm.obs(104, (r.exit_code, r.output))
    assert isinstance(r.exception, SystemExit)
    with _tm.raises(105):
        _tm.obs(106, (r.exit_code, r.output))
    r_ns = runner.invoke(cli, ['ok', 'bad', 'stop', 'ok'], standalone_mode=False)
    assert isinstance(r_ns.exception, click.ChainError)
    with _tm.raises(107):
        _tm.obs(108, (r_ns.exception.results,))
    _tm.obs(109, ())

def test_c022():
    e1 = click.ChainError([(1, 'a', click.Abort()), (2, 'b', click.UsageError('u'))], [(3, 'c', 'ok')])
    with _tm.raises(110):
        _tm.obs(111, ([f[0] for f in e1.failures], e1.results, e1.exit_code))
    e2 = click.ChainError([(2, 'x', click.exceptions.Exit(5)), (4, 'y', click.ClickException('c'))], [])
    with _tm.raises(112):
        _tm.obs(113, (e2.exit_code,))
    _tm.obs(114, ())

def test_c023():
    err = click.ChainError([(1, 'u', click.UsageError('missing arg')), (2, 'a', click.Abort()), (3, 'e', click.exceptions.Exit(4))], [])
    expected = 'Chain failed in 3 command(s):\n  - u (stage 1): missing arg\n  - a (stage 2): Aborted!\n  - e (stage 3): Exited with code 4.'
    with _tm.raises(115):
        _tm.obs(116, (err.format_message(), str(err), err.message))
    assert not expected.endswith('\n')
    _tm.obs(117, ())

def test_c024(capsys):

    @click.group(chain=True, chain_error_policy='continue')
    def cli():
        pass

    @cli.command()
    def boom():
        raise click.ClickException('broken')
    with _tm.raises(118) as exc_info:
        _tm.obs(119, (cli.main(['boom'], prog_name='cli', standalone_mode=False),))
    with _tm.raises(120):
        _tm.obs(121, (exc_info.value.exit_code,))
    with _tm.raises(122) as sysexit:
        _tm.obs(123, (cli.main(['boom'], prog_name='cli', standalone_mode=True),))
    with _tm.raises(124):
        _tm.obs(125, (sysexit.value.code,))
    captured = capsys.readouterr()
    with _tm.raises(126):
        _tm.obs(127, (captured.err,))
    _tm.obs(128, ())
