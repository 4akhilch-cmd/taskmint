import _taskmint_obs as _tm
import logging
from contextlib import AbstractContextManager
from contextlib import contextmanager
from types import TracebackType
import pytest
import click
from click import Context
from click import Option
from click import Parameter
from click.core import ParameterSource
from click.decorators import help_option
from click.decorators import pass_meta_key

def test_ensure_context_objects(runner):

    class Foo:

        def __init__(self):
            self.title = 'default'
    pass_foo = click.make_pass_decorator(Foo, ensure=True)

    @click.group()
    @pass_foo
    def cli(foo):
        pass

    @cli.command()
    @pass_foo
    def test(foo):
        click.echo(foo.title)
        _tm.obs(170000, ())
    result = runner.invoke(cli, ['test'])
    assert not result.exception
    _tm.obs(170001, (result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170002, ())

def test_get_context_objects(runner):

    class Foo:

        def __init__(self):
            self.title = 'default'
    pass_foo = click.make_pass_decorator(Foo, ensure=True)

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.obj = Foo()
        ctx.obj.title = 'test'

    @cli.command()
    @pass_foo
    def test(foo):
        click.echo(foo.title)
        _tm.obs(170003, ())
    result = runner.invoke(cli, ['test'])
    assert not result.exception
    _tm.obs(170004, (result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170005, ())

def test_get_context_objects_no_ensuring(runner):

    class Foo:

        def __init__(self):
            self.title = 'default'
    pass_foo = click.make_pass_decorator(Foo)

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.obj = Foo()
        ctx.obj.title = 'test'

    @cli.command()
    @pass_foo
    def test(foo):
        click.echo(foo.title)
        _tm.obs(170006, ())
    result = runner.invoke(cli, ['test'])
    assert not result.exception
    _tm.obs(170007, (result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170008, ())

def test_get_context_objects_missing(runner):

    class Foo:
        pass
    pass_foo = click.make_pass_decorator(Foo)

    @click.group()
    @click.pass_context
    def cli(ctx):
        pass

    @cli.command()
    @pass_foo
    def test(foo):
        click.echo(foo.title)
        _tm.obs(170009, ())
    result = runner.invoke(cli, ['test'])
    _tm.obs(170010, (result.exception,))
    assert isinstance(result.exception, RuntimeError)
    _tm.obs(170011, (str(result.exception),))
    _tm.obs(170012, ())

def test_multi_enter(runner):
    called = []

    @click.command()
    @click.pass_context
    def cli(ctx):

        def callback():
            called.append(True)
        ctx.call_on_close(callback)
        with ctx:
            pass
        assert not called
    result = runner.invoke(cli, [])
    _tm.obs(170013, (result.exception, called))
    _tm.obs(170014, ())

def test_global_context_object(runner):

    @click.command()
    @click.pass_context
    def cli(ctx):
        assert click.get_current_context() is ctx
        ctx.obj = 'FOOBAR'
        _tm.obs(170015, (click.get_current_context().obj,))
    _tm.obs(170016, (click.get_current_context(silent=True),))
    runner.invoke(cli, [], catch_exceptions=False)
    _tm.obs(170017, (click.get_current_context(silent=True),))
    _tm.obs(170018, ())

def test_context_meta(runner):
    LANG_KEY = f'{__name__}.lang'

    def set_language(value):
        click.get_current_context().meta[LANG_KEY] = value

    def get_language():
        return click.get_current_context().meta.get(LANG_KEY, 'en_US')

    @click.command()
    @click.pass_context
    def cli(ctx):
        _tm.obs(170019, (get_language(),))
        set_language('de_DE')
        _tm.obs(170020, (get_language(),))
    runner.invoke(cli, [], catch_exceptions=False)
    _tm.obs(170021, ())

def test_make_pass_meta_decorator(runner):

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.meta['value'] = 'good'

    @cli.command()
    @pass_meta_key('value')
    def show(value):
        return value
    result = runner.invoke(cli, ['show'], standalone_mode=False)
    _tm.obs(170022, (result.return_value,))
    _tm.obs(170023, ())

def test_make_pass_meta_decorator_doc():
    pass_value = pass_meta_key('value')
    _tm.obs(170024, (pass_value.__doc__,))
    pass_value = pass_meta_key('value', doc_description='the test value')
    _tm.obs(170025, (pass_value.__doc__,))
    _tm.obs(170026, ())

def test_hiding_of_unset_sentinel_in_callbacks():

    def inspect_other_params(ctx, param, value):
        """A callback that inspects other parameters' values via the context."""
        assert click.get_current_context() is ctx
        click.echo(f"callback.my_arg: {ctx.params.get('my_arg')!r}")
        click.echo(f"callback.my_opt: {ctx.params.get('my_opt')!r}")
        click.echo(f"callback.my_callback: {ctx.params.get('my_callback')!r}")
        click.echo(f'callback.param: {param!r}')
        click.echo(f'callback.value: {value!r}')
        return 'hard-coded'

    class ParameterInternalCheck(Option):
        """An option that checks internal state during processing."""

        def process_value(self, ctx, value):
            """Check that UNSET values are hidden as None in ctx.params within the
            callback, and then properly restored afterwards.
            """
            assert click.get_current_context() is ctx
            click.echo(f"before_process.my_arg: {ctx.params.get('my_arg')!r}")
            click.echo(f"before_process.my_opt: {ctx.params.get('my_opt')!r}")
            click.echo(f"before_process.my_callback: {ctx.params.get('my_callback')!r}")
            value = super().process_value(ctx, value)
            assert click.get_current_context() is ctx
            click.echo(f"after_process.my_arg: {ctx.params.get('my_arg')!r}")
            click.echo(f"after_process.my_opt: {ctx.params.get('my_opt')!r}")
            click.echo(f"after_process.my_callback: {ctx.params.get('my_callback')!r}")
            return value

    def change_other_params(ctx, param, value):
        """A callback that modifies other parameters' values via the context."""
        assert click.get_current_context() is ctx
        click.echo(f"before_change.my_arg: {ctx.params.get('my_arg')!r}")
        click.echo(f"before_change.my_opt: {ctx.params.get('my_opt')!r}")
        click.echo(f"before_change.my_callback: {ctx.params.get('my_callback')!r}")
        click.echo(f'before_change.param: {param!r}')
        click.echo(f'before_change.value: {value!r}')
        ctx.params['my_arg'] = 'changed'
        ctx.params['my_callback'] = None
        return value

    @click.command
    @click.argument('my-arg', required=False)
    @click.option('--my-opt')
    @click.option('--my-callback', callback=inspect_other_params)
    @click.option('--check-internal', cls=ParameterInternalCheck)
    @click.option('--modifying-callback', cls=ParameterInternalCheck, callback=change_other_params)
    @click.pass_context
    def cli(ctx, my_arg, my_opt, my_callback, check_internal, modifying_callback):
        click.echo(f'cli.my_arg: {my_arg!r}')
        click.echo(f'cli.my_opt: {my_opt!r}')
        click.echo(f'cli.my_callback: {my_callback!r}')
        click.echo(f'cli.check_internal: {check_internal!r}')
        click.echo(f'cli.modifying_callback: {modifying_callback!r}')
    runner = click.testing.CliRunner()
    result = runner.invoke(cli)
    _tm.obs(170027, (result.exit_code, result.output, result.stdout.splitlines()))
    assert not result.stderr
    assert not result.exception
    _tm.obs(170028, (result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170029, ())

def test_context_pushing():
    rv = []

    @click.command()
    def cli():
        pass
    ctx = click.Context(cli)

    @ctx.call_on_close
    def test_callback():
        rv.append(42)
        _tm.obs(170030, ())
    with ctx.scope(cleanup=False):
        _tm.obs(170031, (ctx._depth,))
    _tm.obs(170032, (rv,))
    with ctx.scope():
        _tm.obs(170033, (ctx._depth,))
    _tm.obs(170034, (rv,))
    _tm.obs(170035, ())

def test_pass_obj(runner):

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.obj = 'test'

    @cli.command()
    @click.pass_obj
    def test(obj):
        click.echo(obj)
        _tm.obs(170036, ())
    result = runner.invoke(cli, ['test'])
    assert not result.exception
    _tm.obs(170037, (result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170038, ())

def test_close_before_pop(runner):
    called = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.obj = 'test'

        @ctx.call_on_close
        def foo():
            _tm.obs(170039, (click.get_current_context().obj,))
            called.append(True)
        click.echo('aha!')
    result = runner.invoke(cli, [])
    assert not result.exception
    _tm.obs(170040, (called, result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170041, ())

def test_close_before_exit(runner):
    called = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.obj = 'test'

        @ctx.call_on_close
        def foo():
            _tm.obs(170042, (click.get_current_context().obj,))
            called.append(True)
        ctx.exit()
        click.echo('aha!')
    result = runner.invoke(cli, [])
    assert not result.exception
    assert not result.output
    _tm.obs(170043, (called,))
    _tm.obs(170044, ())

@pytest.mark.parametrize(('cli_args', 'expect'), [pytest.param(('--option-with-callback', '--force-exit'), ['ExitingOption', 'NonExitingOption'], id='natural_order'), pytest.param(('--force-exit', '--option-with-callback'), ['ExitingOption'], id='eagerness_precedence')])
def test_multiple_eager_callbacks(runner, cli_args, expect):
    called = []

    class NonExitingOption(Option):

        def reset_state(self):
            called.append(self.__class__.__name__)

        def set_state(self, ctx: Context, param: Parameter, value: str) -> str:
            ctx.call_on_close(self.reset_state)
            return value

        def __init__(self, *args, **kwargs) -> None:
            kwargs.setdefault('expose_value', False)
            kwargs.setdefault('callback', self.set_state)
            super().__init__(*args, **kwargs)

    class ExitingOption(NonExitingOption):

        def set_state(self, ctx: Context, param: Parameter, value: str) -> str:
            value = super().set_state(ctx, param, value)
            ctx.exit()
            return value

    @click.command()
    @click.option('--option-with-callback', is_eager=True, cls=NonExitingOption)
    @click.option('--force-exit', is_eager=True, cls=ExitingOption)
    def cli():
        click.echo('This will never be printed as we forced exit via --force-exit')
    result = runner.invoke(cli, cli_args)
    assert not result.exception
    assert not result.output
    _tm.obs(170045, (called,))
    _tm.obs(170046, ())

def test_no_state_leaks(runner):
    called = []

    class DebugLoggerOption(Option):
        """A custom option to set the name of the debug logger."""
        logger_name: str
        'The ID of the logger to use.'

        def reset_loggers(self):
            """Forces logger managed by the option to be reset to the default level."""
            logger = logging.getLogger(self.logger_name)
            logger.setLevel(logging.NOTSET)
            assert logger.level == logging.NOTSET
            assert logger.getEffectiveLevel() == logging.WARNING
            called.append(True)

        def set_level(self, ctx: Context, param: Parameter, value: str) -> None:
            """Set the logger to DEBUG level."""
            self.logger_name = value
            logger = logging.getLogger(self.logger_name)
            assert logger.level == logging.NOTSET
            assert logger.getEffectiveLevel() == logging.WARNING
            logger.setLevel(logging.DEBUG)
            ctx.call_on_close(self.reset_loggers)
            return value

        def __init__(self, *args, **kwargs) -> None:
            kwargs.setdefault('callback', self.set_level)
            super().__init__(*args, **kwargs)

    @click.command()
    @click.option('--debug-logger-name', is_eager=True, cls=DebugLoggerOption)
    @help_option()
    @click.pass_context
    def messing_with_logger(ctx, debug_logger_name):
        assert debug_logger_name == ctx.command.params[0].logger_name
        logger = logging.getLogger(debug_logger_name)
        assert logger.level == logging.DEBUG
        assert logger.getEffectiveLevel() == logging.DEBUG
        logger.debug('Blah blah blah')
        ctx.exit()
        click.echo('This will never be printed as we exited early')
    result = runner.invoke(messing_with_logger, ['--debug-logger-name', 'my_logger', '--help'])
    _tm.obs(170047, (called,))
    logger = logging.getLogger('my_logger')
    assert logger.level == logging.NOTSET
    assert logger.getEffectiveLevel() == logging.WARNING
    assert not result.exception
    _tm.obs(170048, (result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170049, ())

def test_with_resource():

    @contextmanager
    def manager():
        val = [1]
        yield val
        val[0] = 0
    ctx = click.Context(click.Command('test'))
    with ctx.scope():
        rv = ctx.with_resource(manager())
        _tm.obs(170050, (rv[0],))
    _tm.obs(170051, (rv,))
    _tm.obs(170052, ())

def test_with_resource_exception() -> None:

    class TestContext(AbstractContextManager[list[int]]):
        _handle_exception: bool
        _base_val: int
        val: list[int]

        def __init__(self, base_val: int=1, *, handle_exception: bool=True) -> None:
            self._handle_exception = handle_exception
            self._base_val = base_val

        def __enter__(self) -> list[int]:
            self.val = [self._base_val]
            return self.val

        def __exit__(self, exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: TracebackType | None) -> bool | None:
            if not exc_type:
                self.val[0] = self._base_val - 1
                return None
            self.val[0] = self._base_val + 1
            return self._handle_exception

    class TestException(Exception):
        pass
    ctx = click.Context(click.Command('test'))
    base_val = 1
    with ctx.scope():
        rv = ctx.with_resource(TestContext(base_val=base_val))
        _tm.obs(170053, (rv[0],))
    _tm.obs(170054, (rv,))
    with ctx.scope():
        rv = ctx.with_resource(TestContext(base_val=base_val))
        raise TestException()
    _tm.obs(170055, (rv,))
    with _tm.raises(170056):
        with ctx.scope():
            rv = ctx.with_resource(TestContext(base_val=base_val, handle_exception=False))
            raise TestException()
    _tm.obs(170057, ())

def test_with_resource_nested_exception() -> None:

    class TestContext(AbstractContextManager[list[int]]):
        _handle_exception: bool
        _base_val: int
        val: list[int]

        def __init__(self, base_val: int=1, *, handle_exception: bool=True) -> None:
            self._handle_exception = handle_exception
            self._base_val = base_val

        def __enter__(self) -> list[int]:
            self.val = [self._base_val]
            return self.val

        def __exit__(self, exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: TracebackType | None) -> bool | None:
            if not exc_type:
                self.val[0] = self._base_val - 1
                return None
            self.val[0] = self._base_val + 1
            return self._handle_exception

    class TestException(Exception):
        pass
    ctx = click.Context(click.Command('test'))
    base_val = 1
    base_val_nested = 11
    with ctx.scope():
        rv = ctx.with_resource(TestContext(base_val=base_val))
        rv_nested = ctx.with_resource(TestContext(base_val=base_val_nested))
        _tm.obs(170058, (rv[0], rv_nested[0]))
    _tm.obs(170059, (rv, rv_nested))
    with ctx.scope():
        rv = ctx.with_resource(TestContext(base_val=base_val))
        rv_nested = ctx.with_resource(TestContext(base_val=base_val_nested))
        raise TestException()
    _tm.obs(170060, (rv_nested, rv))
    with ctx.scope():
        rv = ctx.with_resource(TestContext(base_val=base_val))
        rv_nested = ctx.with_resource(TestContext(base_val=base_val_nested, handle_exception=False))
        raise TestException()
    _tm.obs(170061, (rv_nested, rv))
    with _tm.raises(170062):
        rv = ctx.with_resource(TestContext(base_val=base_val, handle_exception=False))
        rv_nested = ctx.with_resource(TestContext(base_val=base_val_nested, handle_exception=False))
        raise TestException()
    _tm.obs(170063, ())

def test_make_pass_decorator_args(runner):

    class Foo:
        title = 'foocmd'
    pass_foo = click.make_pass_decorator(Foo)

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.obj = Foo()

    @cli.command()
    @click.pass_context
    @pass_foo
    def test1(foo, ctx):
        click.echo(foo.title)
        _tm.obs(170064, ())

    @cli.command()
    @pass_foo
    @click.pass_context
    def test2(ctx, foo):
        click.echo(foo.title)
        _tm.obs(170065, ())
    result = runner.invoke(cli, ['test1'])
    assert not result.exception
    _tm.obs(170066, (result.exit_code, result.output, result.stdout.splitlines()))
    result = runner.invoke(cli, ['test2'])
    assert not result.exception
    _tm.obs(170067, (result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170068, ())

def test_propagate_show_default_setting(runner):
    group = click.Group(commands={'sub': click.Command('sub', params=[click.Option(['-a'], default='a')])}, context_settings={'show_default': True})
    result = runner.invoke(group, ['sub', '--help'])
    _tm.obs(170069, (result.exit_code, result.output, result.stdout.splitlines()))
    _tm.obs(170070, ())

def test_exit_not_standalone():

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.exit(1)
    _tm.obs(170071, (cli.main([], 'test_exit_not_standalone', standalone_mode=False),))

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.exit(0)
    _tm.obs(170072, (cli.main([], 'test_exit_not_standalone', standalone_mode=False),))
    _tm.obs(170073, ())

@pytest.mark.parametrize(('option_args', 'invoke_args', 'expect'), [pytest.param({}, {}, ParameterSource.DEFAULT, id='default'), pytest.param({}, {'default_map': {'option': 1}}, ParameterSource.DEFAULT_MAP, id='default_map'), pytest.param({}, {'args': ['-o', '1']}, ParameterSource.COMMANDLINE, id='commandline short'), pytest.param({}, {'args': ['--option', '1']}, ParameterSource.COMMANDLINE, id='commandline long'), pytest.param({}, {'auto_envvar_prefix': 'TEST', 'env': {'TEST_OPTION': '1'}}, ParameterSource.ENVIRONMENT, id='environment auto'), pytest.param({'envvar': 'NAME'}, {'env': {'NAME': '1'}}, ParameterSource.ENVIRONMENT, id='environment manual')])
def test_parameter_source(runner, option_args, invoke_args, expect):

    @click.command()
    @click.pass_context
    @click.option('-o', '--option', default=1, **option_args)
    def cli(ctx, option):
        return ctx.get_parameter_source('option')
    rv = runner.invoke(cli, standalone_mode=False, **invoke_args)
    _tm.obs(170074, (rv.return_value,))
    _tm.obs(170075, ())

def test_propagate_opt_prefixes():
    parent = click.Context(click.Command('test'))
    parent._opt_prefixes = {'-', '--', '!'}
    ctx = click.Context(click.Command('test2'), parent=parent)
    _tm.obs(170076, (ctx._opt_prefixes,))
    _tm.obs(170077, ())
