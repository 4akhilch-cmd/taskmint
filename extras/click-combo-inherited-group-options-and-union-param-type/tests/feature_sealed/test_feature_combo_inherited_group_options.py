from __future__ import annotations
import _taskmint_obs as _tm
import pytest
import click
from click.testing import CliRunner

def test_c001():
    opt_true = click.Option(['--verbose'], is_flag=True, inherit=True)
    with _tm.raises(0):
        _tm.obs(1, (opt_true.inherit, opt_true.to_info_dict()['inherit']))
    opt_false = click.Option(['--quiet'], is_flag=True)
    with _tm.raises(2):
        _tm.obs(3, (opt_false.inherit, opt_false.to_info_dict()))
    _tm.obs(4, ())

def test_c002():
    with _tm.raises(5):
        _tm.obs(6, (click.Option(['--version'], is_flag=True, is_eager=True, inherit=True),))

    @click.command()
    @click.option('--name', inherit=True, default='world')
    def cmd(name):
        click.echo(name)
    r = CliRunner().invoke(cmd, ['--name', 'alice'])
    with _tm.raises(7):
        _tm.obs(8, (r.exit_code, r.output))
    _tm.obs(9, ())

def test_c003():

    @click.group()
    @click.option('--env', default='dev', inherit=True)
    def root(env):
        click.echo(f'root:{env}')

    @root.group()
    def mid():
        click.echo('mid')

    @mid.command()
    def leaf():
        click.echo('leaf')
    r = CliRunner().invoke(root, ['mid', 'leaf', '--env', 'prod'])
    with _tm.raises(10):
        _tm.obs(11, (r.exit_code, r.output))
    _tm.obs(12, ())

def test_c004():

    @click.group(context_settings={'token_normalize_func': str.lower})
    @click.option('--env', default='dev', inherit=True)
    @click.option('--local-only', is_flag=True)
    def cli(env, local_only):
        click.echo(f'env={env}')

    @cli.command()
    def run():
        click.echo('run')
    runner = CliRunner()
    r1 = runner.invoke(cli, ['run', '--ENV', 'staging'])
    with _tm.raises(13):
        _tm.obs(14, (r1.exit_code, r1.output))
    r2 = runner.invoke(cli, ['run', '--local-only'])
    with _tm.raises(15):
        _tm.obs(16, (r2.exit_code, r2.output))
    _tm.obs(17, ())

def test_c005():

    @click.group()
    @click.option('-f', '--format', 'fmt', default='text', inherit=True)
    def root(fmt):
        click.echo(f'root:{fmt}')

    @root.group()
    @click.option('-f', '--file', default='none')
    def mid(file):
        click.echo(f'mid:{file}')

    @mid.command()
    def leaf():
        click.echo('leaf')
    runner = CliRunner()
    r = runner.invoke(root, ['mid', 'leaf', '--format', 'json'])
    with _tm.raises(18):
        _tm.obs(19, (r.exit_code, r.output))
    _tm.obs(20, ())

def test_c006():

    @click.group()
    @click.option('--mode', default='root_def', inherit=True)
    def root(mode):
        click.echo(f'root:{mode}')

    @root.group()
    @click.option('--mode', default='mid_def', inherit=True)
    def mid(mode):
        click.echo(f'mid:{mode}')

    @mid.command()
    @click.pass_context
    def leaf(ctx):
        click.echo(f"leaf:{ctx.get_inherited_param('mode')}")
    r = CliRunner().invoke(root, ['mid', 'leaf', '--mode', 'custom'])
    with _tm.raises(21):
        _tm.obs(22, (r.exit_code, r.output))
    _tm.obs(23, ())

def test_c007():
    events = []

    @click.group()
    @click.option('--config', default='default.cfg', inherit=True)
    @click.pass_context
    def cli(ctx, config):
        events.append(('group', config, ctx.get_parameter_source('config').name))

    @cli.command()
    def run():
        events.append(('run',))
    r = CliRunner().invoke(cli, ['run', '--config', 'prod.cfg'])
    with _tm.raises(24):
        _tm.obs(25, (events, r.exit_code, r.output))
    _tm.obs(26, ())

def test_c008():

    @click.group()
    @click.option('--debug', is_flag=True, inherit=True)
    def cli(debug):
        click.echo(f'debug={debug}')

    @cli.command()
    def sub():
        click.echo('ok')
    r = CliRunner().invoke(cli, ['sub', '--debug'])
    with _tm.raises(27):
        _tm.obs(28, (r.exit_code, r.output))
    _tm.obs(29, ())

def test_c009():

    @click.group()
    @click.option('-v', count=True, inherit=True)
    @click.option('--tag', multiple=True, inherit=True)
    @click.option('--mode', default='a', inherit=True)
    def cli(v, tag, mode):
        click.echo(f'v={v}|tag={list(tag)}|mode={mode}')

    @cli.command()
    def run():
        pass
    r = CliRunner().invoke(cli, ['-v', '--tag', 't1', '--mode', 'first', 'run', '-vv', '--tag', 't2', '--mode', 'second'])
    with _tm.raises(30):
        _tm.obs(31, (r.exit_code, r.output))
    _tm.obs(32, ())

def test_c010():

    @click.group()
    @click.option('--mode', default='dev', inherit=True)
    @click.pass_context
    def cli(ctx, mode):
        click.echo(f"{mode}:{ctx.get_parameter_source('mode').name}")

    @cli.command()
    def run():
        pass
    r = CliRunner().invoke(cli, ['--mode', 'prod', 'run'])
    with _tm.raises(33):
        _tm.obs(34, (r.exit_code, r.output))
    _tm.obs(35, ())

def test_c011():

    @click.group()
    @click.option('-v', count=True, inherit=True)
    def cli(v):
        click.echo(f'v={v}')

    @cli.command()
    @click.option('-x', is_flag=True)
    @click.option('-o', default='')
    def run(x, o):
        click.echo(f'x={x},o={o}')
    runner = CliRunner()
    r1 = runner.invoke(cli, ['run', '-vx'])
    with _tm.raises(36):
        _tm.obs(37, (r1.exit_code, r1.output))
    r2 = runner.invoke(cli, ['run', '-xvo', 'out.txt'])
    with _tm.raises(38):
        _tm.obs(39, (r2.exit_code, r2.output))
    _tm.obs(40, ())

def test_c012():

    @click.group()
    @click.option('-v', '--verbose', count=True, inherit=True)
    def cli(verbose):
        click.echo(f'v={verbose}')

    @cli.command()
    @click.argument('items', nargs=-1)
    def run(items):
        click.echo(' '.join(items))
    r = CliRunner().invoke(cli, ['run', '-v', '--', '-v', '--verbose'])
    with _tm.raises(41):
        _tm.obs(42, (r.exit_code, r.output))
    _tm.obs(43, ())

def test_c013():

    @click.group(chain=True)
    @click.option('-v', count=True, inherit=True)
    @click.option('--tag', multiple=True, inherit=True)
    @click.option('--mode', default='init', inherit=True)
    def cli(v, tag, mode):
        click.echo(f'g:v={v},tag={list(tag)},mode={mode}')

    @cli.command()
    def s1():
        click.echo('s1')

    @cli.command()
    def s2():
        click.echo('s2')
    r = CliRunner().invoke(cli, ['s1', '-v', '--tag', 'a', '--mode', 'm1', 's2', '-vv', '--tag', 'b', '--mode', 'm2'])
    with _tm.raises(44):
        _tm.obs(45, (r.exit_code, r.output))
    _tm.obs(46, ())

def test_c014():

    @click.group(chain=True)
    @click.option('--mode', default='root', inherit=True)
    def cli(mode):
        click.echo(f'g:{mode}')

    @cli.command()
    @click.option('--mode', default='local')
    def s1(mode):
        click.echo(f's1:{mode}')

    @cli.command()
    def s2():
        click.echo('s2')
    r = CliRunner().invoke(cli, ['s1', '--mode', 'local_val', 's2', '--mode', 'group_val'])
    with _tm.raises(47):
        _tm.obs(48, (r.exit_code, r.output))
    _tm.obs(49, ())

def test_c015():
    seen = []

    def cb(ctx, param, value):
        seen.append(ctx.info_name)
        return value

    @click.group()
    @click.option('--num', type=int, inherit=True, callback=cb)
    def cli(num):
        click.echo(f'num={num}')

    @cli.command()
    def run():
        pass
    runner = CliRunner()
    r_ok = runner.invoke(cli, ['run', '--num', '42'])
    with _tm.raises(50):
        _tm.obs(51, (seen, r_ok.exit_code, r_ok.output))
    r_bad = runner.invoke(cli, ['run', '--num', 'notanint'], standalone_mode=False)
    assert isinstance(r_bad.exception, click.BadParameter)
    with _tm.raises(52):
        _tm.obs(53, (r_bad.exception.ctx.info_name,))
    _tm.obs(54, ())

def test_c016():
    called = []

    @click.group()
    @click.option('--env', default='dev', inherit=True)
    def cli(env):
        called.append(env)

    @cli.command()
    def run():
        called.append('run')
    r = CliRunner().invoke(cli, ['run', '--help'])
    with _tm.raises(55):
        _tm.obs(56, (called, r.exit_code, r.output))
    _tm.obs(57, ())

def test_c017():

    @click.group()
    @click.option('--root-opt', inherit=True, help='From root.')
    @click.option('--root-hidden', inherit=True, hidden=True, help='Hidden.')
    def root(root_opt, root_hidden):
        pass

    @root.group()
    @click.option('--mid-opt', inherit=True, help='From mid.')
    def mid(mid_opt):
        pass

    @mid.command()
    def leaf():
        pass
    out = CliRunner().invoke(root, ['mid', 'leaf', '--help']).output
    with _tm.raises(58):
        _tm.obs(59, (out,))
    _tm.obs(60, ())

def test_c018():

    @click.group()
    @click.option('--fmt', inherit=True, help='Format.')
    def cli(fmt):
        pass

    @cli.command()
    @click.option('--fmt', help='Local format.')
    def shadowed(fmt):
        pass
    out = CliRunner().invoke(cli, ['shadowed', '--help']).output
    with _tm.raises(61):
        _tm.obs(62, (out,))
    _tm.obs(63, ())

def test_c019():
    from click.shell_completion import ShellComplete

    @click.group()
    @click.option('--format', type=click.Choice(['json', 'yaml']), inherit=True)
    @click.option('-v', '--verbose', count=True, inherit=True)
    def cli(format, verbose):
        pass

    @cli.command()
    def export():
        pass
    comp = ShellComplete(cli, {}, 'cli', '_CLI_COMPLETE')
    with _tm.raises(64):
        _tm.obs(65, ([i.value for i in comp.get_completions(['export'], '--f')], comp.get_completions(['--format', 'json', 'export'], '--f'), comp.get_completions(['export', '--format', 'json'], '--f'), [i.value for i in comp.get_completions(['-v', 'export'], '--v')]))
    _tm.obs(66, ())

def test_c020():
    from click.shell_completion import ShellComplete

    @click.group()
    @click.option('--format', type=click.Choice(['json', 'yaml']), inherit=True)
    def cli(format):
        pass

    @cli.command()
    def export():
        pass
    comp = ShellComplete(cli, {}, 'cli', '_CLI_COMPLETE')
    with _tm.raises(67):
        _tm.obs(68, ([i.value for i in comp.get_completions(['export', '--format'], 'j')],))
    _tm.obs(69, ())

def test_c021():
    cmd_root = click.Command('root')
    cmd_mid = click.Command('mid')
    cmd_leaf = click.Command('leaf')
    root_ctx = click.Context(cmd_root)
    root_ctx.params['a'] = 'from_root'
    root_ctx.params['falsy_none'] = None
    root_ctx.params['falsy_false'] = False
    root_ctx.params['falsy_zero'] = 0
    mid_ctx = click.Context(cmd_mid, parent=root_ctx)
    mid_ctx.params['a'] = 'from_mid'
    mid_ctx.params['falsy_none'] = None
    leaf_ctx = click.Context(cmd_leaf, parent=mid_ctx)
    with _tm.raises(70):
        _tm.obs(71, (leaf_ctx.get_inherited_param('a'), leaf_ctx.get_inherited_param('falsy_none', 'fallback'), leaf_ctx.get_inherited_param('falsy_false', True), leaf_ctx.get_inherited_param('falsy_zero', 99)))
    _tm.obs(72, ())

def test_c022():
    root_ctx = click.Context(click.Command('root'))
    child_ctx = click.Context(click.Command('child'), parent=root_ctx)
    with _tm.raises(73):
        _tm.obs(74, (child_ctx.get_inherited_param('nope'), child_ctx.get_inherited_param('nope', 'default_val')))
    _tm.obs(75, ())

def test_c023():
    events = []

    def reg_close(ctx, param, value):
        ctx.call_on_close(lambda: events.append('anc_close'))
        return value

    @click.group()
    @click.option('--init', default='x', callback=reg_close)
    @click.option('--flag', is_flag=True, inherit=True)
    @click.pass_context
    def root(ctx, init, flag):
        events.append(('root', ctx.invoked_subcommand, flag))

    @root.group()
    @click.pass_context
    def mid(ctx):
        events.append(('mid', ctx.invoked_subcommand))

    @mid.command()
    def leaf():
        events.append('leaf')
    r = CliRunner().invoke(root, ['mid', 'leaf', '--flag'])
    with _tm.raises(76):
        _tm.obs(77, (events, r.exit_code, r.output))
    _tm.obs(78, ())

def test_c024():

    @click.group()
    @click.option('--color/--no-color', default=False, inherit=True)
    def cli(color):
        click.echo(f'color={color}')

    @cli.command()
    def run():
        pass
    runner = CliRunner()
    r1 = runner.invoke(cli, ['run', '--color'])
    with _tm.raises(79):
        _tm.obs(80, (r1.exit_code, r1.output))
    r2 = runner.invoke(cli, ['--color', 'run', '--no-color'])
    with _tm.raises(81):
        _tm.obs(82, (r2.exit_code, r2.output))
    _tm.obs(83, ())

def test_c025():
    events = []

    @click.group()
    @click.option('-v', count=True, inherit=True)
    def root(v):
        events.append(('root', v))

    @root.group(chain=True)
    def pipe():
        events.append('pipe')

    @pipe.command()
    def step1():
        events.append('step1')

    @pipe.command()
    def step2():
        events.append('step2')
    r = CliRunner().invoke(root, ['pipe', 'step1', '-v', 'step2', '-vv'])
    with _tm.raises(84):
        _tm.obs(85, (events, r.exit_code, r.output))
    _tm.obs(86, ())

def test_c026():

    @click.group()
    @click.option('--root-mode', 'mode', default='r', inherit=True, help='Root mode.')
    def cli(mode):
        click.echo(f'root:{mode}')

    @cli.command()
    @click.option('--local-mode', 'mode', default='l', help='Local mode.')
    def run(mode):
        click.echo(f'run:{mode}')
    runner = CliRunner()
    r = runner.invoke(cli, ['run', '--root-mode', 'x'])
    with _tm.raises(87):
        _tm.obs(88, (runner.invoke(cli, ['run', '--help']).output, r.exit_code, r.output))
    _tm.obs(89, ())

def test_c027():

    @click.group()
    @click.option('-f', '--format', 'parent_fmt', default='text', inherit=True, help='Fmt.')
    def cli(parent_fmt):
        click.echo(f'root:{parent_fmt}')

    @cli.command()
    @click.option('-f', '--file', 'local_file', default='a.txt', help='File.')
    def run(local_file):
        click.echo(f'run:{local_file}')
    runner = CliRunner()
    r = runner.invoke(cli, ['run', '--format', 'json'])
    with _tm.raises(90):
        _tm.obs(91, (runner.invoke(cli, ['run', '--help']).output, r.exit_code, r.output))
    _tm.obs(92, ())

def test_c028():

    @click.group()
    @click.pass_context
    def plain(ctx):
        click.echo(f'plain:{ctx.invoked_subcommand}')

    @plain.command()
    def psub():
        click.echo('psub')

    @click.group(chain=True)
    def plain_chain():
        click.echo('pchain')

    @plain_chain.command()
    def pc1():
        click.echo('pc1')

    @plain_chain.command()
    def pc2():
        click.echo('pc2')

    @click.group()
    @click.option('--flag', is_flag=True, inherit=True)
    def inh(flag):
        click.echo(f'inh:{flag}')

    @inh.command()
    def isub():
        click.echo('isub')
    runner = CliRunner()
    with _tm.raises(93):
        _tm.obs(94, (runner.invoke(plain, ['psub']).output, runner.invoke(plain_chain, ['pc1', 'pc2']).output, runner.invoke(inh, ['isub', '--flag']).output))
    _tm.obs(95, ())
import contextlib
import os
import typing as t
import pytest
import click
import click.shell_completion
from click.testing import CliRunner

@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()

def test_c029() -> None:
    assert click.UnionType is click.types.UnionType
    u = click.UnionType([int, str])
    assert isinstance(u, click.ParamType)
    assert not isinstance(u, click.types.CompositeParamType)
    assert u.types == (click.INT, click.STRING)
    with _tm.raises(96):
        _tm.obs(97, (u.name, u.arity, u.is_composite))
    named = click.UnionType([int, str], name='id_or_label')
    with _tm.raises(98):
        _tm.obs(99, (named.name,))
    dedup = click.UnionType([click.IntRange(1, 10), click.IntRange(20, 30)])
    with _tm.raises(100):
        _tm.obs(101, (dedup.name,))
    nested = click.UnionType([click.UnionType([int, float]), int | str, t.Union[bool, click.UUID]])
    assert nested.types == (click.INT, click.FLOAT, click.INT, click.STRING, click.BOOL, click.UUID)
    _tm.obs(102, ())

def test_c030() -> None:
    expected = '^UnionType does not accept None or NoneType; use required=False or default=None instead\\.$'
    for bad in [[int, None], [None, int], [int, type(None)], [type(None), int], [int | None, str], [t.Optional[int], str], [t.Union[int, None], str]]:
        with pytest.raises(TypeError, match=expected):
            click.UnionType(bad)
    _tm.obs(103, ())

def test_c031() -> None:
    for bad in [[], [int]]:
        with _tm.raises(104):
            _tm.obs(105, (click.UnionType(bad),))
    for bad in [[int, click.Tuple([int, int])], [click.Tuple([int, int]), click.Tuple([int, int, int])], [(int, int), str]]:
        with _tm.raises(106):
            _tm.obs(107, (click.UnionType(bad),))
    with _tm.raises(108):
        _tm.obs(109, (click.UnionType([click.IntRange, int]),))
    _tm.obs(110, ())

def test_c032() -> None:
    ch = click.Choice(['a', 'b'])
    assert (click.INT | ch).types == (click.INT, ch)
    assert (int | ch).types == (click.INT, ch)
    assert (ch | int).types == (ch, click.INT)
    assert (int | float | ch).types == (click.INT, click.FLOAT, ch)
    assert (click.INT | ch | click.FLOAT).types == (click.INT, ch, click.FLOAT)
    fn = lambda s: f'fn:{s}'
    with _tm.raises(111):
        _tm.obs(112, ((click.INT | fn).convert('hi', None, None), (fn | click.INT).convert('hi', None, None)))
    comp_lr = (int, int) | click.Tuple([str, float])
    comp_rl = click.Tuple([str, float]) | (int, int)
    with _tm.raises(113):
        _tm.obs(114, (comp_lr.arity, comp_rl.arity))
    _tm.obs(115, ())

def test_c033(runner: CliRunner) -> None:
    ch = click.Choice(['auto'])
    assert click.types.convert_type(int | float).types == (click.INT, click.FLOAT)
    assert click.types.convert_type(t.Union[int, float]).types == (click.INT, click.FLOAT)
    assert click.types.convert_type(t.Union[int, float] | ch).types == (click.INT, click.FLOAT, ch)

    @click.command()
    @click.option('--num', type=int | float)
    @click.argument('mode', type=t.Union[int, click.Choice(['auto'])])
    def cli(num, mode):
        click.echo(f'{type(num).__name__}:{num}|{type(mode).__name__}:{mode}')
    res = runner.invoke(cli, ['--num', '3.5', 'auto'])
    with _tm.raises(116):
        _tm.obs(117, (res.exit_code, res.output))
    _tm.obs(118, ())

def test_c034() -> None:
    expected = '^UnionType does not accept None or NoneType; use required=False or default=None instead\\.$'
    assert isinstance(click.INT | str, click.UnionType)
    for make in [lambda: click.INT | None, lambda: None | click.INT, lambda: click.INT | type(None), lambda: type(None) | click.INT, lambda: click.types.convert_type(int | None), lambda: click.types.convert_type(t.Optional[int])]:
        with pytest.raises(TypeError, match=expected):
            make()
    for make in [lambda: click.INT | 42, lambda: 42 | click.INT, lambda: click.INT | 'text', lambda: 'text' | click.INT]:
        with _tm.raises(119):
            _tm.obs(120, (make(),))
    _tm.obs(121, ())

def test_c035(runner: CliRunner) -> None:
    u = click.INT | click.Choice(['-auto', 'none'])
    with _tm.raises(122):
        _tm.obs(123, (u.arity, u.is_composite))

    @click.command()
    @click.option('--pair', type=u, nargs=2)
    @click.argument('items', type=u, nargs=-1)
    def cli(pair, items):
        click.echo(f'{pair!r}|{items!r}')
    res = runner.invoke(cli, ['--pair', '7', 'none', '--', '-5', '-auto', '42'])
    with _tm.raises(124):
        _tm.obs(125, (res.exit_code, res.output))
    res_empty = runner.invoke(cli, [])
    with _tm.raises(126):
        _tm.obs(127, (res_empty.exit_code, res_empty.output))
    _tm.obs(128, ())

def test_c036(runner: CliRunner) -> None:
    comp = click.Tuple([int, int]) | click.Tuple([str, float])
    with _tm.raises(129):
        _tm.obs(130, (comp.arity, comp.is_composite))
    opt_inferred = click.Option(['--p'], type=comp)
    with _tm.raises(131):
        _tm.obs(132, (opt_inferred.nargs,))
    opt_explicit = click.Option(['--p'], type=comp, nargs=2)
    with _tm.raises(133):
        _tm.obs(134, (opt_explicit.nargs,))

    @click.command()
    @click.option('--p', type=comp, multiple=True)
    def cli(p):
        click.echo(repr(p))
    res = runner.invoke(cli, ['--p', '1', '2', '--p', 'label', '3.5'])
    with _tm.raises(135):
        _tm.obs(136, (res.exit_code, res.output))
    _tm.obs(137, ())

def test_c037() -> None:
    comp = click.Tuple([int, int]) | click.Tuple([str, float])
    for bad_nargs in [1, -1, 3]:
        with pytest.raises(ValueError, match=f"^'nargs' must be 2 \\(or None\\) for type .*, but it was {bad_nargs}\\.$"):
            click.Option(['--p'], type=comp, nargs=bad_nargs)
    _tm.obs(138, ())

def test_c038() -> None:
    calls: list[str] = []

    class RecordingType(click.ParamType):
        name = 'rec'

        def __init__(self, label: str, ok: bool=True) -> None:
            self.label = label
            self.ok = ok

        def convert(self, value, param, ctx):
            calls.append(self.label)
            if not self.ok:
                self.fail(f'bad {self.label}', param, ctx)
            return f'{self.label}:{value}'
    u = RecordingType('first', ok=True) | RecordingType('second', ok=True)
    assert u(None) is None
    assert calls == []
    assert u.convert('x', None, None) == 'first:x'
    assert calls == ['first']
    int_first = click.INT | click.FLOAT
    float_first = click.FLOAT | click.INT
    with _tm.raises(139):
        _tm.obs(140, (int_first.convert('42', None, None),))
    assert type(int_first.convert('42', None, None)) is int
    with _tm.raises(141):
        _tm.obs(142, (int_first.convert('3.14', None, None),))
    assert type(float_first.convert('42', None, None)) is float

    class BoomType(click.ParamType):
        name = 'boom'

        def convert(self, value, param, ctx):
            raise RuntimeError('unexpected')
    with _tm.raises(143):
        _tm.obs(144, ((BoomType() | click.STRING).convert('x', None, None),))
    _tm.obs(145, ())

def test_c039(runner: CliRunner) -> None:

    @click.command()
    @click.option('--port', type=click.IntRange(1, 65535) | click.Choice(['auto', 'none']))
    def serve(port):
        click.echo(repr(port))
    bad = runner.invoke(serve, ['--port', '0'])
    with _tm.raises(146):
        _tm.obs(147, (bad.exit_code, bad.output))
    with _tm.raises(148) as exc_info:
        _tm.obs(149, (serve.main(['--port', '0'], standalone_mode=False),))
    with _tm.raises(150):
        _tm.obs(151, (exc_info.value.message,))
    _tm.obs(152, ())

def test_c040(runner: CliRunner) -> None:

    @click.command(context_settings={'token_normalize_func': str.lower})
    @click.option('--val', type=click.INT | click.Choice(['auto', 'none']), default='auto')
    @click.pass_context
    def cli(ctx, val):
        src = ctx.get_parameter_source('val')
        click.echo(f'{val!r}:{src.name}')
    r1 = runner.invoke(cli, ['--val', 'AUTO'])
    with _tm.raises(153):
        _tm.obs(154, (r1.exit_code, r1.output))
    r2 = runner.invoke(cli, [], default_map={'val': 'NONE'})
    with _tm.raises(155):
        _tm.obs(156, (r2.exit_code, r2.output))
    r3 = runner.invoke(cli, [])
    with _tm.raises(157):
        _tm.obs(158, (r3.exit_code, r3.output))
    _tm.obs(159, ())

def test_c041(runner: CliRunner, tmp_path) -> None:
    opened: list[t.IO[t.Any]] = []
    closed_before_second_branch: list[bool] = []

    class TrackingFile(click.File):

        def convert(self, value, param, ctx):
            fh = super().convert(value, param, ctx)
            opened.append(fh)
            return fh

    class ProbeString(click.ParamType):
        name = 'text'

        def convert(self, value, param, ctx):
            closed_before_second_branch.append(opened[0].closed)
            return str(value)

    @click.command()
    @click.option('--target', type=click.Tuple([TrackingFile('r'), click.INT]) | click.Tuple([ProbeString(), click.STRING]))
    def run(target):
        click.echo(f'{target!r} closed={opened[0].closed}')
    sample = tmp_path / 'a.txt'
    sample.write_text('hi', encoding='utf-8')
    res = runner.invoke(run, ['--target', str(sample), 'not-an-int'])
    with _tm.raises(160):
        _tm.obs(161, (closed_before_second_branch, str(sample), res.exit_code, res.output))
    _tm.obs(162, ())

def test_c042(runner: CliRunner) -> None:
    events: list[str] = []

    class ResourceType(click.ParamType):
        name = 'res'

        def __init__(self, tag: str, should_fail: bool=False) -> None:
            self.tag = tag
            self.should_fail = should_fail

        def convert(self, value, param, ctx):
            if ctx is not None:
                ctx.call_on_close(lambda: events.append(f'cb:{self.tag}'))

                @contextlib.contextmanager
                def cm():
                    events.append(f'enter:{self.tag}')
                    try:
                        yield
                    finally:
                        events.append(f'exit:{self.tag}')
                ctx.with_resource(cm())
            if self.should_fail:
                self.fail(f'fail:{self.tag}', param, ctx)
            return f'ok:{self.tag}:{value}'

    @click.group()
    @click.pass_context
    def grp(ctx):
        ctx.call_on_close(lambda: events.append('parent_close'))

    @grp.command()
    @click.option('--v', type=ResourceType('b1', should_fail=True) | ResourceType('b2', should_fail=False))
    def sub(v):
        events.append(f'body:{v}')
    res = runner.invoke(grp, ['sub', '--v', 'x'])
    with _tm.raises(163):
        _tm.obs(164, (events, res.exit_code, res.output))
    events.clear()
    with click.Context(sub) as ctx:
        ctx.call_on_close(lambda: events.append('pre_existing'))
        val = (ResourceType('f1', should_fail=True) | ResourceType('s2', should_fail=False)).convert('y', None, ctx)
        with _tm.raises(165):
            _tm.obs(166, (val, events))
    with _tm.raises(167):
        _tm.obs(168, (events,))
    _tm.obs(169, ())

def test_c043(runner: CliRunner) -> None:

    @click.command()
    @click.option('--a', type=click.IntRange(1, 65535) | click.Choice(['auto', 'none']))
    @click.option('--b', type=click.IntRange(1, 65535) | click.Choice(['auto', 'none']), show_choices=False)
    @click.option('--c', type=click.IntRange(1, 10) | click.IntRange(20, 30))
    @click.option('--d', type=click.INT | click.STRING, metavar='CUSTOM')
    def cli(a, b, c, d):
        pass
    with click.Context(cli) as ctx:
        pa, pb, pc, pd = cli.params
        with _tm.raises(170):
            _tm.obs(171, (pa.make_metavar(ctx), pb.make_metavar(ctx), pc.make_metavar(ctx), pd.make_metavar(ctx)))
    help_out = runner.invoke(cli, ['--help']).output
    with _tm.raises(172):
        _tm.obs(173, (help_out,))
    _tm.obs(174, ())

def test_c044(runner: CliRunner) -> None:

    @click.command()
    @click.option('--single', type=click.IntRange(1, 65535) | click.Choice(['auto']))
    @click.option('--multi', type=click.IntRange(1, 10) | click.FloatRange(0.0, 1.0, min_open=True))
    @click.option('--dup', type=click.IntRange(0, 10) | click.FloatRange(0, 10))
    @click.option('--none-range', type=click.INT | click.Choice(['auto']))
    def cli(single, multi, dup, none_range):
        pass
    with click.Context(cli) as ctx:
        p_single, p_multi, p_dup, p_none = cli.params
        with _tm.raises(175):
            _tm.obs(176, (p_single.get_help_extra(ctx)['range'], p_multi.get_help_extra(ctx)['range'], p_dup.get_help_extra(ctx)['range'], p_none.get_help_extra(ctx)))
    help_out = runner.invoke(cli, ['--help']).output
    with _tm.raises(177):
        _tm.obs(178, (help_out,))
    _tm.obs(179, ())

def test_c045() -> None:

    class CommaType(click.ParamType):
        name = 'comma'
        envvar_list_splitter = ','

        def convert(self, value, param, ctx):
            return value
    u_path = click.INT | click.Path()
    assert u_path.envvar_list_splitter == os.path.pathsep
    with _tm.raises(180):
        _tm.obs(181, (u_path.split_envvar_value(f'1{os.path.pathsep}/tmp'),))
    u_comma_first = CommaType() | click.Path()
    with _tm.raises(182):
        _tm.obs(183, (u_comma_first.envvar_list_splitter, u_comma_first.split_envvar_value('a,b,c')))
    u_path_first = click.Path() | CommaType()
    assert u_path_first.envvar_list_splitter == os.path.pathsep
    u_ws = click.INT | click.Choice(['auto'])
    with _tm.raises(184):
        _tm.obs(185, (u_ws.envvar_list_splitter, u_ws.split_envvar_value('  10   auto  '), u_ws.split_envvar_value('')))
    _tm.obs(186, ())

def test_c046(runner: CliRunner) -> None:

    @click.command()
    @click.option('--items', type=click.INT | click.Path(), multiple=True, envvar='UNION_ITEMS')
    @click.option('--pair', type=click.INT | click.Choice(['auto']), nargs=2)
    @click.pass_context
    def cli(ctx, items, pair):
        src = ctx.get_parameter_source('items')
        click.echo(f'{items!r}|{pair!r}|{src.name}')
    res = runner.invoke(cli, [], env={'UNION_ITEMS': f'42{os.path.pathsep}/tmp/file'}, default_map={'pair': '7 auto'})
    with _tm.raises(187):
        _tm.obs(188, (res.exit_code, res.output))
    _tm.obs(189, ())

def test_c047(runner: CliRunner) -> None:

    @click.command()
    @click.option('--port', type=click.IntRange(1, 65535) | click.Choice(['auto', 'none']), prompt='Port')
    def serve(port):
        mode = click.prompt('Mode', type=t.Union[int, click.Choice(['a', 'b']), click.Choice(['b', 'c'])])
        click.echo(f'{port}|{mode}')
    res = runner.invoke(serve, input='0\nauto\nbad\nc\n')
    with _tm.raises(190):
        _tm.obs(191, (res.exit_code, res.output))
    _tm.obs(192, ())

def test_c048(runner: CliRunner) -> None:

    @click.command()
    def cli():
        v1 = click.prompt('Hidden', type=click.INT | click.Choice(['x', 'y']), show_choices=False)
        v2 = click.prompt('Nums', type=click.INT | click.FLOAT)
        v3 = click.prompt('Empty', type=click.INT | click.Choice([]))
        click.echo(f'{v1}|{v2}|{v3}')
    res = runner.invoke(cli, input='x\n2.5\n9\n')
    with _tm.raises(193):
        _tm.obs(194, (res.exit_code, res.output))
    _tm.obs(195, ())

def test_c049() -> None:

    @click.command()
    @click.argument('src', type=click.File() | click.Path() | click.Choice(['stdin', 'stderr']))
    def ingest(src):
        pass
    comp = click.shell_completion.ShellComplete(ingest, {}, 'ingest', 'INGEST_COMPLETE')
    items = comp.get_completions([], 'st')
    with _tm.raises(196):
        _tm.obs(197, ([(i.type, i.value) for i in items],))

    class HelpItems(click.ParamType):
        name = 'hi'

        def __init__(self, entries):
            self._entries = entries

        def shell_complete(self, ctx, param, incomplete):
            return self._entries
    u = click.Path(file_okay=False, dir_okay=True) | HelpItems([click.shell_completion.CompletionItem('alpha', help='first'), click.shell_completion.CompletionItem('beta')]) | click.File() | HelpItems([click.shell_completion.CompletionItem('alpha', help='second'), click.shell_completion.CompletionItem('gamma')])

    @click.command()
    @click.argument('target', type=u)
    def cmd(target):
        pass
    bash = click.shell_completion.BashComplete(cmd, {}, 'cmd', 'CMD_COMPLETE')
    res = bash.get_completions([], 'a')
    with _tm.raises(198):
        _tm.obs(199, ([(i.type, i.value, i.help) for i in res],))
    _tm.obs(200, ())

def test_c050() -> None:

    def custom_complete(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem('override')]

    @click.command()
    @click.option('--src', type=click.File() | click.Choice(['stdin']), shell_complete=custom_complete)
    def cli(src):
        pass
    comp = click.shell_completion.ShellComplete(cli, {}, 'cli', 'CLI_COMPLETE')
    items = comp.get_completions(['--src'], '')
    with _tm.raises(201):
        _tm.obs(202, ([(i.type, i.value) for i in items],))
    _tm.obs(203, ())

def test_c051() -> None:
    u = click.INT | click.Choice(['auto'])
    with _tm.raises(204):
        _tm.obs(205, (u.to_info_dict(), click.INT.to_info_dict(), click.Choice(['auto']).to_info_dict()))
    named = click.UnionType([int, float], name='number')
    with _tm.raises(206):
        _tm.obs(207, (named.to_info_dict(), [click.INT.to_info_dict(), click.FLOAT.to_info_dict()]))
    _tm.obs(208, ())

def test_c052() -> None:

    @click.command()
    @click.option('--val', type=click.INT | click.Choice(['auto']))
    def cli(val):
        pass
    with click.Context(cli) as ctx:
        expected_type = {'param_type': 'UnionType', 'name': 'integer|choice', 'types': [click.INT.to_info_dict(), click.Choice(['auto']).to_info_dict()]}
        assert cli.params[0].to_info_dict()['type'] == expected_type
        cmd_info = cli.to_info_dict(ctx)
        assert cmd_info['params'][0]['type'] == expected_type
        ctx_info = ctx.to_info_dict()
        assert ctx_info['command']['params'][0]['type'] == expected_type
    _tm.obs(209, ())
