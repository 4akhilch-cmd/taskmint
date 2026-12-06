import _taskmint_obs as _tm
import pytest
import click

def test_command_no_parens(runner):

    @click.command
    def cli():
        click.echo('hello')
    result = runner.invoke(cli)
    _tm.obs(140000, (result.exception, result.output))
    _tm.obs(140001, ())

def test_custom_command_no_parens(runner):

    class CustomCommand(click.Command):
        pass

    class CustomGroup(click.Group):
        command_class = CustomCommand

    @click.group(cls=CustomGroup)
    def grp():
        pass

    @grp.command
    def cli():
        click.echo('hello custom command class')
    result = runner.invoke(cli)
    _tm.obs(140002, (result.exception, result.output))
    _tm.obs(140003, ())

def test_group_no_parens(runner):

    @click.group
    def grp():
        click.echo('grp1')

    @grp.command
    def cmd1():
        click.echo('cmd1')

    @grp.group
    def grp2():
        click.echo('grp2')

    @grp2.command
    def cmd2():
        click.echo('cmd2')
    result = runner.invoke(grp, ['cmd1'])
    _tm.obs(140004, (result.exception, result.output))
    result = runner.invoke(grp, ['grp2', 'cmd2'])
    _tm.obs(140005, (result.exception, result.output))
    _tm.obs(140006, ())

def test_params_argument(runner):
    opt = click.Argument(['a'])

    @click.command(params=[opt])
    @click.argument('b')
    def cli(a, b):
        click.echo(f'{a} {b}')
    _tm.obs(140007, (cli.params[0].name, cli.params[1].name))
    result = runner.invoke(cli, ['1', '2'])
    _tm.obs(140008, (result.output,))
    _tm.obs(140009, ())

@pytest.mark.parametrize('name', ['init_data', 'init_data_command', 'init_data_cmd', 'init_data_group', 'init_data_grp'])
def test_generate_name(name: str) -> None:

    def f():
        pass
    f.__name__ = name
    f = click.command(f)
    _tm.obs(140010, (f.name,))
    _tm.obs(140011, ())
