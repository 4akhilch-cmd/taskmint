import _taskmint_obs as _tm
import pytest
import click
from click.testing import CliRunner

def test_r1_default_suggest_false_attribute():
    choice = click.Choice(['foo', 'bar'])
    assert choice.suggest is False

def test_r1_explicit_false_message_unchanged():
    choice = click.Choice(['foo', 'bar'], suggest=False)
    _tm.obs(0, (choice.get_invalid_choice_message('baz', ctx=None),))

def test_r1_false_no_suggestion_even_for_close_match():
    choice = click.Choice(['develop', 'deploy'], suggest=False)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    _tm.obs(1, (msg,))
    _tm.obs(2, (msg,))

def test_r1_false_cli_message_unchanged():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=False))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    _tm.obs(3, (result.exit_code,))
    _tm.obs(4, (result.output,))
    _tm.obs(5, (result.output,))

def test_r2_single_substitution_suggests():
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    _tm.obs(6, (choice.get_invalid_choice_message('devalop', ctx=None),))

def test_r2_single_insertion_suggests():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    _tm.obs(7, (choice.get_invalid_choice_message('fooo', ctx=None),))

def test_r2_single_deletion_suggests():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    _tm.obs(8, (choice.get_invalid_choice_message('fo', ctx=None),))

def test_r2_transposition_not_used():
    choice = click.Choice(['abc', 'acb'], suggest=True)
    msg = choice.get_invalid_choice_message('bac', ctx=None)
    _tm.obs(9, (msg,))

def test_r3_distance_one_suggestion():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    _tm.obs(10, (choice.get_invalid_choice_message('alph', ctx=None),))

def test_r3_distance_one_insertion_suggestion():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    _tm.obs(11, (choice.get_invalid_choice_message('alpa', ctx=None),))

def test_r3_unique_minimum_among_multiple():
    choice = click.Choice(['develop', 'deploy', 'destroy'], suggest=True)
    _tm.obs(12, (choice.get_invalid_choice_message('develp', ctx=None),))

def test_r4_tie_no_suggestion():
    choice = click.Choice(['cat', 'bat'], suggest=True)
    msg = choice.get_invalid_choice_message('hat', ctx=None)
    _tm.obs(13, (msg,))
    _tm.obs(14, (msg,))

def test_r4_tie_at_distance_two_no_suggestion():
    choice = click.Choice(['abcd', 'abce'], suggest=True)
    msg = choice.get_invalid_choice_message('abxy', ctx=None)
    _tm.obs(15, (msg,))
    _tm.obs(16, (msg,))

def test_r5_distance_three_no_suggestion():
    choice = click.Choice(['abcdef', 'zzzzzz'], suggest=True)
    msg = choice.get_invalid_choice_message('abcxyz', ctx=None)
    _tm.obs(17, (msg,))
    _tm.obs(18, (msg,))

def test_r5_far_off_no_suggestion():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    msg = choice.get_invalid_choice_message('quux', ctx=None)
    _tm.obs(19, (msg,))
    _tm.obs(20, (msg,))

def test_r6_case_insensitive_exact_example():
    choice = click.Choice(['develop', 'deploy'], case_sensitive=False, suggest=True)
    _tm.obs(21, (choice.get_invalid_choice_message('DEVELP', ctx=None),))

def test_r6_case_insensitive_suggestion_uses_normalized_choice():
    choice = click.Choice(['Foo', 'Bar'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('FOOO', ctx=None)
    _tm.obs(22, (msg,))

def test_r7_cli_stderr_contains_suggestion():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    _tm.obs(23, (result.exit_code,))
    _tm.obs(24, (result.stderr,))

def test_r7_cli_no_suggestion_on_tie():

    @click.command()
    @click.option('--env', type=click.Choice(['cat', 'bat'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'hat'])
    _tm.obs(25, (result.exit_code,))
    _tm.obs(26, (result.stderr,))
    _tm.obs(27, (result.stderr,))

def test_r7_cli_argument_suggestion():

    @click.command()
    @click.argument('env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['develp'])
    _tm.obs(28, (result.exit_code,))
    _tm.obs(29, (result.stderr,))

def test_r3_suggest_attribute_true():
    choice = click.Choice(['foo'], suggest=True)
    assert choice.suggest is True

def test_r5_empty_input_no_suggestion():
    choice = click.Choice(['abcdef', 'ghijkl'], suggest=True)
    msg = choice.get_invalid_choice_message('', ctx=None)
    _tm.obs(30, (msg,))
    _tm.obs(31, (msg,))

def test_r3_single_choice_distance_one():
    choice = click.Choice(['hello'], suggest=True)
    _tm.obs(32, (choice.get_invalid_choice_message('hxllo', ctx=None),))

def test_r3_true_distance_two_suggests():
    choice = click.Choice(['alpha', 'omega'], suggest=True)
    _tm.obs(33, (choice.get_invalid_choice_message('alxa', ctx=None),))

def test_r3_unique_minimum_at_two_with_runner_up_at_three():
    choice = click.Choice(['abcdef', 'abxxxx'], suggest=True)
    _tm.obs(34, (choice.get_invalid_choice_message('abcdxy', ctx=None),))

def test_r3_suggestion_rendered_with_repr():
    choice = click.Choice(["it's", 'xyz'], suggest=True)
    _tm.obs(35, (choice.get_invalid_choice_message('its', ctx=None),))

def test_r4_duplicate_normalized_choices_count_once():
    choice = click.Choice(['a', 'A'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('b', ctx=None)
    _tm.obs(36, (msg,))

def test_r6_token_normalize_func_applied():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry-run-now', 'apply'], suggest=True)
    _tm.obs(37, (choice.get_invalid_choice_message('dry_run_nw', ctx=ctx),))

def test_r1_to_info_dict_unchanged():
    expected = {'param_type': 'Choice', 'name': 'choice', 'choices': ('develop', 'deploy'), 'case_sensitive': True}
    _tm.obs(38, (click.Choice(['develop', 'deploy']).to_info_dict(), expected))
    _tm.obs(39, (click.Choice(['develop', 'deploy'], suggest=False).to_info_dict(), expected))
    _tm.obs(40, (click.Choice(['develop', 'deploy'], suggest=True).to_info_dict(), expected))

def test_r3_suggestion_suffix_uses_gettext(monkeypatch):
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
    _tm.obs(41, (msg,))
    _tm.obs(42, (msg,))
    assert any(('Did you mean' in c and 'develop' not in c for c in calls))

def test_r3_distance_one_beats_distance_two():
    choice = click.Choice(['staging', 'stage'], suggest=True)
    _tm.obs(43, (choice.get_invalid_choice_message('stagng', ctx=None),))

def test_r6_token_normalize_func_applied_to_choices():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry_run', 'apply'], suggest=True)
    _tm.obs(44, (choice.get_invalid_choice_message('dry_rn', ctx=ctx),))
