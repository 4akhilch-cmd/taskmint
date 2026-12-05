import pytest
import click
from click.testing import CliRunner


def test_r1_default_suggest_false_attribute():
    choice = click.Choice(['foo', 'bar'])
    assert choice.suggest is False


def test_r1_explicit_false_message_unchanged():
    choice = click.Choice(['foo', 'bar'], suggest=False)
    assert choice.get_invalid_choice_message('baz', ctx=None) == (
        "'baz' is not one of 'foo', 'bar'."
    )


def test_r1_false_no_suggestion_even_for_close_match():
    choice = click.Choice(['develop', 'deploy'], suggest=False)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    assert msg == "'develp' is not one of 'develop', 'deploy'."
    assert 'Did you mean' not in msg


def test_r1_false_cli_message_unchanged():
    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=False))
    def cli(env):
        pass

    result = CliRunner().invoke(cli, ['--env', 'develp'])
    assert result.exit_code == 2
    assert "'develp' is not one of 'develop', 'deploy'." in result.output
    assert 'Did you mean' not in result.output


def test_r2_single_substitution_suggests():
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    assert choice.get_invalid_choice_message('devalop', ctx=None) == (
        "'devalop' is not one of 'develop', 'deploy'. Did you mean 'develop'?"
    )


def test_r2_single_insertion_suggests():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    assert choice.get_invalid_choice_message('fooo', ctx=None) == (
        "'fooo' is not one of 'foo', 'bar'. Did you mean 'foo'?"
    )


def test_r2_single_deletion_suggests():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    assert choice.get_invalid_choice_message('fo', ctx=None) == (
        "'fo' is not one of 'foo', 'bar'. Did you mean 'foo'?"
    )


def test_r2_transposition_not_used():
    choice = click.Choice(['abc', 'acb'], suggest=True)
    msg = choice.get_invalid_choice_message('bac', ctx=None)
    assert msg == "'bac' is not one of 'abc', 'acb'."


def test_r3_distance_one_suggestion():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    assert choice.get_invalid_choice_message('alph', ctx=None) == (
        "'alph' is not one of 'alpha', 'beta'. Did you mean 'alpha'?"
    )


def test_r3_distance_one_insertion_suggestion():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    assert choice.get_invalid_choice_message('alpa', ctx=None) == (
        "'alpa' is not one of 'alpha', 'beta'. Did you mean 'alpha'?"
    )


def test_r3_unique_minimum_among_multiple():
    choice = click.Choice(['develop', 'deploy', 'destroy'], suggest=True)
    assert choice.get_invalid_choice_message('develp', ctx=None) == (
        "'develp' is not one of 'develop', 'deploy', 'destroy'. "
        "Did you mean 'develop'?"
    )


def test_r4_tie_no_suggestion():
    choice = click.Choice(['cat', 'bat'], suggest=True)
    msg = choice.get_invalid_choice_message('hat', ctx=None)
    assert msg == "'hat' is not one of 'cat', 'bat'."
    assert 'Did you mean' not in msg


def test_r4_tie_at_distance_two_no_suggestion():
    choice = click.Choice(['abcd', 'abce'], suggest=True)
    msg = choice.get_invalid_choice_message('abxy', ctx=None)
    assert msg == "'abxy' is not one of 'abcd', 'abce'."
    assert 'Did you mean' not in msg


def test_r5_distance_three_no_suggestion():
    choice = click.Choice(['abcdef', 'zzzzzz'], suggest=True)
    msg = choice.get_invalid_choice_message('abcxyz', ctx=None)
    assert msg == "'abcxyz' is not one of 'abcdef', 'zzzzzz'."
    assert 'Did you mean' not in msg


def test_r5_far_off_no_suggestion():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    msg = choice.get_invalid_choice_message('quux', ctx=None)
    assert msg == "'quux' is not one of 'foo', 'bar'."
    assert 'Did you mean' not in msg


def test_r6_case_insensitive_exact_example():
    choice = click.Choice(['develop', 'deploy'], case_sensitive=False, suggest=True)
    assert choice.get_invalid_choice_message('DEVELP', ctx=None) == (
        "'DEVELP' is not one of 'develop', 'deploy'. Did you mean 'develop'?"
    )


def test_r6_case_insensitive_suggestion_uses_normalized_choice():
    choice = click.Choice(['Foo', 'Bar'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('FOOO', ctx=None)
    assert msg == "'FOOO' is not one of 'foo', 'bar'. Did you mean 'foo'?"


def test_r7_cli_stderr_contains_suggestion():
    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass

    result = CliRunner().invoke(cli, ['--env', 'develp'])
    assert result.exit_code == 2
    assert (
        "'develp' is not one of 'develop', 'deploy'. Did you mean 'develop'?"
        in result.stderr
    )


def test_r7_cli_no_suggestion_on_tie():
    @click.command()
    @click.option('--env', type=click.Choice(['cat', 'bat'], suggest=True))
    def cli(env):
        pass

    result = CliRunner().invoke(cli, ['--env', 'hat'])
    assert result.exit_code == 2
    assert "'hat' is not one of 'cat', 'bat'." in result.stderr
    assert 'Did you mean' not in result.stderr


def test_r7_cli_argument_suggestion():
    @click.command()
    @click.argument('env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass

    result = CliRunner().invoke(cli, ['develp'])
    assert result.exit_code == 2
    assert (
        "'develp' is not one of 'develop', 'deploy'. Did you mean 'develop'?"
        in result.stderr
    )


def test_r3_suggest_attribute_true():
    choice = click.Choice(['foo'], suggest=True)
    assert choice.suggest is True


def test_r5_empty_input_no_suggestion():
    choice = click.Choice(['abcdef', 'ghijkl'], suggest=True)
    msg = choice.get_invalid_choice_message('', ctx=None)
    assert msg == "'' is not one of 'abcdef', 'ghijkl'."
    assert 'Did you mean' not in msg


def test_r3_single_choice_distance_one():
    choice = click.Choice(['hello'], suggest=True)
    assert choice.get_invalid_choice_message('hxllo', ctx=None) == (
        "'hxllo' is not 'hello'. Did you mean 'hello'?"
    )


def test_r3_true_distance_two_suggests():
    # 'alxa' -> 'alpha': substitute x->p, insert h = 2; 'alxa' -> 'omega' is farther
    choice = click.Choice(['alpha', 'omega'], suggest=True)
    assert choice.get_invalid_choice_message('alxa', ctx=None) == (
        "'alxa' is not one of 'alpha', 'omega'. Did you mean 'alpha'?"
    )


def test_r3_unique_minimum_at_two_with_runner_up_at_three():
    # 'abcdxy' -> 'abcdef' = 2, 'abcdxy' -> 'abxxxx' = 3
    choice = click.Choice(['abcdef', 'abxxxx'], suggest=True)
    assert choice.get_invalid_choice_message('abcdxy', ctx=None) == (
        "'abcdxy' is not one of 'abcdef', 'abxxxx'. Did you mean 'abcdef'?"
    )


def test_r3_suggestion_rendered_with_repr():
    choice = click.Choice(["it's", 'xyz'], suggest=True)
    assert choice.get_invalid_choice_message('its', ctx=None) == (
        """'its' is not one of "it's", 'xyz'. Did you mean "it's"?"""
    )


def test_r4_duplicate_normalized_choices_count_once():
    choice = click.Choice(['a', 'A'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('b', ctx=None)
    assert msg.endswith(" Did you mean 'a'?")


def test_r6_token_normalize_func_applied():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry-run-now', 'apply'], suggest=True)
    # raw distance is 3 (no hint); after token_normalize_func it is 1
    assert choice.get_invalid_choice_message('dry_run_nw', ctx=ctx) == (
        "'dry_run_nw' is not one of 'dry-run-now', 'apply'. Did you mean 'dry-run-now'?"
    )


def test_r1_to_info_dict_unchanged():
    expected = {
        'param_type': 'Choice',
        'name': 'choice',
        'choices': ('develop', 'deploy'),
        'case_sensitive': True,
    }
    assert click.Choice(['develop', 'deploy']).to_info_dict() == expected
    assert click.Choice(['develop', 'deploy'], suggest=False).to_info_dict() == expected
    assert click.Choice(['develop', 'deploy'], suggest=True).to_info_dict() == expected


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

    assert '[i18n]' in msg
    assert "Did you mean 'develop'?" in msg
    assert any('Did you mean' in c and 'develop' not in c for c in calls)


def test_r3_distance_one_beats_distance_two():
    # both choices are within 2, but only 'staging' has the minimal distance (1 vs 2)
    choice = click.Choice(['staging', 'stage'], suggest=True)
    assert choice.get_invalid_choice_message('stagng', ctx=None) == (
        "'stagng' is not one of 'staging', 'stage'. Did you mean 'staging'?"
    )


def test_r6_token_normalize_func_applied_to_choices():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry_run', 'apply'], suggest=True)
    assert choice.get_invalid_choice_message('dry_rn', ctx=ctx) == (
        "'dry_rn' is not one of 'dry-run', 'apply'. Did you mean 'dry-run'?"
    )
