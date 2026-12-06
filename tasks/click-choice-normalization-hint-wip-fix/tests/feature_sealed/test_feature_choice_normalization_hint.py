import _taskmint_obs as _tm
import pytest
import click
from click.testing import CliRunner

def test_c001():
    choice = click.Choice(['foo', 'bar'])
    _tm.obs(0, (choice.suggest,))

def test_c002():
    choice = click.Choice(['foo', 'bar'], suggest=False)
    _tm.obs(1, (choice.get_invalid_choice_message('baz', ctx=None),))

def test_c003():
    choice = click.Choice(['develop', 'deploy'], suggest=False)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    _tm.obs(2, (msg,))

def test_c004():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=False))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    _tm.obs(3, (result.exit_code, result.output))

def test_c005():
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    _tm.obs(4, (choice.get_invalid_choice_message('devalop', ctx=None),))

def test_c006():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    _tm.obs(5, (choice.get_invalid_choice_message('fooo', ctx=None),))

def test_c007():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    _tm.obs(6, (choice.get_invalid_choice_message('fo', ctx=None),))

def test_c008():
    choice = click.Choice(['abc', 'acb'], suggest=True)
    msg = choice.get_invalid_choice_message('bac', ctx=None)
    _tm.obs(7, (msg,))

def test_c009():
    choice = click.Choice(['beta', 'alpha'], suggest=True)
    _tm.obs(8, (choice.get_invalid_choice_message('alph', ctx=None),))

def test_c010():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    _tm.obs(9, (choice.get_invalid_choice_message('alpa', ctx=None),))

def test_c011():
    choice = click.Choice(['destroy', 'deploy', 'develop'], suggest=True)
    _tm.obs(10, (choice.get_invalid_choice_message('develp', ctx=None),))

def test_c012():
    choice = click.Choice(['cat', 'bat'], suggest=True)
    msg = choice.get_invalid_choice_message('hat', ctx=None)
    _tm.obs(11, (msg,))

def test_c013():
    choice = click.Choice(['abcd', 'abce'], suggest=True)
    msg = choice.get_invalid_choice_message('abxy', ctx=None)
    _tm.obs(12, (msg,))

def test_c014():
    choice = click.Choice(['abcdef', 'zzzzzz'], suggest=True)
    msg = choice.get_invalid_choice_message('abcxyz', ctx=None)
    _tm.obs(13, (msg,))

def test_c015():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    msg = choice.get_invalid_choice_message('quux', ctx=None)
    _tm.obs(14, (msg,))

def test_c016():
    choice = click.Choice(['develop', 'deploy'], case_sensitive=False, suggest=True)
    _tm.obs(15, (choice.get_invalid_choice_message('DEVELP', ctx=None),))

def test_c017():
    choice = click.Choice(['Bar', 'Foo'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('FOOO', ctx=None)
    _tm.obs(16, (msg,))

def test_c018():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    _tm.obs(17, (result.stderr, result.exit_code, result.output))

def test_c019():

    @click.command()
    @click.option('--env', type=click.Choice(['cat', 'bat'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'hat'])
    _tm.obs(18, (result.stderr, result.exit_code, result.output))

def test_c020():

    @click.command()
    @click.argument('env', type=click.Choice(['deploy', 'develop'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['develp'])
    _tm.obs(19, (result.stderr, result.exit_code, result.output))

def test_c021():
    choice = click.Choice(['foo'], suggest=True)
    _tm.obs(20, (choice.suggest,))

def test_c022():
    choice = click.Choice(['abcdef', 'ghijkl'], suggest=True)
    msg = choice.get_invalid_choice_message('', ctx=None)
    _tm.obs(21, (msg,))

def test_c023():
    choice = click.Choice(['hello'], suggest=True)
    _tm.obs(22, (choice.get_invalid_choice_message('hxllo', ctx=None),))

def test_c024():
    choice = click.Choice(['omega', 'alpha'], suggest=True)
    _tm.obs(23, (choice.get_invalid_choice_message('alxa', ctx=None),))

def test_c025():
    choice = click.Choice(['abcdef', 'abxxxx'], suggest=True)
    _tm.obs(24, (choice.get_invalid_choice_message('abcdxy', ctx=None),))

def test_c026():
    choice = click.Choice(["it's", 'xyz'], suggest=True)
    _tm.obs(25, (choice.get_invalid_choice_message('its', ctx=None),))

def test_c027():
    choice = click.Choice(['a', 'A'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('b', ctx=None)
    _tm.obs(26, (msg,))

def test_c028():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['apply', 'dry-run-now'], suggest=True)
    _tm.obs(27, (choice.get_invalid_choice_message('dry_run_nw', ctx=ctx),))

def test_c029():
    _tm.obs(28, (click.Choice(['develop', 'deploy']).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=False).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=True).to_info_dict()))

def test_c030(monkeypatch):
    import gettext
    import click.types
    calls: list[str] = []

    def fake_gettext(message: str) -> str:
        calls.append(message)
        return f'[i18n]{message}'
    monkeypatch.setattr(click.types, '_', fake_gettext)
    monkeypatch.setattr(gettext, 'gettext', fake_gettext)
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    _tm.obs(29, (msg, calls))

def test_c031():
    choice = click.Choice(['stage', 'staging'], suggest=True)
    _tm.obs(30, (choice.get_invalid_choice_message('stagng', ctx=None),))

def test_c032():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry_run', 'apply'], suggest=True)
    _tm.obs(31, (choice.get_invalid_choice_message('dry_rn', ctx=ctx),))
