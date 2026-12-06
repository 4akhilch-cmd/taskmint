import _taskmint_obs as _tm
import sys
from unittest import mock
import pytest
import click
from click._utils import UNSET

def test_nargs_star(runner):

    @click.command()
    @click.argument('src', nargs=-1)
    @click.argument('dst')
    def copy(src, dst):
        click.echo(f"src={'|'.join(src)}")
        click.echo(f'dst={dst}')
    result = runner.invoke(copy, ['foo.txt', 'bar.txt', 'dir'])
    assert not result.exception
    _tm.obs(110000, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110001, ())

def test_nargs_tup(runner):

    @click.command()
    @click.argument('name', nargs=1)
    @click.argument('point', nargs=2, type=click.INT)
    def copy(name, point):
        click.echo(f'name={name}')
        x, y = point
        click.echo(f'point={x}/{y}')
    result = runner.invoke(copy, ['peter', '1', '2'])
    assert not result.exception
    _tm.obs(110002, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110003, ())

@pytest.mark.parametrize('opts', [dict(type=(str, int)), dict(type=click.Tuple([str, int])), dict(nargs=2, type=click.Tuple([str, int])), dict(nargs=2, type=(str, int))])
def test_nargs_tup_composite(runner, opts):

    @click.command()
    @click.argument('item', **opts)
    def copy(item):
        name, id = item
        click.echo(f'name={name} id={id:d}')
    result = runner.invoke(copy, ['peter', '1'])
    _tm.obs(110004, (result.exception, result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110005, ())

def test_nargs_mismatch_with_tuple_type():
    with _tm.raises(110006):

        @click.command()
        @click.argument('test', type=(str, int), nargs=3)
        def cli(_):
            pass
    _tm.obs(110007, ())

def test_nargs_err(runner):

    @click.command()
    @click.argument('x')
    def copy(x):
        click.echo(x)
    result = runner.invoke(copy, ['foo'])
    assert not result.exception
    _tm.obs(110008, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(copy, ['foo', 'bar'])
    _tm.obs(110009, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110010, ())

def test_bytes_args(runner, monkeypatch):

    @click.command()
    @click.argument('arg')
    def from_bytes(arg):
        assert isinstance(arg, str), 'UTF-8 encoded argument should be implicitly converted to Unicode'
    monkeypatch.setattr(sys, 'getfilesystemencoding', lambda: 'utf-8')
    monkeypatch.setattr(sys, 'getdefaultencoding', lambda: 'utf-8')
    stdin = mock.Mock(wraps=sys.stdin)
    stdin.encoding = 'utf-8'
    monkeypatch.setattr(sys, 'stdin', stdin)
    runner.invoke(from_bytes, ['Something outside of ASCII range: 林'.encode()], catch_exceptions=False)
    _tm.obs(110011, ())

def test_file_args(runner, tmp_path):

    @click.command()
    @click.argument('input', type=click.File('rb'))
    @click.argument('output', type=click.File('wb'))
    def inout(input, output):
        while True:
            chunk = input.read(1024)
            if not chunk:
                break
            output.write(chunk)
    hello = tmp_path / 'hello.txt'
    result = runner.invoke(inout, ['-', str(hello)], input='Hey!')
    _tm.obs(110012, (hello.read_bytes(), result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(inout, [str(hello), '-'])
    _tm.obs(110013, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110014, ())

def test_path_allow_dash(runner):

    @click.command()
    @click.argument('input', type=click.Path(allow_dash=True))
    def foo(input):
        click.echo(input)
    result = runner.invoke(foo, ['-'])
    _tm.obs(110015, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110016, ())

def test_file_atomics(runner, tmp_path):

    @click.command()
    @click.argument('output', type=click.File('wb', atomic=True))
    def inout(output):
        output.write(b'Foo bar baz\n')
        output.flush()
        with open(output.name, 'rb') as f:
            old_content = f.read()
            _tm.obs(110017, (old_content,))
    foo = tmp_path / 'foo.txt'
    foo.write_bytes(b'OLD\n')
    result = runner.invoke(inout, [str(foo)], input='Hey!', catch_exceptions=False)
    _tm.obs(110018, (foo.read_bytes(), result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110019, ())

def test_stdout_default(runner):

    @click.command()
    @click.argument('output', type=click.File('w'), default='-')
    def inout(output):
        output.write('Foo bar baz\n')
        output.flush()
    result = runner.invoke(inout, [])
    assert not result.exception
    _tm.obs(110020, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    assert not result.stderr
    _tm.obs(110021, ())

@pytest.mark.parametrize(('nargs', 'value', 'expect'), [(2, '', None), (2, 'a', 'Takes 2 values but 1 was given.'), (2, 'a b', ('a', 'b')), (2, 'a b c', 'Takes 2 values but 3 were given.'), (-1, 'a b c', ('a', 'b', 'c')), (-1, '', ())])
def test_nargs_envvar(runner, nargs, value, expect):
    if nargs == -1:
        param = click.argument('arg', envvar='X', nargs=nargs)
    else:
        param = click.option('--arg', envvar='X', nargs=nargs)

    @click.command()
    @param
    def cmd(arg):
        return arg
    result = runner.invoke(cmd, env={'X': value}, standalone_mode=False)
    if isinstance(expect, str):
        assert isinstance(result.exception, click.BadParameter)
        _tm.obs(110022, (result.exception.format_message(),))
    else:
        _tm.obs(110023, (result.return_value,))
    _tm.obs(110024, ())

def test_nargs_envvar_only_if_values_empty(runner):

    @click.command()
    @click.argument('arg', envvar='X', nargs=-1)
    def cli(arg):
        return arg
    result = runner.invoke(cli, ['a', 'b'], standalone_mode=False)
    _tm.obs(110025, (result.return_value,))
    result = runner.invoke(cli, env={'X': 'a'}, standalone_mode=False)
    _tm.obs(110026, (result.return_value,))
    _tm.obs(110027, ())

def test_empty_nargs(runner):

    @click.command()
    @click.argument('arg', nargs=-1)
    def cmd(arg):
        click.echo(f"arg:{'|'.join(arg)}")
    result = runner.invoke(cmd, [])
    _tm.obs(110028, (result.exit_code, result.output, result.output.splitlines(), result.stdout))

    @click.command()
    @click.argument('arg', nargs=-1, required=True)
    def cmd2(arg):
        click.echo(f"arg:{'|'.join(arg)}")
    result = runner.invoke(cmd2, [])
    _tm.obs(110029, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110030, ())

def test_missing_arg(runner):

    @click.command()
    @click.argument('arg')
    def cmd(arg):
        click.echo(f'arg:{arg}')
    result = runner.invoke(cmd, [])
    _tm.obs(110031, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110032, ())

@pytest.mark.parametrize(('value', 'expect_missing', 'processed_value'), [('', False, ''), ('  ', False, '  '), ('foo', False, 'foo'), ('12', False, '12'), (12, False, '12'), (12.1, False, '12.1'), (list(), False, '[]'), (tuple(), False, '()'), (set(), False, 'set()'), (frozenset(), False, 'frozenset()'), (dict(), False, '{}'), (None, False, None), (UNSET, True, None)])
def test_required_argument(value, expect_missing, processed_value):
    ctx = click.Context(click.Command(''))
    argument = click.Argument(['a'], required=True)
    if expect_missing:
        with _tm.raises(110033) as excinfo:
            argument.process_value(ctx, value)
        _tm.obs(110034, (str(excinfo.value),))
    else:
        value = argument.process_value(ctx, value)
        assert value == processed_value
    _tm.obs(110035, ())

def test_implicit_non_required(runner):

    @click.command()
    @click.argument('f', default='test')
    def cli(f):
        click.echo(f)
    result = runner.invoke(cli, [])
    _tm.obs(110036, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110037, ())

def test_argument_help(runner):

    @click.command()
    @click.argument('name', help='The name to print')
    @click.option('--count', default=1, help='number of greetings')
    def cli(name, count):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110038, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110039, ())

def test_argument_help_options_only_no_arguments_section(runner):

    @click.command()
    @click.option('--count', default=1, help='number of greetings')
    def cli(count):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110040, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110041, ())

def test_argument_help_lists_undocumented_arguments(runner):

    @click.command()
    @click.argument('src', help='Source path')
    @click.argument('dst')
    @click.argument('extra', nargs=-1)
    def cli(src, dst, extra):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110042, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    lines = result.output.splitlines()
    start = lines.index('Positional arguments:')
    _tm.obs(110043, (lines, start))
    _tm.obs(110044, ())

def test_argument_help_undocumented_arguments_only_no_section(runner):

    @click.command()
    @click.argument('src')
    @click.argument('dst')
    def cli(src, dst):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110045, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110046, ())

def test_argument_help_deprecated_without_help_lists_all(runner):

    @click.command()
    @click.argument('src', required=False, deprecated=True)
    @click.argument('dst')
    def cli(src, dst):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110047, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    lines = result.output.splitlines()
    start = lines.index('Positional arguments:')
    _tm.obs(110048, (lines, start))
    _tm.obs(110049, ())

def test_argument_help_empty_string_lists_all(runner):

    @click.command()
    @click.argument('src', help='')
    @click.argument('dst')
    def cli(src, dst):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110050, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    lines = result.output.splitlines()
    start = lines.index('Positional arguments:')
    _tm.obs(110051, (lines, start))
    _tm.obs(110052, ())

@pytest.mark.parametrize(('help_text', 'expected'), [pytest.param(None, ('SRC', ''), id='None'), pytest.param('', ('SRC', ''), id='empty'), pytest.param('Source path', ('SRC', 'Source path'), id='documented')])
def test_argument_get_help_record_never_none(help_text, expected):
    arg = click.Argument(['src'], help=help_text)
    ctx = click.Context(click.Command('cli'))
    _tm.obs(110053, (arg.get_help_record(ctx),))
    _tm.obs(110054, ())

def test_argument_help_optional_metavar(runner):

    @click.command()
    @click.argument('name', required=False, default='', help='The name to print')
    def cli(name):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110055, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110056, ())

def test_deprecated_usage(runner):

    @click.command()
    @click.argument('f', required=False, deprecated=True)
    def cli(f):
        click.echo(f)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110057, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110058, ())

@pytest.mark.parametrize(('kwargs', 'expected'), [({}, 'FOO'), ({'required': True}, 'FOO'), ({'required': False}, '[FOO]'), ({'default': 'x'}, '[FOO]'), ({'nargs': -1}, '[FOO]...'), ({'nargs': -1, 'required': True}, 'FOO...'), ({'nargs': 2}, 'FOO...'), ({'nargs': 2, 'required': False}, '[FOO]...')])
def test_argument_metavar_marks_optional(runner, kwargs, expected):

    @click.command()
    @click.argument('foo', **kwargs)
    def cli(foo):
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110059, (result.output.splitlines()[0], result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110060, ())

@pytest.mark.parametrize(('deprecated', 'expected_label'), [(True, '(DEPRECATED)'), ('use g instead', '(DEPRECATED: use g instead)')])
def test_deprecated_usage_help_record(runner, deprecated, expected_label):

    @click.command()
    @click.argument('f', required=False, deprecated=deprecated, help='path to the file')
    def cli(f):
        click.echo(f)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110061, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110062, ())

def test_deprecated_usage_help_record_without_help(runner):

    @click.command()
    @click.argument('f', required=False, deprecated=True)
    def cli(f):
        click.echo(f)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(110063, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110064, ())

@pytest.mark.parametrize(('deprecated', 'expected'), [(True, '(DEPRECATED)'), ('USE B INSTEAD', '(DEPRECATED: USE B INSTEAD)')])
@pytest.mark.parametrize('help_text', ['', None])
def test_deprecated_empty_help_no_leading_space(help_text, deprecated, expected):
    arg = click.Argument(['foo'], required=False, help=help_text, deprecated=deprecated)
    ctx = click.Context(click.Command('cli'))
    _tm.obs(110065, (arg.get_help_record(ctx)[1],))
    _tm.obs(110066, ())

@pytest.mark.parametrize('deprecated', [True, 'USE B INSTEAD'])
def test_deprecated_warning(runner, deprecated):

    @click.command()
    @click.argument('my-argument', required=False, deprecated=deprecated, default='default argument')
    def cli(my_argument: str):
        click.echo(f'{my_argument}')
    result = runner.invoke(cli, [])
    _tm.obs(110067, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['hello'])
    _tm.obs(110068, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    if isinstance(deprecated, str):
        _tm.obs(110069, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110070, ())

def test_deprecated_required(runner):
    with _tm.raises(110071):
        click.Argument(['a'], required=True, deprecated=True)
    _tm.obs(110072, ())

def test_eat_options(runner):

    @click.command()
    @click.option('-f')
    @click.argument('files', nargs=-1)
    def cmd(f, files):
        for filename in files:
            click.echo(filename)
        click.echo(f)
    result = runner.invoke(cmd, ['--', '-foo', 'bar'])
    _tm.obs(110073, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cmd, ['-f', '-x', '--', '-foo', 'bar'])
    _tm.obs(110074, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110075, ())

def test_nargs_star_ordering(runner):

    @click.command()
    @click.argument('a', nargs=-1)
    @click.argument('b')
    @click.argument('c')
    def cmd(a, b, c):
        for arg in (a, b, c):
            click.echo(arg)
    result = runner.invoke(cmd, ['a', 'b', 'c'])
    _tm.obs(110076, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110077, ())

def test_nargs_specified_plus_star_ordering(runner):

    @click.command()
    @click.argument('a', nargs=-1)
    @click.argument('b')
    @click.argument('c', nargs=2)
    def cmd(a, b, c):
        for arg in (a, b, c):
            click.echo(arg)
    result = runner.invoke(cmd, ['a', 'b', 'c', 'd', 'e', 'f'])
    _tm.obs(110078, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110079, ())

@pytest.mark.parametrize(('argument_params', 'args', 'expected'), [[{'nargs': 2, 'default': (1, 2)}, [], (1, 2)], [{'nargs': 2, 'default': (1.1, 2.2)}, [], (1, 2)], [{'nargs': 2, 'default': ('1', '2')}, [], (1, 2)], [{'nargs': 2, 'default': (None, None)}, [], (None, None)], [{'nargs': 2, 'default': [1, 2]}, [], (1, 2)], [{'nargs': 2, 'default': {1, 2}}, [], (1, 2)], [{'nargs': 2, 'default': frozenset([1, 2])}, [], (1, 2)], [{'nargs': 2, 'default': {1: 'a', 2: 'b'}}, [], (1, 2)], [{'nargs': 2, 'default': None}, [], None], [{'nargs': 2, 'default': (1, 2)}, ['3', '4'], (3, 4)], [{'nargs': -1, 'default': [42]}, [], (42,)], [{'nargs': -1, 'default': None}, [], ()], [{'nargs': -1, 'default': {1, 2, 3, 4, 5}}, [], (1, 2, 3, 4, 5)]])
def test_good_defaults_for_nargs(runner, argument_params, args, expected):

    @click.command()
    @click.argument('a', type=int, **argument_params)
    def cmd(a):
        click.echo(repr(a), nl=False)
    result = runner.invoke(cmd, args)
    assert result.output == repr(expected)
    _tm.obs(110080, ())

@pytest.mark.parametrize(('default', 'message'), [['Yo', "Error: Invalid value for '[A]...': Value must be an iterable."], ['', "Error: Invalid value for '[A]...': Value must be an iterable."], [True, "Error: Invalid value for '[A]...': Value must be an iterable."], [False, "Error: Invalid value for '[A]...': Value must be an iterable."], [12, "Error: Invalid value for '[A]...': Value must be an iterable."], [7.9, "Error: Invalid value for '[A]...': Value must be an iterable."], [(), "Error: Invalid value for '[A]...': Takes 2 values but 0 were given."], [UNSET, "Error: Missing argument 'A...'."], [tuple(), "Error: Invalid value for '[A]...': Takes 2 values but 0 were given."], [(1,), "Error: Invalid value for '[A]...': Takes 2 values but 1 was given."], [(1, 2, 3), "Error: Invalid value for '[A]...': Takes 2 values but 3 were given."], [list(), "Error: Invalid value for '[A]...': Takes 2 values but 0 were given."], [[1], "Error: Invalid value for '[A]...': Takes 2 values but 1 was given."], [[1, 2, 3], "Error: Invalid value for '[A]...': Takes 2 values but 3 were given."], [set(), "Error: Invalid value for '[A]...': Takes 2 values but 0 were given."], [set([1]), "Error: Invalid value for '[A]...': Takes 2 values but 1 was given."], [set([1, 2, 3]), "Error: Invalid value for '[A]...': Takes 2 values but 3 were given."], [frozenset(), "Error: Invalid value for '[A]...': Takes 2 values but 0 were given."], [frozenset([1]), "Error: Invalid value for '[A]...': Takes 2 values but 1 was given."], [frozenset([1, 2, 3]), "Error: Invalid value for '[A]...': Takes 2 values but 3 were given."], [dict(), "Error: Invalid value for '[A]...': Takes 2 values but 0 were given."], [{1: 'a'}, "Error: Invalid value for '[A]...': Takes 2 values but 1 was given."], [{1: 'a', 2: 'b', 3: 'c'}, "Error: Invalid value for '[A]...': Takes 2 values but 3 were given."]])
def test_bad_defaults_for_nargs(runner, default, message):

    @click.command()
    @click.argument('a', nargs=2, type=int, default=default)
    def cmd(a):
        click.echo(repr(a))
    result = runner.invoke(cmd, [])
    _tm.obs(110081, (result.stderr,))
    _tm.obs(110082, ())

def test_multiple_param_decls_not_allowed(runner):
    with _tm.raises(110083):

        @click.command()
        @click.argument('x', click.Choice(['a', 'b']))
        def copy(x):
            click.echo(x)
    _tm.obs(110084, ())

def test_multiple_not_allowed():
    with _tm.raises(110085):
        click.Argument(['a'], multiple=True)
    _tm.obs(110086, ())

def test_subcommand_help(runner):

    @click.group()
    @click.argument('name')
    @click.argument('val')
    @click.option('--opt')
    @click.pass_context
    def cli(ctx, name, val, opt):
        ctx.obj = dict(name=name, val=val)

    @cli.command()
    @click.pass_obj
    def cmd(obj):
        click.echo(f"CMD for {obj['name']} with value {obj['val']}")
    result = runner.invoke(cli, ['foo', 'bar', 'cmd', '--help'])
    assert not result.exception
    _tm.obs(110087, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110088, ())

def test_nested_subcommand_help(runner):

    @click.group()
    @click.argument('arg1')
    @click.option('--opt1')
    def cli(arg1, opt1):
        pass

    @cli.group()
    @click.argument('arg2')
    @click.option('--opt2')
    def cmd(arg2, opt2):
        pass

    @cmd.command()
    def subcmd():
        click.echo('subcommand')
    result = runner.invoke(cli, ['arg1', 'cmd', 'arg2', 'subcmd', '--help'])
    assert not result.exception
    _tm.obs(110089, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110090, ())

def test_when_argument_decorator_is_used_multiple_times_cls_is_preserved():

    class CustomArgument(click.Argument):
        pass
    reusable_argument = click.argument('art', cls=CustomArgument)

    @click.command()
    @reusable_argument
    def foo(arg):
        pass

    @click.command()
    @reusable_argument
    def bar(arg):
        pass
    assert isinstance(foo.params[0], CustomArgument)
    assert isinstance(bar.params[0], CustomArgument)
    _tm.obs(110091, ())

@pytest.mark.parametrize('args_one,args_two', [(('aardvark',), ('aardvark',))])
def test_duplicate_names_warning(runner, args_one, args_two):

    @click.command()
    @click.argument(*args_one)
    @click.argument(*args_two)
    def cli(one, two):
        pass
    with pytest.warns(UserWarning):
        runner.invoke(cli, [])
    _tm.obs(110092, ())

@pytest.mark.parametrize(('argument_kwargs', 'pass_argv'), (({}, ['myvalue']), ({'nargs': -1}, []), ({'nargs': -1}, ['myvalue']), ({'default': None}, ['myvalue']), ({'required': False}, []), ({'required': False}, ['myvalue'])))
def test_argument_custom_class_can_override_type_cast_value_and_never_sees_unset(runner, argument_kwargs, pass_argv):

    class CustomArgument(click.Argument):

        def type_cast_value(self, ctx, value):
            assert value is not UNSET
            return value

    @click.command()
    @click.argument('myarg', **argument_kwargs, cls=CustomArgument)
    def cmd(myarg):
        click.echo('ok')
    result = runner.invoke(cmd, pass_argv)
    assert not result.exception
    _tm.obs(110093, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(110094, ())
