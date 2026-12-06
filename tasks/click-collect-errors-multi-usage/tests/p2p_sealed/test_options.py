import _taskmint_obs as _tm
import enum
import os
import re
import sys
import tempfile
from contextlib import nullcontext
from typing import Literal
if sys.version_info < (3, 11):
    enum.StrEnum = enum.Enum
import pytest
import click
from click import Option
from click import UNPROCESSED
from click._utils import UNSET
from click.testing import CliRunner

def test_prefixes(runner):

    @click.command()
    @click.option('++foo', is_flag=True, help='das foo')
    @click.option('--bar', is_flag=True, help='das bar')
    def cli(foo, bar):
        click.echo(f'foo={foo} bar={bar}')
    result = runner.invoke(cli, ['++foo', '--bar'])
    assert not result.exception
    _tm.obs(260000, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(260001, (re.search('\\+\\+foo\\s+das foo', result.output), re.search('--bar\\s+das bar', result.output)))
    _tm.obs(260002, ())

def test_invalid_option(runner):
    with _tm.raises(260003) as exc_info:
        click.Option(['foo'])
    message = str(exc_info.value)
    _tm.obs(260004, (message,))
    _tm.obs(260005, ())

@pytest.mark.parametrize('deprecated', [True, 'USE B INSTEAD'])
def test_deprecated_usage(runner, deprecated):

    @click.command()
    @click.option('--foo', default='bar', deprecated=deprecated)
    def cmd(foo):
        click.echo(foo)
    result = runner.invoke(cmd, ['--help'])
    _tm.obs(260006, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    if isinstance(deprecated, str):
        _tm.obs(260007, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260008, ())

@pytest.mark.parametrize(('deprecated', 'expected'), [(True, '(DEPRECATED)'), ('USE B INSTEAD', '(DEPRECATED: USE B INSTEAD)')])
@pytest.mark.parametrize('help_text', ['', None])
def test_deprecated_empty_help_no_leading_space(help_text, deprecated, expected):
    opt = click.Option(['--foo'], help=help_text, deprecated=deprecated)
    ctx = click.Context(click.Command('cli'))
    _tm.obs(260009, (opt.get_help_record(ctx)[1],))
    _tm.obs(260010, ())

@pytest.mark.parametrize(('param_decls', 'kwargs', 'expected'), [(['-v', '--verbose'], {'is_flag': True}, '-v, --verbose'), (['--config'], {}, '--config TEXT'), (['--color/--no-color'], {}, '--color / --no-color'), (['/debug;/no-debug'], {}, '/debug; /no-debug')])
@pytest.mark.parametrize('hidden', [False, True])
def test_help_spec(param_decls, kwargs, hidden, expected):
    opt = click.Option(param_decls, hidden=hidden, **kwargs)
    ctx = click.Context(click.Command('cli'))
    _tm.obs(260011, (opt.get_help_spec(ctx),))
    if hidden:
        _tm.obs(260012, (opt.get_help_record(ctx),))
    else:
        _tm.obs(260013, (opt.get_help_record(ctx)[0],))
    _tm.obs(260014, ())

@pytest.mark.parametrize('deprecated', [True, 'USE B INSTEAD'])
def test_deprecated_warning(runner, deprecated):

    @click.command()
    @click.option('--my-option', required=False, deprecated=deprecated, default='default option')
    def cli(my_option: str):
        click.echo(f'{my_option}')
    result = runner.invoke(cli, [])
    _tm.obs(260015, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['--my-option', 'hello'])
    _tm.obs(260016, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    if isinstance(deprecated, str):
        _tm.obs(260017, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260018, ())

def test_deprecated_required(runner):
    with _tm.raises(260019):
        click.Option(['--a'], required=True, deprecated=True)
    _tm.obs(260020, ())

def test_deprecated_prompt(runner):
    with _tm.raises(260021):
        click.Option(['--a'], prompt=True, deprecated=True)
    _tm.obs(260022, ())

def test_invalid_nargs(runner):
    with _tm.raises(260023):

        @click.command()
        @click.option('--foo', nargs=-1)
        def cli(foo):
            pass
    _tm.obs(260024, ())

def test_nargs_tup_composite_mult(runner):

    @click.command()
    @click.option('--item', type=(str, int), multiple=True)
    def copy(item):
        for name, id in item:
            click.echo(f'name={name} id={id:d}')
    result = runner.invoke(copy, ['--item', 'peter', '1', '--item', 'max', '2'])
    assert not result.exception
    _tm.obs(260025, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260026, ())

def test_counting(runner):

    @click.command()
    @click.option('-v', count=True, help='Verbosity', type=click.IntRange(0, 3))
    def cli(v):
        click.echo(f'verbosity={v:d}')
    result = runner.invoke(cli, ['-vvv'])
    assert not result.exception
    _tm.obs(260027, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['-vvvv'])
    assert result.exception
    _tm.obs(260028, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, [])
    assert not result.exception
    _tm.obs(260029, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(260030, (re.search('-v\\s+Verbosity', result.output),))
    _tm.obs(260031, ())

@pytest.mark.parametrize('unknown_flag', ['--foo', '-f'])
def test_unknown_options(runner, unknown_flag):

    @click.command()
    def cli():
        pass
    result = runner.invoke(cli, [unknown_flag])
    assert result.exception
    _tm.obs(260032, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260033, ())

@pytest.mark.parametrize(('value', 'expect'), [('--cat', "Did you mean '--count'?"), ('--bounds', "(Did you mean one of: '--bound', '--count'?)"), ('--bount', "(Did you mean one of: '--bound', '--count'?)")])
def test_suggest_possible_options(runner, value, expect):
    cli = click.Command('cli', params=[click.Option(['--bound']), click.Option(['--count'])])
    result = runner.invoke(cli, [value])
    _tm.obs(260034, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260035, ())

def test_multiple_required(runner):

    @click.command()
    @click.option('-m', '--message', multiple=True, required=True)
    def cli(message):
        click.echo('\n'.join(message))
    result = runner.invoke(cli, ['-m', 'foo', '-mbar'])
    assert not result.exception
    _tm.obs(260036, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, [])
    assert result.exception
    _tm.obs(260037, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260038, ())

@pytest.mark.parametrize(('multiple', 'nargs', 'default', 'expected'), [(True, 1, [], ()), (True, 1, (), ()), (True, 1, tuple(), ()), (True, 1, set(), ()), (True, 1, frozenset(), ()), (True, 1, {}, ()), (True, 1, None, ()), (True, 1, UNSET, ()), (True, 1, [1], (1,)), (True, 1, [1, 2], (1, 2)), (True, 1, [1, 2, 3], (1, 2, 3)), (True, 1, [1.1, 2.2], (1.1, 2.2)), (True, 1, ['1', '2'], ('1', '2')), (True, 1, [None, None], (None, None)), (True, 1, {1, 2}, ('1', '2')), (True, 1, frozenset([1, 2]), ('1', '2')), (True, 1, {1: 'a', 2: 'b'}, ('1', '2')), (True, 2, [], ()), (True, 2, (), ()), (True, 2, tuple(), ()), (True, 2, set(), ()), (True, 2, frozenset(), ()), (True, 2, {}, ()), (True, 2, None, ()), (True, 2, UNSET, ()), (True, 2, [[1, 2]], ((1, 2),)), (True, 2, [[1, 2], [3, 4]], ((1, 2), (3, 4))), (True, 2, [[1, 2], [3, 4], [5, 6]], ((1, 2), (3, 4), (5, 6))), (True, 2, [[1.1, 2.2], [3.3, 4.4]], ((1.1, 2.2), (3.3, 4.4))), (True, 2, [['1', '2'], ['3', '4']], (('1', '2'), ('3', '4'))), (True, 2, [[None, None], [None, None]], ((None, None), (None, None))), (True, 2, [[1, 2.2], ['3', None]], ((1, 2.2), (3, None))), (True, 2, [[1, 2.2], None], ((1, 2.2), None)), (False, 2, [1, 2], (1, 2))])
def test_good_defaults_for_multiple(runner, multiple, nargs, default, expected):

    @click.command()
    @click.option('-a', multiple=multiple, nargs=nargs, default=default)
    def cmd(a):
        click.echo(repr(a), nl=False)
    result = runner.invoke(cmd)
    assert result.output == repr(expected)
    _tm.obs(260039, ())

@pytest.mark.parametrize(('multiple', 'nargs', 'default', 'exception', 'message'), [(True, 1, 'Yo', None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 1, '', None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 1, True, None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 1, False, None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 1, 12, None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 1, 7.9, None, "Error: Invalid value for '-a': Value must be an iterable."), (False, 2, 42, None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 2, ['test string which is not a list in the list'], None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 2, (1,), None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 2, (1, 2, 3), None, "Error: Invalid value for '-a': Value must be an iterable."), (True, 2, [tuple()], ValueError, "'nargs' must be 0 \\(or None\\) for type <click\\.types\\.Tuple object at 0x[0-9A-Fa-f]+>, but it was 2\\."), (True, 2, [(1,)], ValueError, "'nargs' must be 1 \\(or None\\) for type <click\\.types\\.Tuple object at 0x[0-9A-Fa-f]+>, but it was 2\\."), (True, 2, [(1, 2, 3)], ValueError, "'nargs' must be 3 \\(or None\\) for type <click\\.types\\.Tuple object at 0x[0-9A-Fa-f]+>, but it was 2\\."), (True, 2, [[1, 2.2], []], None, "Error: Invalid value for '-a': 2 values are required, but 0 were given."), (False, 2, [1], None, "Error: Invalid value for '-a': Takes 2 values but 1 was given."), (True, 2, [[1]], ValueError, "'nargs' must be 1 \\(or None\\) for type <click\\.types\\.Tuple object at 0x[0-9A-Fa-f]+>, but it was 2\\.")])
def test_bad_defaults_for_multiple(runner, multiple, nargs, default, exception, message):
    if exception:
        assert issubclass(exception, Exception)
    else:
        assert exception is None
    with pytest.raises(exception, match=re.compile(message)) if exception else nullcontext():

        @click.command()
        @click.option('-a', multiple=multiple, nargs=nargs, default=default)
        def cmd(a):
            click.echo(repr(a))
        result = runner.invoke(cmd)
        _tm.obs(260040, (result.stderr,))
    _tm.obs(260041, ())

@pytest.mark.parametrize('env_key', ['MYPATH', 'AUTO_MYPATH'])
def test_empty_envvar(runner, env_key):

    @click.command()
    @click.option('--mypath', type=click.Path(exists=True), envvar='MYPATH')
    def cli(mypath):
        click.echo(f'mypath: {mypath}')
    result = runner.invoke(cli, env={env_key: ''}, auto_envvar_prefix='AUTO')
    _tm.obs(260042, (result.exception, result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260043, ())

def test_multiple_envvar(runner):

    @click.command()
    @click.option('--arg', multiple=True)
    def cmd(arg):
        click.echo('|'.join(arg))
    result = runner.invoke(cmd, [], auto_envvar_prefix='TEST', env={'TEST_ARG': 'foo bar baz'})
    assert not result.exception
    _tm.obs(260044, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260045, ())

def test_envvar_container_type(runner):

    @click.command()
    @click.option('--x', envvar='X', type=frozenset)
    def cli(x):
        assert isinstance(x, frozenset)
        click.echo(''.join(sorted(x)))
    result = runner.invoke(cli, [], env={'X': 'git'})
    assert not result.exception
    _tm.obs(260046, (result.exit_code, result.output, result.output.splitlines(), result.stdout))

    @click.command()
    @click.option('--arg', multiple=True, envvar='X')
    def cmd(arg):
        click.echo('|'.join(arg))
    result = runner.invoke(cmd, [], env={'X': 'foo bar baz'})
    assert not result.exception
    _tm.obs(260047, (result.exit_code, result.output, result.output.splitlines(), result.stdout))

    @click.command()
    @click.option('--arg', multiple=True, type=click.Path())
    def cmd(arg):
        click.echo('|'.join(arg))
    result = runner.invoke(cmd, [], auto_envvar_prefix='TEST', env={'TEST_ARG': f'foo{os.path.pathsep}bar'})
    assert not result.exception
    _tm.obs(260048, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260049, ())

@pytest.mark.parametrize(('envvar_name', 'envvar_value', 'expected'), (('SHOUT', 'true', True), ('SHOUT', 'false', False), ('SHOUT', 'True', True), ('SHOUT', 'False', False), ('SHOUT', 'TRUE', True), ('SHOUT', 'FALSE', False), ('SHOUT', 'TruE', True), ('SHOUT', 'truE', True), ('SHOUT', 'FaLsE', False), ('SHOUT', 'falsE', False), ('SHOUT', 'true    ', True), ('SHOUT', '  true  ', True), ('SHOUT', '    true', True), ('SHOUT', 'false   ', False), ('SHOUT', '  false ', False), ('SHOUT', '   false', False), ('SHOUT', '1', True), ('SHOUT', '0', False), ('SHOUT', 't', True), ('SHOUT', 'T', True), ('SHOUT', '  T  ', True), ('SHOUT', 'f', False), ('SHOUT', 'y', True), ('SHOUT', 'n', False), ('SHOUT', 'yes', True), ('SHOUT', 'no', False), ('SHOUT', 'on', True), ('SHOUT', 'off', False), ('SHOUT', None, False), ('SHOUT', '', False), ('SHOUT', ' ', False), ('SHOUT', '       ', False), ('SHOUT    ', 'True', False), ('SHOUT    ', 'False', False), ('  SHOUT  ', 'True', False), ('  SHOUT  ', 'False', False), ('    SHOUT', 'True', False), ('    SHOUT', 'False', False), ('SH    OUT', 'True', False), ('SH    OUT', 'False', False), ('RANDOM', 'True', False), ('NO_SHOUT', 'True', False), ('NO_SHOUT', 'False', False), ('NOSHOUT', 'True', False), ('NOSHOUT', 'False', False)))
def test_boolean_flag_envvar(runner, envvar_name, envvar_value, expected):
    assert isinstance(envvar_name, str)
    _tm.obs(260050, (isinstance(envvar_value, str),))

    @click.command()
    @click.option('--shout/--no-shout', envvar='SHOUT')
    def cli(shout):
        click.echo(repr(shout), nl=False)
    result = runner.invoke(cli, [], env={envvar_name: envvar_value})
    _tm.obs(260051, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260052, ())

@pytest.mark.parametrize('value', ('tr ue', 'fa lse', '10', '01', '00', '11', '0.0', '1.1', 'randomstring', 'None', "'None'", 'A B', ' 1 2 ', '9.3', 'a;n', 'x:y', 'i/o'))
def test_boolean_envvar_bad_values(runner, value):

    @click.command()
    @click.option('--shout/--no-shout', envvar='SHOUT')
    def cli(shout):
        click.echo(shout)
    result = runner.invoke(cli, [], env={'SHOUT': value})
    _tm.obs(260053, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260054, ())

def test_multiple_default_help(runner):

    @click.command()
    @click.option('--arg1', multiple=True, default=('foo', 'bar'), show_default=True)
    @click.option('--arg2', multiple=True, default=(1, 2), type=int, show_default=True)
    def cmd(arg, arg2):
        pass
    result = runner.invoke(cmd, ['--help'])
    assert not result.exception
    _tm.obs(260055, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260056, ())

def test_show_default_default_map(runner):

    @click.command()
    @click.option('--arg', default='a', show_default=True)
    def cmd(arg):
        click.echo(arg)
    result = runner.invoke(cmd, ['--help'], default_map={'arg': 'b'})
    assert not result.exception
    _tm.obs(260057, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260058, ())

def test_show_default_container_defaults(runner):

    @click.command()
    @click.option('--a', default=frozenset(['git']), type=frozenset, show_default=True)
    @click.option('--b', default={'a': 1}, type=dict, show_default=True)
    @click.option('--c', default={'git'}, type=set, show_default=True)
    def cli(a, b, c):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(260059, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260060, ())

def test_multiple_default_type():
    opt = click.Option(['-a'], multiple=True, default=(1, 2))
    _tm.obs(260061, (opt.nargs,))
    assert opt.multiple
    assert opt.type is click.INT
    ctx = click.Context(click.Command('test'))
    _tm.obs(260062, (opt.get_default(ctx),))
    _tm.obs(260063, ())

def test_multiple_default_composite_type():
    opt = click.Option(['-a'], multiple=True, default=[(1, 'a')])
    _tm.obs(260064, (opt.nargs,))
    assert opt.multiple
    assert isinstance(opt.type, click.Tuple)
    assert opt.type.types == [click.INT, click.STRING]
    ctx = click.Context(click.Command('test'))
    _tm.obs(260065, (opt.type_cast_value(ctx, opt.get_default(ctx)),))
    _tm.obs(260066, ())

@pytest.mark.parametrize('default', [set(), {1, 2}, frozenset(), frozenset(['git']), {}, {'a': 1}])
def test_type_from_default_container(default):
    opt = click.Option(['-a'], default=default)
    assert opt.type is click.STRING
    _tm.obs(260067, ())

def test_parse_multiple_default_composite_type(runner):

    @click.command()
    @click.option('-a', multiple=True, default=('a', 'b'))
    @click.option('-b', multiple=True, default=[(1, 'a')])
    def cmd(a, b):
        click.echo(a)
        click.echo(b)
    result = runner.invoke(cmd)
    _tm.obs(260068, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260069, ())

def test_dynamic_default_help_unset(runner):

    @click.command()
    @click.option('--username', prompt=True, default=lambda: os.environ.get('USER', ''), show_default=True)
    def cmd(username):
        print('Hello,', username)
    result = runner.invoke(cmd, ['--help'])
    _tm.obs(260070, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260071, ())

def test_dynamic_default_help_text(runner):

    @click.command()
    @click.option('--username', prompt=True, default=lambda: os.environ.get('USER', ''), show_default='current user')
    def cmd(username):
        print('Hello,', username)
    result = runner.invoke(cmd, ['--help'])
    _tm.obs(260072, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260073, ())

def test_dynamic_default_help_special_method(runner):

    class Value:

        def __call__(self):
            return 42

        def __str__(self):
            return 'special value'
    opt = click.Option(['-a'], default=Value(), show_default=True)
    ctx = click.Context(click.Command('cli'))
    _tm.obs(260074, (opt.get_help_extra(ctx), opt.get_help_record(ctx)[1]))
    _tm.obs(260075, ())

@pytest.mark.parametrize(('type', 'expect'), [(click.IntRange(1, 32), '1<=x<=32'), (click.IntRange(1, 32, min_open=True, max_open=True), '1<x<32'), (click.IntRange(1), 'x>=1'), (click.IntRange(max=32), 'x<=32')])
def test_intrange_default_help_text(type, expect):
    option = click.Option(['--num'], type=type, show_default=True, default=2)
    context = click.Context(click.Command('test'))
    _tm.obs(260076, (option.get_help_extra(context),))
    result = option.get_help_record(context)[1]
    _tm.obs(260077, (result,))
    _tm.obs(260078, ())

def test_count_default_type_help():
    option = click.Option(['--count'], count=True, help='some words')
    context = click.Context(click.Command('test'))
    _tm.obs(260079, (option.get_help_extra(context),))
    result = option.get_help_record(context)[1]
    _tm.obs(260080, (result,))
    _tm.obs(260081, ())

def test_file_type_help_default():
    option = click.Option(['--in'], type=click.File(), default=__file__, show_default=True)
    context = click.Context(click.Command('test'))
    _tm.obs(260082, (option.get_help_extra(context), __file__))
    result = option.get_help_record(context)[1]
    assert __file__ in result
    _tm.obs(260083, ())

def test_toupper_envvar_prefix(runner):

    @click.command()
    @click.option('--arg')
    def cmd(arg):
        click.echo(arg)
    result = runner.invoke(cmd, [], auto_envvar_prefix='test', env={'TEST_ARG': 'foo'})
    assert not result.exception
    _tm.obs(260084, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260085, ())

def test_nargs_envvar(runner):

    @click.command()
    @click.option('--arg', nargs=2)
    def cmd(arg):
        click.echo('|'.join(arg))
    result = runner.invoke(cmd, [], auto_envvar_prefix='TEST', env={'TEST_ARG': 'foo bar'})
    assert not result.exception
    _tm.obs(260086, (result.exit_code, result.output, result.output.splitlines(), result.stdout))

    @click.command()
    @click.option('--arg', nargs=2, multiple=True)
    def cmd(arg):
        for item in arg:
            click.echo('|'.join(item))
    result = runner.invoke(cmd, [], auto_envvar_prefix='TEST', env={'TEST_ARG': 'x 1 y 2'})
    assert not result.exception
    _tm.obs(260087, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260088, ())

def test_show_envvar(runner):

    @click.command()
    @click.option('--arg1', envvar='ARG1', show_envvar=True)
    def cmd(arg):
        pass
    result = runner.invoke(cmd, ['--help'])
    assert not result.exception
    _tm.obs(260089, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260090, ())

def test_show_envvar_auto_prefix(runner):

    @click.command()
    @click.option('--arg1', show_envvar=True)
    def cmd(arg):
        pass
    result = runner.invoke(cmd, ['--help'], auto_envvar_prefix='TEST')
    assert not result.exception
    _tm.obs(260091, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260092, ())

def test_show_envvar_auto_prefix_dash_in_command(runner):

    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option('--baz', show_envvar=True)
    def foo_bar(baz):
        pass
    result = runner.invoke(cli, ['foo-bar', '--help'], auto_envvar_prefix='TEST')
    assert not result.exception
    _tm.obs(260093, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260094, ())

@pytest.mark.parametrize('envvar', [None, [], ''])
@pytest.mark.parametrize(('auto_envvar_prefix', 'expected'), [(None, '  --units TEXT\n'), ('WEATHER', '  --units TEXT  [env var: WEATHER_UNITS]\n')])
def test_show_envvar_empty(runner, envvar, auto_envvar_prefix, expected):
    option = click.Option(['--units'], envvar=envvar, show_envvar=True)
    cli = click.Command('cli', params=[option])
    result = runner.invoke(cli, ['--help'], auto_envvar_prefix=auto_envvar_prefix)
    assert not result.exception
    _tm.obs(260095, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260096, ())

def test_custom_validation(runner):

    def validate_pos_int(ctx, param, value):
        if value < 0:
            raise click.BadParameter('Value needs to be positive')
        return value

    @click.command()
    @click.option('--foo', callback=validate_pos_int, default=1)
    def cmd(foo):
        click.echo(foo)
    result = runner.invoke(cmd, ['--foo', '-1'])
    _tm.obs(260097, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd, ['--foo', '42'])
    _tm.obs(260098, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260099, ())

def test_callback_validates_prompt(runner, monkeypatch):

    def validate(ctx, param, value):
        if value < 0:
            raise click.BadParameter('should be positive')
        return value

    @click.command()
    @click.option('-a', type=int, callback=validate, prompt=True)
    def cli(a):
        click.echo(a)
    result = runner.invoke(cli, input='-12\n60\n')
    _tm.obs(260100, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260101, ())

def test_winstyle_options(runner):

    @click.command()
    @click.option('/debug;/no-debug', help='Enables or disables debug mode.')
    def cmd(debug):
        click.echo(debug)
    result = runner.invoke(cmd, ['/debug'], help_option_names=['/?'])
    _tm.obs(260102, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd, ['/no-debug'], help_option_names=['/?'])
    _tm.obs(260103, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd, [], help_option_names=['/?'])
    _tm.obs(260104, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd, ['/?'], help_option_names=['/?'])
    _tm.obs(260105, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260106, ())

def test_legacy_options(runner):

    @click.command()
    @click.option('-whatever')
    def cmd(whatever):
        click.echo(whatever)
    result = runner.invoke(cmd, ['-whatever', '42'])
    _tm.obs(260107, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd, ['-whatever=23'])
    _tm.obs(260108, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260109, ())

@pytest.mark.parametrize(('value', 'expect_missing', 'processed_value'), [(UNSET, True, None), (None, False, None), ('', False, ''), ('  ', False, '  '), ('foo', False, 'foo'), ('12', False, '12'), (12, False, '12'), (12.1, False, '12.1'), (list(), False, '[]'), (tuple(), False, '()'), (set(), False, 'set()'), (frozenset(), False, 'frozenset()'), (dict(), False, '{}')])
def test_required_option(value, expect_missing, processed_value):
    ctx = click.Context(click.Command(''))
    argument = click.Option(['-a'], required=True)
    if expect_missing:
        with _tm.raises(260110) as excinfo:
            argument.process_value(ctx, value)
        _tm.obs(260111, (str(excinfo.value),))
    else:
        value = argument.process_value(ctx, value)
        assert value == processed_value
    _tm.obs(260112, ())

def test_missing_required_flag(runner):
    cli = click.Command('cli', params=[click.Option(['--on/--off'], is_flag=True, required=True)])
    result = runner.invoke(cli)
    _tm.obs(260113, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260114, ())

def test_missing_choice(runner):

    @click.command()
    @click.option('--foo', type=click.Choice(['foo', 'bar']), required=True)
    def cmd(foo):
        click.echo(foo)
    result = runner.invoke(cmd)
    _tm.obs(260115, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    error, separator, choices = result.output.partition('Choose from')
    _tm.obs(260116, (error, separator, choices))
    _tm.obs(260117, ())

def test_missing_envvar(runner):
    cli = click.Command('cli', params=[click.Option(['--foo'], envvar='bar', required=True)])
    result = runner.invoke(cli)
    _tm.obs(260118, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    cli = click.Command('cli', params=[click.Option(['--foo'], envvar='bar', show_envvar=True, required=True)])
    result = runner.invoke(cli)
    _tm.obs(260119, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    cli = click.Command('cli', params=[click.Option(['--foo'], show_envvar=True, required=True)])
    result = runner.invoke(cli)
    _tm.obs(260120, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260121, ())

@pytest.mark.parametrize(('envvar', 'expected'), [('UNITS', "'--units' (env var: 'UNITS')"), (['UNITS'], "'--units' (env var: 'UNITS')"), (['WEATHER_UNITS', 'UNITS'], "'--units' (env var: 'WEATHER_UNITS', 'UNITS')"), (('WEATHER_UNITS', 'UNITS'), "'--units' (env var: 'WEATHER_UNITS', 'UNITS')"), ([], "'--units'"), ('', "'--units'")])
def test_missing_envvar_sequence(runner, envvar, expected):
    option = click.Option(['--units'], envvar=envvar, show_envvar=True, required=True)
    result = runner.invoke(click.Command('cli', params=[option]))
    _tm.obs(260122, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260123, ())

def test_case_insensitive_choice(runner):

    @click.command()
    @click.option('--foo', type=click.Choice(['Orange', 'Apple'], case_sensitive=False))
    def cmd(foo):
        click.echo(foo)
    result = runner.invoke(cmd, ['--foo', 'apple'])
    _tm.obs(260124, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd, ['--foo', 'oRANGe'])
    _tm.obs(260125, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd, ['--foo', 'Apple'])
    _tm.obs(260126, (result.exit_code, result.output, result.output.splitlines(), result.stdout))

    @click.command()
    @click.option('--foo', type=click.Choice(['Orange', 'Apple']))
    def cmd2(foo):
        click.echo(foo)
    result = runner.invoke(cmd2, ['--foo', 'apple'])
    _tm.obs(260127, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd2, ['--foo', 'oRANGe'])
    _tm.obs(260128, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd2, ['--foo', 'Apple'])
    _tm.obs(260129, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260130, ())

def test_case_insensitive_choice_returned_exactly(runner):

    @click.command()
    @click.option('--foo', type=click.Choice(['Orange', 'Apple'], case_sensitive=False))
    def cmd(foo):
        click.echo(foo)
    result = runner.invoke(cmd, ['--foo', 'apple'])
    _tm.obs(260131, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260132, ())

def test_option_help_preserve_paragraphs(runner):

    @click.command()
    @click.option('-C', '--config', type=click.Path(), help='Configuration file to use.\n\n        If not given, the environment variable CONFIG_FILE is consulted\n        and used if set. If neither are given, a default configuration\n        file is loaded.')
    def cmd(config):
        pass
    result = runner.invoke(cmd, ['--help'])
    _tm.obs(260133, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    i = ' ' * 21
    _tm.obs(260134, (i, result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260135, ())

def test_argument_custom_class(runner):

    class CustomArgument(click.Argument):

        def get_default(self, ctx, call=True):
            """a dumb override of a default value for testing"""
            return 'I am a default'

    @click.command()
    @click.argument('testarg', cls=CustomArgument, default="you won't see me")
    def cmd(testarg):
        click.echo(testarg)
    result = runner.invoke(cmd)
    _tm.obs(260136, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260137, ())

def test_option_custom_class(runner):

    class CustomOption(click.Option):

        def get_help_record(self, ctx):
            """a dumb override of a help text for testing"""
            return ('--help', 'I am a help text')

    @click.command()
    @click.option('--testoption', cls=CustomOption, help="you won't see me")
    def cmd(testoption):
        click.echo(testoption)
    result = runner.invoke(cmd, ['--help'])
    _tm.obs(260138, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260139, ())

@pytest.mark.parametrize(('param_decl', 'option_kwargs', 'pass_argv'), (('--opt', {}, []), ('--opt', {'multiple': True}, []), ('--opt', {'is_flag': True}, []), ('--opt/--no-opt', {'is_flag': True, 'default': None}, []), ('--req', {'is_flag': True, 'required': True}, ['--req'])))
def test_option_custom_class_can_override_type_cast_value_and_never_sees_unset(runner, param_decl, option_kwargs, pass_argv):

    class CustomOption(click.Option):

        def type_cast_value(self, ctx, value):
            assert value is not UNSET
            return value

    @click.command()
    @click.option('myparam', param_decl, **option_kwargs, cls=CustomOption)
    def cmd(myparam):
        click.echo('ok')
    result = runner.invoke(cmd, pass_argv)
    assert not result.exception
    _tm.obs(260140, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260141, ())

def test_option_custom_class_reusable(runner):

    class CustomOption(click.Option):

        def get_help_record(self, ctx):
            """a dumb override of a help text for testing"""
            return ('--help', 'I am a help text')
    testoption = click.option('--testoption', cls=CustomOption, help="you won't see me")

    @click.command()
    @testoption
    def cmd1(testoption):
        click.echo(testoption)

    @click.command()
    @testoption
    def cmd2(testoption):
        click.echo(testoption)
    for cmd in (cmd1, cmd2):
        result = runner.invoke(cmd, ['--help'])
        _tm.obs(260142, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260143, ())

@pytest.mark.parametrize('custom_class', (True, False))
@pytest.mark.parametrize(('name_specs', 'expected'), ((('-h', '--help'), '  -h, --help  Show this message and exit.\n'), (('-h',), '  -h      Show this message and exit.\n  --help  Show this message and exit.\n'), (('--help',), '  --help  Show this message and exit.\n')))
def test_help_option_custom_names_and_class(runner, custom_class, name_specs, expected):

    class CustomHelpOption(click.Option):
        pass
    option_attrs = {}
    if custom_class:
        option_attrs['cls'] = CustomHelpOption

    @click.command()
    @click.help_option(*name_specs, **option_attrs)
    def cmd():
        pass
    for arg in name_specs:
        result = runner.invoke(cmd, [arg])
        assert not result.exception
        _tm.obs(260144, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260145, ())

def test_bool_flag_with_type(runner):

    @click.command()
    @click.option('--shout/--no-shout', default=False, type=bool)
    def cmd(shout):
        pass
    result = runner.invoke(cmd)
    assert not result.exception
    _tm.obs(260146, ())

def test_aliases_for_flags(runner):

    @click.command()
    @click.option('--warnings/--no-warnings', ' /-W', default=True)
    def cli(warnings):
        click.echo(warnings)
    result = runner.invoke(cli, ['--warnings'])
    _tm.obs(260147, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['--no-warnings'])
    _tm.obs(260148, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['-W'])
    _tm.obs(260149, (result.exit_code, result.output, result.output.splitlines(), result.stdout))

    @click.command()
    @click.option('--warnings/--no-warnings', '-w', default=True)
    def cli_alt(warnings):
        click.echo(warnings)
    result = runner.invoke(cli_alt, ['--warnings'])
    _tm.obs(260150, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli_alt, ['--no-warnings'])
    _tm.obs(260151, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli_alt, ['-w'])
    _tm.obs(260152, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260153, ())

@pytest.mark.parametrize('option_args,expected', [(['--aggressive', '--all', '-a'], 'aggressive'), (['--first', '--second', '--third', '-a', '-b', '-c'], 'first'), (['--apple', '--banana', '--cantaloupe', '-a', '-b', '-c'], 'apple'), (['--cantaloupe', '--banana', '--apple', '-c', '-b', '-a'], 'cantaloupe'), (['-a', '-b', '-c'], 'a'), (['-c', '-b', '-a'], 'c'), (['-a', '--apple', '-b', '--banana', '-c', '--cantaloupe'], 'apple'), (['-c', '-a', '--cantaloupe', '-b', '--banana', '--apple'], 'cantaloupe'), (['--from', '-f', '_from'], '_from'), (['--return', '-r', '_ret'], '_ret')])
def test_option_names(runner, option_args, expected):

    @click.command()
    @click.option(*option_args, is_flag=True)
    def cmd(**kwargs):
        click.echo(str(kwargs[expected]))
    _tm.obs(260154, (cmd.params[0].name,))
    for form in option_args:
        if form.startswith('-'):
            result = runner.invoke(cmd, [form])
            _tm.obs(260155, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260156, ())

def test_flag_duplicate_names(runner):
    with _tm.raises(260157):
        click.Option(['--foo/--foo'], default=False)
    _tm.obs(260158, ())

@pytest.mark.parametrize(('default', 'expect'), [(False, 'no-cache'), (True, 'cache')])
def test_show_default_boolean_flag_name(runner, default, expect):
    opt = click.Option(('--cache/--no-cache', '--c/--nc'), default=default, show_default=True, help='Enable/Disable the cache.')
    ctx = click.Context(click.Command('test'))
    _tm.obs(260159, (opt.get_help_extra(ctx),))
    message = opt.get_help_record(ctx)[1]
    _tm.obs(260160, (message,))
    _tm.obs(260161, ())

def test_show_true_default_boolean_flag_value(runner):
    opt = click.Option(('--cache',), is_flag=True, show_default=True, default=True, help='Enable the cache.')
    ctx = click.Context(click.Command('test'))
    _tm.obs(260162, (opt.get_help_extra(ctx),))
    message = opt.get_help_record(ctx)[1]
    _tm.obs(260163, (message,))
    _tm.obs(260164, ())

@pytest.mark.parametrize('default', [False, None])
def test_hide_false_default_boolean_flag_value(runner, default):
    opt = click.Option(('--cache',), is_flag=True, show_default=True, default=default, help='Enable the cache.')
    ctx = click.Context(click.Command('test'))
    _tm.obs(260165, (opt.get_help_extra(ctx),))
    message = opt.get_help_record(ctx)[1]
    _tm.obs(260166, (message,))
    _tm.obs(260167, ())

def test_show_default_string(runner):
    opt = click.Option(['--limit'], show_default='unlimited')
    ctx = click.Context(click.Command('cli'))
    _tm.obs(260168, (opt.get_help_extra(ctx),))
    message = opt.get_help_record(ctx)[1]
    _tm.obs(260169, (message,))
    _tm.obs(260170, ())

def test_string_show_default_shows_custom_string_in_prompt(runner):

    @click.command()
    @click.option('--arg1', show_default='custom', prompt=True, default='my-default-value')
    def cmd(arg1):
        pass
    result = runner.invoke(cmd, input='my-input', standalone_mode=False)
    _tm.obs(260171, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260172, ())

class _StrictEq:
    """Object whose ``__eq__`` raises on string comparison (like semver.Version)."""

    def __eq__(self, other):
        if isinstance(other, str):
            raise ValueError('cannot compare to string')
        return NotImplemented

    def __str__(self):
        return 'strict'

@pytest.mark.parametrize(('default', 'expected'), [('', '[default: ""]'), (_StrictEq(), '[default: strict]')], ids=['empty-string', 'non-string-comparable-object'])
def test_show_default_with_empty_string(runner, default, expected):
    opt = click.Option(['--limit'], default=default, show_default=True)
    ctx = click.Context(click.Command('cli'))
    message = opt.get_help_record(ctx)[1]
    _tm.obs(260173, (message,))
    _tm.obs(260174, ())

def test_do_not_show_no_default(runner):
    opt = click.Option(['--limit'], show_default=True)
    ctx = click.Context(click.Command('cli'))
    _tm.obs(260175, (opt.get_help_extra(ctx),))
    message = opt.get_help_record(ctx)[1]
    _tm.obs(260176, (message,))
    _tm.obs(260177, ())

def test_do_not_show_default_empty_multiple():
    opt = click.Option(['-a'], multiple=True, help='values', show_default=True)
    ctx = click.Context(click.Command('cli'))
    _tm.obs(260178, (opt.get_help_extra(ctx),))
    message = opt.get_help_record(ctx)[1]
    _tm.obs(260179, (message,))
    _tm.obs(260180, ())

@pytest.mark.parametrize(('ctx_value', 'opt_value', 'extra_value', 'expect'), [(None, None, {}, False), (None, False, {}, False), (None, True, {'default': '1'}, True), (False, None, {}, False), (False, False, {}, False), (False, True, {'default': '1'}, True), (True, None, {'default': '1'}, True), (True, False, {}, False), (True, True, {'default': '1'}, True), (False, 'one', {'default': '(one)'}, True)])
def test_show_default_precedence(ctx_value, opt_value, extra_value, expect):
    ctx = click.Context(click.Command('test'), show_default=ctx_value)
    opt = click.Option('-a', default=1, help='value', show_default=opt_value)
    _tm.obs(260181, (opt.get_help_extra(ctx),))
    help = opt.get_help_record(ctx)[1]
    _tm.obs(260182, (help,))
    _tm.obs(260183, ())

@pytest.mark.parametrize(('args', 'expect'), [(None, (None, None, ())), (['--opt'], ('flag', None, ())), (['--opt', '-a', 42], ('flag', '42', ())), (['--opt', 'test', '-a', 42], ('test', '42', ())), (['--opt=test', '-a', 42], ('test', '42', ())), (['-o'], ('flag', None, ())), (['-o', '-a', 42], ('flag', '42', ())), (['-o', 'test', '-a', 42], ('test', '42', ())), (['-otest', '-a', 42], ('test', '42', ())), (['a', 'b', 'c'], (None, None, ('a', 'b', 'c'))), (['--opt', 'a', 'b', 'c'], ('a', None, ('b', 'c'))), (['--opt', 'test'], ('test', None, ())), (['-otest', 'a', 'b', 'c'], ('test', None, ('a', 'b', 'c'))), (['--opt=test', 'a', 'b', 'c'], ('test', None, ('a', 'b', 'c')))])
def test_option_with_optional_value(runner, args, expect):

    @click.command()
    @click.option('-o', '--opt', is_flag=False, flag_value='flag')
    @click.option('-a')
    @click.argument('b', nargs=-1)
    def cli(opt, a, b):
        return (opt, a, b)
    result = runner.invoke(cli, args, standalone_mode=False, catch_exceptions=False)
    _tm.obs(260184, (result.return_value,))
    _tm.obs(260185, ())

def test_multiple_option_with_optional_value(runner):
    cli = click.Command('cli', params=[click.Option(['-f'], is_flag=False, flag_value='flag', multiple=True), click.Option(['-a']), click.Argument(['b'], nargs=-1)], callback=lambda **kwargs: kwargs)
    result = runner.invoke(cli, ['-f', '-f', 'other', '-f', '-a', '1', 'a', 'b'], standalone_mode=False, catch_exceptions=False)
    _tm.obs(260186, (result.return_value,))
    _tm.obs(260187, ())

def test_type_from_flag_value():
    param = click.Option(['-a', 'x'], default=True, flag_value=4)
    assert param.type is click.INT
    param = click.Option(['-b', 'x'], flag_value=8)
    assert param.type is click.INT
    param = click.Option(['-c', 'x'], flag_value=EngineType.OSS)
    assert param.type is click.UNPROCESSED
    param = click.Option(['-d', 'x'], flag_value=frozenset())
    assert param.type is click.UNPROCESSED
    param = click.Option(['-e', 'x'], flag_value=set())
    assert param.type is click.UNPROCESSED
    param = click.Option(['-f', 'x'], flag_value={})
    assert param.type is click.UNPROCESSED
    _tm.obs(260188, ())

@pytest.mark.parametrize(('opt_params', 'args', 'expected'), [({'type': bool}, [], False), ({'type': bool}, ['--foo'], True), ({'type': click.BOOL}, [], False), ({'type': click.BOOL}, ['--foo'], True), ({'type': str}, [], None), ({'type': str}, ['--foo'], 'True'), ({'type': bool, 'default': True}, [], True), ({'type': bool, 'default': True}, ['--foo'], True), ({'type': bool, 'default': False}, [], False), ({'type': bool, 'default': False}, ['--foo'], True), ({'type': bool, 'default': 'foo'}, ['--foo'], True), ({'type': bool, 'default': None}, [], None), ({'type': bool, 'default': None}, ['--foo'], True), ({'type': click.BOOL, 'default': True}, [], True), ({'type': click.BOOL, 'default': True}, ['--foo'], True), ({'type': click.BOOL, 'default': False}, [], False), ({'type': click.BOOL, 'default': False}, ['--foo'], True), ({'type': click.BOOL, 'default': 'foo'}, ['--foo'], True), ({'type': click.BOOL, 'default': None}, [], None), ({'type': click.BOOL, 'default': None}, ['--foo'], True), ({'type': str, 'default': True}, [], 'True'), ({'type': str, 'default': True}, ['--foo'], 'True'), ({'type': str, 'default': False}, [], 'False'), ({'type': str, 'default': False}, ['--foo'], 'True'), ({'type': str, 'default': 'foo'}, [], 'foo'), ({'type': str, 'default': 'foo'}, ['--foo'], 'True'), ({'type': str, 'default': None}, [], None), ({'type': str, 'default': None}, ['--foo'], 'True'), ({'type': bool, 'flag_value': True}, [], False), ({'type': bool, 'flag_value': True}, ['--foo'], True), ({'type': bool, 'flag_value': False}, [], False), ({'type': bool, 'flag_value': False}, ['--foo'], False), ({'type': bool, 'flag_value': None}, [], False), ({'type': bool, 'flag_value': None}, ['--foo'], None), ({'type': click.BOOL, 'flag_value': True}, [], False), ({'type': click.BOOL, 'flag_value': True}, ['--foo'], True), ({'type': click.BOOL, 'flag_value': False}, [], False), ({'type': click.BOOL, 'flag_value': False}, ['--foo'], False), ({'type': click.BOOL, 'flag_value': None}, [], False), ({'type': click.BOOL, 'flag_value': None}, ['--foo'], None), ({'type': str, 'flag_value': True}, [], None), ({'type': str, 'flag_value': True}, ['--foo'], 'True'), ({'type': str, 'flag_value': False}, [], None), ({'type': str, 'flag_value': False}, ['--foo'], 'False'), ({'type': str, 'flag_value': 'foo'}, [], None), ({'type': str, 'flag_value': 'foo'}, ['--foo'], 'foo'), ({'type': str, 'flag_value': None}, [], None), ({'type': str, 'flag_value': None}, ['--foo'], None), ({'type': bool, 'default': True, 'flag_value': True}, [], True), ({'type': bool, 'default': True, 'flag_value': False}, [], True), ({'type': bool, 'default': False, 'flag_value': True}, [], False), ({'type': bool, 'default': False, 'flag_value': False}, [], False), ({'type': bool, 'default': None, 'flag_value': True}, [], None), ({'type': bool, 'default': None, 'flag_value': False}, [], None), ({'type': str, 'default': True, 'flag_value': True}, [], 'True'), ({'type': str, 'default': True, 'flag_value': False}, [], 'False'), ({'type': str, 'default': False, 'flag_value': True}, [], 'False'), ({'type': str, 'default': False, 'flag_value': False}, [], 'False'), ({'type': str, 'default': 'foo', 'flag_value': True}, [], 'foo'), ({'type': str, 'default': 'foo', 'flag_value': False}, [], 'foo'), ({'type': str, 'default': 'foo', 'flag_value': 'bar'}, [], 'foo'), ({'type': str, 'default': 'foo', 'flag_value': None}, [], 'foo'), ({'type': str, 'default': None, 'flag_value': True}, [], None), ({'type': str, 'default': None, 'flag_value': False}, [], None), ({'type': bool, 'default': True, 'flag_value': True}, ['--foo'], True), ({'type': bool, 'default': True, 'flag_value': False}, ['--foo'], False), ({'type': bool, 'default': False, 'flag_value': True}, ['--foo'], True), ({'type': bool, 'default': False, 'flag_value': False}, ['--foo'], False), ({'type': bool, 'default': None, 'flag_value': True}, ['--foo'], True), ({'type': bool, 'default': None, 'flag_value': False}, ['--foo'], False), ({'type': str, 'default': True, 'flag_value': True}, ['--foo'], 'True'), ({'type': str, 'default': True, 'flag_value': False}, ['--foo'], 'False'), ({'type': str, 'default': False, 'flag_value': True}, ['--foo'], 'True'), ({'type': str, 'default': False, 'flag_value': False}, ['--foo'], 'False'), ({'type': str, 'default': 'foo', 'flag_value': True}, ['--foo'], 'True'), ({'type': str, 'default': 'foo', 'flag_value': False}, ['--foo'], 'False'), ({'type': str, 'default': 'foo', 'flag_value': 'bar'}, ['--foo'], 'bar'), ({'type': str, 'default': 'foo', 'flag_value': None}, ['--foo'], None), ({'type': str, 'default': None, 'flag_value': True}, ['--foo'], 'True'), ({'type': str, 'default': None, 'flag_value': False}, ['--foo'], 'False')])
def test_flag_value_and_default(runner, opt_params, args, expected):

    @click.command()
    @click.option('--foo', is_flag=True, **opt_params)
    def cmd(foo):
        click.echo(repr(foo), nl=False)
    result = runner.invoke(cmd, args)
    assert result.output == repr(expected)
    _tm.obs(260189, ())

@pytest.mark.parametrize(('args', 'opts'), [([], {'type': bool, 'default': 'foo'}), ([], {'type': click.BOOL, 'default': 'foo'}), (['--foo'], {'type': bool, 'flag_value': 'foo'}), (['--foo'], {'type': click.BOOL, 'flag_value': 'foo'})])
def test_invalid_flag_definition(runner, args, opts):

    @click.command()
    @click.option('--foo', is_flag=True, **opts)
    def cmd(foo):
        click.echo(foo)
    result = runner.invoke(cmd, args)
    _tm.obs(260190, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260191, ())

@pytest.mark.parametrize(('default', 'args', 'expected'), ((True, ['--js'], 'js'), (True, ['--xml'], 'xml'), (False, ['--js'], 'js'), (False, ['--xml'], 'xml'), (None, ['--js'], 'js'), (None, ['--xml'], 'xml'), (UNSET, ['--js'], 'js'), (UNSET, ['--xml'], 'xml'), (True, ['--js', '--xml'], 'xml'), (True, ['--xml', '--js'], 'js'), ('js', [], 'js'), ('xml', [], 'xml'), ('jS', [], 'jS'), ('xMl', [], 'xMl'), (' ᕕ( ᐛ )ᕗ ', [], ' ᕕ( ᐛ )ᕗ '), (None, [], None), (UNSET, [], None), (True, [], 'js'), (False, [], 'False'), (42, [], '42'), (12.3, [], '12.3')))
def test_default_dual_option_callback(runner, default, args, expected):

    def _my_func(ctx, param, value):
        return f'Callback value: {value!r}'

    @click.command()
    @click.option('--js', 'fmt', flag_value='js', callback=_my_func, default=default)
    @click.option('--xml', 'fmt', flag_value='xml', callback=_my_func)
    def main(fmt):
        click.secho(fmt, nl=False)
    result = runner.invoke(main, args)
    _tm.obs(260192, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260193, ())

@pytest.mark.parametrize(('flag_value', 'envvar_value', 'expected'), [('bar', 'bar', 'bar'), ('BAR', 'BAR', 'BAR'), (' bar ', ' bar ', ' bar '), ('42', '42', '42'), ('None', 'None', 'None'), ('True', 'True', 'True'), ('False', 'False', 'False'), ('true', 'true', 'true'), ('false', 'false', 'false'), ('A B', 'A B', 'A B'), (' 1 2 ', ' 1 2 ', ' 1 2 '), ('9.3', '9.3', '9.3'), ('a;n', 'a;n', 'a;n'), ('x:y', 'x:y', 'x:y'), ('i/o', 'i/o', 'i/o'), ('bar', '', None), ('bar', None, None), ('BAR', '', None), ('BAR', None, None), (' bar ', '', None), (' bar ', None, None), (42, '', None), (42, None, None), ('42', '', None), ('42', None, None), (None, '', None), (None, None, None), ('None', '', None), ('None', None, None), (True, '', None), (True, None, None), ('True', '', None), ('True', None, None), ('true', '', None), ('true', None, None), (False, '', None), (False, None, None), ('False', '', None), ('False', None, None), ('false', '', None), ('false', None, None), ('bar', 'True', 'bar'), ('bar', 'true', 'bar'), ('bar', 'trUe', 'bar'), ('bar', '  TRUE  ', 'bar'), ('bar', '1', 'bar'), ('bar', 'yes', 'bar'), ('bar', 'on', 'bar'), ('bar', 't', 'bar'), ('bar', 'y', 'bar'), ('bar', 'False', 'False'), ('bar', 'false', 'False'), ('bar', 'faLse', 'False'), ('bar', '  FALSE  ', 'False'), ('bar', '0', 'False'), ('bar', 'no', 'False'), ('bar', 'off', 'False'), ('bar', 'f', 'False'), ('bar', 'n', 'False'), ('bar', ' bar ', None), ('bar', 'BAR', None), ('bar', 'random', None), ('bar', 'bar random', None), ('bar', 'random bar', None), ('BAR', 'bar', None), (' bar ', 'bar', None), (' bar ', 'BAR', None), (42, '42', None), (42, 'foo', None), (None, 'foo', None), ('None', 'foo', None)])
def test_envvar_string_flag_value(runner, flag_value, envvar_value, expected):

    @click.command()
    @click.option('--upper', type=str, flag_value=flag_value, envvar='UPPER')
    def cmd(upper):
        click.echo(repr(upper), nl=False)
    result = runner.invoke(cmd, env={'UPPER': envvar_value})
    _tm.obs(260194, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260195, ())

@pytest.mark.parametrize(('opt_decls', 'opt_params', 'expect_is_flag', 'expect_is_bool_flag'), [('-a', {'type': int}, False, False), ('-a', {'type': bool}, False, False), ('-a', {'default': True}, False, False), ('-a', {'default': False}, False, False), ('-a', {'flag_value': 1}, True, False), ('-a', {'is_flag': True}, True, True), ('-a/-A', {}, True, True), ('-a', {'flag_value': True}, True, True), ('-a', {'is_flag': False, 'flag_value': 1}, False, False)])
def test_flag_auto_detection(opt_decls, opt_params, expect_is_flag, expect_is_bool_flag):
    option = Option([opt_decls], **opt_params)
    _tm.obs(260196, (option.is_flag, option.is_bool_flag))
    _tm.obs(260197, ())

@pytest.mark.parametrize(('kwargs', 'message'), [({'count': True, 'multiple': True}, "'count' is not valid with 'multiple'."), ({'count': True, 'is_flag': True}, "'count' is not valid with 'is_flag'.")])
def test_invalid_flag_combinations(runner, kwargs, message):
    with _tm.raises(260198) as e:
        click.Option(['-a'], **kwargs)
    _tm.obs(260199, (str(e.value),))
    _tm.obs(260200, ())

def test_non_flag_with_non_negatable_default(runner):

    class NonNegatable:

        def __bool__(self):
            raise ValueError('Cannot negate this object')

    @click.command()
    @click.option('--foo', default=NonNegatable())
    def cmd(foo):
        pass
    result = runner.invoke(cmd)
    _tm.obs(260201, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260202, ())

class HashType(enum.Enum):
    MD5 = 'MD5'
    SHA1 = 'SHA1'
    SHA256 = 'SHA-256'

class Number(enum.IntEnum):
    ONE = enum.auto()
    TWO = enum.auto()

class Letter(enum.StrEnum):
    NAME_1 = 'Value-1'
    NAME_2 = 'Value_2'
    NAME_3 = '42_value'

class Color(enum.Flag):
    RED = enum.auto()
    GREEN = enum.auto()
    BLUE = enum.auto()

class ColorInt(enum.IntFlag):
    RED = enum.auto()
    GREEN = enum.auto()
    BLUE = enum.auto()

@pytest.mark.parametrize(('choices', 'metavar'), [(['foo', 'bar'], '[TEXT]'), ([1, 2], '[INTEGER]'), ([1.0, 2.0], '[FLOAT]'), ([True, False], '[BOOLEAN]'), (['foo', 1], '[TEXT|INTEGER]'), (HashType, '[HASHTYPE]'), (Number, '[NUMBER]'), (Letter, '[LETTER]'), (Color, '[COLOR]'), (ColorInt, '[COLORINT]')])
def test_choice_usage_rendering(runner, choices, metavar):

    @click.command()
    @click.option('-g', type=click.Choice(choices))
    def cli_with_choices(g):
        pass

    @click.command()
    @click.option('-g', type=click.Choice(choices), show_choices=False)
    def cli_without_choices(g):
        pass
    display_values = tuple((i.name if isinstance(i, enum.Enum) else str(i) for i in choices))
    result = runner.invoke(cli_with_choices, ['--help'])
    _tm.obs(260203, ('|'.join(display_values), result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert not result.stderr
    _tm.obs(260204, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli_without_choices, ['--help'])
    _tm.obs(260205, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert not result.stderr
    _tm.obs(260206, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    for cli in (cli_with_choices, cli_without_choices):
        result = runner.invoke(cli, ['-g', 'random'])
        _tm.obs(260207, (', '.join(map(repr, display_values)), result.stderr))
        assert not result.stdout
        _tm.obs(260208, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260209, ())

@pytest.mark.parametrize(('choices', 'default', 'default_string'), [(['foo', 'bar'], 'bar', 'bar'), (['foo', 'bar'], 'random', 'random'), (['foo', 'bar'], None, None), ([0, 1], 0, '0'), ([0, 1], 0.0, '0.0'), ([1, 2], 2, '2'), ([1.0, 2.0], 2, '2'), ([1.0, 2.0], 2.0, '2.0'), ([True, False], True, 'True'), ([True, False], False, 'False'), (['foo', 1], 'foo', 'foo'), (['foo', 1], 1, '1'), (HashType, HashType.SHA1, 'SHA1'), (HashType, HashType.SHA256, 'SHA256'), (HashType, 'SHA256', 'SHA256'), (Number, Number.TWO, 'TWO'), (Number, 'TWO', 'TWO'), (Letter, Letter.NAME_1, 'NAME_1'), (Letter, Letter.NAME_2, 'NAME_2'), (Letter, Letter.NAME_3, 'NAME_3'), (Letter, 'NAME_1', 'NAME_1'), (Letter, 'NAME_2', 'NAME_2'), (Letter, 'NAME_3', 'NAME_3'), (Color, Color.GREEN, 'GREEN'), (Color, 'GREEN', 'GREEN'), (ColorInt, ColorInt.GREEN, 'GREEN'), (ColorInt, 'GREEN', 'GREEN')])
def test_choice_default_rendering(runner, choices, default, default_string):

    @click.command()
    @click.option('-g', type=click.Choice(choices), default=default, show_default=True)
    def cli_with_choices(g):
        pass
    _tm.obs(260210, (cli_with_choices.params[0].default,))
    result = runner.invoke(cli_with_choices, ['--help'])
    extra_usage = f'[default: {default_string}]'
    if default_string is None:
        assert extra_usage not in result.output
    else:
        assert extra_usage in result.output
    _tm.obs(260211, ())

@pytest.mark.parametrize('opts_one,opts_two', [(('-a', '--aardvark'), ('-a', '--avocado')), (('-a', '--aardvark'), ('-b', '--aardvark'))])
def test_duplicate_names_warning(runner, opts_one, opts_two):

    @click.command()
    @click.option(*opts_one)
    @click.option(*opts_two)
    def cli(one, two):
        pass
    with pytest.warns(UserWarning):
        runner.invoke(cli, [])
    _tm.obs(260212, ())
OBJECT_SENTINEL = object()
'An object-based sentinel value.'

class EnumSentinel(enum.Enum):
    FALSY_SENTINEL = object()

    def __bool__(self) -> Literal[False]:
        """Force the sentinel to be falsy to make sure it is not caught by Click
        internal implementation.
        """
        return False

@pytest.mark.parametrize('sentinel', (OBJECT_SENTINEL, EnumSentinel.FALSY_SENTINEL))
@pytest.mark.parametrize(('args', 'expected'), (([], None), (['--config'], re.compile(re.escape("Error: Option '--config' requires an argument.\n"))), (['--no-config', '--config'], re.compile(re.escape("Error: Option '--config' requires an argument.\n"))), (['--no-config'], 'No configuration file provided.'), (['--config', 'foo.conf'], 'foo.conf'), (['--no-config', 'foo.conf'], re.compile("Usage: main \\[OPTIONS\\]\\nTry 'main --help' for help.\\n\\nError: Got unexpected extra argument (.+)\\n")), (['--config', 'random-file.conf'], re.compile("Usage: main \\[OPTIONS\\]\\nTry 'main --help' for help.\\n\\nError: Invalid value for '-c' / '--config': File 'random-file.conf' does not exist.\\n")), (['--config', '--no-config'], re.compile("Usage: main \\[OPTIONS\\]\\nTry 'main --help' for help.\\n\\nError: Invalid value for '-c' / '--config': File '--no-config' does not exist.\\n")), (['--config', '--no-config', 'foo.conf'], re.compile("Usage: main \\[OPTIONS\\]\\nTry 'main --help' for help.\\n\\nError: Invalid value for '-c' / '--config': File '--no-config' does not exist.\\n")), (['--no-config', '--config', 'foo.conf'], 'foo.conf')))
def test_dual_options_custom_type_sentinel_flag_value(runner, sentinel, args, expected):

    class ConfigParamType(click.ParamType):
        """A custom type that accepts a file path or a sentinel value."""

        def convert(self, value, param, ctx):
            if value is sentinel:
                return 'No configuration file provided.'
            else:
                return click.Path(exists=True, dir_okay=False).convert(value, param, ctx)

    @click.command()
    @click.option('-c', '--config', type=ConfigParamType())
    @click.option('--no-config', 'config', flag_value=sentinel, type=ConfigParamType())
    def main(config):
        click.echo(repr(config), nl=False)
    with tempfile.NamedTemporaryFile(mode='w') as named_tempfile:
        if 'foo.conf' in args:
            named_tempfile.write('Blah blah')
            named_tempfile.flush()
            args = [named_tempfile.name if a == 'foo.conf' else a for a in args]
        result = runner.invoke(main, args)
        if isinstance(expected, re.Pattern):
            assert re.match(expected, result.output)
        else:
            assert result.output == repr(named_tempfile.name if expected == 'foo.conf' else expected)
    _tm.obs(260213, ())

class EngineType(enum.Enum):
    OSS = enum.auto()
    PRO = enum.auto()
    MAX = enum.auto()

class Class1:
    pass

class Class2:
    pass

@pytest.mark.parametrize(('opt_params', 'args', 'expected'), [({'type': EngineType, 'flag_value': None}, ['--pro'], None), ({'type': EngineType, 'is_flag': True, 'flag_value': None}, ['--pro'], None), ({'type': EngineType, 'flag_value': EngineType.OSS}, ['--pro'], EngineType.OSS), ({'type': EngineType, 'is_flag': True, 'flag_value': EngineType.OSS}, ['--pro'], EngineType.OSS), ({'type': EngineType, 'is_flag': True, 'default': EngineType.OSS}, ['--pro'], EngineType.OSS), ({'type': EngineType, 'flag_value': None}, [], None), ({'type': EngineType, 'is_flag': True, 'flag_value': None}, [], None), ({'type': EngineType, 'flag_value': EngineType.OSS}, [], None), ({'type': EngineType, 'is_flag': True, 'flag_value': EngineType.OSS}, [], None), ({'type': EngineType, 'is_flag': True, 'default': EngineType.OSS}, [], EngineType.OSS), ({'type': EngineType, 'default': EngineType.OSS}, ['--pro'], re.compile(re.escape("Error: Option '--pro' requires an argument.\n"))), ({'type': EngineType, 'default': EngineType.OSS}, [], EngineType.OSS), ({'type': EngineType, 'flag_value': EngineType.OSS, 'default': True}, ['--pro'], EngineType.OSS), ({'type': EngineType, 'flag_value': EngineType.OSS, 'default': True}, [], EngineType.OSS), ({'flag_value': '1', 'default': True}, [], '1'), ({'flag_value': '1', 'default': 42}, [], '42'), ({'flag_value': EngineType.OSS, 'default': True}, [], EngineType.OSS), ({'flag_value': EngineType.OSS, 'default': 42}, [], 42), ({'type': str, 'flag_value': 1, 'default': True}, [], '1'), ({'type': str, 'flag_value': 1, 'default': 42}, [], '42'), ({'type': str, 'flag_value': '1', 'default': True}, [], '1'), ({'type': str, 'flag_value': '1', 'default': 42}, [], '42'), ({'type': str, 'flag_value': EngineType.OSS, 'default': True}, [], 'EngineType.OSS'), ({'type': str, 'flag_value': EngineType.OSS, 'default': 42}, [], '42'), ({'flag_value': 1, 'default': True}, [], 1), ({'flag_value': 1, 'default': 42}, [], 42), ({'type': int, 'flag_value': 1, 'default': True}, [], 1), ({'type': int, 'flag_value': 1, 'default': 42}, [], 42), ({'type': int, 'flag_value': '1', 'default': True}, [], 1), ({'type': int, 'flag_value': '1', 'default': 42}, [], 42)])
def test_custom_type_flag_value_standalone_option(runner, opt_params, args, expected):

    @click.command()
    @click.option('--pro', **opt_params)
    def scan(pro):
        click.echo(repr(pro), nl=False)
    result = runner.invoke(scan, args)
    if isinstance(expected, re.Pattern):
        assert re.match(expected, result.output)
    else:
        assert result.output == repr(expected)
    _tm.obs(260214, ())

@pytest.mark.parametrize(('opt1_params', 'opt2_params', 'args', 'expected'), [({'flag_value': EngineType.OSS, 'type': UNPROCESSED}, {'flag_value': EngineType.PRO, 'type': UNPROCESSED}, [], None), ({'flag_value': EngineType.OSS, 'type': UNPROCESSED}, {'flag_value': EngineType.PRO, 'type': UNPROCESSED}, ['--opt1'], EngineType.OSS), ({'flag_value': EngineType.OSS, 'type': UNPROCESSED}, {'flag_value': EngineType.PRO, 'type': UNPROCESSED}, ['--opt2'], EngineType.PRO), ({'flag_value': Class1, 'default': True}, {'flag_value': Class2}, [], Class1), ({'flag_value': Class1, 'default': True}, {'flag_value': Class2}, ['--opt1'], Class1), ({'flag_value': Class1, 'default': True}, {'flag_value': Class2}, ['--opt2'], Class2), ({'flag_value': Class1, 'default': 'True'}, {'flag_value': Class2}, [], 'True'), ({'flag_value': Class1, 'default': None}, {'flag_value': Class2}, [], None), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': True}, {'flag_value': Class2, 'type': UNPROCESSED}, [], Class1), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': True}, {'flag_value': Class2, 'type': UNPROCESSED}, ['--opt1'], Class1), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': True}, {'flag_value': Class2, 'type': UNPROCESSED}, ['--opt2'], Class2), ({'flag_value': Class1, 'default': Class1}, {'flag_value': Class2}, [], re.compile('<test_options.Class1 object at 0x[0-9A-Fa-f]+>')), ({'flag_value': Class1, 'default': Class2}, {'flag_value': Class2}, [], re.compile('<test_options.Class2 object at 0x[0-9A-Fa-f]+>')), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': Class1}, {'flag_value': Class2, 'type': UNPROCESSED}, [], re.compile('<test_options.Class1 object at 0x[0-9A-Fa-f]+>')), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': Class2}, {'flag_value': Class2, 'type': UNPROCESSED}, [], re.compile('<test_options.Class2 object at 0x[0-9A-Fa-f]+>')), ({'flag_value': 1, 'default': True}, {'flag_value': '1'}, [], 1), ({'flag_value': 1, 'type': int, 'default': True}, {'flag_value': '1', 'type': int}, [], 1)])
def test_custom_type_flag_value_dual_options(runner, opt1_params, opt2_params, args, expected):

    @click.command()
    @click.option('--opt1', 'dual_option', **opt1_params)
    @click.option('--opt2', 'dual_option', **opt2_params)
    def cli(dual_option):
        click.echo(repr(dual_option), nl=False)
    result = runner.invoke(cli, args)
    if isinstance(expected, re.Pattern):
        assert re.match(expected, result.output)
    else:
        assert result.output == repr(expected)
    _tm.obs(260215, ())

@pytest.mark.parametrize(('opt_params', 'args', 'expected'), [({'flag_value': Class1, 'type': UNPROCESSED, 'default': True}, [], Class1), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': True}, ['--opt'], Class1), ({'flag_value': Class1, 'default': True}, [], Class1), ({'flag_value': Class1, 'default': True}, ['--opt'], Class1), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': Class1}, [], re.compile('<test_options.Class1 object at 0x[0-9A-Fa-f]+>')), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': Class2}, [], re.compile('<test_options.Class2 object at 0x[0-9A-Fa-f]+>')), ({'flag_value': 'upper', 'default': True}, [], 'upper'), ({'flag_value': 'upper', 'default': True}, ['--opt'], 'upper')])
def test_callable_flag_value_not_instantiated(runner, opt_params, args, expected):

    @click.command()
    @click.option('--opt', 'value', **opt_params)
    def cli(value):
        click.echo(repr(value), nl=False)
    result = runner.invoke(cli, args)
    _tm.obs(260216, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    if isinstance(expected, re.Pattern):
        assert re.match(expected, result.output)
    else:
        assert result.output == repr(expected)
    _tm.obs(260217, ())

def test_callable_flag_value_default_map(runner):

    @click.command()
    @click.option('--opt', 'value', flag_value=Class1, type=UNPROCESSED, default=True)
    def cli(value):
        click.echo(repr(value), nl=False)
    result = runner.invoke(cli, [], default_map={'value': 'from-map'})
    _tm.obs(260218, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, [], default_map={'value': lambda: 'lazy-map'})
    _tm.obs(260219, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['--opt'])
    assert result.output == repr(Class1)
    _tm.obs(260220, ())

def test_callable_flag_value_show_default(runner):

    @click.command()
    @click.option('--opt', 'value', flag_value=Class1, type=UNPROCESSED, default=True, show_default=True)
    def cli(value):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(260221, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260222, ())

@pytest.mark.parametrize(('opt_params', 'expected_default_attr', 'expected_get_default'), [({'flag_value': Class1, 'type': UNPROCESSED, 'default': True}, True, Class1), ({'flag_value': 'upper', 'default': True}, True, 'upper'), ({'flag_value': Class1, 'type': UNPROCESSED, 'default': 'custom'}, 'custom', 'custom'), ({'flag_value': Class1, 'type': UNPROCESSED}, UNSET, UNSET)])
def test_callable_flag_value_get_default_override(runner, opt_params, expected_default_attr, expected_get_default):

    @click.command()
    @click.option('--opt', 'value', **opt_params)
    def cli(value):
        pass
    opt = cli.params[0]
    assert opt.default is expected_default_attr
    ctx = click.Context(cli)
    assert opt.get_default(ctx, call=True) is expected_get_default
    _tm.obs(260223, ())

def test_flag_value_not_stringified_for_custom_types(runner):

    @click.command()
    @click.option('--cls1', 'config_cls', flag_value=Class1, default=True)
    @click.option('--cls2', 'config_cls', flag_value=Class2)
    def cli(config_cls):
        click.echo(repr(config_cls), nl=False)
    result = runner.invoke(cli, [])
    _tm.obs(260224, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(Class1)
    result = runner.invoke(cli, ['--cls1'])
    _tm.obs(260225, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(Class1)
    result = runner.invoke(cli, ['--cls2'])
    _tm.obs(260226, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(Class2)

    @click.command()
    @click.option('--oss', 'engine', flag_value=EngineType.OSS, default=True)
    @click.option('--pro', 'engine', flag_value=EngineType.PRO)
    def cli2(engine):
        click.echo(repr(engine), nl=False)
    result = runner.invoke(cli2, [])
    _tm.obs(260227, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(EngineType.OSS)
    result = runner.invoke(cli2, ['--pro'])
    _tm.obs(260228, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(EngineType.PRO)
    _tm.obs(260229, ())

@pytest.mark.parametrize(('container_type', 'flag_value', 'default', 'default_output', 'flag_output'), [(set, set(), {'git'}, "{'git'}", 'set()'), (frozenset, frozenset(), frozenset(['git']), "frozenset({'git'})", 'frozenset()'), (dict, dict(), {'git': True}, "{'git': True}", '{}')])
def test_custom_type_container_flag_value(runner, container_type, flag_value, default, default_output, flag_output):

    @click.command()
    @click.option('--without-scm-ignore-files', 'scm_ignore_files', is_flag=True, type=container_type, flag_value=flag_value, default=default)
    def rcli(scm_ignore_files):
        click.echo(repr(scm_ignore_files), nl=False)
    result = runner.invoke(rcli)
    _tm.obs(260230, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(rcli, ['--without-scm-ignore-files'])
    _tm.obs(260231, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260232, ())

@pytest.mark.parametrize(('default', 'args', 'expected'), [(None, [], None), (None, ['--flag'], True), (None, ['--no-flag'], False), (True, [], True), (True, ['--flag'], True), (True, ['--no-flag'], False)])
def test_bool_flag_pair_default(runner, default, args, expected):

    @click.command()
    @click.option('--flag/--no-flag', default=default)
    def cli(flag):
        click.echo(repr(flag), nl=False)
    result = runner.invoke(cli, args)
    _tm.obs(260233, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260234, ())

@pytest.mark.parametrize(('opts', 'args', 'expected'), [pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': True})], [], True, id='explicit-default-inner-no-args'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': True})], ['--with-xyz'], True, id='explicit-default-inner-with-only'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': True})], ['--without-xyz'], False, id='explicit-default-inner-without-only'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': True})], ['--with-xyz', '--without-xyz'], False, id='explicit-default-inner-with-then-without'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': True})], ['--without-xyz', '--with-xyz'], True, id='explicit-default-inner-without-then-with'), pytest.param([('--with-xyz', {'flag_value': True, 'default': True}), ('--without-xyz', {'flag_value': False})], [], True, id='explicit-default-outer-no-args'), pytest.param([('--with-xyz', {'flag_value': True, 'default': True}), ('--without-xyz', {'flag_value': False})], ['--without-xyz'], False, id='explicit-default-outer-cmdline-overrides'), pytest.param([('--with-xyz', {'flag_value': True}), ('--without-xyz', {'flag_value': False, 'default': False})], [], False, id='explicit-default-false-on-negative'), pytest.param([('--with-xyz', {'flag_value': True}), ('--without-xyz', {'flag_value': False, 'default': True})], [], True, id='explicit-default-true-on-negative'), pytest.param([('--with-xyz', {'flag_value': True, 'default': True}), ('--without-xyz', {'flag_value': False, 'default': False})], [], False, id='both-explicit-defaults-last-wins'), pytest.param([('--without-xyz', {'flag_value': False, 'default': False}), ('--with-xyz', {'flag_value': True, 'default': True})], [], True, id='both-explicit-defaults-last-wins-swapped'), pytest.param([('--with-xyz', {'flag_value': True}), ('--without-xyz', {'flag_value': False})], [], False, id='both-auto-defaults-positive-first'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True})], [], False, id='both-auto-defaults-negative-first'), pytest.param([('--with-xyz', {'flag_value': True, 'default': False}), ('--without-xyz', {'flag_value': False})], [], False, id='explicit-default-matches-auto-still-wins'), pytest.param([('--auto-a', {'flag_value': True}), ('--explicit', {'flag_value': False, 'default': False}), ('--auto-b', {'flag_value': True})], [], False, id='three-flags-explicit-in-middle'), pytest.param([('--auto-a', {'flag_value': True}), ('--auto-b', {'flag_value': False}), ('--explicit', {'flag_value': True, 'default': True})], [], True, id='three-flags-explicit-last'), pytest.param([('--explicit', {'flag_value': False, 'default': False}), ('--auto-a', {'flag_value': True}), ('--auto-b', {'flag_value': True})], [], False, id='three-flags-explicit-first'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': None})], [], None, id='explicit-default-none-three-state'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': None})], ['--with-xyz'], True, id='explicit-default-none-three-state-with'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': None})], ['--without-xyz'], False, id='explicit-default-none-three-state-without'), pytest.param([('--with-xyz', {'flag_value': True, 'default': True}), ('--without-xyz', {'flag_value': False})], ['--without-xyz'], False, id='cmdline-beats-explicit-default'), pytest.param([('--without-xyz', {'flag_value': False, 'default': False}), ('--with-xyz', {'flag_value': True})], ['--with-xyz'], True, id='cmdline-beats-explicit-default-symmetric')])
def test_bool_flag_group_competition(runner, opts, args, expected):

    @click.command()
    def cli(enable_xyz):
        click.echo(repr(enable_xyz), nl=False)
    for opt_name, opt_kwargs in opts:
        cli = click.option(opt_name, 'enable_xyz', **opt_kwargs)(cli)
    result = runner.invoke(cli, args)
    _tm.obs(260235, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260236, ())

@pytest.mark.parametrize(('envvar_value', 'args', 'expected'), [('1', [], True), ('0', [], False), ('0', ['--with-xyz'], True), ('1', ['--without-xyz'], False)])
def test_bool_flag_group_competition_with_envvar(runner, monkeypatch, envvar_value, args, expected):
    monkeypatch.setenv('XYZ', envvar_value)

    @click.command()
    @click.option('--without-xyz', 'enable_xyz', flag_value=False)
    @click.option('--with-xyz', 'enable_xyz', flag_value=True, default=False, envvar='XYZ')
    def cli(enable_xyz):
        click.echo(repr(enable_xyz), nl=False)
    result = runner.invoke(cli, args)
    _tm.obs(260237, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260238, ())

@pytest.mark.parametrize(('default_map', 'args', 'expected'), [({'enable_xyz': True}, [], True), ({'enable_xyz': False}, [], False), ({'enable_xyz': False}, ['--with-xyz'], True), ({'enable_xyz': True}, ['--without-xyz'], False)])
def test_bool_flag_group_competition_with_default_map(runner, default_map, args, expected):

    @click.command()
    @click.option('--without-xyz', 'enable_xyz', flag_value=False)
    @click.option('--with-xyz', 'enable_xyz', flag_value=True, default=True)
    def cli(enable_xyz):
        click.echo(repr(enable_xyz), nl=False)
    result = runner.invoke(cli, args, default_map=default_map)
    _tm.obs(260239, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260240, ())

@pytest.mark.parametrize(('opts', 'args', 'invoke_kwargs', 'expected_value', 'expected_source'), [pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': True})], [], {}, True, 'DEFAULT', id='explicit-default-wins'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': True})], ['--without-xyz'], {}, False, 'COMMANDLINE', id='cmdline-wins'), pytest.param([('--without-xyz', {'flag_value': False}), ('--with-xyz', {'flag_value': True, 'default': True})], ['--without-xyz'], {'default_map': {'enable_xyz': True}}, False, 'COMMANDLINE', id='loser-default-map-restores-winner-source')])
def test_bool_flag_group_parameter_source(runner, opts, args, invoke_kwargs, expected_value, expected_source):

    @click.command()
    @click.pass_context
    def cli(ctx, enable_xyz):
        source = ctx.get_parameter_source('enable_xyz')
        click.echo(f'value={enable_xyz!r} source={source.name}')
    for opt_name, opt_kwargs in opts:
        cli = click.option(opt_name, 'enable_xyz', **opt_kwargs)(cli)
    result = runner.invoke(cli, args, **invoke_kwargs)
    _tm.obs(260241, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260242, ())

@pytest.mark.parametrize(('opts', 'args', 'expected'), [pytest.param([('--upper', {'flag_value': 'upper', 'default': True}), ('--lower', {'flag_value': 'lower'})], [], 'upper', id='string-default-true-substitutes-to-flag-value'), pytest.param([('--upper', {'flag_value': 'upper', 'default': True}), ('--lower', {'flag_value': 'lower'})], ['--upper'], 'upper', id='string-default-true-cmdline-positive'), pytest.param([('--upper', {'flag_value': 'upper', 'default': True}), ('--lower', {'flag_value': 'lower'})], ['--lower'], 'lower', id='string-default-true-cmdline-overrides'), pytest.param([('--upper', {'flag_value': 'upper', 'default': 'lower'}), ('--lower', {'flag_value': 'lower'})], [], 'lower', id='string-explicit-default-wins-over-absent'), pytest.param([('--upper', {'flag_value': 'upper'}), ('--lower', {'flag_value': 'lower', 'default': 'upper'})], [], 'upper', id='string-explicit-default-wins-from-second-position'), pytest.param([('--empty', {'flag_value': '', 'default': True}), ('--filled', {'flag_value': 'filled'})], [], '', id='empty-string-flag-value-default-true'), pytest.param([('--empty', {'flag_value': '', 'default': True}), ('--filled', {'flag_value': 'filled'})], ['--empty'], '', id='empty-string-flag-value-cmdline'), pytest.param([('--upper', {'flag_value': 'upper', 'default': ''}), ('--lower', {'flag_value': 'lower'})], [], '', id='empty-string-explicit-default'), pytest.param([('--none', {'flag_value': None, 'default': 'fallback'}), ('--other', {'flag_value': 'other'})], [], 'fallback', id='none-flag-value-default-fallback'), pytest.param([('--none', {'flag_value': None, 'default': 'fallback'}), ('--other', {'flag_value': 'other'})], ['--none'], None, id='none-flag-value-cmdline-passes-none'), pytest.param([('--none', {'flag_value': None, 'default': 'fallback'}), ('--other', {'flag_value': 'other'})], ['--other'], 'other', id='none-flag-value-cmdline-passes-other'), pytest.param([('--upper', {'flag_value': 'upper', 'default': None}), ('--lower', {'flag_value': 'lower'})], [], None, id='explicit-default-none-three-state'), pytest.param([('--upper', {'flag_value': 'upper', 'default': None}), ('--lower', {'flag_value': 'lower'})], ['--upper'], 'upper', id='explicit-default-none-cmdline-upper'), pytest.param([('--upper', {'flag_value': 'upper', 'default': None}), ('--lower', {'flag_value': 'lower'})], ['--lower'], 'lower', id='explicit-default-none-cmdline-lower'), pytest.param([('--upper', {'flag_value': 'upper', 'default': UNSET}), ('--lower', {'flag_value': 'lower', 'default': 'lower'})], [], 'lower', id='unset-default-equivalent-to-absent'), pytest.param([('--upper', {'flag_value': 'upper', 'default': UNSET}), ('--lower', {'flag_value': 'lower', 'default': 'lower'})], ['--upper'], 'upper', id='unset-default-cmdline-still-works'), pytest.param([('--upper', {'flag_value': 'upper'}), ('--lower', {'flag_value': 'lower'})], [], None, id='non-boolean-no-defaults-resolves-to-none'), pytest.param([('--upper', {'flag_value': 'upper'}), ('--lower', {'flag_value': 'lower'})], ['--upper'], 'upper', id='non-boolean-no-defaults-cmdline-still-works'), pytest.param([('--upper', {'flag_value': 'upper'}), ('--mixed', {'flag_value': 'MiXeD', 'default': 'MiXeD'}), ('--lower', {'flag_value': 'lower'})], [], 'MiXeD', id='three-flags-explicit-default-in-middle'), pytest.param([('--upper', {'flag_value': 'upper'}), ('--lower', {'flag_value': 'lower'}), ('--default-choice', {'flag_value': 'chosen', 'default': True})], [], 'chosen', id='three-flags-default-true-substitution-last'), pytest.param([('--upper', {'flag_value': 'upper', 'default': 'first'}), ('--lower', {'flag_value': 'lower', 'default': 'second'})], [], 'second', id='both-explicit-defaults-string-last-wins'), pytest.param([('--bool-flag', {'flag_value': True, 'default': False}), ('--str-flag', {'flag_value': 'named', 'default': 'explicit'})], [], 'explicit', id='mixed-bool-and-string-last-wins'), pytest.param([('--str-flag', {'flag_value': 'named', 'default': 'explicit'}), ('--bool-flag', {'flag_value': True, 'default': False})], [], False, id='mixed-bool-and-string-last-wins-swapped'), pytest.param([('--upper', {'flag_value': 'upper', 'default': True}), ('--blank', {'flag_value': 'blank', 'default': ''})], [], '', id='default-true-vs-empty-string-last-wins'), pytest.param([('--blank', {'flag_value': 'blank', 'default': ''}), ('--upper', {'flag_value': 'upper', 'default': True})], [], 'upper', id='default-true-vs-empty-string-last-wins-swapped')])
def test_flag_group_competition_non_boolean(runner, opts, args, expected):

    @click.command()
    def cli(case):
        click.echo(repr(case), nl=False)
    for opt_name, opt_kwargs in opts:
        cli = click.option(opt_name, 'case', **opt_kwargs)(cli)
    result = runner.invoke(cli, args)
    _tm.obs(260243, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260244, ())

@pytest.mark.parametrize(('default_a', 'default_b', 'args', 'expected'), [(UNSET, UNSET, [], False), (UNSET, True, [], True), (True, UNSET, [], True), (UNSET, False, [], False), (False, UNSET, [], False), (None, UNSET, [], None), (UNSET, None, [], None), (None, True, [], None), (True, None, [], True)])
def test_flag_group_unset_vs_none_vs_explicit(runner, default_a, default_b, args, expected):
    a_kwargs = {'flag_value': True}
    if default_a is not UNSET:
        a_kwargs['default'] = default_a
    elif default_a is UNSET:
        a_kwargs['default'] = UNSET
    b_kwargs = {'flag_value': False}
    if default_b is not UNSET:
        b_kwargs['default'] = default_b
    elif default_b is UNSET:
        b_kwargs['default'] = UNSET

    @click.command()
    @click.option('--b', 'state', **b_kwargs)
    @click.option('--a', 'state', **a_kwargs)
    def cli(state):
        click.echo(repr(state), nl=False)
    result = runner.invoke(cli, args)
    _tm.obs(260245, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260246, ())

def test_flag_group_competition_duplicate_option_name(runner):

    @click.command()
    @click.option('--xyz', default='first')
    @click.option('--xyz', default='second')
    def cli(xyz):
        click.echo(repr(xyz), nl=False)
    with pytest.warns(UserWarning, match='used more than once'):
        runner.invoke(cli, [])
    _tm.obs(260247, ())

def test_argument_sharing_param_name_warning(runner):

    @click.command()
    @click.option('--foo', 'target')
    @click.argument('target')
    def cli(target):
        click.echo(target, nl=False)
    with pytest.warns(UserWarning, match="'target' is used by an argument"):
        result = runner.invoke(cli, ['--foo', 'from_option', 'from_argument'])
    _tm.obs(260248, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260249, ())

def test_options_sharing_name_no_warning(runner):

    @click.command()
    @click.option('--upper', 'transformation', flag_value='upper')
    @click.option('--lower', 'transformation', flag_value='lower')
    def cli(transformation):
        click.echo(transformation, nl=False)
    result = runner.invoke(cli, ['--upper'])
    _tm.obs(260250, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260251, ())

@pytest.mark.parametrize(('args', 'expected'), [(['--with-xyz', '--with-xyz'], True), (['--without-xyz', '--without-xyz'], False), (['--with-xyz', '--without-xyz', '--with-xyz'], True), (['--without-xyz', '--with-xyz', '--without-xyz'], False)])
def test_flag_group_competition_repeated_cmdline(runner, args, expected):

    @click.command()
    @click.option('--without-xyz', 'enable_xyz', flag_value=False)
    @click.option('--with-xyz', 'enable_xyz', flag_value=True, default=True)
    def cli(enable_xyz):
        click.echo(repr(enable_xyz), nl=False)
    result = runner.invoke(cli, args)
    _tm.obs(260252, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260253, ())

@pytest.mark.parametrize(('opts', 'args', 'expected'), [pytest.param([('--a', {'flag_value': 'a'}), ('--b', {'flag_value': 'b'}), ('--c', {'flag_value': 'c'}), ('--d', {'flag_value': 'd'})], [], None, id='four-flags-no-defaults-resolves-to-none'), pytest.param([('--a', {'flag_value': 'a'}), ('--b', {'flag_value': 'b', 'default': 'from-b'}), ('--c', {'flag_value': 'c'}), ('--d', {'flag_value': 'd'})], [], 'from-b', id='four-flags-only-second-explicit-wins'), pytest.param([('--a', {'flag_value': 'a'}), ('--b', {'flag_value': 'b', 'default': 'from-b'}), ('--c', {'flag_value': 'c'}), ('--d', {'flag_value': 'd', 'default': 'from-d'})], [], 'from-d', id='four-flags-two-explicit-last-wins'), pytest.param([('--a', {'flag_value': 'a'}), ('--b', {'flag_value': 'b'}), ('--c', {'flag_value': 'c'}), ('--d', {'flag_value': 'd'})], ['--c'], 'c', id='four-flags-cmdline-beats-everything')])
def test_flag_group_competition_four_flags(runner, opts, args, expected):

    @click.command()
    def cli(case):
        click.echo(repr(case), nl=False)
    for opt_name, opt_kwargs in opts:
        cli = click.option(opt_name, 'case', **opt_kwargs)(cli)
    result = runner.invoke(cli, args)
    _tm.obs(260254, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260255, ())

@pytest.mark.parametrize(('env', 'default_map', 'args', 'expected'), [pytest.param({'AUTO_ENABLE_XYZ': '1'}, None, [], True, id='auto-envvar-prefix-beats-default'), pytest.param({'AUTO_ENABLE_XYZ': '1'}, None, ['--without-xyz'], False, id='auto-envvar-prefix-loses-to-cmdline'), pytest.param({}, {'enable_xyz': UNSET}, [], True, id='unset-default-map-falls-through-to-explicit-default'), pytest.param({}, {'enable_xyz': False}, [], False, id='real-default-map-beats-explicit-default')])
def test_flag_group_competition_envvar_prefix_and_unset_default_map(runner, monkeypatch, env, default_map, args, expected):
    for name, value in env.items():
        monkeypatch.setenv(name, value)

    @click.command()
    @click.option('--without-xyz', 'enable_xyz', flag_value=False)
    @click.option('--with-xyz', 'enable_xyz', flag_value=True, default=True)
    def cli(enable_xyz):
        click.echo(repr(enable_xyz), nl=False)
    invoke_kwargs = {'auto_envvar_prefix': 'AUTO'}
    if default_map is not None:
        invoke_kwargs['default_map'] = default_map
    result = runner.invoke(cli, args, **invoke_kwargs)
    _tm.obs(260256, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert result.output == repr(expected)
    _tm.obs(260257, ())

@pytest.mark.parametrize(('flag_type', 'args', 'expect_output'), [(str, [], 'Default\n'), (str, ['--theflag'], 'FlagValue\n'), (str, ['--theflag', 'value'], 'value\n'), (int, [], '0\n'), (int, ['--theflag'], '1\n'), (int, ['--theflag', '2'], '2\n')])
def test_flag_value_on_option_with_zero_or_one_args(flag_type, args, expect_output):
    if flag_type is str:
        flagopt = click.option('--theflag', type=str, is_flag=False, flag_value='FlagValue', default='Default')
    elif flag_type is int:
        flagopt = click.option('--theflag', type=int, is_flag=False, flag_value=1, default=0)
    else:
        raise NotImplementedError(flag_type)

    @click.command()
    @flagopt
    def cmd(theflag):
        click.echo(theflag)
    runner = CliRunner()
    result = runner.invoke(cmd, args)
    _tm.obs(260258, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(260259, ())
