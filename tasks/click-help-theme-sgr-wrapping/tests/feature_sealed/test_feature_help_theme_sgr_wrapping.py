from __future__ import annotations
import _taskmint_obs as _tm
import io
import pytest
import click
from click.testing import CliRunner

@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()

def test_c001(runner: CliRunner) -> None:
    assert click.HelpTheme is click.formatting.HelpTheme
    empty = click.HelpTheme()
    for slot in ('heading', 'usage', 'option', 'metavar', 'command', 'deprecated', 'extra', 'error'):
        with _tm.raises(0):
            _tm.obs(1, (getattr(empty, slot),))
    noop = click.HelpTheme(heading={}, usage={}, option={}, metavar={}, error={})
    with _tm.raises(2):
        _tm.obs(3, (noop.heading,))

    @click.command()
    @click.option('-n', '--num', type=int, default=1, show_default=True, help='Count.')
    def plain_cli(num):
        pass

    @click.command(context_settings={'help_theme': noop})
    @click.option('-n', '--num', type=int, default=1, show_default=True, help='Count.')
    def noop_cli(num):
        pass
    r_plain = runner.invoke(plain_cli, ['--help'], prog_name='app', color=True)
    r_noop = runner.invoke(noop_cli, ['--help'], prog_name='app', color=True)
    assert r_noop.output == r_plain.output
    with _tm.raises(4):
        _tm.obs(5, (r_noop.output,))
    _tm.obs(6, ())

def test_c002() -> None:
    assert isinstance(click.HelpTheme(), click.HelpTheme)
    for bad in [lambda: click.HelpTheme(heading='red'), lambda: click.HelpTheme(usage=123), lambda: click.HelpTheme(option={'not_a_style_kwarg': True}), lambda: click.HelpTheme(error={'text': 'hello'})]:
        with _tm.raises(7):
            _tm.obs(8, (bad(),))
    for bad in [lambda: click.HelpTheme(heading={'fg': 'not-a-color'}), lambda: click.HelpTheme(heading={'fg': 256}), lambda: click.HelpTheme(heading={'fg': -1}), lambda: click.HelpTheme(heading={'fg': True}), lambda: click.HelpTheme(heading={'bg': (1, 2)}), lambda: click.HelpTheme(heading={'fg': (0, 0, 300)})]:
        with _tm.raises(9):
            _tm.obs(10, (bad(),))
    with _tm.raises(11):
        _tm.obs(12, (click.HelpFormatter(theme='invalid'),))

    @click.command()
    def dummy():
        pass
    with _tm.raises(13):
        _tm.obs(14, (click.Context(dummy, help_theme='invalid'),))
    _tm.obs(15, ())

def test_c003() -> None:
    text = '\x1b[31mhello world again\x1b[0m'
    wrapped = click.wrap_text(text, width=12, initial_indent='> ', subsequent_indent='  ')
    with _tm.raises(16):
        _tm.obs(17, (wrapped, click.unstyle(wrapped), click.wrap_text('\x1b[31mshort', width=40)))
    _tm.obs(18, ())

def test_c004() -> None:
    text = '\x1b[31mhello\x1b[0m \x1b[32mworld again\x1b[0m'
    wrapped = click.wrap_text(text, width=8, subsequent_indent='  ')
    with _tm.raises(19):
        _tm.obs(20, (wrapped,))
    _tm.obs(21, ())

def test_c005() -> None:
    para = '\x1b[36mfirst para\n\nsecond para\x1b[0m'
    w_para = click.wrap_text(para, width=40, initial_indent='  ', subsequent_indent='  ', preserve_paragraphs=True)
    lines = w_para.split('\n')
    with _tm.raises(22):
        _tm.obs(23, (lines,))
    raw_blk = '\x08\n\x1b[32mline one\nline two\x1b[0m'
    w_raw = click.wrap_text(raw_blk, width=40, initial_indent='  ', subsequent_indent='  ', preserve_paragraphs=True)
    with _tm.raises(24):
        _tm.obs(25, (w_raw,))
    _tm.obs(26, ())

def test_c006() -> None:
    s = '\x1b[1;2;3;4;5;7;8;9;53;38;5;208;48;5;232mhello \x1b[22;23;25;27;28;29;55;49mworld next\x1b[0m'
    wrapped = click.wrap_text(s, width=12, subsequent_indent='  ')
    with _tm.raises(27):
        _tm.obs(28, (wrapped,))
    w_empty = click.wrap_text('\x1b[1;31mhello \x1b[mworld again', width=12, subsequent_indent='  ')
    with _tm.raises(29):
        _tm.obs(30, (w_empty,))
    w_u = click.wrap_text('\x1b[4;33mhello \x1b[24mworld again\x1b[0m', width=12, subsequent_indent='  ')
    with _tm.raises(31):
        _tm.obs(32, (w_u,))
    _tm.obs(33, ())

def test_c007() -> None:
    text = '\x1b[31m\x1b[2Khello \x1b[?25lworld again\x1b[0m'
    wrapped = click.wrap_text(text, width=12, subsequent_indent='  ')
    with _tm.raises(34):
        _tm.obs(35, (wrapped,))
    second_line = wrapped.splitlines()[1]
    with _tm.raises(36):
        _tm.obs(37, (second_line,))
    _tm.obs(38, ())

def test_c008() -> None:
    theme = click.HelpTheme(heading={'fg': 'cyan', 'bold': True}, usage={'fg': 'yellow'})
    fmt = click.HelpFormatter(width=60, theme=theme, color=True)
    fmt.write_usage('mycli', '[OPTIONS]')
    fmt.write_usage('mycli', '', prefix='Run: ')
    with fmt.section('Options'):
        fmt.write_text('Body')
    out = fmt.getvalue()
    with _tm.raises(39):
        _tm.obs(40, (out,))
    assert fmt.theme is theme
    with _tm.raises(41):
        _tm.obs(42, (fmt.color,))
    _tm.obs(43, ())

def test_c009() -> None:
    theme = click.HelpTheme(heading={'fg': 'cyan', 'bold': True}, usage={'fg': 'yellow'})
    f_themed = click.HelpFormatter(width=46, theme=theme, color=True)
    f_plain = click.HelpFormatter(width=46)
    for fm in (f_themed, f_plain):
        fm.write_usage('prog', 'ARG1 ARG2 ARG3 ARG4 ARG5 ARG6 ARG7 ARG8')
        fm.write_usage('very_long_program_name_exceeding_margin', 'ARG1 ARG2 ARG3')
        with fm.section('Options'):
            left_short = click.style('-a, --alpha', fg='green') if fm is f_themed else '-a, --alpha'
            left_long = click.style('--an-extremely-long-option-name-over-thirty-chars', fg='green') if fm is f_themed else '--an-extremely-long-option-name-over-thirty-chars'
            fm.write_dl([(left_short, 'Short option with a description that wraps nicely.'), (left_long, 'Long option wraps to the next line cleanly.')])
    assert click.unstyle(f_themed.getvalue()) == f_plain.getvalue()
    _tm.obs(44, ())

def test_c010(runner: CliRunner) -> None:
    parent_theme = click.HelpTheme(heading={'fg': 'cyan'}, usage={'fg': 'yellow'})
    child_theme = click.HelpTheme(heading={'fg': 'magenta'}, usage={'fg': 'green'})

    @click.group(chain=True, context_settings={'help_theme': parent_theme})
    def cli():
        pass

    @cli.command()
    def inherited():
        pass

    @cli.command(context_settings={'help_theme': child_theme})
    def overridden():
        pass
    with click.Context(cli, help_theme=parent_theme) as pctx:
        assert pctx.make_formatter().theme is parent_theme
        with click.Context(inherited, parent=pctx) as c1:
            assert c1.help_theme is parent_theme
            assert c1.make_formatter().theme is parent_theme
        with click.Context(overridden, parent=pctx, help_theme=child_theme) as c2:
            assert c2.help_theme is child_theme
            assert c2.make_formatter().theme is child_theme
    r_inh = runner.invoke(cli, ['inherited', '--help'], color=True)
    with _tm.raises(45):
        _tm.obs(46, (r_inh.output,))
    r_ovr = runner.invoke(cli, ['overridden', '--help'], color=True)
    with _tm.raises(47):
        _tm.obs(48, (r_ovr.output,))
    _tm.obs(49, ())

def test_c011(runner: CliRunner) -> None:
    theme = click.HelpTheme(heading={'fg': 'cyan'}, usage={'fg': 'yellow'}, option={'fg': 'green'}, metavar={'fg': 'magenta'}, error={'fg': 'red'})
    fmt = click.HelpFormatter(theme=theme, color=False)
    fmt.write_usage('app', '[OPTIONS]')
    fmt.write_heading('Options')
    with _tm.raises(50):
        _tm.obs(51, (fmt.getvalue(),))

    @click.command(context_settings={'help_theme': theme, 'color': False})
    @click.option('-n', '--num', type=int, help='Number.')
    def app(num):
        raise click.ClickException('fail')
    with click.Context(app, help_theme=theme, color=False) as ctx:
        with _tm.raises(52):
            _tm.obs(53, (ctx.get_help(), ctx.get_usage()))
    with _tm.raises(54):
        _tm.obs(55, (runner.invoke(app, ['--help'], color=True).output, runner.invoke(app, [], color=True).output))
    _tm.obs(56, ())

def test_c012(runner: CliRunner) -> None:
    theme = click.HelpTheme(heading={'fg': 'cyan'}, option={'fg': 'green'})

    @click.command(context_settings={'help_theme': theme})
    @click.option('--val', help='Value.')
    def app_default(val):
        pass

    @click.command(context_settings={'help_theme': theme, 'color': True})
    @click.option('--val', help='Value.')
    def app_forced(val):
        pass
    with _tm.raises(57):
        _tm.obs(58, (runner.invoke(app_default, ['--help'], color=True).output, runner.invoke(app_default, ['--help'], color=False).output, runner.invoke(app_forced, ['--help'], color=False).output))
    with click.Context(app_forced, help_theme=theme, color=True) as ctx:
        info = ctx.to_info_dict()
        with _tm.raises(59):
            _tm.obs(60, (repr(info),))
    _tm.obs(61, ())

def test_c013(runner: CliRunner) -> None:
    theme = click.HelpTheme(option={'fg': 'green'}, metavar={'fg': 'magenta'}, extra={'dim': True})

    @click.command(context_settings={'help_theme': theme})
    @click.option('-n', '--num', type=int, default=5, show_default=True, help='Count.')
    @click.option('--yes/--no', default=False, help='Toggle.')
    def cli(num, yes):
        pass
    colored = runner.invoke(cli, ['--help'], color=True)
    plain = runner.invoke(cli, ['--help'], color=False)
    with _tm.raises(62):
        _tm.obs(63, (colored.output,))
    assert click.unstyle(colored.output) == plain.output
    _tm.obs(64, ())

def test_c014(runner: CliRunner) -> None:
    theme = click.HelpTheme(metavar={'fg': 'magenta'}, deprecated={'fg': 'red'})

    @click.command(context_settings={'help_theme': theme}, deprecated='use v2')
    @click.option('--old', help='Legacy opt.', deprecated='use --new')
    @click.argument('src', required=False, help='Source file.', deprecated=True)
    def cli(old, src):
        """Main command."""
    colored = runner.invoke(cli, ['--help'], color=True)
    plain = runner.invoke(cli, ['--help'], color=False)
    with _tm.raises(65):
        _tm.obs(66, (colored.output,))
    assert click.unstyle(colored.output) == plain.output
    with _tm.raises(67):
        _tm.obs(68, (cli.params[0].help, cli.params[1].help))
    _tm.obs(69, ())

def test_c015(runner: CliRunner) -> None:
    theme = click.HelpTheme(heading={'fg': 'cyan', 'bold': True}, command={'fg': 'blue'}, deprecated={'fg': 'red'})

    @click.group(context_settings={'help_theme': theme})
    def cli():
        pass

    @cli.command(deprecated='old sub')
    def deploy():
        """Deploy the service."""

    @cli.command()
    def status():
        """Show status."""
    colored = runner.invoke(cli, ['--help'], color=True)
    plain = runner.invoke(cli, ['--help'], color=False)
    with _tm.raises(70):
        _tm.obs(71, (colored.output,))
    assert click.unstyle(colored.output) == plain.output
    _tm.obs(72, ())

def test_c016() -> None:
    theme = click.HelpTheme(option={'fg': 'green'}, metavar={'fg': 'magenta'})

    @click.command()
    @click.option('-n', '--num', type=int)
    @click.option('--enable/--disable', default=True)
    def cli(num, enable):
        pass
    with click.Context(cli, help_theme=theme, color=True) as ctx:
        opt_num, opt_flag = cli.params
        with _tm.raises(73):
            _tm.obs(74, (opt_num.get_help_spec(ctx), opt_flag.get_help_spec(ctx), opt_num.get_help_spec(ctx), opt_flag.get_help_spec(ctx)))
        rec_left, _ = opt_num.get_help_record(ctx)
        with _tm.raises(75):
            _tm.obs(76, (rec_left,))
        assert click.unstyle(rec_left) == opt_num.get_help_spec(ctx)
    _tm.obs(77, ())

def test_c017() -> None:
    theme = click.HelpTheme(option={'fg': 'green'}, metavar={'fg': 'magenta'})

    @click.command()
    @click.option('--secret', type=str, hidden=True)
    def cli(secret):
        pass
    with click.Context(cli, help_theme=theme, color=True) as ctx:
        opt = cli.params[0]
        with _tm.raises(78):
            _tm.obs(79, (opt.get_help_record(ctx), opt.get_help_spec(ctx), opt.get_help_spec(ctx)))
    _tm.obs(80, ())

def test_c018(runner: CliRunner) -> None:
    theme = click.HelpTheme(error={'fg': 'red', 'bold': True})

    @click.command(context_settings={'help_theme': theme})
    def app():
        raise click.ClickException('boom')
    res = runner.invoke(app, [], color=True)
    with _tm.raises(81):
        _tm.obs(82, (res.exit_code, res.output))
    plain = runner.invoke(app, [], color=False)
    with _tm.raises(83):
        _tm.obs(84, (plain.exit_code, plain.output))
    with _tm.raises(85):
        _tm.obs(86, (app.main([], standalone_mode=False),))
    _tm.obs(87, ())

def test_c019(runner: CliRunner) -> None:
    theme = click.HelpTheme(error={'fg': 'red', 'bold': True}, usage={'fg': 'yellow'}, command={'fg': 'cyan'})

    @click.command(context_settings={'help_theme': theme})
    @click.option('--port', type=int)
    def app(port):
        pass
    bad_opt = runner.invoke(app, ['--unknown'], color=True)
    with _tm.raises(88):
        _tm.obs(89, (bad_opt.exit_code, bad_opt.output))
    bad_val = runner.invoke(app, ['--port', 'abc'], color=True)
    with _tm.raises(90):
        _tm.obs(91, (bad_val.exit_code, bad_val.output))
    _tm.obs(92, ())

def test_c020() -> None:
    theme = click.HelpTheme(error={'fg': 'red', 'bold': True})

    @click.command()
    def app():
        pass
    with click.Context(app, help_theme=theme, color=True):
        exc = click.UsageError('detached error')
    buf = io.StringIO()
    exc.show(file=buf)
    with _tm.raises(93):
        _tm.obs(94, (buf.getvalue(),))
    _tm.obs(95, ())

def test_c021() -> None:
    s = '\x1b[1;31;44mhello \x1b[39mworld again\x1b[0m'
    wrapped = click.wrap_text(s, width=12, subsequent_indent='  ')
    with _tm.raises(96):
        _tm.obs(97, (wrapped, click.wrap_text('\x1b[1;44mhello \x1b[;32mworld again\x1b[0m', width=12, subsequent_indent='  '), click.wrap_text('\x1b[44m\x1b[31m\x1b[4m\x1b[1mhello world again\x1b[0m', width=12, subsequent_indent='  ')))
    _tm.obs(98, ())

def test_c022() -> None:
    s = '\x1b[38;2;255;1;5;48;2;2;4;9mhello world again\x1b[0m'
    wrapped = click.wrap_text(s, width=12, subsequent_indent='  ')
    with _tm.raises(99):
        _tm.obs(100, (wrapped, click.wrap_text('\x1b[38;5;2;48;5;5mhello \x1b[39mworld again\x1b[0m', width=12, subsequent_indent='  ')))
    _tm.obs(101, ())

def test_c023() -> None:
    rgb = '\x1b[38;2;255;1;5mabcdefgh\x1b[0m'
    broken = click.wrap_text(rgb, width=4, subsequent_indent=' ')
    with _tm.raises(102):
        _tm.obs(103, (broken, click.unstyle(broken)))
    _tm.obs(104, ())

def test_c024() -> None:
    w_reset = click.wrap_text('\x1b[31mab\x1b[0mcd', width=2)
    with _tm.raises(105):
        _tm.obs(106, (w_reset,))
    w_mid = click.wrap_text('\x1b[31mab\x1b[1mcdef\x1b[0m', width=3, subsequent_indent=' ')
    with _tm.raises(107):
        _tm.obs(108, (w_mid, click.unstyle(w_mid)))
    _tm.obs(109, ())
