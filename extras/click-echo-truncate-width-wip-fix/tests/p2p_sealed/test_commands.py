import _taskmint_obs as _tm
import re
import pytest
import click

def test_other_command_invoke(runner):

    @click.command()
    @click.pass_context
    def cli(ctx):
        return ctx.invoke(other_cmd, arg=42)

    @click.command()
    @click.argument('arg', type=click.INT)
    def other_cmd(arg):
        click.echo(arg)
    result = runner.invoke(cli, [])
    assert not result.exception
    _tm.obs(150000, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150001, ())

def test_other_command_forward(runner):
    cli = click.Group()

    @cli.command()
    @click.option('--count', default=1)
    def test(count):
        click.echo(f'Count: {count:d}')
        _tm.obs(150002, ())

    @cli.command()
    @click.option('--count', default=1)
    @click.pass_context
    def dist(ctx, count):
        ctx.forward(test)
        ctx.invoke(test, count=42)
    result = runner.invoke(cli, ['dist'])
    assert not result.exception
    _tm.obs(150003, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150004, ())

def test_forwarded_params_consistency(runner):
    cli = click.Group()

    @cli.command()
    @click.option('-a')
    @click.pass_context
    def first(ctx, **kwargs):
        click.echo(f'{ctx.params}')

    @cli.command()
    @click.option('-a')
    @click.option('-b')
    @click.pass_context
    def second(ctx, **kwargs):
        click.echo(f'{ctx.params}')
        ctx.forward(first)
    result = runner.invoke(cli, ['second', '-a', 'foo', '-b', 'bar'])
    assert not result.exception
    _tm.obs(150005, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150006, ())

def test_auto_shorthelp(runner):

    @click.group()
    def cli():
        pass

    @cli.command()
    def short():
        """This is a short text."""

    @cli.command()
    def special_chars():
        """Login and store the token in ~/.netrc."""

    @cli.command()
    def long():
        """This is a long text that is too long to show as short help
        and will be truncated instead."""
    result = runner.invoke(cli, ['--help'])
    _tm.obs(150007, (re.search('Commands:\\n\\s+long\\s+This is a long text that is too long to show as short help\\.\\.\\.\\n\\s+short\\s+This is a short text\\.\\n\\s+special-chars\\s+Login and store the token in ~/.netrc\\.\\s*', result.output),))
    _tm.obs(150008, ())

def test_command_no_args_is_help(runner):
    result = runner.invoke(click.Command('test', no_args_is_help=True))
    _tm.obs(150009, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150010, ())

def test_default_maps(runner):

    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option('--name', default='normal')
    def foo(name):
        click.echo(name)
    result = runner.invoke(cli, ['foo'], default_map={'foo': {'name': 'changed'}})
    assert not result.exception
    _tm.obs(150011, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150012, ())

@pytest.mark.parametrize(('args', 'exit_code', 'expect'), [(['obj1'], 2, 'Error: Missing command.'), (['obj1', '--help'], 0, 'Show this message and exit.'), (['obj1', 'move'], 0, 'obj=obj1\nmove\n'), ([], 2, 'Show this message and exit.')])
def test_group_with_args(runner, args, exit_code, expect):

    @click.group()
    @click.argument('obj')
    def cli(obj):
        click.echo(f'obj={obj}')

    @cli.command()
    def move():
        click.echo('move')
    result = runner.invoke(cli, args)
    _tm.obs(150013, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150014, ())

def test_custom_parser(runner):
    import optparse

    @click.group()
    def cli():
        pass

    class OptParseCommand(click.Command):

        def __init__(self, name, parser, callback):
            super().__init__(name)
            self.parser = parser
            self.callback = callback

        def parse_args(self, ctx, args):
            try:
                opts, args = parser.parse_args(args)
            except Exception as e:
                ctx.fail(str(e))
            ctx.args = args
            ctx.params = vars(opts)

        def get_usage(self, ctx):
            return self.parser.get_usage()

        def get_help(self, ctx):
            return self.parser.format_help()

        def invoke(self, ctx):
            ctx.invoke(self.callback, ctx.args, **ctx.params)
    parser = optparse.OptionParser(usage='Usage: foo test [OPTIONS]')
    parser.add_option('-f', '--file', dest='filename', help='write report to FILE', metavar='FILE')
    parser.add_option('-q', '--quiet', action='store_false', dest='verbose', default=True, help="don't print status messages to stdout")

    def test_callback(args, filename, verbose):
        click.echo(' '.join(args))
        click.echo(filename)
        click.echo(verbose)
        _tm.obs(150015, ())
    cli.add_command(OptParseCommand('test', parser, test_callback))
    result = runner.invoke(cli, ['test', '-f', 'f.txt', '-q', 'q1.txt', 'q2.txt'])
    _tm.obs(150016, (result.exception, result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['test', '--help'])
    _tm.obs(150017, (result.exception, result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150018, ())

def test_object_propagation(runner):
    for chain in (False, True):

        @click.group(chain=chain)
        @click.option('--debug/--no-debug', default=False)
        @click.pass_context
        def cli(ctx, debug):
            if ctx.obj is None:
                ctx.obj = {}
            ctx.obj['DEBUG'] = debug

        @cli.command()
        @click.pass_context
        def sync(ctx):
            click.echo(f"Debug is {('on' if ctx.obj['DEBUG'] else 'off')}")
        result = runner.invoke(cli, ['sync'])
        _tm.obs(150019, (result.exception, result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150020, ())

@pytest.mark.parametrize(('opt_params', 'expected'), (({'type': click.INT, 'default': 42}, 42), ({'type': click.INT, 'default': '15'}, 15), ({'multiple': True}, ()), ({'default': None}, None), ({'type': click.STRING}, None), ({'type': click.BOOL, 'default': False}, False), ({'type': click.BOOL, 'default': True}, True), ({'type': click.FLOAT, 'default': 3.14}, 3.14), ({'multiple': True, 'default': [1, 2, 3]}, (1, 2, 3)), ({'multiple': True, 'default': ()}, ()), ({'required': False}, None), ({'type': click.Choice(['a', 'b', 'c']), 'default': 'b'}, 'b'), ({'type': click.Path(), 'default': '/tmp'}, '/tmp'), ({'is_flag': True, 'default': False}, False), ({'is_flag': True, 'default': True}, True), ({'count': True}, 0), ({'hidden': True, 'default': 'secret'}, 'secret')))
def test_other_command_invoke_with_defaults(runner, opt_params, expected):

    @click.command()
    @click.pass_context
    def cli(ctx):
        return ctx.invoke(other_cmd)

    @click.command()
    @click.option('-a', **opt_params)
    @click.pass_context
    def other_cmd(ctx, a):
        return (ctx.info_name, a)
    result = runner.invoke(cli, standalone_mode=False)
    _tm.obs(150021, (result.return_value,))
    _tm.obs(150022, ())

def test_invoked_subcommand(runner):

    @click.group(invoke_without_command=True)
    @click.pass_context
    def cli(ctx):
        if ctx.invoked_subcommand is None:
            click.echo('no subcommand, use default')
            ctx.invoke(sync)
        else:
            click.echo('invoke subcommand')

    @cli.command()
    def sync():
        click.echo('in subcommand')
    result = runner.invoke(cli, ['sync'])
    assert not result.exception
    _tm.obs(150023, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli)
    assert not result.exception
    _tm.obs(150024, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150025, ())

@pytest.mark.parametrize(('chain', 'invoke_without_command', 'metavar'), [(False, False, 'COMMAND [ARGS]...'), (False, True, '[COMMAND] [ARGS]...'), (True, False, 'COMMAND1 [ARGS]... [COMMAND2 [ARGS]...]...'), (True, True, '[COMMAND1] [ARGS]... [COMMAND2 [ARGS]...]...')])
def test_subcommand_metavar_marks_optional(runner, chain, invoke_without_command, metavar):

    @click.group(chain=chain, invoke_without_command=invoke_without_command)
    def cli():
        pass

    @cli.command()
    def sub():
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(150026, (result.output.splitlines()[0], result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150027, ())

def test_aliased_command_canonical_name(runner):

    class AliasedGroup(click.Group):

        def get_command(self, ctx, cmd_name):
            return push

        def resolve_command(self, ctx, args):
            _, command, args = super().resolve_command(ctx, args)
            return (command.name, command, args)
    cli = AliasedGroup()

    @cli.command()
    def push():
        click.echo('push command')
    result = runner.invoke(cli, ['pu', '--help'])
    assert not result.exception
    _tm.obs(150028, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150029, ())

def test_group_add_command_name(runner):
    cli = click.Group('cli')
    cmd = click.Command('a', params=[click.Option(['-x'], required=True)])
    cli.add_command(cmd, 'b')
    result = runner.invoke(cli, ['b'], default_map={'b': {'x': 3}})
    _tm.obs(150030, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150031, ())

@pytest.mark.parametrize(('invocation_order', 'declaration_order', 'expected_order'), [([], ['-a'], ['-a']), (['-a'], ['-a'], ['-a']), ([], ['-a', '-c'], ['-a', '-c']), (['-a'], ['-a', '-c'], ['-a', '-c']), (['-c'], ['-a', '-c'], ['-c', '-a']), ([], ['-c', '-a'], ['-c', '-a']), (['-a'], ['-c', '-a'], ['-a', '-c']), (['-c'], ['-c', '-a'], ['-c', '-a']), (['-a', '-c'], ['-a', '-c'], ['-a', '-c']), (['-c', '-a'], ['-a', '-c'], ['-c', '-a']), ([], ['-b'], ['-b']), (['-b'], ['-b'], ['-b']), ([], ['-b', '-d'], ['-b', '-d']), (['-b'], ['-b', '-d'], ['-b', '-d']), (['-d'], ['-b', '-d'], ['-d', '-b']), ([], ['-d', '-b'], ['-d', '-b']), (['-b'], ['-d', '-b'], ['-b', '-d']), (['-d'], ['-d', '-b'], ['-d', '-b']), (['-b', '-d'], ['-b', '-d'], ['-b', '-d']), (['-d', '-b'], ['-b', '-d'], ['-d', '-b']), ([], ['-a', '-b', '-c', '-d'], ['-b', '-d', '-a', '-c']), (['-a'], ['-a', '-b', '-c', '-d'], ['-b', '-d', '-a', '-c']), (['-b'], ['-a', '-b', '-c', '-d'], ['-b', '-d', '-a', '-c']), (['-c'], ['-a', '-b', '-c', '-d'], ['-b', '-d', '-c', '-a']), (['-d'], ['-a', '-b', '-c', '-d'], ['-d', '-b', '-a', '-c']), (['-a', '-b'], ['-a', '-b', '-c', '-d'], ['-b', '-d', '-a', '-c']), (['-b', '-a'], ['-a', '-b', '-c', '-d'], ['-b', '-d', '-a', '-c']), (['-d', '-c'], ['-a', '-b', '-c', '-d'], ['-d', '-b', '-c', '-a']), (['-c', '-d'], ['-a', '-b', '-c', '-d'], ['-d', '-b', '-c', '-a']), (['-a', '-b', '-c', '-d'], ['-a', '-b', '-c', '-d'], ['-b', '-d', '-a', '-c']), (['-b', '-d', '-a', '-c'], ['-a', '-b', '-c', '-d'], ['-b', '-d', '-a', '-c']), ([], ['-b', '-d', '-e', '-a', '-c'], ['-b', '-d', '-e', '-a', '-c']), (['-a', '-d'], ['-b', '-d', '-e', '-a', '-c'], ['-d', '-b', '-e', '-a', '-c']), (['-c', '-d'], ['-b', '-d', '-e', '-a', '-c'], ['-d', '-b', '-e', '-c', '-a'])])
def test_iter_params_for_processing(invocation_order, declaration_order, expected_order):
    parameters = {'-a': click.Option(['-a']), '-b': click.Option(['-b'], is_eager=True), '-c': click.Option(['-c']), '-d': click.Option(['-d'], is_eager=True), '-e': click.Option(['-e'], is_eager=True)}
    invocation_params = [parameters[opt_id] for opt_id in invocation_order]
    declaration_params = [parameters[opt_id] for opt_id in declaration_order]
    expected_params = [parameters[opt_id] for opt_id in expected_order]
    assert click.core.iter_params_for_processing(invocation_params, declaration_params) == expected_params
    _tm.obs(150032, ())

@pytest.mark.parametrize(('help_option_names', 'params', 'expected'), [(['--help'], [], ['--help']), (['-h', '--help'], [], ['-h', '--help']), (['--help', '-h'], [], ['--help', '-h']), (['--help', '-h', '-?'], [], ['--help', '-h', '-?']), (['-?', '--help', '-h'], [], ['-?', '--help', '-h']), (['--help', '--help'], [], ['--help']), (['-h', '--help', '-h'], [], ['-h', '--help']), (['-h', '--help'], [['--help']], ['-h']), (['-h', '--help'], [['-h', '--verbose']], ['--help']), (['--shout', '--help'], [['--shout/--no-shout']], ['--help']), (['--no-shout', '--help'], [['--shout/--no-shout']], ['--help']), (['-h', '--help'], [['-h'], ['--help']], []), (['-h', '--help', '-h', '--assist'], [['--assist']], ['-h', '--help'])], ids=['default', 'order-short-long', 'order-long-short', 'order-three', 'order-three-shuffled', 'dedupe-adjacent', 'dedupe-spread', 'conflict-long', 'conflict-short', 'conflict-flag-on', 'conflict-flag-off', 'all-removed', 'dedupe-and-conflict'])
def test_get_help_option_names(help_option_names, params, expected):
    cli = click.Command('cli', params=[click.Option(decls) for decls in params])
    ctx = click.Context(cli, help_option_names=help_option_names)
    _tm.obs(150033, (cli.get_help_option_names(ctx),))
    _tm.obs(150034, ())

def test_help_param_priority(runner):

    def print_and_exit(ctx, param, value):
        if value:
            click.echo(f'Value of {param.name} is: {value}')
            ctx.exit()

    @click.command(context_settings={'help_option_names': ('--my-help',)})
    @click.option('-a', is_flag=True, expose_value=False, callback=print_and_exit)
    @click.option('-b', is_flag=True, expose_value=False, callback=print_and_exit, is_eager=True)
    def cli():
        pass
    result = runner.invoke(cli, ['--my-help'])
    _tm.obs(150035, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['-a'])
    _tm.obs(150036, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['-a', '-b'])
    _tm.obs(150037, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    for args in [['-a', '--my-help'], ['--my-help', '-a']]:
        result = runner.invoke(cli, args)
        _tm.obs(150038, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['-b', '--my-help'])
    _tm.obs(150039, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    result = runner.invoke(cli, ['--my-help', '-b'])
    _tm.obs(150040, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150041, ())

def test_unprocessed_options(runner):

    @click.command(context_settings=dict(ignore_unknown_options=True))
    @click.argument('args', nargs=-1, type=click.UNPROCESSED)
    @click.option('--verbose', '-v', count=True)
    def cli(verbose, args):
        click.echo(f'Verbosity: {verbose}')
        click.echo(f"Args: {'|'.join(args)}")
    result = runner.invoke(cli, ['-foo', '-vvvvx', '--muhaha', 'x', 'y', '-x'])
    assert not result.exception
    _tm.obs(150042, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150043, ())

@pytest.mark.parametrize('doc', ['CLI HELP', None])
@pytest.mark.parametrize('deprecated', [True, 'USE OTHER COMMAND INSTEAD'])
def test_deprecated_in_help_messages(runner, doc, deprecated):

    @click.command(deprecated=deprecated, help=doc)
    def cli():
        pass
    result = runner.invoke(cli, ['--help'])
    _tm.obs(150044, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    if isinstance(deprecated, str):
        _tm.obs(150045, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150046, ())

@pytest.mark.parametrize('deprecated', [True, 'USE OTHER COMMAND INSTEAD'])
@pytest.mark.parametrize('doc', ['', None])
def test_deprecated_empty_help_no_leading_space(runner, doc, deprecated):

    @click.command(deprecated=deprecated, help=doc)
    def cli():
        pass
    out = runner.invoke(cli, ['--help']).output
    _tm.obs(150047, (out,))
    _tm.obs(150048, ())

def test_deprecated_help_text_is_not_translated(runner, monkeypatch):
    monkeypatch.setattr(click.core, '_', lambda message: message.upper())

    @click.group()
    def cli():
        pass

    @cli.command(deprecated='REASON', help='sub help')
    def sub():
        pass
    _tm.obs(150049, (runner.invoke(sub, ['--help']).output, runner.invoke(cli, ['--help']).output))
    _tm.obs(150050, ())

@pytest.mark.parametrize('deprecated', [True, 'USE OTHER COMMAND INSTEAD'])
def test_deprecated_in_invocation(runner, deprecated):

    @click.command(deprecated=deprecated)
    def deprecated_cmd():
        pass
    result = runner.invoke(deprecated_cmd)
    _tm.obs(150051, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    if isinstance(deprecated, str):
        _tm.obs(150052, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150053, ())

def test_command_parse_args_collects_option_prefixes():

    @click.command()
    @click.option('+p', is_flag=True)
    @click.option('!e', is_flag=True)
    def test(p, e):
        pass
        _tm.obs(150054, ())
    ctx = click.Context(test)
    test.parse_args(ctx, [])
    _tm.obs(150055, (ctx._opt_prefixes,))
    _tm.obs(150056, ())

def test_group_parse_args_collects_base_option_prefixes():

    @click.group()
    @click.option('~t', is_flag=True)
    def group(t):
        pass

    @group.command()
    @click.option('+p', is_flag=True)
    def command1(p):
        pass

    @group.command()
    @click.option('!e', is_flag=True)
    def command2(e):
        pass
    ctx = click.Context(group)
    group.parse_args(ctx, ['command1', '+p'])
    _tm.obs(150057, (ctx._opt_prefixes,))
    _tm.obs(150058, ())

def test_group_invoke_collects_used_option_prefixes(runner):
    opt_prefixes = set()

    @click.group()
    @click.option('~t', is_flag=True)
    def group(t):
        pass

    @group.command()
    @click.option('+p', is_flag=True)
    @click.pass_context
    def command1(ctx, p):
        nonlocal opt_prefixes
        opt_prefixes = ctx._opt_prefixes

    @group.command()
    @click.option('!e', is_flag=True)
    def command2(e):
        pass
    runner.invoke(group, ['command1'])
    _tm.obs(150059, (opt_prefixes,))
    _tm.obs(150060, ())

@pytest.mark.parametrize('exc', (EOFError, KeyboardInterrupt))
def test_abort_exceptions_with_disabled_standalone_mode(runner, exc):

    @click.command()
    def cli():
        raise exc('catch me!')
    rv = runner.invoke(cli, standalone_mode=False)
    _tm.obs(150061, (rv.exit_code,))
    assert isinstance(rv.exception.__cause__, exc)
    _tm.obs(150062, (rv.exception.__cause__.args,))
    _tm.obs(150063, ())

def test_unknown_command(runner):
    result = runner.invoke(click.Group(), 'unknown')
    assert result.exception
    _tm.obs(150064, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150065, ())

@pytest.mark.parametrize(('value', 'expect'), [('pause', "Did you mean 'push'?"), ('decline', "(Did you mean one of: 'declare', 'refine'?)")])
def test_suggest_possible_commands(runner, value, expect):
    cli = click.Group()

    @cli.command()
    def push():
        pass

    @cli.command()
    def declare():
        pass

    @cli.command()
    def refine():
        pass
    result = runner.invoke(cli, [value])
    _tm.obs(150066, (result.exit_code, result.output, result.output.splitlines(), result.stdout))
    _tm.obs(150067, ())
