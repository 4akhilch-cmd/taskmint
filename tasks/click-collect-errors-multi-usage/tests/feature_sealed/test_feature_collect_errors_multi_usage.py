import _taskmint_obs as _tm
import io
import click
import pytest
from click.core import ParameterSource
from click.shell_completion import ShellComplete
from click.testing import CliRunner

def test_c001():

    @click.command('demo')
    @click.option('--a', type=int)
    @click.option('--b', type=int)
    def cmd(a, b):
        click.echo(f'{a}:{b}')
    ctx_default = click.Context(cmd, info_name='demo')
    _tm.obs(0, (ctx_default.collect_errors, ctx_default.to_info_dict()))
    ctx_false = click.Context(cmd, info_name='demo', collect_errors=False)
    _tm.obs(1, (ctx_false.collect_errors, ctx_false.to_info_dict()))
    ctx_true = click.Context(cmd, info_name='demo', collect_errors=True)
    _tm.obs(2, (ctx_true.collect_errors, ctx_true.to_info_dict()['collect_errors']))
    with _tm.raises(3) as exc_info:
        cmd.main(['--a', 'bad1', '--b', 'bad2'], standalone_mode=False)
    assert type(exc_info.value) is click.BadParameter
    _tm.obs(4, ())

def test_c002():

    @click.group(context_settings={'collect_errors': True})
    def cli():
        pass

    @cli.command()
    @click.option('--a', type=int)
    @click.option('--b', type=int)
    @click.pass_context
    def inherited(ctx, a, b):
        click.echo(f"{ctx.collect_errors}|{ctx.to_info_dict().get('collect_errors')}")

    @cli.command(context_settings={'collect_errors': False})
    @click.option('--a', type=int)
    @click.option('--b', type=int)
    @click.pass_context
    def disabled(ctx, a, b):
        click.echo(f"{ctx.collect_errors}|{'collect_errors' in ctx.to_info_dict()}")
    runner = CliRunner()
    r_ok = runner.invoke(cli, ['inherited'])
    _tm.obs(5, (r_ok.exit_code, r_ok.output.strip()))
    r_dis = runner.invoke(cli, ['disabled'])
    _tm.obs(6, (r_dis.exit_code, r_dis.output.strip()))
    with _tm.raises(7) as exc_inh:
        cli.main(['inherited', '--a', 'x', '--b', 'y'], standalone_mode=False)
    _tm.obs(8, (len(exc_inh.value.errors),))
    with _tm.raises(9) as exc_dis:
        cli.main(['disabled', '--a', 'x', '--b', 'y'], standalone_mode=False)
    assert type(exc_dis.value) is click.BadParameter

    @click.group(chain=True, context_settings={'collect_errors': True})
    def chained():
        pass

    @chained.command()
    @click.option('--x', type=int)
    @click.option('--y', type=int)
    def step1(x, y):
        click.echo(f's1:{x}:{y}')

    @chained.command(context_settings={'collect_errors': False})
    @click.option('--p', type=int)
    @click.option('--q', type=int)
    def step2(p, q):
        click.echo(f's2:{p}:{q}')
    with _tm.raises(10) as exc_c1:
        chained.main(['step1', '--x', 'bad', '--y', 'bad'], standalone_mode=False)
    _tm.obs(11, (len(exc_c1.value.errors),))
    with _tm.raises(12) as exc_c2:
        chained.main(['step2', '--p', 'bad', '--q', 'bad'], standalone_mode=False)
    assert type(exc_c2.value) is click.BadParameter
    _tm.obs(13, ())

def test_c003():

    @click.command()
    def parent_cmd():
        pass

    @click.command()
    def child_cmd():
        pass
    p_true = click.Context(parent_cmd, collect_errors=True)
    p_false = click.Context(parent_cmd, collect_errors=False)
    _tm.obs(14, (click.Context(child_cmd, parent=p_true).collect_errors, click.Context(child_cmd, parent=p_true, collect_errors=False).collect_errors, click.Context(child_cmd, parent=p_false).collect_errors, click.Context(child_cmd, parent=p_false, collect_errors=True).collect_errors))
    _tm.obs(15, ())

def test_c004():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    @click.option('--host', required=True)
    @click.option('--flag', is_flag=True)
    @click.argument('coords', nargs=2, type=int, required=False)
    def cmd(port, host, flag, coords):
        click.echo(f'{host}:{port}:{flag}:{coords}')
    runner = CliRunner()
    ok = runner.invoke(cmd, ['--port', '8080', '--host', 'localhost', '--flag', '1', '2'])
    _tm.obs(16, (ok.exit_code, ok.output.strip()))
    with _tm.raises(17) as exc_nso:
        cmd.main(['--host', 'h', '--nope'], standalone_mode=False)
    assert type(exc_nso.value) is click.NoSuchOption
    with _tm.raises(18) as exc_bou:
        cmd.main(['--host', 'h', '--port'], standalone_mode=False)
    assert type(exc_bou.value) is click.BadOptionUsage
    with _tm.raises(19) as exc_bou2:
        cmd.main(['--host', 'h', '--flag=yes'], standalone_mode=False)
    assert type(exc_bou2.value) is click.BadOptionUsage
    with _tm.raises(20) as exc_bp:
        cmd.main(['--host', 'h', '--port', 'abc'], standalone_mode=False)
    assert type(exc_bp.value) is click.BadParameter
    with _tm.raises(21) as exc_mp:
        cmd.main(['--port', '80'], standalone_mode=False)
    assert type(exc_mp.value) is click.MissingParameter
    with _tm.raises(22) as exc_bau:
        cmd.main(['--host', 'h', '1'], standalone_mode=False)
    assert type(exc_bau.value) is click.BadArgumentUsage
    with _tm.raises(23) as exc_ue:
        cmd.main(['--host', 'h', '1', '2', 'extra'], standalone_mode=False)
    assert type(exc_ue.value) is click.UsageError
    _tm.obs(24, ())

def test_c005():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--a', type=int)
    @click.option('--b', type=int)
    @click.option('--c', required=True)
    def cmd(a, b, c):
        pass
    with _tm.raises(25) as exc_two:
        cmd.main(['--a', 'bad1', '--c', 'ok', '--b', 'bad2'], standalone_mode=False)
    err = exc_two.value
    assert isinstance(err, click.UsageError)
    _tm.obs(26, (err.exit_code,))
    assert isinstance(err.errors, tuple)
    _tm.obs(27, (len(err.errors), err.ctx))
    with _tm.raises(28) as exc_three:
        cmd.main(['--a', 'bad1', '--b', 'bad2'], standalone_mode=False)
    _tm.obs(29, (len(exc_three.value.errors),))
    _tm.obs(30, ())

def test_c006():

    @click.command(context_settings={'collect_errors': True})
    @click.version_option('2.5.0')
    @click.option('--port', type=int)
    @click.option('--pair', nargs=2, type=int)
    @click.option('--host', required=True)
    def serve(port, pair, host):
        pass
    runner = CliRunner()
    res_help = runner.invoke(serve, ['--unknown', '--port', 'abc', 'extra', '--help'])
    _tm.obs(31, (res_help.exit_code, res_help.output))
    res_ver = runner.invoke(serve, ['--unknown', '--port', 'abc', '--version'])
    _tm.obs(32, (res_ver.exit_code, res_ver.output))
    res_pair_help = runner.invoke(serve, ['--pair', '--help'])
    _tm.obs(33, (res_pair_help.exit_code, res_pair_help.output))
    _tm.obs(34, ())

def test_c007():
    ran = []

    def eager_exit(ctx, param, value):
        if value:
            ran.append('eager_exit')
            click.echo('EAGER_DONE')
            ctx.exit(0)

    def non_eager_cb(ctx, param, value):
        ran.append('non_eager')
        return value

    @click.command(context_settings={'collect_errors': True})
    @click.option('--diag', is_flag=True, is_eager=True, expose_value=False, callback=eager_exit)
    @click.option('--port', type=int, callback=non_eager_cb)
    @click.option('--req', required=True)
    def cli(port, req):
        pass
    runner = CliRunner()
    res = runner.invoke(cli, ['--unknown', '--port', 'bad', '--diag', 'extra'])
    _tm.obs(35, (ran, res.exit_code, res.output))

    def eager_fail(ctx, param, value):
        if value:
            raise click.BadParameter('eager boom', ctx=ctx, param=param)

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    @click.option('--check', is_flag=True, is_eager=True, callback=eager_fail)
    def cli2(port, check):
        pass
    with _tm.raises(36) as exc:
        cli2.main(['--port', 'bad', '--check'], standalone_mode=False)
    _tm.obs(37, (len(exc.value.errors), exc.value.errors[0].format_message(), exc.value.errors[1].format_message()))
    _tm.obs(38, ())

def test_c008():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    @click.option('--flag', is_flag=True)
    @click.option('--pair', nargs=2, type=int)
    def cmd(port, flag, pair):
        pass
    with _tm.raises(39) as exc:
        cmd.main(['--prot', '--flag=1', '--pair', 'onlyone'], standalone_mode=False)
    errs = exc.value.errors
    assert [type(e) for e in errs] == [click.NoSuchOption, click.BadOptionUsage, click.BadOptionUsage]
    _tm.obs(40, (errs[0].option_name, errs[0].format_message(), errs[0].format_message(), errs[1].option_name, errs[2].option_name))
    assert not any(('extra argument' in e.format_message() for e in errs))
    with _tm.raises(41) as exc2:
        cmd.main(['--flag=1', '--pair=-only'], standalone_mode=False)
    assert [type(e) for e in exc2.value.errors] == [click.BadOptionUsage, click.BadOptionUsage]
    _tm.obs(42, ())

def test_c009():
    observed = {}

    def record_v(ctx, param, value):
        observed['v'] = value
        return value

    def record_p(ctx, param, value):
        observed['p'] = value
        return value

    @click.command(context_settings={'collect_errors': True})
    @click.option('-v', is_flag=True, callback=record_v)
    @click.option('-p', type=int, callback=record_p)
    @click.option('-q', nargs=2, type=int)
    def cmd(v, p, q):
        pass
    observed.clear()
    with _tm.raises(43) as exc1:
        cmd.main(['-xvy'], standalone_mode=False)
    assert [type(e) for e in exc1.value.errors] == [click.NoSuchOption, click.NoSuchOption]
    _tm.obs(44, ([e.option_name for e in exc1.value.errors], observed['v']))
    observed.clear()
    with _tm.raises(45) as exc2:
        cmd.main(['-xvp', '8080', '-z'], standalone_mode=False)
    _tm.obs(46, ([e.option_name for e in exc2.value.errors], observed['v'], observed['p']))
    observed.clear()
    with _tm.raises(47) as exc3:
        cmd.main(['-xp9090', '-z'], standalone_mode=False)
    _tm.obs(48, ([e.option_name for e in exc3.value.errors], observed['p']))
    with _tm.raises(49) as exc4:
        cmd.main(['-xp'], standalone_mode=False)
    assert [type(e) for e in exc4.value.errors] == [click.NoSuchOption, click.BadOptionUsage]
    _tm.obs(50, (exc4.value.errors[0].option_name, exc4.value.errors[1].option_name))
    with _tm.raises(51) as exc5:
        cmd.main(['-xq1'], standalone_mode=False)
    assert [type(e) for e in exc5.value.errors] == [click.NoSuchOption, click.BadOptionUsage]
    assert not any(('extra argument' in e.format_message() for e in exc5.value.errors))
    _tm.obs(52, ())

def test_c010():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int, required=True)
    @click.option('--pair', nargs=2, type=int, multiple=True)
    @click.argument('coords', nargs=2, type=int, required=True)
    def cmd(port, pair, coords):
        pass
    with _tm.raises(53) as exc:
        cmd.main(['1', '--port'], standalone_mode=False)
    errs = exc.value.errors
    assert [type(e) for e in errs] == [click.BadOptionUsage, click.BadArgumentUsage]
    assert not any((isinstance(e, click.MissingParameter) for e in errs))
    with _tm.raises(54) as exc2:
        cmd.main(['--port', '80', '1', '2', '--pair', 'bad', '2', '--pair'], standalone_mode=False)
    assert [type(e) for e in exc2.value.errors] == [click.BadOptionUsage, click.BadParameter]
    _tm.obs(55, ())

def test_c011():

    @click.command(context_settings={'collect_errors': True, 'ignore_unknown_options': True, 'token_normalize_func': str.lower})
    @click.option('--port', type=int)
    @click.option('--host', required=True)
    @click.argument('rest', nargs=-1)
    def cmd(port, host, rest):
        click.echo(f'{host}:{port}:{list(rest)}')
    runner = CliRunner()
    ok = runner.invoke(cmd, ['--PORT', '80', '--HOST', 'box', '-xz', '--mystery', '--', '--literal'])
    _tm.obs(56, (ok.exit_code, ok.output.strip()))
    with _tm.raises(57) as exc:
        cmd.main(['--PORT', 'bad', '--mystery', '--', '--literal'], standalone_mode=False)
    assert [type(e) for e in exc.value.errors] == [click.BadParameter, click.MissingParameter]

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    def strict(port):
        pass
    with _tm.raises(58) as exc2:
        strict.main(['--port', 'bad', '--', '--not-an-option'], standalone_mode=False)
    errs2 = exc2.value.errors
    _tm.obs(59, (len(errs2),))
    assert isinstance(errs2[0], click.BadParameter)
    assert type(errs2[1]) is click.UsageError
    _tm.obs(60, (errs2[1].format_message(),))
    _tm.obs(61, ())

def test_c012():
    cb_log = []

    def port_cb(ctx, param, value):
        cb_log.append(('port', value))
        if value is not None and value < 1024:
            ctx.fail('port must be >= 1024')
        return value

    def mode_cb(ctx, param, value):
        cb_log.append(('mode', value))
        if value == 'bad':
            raise click.BadParameter('disallowed mode', ctx=ctx, param=param)
        if value == 'crash':
            raise RuntimeError('unexpected callback bug')
        if value == 'abort':
            raise click.Abort()
        return value

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int, callback=port_cb)
    @click.option('--mode', callback=mode_cb)
    def cmd(port, mode):
        pass
    cb_log.clear()
    with _tm.raises(62) as exc1:
        cmd.main(['--port', 'abc', '--mode', 'bad'], standalone_mode=False)
    _tm.obs(63, (cb_log, len(exc1.value.errors)))
    cb_log.clear()
    with _tm.raises(64) as exc2:
        cmd.main(['--port', '80', '--mode', 'bad'], standalone_mode=False)
    _tm.obs(65, (cb_log, len(exc2.value.errors), exc2.value.errors[0].format_message(), exc2.value.errors[1].format_message()))
    with _tm.raises(66):
        cmd.main(['--port', 'abc', '--mode', 'crash'], standalone_mode=False)
    with _tm.raises(67):
        cmd.main(['--port', 'abc', '--mode', 'abort'], standalone_mode=False)
    _tm.obs(68, ())

def test_c013(monkeypatch):
    snapshot = {}

    def inspect_slot(ctx, param, value):
        snapshot['val'] = ctx.params.get('target')
        snapshot['src'] = ctx.get_parameter_source('target')
        return value

    @click.command(context_settings={'collect_errors': True})
    @click.option('--good', 'target', flag_value=10, default=True)
    @click.option('--bad-env', 'target', envvar='CLICK_COLLECT_BAD_NUM', type=int)
    @click.option('--probe', type=int, default=1, callback=inspect_slot)
    def feat_env(target, probe):
        pass
    monkeypatch.setenv('CLICK_COLLECT_BAD_NUM', 'not-an-int')
    with _tm.raises(69) as exc1:
        feat_env.main(['--unknown'], standalone_mode=False)
    _tm.obs(70, (snapshot['val'],))
    assert snapshot['src'] == ParameterSource.DEFAULT
    _tm.obs(71, (len(exc1.value.errors),))
    snapshot2 = {}

    def fail_cb(ctx, param, value):
        raise click.BadParameter('sibling failed', ctx=ctx, param=param)

    def inspect_slot2(ctx, param, value):
        snapshot2['val'] = ctx.params.get('mode')
        snapshot2['src'] = ctx.get_parameter_source('mode')
        return value

    @click.command(context_settings={'collect_errors': True})
    @click.option('--fast', 'mode', flag_value='fast')
    @click.option('--slow', 'mode', flag_value='slow', callback=fail_cb)
    @click.option('--probe', type=int, default=1, callback=inspect_slot2)
    def feat_cli(mode, probe):
        pass
    with _tm.raises(72) as exc2:
        feat_cli.main(['--fast', '--unknown'], standalone_mode=False)
    _tm.obs(73, (snapshot2['val'],))
    assert snapshot2['src'] == ParameterSource.COMMANDLINE
    _tm.obs(74, (len(exc2.value.errors),))
    snapshot3 = {}

    def inspect_slot3(ctx, param, value):
        snapshot3['val'] = ctx.params.get('choice')
        snapshot3['src'] = ctx.get_parameter_source('choice')
        return value

    @click.command(context_settings={'collect_errors': True})
    @click.option('--bad-first', 'choice', envvar='CLICK_COLLECT_BAD_NUM', type=int)
    @click.option('--fallback', 'choice', flag_value=42, default=True)
    @click.option('--probe', type=int, default=1, callback=inspect_slot3)
    def feat_empty_first(choice, probe):
        pass
    with _tm.raises(75) as exc3:
        feat_empty_first.main(['--unknown'], standalone_mode=False)
    _tm.obs(76, (snapshot3['val'],))
    assert snapshot3['src'] == ParameterSource.DEFAULT
    _tm.obs(77, (len(exc3.value.errors),))
    snapshot4 = {}

    def inspect_slot4(ctx, param, value):
        snapshot4['src'] = ctx.get_parameter_source('solo')
        return value

    @click.command(context_settings={'collect_errors': True})
    @click.option('--bad-solo', 'solo', envvar='CLICK_COLLECT_BAD_NUM', type=int)
    @click.option('--probe', type=int, default=1, callback=inspect_slot4)
    def feat_solo_fail(solo, probe):
        pass
    with _tm.raises(78) as exc4:
        feat_solo_fail.main(['--unknown'], standalone_mode=False)
    _tm.obs(79, (snapshot4['src'], len(exc4.value.errors)))
    _tm.obs(80, ())

def test_c014():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--num', type=int, multiple=True)
    @click.option('--triple', nargs=3, type=int)
    @click.argument('vals', nargs=-1, type=int)
    def cmd(num, triple, vals):
        pass
    with _tm.raises(81) as exc:
        cmd.main(['--num', 'a', '--num', '10', '--num', 'b', '--triple', 't1', '5', 't3', 'v1', '9', 'v3'], standalone_mode=False)
    errs = exc.value.errors
    _tm.obs(82, (len(errs),))
    msgs = [e.format_message() for e in errs]
    _tm.obs(83, (msgs[0], msgs[1], msgs, errs[4].param.name, errs[5].param.name))
    for e in errs:
        assert isinstance(e, click.BadParameter)
        _tm.obs(84, (e.param, e.ctx))
    with _tm.raises(85) as exc_m1:
        cmd.main(['--num', 'a', '--num', '10'], standalone_mode=False)
    assert type(exc_m1.value) is click.BadParameter
    with _tm.raises(86) as exc_n1:
        cmd.main(['--triple', '1', 'bad', '3'], standalone_mode=False)
    assert type(exc_n1.value) is click.BadParameter
    _tm.obs(87, ())

def test_c015():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--item', type=click.Tuple([int, click.Choice(['a', 'b']), float]))
    def cmd(item):
        pass
    with _tm.raises(88) as exc:
        cmd.main(['--item', 'bad_int', 'z', 'bad_float'], standalone_mode=False)
    errs = exc.value.errors
    _tm.obs(89, (len(errs), errs[0].format_message(), errs[1].format_message(), errs[2].format_message()))
    for e in errs:
        assert isinstance(e, click.BadParameter)
        _tm.obs(90, (e.param, e.ctx))
    with _tm.raises(91) as exc_one:
        cmd.main(['--item', '7', 'z', '1.5'], standalone_mode=False)
    assert type(exc_one.value) is click.BadParameter
    ctx = click.Context(cmd, collect_errors=True)
    tup = click.Tuple([int, click.Choice(['a', 'b']), float])
    with _tm.raises(92) as exc_len:
        tup.convert(('1',), None, ctx)
    assert type(exc_len.value) is click.BadParameter
    _tm.obs(93, (exc_len.value.format_message(),))
    ctx_off = click.Context(cmd, collect_errors=False)
    with _tm.raises(94) as exc_off:
        tup.convert(('bad_int', 'z', 'bad_float'), None, ctx_off)
    assert type(exc_off.value) is click.BadParameter
    _tm.obs(95, ())

def test_c016():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--pair', type=(int, click.Choice(['a', 'b'])), multiple=True)
    @click.option('--token', prompt='Token', required=True)
    def cmd(pair, token):
        pass
    with _tm.raises(96) as exc_single:
        cmd.main(['--pair', 'bad', 'a', '--token', 'secret'], standalone_mode=False)
    assert type(exc_single.value) is click.BadParameter
    with _tm.raises(97) as exc_multi:
        cmd.main(['--pair', 'bad1', 'z1', '--pair', '5', 'z2', '--token', 'secret'], standalone_mode=False)
    msgs = [e.format_message() for e in exc_multi.value.errors]
    _tm.obs(98, (len(msgs), msgs[0], msgs[1], msgs))
    _tm.obs(99, ())

def test_c017():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    def cmd(port):
        pass
    with _tm.raises(100) as exc1:
        cmd.main(['--port', 'bad', 'one'], standalone_mode=False)
    _tm.obs(101, (len(exc1.value.errors), exc1.value.errors[1].format_message()))
    with _tm.raises(102) as exc2:
        cmd.main(['--port', 'bad', 'one', 'two'], standalone_mode=False)
    _tm.obs(103, (len(exc2.value.errors), exc2.value.errors[1].format_message()))

    @click.command(context_settings={'collect_errors': True, 'allow_extra_args': True})
    @click.option('--a', type=int)
    @click.option('--b', type=int)
    def allow_cmd(a, b):
        pass
    with _tm.raises(104) as exc3:
        allow_cmd.main(['--a', 'bad1', '--b', 'bad2', 'extra1', 'extra2'], standalone_mode=False)
    _tm.obs(105, (len(exc3.value.errors),))
    assert not any(('extra argument' in e.format_message() for e in exc3.value.errors))
    _tm.obs(106, ())

def test_c018():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    @click.option('--req-tok', prompt='ReqToken', required=True)
    @click.option('--opt-tok', prompt='OptToken', required=False)
    def cmd(port, req_tok, opt_tok):
        click.echo(f'{port}|{req_tok}|{opt_tok}')
    runner = CliRunner()
    res_ok = runner.invoke(cmd, ['--port', '443'], input='sec1\nopt2\n')
    _tm.obs(107, (res_ok.exit_code, res_ok.output))
    res_param_err = runner.invoke(cmd, ['--port', 'bad'], input='')
    _tm.obs(108, (res_param_err.exit_code, res_param_err.output))
    res_parser_err = runner.invoke(cmd, ['--unknown'], input='')
    _tm.obs(109, (res_parser_err.exit_code, res_parser_err.output))

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    @click.option('--secret', prompt='Secret', prompt_required=False)
    def cmd_opt_prompt(port, secret):
        pass
    res_flag_prompt = runner.invoke(cmd_opt_prompt, ['--unknown', '--port', 'bad', '--secret'], input='')
    _tm.obs(110, (res_flag_prompt.exit_code, res_flag_prompt.output))
    _tm.obs(111, ())

def test_c019():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int, required=True)
    @click.option('--host', required=True)
    @click.option('--pair', type=(int, click.Choice(['alpha', 'beta'])))
    def cmd(port, host, pair):
        pass
    ctx = cmd.make_context('cmd', ['--unknown', '--port', 'bad', '--pair', 'x', 'y', 'extra'], resilient_parsing=True)
    _tm.obs(112, (ctx.collect_errors, ctx.resilient_parsing, ctx.params['port']))
    sc = ShellComplete(cmd, {'collect_errors': True}, 'cmd', '_CMD_COMPLETE')
    completions = sc.get_completions(['--unknown', '--port', 'bad'], '--h')
    assert any((item.value == '--host' for item in completions))
    _tm.obs(113, ())

def test_c020():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    @click.option('--host', required=True)
    @click.option('-v', is_flag=True)
    def serve(port, host, v):
        click.echo(f'{host}:{port}')
    with _tm.raises(114) as exc:
        serve.main(['-xvy', '--port', 'abc', 'extra'], standalone_mode=False)
    _tm.obs(115, (len(exc.value.errors),))
    runner = CliRunner()
    res = runner.invoke(serve, ['-xvy', '--port', 'abc', 'extra'])
    _tm.obs(116, (res.exit_code, res.output))
    _tm.obs(117, ())

def test_c021():
    assert click.MultiUsageError is click.exceptions.MultiUsageError
    assert issubclass(click.MultiUsageError, click.UsageError)
    _tm.obs(118, (click.MultiUsageError.exit_code,))
    with _tm.raises(119):
        click.MultiUsageError([])
    with _tm.raises(120):
        click.MultiUsageError(())
    with _tm.raises(121):
        click.MultiUsageError([click.UsageError('ok'), ValueError('nope')])
    with _tm.raises(122):
        click.MultiUsageError([click.ClickException('not a usage error')])

    @click.command('app')
    def app():
        pass
    ctx1 = click.Context(app, info_name='app')
    ctx2 = click.Context(app, info_name='other')
    e1 = click.UsageError('first', ctx=ctx1)
    e2 = click.UsageError('second')
    source_list = [e1, e2]
    err_default_ctx = click.MultiUsageError(source_list)
    source_list.append(click.UsageError('mutated'))
    assert err_default_ctx.errors == (e1, e2)
    assert isinstance(err_default_ctx.errors, tuple)
    assert err_default_ctx.ctx is ctx1
    err_explicit_ctx = click.MultiUsageError([e1, e2], ctx=ctx2)
    assert err_explicit_ctx.ctx is ctx2
    err_no_ctx = click.MultiUsageError([e2])
    _tm.obs(123, (err_no_ctx.ctx,))
    _tm.obs(124, ())

def test_c022():

    @click.command('demo')
    def demo():
        pass
    ctx = click.Context(demo, info_name='demo', collect_errors=True)
    e1 = click.UsageError('alpha problem', ctx=ctx)
    e2 = click.UsageError('beta problem', ctx=ctx)
    err_with_ctx = click.MultiUsageError([e1, e2], ctx=ctx)
    _tm.obs(125, (err_with_ctx.format_message(),))
    buf = io.StringIO()
    err_with_ctx.show(file=buf)
    out = buf.getvalue()
    _tm.obs(126, (out,))
    err_no_ctx = click.MultiUsageError([click.UsageError('only one'), click.UsageError('only two')])
    buf_no_ctx = io.StringIO()
    err_no_ctx.show(file=buf_no_ctx)
    _tm.obs(127, (buf_no_ctx.getvalue(),))
    _tm.obs(128, ())

def test_c023():

    def eager_err(ctx, param, value):
        if value:
            raise click.BadParameter('eager failure', ctx=ctx, param=param)

    @click.command(context_settings={'collect_errors': True})
    @click.option('--first', type=int)
    @click.option('--second', required=True)
    @click.option('--third', type=(int, click.Choice(['ok'])), multiple=True)
    @click.option('--eager', is_flag=True, is_eager=True, callback=eager_err)
    def cmd(first, second, third, eager):
        pass
    with _tm.raises(129) as exc:
        cmd.main(['--third', 't1', 'bad_c', '--first', 'f1', 'extra_pos', '--bogus-a', '-xy', '--eager'], standalone_mode=False)
    msgs = [e.format_message() for e in exc.value.errors]
    _tm.obs(130, (len(msgs), msgs[0], msgs[1], msgs))
    _tm.obs(131, ())

def test_c024():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--alpha', type=int)
    @click.option('--beta', required=True)
    @click.option('--gamma', type=int)
    @click.option('--delta', required=True)
    def cmd(alpha, beta, gamma, delta):
        pass
    with _tm.raises(132) as exc:
        cmd.main(['--gamma', 'g_bad', '--alpha', 'a_bad', 'extra1', 'extra2'], standalone_mode=False)
    msgs = [e.format_message() for e in exc.value.errors]
    _tm.obs(133, (len(msgs), msgs[0], msgs[1], msgs))
    _tm.obs(134, ())

def test_c025():

    @click.command(context_settings={'collect_errors': False})
    @click.option('--port', type=int)
    def strict_cmd(port):
        pass
    with _tm.raises(135) as exc_extra:
        strict_cmd.main(['unexpected'], standalone_mode=False)
    assert type(exc_extra.value) is click.UsageError
    _tm.obs(136, (exc_extra.value.format_message(),))

    @click.command(context_settings={'collect_errors': True})
    @click.option('--old', deprecated=True, default='d')
    def dep_cmd(old):
        click.echo(f'old={old}')
    runner = CliRunner()
    res_def = runner.invoke(dep_cmd, [], color=True)
    _tm.obs(137, (res_def.stderr, res_def.exit_code, res_def.stdout))
    res_map = runner.invoke(dep_cmd, [], default_map={'old': 'm'}, color=True)
    _tm.obs(138, (res_map.stderr, res_map.exit_code, res_map.stdout))
    res_cli = runner.invoke(dep_cmd, ['--old', 'x'], color=True)
    _tm.obs(139, (res_cli.stderr, res_cli.exit_code, res_cli.stdout))
    _tm.obs(140, ())

def test_c026():

    @click.command()
    @click.option('--port', type=int, required=True)
    @click.option('--host', required=True)
    def cmd(port, host):
        pass
    ctx = click.Context(cmd, info_name='cmd', collect_errors=True)
    with _tm.raises(141) as exc1:
        cmd.parse_args(ctx, ['--port'])
    assert [type(e) for e in exc1.value.errors] == [click.BadOptionUsage, click.MissingParameter]
    with _tm.raises(142) as exc2:
        cmd.parse_args(ctx, ['--host', 'localhost'])
    assert type(exc2.value) is click.MissingParameter
    _tm.obs(143, (exc2.value.param, exc2.value.param.name))
    rest = cmd.parse_args(ctx, ['--port', '8080', '--host', 'localhost'])
    _tm.obs(144, (rest, ctx.params['port'], ctx.params['host']))
    _tm.obs(145, ())

def test_c027():

    @click.command('other')
    def other_cmd():
        pass
    other_ctx = click.Context(other_cmd, info_name='other')
    other_param = click.Option(['--other'])

    class UnboundBadType(click.ParamType):
        name = 'unbound'

        def convert(self, value, param, ctx):
            if value == 'ok':
                return 'ok'
            if value == 'pre':
                raise click.BadParameter('prebound error', ctx=other_ctx, param=other_param)
            raise click.BadParameter(f'unbound:{value}')

    @click.command(context_settings={'collect_errors': True})
    @click.option('--vals', type=UnboundBadType(), multiple=True)
    @click.option('--pair', type=click.Tuple([UnboundBadType(), UnboundBadType()]))
    def cmd(vals, pair):
        pass
    vals_opt = cmd.params[0]
    pair_opt = cmd.params[1]
    ctx = click.Context(cmd, info_name='cmd', collect_errors=True)
    with _tm.raises(146) as exc_m:
        vals_opt.type_cast_value(ctx, ('bad1', 'pre'))
    e_unbound, e_prebound = exc_m.value.errors
    assert isinstance(e_unbound, click.BadParameter)
    assert e_unbound.ctx is ctx
    assert e_unbound.param is vals_opt
    _tm.obs(147, (e_unbound.format_message(),))
    assert isinstance(e_prebound, click.BadParameter)
    assert e_prebound.ctx is other_ctx
    assert e_prebound.param is other_param
    with _tm.raises(148) as exc_m_one:
        vals_opt.type_cast_value(ctx, ('bad1', 'ok'))
    assert type(exc_m_one.value) is click.BadParameter
    assert exc_m_one.value.ctx is ctx
    assert exc_m_one.value.param is vals_opt
    with _tm.raises(149) as exc_t:
        pair_opt.type.convert(('bad1', 'pre'), pair_opt, ctx)
    t_unbound, t_prebound = exc_t.value.errors
    assert t_unbound.ctx is ctx
    assert t_unbound.param is pair_opt
    assert t_prebound.ctx is other_ctx
    assert t_prebound.param is other_param
    with _tm.raises(150) as exc_t_one:
        pair_opt.type.convert(('bad1', 'ok'), pair_opt, ctx)
    assert type(exc_t_one.value) is click.BadParameter
    assert exc_t_one.value.ctx is ctx
    assert exc_t_one.value.param is pair_opt
    _tm.obs(151, ())

def test_c028():

    @click.command(context_settings={'collect_errors': True})
    @click.option('--port', type=int)
    @click.option('--secret', prompt='Secret', prompt_required=False)
    @click.option('--mode', is_flag=False, flag_value='auto')
    def cmd(port, secret, mode):
        click.echo(f'{port}|{secret}|{mode}')
    runner = CliRunner()
    res_prompt = runner.invoke(cmd, ['--port', '80', '--secret'], input='s3cr3t\n')
    _tm.obs(152, (res_prompt.exit_code, res_prompt.output))
    res_flag = runner.invoke(cmd, ['--mode'], input='')
    _tm.obs(153, (res_flag.exit_code, res_flag.output.strip()))
    ctx = cmd.make_context('cmd', ['--secret'], resilient_parsing=True)
    _tm.obs(154, (ctx.params['secret'],))
    _tm.obs(155, ())
