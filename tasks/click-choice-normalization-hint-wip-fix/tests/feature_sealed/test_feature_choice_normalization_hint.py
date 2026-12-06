import _taskmint_obs as _tm
import pytest
import click
from click.testing import CliRunner

def test_c001():
    choice = click.Choice(['foo', 'bar'])
    with _tm.raises(0):
        _tm.obs(1, (choice.suggest,))
    _tm.obs(2, ())

def test_c002():
    choice = click.Choice(['foo', 'bar'], suggest=False)
    with _tm.raises(3):
        _tm.obs(4, (choice.get_invalid_choice_message('baz', ctx=None),))
    _tm.obs(5, ())

def test_c003():
    choice = click.Choice(['develop', 'deploy'], suggest=False)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    with _tm.raises(6):
        _tm.obs(7, (msg,))
    _tm.obs(8, ())

def test_c004():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=False))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    with _tm.raises(9):
        _tm.obs(10, (result.exit_code, result.output))
    _tm.obs(11, ())

def test_c005():
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    with _tm.raises(12):
        _tm.obs(13, (choice.get_invalid_choice_message('devalop', ctx=None),))
    _tm.obs(14, ())

def test_c006():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    with _tm.raises(15):
        _tm.obs(16, (choice.get_invalid_choice_message('fooo', ctx=None),))
    _tm.obs(17, ())

def test_c007():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    with _tm.raises(18):
        _tm.obs(19, (choice.get_invalid_choice_message('fo', ctx=None),))
    _tm.obs(20, ())

def test_c008():
    choice = click.Choice(['abc', 'acb'], suggest=True)
    msg = choice.get_invalid_choice_message('bac', ctx=None)
    with _tm.raises(21):
        _tm.obs(22, (msg,))
    _tm.obs(23, ())

def test_c009():
    choice = click.Choice(['beta', 'alpha'], suggest=True)
    with _tm.raises(24):
        _tm.obs(25, (choice.get_invalid_choice_message('alph', ctx=None),))
    _tm.obs(26, ())

def test_c010():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    with _tm.raises(27):
        _tm.obs(28, (choice.get_invalid_choice_message('alpa', ctx=None),))
    _tm.obs(29, ())

def test_c011():
    choice = click.Choice(['destroy', 'deploy', 'develop'], suggest=True)
    with _tm.raises(30):
        _tm.obs(31, (choice.get_invalid_choice_message('develp', ctx=None),))
    _tm.obs(32, ())

def test_c012():
    choice = click.Choice(['cat', 'bat'], suggest=True)
    msg = choice.get_invalid_choice_message('hat', ctx=None)
    with _tm.raises(33):
        _tm.obs(34, (msg,))
    _tm.obs(35, ())

def test_c013():
    choice = click.Choice(['abcd', 'abce'], suggest=True)
    msg = choice.get_invalid_choice_message('abxy', ctx=None)
    with _tm.raises(36):
        _tm.obs(37, (msg,))
    _tm.obs(38, ())

def test_c014():
    choice = click.Choice(['abcdef', 'zzzzzz'], suggest=True)
    msg = choice.get_invalid_choice_message('abcxyz', ctx=None)
    with _tm.raises(39):
        _tm.obs(40, (msg,))
    _tm.obs(41, ())

def test_c015():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    msg = choice.get_invalid_choice_message('quux', ctx=None)
    with _tm.raises(42):
        _tm.obs(43, (msg,))
    _tm.obs(44, ())

def test_c016():
    choice = click.Choice(['develop', 'deploy'], case_sensitive=False, suggest=True)
    with _tm.raises(45):
        _tm.obs(46, (choice.get_invalid_choice_message('DEVELP', ctx=None),))
    _tm.obs(47, ())

def test_c017():
    choice = click.Choice(['Bar', 'Foo'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('FOOO', ctx=None)
    with _tm.raises(48):
        _tm.obs(49, (msg,))
    _tm.obs(50, ())

def test_c018():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    with _tm.raises(51):
        _tm.obs(52, (result.stderr, result.exit_code, result.output))
    _tm.obs(53, ())

def test_c019():

    @click.command()
    @click.option('--env', type=click.Choice(['cat', 'bat'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'hat'])
    with _tm.raises(54):
        _tm.obs(55, (result.stderr, result.exit_code, result.output))
    _tm.obs(56, ())

def test_c020():

    @click.command()
    @click.argument('env', type=click.Choice(['deploy', 'develop'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['develp'])
    with _tm.raises(57):
        _tm.obs(58, (result.stderr, result.exit_code, result.output))
    _tm.obs(59, ())

def test_c021():
    choice = click.Choice(['foo'], suggest=True)
    with _tm.raises(60):
        _tm.obs(61, (choice.suggest,))
    _tm.obs(62, ())

def test_c022():
    choice = click.Choice(['abcdef', 'ghijkl'], suggest=True)
    msg = choice.get_invalid_choice_message('', ctx=None)
    with _tm.raises(63):
        _tm.obs(64, (msg,))
    _tm.obs(65, ())

def test_c023():
    choice = click.Choice(['hello'], suggest=True)
    with _tm.raises(66):
        _tm.obs(67, (choice.get_invalid_choice_message('hxllo', ctx=None),))
    _tm.obs(68, ())

def test_c024():
    choice = click.Choice(['omega', 'alpha'], suggest=True)
    with _tm.raises(69):
        _tm.obs(70, (choice.get_invalid_choice_message('alxa', ctx=None),))
    _tm.obs(71, ())

def test_c025():
    choice = click.Choice(['abcdef', 'abxxxx'], suggest=True)
    with _tm.raises(72):
        _tm.obs(73, (choice.get_invalid_choice_message('abcdxy', ctx=None),))
    _tm.obs(74, ())

def test_c026():
    choice = click.Choice(["it's", 'xyz'], suggest=True)
    with _tm.raises(75):
        _tm.obs(76, (choice.get_invalid_choice_message('its', ctx=None),))
    _tm.obs(77, ())

def test_c027():
    choice = click.Choice(['a', 'A'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('b', ctx=None)
    with _tm.raises(78):
        _tm.obs(79, (msg,))
    _tm.obs(80, ())

def test_c028():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['apply', 'dry-run-now'], suggest=True)
    with _tm.raises(81):
        _tm.obs(82, (choice.get_invalid_choice_message('dry_run_nw', ctx=ctx),))
    _tm.obs(83, ())

def test_c029():
    with _tm.raises(84):
        _tm.obs(85, (click.Choice(['develop', 'deploy']).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=False).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=True).to_info_dict()))
    _tm.obs(86, ())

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
    with _tm.raises(87):
        _tm.obs(88, (msg, calls))
    _tm.obs(89, ())

def test_c031():
    choice = click.Choice(['stage', 'staging'], suggest=True)
    with _tm.raises(90):
        _tm.obs(91, (choice.get_invalid_choice_message('stagng', ctx=None),))
    _tm.obs(92, ())

def test_c032():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry_run', 'apply'], suggest=True)
    with _tm.raises(93):
        _tm.obs(94, (choice.get_invalid_choice_message('dry_rn', ctx=ctx),))
    _tm.obs(95, ())
