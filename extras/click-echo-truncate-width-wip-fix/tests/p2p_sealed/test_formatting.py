import _taskmint_obs as _tm
import pytest
import click
from click._compat import strip_ansi

def test_basic_functionality(runner):

    @click.command()
    def cli():
        """First paragraph.

        This is a very long second
        paragraph and not correctly
        wrapped but it will be rewrapped.

        \x08
        This is
        a paragraph
        without rewrapping.

        \x08
        1
         2
          3

        And this is a paragraph
        that will be rewrapped again.
        """
    result = runner.invoke(cli, ['--help'], terminal_width=60)
    assert not result.exception
    _tm.obs(220000, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220001, ())

def test_wrapping_long_options_strings(runner):

    @click.group()
    def cli():
        """Top level command"""

    @cli.group()
    def a_very_long():
        """Second level"""

    @a_very_long.command()
    @click.argument('first')
    @click.argument('second')
    @click.argument('third')
    @click.argument('fourth')
    @click.argument('fifth')
    @click.argument('sixth')
    def command():
        """A command."""
    result = runner.invoke(cli, ['a-very-long', 'command', '--help'], terminal_width=54)
    assert not result.exception
    _tm.obs(220002, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220003, ())

def test_wrapping_long_command_name(runner):

    @click.group()
    def cli():
        """Top level command"""

    @cli.group()
    def a_very_very_very_long():
        """Second level"""

    @a_very_very_very_long.command()
    @click.argument('first')
    @click.argument('second')
    @click.argument('third')
    @click.argument('fourth')
    @click.argument('fifth')
    @click.argument('sixth')
    def command():
        """A command."""
    result = runner.invoke(cli, ['a-very-very-very-long', 'command', '--help'], terminal_width=54)
    assert not result.exception
    _tm.obs(220004, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220005, ())

def test_formatting_empty_help_lines(runner):

    @click.command()
    def cli():
        """Top level command

        """
    result = runner.invoke(cli, ['--help'])
    assert not result.exception
    _tm.obs(220006, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220007, ())

def test_formatting_usage_error(runner):

    @click.command()
    @click.argument('arg')
    def cmd(arg):
        click.echo(f'arg:{arg}')
    result = runner.invoke(cmd, [])
    _tm.obs(220008, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220009, ())

def test_formatting_usage_error_metavar_missing_arg(runner):

    @click.command()
    @click.argument('arg', metavar='metavar')
    def cmd(arg):
        pass
    result = runner.invoke(cmd, [])
    _tm.obs(220010, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220011, ())

def test_formatting_usage_error_metavar_bad_arg(runner):

    @click.command()
    @click.argument('arg', type=click.INT, metavar='metavar')
    def cmd(arg):
        pass
    result = runner.invoke(cmd, ['3.14'])
    _tm.obs(220012, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220013, ())

def test_formatting_usage_error_nested(runner):

    @click.group()
    def cmd():
        pass

    @cmd.command()
    @click.argument('bar')
    def foo(bar):
        click.echo(f'foo:{bar}')
    result = runner.invoke(cmd, ['foo'])
    _tm.obs(220014, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220015, ())

def test_formatting_usage_error_no_help(runner):

    @click.command(add_help_option=False)
    @click.argument('arg')
    def cmd(arg):
        click.echo(f'arg:{arg}')
    result = runner.invoke(cmd, [])
    _tm.obs(220016, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220017, ())

def test_formatting_usage_custom_help(runner):

    @click.command(context_settings=dict(help_option_names=['--man']))
    @click.argument('arg')
    def cmd(arg):
        click.echo(f'arg:{arg}')
    result = runner.invoke(cmd, [])
    _tm.obs(220018, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220019, ())

@pytest.mark.parametrize(('help_names', 'extra_options', 'expected_hint'), [(['-h', '--help'], [], "Try 'cli foo --help' for help."), (['-h', '--help'], [click.option('--host', '-h')], "Try 'cli foo --help' for help."), (['-h', '--help'], [click.option('--help-file', '--help')], "Try 'cli foo -h' for help."), (['-h', '--help'], [click.option('--host', '-h'), click.option('--help-file', '--help')], None), (['--man'], [], "Try 'cli foo --man' for help."), (['-h', '--help', '--info'], [click.option('--info-file', '--info')], "Try 'cli foo --help' for help.")])
def test_formatting_usage_error_help_hint(runner, help_names, extra_options, expected_hint):

    @click.group(context_settings={'help_option_names': help_names})
    def cli():
        pass

    @cli.command()
    @click.argument('required_arg')
    def foo(required_arg, **kwargs):
        pass
    for option in extra_options:
        option(foo)
    result = runner.invoke(cli, ['foo'])
    _tm.obs(220020, (result.exit_code, result.output, result.output.splitlines()))
    lines = result.output.splitlines()
    _tm.obs(220021, (lines[0], lines[-1]))
    if expected_hint is not None:
        _tm.obs(220022, (lines,))
    else:
        _tm.obs(220023, (lines,))
    _tm.obs(220024, ())

def test_formatting_custom_type_metavar(runner):

    class MyType(click.ParamType):

        def get_metavar(self, param: click.Parameter, ctx: click.Context):
            return 'MY_TYPE'

    @click.command('foo')
    @click.help_option()
    @click.argument('param', type=MyType())
    def cmd(param):
        pass
    result = runner.invoke(cmd, '--help')
    assert not result.exception
    _tm.obs(220025, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220026, ())

def test_truncating_docstring(runner):

    @click.command()
    @click.pass_context
    def cli(ctx):
        """First paragraph.

        This is a very long second
        paragraph and not correctly
        wrapped but it will be rewrapped.
        \x0c

        :param click.core.Context ctx: Click context.
        """
    result = runner.invoke(cli, ['--help'], terminal_width=60)
    assert not result.exception
    _tm.obs(220027, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220028, ())

def test_truncating_docstring_no_help(runner):

    @click.command()
    @click.pass_context
    def cli(ctx):
        """
        \x0c

        This text should be truncated.
        """
    result = runner.invoke(cli, ['--help'], terminal_width=60)
    assert not result.exception
    _tm.obs(220029, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220030, ())

def test_removing_multiline_marker(runner):

    @click.group()
    def cli():
        pass

    @cli.command()
    def cmd1():
        """\x08
        This is command with a multiline help text
        which should not be rewrapped.
        The output of the short help text should
        not contain the multiline marker.
        """
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(220031, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220032, ())

def test_global_show_default(runner):

    @click.command(context_settings=dict(show_default=True))
    @click.option('-f', 'in_file', default='out.txt', help='Output file name')
    def cli():
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(220033, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220034, ())

def test_formatting_with_options_metavar_empty(runner):
    cli = click.Command('cli', options_metavar='', params=[click.Argument(['var'])])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(220035, (result.exit_code, result.output, result.output.splitlines()))
    _tm.obs(220036, ())

def test_help_formatter_write_text():
    text = 'Lorem ipsum dolor sit amet, consectetur adipiscing elit'
    formatter = click.HelpFormatter(width=len('  Lorem ipsum dolor sit amet,'))
    formatter.current_indent = 2
    formatter.write_text(text)
    actual = formatter.getvalue()
    _tm.obs(220037, (actual,))
    _tm.obs(220038, ())

@pytest.mark.parametrize(('body', 'width', 'initial_indent'), [pytest.param('[OPTIONS]', 30, '\x1b[38;2;38;139;210m\x1b[1mUsage:\x1b[0m ', id='styled-initial-indent-does-not-break-body'), pytest.param('\x1b[31malpha\x1b[0m \x1b[31mbeta\x1b[0m \x1b[31mgamma\x1b[0m \x1b[31mdelta\x1b[0m', 15, '', id='styled-body-wraps-on-visible-width'), pytest.param('\x1b[31mabcdefghij\x1b[0m', 5, '', id='styled-long-word-breaks-on-visible-width'), pytest.param('\x1b[38:2:255:0:0malpha\x1b[0m \x1b[38:2:0:255:0mbeta\x1b[0m \x1b[38:2:0:0:255mgamma\x1b[0m \x1b[38:2:9:9:9mdelta\x1b[0m', 15, '', id='colon-truecolor-body-wraps-on-visible-width'), pytest.param('\x1b[<0;1;1malpha beta gamma delta\x1b[<0;1;1m', 15, '', id='mouse-sequence-is-zero-width')])
def test_wrap_text_visible_width(body, width, initial_indent):
    styled = click.formatting.wrap_text(body, width=width, initial_indent=initial_indent)
    plain = click.formatting.wrap_text(strip_ansi(body), width=width, initial_indent=strip_ansi(initial_indent))
    styled_visible = [strip_ansi(line) for line in styled.splitlines()]
    assert styled_visible == plain.splitlines()
    _tm.obs(220039, ())

def test_write_usage_styled_prefix_keeps_options_on_one_line():
    styled_prefix = '\x1b[38;2;38;139;210m\x1b[1mUsage:\x1b[0m '
    formatter = click.HelpFormatter(width=40)
    formatter.write_usage('cli', '[OPTIONS]', prefix=styled_prefix)
    rendered = formatter.getvalue()
    visible = strip_ansi(rendered)
    _tm.obs(220040, (visible,))
    _tm.obs(220041, ())

@pytest.mark.parametrize(('formatter_kwargs', 'current_indent', 'prog', 'args', 'prefix', 'expected'), [pytest.param({}, 0, 'Program', '', None, 'Usage: Program\n', id='empty-args-default-prefix'), pytest.param({}, 0, 'Program', '', 'Run: ', 'Run: Program\n', id='empty-args-custom-prefix'), pytest.param({}, 4, 'Program', '', None, 'Usage: Program\n', id='empty-args-indented'), pytest.param({'width': 20}, 0, 'VeryLongProgramName', '', None, 'Usage: VeryLongProgramName\n', id='empty-args-long-prog'), pytest.param({}, 0, 'Program', '[OPTIONS]', None, 'Usage: Program [OPTIONS]\n', id='with-args-default-prefix')])
def test_help_formatter_write_usage(formatter_kwargs, current_indent, prog, args, prefix, expected):
    f = click.HelpFormatter(**formatter_kwargs)
    f.current_indent = current_indent
    if prefix is None:
        f.write_usage(prog, args)
    else:
        f.write_usage(prog, args, prefix=prefix)
    _tm.obs(220042, (f.getvalue(),))
    _tm.obs(220043, ())

def test_help_formatter_write_usage_without_args_styled_prefix():
    styled_prefix = '\x1b[38;2;38;139;210m\x1b[1mUsage:\x1b[0m '
    f = click.HelpFormatter()
    f.write_usage('cli', prefix=styled_prefix)
    rendered = f.getvalue()
    _tm.obs(220044, (strip_ansi(rendered), rendered))
    _tm.obs(220045, ())

@pytest.mark.parametrize(('command_kwargs', 'expected_usage_line'), [pytest.param({'options_metavar': ''}, 'Usage: cli', id='empty-options-metavar-no-params'), pytest.param({'options_metavar': None}, 'Usage: cli', id='none-options-metavar-no-params')])
def test_command_write_usage_no_args(runner, command_kwargs, expected_usage_line):
    cli = click.Command('cli', **command_kwargs)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(220046, (result.output.splitlines()[0],))
    _tm.obs(220047, ())
