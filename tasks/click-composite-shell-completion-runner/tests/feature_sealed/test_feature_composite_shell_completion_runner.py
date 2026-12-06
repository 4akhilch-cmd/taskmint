from __future__ import annotations
import _taskmint_obs as _tm
import os
import pytest
import click
import click.shell_completion
from click.testing import CliRunner

@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()

def test_c001() -> None:

    @click.command()
    def dummy():
        pass
    tup = click.Tuple([click.Choice(['alpha', 'beta']), click.Choice(['10', '20'])])
    param = click.Option(['--pair'], type=tup)
    with click.Context(dummy) as ctx:
        with _tm.raises(0):
            _tm.obs(1, (ctx.completion_index, [i.value for i in tup.shell_complete(ctx, param, '')], [i.value for i in tup.shell_complete(ctx, param, 'a')]))
        ctx.completion_index = 1
        with _tm.raises(2):
            _tm.obs(3, ([i.value for i in tup.shell_complete(ctx, param, '')], [i.value for i in tup.shell_complete(ctx, param, '2')]))
    _tm.obs(4, ())

def test_c002() -> None:

    @click.command()
    def dummy():
        pass
    tup = click.Tuple([click.Choice(['a']), click.Choice(['b'])])
    param = click.Option(['--pair'], type=tup)
    with click.Context(dummy) as ctx:
        with _tm.raises(5):
            _tm.obs(6, (ctx.completion_index, [i.value for i in tup.shell_complete(ctx, param, '')]))
        ctx.completion_index = 2
        with _tm.raises(7):
            _tm.obs(8, (tup.shell_complete(ctx, param, ''),))
        ctx.completion_index = -1
        with _tm.raises(9):
            _tm.obs(10, (tup.shell_complete(ctx, param, ''),))
        ctx.completion_index = 0
        with _tm.raises(11):
            _tm.obs(12, (click.Tuple([]).shell_complete(ctx, param, ''),))
    _tm.obs(13, ())

def test_c003(runner: CliRunner) -> None:

    @click.command()
    @click.option('--triple', type=(click.Choice(['r', 'w']), click.Choice(['json', 'yaml']), click.Choice(['fast', 'slow'])))
    @click.argument('target', type=click.Choice(['dev', 'prod']))
    def cli(triple, target):
        pass
    with _tm.raises(14):
        _tm.obs(15, (runner.complete(cli, ['--triple']).values, runner.complete(cli, ['--triple', 'r']).values, runner.complete(cli, ['--triple', 'r', 'json']).values, runner.complete(cli, ['--triple', 'r', 'json', 'fast']).values))
    _tm.obs(16, ())

def test_c004(runner: CliRunner) -> None:

    @click.command()
    @click.option('--pair', type=(click.Choice(['read', 'write']), click.Choice(['json', 'yaml'])))
    @click.option('--single', type=click.Choice(['s1', 's2']))
    @click.argument('dest', type=click.Choice(['d1', 'd2']))
    def cli(pair, single, dest):
        pass
    with _tm.raises(17):
        _tm.obs(18, (runner.complete(cli, [], '--pair=r').values, runner.complete(cli, ['--pair=read']).values, runner.complete(cli, ['--pair=read', 'json']).values, runner.complete(cli, ['--single=s1']).values, runner.complete(cli, [], '--single=s').values))
    _tm.obs(19, ())

def test_c005(runner: CliRunner) -> None:

    @click.command()
    @click.option('--pair', type=(click.Choice(['read', 'write']), click.Choice(['json', 'yaml'])), multiple=True)
    @click.argument('dest', type=click.Choice(['dev', 'prod']))
    def cli(pair, dest):
        pass
    with _tm.raises(20):
        _tm.obs(21, (runner.complete(cli, ['--pair', 'read', 'json', '--pair']).values, runner.complete(cli, ['--pair', 'read', 'json', '--pair', 'write']).values, runner.complete(cli, ['--pair', 'read', 'json', '--pair=write']).values, runner.complete(cli, ['--pair', 'read', 'json', '--pair=write', 'yaml']).values))
    _tm.obs(22, ())

def test_c006(runner: CliRunner) -> None:

    @click.command()
    @click.argument('first', type=(click.Choice(['dev', 'prod']), click.Choice(['us', 'eu'])))
    @click.argument('second', type=click.Choice(['east', 'west']))
    def cli(first, second):
        pass
    with _tm.raises(23):
        _tm.obs(24, (runner.complete(cli, []).values, runner.complete(cli, ['dev']).values, runner.complete(cli, ['invalid']).values, runner.complete(cli, ['dev', 'us']).values, runner.complete(cli, ['dev', 'us', 'east']).values))
    _tm.obs(25, ())

def test_c007(runner: CliRunner) -> None:
    seen: list[int] = []

    def complete_slot(ctx, param, incomplete):
        seen.append(ctx.completion_index)
        return [click.shell_completion.CompletionItem(f'idx{ctx.completion_index}')]

    @click.command()
    @click.argument('items', nargs=-1, shell_complete=complete_slot)
    def cli(items):
        pass
    with _tm.raises(26):
        _tm.obs(27, (runner.complete(cli, []).values, runner.complete(cli, ['a']).values, runner.complete(cli, ['a', 'b']).values, seen))
    _tm.obs(28, ())

def test_c008(runner: CliRunner) -> None:
    indices: list[int] = []

    def complete_arg(ctx, param, incomplete):
        indices.append(ctx.completion_index)
        return [click.shell_completion.CompletionItem('v1')]

    @click.command()
    @click.argument('target', default='v1', envvar='TARGET_VAR', shell_complete=complete_arg)
    def cli(target):
        pass
    with _tm.raises(29):
        _tm.obs(30, (runner.complete(cli, []).values, runner.complete(cli, [], env={'TARGET_VAR': 'v1'}).values, runner.complete(cli, [], default_map={'target': 'v1'}).values, indices, runner.complete(cli, ['v1']).values))
    _tm.obs(31, ())

def test_c009(runner: CliRunner) -> None:

    @click.command(context_settings={'token_normalize_func': str.lower})
    @click.option('--verbose', is_flag=True)
    @click.option('--flag/--no-flag', default=False)
    @click.option('--pair', type=(click.Choice(['a', 'b']), click.Choice(['1', '2'])))
    def cli(verbose, flag, pair):
        pass
    with _tm.raises(32):
        _tm.obs(33, (runner.complete(cli, [], '--VER').values, runner.complete(cli, [], '--NO-F').values, runner.complete(cli, ['--PAIR', 'a']).values))
    _tm.obs(34, ())

def test_c010(runner: CliRunner) -> None:

    @click.command(context_settings={'token_normalize_func': str.lower})
    @click.option('--flag/--no-flag', default=False)
    @click.option('--port', type=int)
    @click.option('--tag', multiple=True)
    def cli(flag, port, tag):
        pass
    with _tm.raises(35):
        _tm.obs(36, (runner.complete(cli, ['--flag'], '--f').values, runner.complete(cli, ['--flag'], '--n').values, runner.complete(cli, ['--no-flag'], '--f').values, runner.complete(cli, ['--NO-FLAG'], '--f').values, runner.complete(cli, ['--port=80'], '--p').values, runner.complete(cli, ['--PORT=80'], '--p').values, runner.complete(cli, ['--tag', 'x'], '--t').values))
    _tm.obs(37, ())

def test_c011(runner: CliRunner) -> None:

    @click.command()
    @click.option('--opt', type=click.Choice(['o1']))
    @click.argument('pair', type=(click.Choice(['-first', 'other']), click.Choice(['-second', 'two'])))
    def cli(opt, pair):
        pass
    with _tm.raises(38):
        _tm.obs(39, (runner.complete(cli, ['--'], '-').values, runner.complete(cli, ['--', '-first'], '-').values, runner.complete(cli, ['--opt', '--'], '-').values))
    _tm.obs(40, ())

def test_c012(runner: CliRunner) -> None:

    @click.group(chain=True)
    def cli():
        pass

    @cli.command()
    @click.argument('pair', type=(click.Choice(['a', 'b']), click.Choice(['1', '2'])))
    def first(pair):
        pass

    @cli.command()
    @click.argument('region', type=click.Choice(['us', 'eu']))
    def second(region):
        pass
    with _tm.raises(41):
        _tm.obs(42, (runner.complete(cli, ['first']).values, runner.complete(cli, ['first', 'a']).values, runner.complete(cli, ['first', 'a', '1']).values, runner.complete(cli, ['first', 'a', '1', 'second']).values))
    _tm.obs(43, ())

def test_c013(runner: CliRunner) -> None:

    @click.command()
    @click.argument('env', type=click.Choice(['dev', 'prod']))
    def cli(env):
        pass
    res = runner.complete(cli, [], 'd')
    assert isinstance(res, click.testing.CompletionResult)
    with _tm.raises(44):
        _tm.obs(45, (res.shell, res.formatted, res.values, len(res.items), res.items[0].value, res.exit_code))
    _tm.obs(46, ())

def test_c014(runner: CliRunner) -> None:

    def complete_from_obj(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem(f'{ctx.obj}:{incomplete}')]

    @click.command()
    @click.option('--skip', type=str)
    @click.argument('item', shell_complete=complete_from_obj)
    def cli(skip, item):
        pass
    res = runner.complete(cli, "--skip 'a b'", 'xy', obj='CTX')
    with _tm.raises(47):
        _tm.obs(48, (res.formatted, res.values, res.exit_code))
    _tm.obs(49, ())

def test_c015(runner: CliRunner) -> None:

    @click.command()
    @click.option('--pair', type=(click.Choice(['read', 'write']), click.Choice(['json', 'yaml'])))
    def cli(pair):
        pass
    for bad_shell in ('csh', '', 'tcsh'):
        with pytest.raises(ValueError, match=f"^Unsupported shell {bad_shell!r}\\. Expected one of: 'bash', 'fish', 'powershell', 'zsh'\\.$"):
            runner.complete(cli, [], '', shell=bad_shell)
    for sh in ('bash', 'zsh', 'fish', 'powershell'):
        res = runner.complete(cli, ['--pair', 'read'], 'j', shell=sh, prog_name='my-app.v1')
        with _tm.raises(50):
            _tm.obs(51, (res.exit_code,))
        assert res.shell == sh
        with _tm.raises(52):
            _tm.obs(53, (isinstance(res.formatted, str), len(res.formatted), res.values))
    _tm.obs(54, ())

def test_c016(runner: CliRunner) -> None:

    def echo_complete(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem(f"{ctx.params.get('first')}|{incomplete}")]

    @click.command()
    @click.argument('first')
    @click.argument('second', shell_complete=echo_complete)
    def cli(first, second):
        pass
    for sh in ('bash', 'zsh', 'fish', 'powershell'):
        res = runner.complete(cli, ['same'], 'same', shell=sh)
        with _tm.raises(55):
            _tm.obs(56, (res.values, res.exit_code))
    _tm.obs(57, ())

def test_c017(runner: CliRunner) -> None:

    def complete_zsh(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem('host:80', help='with help'), click.shell_completion.CompletionItem('raw\\:val'), click.shell_completion.CompletionItem('plain:nohelp')]

    @click.command()
    @click.argument('item', shell_complete=complete_zsh)
    def cli(item):
        pass
    zsh = runner.complete(cli, [], '', shell='zsh')
    with _tm.raises(58):
        _tm.obs(59, ([(i.value, i.help) for i in zsh.items], zsh.exit_code))
    _tm.obs(60, ())

def test_c018(runner: CliRunner) -> None:

    def complete_items(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem('alpha', help='line1\nline2'), click.shell_completion.CompletionItem('beta')]

    @click.command()
    @click.argument('item', shell_complete=complete_items)
    def cli(item):
        pass
    fish = runner.complete(cli, [], '', shell='fish')
    with _tm.raises(61):
        _tm.obs(62, ([(i.type, i.value, i.help) for i in fish.items],))
    bash = runner.complete(cli, [], '', shell='bash')
    with _tm.raises(63):
        _tm.obs(64, ([(i.type, i.value, i.help) for i in bash.items],))
    ps = runner.complete(cli, [], '', shell='powershell')
    with _tm.raises(65):
        _tm.obs(66, ([(i.type, i.value, i.help) for i in ps.items],))
    _tm.obs(67, ())

def test_c019(runner: CliRunner) -> None:

    @click.command()
    @click.argument('choice', type=click.Choice(['aaa']))
    def empty_cli(choice):
        pass

    @click.command()
    @click.argument('path', type=click.File())
    def file_cli(path):
        pass
    for sh in ('bash', 'zsh', 'fish', 'powershell'):
        empty = runner.complete(empty_cli, [], 'zzz', shell=sh)
        with _tm.raises(68):
            _tm.obs(69, (empty.items, empty.values, empty.exit_code))
        fres = runner.complete(file_cli, [], '', shell=sh)
        with _tm.raises(70):
            _tm.obs(71, ([(i.type, i.value) for i in fres.items], fres.exit_code))
    _tm.obs(72, ())

def test_c020(runner: CliRunner) -> None:

    def complete_second(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem(f"{ctx.params.get('first')}|{incomplete}", help='ok')]

    @click.command()
    @click.argument('first')
    @click.argument('second', shell_complete=complete_second)
    def cli(first, second):
        pass
    for sh in ('bash', 'zsh', 'fish', 'powershell'):
        res = runner.complete(cli, ['my file'], 'hello world', shell=sh)
        with _tm.raises(73):
            _tm.obs(74, (res.values, res.exit_code))
    _tm.obs(75, ())

def test_c021(runner: CliRunner) -> None:

    def complete_slot(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem(f's{ctx.completion_index}:{incomplete}')]

    @click.command()
    @click.option('--pair', nargs=2, shell_complete=complete_slot)
    def cli(pair):
        pass
    for sh in ('bash', 'zsh', 'fish', 'powershell'):
        res = runner.complete(cli, ['--pair', 'val with space'], 'part two', shell=sh)
        with _tm.raises(76):
            _tm.obs(77, (res.values, res.exit_code))
    _tm.obs(78, ())

def test_c022() -> None:

    def complete_env(ctx, param, incomplete):
        val = f"{os.environ.get('KEEP')}|{os.environ.get('OVR')}|{os.environ.get('DROP')}|{os.environ.get('ADD')}"
        return [click.shell_completion.CompletionItem(val)]

    @click.command()
    @click.argument('x', shell_complete=complete_env)
    def cli(x):
        pass
    runner = CliRunner(env={'KEEP': 'k', 'OVR': 'old', 'DROP': 'gone'})
    for sh in (None, 'bash', 'zsh', 'fish', 'powershell'):
        res = runner.complete(cli, [], '', shell=sh, env={'OVR': 'new', 'DROP': None, 'ADD': 'yes'})
        with _tm.raises(79):
            _tm.obs(80, (res.values,))
    _tm.obs(81, ())

def test_c023(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('COMP_WORDS', 'pre_words')
    monkeypatch.delenv('COMP_CWORD', raising=False)
    monkeypatch.delenv('_LEAK_CLI_COMPLETE', raising=False)

    def boom_complete(ctx, param, incomplete):
        raise RuntimeError('boom')

    @click.command()
    @click.argument('x', type=click.Choice(['a']))
    def ok_cli(x):
        pass

    @click.command()
    @click.argument('x', shell_complete=boom_complete)
    def fail_cli(x):
        pass
    runner = CliRunner(env={'RUNNER_ONLY': '1'})
    for sh in ('bash', 'zsh', 'fish', 'powershell'):
        runner.complete(ok_cli, [], '', shell=sh, prog_name='leak-cli')
        with _tm.raises(82):
            _tm.obs(83, (os.environ,))
    with _tm.raises(84):
        _tm.obs(85, (runner.complete(fail_cli, [], '', shell='bash', prog_name='leak-cli'),))
    with _tm.raises(86):
        _tm.obs(87, (os.environ,))
    _tm.obs(88, ())

def test_c024(runner: CliRunner) -> None:

    @click.command()
    @click.option('--pair', type=(click.Choice(['a', 'b']), click.Choice(['1', '2'])))
    def cli(pair):
        pass
    direct_api = click.shell_completion.ShellComplete(cli, {}, 'cli', '_CLI_COMPLETE')
    items_sc = direct_api.get_completions(['--pair', 'a'], '')
    res = runner.complete(cli, ['--pair', 'a'], '')
    with _tm.raises(89):
        _tm.obs(90, ([i.value for i in items_sc],))
    assert res.values == [i.value for i in items_sc]
    _tm.obs(91, ())

def test_c025(runner: CliRunner) -> None:

    @click.command()
    @click.argument('mode', type=click.Choice(['alpha', 'beta']))
    def cli(mode):
        pass
    assert click.shell_completion.get_completion_class('bash') is click.shell_completion.BashComplete
    assert click.shell_completion.get_completion_class('zsh') is click.shell_completion.ZshComplete
    assert click.shell_completion.get_completion_class('fish') is click.shell_completion.FishComplete
    assert click.shell_completion.get_completion_class('powershell') is click.shell_completion.PowerShellComplete
    bash_res = runner.complete(cli, [], 'a', shell='bash')
    with _tm.raises(92):
        _tm.obs(93, (bash_res.formatted,))
    zsh_res = runner.complete(cli, [], 'a', shell='zsh')
    with _tm.raises(94):
        _tm.obs(95, (zsh_res.formatted,))
    ps_res = runner.complete(cli, [], 'a', shell='powershell')
    with _tm.raises(96):
        _tm.obs(97, (ps_res.formatted,))
    _tm.obs(98, ())

def test_c026(runner: CliRunner) -> None:
    seen: list[int] = []

    def record_slot(ctx, param, incomplete):
        seen.append(ctx.completion_index)
        return [click.shell_completion.CompletionItem(f'slot{ctx.completion_index}')]

    @click.command()
    @click.argument('nums', type=int, nargs=-1, shell_complete=record_slot)
    def var_int_cli(nums):
        pass
    with _tm.raises(99):
        _tm.obs(100, (runner.complete(var_int_cli, []).values, runner.complete(var_int_cli, ['not_an_int']).values, runner.complete(var_int_cli, ['not_an_int', 'also_bad']).values, seen))

    @click.command()
    @click.argument('triple', type=(click.Choice(['x1']), click.Choice(['x2']), click.Choice(['x3'])))
    @click.argument('tail', type=click.Choice(['done']))
    def triple_cli(triple, tail):
        pass
    with _tm.raises(101):
        _tm.obs(102, (runner.complete(triple_cli, []).values, runner.complete(triple_cli, ['bad1']).values, runner.complete(triple_cli, ['bad1', 'bad2']).values, runner.complete(triple_cli, ['bad1', 'bad2', 'bad3']).values))
    _tm.obs(103, ())

def test_c027(runner: CliRunner) -> None:

    @click.command()
    @click.argument('head', type=int)
    @click.argument('mid', type=(click.Choice(['x']), click.Choice(['y']), click.Choice(['z'])))
    @click.argument('end', type=click.Choice(['finish']))
    def cli(head, mid, end):
        pass
    with _tm.raises(104):
        _tm.obs(105, (runner.complete(cli, ['bad_int']).values, runner.complete(cli, ['10', 'x']).values, runner.complete(cli, ['10', 'x', 'y']).values, runner.complete(cli, ['10', 'x', 'y', 'z']).values))
    _tm.obs(106, ())

def test_c028(runner: CliRunner) -> None:

    @click.command()
    @click.option('--verbose', is_flag=True)
    @click.option('-p', '--pair', type=(click.Choice(['a', 'b']), click.Choice(['1', '2'])))
    @click.option('--tag', multiple=True)
    def cli(verbose, pair, tag):
        pass
    with _tm.raises(107):
        _tm.obs(108, (runner.complete(cli, [], '--v').values, runner.complete(cli, ['--verbose'], '--v').values))
    long_partial = runner.complete(cli, ['--pair', 'a'], '--').values
    with _tm.raises(109):
        _tm.obs(110, (long_partial,))
    short_partial = runner.complete(cli, ['-p', 'a'], '-').values
    with _tm.raises(111):
        _tm.obs(112, (short_partial, runner.complete(cli, ['--tag', 'x'], '--t').values))
    _tm.obs(113, ())

def test_c029(runner: CliRunner) -> None:

    @click.group(chain=True)
    def cli():
        pass

    @cli.command()
    @click.argument('triple', type=(click.Choice(['a']), click.Choice(['b']), click.Choice(['c'])))
    def first(triple):
        pass

    @cli.command()
    @click.argument('dest', type=click.Choice(['done']))
    def second(dest):
        pass
    with _tm.raises(114):
        _tm.obs(115, (runner.complete(cli, ['first']).values, runner.complete(cli, ['first', 'a']).values, runner.complete(cli, ['first', 'a', 'b']).values, runner.complete(cli, ['first', 'a', 'b', 'c']).values, runner.complete(cli, ['first', 'a', 'b', 'c', 'second']).values))
    _tm.obs(116, ())

def test_c030(runner: CliRunner) -> None:

    @click.group()
    @click.argument('triple', type=(click.Choice(['sub', 'alt']), click.Choice(['m1', 'm2']), click.Choice(['e1'])))
    def grp(triple):
        pass

    @grp.command()
    @click.argument('leaf', type=click.Choice(['leaf_val']))
    def sub(leaf):
        pass
    with _tm.raises(117):
        _tm.obs(118, (runner.complete(grp, []).values, runner.complete(grp, ['sub']).values, runner.complete(grp, ['sub', 'm1']).values, runner.complete(grp, ['sub', 'm1', 'e1']).values, runner.complete(grp, ['sub', 'm1', 'e1', 'sub']).values))

    def set_first(ctx, param, value):
        if value:
            ctx.params['first'] = 'f1'
            ctx.set_parameter_source('first', click.ParameterSource.COMMANDLINE)
        return value

    @click.command()
    @click.option('--preset', is_flag=True, is_eager=True, expose_value=False, callback=set_first)
    @click.argument('first', type=click.Choice(['f1', 'f2']))
    @click.argument('second', type=click.Choice(['s1', 's2']))
    def fallback_cli(first, second):
        pass
    with _tm.raises(119):
        _tm.obs(120, (runner.complete(fallback_cli, ['--unknown-opt']).values, runner.complete(fallback_cli, ['--preset', '--unknown-opt']).values))

    def set_pair(ctx, param, value):
        if value:
            ctx.params['pair'] = ('p1',)
            ctx.set_parameter_source('pair', click.ParameterSource.COMMANDLINE)
        return value

    @click.command()
    @click.option('--preset-pair', is_flag=True, is_eager=True, expose_value=False, callback=set_pair)
    @click.argument('pair', type=(click.Choice(['p1']), click.Choice(['p2'])))
    def fallback_pair_cli(pair):
        pass
    with _tm.raises(121):
        _tm.obs(122, (runner.complete(fallback_pair_cli, ['--preset-pair', '--unknown-opt']).values,))
    _tm.obs(123, ())
