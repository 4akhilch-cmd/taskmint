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
