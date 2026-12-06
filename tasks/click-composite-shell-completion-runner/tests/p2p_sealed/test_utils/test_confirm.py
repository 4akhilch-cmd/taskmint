import _taskmint_obs as _tm
import click

def test_prompts(runner):

    @click.command()
    def test():
        if click.confirm('Foo'):
            click.echo('yes!')
        else:
            click.echo('no :(')
        _tm.obs(440000, ())
    result = runner.invoke(test, input='y\n')
    assert not result.exception
    _tm.obs(440001, (result.output,))
    result = runner.invoke(test, input='\n')
    assert not result.exception
    _tm.obs(440002, (result.output,))
    result = runner.invoke(test, input='n\n')
    assert not result.exception
    _tm.obs(440003, (result.output,))

    @click.command()
    def test_no():
        if click.confirm('Foo', default=True):
            click.echo('yes!')
        else:
            click.echo('no :(')
        _tm.obs(440004, ())
    result = runner.invoke(test_no, input='y\n')
    assert not result.exception
    _tm.obs(440005, (result.output,))
    result = runner.invoke(test_no, input='\n')
    assert not result.exception
    _tm.obs(440006, (result.output,))
    result = runner.invoke(test_no, input='n\n')
    assert not result.exception
    _tm.obs(440007, (result.output,))
    _tm.obs(440008, ())

def test_confirm_repeat(runner):
    cli = click.Command('cli', params=[click.Option(['--a/--no-a'], default=None, prompt=True)])
    result = runner.invoke(cli, input='\ny\n')
    _tm.obs(440009, (result.output,))
    _tm.obs(440010, ())
