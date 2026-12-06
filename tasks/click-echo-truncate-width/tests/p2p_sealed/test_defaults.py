import _taskmint_obs as _tm
import os
import pytest
import click
from click import UNPROCESSED
from click._utils import UNSET
from click.core import ParameterSource

@pytest.mark.parametrize(('default', 'type', 'expected_output', 'expected_type'), [(42, click.FLOAT, '42.0', float), ('42', click.INT, '42', int), (1.5, click.STRING, '1.5', str), ('1.5', click.FLOAT, '1.5', float), ('true', click.BOOL, 'True', bool), ('0', click.BOOL, 'False', bool)])
def test_basic_defaults(runner, default, type, expected_output, expected_type):

    @click.command()
    @click.option('--foo', default=default, type=type)
    def cli(foo):
        assert isinstance(foo, expected_type)
        click.echo(f'FOO:[{foo}]')
    result = runner.invoke(cli, [])
    assert not result.exception
    _tm.obs(190000, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190001, ())

def test_multiple_defaults(runner):

    @click.command()
    @click.option('--foo', default=[23, 42], type=click.FLOAT, multiple=True)
    def cli(foo):
        for item in foo:
            assert isinstance(item, float)
            click.echo(item)
    result = runner.invoke(cli, [])
    assert not result.exception
    _tm.obs(190002, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190003, ())

def test_nargs_plus_multiple(runner):

    @click.command()
    @click.option('--arg', default=((1, 2), (3, 4)), nargs=2, multiple=True, type=click.INT)
    def cli(arg):
        for a, b in arg:
            click.echo(f'<{a:d}|{b:d}>')
    result = runner.invoke(cli, [])
    assert not result.exception
    _tm.obs(190004, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190005, ())

def test_multiple_flag_default(runner):

    @click.command
    @click.option('-y/-n', multiple=True)
    @click.option('-f', is_flag=True, multiple=True)
    @click.option('-v', 'v', flag_value=1, multiple=True)
    @click.option('-q', 'v', flag_value=-1, multiple=True)
    def cli(y, f, v):
        return (y, f, v)
    result = runner.invoke(cli, standalone_mode=False)
    _tm.obs(190006, (result.return_value,))
    result = runner.invoke(cli, ['-y', '-n', '-f', '-v', '-q'], standalone_mode=False)
    _tm.obs(190007, (result.return_value,))
    _tm.obs(190008, ())

def test_flag_default_map(runner):

    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option('--name/--no-name', is_flag=True, show_default=True, help='name flag')
    def foo(name):
        click.echo(name)
    result = runner.invoke(cli, ['foo'])
    _tm.obs(190009, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(cli, ['foo', '--help'])
    _tm.obs(190010, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(cli, ['foo'], default_map={'foo': {'name': True}})
    _tm.obs(190011, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(cli, ['foo', '--help'], default_map={'foo': {'name': True}})
    _tm.obs(190012, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190013, ())

def test_shared_param_prefers_first_default(runner):

    @click.command
    @click.option('--red', 'color', flag_value='red')
    @click.option('--green', 'color', flag_value='green', default=True)
    def prefers_green(color):
        click.echo(color)

    @click.command
    @click.option('--red', 'color', flag_value='red', default=True)
    @click.option('--green', 'color', flag_value='green')
    def prefers_red(color):
        click.echo(color)
    result = runner.invoke(prefers_green, [])
    _tm.obs(190014, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(prefers_green, ['--red'])
    _tm.obs(190015, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(prefers_red, [])
    _tm.obs(190016, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(prefers_red, ['--green'])
    _tm.obs(190017, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190018, ())

@pytest.mark.parametrize(('default_map', 'key', 'expected'), [({'email': 'a@b.com'}, 'email', 'a@b.com'), ({'email': 'a@b.com'}, 'nonexistent', None), (None, 'anything', None), ({}, 'anything', None), ({'key': None}, 'key', None), ({'key': 0}, 'key', 0), ({'key': ''}, 'key', ''), ({'key': False}, 'key', False), ({'key': set()}, 'key', set()), ({'key': frozenset()}, 'key', frozenset()), ({'key': {}}, 'key', {})])
def test_lookup_default_returns_hides_sentinel(default_map, key, expected):
    cmd = click.Command('test')
    ctx = click.Context(cmd)
    if default_map is not None:
        ctx.default_map = default_map
    _tm.obs(190019, (ctx.lookup_default(key),))
    _tm.obs(190020, ())

def test_lookup_default_callable_in_default_map(runner):
    factory = lambda: 'lazy-value'
    cmd = click.Command('test')
    ctx = click.Context(cmd)
    ctx.default_map = {'name': factory}
    _tm.obs(190021, (ctx.lookup_default('name', call=True),))
    assert ctx.lookup_default('name', call=False) is factory

    @click.command()
    @click.option('--name', default='original', show_default=True)
    @click.pass_context
    def cli(ctx, name):
        click.echo(f'name={name!r}')
    result = runner.invoke(cli, [], default_map={'name': factory})
    assert not result.exception
    _tm.obs(190022, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(cli, ['--help'], default_map={'name': factory})
    assert not result.exception
    _tm.obs(190023, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190024, ())

@pytest.mark.parametrize(('args', 'default_map', 'expected_value', 'expected_source'), [(['--name', 'cli'], {'name': 'mapped'}, 'cli', 'COMMANDLINE'), ([], {'name': 'mapped'}, 'mapped', 'DEFAULT_MAP'), ([], {'name': None}, None, 'DEFAULT_MAP'), ([], {'name': ''}, '', 'DEFAULT_MAP'), ([], {'name': 0}, '0', 'DEFAULT_MAP'), ([], None, 'original', 'DEFAULT')])
def test_default_map_source(runner, args, default_map, expected_value, expected_source):

    @click.command()
    @click.option('--name', default='original')
    @click.pass_context
    def cli(ctx, name):
        source = ctx.get_parameter_source('name')
        click.echo(f'name={name!r} source={source.name}')
    kwargs = {}
    if default_map is not None:
        kwargs['default_map'] = default_map
    result = runner.invoke(cli, args, **kwargs)
    assert not result.exception
    _tm.obs(190025, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190026, ())

def test_parameter_source_during_paramtype_convert(runner):

    class Source(click.ParamType):
        name = 'source'

        def convert(self, value, param, ctx):
            return {'value': value, 'source': ctx.get_parameter_source(param.name)}

    @click.command()
    @click.option('--default', type=Source(), default='/tmp/file')
    @click.option('--nodefault', type=Source())
    def cli(default, nodefault):
        click.echo(f'default: {default}')
        click.echo(f'nodefault: {nodefault}')
    result = runner.invoke(cli, [])
    assert not result.exception
    assert "default: {'value': '/tmp/file', 'source': " in result.output
    assert "'source': None}" not in result.output.split('default:')[1].split('\n')[0]
    assert result.output == f"default: {{'value': '/tmp/file', 'source': {ParameterSource.DEFAULT!r}}}\nnodefault: None\n"
    result = runner.invoke(cli, ['--default', 'cli', '--nodefault', 'also'])
    assert not result.exception
    assert f"default: {{'value': 'cli', 'source': {ParameterSource.COMMANDLINE!r}}}" in result.output
    assert f"nodefault: {{'value': 'also', 'source': {ParameterSource.COMMANDLINE!r}}}" in result.output
    _tm.obs(190027, ())

def test_parameter_source_during_eager_callback(runner):

    def eager_cb(ctx, param, value):
        source = ctx.get_parameter_source(param.name)
        click.echo(f'callback source={(source.name if source else None)}')

    @click.command()
    @click.option('--flag/--no-flag', default=False, is_eager=True, callback=eager_cb, expose_value=False)
    def cli():
        source = click.get_current_context().get_parameter_source('flag')
        click.echo(f'final source={source.name}')
    result = runner.invoke(cli, [])
    assert not result.exception
    _tm.obs(190028, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(cli, ['--flag'])
    assert not result.exception
    _tm.obs(190029, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190030, ())

def test_flask_debug_env_not_stomped_by_default_flag(runner, monkeypatch):
    monkeypatch.delenv('APP_DEBUG', raising=False)

    def set_debug(ctx, param, value):
        source = ctx.get_parameter_source(param.name)
        if source is not None and source in (ParameterSource.DEFAULT, ParameterSource.DEFAULT_MAP):
            return None
        os.environ['APP_DEBUG'] = '1' if value else '0'
        return value

    @click.command()
    @click.option('--debug/--no-debug', default=False, is_eager=True, expose_value=False, callback=set_debug)
    def cli():
        click.echo(f"APP_DEBUG={os.environ.get('APP_DEBUG', '')}")
    monkeypatch.setenv('APP_DEBUG', '1')
    result = runner.invoke(cli, [])
    _tm.obs(190031, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(cli, ['--debug'])
    _tm.obs(190032, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(cli, ['--no-debug'])
    _tm.obs(190033, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190034, ())

def test_parameter_source_on_parse_result_bypass(runner):

    def hijack(ctx, param, value):
        ctx.params['target'] = 'hijacked'
        return value

    @click.command()
    @click.option('--hijacker', is_eager=True, callback=hijack, expose_value=False)
    @click.option('--target', default='default_value')
    @click.pass_context
    def cli(ctx, target):
        source = ctx.get_parameter_source('target')
        click.echo(f"value={target} source={(source.name if source else 'None')}")
    result = runner.invoke(cli, ['--hijacker', 'anything'])
    _tm.obs(190035, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190036, ())

def test_lookup_default_override_respected(runner):

    class CustomContext(click.Context):

        def lookup_default(self, name, call=True):
            default = super().lookup_default(name, call=call)
            if default is not None:
                return default
            prefix = name.split('_', 1)[0]
            group = getattr(self, 'default_map', None) or {}
            sub = group.get(prefix)
            if isinstance(sub, dict):
                return sub.get(name)
            return default

    @click.command('get-views')
    @click.option('--app-email', default='original', show_default=True)
    @click.pass_context
    def cli(ctx, app_email):
        click.echo(f'app_email={app_email!r}')
    cli.context_class = CustomContext
    default_map = {'app': {'app_email': 'prefix@example.com'}}
    result = runner.invoke(cli, [], default_map=default_map)
    assert not result.exception
    _tm.obs(190037, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    result = runner.invoke(cli, ['--help'], default_map=default_map)
    assert not result.exception
    _tm.obs(190038, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190039, ())

class _Marker:
    """Dummy callable used as a flag_value in default tests."""
    pass

@pytest.mark.parametrize(('default_map', 'args', 'expected'), [(None, [], _Marker), (None, ['--opt'], _Marker), ({'value': 'from-map'}, [], 'from-map'), ({'value': lambda: 'lazy-map'}, [], 'lazy-map'), ({'value': None}, [], None), ({'value': 'from-map'}, ['--opt'], _Marker)])
def test_default_map_with_callable_flag_value(runner, default_map, args, expected):

    @click.command()
    @click.option('--opt', 'value', flag_value=_Marker, type=UNPROCESSED, default=True)
    def cli(value):
        click.echo(repr(value), nl=False)
    kwargs = {}
    if default_map is not None:
        kwargs['default_map'] = default_map
    result = runner.invoke(cli, args, **kwargs)
    _tm.obs(190040, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    assert result.output == repr(expected)
    _tm.obs(190041, ())

@pytest.mark.parametrize(('default_map', 'option_kwargs', 'cli_args', 'expected'), [({'point': '3 4'}, {'nargs': 2, 'type': int}, [], (3, 4)), ({'point': 'hello world'}, {'type': (str, str)}, [], ('hello', 'world')), ({'point': ('a', 'b')}, {'nargs': 2}, [], ('a', 'b')), ({'point': [5, 6]}, {'nargs': 2, 'type': int}, [], (5, 6)), ({'point': '3 4'}, {'nargs': 2, 'type': int}, ['--point', '10', '20'], (10, 20))])
def test_default_map_nargs(runner, default_map, option_kwargs, cli_args, expected):

    @click.command()
    @click.option('--point', **option_kwargs)
    def cli(point):
        click.echo(repr(point))
    result = runner.invoke(cli, cli_args, default_map=default_map)
    _tm.obs(190042, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    assert result.output.strip() == repr(expected)
    _tm.obs(190043, ())

def test_unset_in_default_map(runner):

    @click.command(context_settings={'default_map': {'port': UNSET}})
    @click.option('--port', default=8000)
    def cli(port):
        click.echo(f'port={port}')
    result = runner.invoke(cli, [])
    _tm.obs(190044, (result.exit_code, result.output, result.output.splitlines(), result.output.strip()))
    _tm.obs(190045, ())
