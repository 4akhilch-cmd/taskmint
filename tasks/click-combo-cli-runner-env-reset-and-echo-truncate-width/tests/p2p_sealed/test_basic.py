from __future__ import annotations
import _taskmint_obs as _tm
import enum
import os
import pytest
import click
from click._utils import UNSET

def test_basic_functionality(runner):

    @click.command()
    def cli():
        """Hello World!"""
        click.echo('I EXECUTED')
    result = runner.invoke(cli, ['--help'])
    assert not result.exception
    _tm.obs(120000, (result.exit_code, result.output))
    result = runner.invoke(cli, [])
    assert not result.exception
    _tm.obs(120001, (result.exit_code, result.output))
    _tm.obs(120002, ())

@pytest.mark.parametrize(('help_names', 'params', 'args', 'expected_output'), [(['--help'], [], [], '\n'), (['--help'], [click.Argument(['help'])], ['value'], 'value\n'), (['--help'], [click.Option(['--assist', 'help'])], ['--assist', 'value'], 'value\n'), (['--man'], [click.Option(['--foo', 'man'])], ['--foo', 'value'], 'value\n')], ids=['no-collision', 'argument', 'option', 'custom-flags'])
def test_param_named_help(runner, help_names, params, args, expected_output):
    cli = click.Command('cli', context_settings={'help_option_names': help_names}, params=params, callback=lambda **kwargs: click.echo(next(iter(kwargs.values()), None)))
    ctx = click.Context(cli, help_option_names=help_names)
    help_option = cli.get_help_option(ctx)
    _tm.obs(120003, (help_option, help_option.name))
    result = runner.invoke(cli, args)
    _tm.obs(120004, (result.exit_code, result.output))
    result = runner.invoke(cli, [help_names[0]])
    _tm.obs(120005, (result.exit_code, result.output))
    _tm.obs(120006, ())

def test_param_squatting_help_option_name(runner):

    @click.command()
    @click.argument('_click_default_help')
    def cli(_click_default_help):
        click.echo(_click_default_help)
    with pytest.warns(UserWarning, match='reserved for the automatic help option'):
        result = runner.invoke(cli, ['value'])
    _tm.obs(120007, (result.exit_code, result.output))
    _tm.obs(120008, ())

def test_option_reusing_help_flag(runner):

    @click.command()
    @click.option('--help', default='default value')
    def cli(help):
        click.echo(help)
    _tm.obs(120009, (cli.get_help_option(click.Context(cli)),))
    result = runner.invoke(cli, [])
    _tm.obs(120010, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--help', 'custom'])
    _tm.obs(120011, (result.exit_code, result.output))
    _tm.obs(120012, ())

def test_repr():

    @click.command()
    def command():
        pass

    @click.group()
    def group():
        pass

    @group.command()
    def subcommand():
        pass
    _tm.obs(120013, (repr(command), repr(group), repr(subcommand)))
    _tm.obs(120014, ())

def test_return_values():

    @click.command()
    def cli():
        return 42
    with cli.make_context('foo', []) as ctx:
        rv = cli.invoke(ctx)
        _tm.obs(120015, (rv,))
    _tm.obs(120016, ())

def test_basic_group(runner):

    @click.group()
    def cli():
        """This is the root."""
        click.echo('ROOT EXECUTED')

    @cli.command()
    def subcommand():
        """This is a subcommand."""
        click.echo('SUBCOMMAND EXECUTED')
    result = runner.invoke(cli, ['--help'])
    assert not result.exception
    _tm.obs(120017, (result.exit_code, result.output))
    result = runner.invoke(cli, ['subcommand'])
    assert not result.exception
    _tm.obs(120018, (result.exit_code, result.output))
    _tm.obs(120019, ())

def test_group_commands_dict(runner):

    @click.command()
    def sub():
        click.echo('sub', nl=False)
    cli = click.Group(commands={'other': sub})
    result = runner.invoke(cli, ['other'])
    _tm.obs(120020, (result.exit_code, result.output))
    _tm.obs(120021, ())

def test_group_from_list(runner):

    @click.command()
    def sub():
        click.echo('sub', nl=False)
    cli = click.Group(commands=[sub])
    result = runner.invoke(cli, ['sub'])
    _tm.obs(120022, (result.exit_code, result.output))
    _tm.obs(120023, ())

@pytest.mark.parametrize(('args', 'expect'), [([], 'S:[no value]'), (['--s=42'], 'S:[42]'), (['--s'], "Error: Option '--s' requires an argument."), (['--s='], 'S:[]'), (['--s=☃'], 'S:[☃]')])
def test_string_option(runner, args, expect):

    @click.command()
    @click.option('--s', default='no value')
    def cli(s):
        click.echo(f'S:[{s}]')
    result = runner.invoke(cli, args)
    _tm.obs(120024, (result.exit_code, result.output))
    if expect.startswith('Error:'):
        _tm.obs(120025, (result.exception,))
    else:
        _tm.obs(120026, (result.exception,))
    _tm.obs(120027, ())

@pytest.mark.parametrize(('args', 'expect'), [([], 'I:[84]'), (['--i=23'], 'I:[46]'), (['--i=x'], "Error: Invalid value for '--i': 'x' is not a valid integer.")])
def test_int_option(runner, args, expect):

    @click.command()
    @click.option('--i', default=42)
    def cli(i):
        click.echo(f'I:[{i * 2}]')
    result = runner.invoke(cli, args)
    _tm.obs(120028, (result.exit_code, result.output))
    if expect.startswith('Error:'):
        _tm.obs(120029, (result.exception,))
    else:
        _tm.obs(120030, (result.exception,))
    _tm.obs(120031, ())

@pytest.mark.parametrize(('args', 'expect'), [([], 'U:[ba122011-349f-423b-873b-9d6a79c688ab]'), (['--u=821592c1-c50e-4971-9cd6-e89dc6832f86'], 'U:[821592c1-c50e-4971-9cd6-e89dc6832f86]'), (['--u=x'], "Error: Invalid value for '--u': 'x' is not a valid UUID.")])
def test_uuid_option(runner, args, expect):

    @click.command()
    @click.option('--u', default='ba122011-349f-423b-873b-9d6a79c688ab', type=click.UUID)
    def cli(u):
        click.echo(f'U:[{u}]')
    result = runner.invoke(cli, args)
    _tm.obs(120032, (result.exit_code, result.output))
    if expect.startswith('Error:'):
        _tm.obs(120033, (result.exception,))
    else:
        _tm.obs(120034, (result.exception,))
    _tm.obs(120035, ())

@pytest.mark.parametrize(('args', 'expect'), [([], 'F:[42.0]'), ('--f=23.5', 'F:[23.5]'), ('--f=x', "Error: Invalid value for '--f': 'x' is not a valid float.")])
def test_float_option(runner, args, expect):

    @click.command()
    @click.option('--f', default=42.0)
    def cli(f):
        click.echo(f'F:[{f}]')
    result = runner.invoke(cli, args)
    _tm.obs(120036, (result.exit_code, result.output))
    if expect.startswith('Error:'):
        _tm.obs(120037, (result.exception,))
    else:
        _tm.obs(120038, (result.exception,))
    _tm.obs(120039, ())

@pytest.mark.parametrize(('args', 'default', 'expect'), [(['--on'], True, True), (['--on'], False, True), (['--on'], None, True), (['--on'], UNSET, True), (['--off'], True, False), (['--off'], False, False), (['--off'], None, False), (['--off'], UNSET, False), ([], True, True), ([], False, False), ([], None, None), ([], UNSET, False)])
def test_boolean_switch(runner, args, default, expect):

    @click.command()
    @click.option('--on/--off', default=default)
    def cli(on):
        return on
    result = runner.invoke(cli, args, standalone_mode=False)
    _tm.obs(120040, (result.return_value,))
    _tm.obs(120041, ())

@pytest.mark.parametrize(('default', 'args', 'expect'), ((True, ['--f'], True), (True, [], True), (False, ['--f'], True), (False, [], False), (None, ['--f'], True), (None, [], None)))
def test_boolean_flag(runner, default, args, expect):

    @click.command()
    @click.option('--f', is_flag=True, default=default)
    def cli(f):
        return f
    result = runner.invoke(cli, args, standalone_mode=False)
    _tm.obs(120042, (result.return_value,))
    _tm.obs(120043, ())

@pytest.mark.parametrize(('value', 'expect'), [*((x, 'True') for x in ('1', 'true', 't', 'yes', 'y', 'on')), *((x, 'False') for x in ('0', 'false', 'f', 'no', 'n', 'off'))])
def test_boolean_conversion(runner, value, expect):

    @click.command()
    @click.option('--flag', type=bool)
    def cli(flag):
        click.echo(flag, nl=False)
    result = runner.invoke(cli, ['--flag', value])
    _tm.obs(120044, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--flag', value.title()])
    _tm.obs(120045, (result.exit_code, result.output))
    _tm.obs(120046, ())

@pytest.mark.parametrize(('default', 'args', 'expected'), ((True, ['--upper'], 'upper'), (True, ['--lower'], 'lower'), (False, ['--upper'], 'upper'), (False, ['--lower'], 'lower'), (None, ['--upper'], 'upper'), (None, ['--lower'], 'lower'), (UNSET, ['--upper'], 'upper'), (UNSET, ['--lower'], 'lower'), (True, ['--upper', '--lower'], 'lower'), (True, ['--lower', '--upper'], 'upper'), ('upper', [], 'upper'), ('lower', [], 'lower'), ('uPPer', [], 'uPPer'), ('lOwEr', [], 'lOwEr'), (' ᕕ( ᐛ )ᕗ ', [], ' ᕕ( ᐛ )ᕗ '), (None, [], None), (UNSET, [], None), (True, [], 'upper'), (False, [], 'False'), (42, [], '42'), (12.3, [], '12.3')))
def test_flag_value_dual_options(runner, default, args, expected):

    @click.command()
    @click.option('--upper', 'case', flag_value='upper', default=default)
    @click.option('--lower', 'case', flag_value='lower')
    def cli(case):
        click.echo(repr(case), nl=False)
    result = runner.invoke(cli, args)
    assert result.output == repr(expected)
    _tm.obs(120047, ())

def test_file_option(runner, tmp_path):

    @click.command()
    @click.option('--file', type=click.File('w'))
    def input(file):
        file.write('Hello World!\n')

    @click.command()
    @click.option('--file', type=click.File('r'))
    def output(file):
        click.echo(file.read())
    example = tmp_path / 'example.txt'
    result_in = runner.invoke(input, [f'--file={example}'])
    result_out = runner.invoke(output, [f'--file={example}'])
    assert not result_in.exception
    _tm.obs(120048, (result_in.exit_code, result_in.output))
    assert not result_out.exception
    _tm.obs(120049, (result_out.output,))
    _tm.obs(120050, ())

def test_file_lazy_mode(runner, tmp_path):
    do_io = False

    @click.command()
    @click.option('--file', type=click.File('w'))
    def input(file):
        if do_io:
            file.write('Hello World!\n')

    @click.command()
    @click.option('--file', type=click.File('r'))
    def output(file):
        pass
    example = tmp_path / 'example.txt'
    example.mkdir()
    do_io = True
    result_in = runner.invoke(input, [f'--file={example}'])
    _tm.obs(120051, (result_in.exit_code, result_in.output))
    do_io = False
    result_in = runner.invoke(input, [f'--file={example}'])
    _tm.obs(120052, (result_in.exit_code, result_in.output))
    result_out = runner.invoke(output, [f'--file={example}'])
    assert result_out.exception

    @click.command()
    @click.option('--file', type=click.File('w', lazy=False))
    def input_non_lazy(file):
        file.write('Hello World!\n')
    non_lazy = tmp_path / 'non_lazy.txt'
    non_lazy.mkdir()
    result_in = runner.invoke(input_non_lazy, [f'--file={non_lazy}'])
    assert result_in.exit_code == 2
    assert f"Invalid value for '--file': '{non_lazy}'" in result_in.output
    _tm.obs(120053, ())

def test_path_option(runner, tmp_path):

    @click.command()
    @click.option('-O', type=click.Path(file_okay=False, exists=True, writable=True))
    def write_to_dir(o):
        with open(os.path.join(o, 'foo.txt'), 'wb') as f:
            f.write(b'meh\n')
    test_dir = tmp_path / 'test'
    test_dir.mkdir()
    result = runner.invoke(write_to_dir, ['-O', str(test_dir)])
    assert not result.exception
    with open(test_dir / 'foo.txt', 'rb') as f:
        _tm.obs(120054, (f.read(),))
    result = runner.invoke(write_to_dir, ['-O', str(test_dir / 'foo.txt')])
    _tm.obs(120055, (result.exit_code, result.output))

    @click.command()
    @click.option('-f', type=click.Path(exists=True))
    def showtype(f):
        click.echo(f'is_file={os.path.isfile(f)}')
        click.echo(f'is_dir={os.path.isdir(f)}')
    result = runner.invoke(showtype, ['-f', str(tmp_path / 'xxx')])
    _tm.obs(120056, (result.exit_code, result.output))
    result = runner.invoke(showtype, ['-f', str(tmp_path)])
    _tm.obs(120057, (result.exit_code, result.output))

    @click.command()
    @click.option('-f', type=click.Path())
    def exists(f):
        click.echo(f'exists={os.path.exists(f)}')
    result = runner.invoke(exists, ['-f', str(tmp_path / 'xxx')])
    _tm.obs(120058, (result.exit_code, result.output))
    result = runner.invoke(exists, ['-f', str(tmp_path)])
    _tm.obs(120059, (result.exit_code, result.output))
    _tm.obs(120060, ())

def test_choice_option(runner):

    @click.command()
    @click.option('--method', type=click.Choice(['foo', 'bar', 'baz']))
    def cli(method):
        click.echo(method)
    result = runner.invoke(cli, ['--method=foo'])
    assert not result.exception
    _tm.obs(120061, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--method=meh'])
    _tm.obs(120062, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120063, (result.exit_code, result.output))
    _tm.obs(120064, ())

def test_choice_argument(runner):

    @click.command()
    @click.argument('method', type=click.Choice(['foo', 'bar', 'baz']))
    def cli(method):
        click.echo(method)
    result = runner.invoke(cli, ['foo'])
    assert not result.exception
    _tm.obs(120065, (result.exit_code, result.output))
    result = runner.invoke(cli, ['meh'])
    _tm.obs(120066, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120067, (result.exit_code, result.output))
    _tm.obs(120068, ())

def test_choice_argument_enum(runner):

    class MyEnum(str, enum.Enum):
        FOO = 'foo-value'
        BAR = 'bar-value'
        BAZ = 'baz-value'

    @click.command()
    @click.argument('method', type=click.Choice(MyEnum, case_sensitive=False))
    def cli(method: MyEnum):
        assert isinstance(method, MyEnum)
        click.echo(method)
    result = runner.invoke(cli, ['foo'])
    _tm.obs(120069, (result.exit_code, result.output))
    assert not result.exception
    result = runner.invoke(cli, ['meh'])
    _tm.obs(120070, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120071, (result.exit_code, result.output))
    _tm.obs(120072, ())

def test_choice_argument_custom_type(runner):

    class MyClass:

        def __init__(self, value: str) -> None:
            self.value = value

        def __str__(self) -> str:
            return self.value

    @click.command()
    @click.argument('method', type=click.Choice([MyClass('foo'), MyClass('bar'), MyClass('baz')]))
    def cli(method: MyClass):
        assert isinstance(method, MyClass)
        click.echo(method)
    result = runner.invoke(cli, ['foo'])
    assert not result.exception
    _tm.obs(120073, (result.exit_code, result.output))
    result = runner.invoke(cli, ['meh'])
    _tm.obs(120074, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120075, (result.exit_code, result.output))
    _tm.obs(120076, ())

def test_choice_argument_none(runner):

    @click.command()
    @click.argument('method', type=click.Choice(['not-none', None], case_sensitive=False))
    def cli(method: str | None):
        _tm.obs(120077, (isinstance(method, str), method))
        click.echo(repr(method), nl=False)
    result = runner.invoke(cli, ['not-none'])
    assert not result.exception
    _tm.obs(120078, (result.exit_code, result.output))
    result = runner.invoke(cli, ['none'])
    assert not result.exception
    _tm.obs(120079, (result.exit_code, result.output))
    result = runner.invoke(cli, [])
    assert result.exception
    _tm.obs(120080, (result.stderr,))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120081, (result.exit_code, result.output))
    _tm.obs(120082, ())

def test_choice_argument_optional_metavar(runner):

    @click.command()
    @click.argument('method', type=click.Choice(['foo', 'bar', 'baz']), nargs=-1)
    def cli_variadic(method):
        pass

    @click.command()
    @click.argument('method', type=click.Choice(['foo', 'bar', 'baz']), required=False)
    def cli_optional(method):
        pass
    variadic = runner.invoke(cli_variadic, ['--help']).output
    _tm.obs(120083, (variadic,))
    optional = runner.invoke(cli_optional, ['--help']).output
    _tm.obs(120084, (optional,))
    _tm.obs(120085, ())

def test_datetime_argument_optional_metavar(runner):

    @click.command()
    @click.argument('when', type=click.DateTime(formats=['%Y-%m-%d']), required=False)
    def cli(when):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120086, (result.exit_code, result.output))
    _tm.obs(120087, ())

def test_datetime_option_default(runner):

    @click.command()
    @click.option('--start_date', type=click.DateTime())
    def cli(start_date):
        click.echo(start_date.strftime('%Y-%m-%dT%H:%M:%S'))
    result = runner.invoke(cli, ['--start_date=2015-09-29'])
    assert not result.exception
    _tm.obs(120088, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--start_date=2015-09-29T09:11:22'])
    assert not result.exception
    _tm.obs(120089, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--start_date=2015-09'])
    _tm.obs(120090, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120091, (result.exit_code, result.output))
    _tm.obs(120092, ())

def test_datetime_option_custom(runner):

    @click.command()
    @click.option('--start_date', type=click.DateTime(formats=['%A %B %d, %Y']))
    def cli(start_date):
        click.echo(start_date.strftime('%Y-%m-%dT%H:%M:%S'))
    result = runner.invoke(cli, ['--start_date=Wednesday June 05, 2010'])
    assert not result.exception
    _tm.obs(120093, (result.exit_code, result.output))
    _tm.obs(120094, ())

def test_required_option(runner):

    @click.command()
    @click.option('--foo', required=True)
    def cli(foo):
        click.echo(foo)
    result = runner.invoke(cli, [])
    _tm.obs(120095, (result.exit_code, result.output))
    _tm.obs(120096, ())

def test_evaluation_order(runner):
    called = []

    def memo(ctx, param, value):
        called.append(value)
        return value

    @click.command()
    @click.option('--missing', default='missing', is_eager=False, callback=memo)
    @click.option('--eager-flag1', flag_value='eager1', is_eager=True, callback=memo)
    @click.option('--eager-flag2', flag_value='eager2', is_eager=True, callback=memo)
    @click.option('--eager-flag3', flag_value='eager3', is_eager=True, callback=memo)
    @click.option('--normal-flag1', flag_value='normal1', is_eager=False, callback=memo)
    @click.option('--normal-flag2', flag_value='normal2', is_eager=False, callback=memo)
    @click.option('--normal-flag3', flag_value='normal3', is_eager=False, callback=memo)
    def cli(**x):
        pass
    result = runner.invoke(cli, ['--eager-flag2', '--eager-flag1', '--normal-flag2', '--eager-flag3', '--normal-flag3', '--normal-flag3', '--normal-flag1', '--normal-flag1'])
    assert not result.exception
    _tm.obs(120097, (called,))
    _tm.obs(120098, ())

def test_hidden_option(runner):

    @click.command()
    @click.option('--nope', hidden=True)
    def cli(nope):
        click.echo(nope)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120099, (result.exit_code, result.output))
    _tm.obs(120100, ())

def test_hidden_command(runner):

    @click.group()
    def cli():
        pass

    @cli.command(hidden=True)
    def nope():
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120101, (result.exit_code, result.output))
    _tm.obs(120102, ())

def test_hidden_group(runner):

    @click.group()
    def cli():
        pass

    @cli.group(hidden=True)
    def subgroup():
        pass

    @subgroup.command()
    def nope():
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120103, (result.exit_code, result.output))
    _tm.obs(120104, ())

def test_summary_line(runner):

    @click.group()
    def cli():
        pass

    @cli.command()
    def cmd():
        """
        Summary line without period

        Here is a sentence. And here too.
        """
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120105, (result.exit_code, result.output))
    _tm.obs(120106, ())

def test_help_invalid_default(runner):
    cli = click.Command('cli', params=[click.Option(['-a'], type=click.Path(exists=True), default='not found', show_default=True)])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(120107, (result.exit_code, result.output))
    _tm.obs(120108, ())

def test_version_option_resolves_import_name_to_distribution(runner, monkeypatch):
    import importlib.metadata

    def fake_version(name):
        if name == 'pillow':
            return '10.4.0'
        raise importlib.metadata.PackageNotFoundError(name)
    monkeypatch.setattr(importlib.metadata, 'version', fake_version)
    monkeypatch.setattr(importlib.metadata, 'packages_distributions', lambda: {'PIL': ['pillow']})

    @click.command()
    @click.version_option(package_name='PIL')
    def cli():
        pass
    result = runner.invoke(cli, ['--version'], prog_name='imageapp')
    _tm.obs(120109, (result.exit_code, result.output))
    _tm.obs(120110, ())

def test_version_option_ambiguous_import_name_errors(runner, monkeypatch):
    import importlib.metadata

    def fake_version(name):
        raise importlib.metadata.PackageNotFoundError(name)
    monkeypatch.setattr(importlib.metadata, 'version', fake_version)
    monkeypatch.setattr(importlib.metadata, 'packages_distributions', lambda: {'plug': ['foo-plug', 'bar-plug']})

    @click.command()
    @click.version_option(package_name='plug')
    def cli():
        pass
    result = runner.invoke(cli, ['--version'])
    _tm.obs(120111, (result.exit_code, result.output))
    msg = str(result.exception)
    _tm.obs(120112, (msg,))
    _tm.obs(120113, ())

def test_version_option_unknown_package_errors(runner, monkeypatch):
    import importlib.metadata

    def fake_version(name):
        raise importlib.metadata.PackageNotFoundError(name)
    monkeypatch.setattr(importlib.metadata, 'version', fake_version)
    monkeypatch.setattr(importlib.metadata, 'packages_distributions', lambda: {})

    @click.command()
    @click.version_option(package_name='nonexistent')
    def cli():
        pass
    result = runner.invoke(cli, ['--version'])
    _tm.obs(120114, (str(result.exception), result.exit_code, result.output))
    _tm.obs(120115, ())

@pytest.mark.parametrize('args', [['--version'], ['-V']])
def test_custom_version_option(runner, args):

    @click.command()
    @click.custom_version_option(lambda ctx: 'custom 9.9.9', '-V', '--version')
    def cli():
        pass
    result = runner.invoke(cli, args)
    _tm.obs(120116, (result.exit_code, result.output))
    _tm.obs(120117, ())

def test_custom_version_option_receives_context(runner):

    @click.command()
    @click.custom_version_option(lambda ctx: f'{ctx.info_name} 1.0')
    def cli():
        pass
    result = runner.invoke(cli, ['--version'], prog_name='mytool')
    _tm.obs(120118, (result.exit_code, result.output))
    _tm.obs(120119, ())

@pytest.mark.parametrize(('nargs', 'multiple', 'default', 'expect'), [(2, False, None, None), (2, False, (None, None), (None, None)), (None, True, None, ()), (None, True, (None, None), (None, None)), (2, True, None, ()), (2, True, [(None, None)], ((None, None),)), (-1, None, None, ())])
def test_cast_multi_default(runner, nargs, multiple, default, expect):
    if nargs == -1:
        param = click.Argument(['a'], nargs=nargs, default=default)
    else:
        param = click.Option(['-a'], nargs=nargs, multiple=multiple, default=default)
    cli = click.Command('cli', params=[param], callback=lambda a: a)
    result = runner.invoke(cli, standalone_mode=False)
    _tm.obs(120120, (result.exception, result.return_value))
    _tm.obs(120121, ())
