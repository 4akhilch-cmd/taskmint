import _taskmint_obs as _tm
import click
CONTEXT_SETTINGS = dict(token_normalize_func=lambda x: x.lower())

def test_option_normalization(runner):

    @click.command(context_settings=CONTEXT_SETTINGS)
    @click.option('--foo')
    @click.option('-x')
    def cli(foo, x):
        click.echo(foo)
        click.echo(x)
    result = runner.invoke(cli, ['--FOO', '42', '-X', 23])
    _tm.obs(250000, (result.exit_code, result.output))
    _tm.obs(250001, ())

def test_choice_normalization(runner):

    @click.command(context_settings=CONTEXT_SETTINGS)
    @click.option('--method', type=click.Choice(['SCREAMING_SNAKE_CASE', 'snake_case', 'PascalCase', 'kebab-case'], case_sensitive=False))
    def cli(method):
        click.echo(method)
    result = runner.invoke(cli, ['--METHOD=snake_case'])
    assert not result.exception, result.output
    _tm.obs(250002, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--method=pascalcase'])
    assert not result.exception, result.output
    _tm.obs(250003, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--method=meh'])
    _tm.obs(250004, (result.exit_code, result.output))
    result = runner.invoke(cli, ['--help'])
    _tm.obs(250005, (result.exit_code, result.output))
    _tm.obs(250006, ())

def test_command_normalization(runner):

    @click.group(context_settings=CONTEXT_SETTINGS)
    def cli():
        pass

    @cli.command()
    def foo():
        click.echo('here!')
    result = runner.invoke(cli, ['FOO'])
    _tm.obs(250007, (result.exit_code, result.output))
    _tm.obs(250008, ())
