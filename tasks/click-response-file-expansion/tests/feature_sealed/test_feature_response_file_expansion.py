import _taskmint_obs as _tm
import os
import pytest
import click
from click.testing import CliRunner

def test_c001():
    cmd = click.Command('t')
    ctx = click.Context(cmd)
    with _tm.raises(0):
        _tm.obs(1, (ctx.response_file_prefix, ctx.max_response_file_depth))
    _tm.obs(2, ())

def test_c002():
    cmd = click.Command('t')
    for bad in ('', ' ', '\t', 'a b', '@\n', 123):
        with _tm.raises(3):
            _tm.obs(4, (click.Context(cmd, response_file_prefix=bad),))
    for bad_depth in (0, -1, -10, True, False, '8', 2.5):
        with _tm.raises(5):
            _tm.obs(6, (click.Context(cmd, max_response_file_depth=bad_depth),))
    _tm.obs(7, ())

def test_c003():
    cmd = click.Command('t')
    parent = click.Context(cmd, response_file_prefix='@', max_response_file_depth=3)
    child = click.Context(cmd, parent=parent)
    with _tm.raises(8):
        _tm.obs(9, (child.response_file_prefix, child.max_response_file_depth))
    child_override = click.Context(cmd, parent=parent, response_file_prefix='+', max_response_file_depth=8)
    with _tm.raises(10):
        _tm.obs(11, (child_override.response_file_prefix, child_override.max_response_file_depth))
    _tm.obs(12, ())

def test_c004():
    cmd = click.Command('t')
    ctx = click.Context(cmd, response_file_prefix='@', max_response_file_depth=4)
    info = ctx.to_info_dict()
    with _tm.raises(13):
        _tm.obs(14, (info['response_file_prefix'], info['max_response_file_depth']))
    _tm.obs(15, ())

def test_c005(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'val.rsp').write_text('fromfile\n', encoding='utf-8')
    (tmp_path / 'opts.rsp').write_text('@@nested\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--name', default='')
    @click.option('--email', default='')
    @click.argument('items', nargs=-1)
    def cli(name, email, items):
        click.echo(f"{name}|{email}|{' '.join(items)}")
    r = CliRunner().invoke(cli, ['--name', '@val.rsp', '--email=@inline', '@', '@@lit', '@opts.rsp'])
    with _tm.raises(16):
        _tm.obs(17, (r.exit_code, r.output))
    _tm.obs(18, ())

def test_c006(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.rsp').write_text('expanded\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.argument('items', nargs=-1)
    def cli(items):
        click.echo(' '.join(items))
    r = CliRunner().invoke(cli, ['@a.rsp', '--', '@a.rsp', '@@lit', '@missing.rsp'])
    with _tm.raises(19):
        _tm.obs(20, (r.exit_code, r.output))
    _tm.obs(21, ())

def test_c007(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'args.rsp').write_text('# leading comment\n   # indented comment\n\n   --title "hello world"\n--color #ff0000\n--note \'single quoted\'\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--title')
    @click.option('--color')
    @click.option('--note')
    def cli(title, color, note):
        click.echo(f'{title}|{color}|{note}')
    r = CliRunner().invoke(cli, ['@args.rsp'])
    with _tm.raises(22):
        _tm.obs(23, (r.exit_code, r.output))
    _tm.obs(24, ())

def test_c008(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'bad.rsp').write_text('--title "unclosed\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--title')
    def cli(title):
        pass
    r = CliRunner().invoke(cli, ['@bad.rsp'], standalone_mode=False)
    assert isinstance(r.exception, click.ResponseFileError)
    assert isinstance(r.exception, click.UsageError)
    with _tm.raises(25):
        _tm.obs(26, (r.exception.filename,))
    assert r.exception.chain == (os.path.realpath('bad.rsp'),)
    with _tm.raises(27):
        _tm.obs(28, (r.exception.format_message(),))
    r_sa = CliRunner().invoke(cli, ['@bad.rsp'])
    with _tm.raises(29):
        _tm.obs(30, (r_sa.exit_code,))
    _tm.obs(31, ())

def test_c009(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    sub = tmp_path / 'sub'
    sub.mkdir()
    (tmp_path / 'base.rsp').write_text('--mode wrong_cwd\n', encoding='utf-8')
    (sub / 'base.rsp').write_text('--mode right_sub\n', encoding='utf-8')
    (sub / 'top.rsp').write_text('@base.rsp\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--mode')
    def cli(mode):
        click.echo(mode)
    r = CliRunner().invoke(cli, ['@sub/top.rsp'])
    with _tm.raises(32):
        _tm.obs(33, (r.exit_code, r.output))
    _tm.obs(34, ())

def test_c010(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    other = tmp_path / 'other'
    other.mkdir()
    abs_file = other / 'abs.rsp'
    abs_file.write_text('--val from_abs\n', encoding='utf-8')
    sub = tmp_path / 'sub'
    sub.mkdir()
    (sub / 'top.rsp').write_text(f'@{abs_file.as_posix()}\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--val')
    def cli(val):
        click.echo(val)
    r = CliRunner().invoke(cli, ['@sub/top.rsp'])
    with _tm.raises(35):
        _tm.obs(36, (r.exit_code, r.output))
    _tm.obs(37, ())

def test_c011(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.rsp').write_text('@b.rsp\n', encoding='utf-8')
    (tmp_path / 'b.rsp').write_text('@a.rsp\n', encoding='utf-8')
    (tmp_path / 'sib.rsp').write_text('--tag x\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@', 'max_response_file_depth': 1})
    @click.option('--tag', multiple=True)
    def cli(tag):
        click.echo(','.join(tag))
    r_sib = CliRunner().invoke(cli, ['@sib.rsp', '@sib.rsp'])
    with _tm.raises(38):
        _tm.obs(39, (r_sib.exit_code, r_sib.output))
    (tmp_path / 'self.rsp').write_text('@self.rsp\n', encoding='utf-8')
    r_self = CliRunner().invoke(cli, ['@self.rsp'], standalone_mode=False)
    assert isinstance(r_self.exception, click.ResponseFileError)
    c_self = os.path.realpath('self.rsp')
    assert r_self.exception.chain == (c_self, c_self)
    with _tm.raises(40):
        _tm.obs(41, (r_self.exception.format_message(), c_self))
    _tm.obs(42, ())

def test_c012(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'd1.rsp').write_text('@d2.rsp\n', encoding='utf-8')
    (tmp_path / 'd2.rsp').write_text('@d3.rsp\n', encoding='utf-8')
    (tmp_path / 'd3.rsp').write_text('--x ok\n', encoding='utf-8')
    (tmp_path / 'bad_utf8.rsp').write_bytes(b'\xff\xfe\xfd')

    @click.command(context_settings={'response_file_prefix': '@', 'max_response_file_depth': 2})
    @click.option('--x')
    def cli(x):
        click.echo(x)
    r_dep = CliRunner().invoke(cli, ['@d1.rsp'], standalone_mode=False)
    assert isinstance(r_dep.exception, click.ResponseFileError)
    with _tm.raises(43):
        _tm.obs(44, (r_dep.exception.format_message(),))
    r_miss = CliRunner().invoke(cli, ['@missing.rsp'], standalone_mode=False)
    assert isinstance(r_miss.exception, click.ResponseFileError)
    with _tm.raises(45):
        _tm.obs(46, (r_miss.exception.format_message(),))
    r_utf = CliRunner().invoke(cli, ['@bad_utf8.rsp'], standalone_mode=False)
    assert isinstance(r_utf.exception, click.ResponseFileError)
    with _tm.raises(47):
        _tm.obs(48, (r_utf.exception.format_message(),))
    _tm.obs(49, ())

def test_c013(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'inner.rsp').write_text('--opt in -- @inner_after @@in\n', encoding='utf-8')
    (tmp_path / 'outer.rsp').write_text('@inner.rsp @outer_after @@out\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--opt', default='d')
    @click.argument('items', nargs=-1)
    def cli(opt, items):
        click.echo(f"{opt}|{' '.join(items)}")
    r = CliRunner().invoke(cli, ['@outer.rsp', '@cli_after', '@@cli'])
    with _tm.raises(50):
        _tm.obs(51, (r.exit_code, r.output))
    _tm.obs(52, ())

def test_c014(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'stop.rsp').write_text('-- --flag\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--flag', is_flag=True)
    @click.argument('items', nargs=-1)
    def cli(flag, items):
        click.echo(f"{flag}|{' '.join(items)}")
    r = CliRunner().invoke(cli, ['@stop.rsp', '--flag'])
    with _tm.raises(53):
        _tm.obs(54, (r.exit_code, r.output))
    _tm.obs(55, ())

def test_c015(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'sub.rsp').write_text('one two\n', encoding='utf-8')
    (tmp_path / 'group.rsp').write_text('--verbose run @not-expanded +sub.rsp\n', encoding='utf-8')

    @click.group(context_settings={'response_file_prefix': '@'})
    @click.option('--verbose', is_flag=True)
    def cli(verbose):
        click.echo(f'verbose={verbose}')

    @cli.command(context_settings={'response_file_prefix': '+'})
    @click.argument('items', nargs=-1)
    def run(items):
        click.echo(' '.join(items))
    r = CliRunner().invoke(cli, ['@group.rsp'])
    with _tm.raises(56):
        _tm.obs(57, (r.exit_code, r.output))
    _tm.obs(58, ())

def test_c016(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 's1.rsp').write_text('--x 1\n', encoding='utf-8')
    (tmp_path / 's2.rsp').write_text('--y 2\n', encoding='utf-8')

    @click.group(chain=True, context_settings={'response_file_prefix': '@'})
    def cli():
        pass

    @cli.command()
    @click.option('--x')
    def first(x):
        click.echo(f'first:{x}')

    @cli.command()
    @click.option('--y')
    def second(y):
        click.echo(f'second:{y}')
    r = CliRunner().invoke(cli, ['first', '@s1.rsp', 'second', '@s2.rsp'])
    with _tm.raises(59):
        _tm.obs(60, (r.exit_code, r.output))
    _tm.obs(61, ())

def test_c017(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert click.ParameterSource.PROMPT < click.ParameterSource.COMMANDLINE < click.ParameterSource.RESPONSE_FILE < click.ParameterSource.ENVIRONMENT < click.ParameterSource.DEFAULT_MAP < click.ParameterSource.DEFAULT
    (tmp_path / 'opt.rsp').write_text('--mode rf\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--mode', envvar='APP_MODE', default='def')
    @click.pass_context
    def cli(ctx, mode):
        click.echo(f"{mode}:{ctx.get_parameter_source('mode').name}")
    runner = CliRunner()
    r1 = runner.invoke(cli, ['@opt.rsp'], env={'APP_MODE': 'env'})
    with _tm.raises(62):
        _tm.obs(63, (r1.exit_code, r1.output))
    r2 = runner.invoke(cli, ['--mode', 'cli', '@opt.rsp'])
    with _tm.raises(64):
        _tm.obs(65, (r2.exit_code, r2.output))
    r3 = runner.invoke(cli, ['@opt.rsp', '--mode', 'cli'])
    with _tm.raises(66):
        _tm.obs(67, (r3.exit_code, r3.output))
    _tm.obs(68, ())

def test_c018(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'm.rsp').write_text('--TAG a\n-v\narg1\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@', 'token_normalize_func': str.lower})
    @click.option('--tag', multiple=True)
    @click.option('-v', count=True)
    @click.argument('items', nargs=-1)
    @click.pass_context
    def cli(ctx, tag, v, items):
        click.echo(f"{list(tag)}:{ctx.get_parameter_source('tag').name}|{v}:{ctx.get_parameter_source('v').name}|{list(items)}:{ctx.get_parameter_source('items').name}")
    runner = CliRunner()
    r1 = runner.invoke(cli, ['@m.rsp'])
    with _tm.raises(69):
        _tm.obs(70, (r1.exit_code, r1.output))
    r2 = runner.invoke(cli, ['@m.rsp', '--tag', 'b', '-v', 'arg2'])
    with _tm.raises(71):
        _tm.obs(72, (r2.exit_code, r2.output))
    _tm.obs(73, ())

def test_c019(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'good1.rsp').write_text('--a 1\n', encoding='utf-8')
    (tmp_path / 'badq.rsp').write_text('--b "unclosed\n', encoding='utf-8')
    (tmp_path / 'good2.rsp').write_text('--c 3\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--a')
    @click.option('--b')
    @click.option('--c')
    def cli(a, b, c):
        pass
    ctx = cli.make_context('cli', ['@good1.rsp', '@missing.rsp', '@badq.rsp', '@good2.rsp'], resilient_parsing=True)
    with _tm.raises(74):
        _tm.obs(75, (ctx.params['a'], ctx.params['b'], ctx.params['c']))
    _tm.obs(76, ())

def test_c020(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'cyc.rsp').write_text('@cyc.rsp\n', encoding='utf-8')
    (tmp_path / 'ok.rsp').write_text('--x yes\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@', 'max_response_file_depth': 1})
    @click.option('--x')
    def cli(x):
        pass
    ctx = cli.make_context('cli', ['@cyc.rsp', '@ok.rsp'], resilient_parsing=True)
    with _tm.raises(77):
        _tm.obs(78, (ctx.params['x'],))
    _tm.obs(79, ())

def test_c021(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from click.shell_completion import ShellComplete

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.option('--mode', type=click.Choice(['dev', 'prod']))
    def build(mode):
        pass
    comp = ShellComplete(build, {}, 'build', '_BUILD_COMPLETE')
    items = comp.get_completions(['@missing.rsp'], '@sub/b')
    with _tm.raises(80):
        _tm.obs(81, (len(items), items[0].type, items[0].value))
    items_bare = comp.get_completions([], '@')
    with _tm.raises(82):
        _tm.obs(83, (len(items_bare), items_bare[0].type, items_bare[0].value))
    _tm.obs(84, ())

def test_c022(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from click.shell_completion import ShellComplete
    (tmp_path / 'dash.rsp').write_text('--\n', encoding='utf-8')

    @click.command(context_settings={'response_file_prefix': '@'})
    @click.argument('target', required=False)
    def build(target):
        pass
    comp = ShellComplete(build, {}, 'build', '_BUILD_COMPLETE')
    esc_items = comp.get_completions([], '@@sub')
    assert not (len(esc_items) == 1 and esc_items[0].type == 'file')
    dd_items = comp.get_completions(['--'], '@sub')
    assert not (len(dd_items) == 1 and dd_items[0].type == 'file')
    rf_dd_items = comp.get_completions(['@dash.rsp'], '@sub')
    assert not (len(rf_dd_items) == 1 and rf_dd_items[0].type == 'file')
    _tm.obs(85, ())
