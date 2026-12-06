import _taskmint_obs as _tm
import pytest
import click
from click.testing import CliRunner

def test_c001():
    choice = click.Choice(['foo', 'bar'])
    _tm.obs(0, (choice.suggest,))
    _tm.obs(1, ())

def test_c002():
    choice = click.Choice(['foo', 'bar'], suggest=False)
    _tm.obs(2, (choice.get_invalid_choice_message('baz', ctx=None),))
    _tm.obs(3, ())

def test_c003():
    choice = click.Choice(['develop', 'deploy'], suggest=False)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    _tm.obs(4, (msg,))
    _tm.obs(5, ())

def test_c004():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=False))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    _tm.obs(6, (result.exit_code, result.output))
    _tm.obs(7, ())

def test_c005():
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    _tm.obs(8, (choice.get_invalid_choice_message('devalop', ctx=None),))
    _tm.obs(9, ())

def test_c006():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    _tm.obs(10, (choice.get_invalid_choice_message('fooo', ctx=None),))
    _tm.obs(11, ())

def test_c007():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    _tm.obs(12, (choice.get_invalid_choice_message('fo', ctx=None),))
    _tm.obs(13, ())

def test_c008():
    choice = click.Choice(['abc', 'acb'], suggest=True)
    msg = choice.get_invalid_choice_message('bac', ctx=None)
    _tm.obs(14, (msg,))
    _tm.obs(15, ())

def test_c009():
    choice = click.Choice(['beta', 'alpha'], suggest=True)
    _tm.obs(16, (choice.get_invalid_choice_message('alph', ctx=None),))
    _tm.obs(17, ())

def test_c010():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    _tm.obs(18, (choice.get_invalid_choice_message('alpa', ctx=None),))
    _tm.obs(19, ())

def test_c011():
    choice = click.Choice(['destroy', 'deploy', 'develop'], suggest=True)
    _tm.obs(20, (choice.get_invalid_choice_message('develp', ctx=None),))
    _tm.obs(21, ())

def test_c012():
    choice = click.Choice(['cat', 'bat'], suggest=True)
    msg = choice.get_invalid_choice_message('hat', ctx=None)
    _tm.obs(22, (msg,))
    _tm.obs(23, ())

def test_c013():
    choice = click.Choice(['abcd', 'abce'], suggest=True)
    msg = choice.get_invalid_choice_message('abxy', ctx=None)
    _tm.obs(24, (msg,))
    _tm.obs(25, ())

def test_c014():
    choice = click.Choice(['abcdef', 'zzzzzz'], suggest=True)
    msg = choice.get_invalid_choice_message('abcxyz', ctx=None)
    _tm.obs(26, (msg,))
    _tm.obs(27, ())

def test_c015():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    msg = choice.get_invalid_choice_message('quux', ctx=None)
    _tm.obs(28, (msg,))
    _tm.obs(29, ())

def test_c016():
    choice = click.Choice(['develop', 'deploy'], case_sensitive=False, suggest=True)
    _tm.obs(30, (choice.get_invalid_choice_message('DEVELP', ctx=None),))
    _tm.obs(31, ())

def test_c017():
    choice = click.Choice(['Bar', 'Foo'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('FOOO', ctx=None)
    _tm.obs(32, (msg,))
    _tm.obs(33, ())

def test_c018():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    _tm.obs(34, (result.stderr, result.exit_code, result.output))
    _tm.obs(35, ())

def test_c019():

    @click.command()
    @click.option('--env', type=click.Choice(['cat', 'bat'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'hat'])
    _tm.obs(36, (result.stderr, result.exit_code, result.output))
    _tm.obs(37, ())

def test_c020():

    @click.command()
    @click.argument('env', type=click.Choice(['deploy', 'develop'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['develp'])
    _tm.obs(38, (result.stderr, result.exit_code, result.output))
    _tm.obs(39, ())

def test_c021():
    choice = click.Choice(['foo'], suggest=True)
    _tm.obs(40, (choice.suggest,))
    _tm.obs(41, ())

def test_c022():
    choice = click.Choice(['abcdef', 'ghijkl'], suggest=True)
    msg = choice.get_invalid_choice_message('', ctx=None)
    _tm.obs(42, (msg,))
    _tm.obs(43, ())

def test_c023():
    choice = click.Choice(['hello'], suggest=True)
    _tm.obs(44, (choice.get_invalid_choice_message('hxllo', ctx=None),))
    _tm.obs(45, ())

def test_c024():
    choice = click.Choice(['omega', 'alpha'], suggest=True)
    _tm.obs(46, (choice.get_invalid_choice_message('alxa', ctx=None),))
    _tm.obs(47, ())

def test_c025():
    choice = click.Choice(['abcdef', 'abxxxx'], suggest=True)
    _tm.obs(48, (choice.get_invalid_choice_message('abcdxy', ctx=None),))
    _tm.obs(49, ())

def test_c026():
    choice = click.Choice(["it's", 'xyz'], suggest=True)
    _tm.obs(50, (choice.get_invalid_choice_message('its', ctx=None),))
    _tm.obs(51, ())

def test_c027():
    choice = click.Choice(['a', 'A'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('b', ctx=None)
    _tm.obs(52, (msg,))
    _tm.obs(53, ())

def test_c028():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['apply', 'dry-run-now'], suggest=True)
    _tm.obs(54, (choice.get_invalid_choice_message('dry_run_nw', ctx=ctx),))
    _tm.obs(55, ())

def test_c029():
    _tm.obs(56, (click.Choice(['develop', 'deploy']).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=False).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=True).to_info_dict()))
    _tm.obs(57, ())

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
    _tm.obs(58, (msg, calls))
    _tm.obs(59, ())

def test_c031():
    choice = click.Choice(['stage', 'staging'], suggest=True)
    _tm.obs(60, (choice.get_invalid_choice_message('stagng', ctx=None),))
    _tm.obs(61, ())

def test_c032():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry_run', 'apply'], suggest=True)
    _tm.obs(62, (choice.get_invalid_choice_message('dry_rn', ctx=ctx),))
    _tm.obs(63, ())
