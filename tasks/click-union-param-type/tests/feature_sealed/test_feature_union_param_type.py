from __future__ import annotations
import _taskmint_obs as _tm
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

def test_c001() -> None:
    assert click.UnionType is click.types.UnionType
    u = click.UnionType([int, str])
    assert isinstance(u, click.ParamType)
    assert not isinstance(u, click.types.CompositeParamType)
    assert u.types == (click.INT, click.STRING)
    with _tm.raises(0):
        _tm.obs(1, (u.name, u.arity, u.is_composite))
    named = click.UnionType([int, str], name='id_or_label')
    with _tm.raises(2):
        _tm.obs(3, (named.name,))
    dedup = click.UnionType([click.IntRange(1, 10), click.IntRange(20, 30)])
    with _tm.raises(4):
        _tm.obs(5, (dedup.name,))
    nested = click.UnionType([click.UnionType([int, float]), int | str, t.Union[bool, click.UUID]])
    assert nested.types == (click.INT, click.FLOAT, click.INT, click.STRING, click.BOOL, click.UUID)
    _tm.obs(6, ())

def test_c002() -> None:
    expected = '^UnionType does not accept None or NoneType; use required=False or default=None instead\\.$'
    for bad in [[int, None], [None, int], [int, type(None)], [type(None), int], [int | None, str], [t.Optional[int], str], [t.Union[int, None], str]]:
        with pytest.raises(TypeError, match=expected):
            click.UnionType(bad)
    _tm.obs(7, ())

def test_c003() -> None:
    for bad in [[], [int]]:
        with _tm.raises(8):
            _tm.obs(9, (click.UnionType(bad),))
    for bad in [[int, click.Tuple([int, int])], [click.Tuple([int, int]), click.Tuple([int, int, int])], [(int, int), str]]:
        with _tm.raises(10):
            _tm.obs(11, (click.UnionType(bad),))
    with _tm.raises(12):
        _tm.obs(13, (click.UnionType([click.IntRange, int]),))
    _tm.obs(14, ())

def test_c004() -> None:
    ch = click.Choice(['a', 'b'])
    assert (click.INT | ch).types == (click.INT, ch)
    assert (int | ch).types == (click.INT, ch)
    assert (ch | int).types == (ch, click.INT)
    assert (int | float | ch).types == (click.INT, click.FLOAT, ch)
    assert (click.INT | ch | click.FLOAT).types == (click.INT, ch, click.FLOAT)
    fn = lambda s: f'fn:{s}'
    with _tm.raises(15):
        _tm.obs(16, ((click.INT | fn).convert('hi', None, None), (fn | click.INT).convert('hi', None, None)))
    comp_lr = (int, int) | click.Tuple([str, float])
    comp_rl = click.Tuple([str, float]) | (int, int)
    with _tm.raises(17):
        _tm.obs(18, (comp_lr.arity, comp_rl.arity))
    _tm.obs(19, ())

def test_c005(runner: CliRunner) -> None:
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
    with _tm.raises(20):
        _tm.obs(21, (res.exit_code, res.output))
    _tm.obs(22, ())

def test_c006() -> None:
    expected = '^UnionType does not accept None or NoneType; use required=False or default=None instead\\.$'
    assert isinstance(click.INT | str, click.UnionType)
    for make in [lambda: click.INT | None, lambda: None | click.INT, lambda: click.INT | type(None), lambda: type(None) | click.INT, lambda: click.types.convert_type(int | None), lambda: click.types.convert_type(t.Optional[int])]:
        with pytest.raises(TypeError, match=expected):
            make()
    for make in [lambda: click.INT | 42, lambda: 42 | click.INT, lambda: click.INT | 'text', lambda: 'text' | click.INT]:
        with _tm.raises(23):
            _tm.obs(24, (make(),))
    _tm.obs(25, ())

def test_c007(runner: CliRunner) -> None:
    u = click.INT | click.Choice(['-auto', 'none'])
    with _tm.raises(26):
        _tm.obs(27, (u.arity, u.is_composite))

    @click.command()
    @click.option('--pair', type=u, nargs=2)
    @click.argument('items', type=u, nargs=-1)
    def cli(pair, items):
        click.echo(f'{pair!r}|{items!r}')
    res = runner.invoke(cli, ['--pair', '7', 'none', '--', '-5', '-auto', '42'])
    with _tm.raises(28):
        _tm.obs(29, (res.exit_code, res.output))
    res_empty = runner.invoke(cli, [])
    with _tm.raises(30):
        _tm.obs(31, (res_empty.exit_code, res_empty.output))
    _tm.obs(32, ())

def test_c008(runner: CliRunner) -> None:
    comp = click.Tuple([int, int]) | click.Tuple([str, float])
    with _tm.raises(33):
        _tm.obs(34, (comp.arity, comp.is_composite))
    opt_inferred = click.Option(['--p'], type=comp)
    with _tm.raises(35):
        _tm.obs(36, (opt_inferred.nargs,))
    opt_explicit = click.Option(['--p'], type=comp, nargs=2)
    with _tm.raises(37):
        _tm.obs(38, (opt_explicit.nargs,))

    @click.command()
    @click.option('--p', type=comp, multiple=True)
    def cli(p):
        click.echo(repr(p))
    res = runner.invoke(cli, ['--p', '1', '2', '--p', 'label', '3.5'])
    with _tm.raises(39):
        _tm.obs(40, (res.exit_code, res.output))
    _tm.obs(41, ())

def test_c009() -> None:
    comp = click.Tuple([int, int]) | click.Tuple([str, float])
    for bad_nargs in [1, -1, 3]:
        with pytest.raises(ValueError, match=f"^'nargs' must be 2 \\(or None\\) for type .*, but it was {bad_nargs}\\.$"):
            click.Option(['--p'], type=comp, nargs=bad_nargs)
    _tm.obs(42, ())

def test_c010() -> None:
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
    with _tm.raises(43):
        _tm.obs(44, (int_first.convert('42', None, None),))
    assert type(int_first.convert('42', None, None)) is int
    with _tm.raises(45):
        _tm.obs(46, (int_first.convert('3.14', None, None),))
    assert type(float_first.convert('42', None, None)) is float

    class BoomType(click.ParamType):
        name = 'boom'

        def convert(self, value, param, ctx):
            raise RuntimeError('unexpected')
    with _tm.raises(47):
        _tm.obs(48, ((BoomType() | click.STRING).convert('x', None, None),))
    _tm.obs(49, ())

def test_c011(runner: CliRunner) -> None:

    @click.command()
    @click.option('--port', type=click.IntRange(1, 65535) | click.Choice(['auto', 'none']))
    def serve(port):
        click.echo(repr(port))
    bad = runner.invoke(serve, ['--port', '0'])
    with _tm.raises(50):
        _tm.obs(51, (bad.exit_code, bad.output))
    with _tm.raises(52) as exc_info:
        _tm.obs(53, (serve.main(['--port', '0'], standalone_mode=False),))
    with _tm.raises(54):
        _tm.obs(55, (exc_info.value.message,))
    _tm.obs(56, ())

def test_c012(runner: CliRunner) -> None:

    @click.command(context_settings={'token_normalize_func': str.lower})
    @click.option('--val', type=click.INT | click.Choice(['auto', 'none']), default='auto')
    @click.pass_context
    def cli(ctx, val):
        src = ctx.get_parameter_source('val')
        click.echo(f'{val!r}:{src.name}')
    r1 = runner.invoke(cli, ['--val', 'AUTO'])
    with _tm.raises(57):
        _tm.obs(58, (r1.exit_code, r1.output))
    r2 = runner.invoke(cli, [], default_map={'val': 'NONE'})
    with _tm.raises(59):
        _tm.obs(60, (r2.exit_code, r2.output))
    r3 = runner.invoke(cli, [])
    with _tm.raises(61):
        _tm.obs(62, (r3.exit_code, r3.output))
    _tm.obs(63, ())

def test_c013(runner: CliRunner, tmp_path) -> None:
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
    with _tm.raises(64):
        _tm.obs(65, (closed_before_second_branch, str(sample), res.exit_code, res.output))
    _tm.obs(66, ())

def test_c014(runner: CliRunner) -> None:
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
    with _tm.raises(67):
        _tm.obs(68, (events, res.exit_code, res.output))
    events.clear()
    with click.Context(sub) as ctx:
        ctx.call_on_close(lambda: events.append('pre_existing'))
        val = (ResourceType('f1', should_fail=True) | ResourceType('s2', should_fail=False)).convert('y', None, ctx)
        with _tm.raises(69):
            _tm.obs(70, (val, events))
    with _tm.raises(71):
        _tm.obs(72, (events,))
    _tm.obs(73, ())

def test_c015(runner: CliRunner) -> None:

    @click.command()
    @click.option('--a', type=click.IntRange(1, 65535) | click.Choice(['auto', 'none']))
    @click.option('--b', type=click.IntRange(1, 65535) | click.Choice(['auto', 'none']), show_choices=False)
    @click.option('--c', type=click.IntRange(1, 10) | click.IntRange(20, 30))
    @click.option('--d', type=click.INT | click.STRING, metavar='CUSTOM')
    def cli(a, b, c, d):
        pass
    with click.Context(cli) as ctx:
        pa, pb, pc, pd = cli.params
        with _tm.raises(74):
            _tm.obs(75, (pa.make_metavar(ctx), pb.make_metavar(ctx), pc.make_metavar(ctx), pd.make_metavar(ctx)))
    help_out = runner.invoke(cli, ['--help']).output
    with _tm.raises(76):
        _tm.obs(77, (help_out,))
    _tm.obs(78, ())

def test_c016(runner: CliRunner) -> None:

    @click.command()
    @click.option('--single', type=click.IntRange(1, 65535) | click.Choice(['auto']))
    @click.option('--multi', type=click.IntRange(1, 10) | click.FloatRange(0.0, 1.0, min_open=True))
    @click.option('--dup', type=click.IntRange(0, 10) | click.FloatRange(0, 10))
    @click.option('--none-range', type=click.INT | click.Choice(['auto']))
    def cli(single, multi, dup, none_range):
        pass
    with click.Context(cli) as ctx:
        p_single, p_multi, p_dup, p_none = cli.params
        with _tm.raises(79):
            _tm.obs(80, (p_single.get_help_extra(ctx)['range'], p_multi.get_help_extra(ctx)['range'], p_dup.get_help_extra(ctx)['range'], p_none.get_help_extra(ctx)))
    help_out = runner.invoke(cli, ['--help']).output
    with _tm.raises(81):
        _tm.obs(82, (help_out,))
    _tm.obs(83, ())

def test_c017() -> None:

    class CommaType(click.ParamType):
        name = 'comma'
        envvar_list_splitter = ','

        def convert(self, value, param, ctx):
            return value
    u_path = click.INT | click.Path()
    assert u_path.envvar_list_splitter == os.path.pathsep
    with _tm.raises(84):
        _tm.obs(85, (u_path.split_envvar_value(f'1{os.path.pathsep}/tmp'),))
    u_comma_first = CommaType() | click.Path()
    with _tm.raises(86):
        _tm.obs(87, (u_comma_first.envvar_list_splitter, u_comma_first.split_envvar_value('a,b,c')))
    u_path_first = click.Path() | CommaType()
    assert u_path_first.envvar_list_splitter == os.path.pathsep
    u_ws = click.INT | click.Choice(['auto'])
    with _tm.raises(88):
        _tm.obs(89, (u_ws.envvar_list_splitter, u_ws.split_envvar_value('  10   auto  '), u_ws.split_envvar_value('')))
    _tm.obs(90, ())

def test_c018(runner: CliRunner) -> None:

    @click.command()
    @click.option('--items', type=click.INT | click.Path(), multiple=True, envvar='UNION_ITEMS')
    @click.option('--pair', type=click.INT | click.Choice(['auto']), nargs=2)
    @click.pass_context
    def cli(ctx, items, pair):
        src = ctx.get_parameter_source('items')
        click.echo(f'{items!r}|{pair!r}|{src.name}')
    res = runner.invoke(cli, [], env={'UNION_ITEMS': f'42{os.path.pathsep}/tmp/file'}, default_map={'pair': '7 auto'})
    with _tm.raises(91):
        _tm.obs(92, (res.exit_code, res.output))
    _tm.obs(93, ())

def test_c019(runner: CliRunner) -> None:

    @click.command()
    @click.option('--port', type=click.IntRange(1, 65535) | click.Choice(['auto', 'none']), prompt='Port')
    def serve(port):
        mode = click.prompt('Mode', type=t.Union[int, click.Choice(['a', 'b']), click.Choice(['b', 'c'])])
        click.echo(f'{port}|{mode}')
    res = runner.invoke(serve, input='0\nauto\nbad\nc\n')
    with _tm.raises(94):
        _tm.obs(95, (res.exit_code, res.output))
    _tm.obs(96, ())

def test_c020(runner: CliRunner) -> None:

    @click.command()
    def cli():
        v1 = click.prompt('Hidden', type=click.INT | click.Choice(['x', 'y']), show_choices=False)
        v2 = click.prompt('Nums', type=click.INT | click.FLOAT)
        v3 = click.prompt('Empty', type=click.INT | click.Choice([]))
        click.echo(f'{v1}|{v2}|{v3}')
    res = runner.invoke(cli, input='x\n2.5\n9\n')
    with _tm.raises(97):
        _tm.obs(98, (res.exit_code, res.output))
    _tm.obs(99, ())

def test_c021() -> None:

    @click.command()
    @click.argument('src', type=click.File() | click.Path() | click.Choice(['stdin', 'stderr']))
    def ingest(src):
        pass
    comp = click.shell_completion.ShellComplete(ingest, {}, 'ingest', 'INGEST_COMPLETE')
    items = comp.get_completions([], 'st')
    with _tm.raises(100):
        _tm.obs(101, ([(i.type, i.value) for i in items],))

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
    with _tm.raises(102):
        _tm.obs(103, ([(i.type, i.value, i.help) for i in res],))
    _tm.obs(104, ())

def test_c022() -> None:

    def custom_complete(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem('override')]

    @click.command()
    @click.option('--src', type=click.File() | click.Choice(['stdin']), shell_complete=custom_complete)
    def cli(src):
        pass
    comp = click.shell_completion.ShellComplete(cli, {}, 'cli', 'CLI_COMPLETE')
    items = comp.get_completions(['--src'], '')
    with _tm.raises(105):
        _tm.obs(106, ([(i.type, i.value) for i in items],))
    _tm.obs(107, ())

def test_c023() -> None:
    u = click.INT | click.Choice(['auto'])
    with _tm.raises(108):
        _tm.obs(109, (u.to_info_dict(), click.INT.to_info_dict(), click.Choice(['auto']).to_info_dict()))
    named = click.UnionType([int, float], name='number')
    with _tm.raises(110):
        _tm.obs(111, (named.to_info_dict(), [click.INT.to_info_dict(), click.FLOAT.to_info_dict()]))
    _tm.obs(112, ())

def test_c024() -> None:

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
    _tm.obs(113, ())
