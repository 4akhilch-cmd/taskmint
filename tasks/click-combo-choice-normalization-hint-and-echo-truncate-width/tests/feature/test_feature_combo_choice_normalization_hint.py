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
    choice = click.Choice(['bar', 'foo'], suggest=True)
    assert choice.get_invalid_choice_message('fooo', ctx=None) == (
        "'fooo' is not one of 'bar', 'foo'. Did you mean 'foo'?"
    )


def test_r2_single_deletion_suggests():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    assert choice.get_invalid_choice_message('fo', ctx=None) == (
        "'fo' is not one of 'bar', 'foo'. Did you mean 'foo'?"
    )


def test_r2_transposition_not_used():
    choice = click.Choice(['abc', 'acb'], suggest=True)
    msg = choice.get_invalid_choice_message('bac', ctx=None)
    assert msg == "'bac' is not one of 'abc', 'acb'."


def test_r3_distance_one_suggestion():
    choice = click.Choice(['beta', 'alpha'], suggest=True)
    assert choice.get_invalid_choice_message('alph', ctx=None) == (
        "'alph' is not one of 'beta', 'alpha'. Did you mean 'alpha'?"
    )


def test_r3_distance_one_insertion_suggestion():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    assert choice.get_invalid_choice_message('alpa', ctx=None) == (
        "'alpa' is not one of 'alpha', 'beta'. Did you mean 'alpha'?"
    )


def test_r3_unique_minimum_among_multiple():
    choice = click.Choice(['destroy', 'deploy', 'develop'], suggest=True)
    assert choice.get_invalid_choice_message('develp', ctx=None) == (
        "'develp' is not one of 'destroy', 'deploy', 'develop'. "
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
    choice = click.Choice(['Bar', 'Foo'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('FOOO', ctx=None)
    assert msg == "'FOOO' is not one of 'bar', 'foo'. Did you mean 'foo'?"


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
    @click.argument('env', type=click.Choice(['deploy', 'develop'], suggest=True))
    def cli(env):
        pass

    result = CliRunner().invoke(cli, ['develp'])
    assert result.exit_code == 2
    assert (
        "'develp' is not one of 'deploy', 'develop'. Did you mean 'develop'?"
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
    choice = click.Choice(['omega', 'alpha'], suggest=True)
    assert choice.get_invalid_choice_message('alxa', ctx=None) == (
        "'alxa' is not one of 'omega', 'alpha'. Did you mean 'alpha'?"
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
    choice = click.Choice(['apply', 'dry-run-now'], suggest=True)
    # raw distance is 3 (no hint); after token_normalize_func it is 1
    assert choice.get_invalid_choice_message('dry_run_nw', ctx=ctx) == (
        "'dry_run_nw' is not one of 'apply', 'dry-run-now'. Did you mean 'dry-run-now'?"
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
    choice = click.Choice(['stage', 'staging'], suggest=True)
    assert choice.get_invalid_choice_message('stagng', ctx=None) == (
        "'stagng' is not one of 'stage', 'staging'. Did you mean 'staging'?"
    )


def test_r6_token_normalize_func_applied_to_choices():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry_run', 'apply'], suggest=True)
    assert choice.get_invalid_choice_message('dry_rn', ctx=ctx) == (
        "'dry_rn' is not one of 'dry-run', 'apply'. Did you mean 'dry-run'?"
    )


# ---- Part 2 ----

import io

import pytest

import click
from click.testing import CliRunner


# ---------------------------------------------------------------------------
# R1: max_width=None leaves output unchanged
# ---------------------------------------------------------------------------

def test_r1_echo_none_unchanged():
    buf = io.StringIO()
    click.echo("abc", file=buf, max_width=None)
    assert buf.getvalue() == "abc\n"


def test_r1_secho_none_unchanged():
    buf = io.StringIO()
    click.secho("abc", file=buf, max_width=None)
    assert buf.getvalue() == "abc\n"


def test_r1_echo_none_long_message_unchanged():
    buf = io.StringIO()
    click.echo("abcdefghijklmnopqrst", file=buf, max_width=None)
    assert buf.getvalue() == "abcdefghijklmnopqrst\n"


def test_r1_echo_none_multiline_unchanged():
    buf = io.StringIO()
    click.echo("one\nabcdefghijklmnopqrst", file=buf, max_width=None)
    assert buf.getvalue() == "one\nabcdefghijklmnopqrst\n"


# ---------------------------------------------------------------------------
# R2: truncation to max_width - 3 visible chars plus "..."
# ---------------------------------------------------------------------------

def test_r2_echo_truncates_with_newline():
    buf = io.StringIO()
    click.echo("abcdefghijklmnopqrst", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefg...\n"


def test_r2_echo_truncates_without_newline():
    buf = io.StringIO()
    click.echo("abcdefghijklmnopqrst", file=buf, max_width=10, nl=False)
    assert buf.getvalue() == "abcdefg..."


def test_r2_echo_truncates_at_minimum_width_three():
    buf = io.StringIO()
    click.echo("abcdefghijklmnopqrst", file=buf, max_width=3)
    assert buf.getvalue() == "...\n"


def test_r2_echo_truncates_one_over_width():
    buf = io.StringIO()
    click.echo("abcdefghijk", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefg...\n"


def test_r2_echo_truncates_width_four():
    # keep = 4 - 3 = 1 visible char retained, then "...".
    buf = io.StringIO()
    click.echo("abcdefghijklmnopqrst", file=buf, max_width=4)
    assert buf.getvalue() == "a...\n"


def test_r2_echo_truncates_width_seven():
    # keep = 7 - 3 = 4 visible chars retained, then "...".
    buf = io.StringIO()
    click.echo("abcdefghijklmnopqrst", file=buf, max_width=7)
    assert buf.getvalue() == "abcd...\n"


# ---------------------------------------------------------------------------
# R3: truncation measured by term_len; ANSI codes preserved
# ---------------------------------------------------------------------------

def test_r3_echo_ansi_preserved():
    buf = io.StringIO()
    click.echo(
        click.style("abcdefghijklmnopqrst", fg="green"),
        file=buf,
        max_width=10,
        color=True,
    )
    assert buf.getvalue() == "\033[32mabcdefg...\033[0m\n"


def test_r3_echo_ansi_does_not_count_toward_width():
    # Visible text is exactly 10 chars, so no truncation despite ANSI codes.
    buf = io.StringIO()
    click.echo(
        click.style("abcdefghij", fg="green"),
        file=buf,
        max_width=10,
        color=True,
    )
    assert buf.getvalue() == "\033[32mabcdefghij\033[0m\n"


def test_r3_echo_ansi_truncation_keeps_marker_before_reset():
    # Marker must appear after the retained text and before the reset code.
    buf = io.StringIO()
    click.echo(
        click.style("abcdefghijklmnopqrst", fg="red"),
        file=buf,
        max_width=6,
        color=True,
    )
    assert buf.getvalue() == "\033[31mabc...\033[0m\n"


# ---------------------------------------------------------------------------
# R4: multi-line messages truncated per line
# ---------------------------------------------------------------------------

def test_r4_echo_multiline_truncates_each_line():
    buf = io.StringIO()
    click.echo("one\nabcdefghijklmnopqrst", file=buf, max_width=10)
    assert buf.getvalue() == "one\nabcdefg...\n"


def test_r4_echo_multiline_all_long_lines():
    buf = io.StringIO()
    click.echo("abcdefghijklmnopqrst\n0123456789abcdefghij", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefg...\n0123456...\n"


def test_r4_echo_multiline_no_newline():
    buf = io.StringIO()
    click.echo("one\nabcdefghijklmnopqrst", file=buf, max_width=10, nl=False)
    assert buf.getvalue() == "one\nabcdefg..."


def test_r4_echo_multiline_short_lines_untouched():
    # Short lines are preserved verbatim; only long lines get the marker.
    buf = io.StringIO()
    click.echo("ab\nabcdefghijklmnopqrst\ncd", file=buf, max_width=10)
    assert buf.getvalue() == "ab\nabcdefg...\ncd\n"


def test_r4_echo_multiline_trailing_newline_not_extra_line():
    # A trailing newline in the message must not produce a spurious marker.
    buf = io.StringIO()
    click.echo("abcdefghijklmnopqrst\n", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefg...\n\n"


# ---------------------------------------------------------------------------
# R5: line exactly max_width is not truncated
# ---------------------------------------------------------------------------

def test_r5_echo_exact_width_not_truncated():
    buf = io.StringIO()
    click.echo("abcdefghij", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefghij\n"


def test_r5_echo_exact_width_no_marker():
    buf = io.StringIO()
    click.echo("abcdefghij", file=buf, max_width=10, nl=False)
    assert buf.getvalue() == "abcdefghij"


def test_r5_echo_exact_width_minimum_three():
    # Exactly 3 visible chars at max_width=3: no truncation, no marker.
    buf = io.StringIO()
    click.echo("abc", file=buf, max_width=3)
    assert buf.getvalue() == "abc\n"


def test_r5_echo_exact_width_multiline():
    buf = io.StringIO()
    click.echo("abcdefghij\nabcdefghijk", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefghij\nabcdefg...\n"


# ---------------------------------------------------------------------------
# R6: non-string messages stringified; bytes unaffected
# ---------------------------------------------------------------------------

def test_r6_echo_int_stringified_and_truncated():
    buf = io.StringIO()
    click.echo(12345678901234567890, file=buf, max_width=10)
    assert buf.getvalue() == "1234567...\n"


def test_r6_echo_int_exact_width_not_truncated():
    buf = io.StringIO()
    click.echo(1234567890, file=buf, max_width=10)
    assert buf.getvalue() == "1234567890\n"


def test_r6_echo_bytes_not_truncated():
    buf = io.BytesIO()
    click.echo(b"abcdefghijklmnopqrst", file=buf, max_width=10)
    assert buf.getvalue() == b"abcdefghijklmnopqrst\n"


def test_r6_echo_bytearray_not_truncated():
    buf = io.BytesIO()
    click.echo(bytearray(b"abcdefghijklmnopqrst"), file=buf, max_width=10)
    assert buf.getvalue() == b"abcdefghijklmnopqrst\n"


# ---------------------------------------------------------------------------
# R7: secho applies styles before truncation
# ---------------------------------------------------------------------------

def test_r7_secho_styles_before_truncation():
    buf = io.StringIO()
    click.secho("abcdefghijklmnopqrst", fg="green", file=buf, max_width=10, color=True)
    assert buf.getvalue() == "\033[32mabcdefg...\033[0m\n"


def test_r7_secho_max_width_not_treated_as_style():
    # If max_width were treated as a style keyword, this would raise or
    # produce unexpected output. It must simply truncate.
    buf = io.StringIO()
    click.secho("abcdefghijklmnopqrst", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefg...\n"


def test_r7_secho_returns_none():
    buf = io.StringIO()
    result = click.secho("abcdefghijklmnopqrst", file=buf, max_width=10)
    assert result is None


def test_r7_secho_exact_width_styled_not_truncated():
    buf = io.StringIO()
    click.secho("abcdefghij", fg="green", file=buf, max_width=10, color=True)
    assert buf.getvalue() == "\033[32mabcdefghij\033[0m\n"


# ---------------------------------------------------------------------------
# CLI integration via CliRunner
# ---------------------------------------------------------------------------

def test_r2_cli_echo_truncates(runner):
    @click.command()
    def cli():
        click.echo("abcdefghijklmnopqrst", max_width=10)

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "abcdefg...\n"


def test_r7_cli_secho_truncates(runner):
    @click.command()
    def cli():
        click.secho("abcdefghijklmnopqrst", fg="green", max_width=10)

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "abcdefg...\n"


def test_r1_cli_echo_none_unchanged(runner):
    @click.command()
    def cli():
        click.echo("abcdefghijklmnopqrst", max_width=None)

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "abcdefghijklmnopqrst\n"


def test_r3_multi_style_line():
    s = click.style("abc", fg="red") + click.style("defghijklmnop", fg="blue")
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    assert buf.getvalue() == "\x1b[31mabc\x1b[0m\x1b[34mde...\x1b[0m\n"


def test_r3_codes_after_cut_preserved_in_order():
    s = click.style("abc", fg="red") + click.style("defghijklmnop", fg="blue")
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=6, color=True)
    assert buf.getvalue() == "\x1b[31mabc...\x1b[0m\x1b[34m\x1b[0m\n"


def test_r3_multi_style_without_color_strips_after_truncation():
    s = click.style("abc", fg="red") + click.style("defghijklmnop", fg="blue")
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=False)
    assert buf.getvalue() == "abcde...\n"


@pytest.mark.parametrize("width", [2, 1, 0, -5])
def test_r2_width_below_three_raises(width):
    buf = io.StringIO()
    with pytest.raises(ValueError, match="max_width must be at least 3"):
        click.echo("abcdef", file=buf, max_width=width)
    assert buf.getvalue() == ""


def test_r4_crlf_line_endings_kept():
    buf = io.StringIO()
    click.echo("abcdefghijklm\r\nxy", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefg...\r\nxy\n"


def test_r4_cr_does_not_count_toward_width():
    buf = io.StringIO()
    click.echo("abcdefghij\r\nx", file=buf, max_width=10)
    assert buf.getvalue() == "abcdefghij\r\nx\n"


@pytest.mark.parametrize("width", [2, 1, 0, -5])
def test_r7_secho_width_below_three_raises(width):
    buf = io.StringIO()
    with pytest.raises(ValueError, match=r"^max_width must be at least 3\.$"):
        click.secho("abcdef", fg="green", file=buf, max_width=width, color=True)
    assert buf.getvalue() == ""


def test_r3_echo_ansi_at_max_width_three():
    # Visible length > 3 with ANSI codes: 0 visible chars retained plus "...",
    # keeping all escape sequences in original order.
    buf = io.StringIO()
    click.echo(
        click.style("abcdef", fg="green"),
        file=buf,
        max_width=3,
        color=True,
    )
    assert buf.getvalue() in ("\033[32m...\033[0m\n", "...\033[32m\033[0m\n")

    buf_plain = io.StringIO()
    click.echo(
        click.style("abcdef", fg="green"),
        file=buf_plain,
        max_width=3,
        color=False,
    )
    assert buf_plain.getvalue() == "...\n"

    # Visible length == 3 with ANSI codes: no truncation at max_width=3.
    buf_exact = io.StringIO()
    click.echo(
        click.style("abc", fg="green"),
        file=buf_exact,
        max_width=3,
        color=True,
    )
    assert buf_exact.getvalue() == "\033[32mabc\033[0m\n"


def test_r3_echo_ansi_followed_by_plain_text():
    s = click.style("abc", fg="red") + "defghijklmnop"
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    assert buf.getvalue() == "\033[31mabc\033[0mde...\n"


def test_r1_echo_and_secho_docstrings_document_max_width():
    assert click.echo.__doc__ is not None
    assert "max_width" in click.echo.__doc__
    assert click.secho.__doc__ is not None
    assert "max_width" in click.secho.__doc__


def test_r4_trailing_cr_at_end_of_message_kept_and_not_counted():
    buf = io.StringIO()
    click.echo("abcdefghijklm\r", file=buf, max_width=8)
    assert buf.getvalue() == "abcde...\r\n"


def test_r4_mid_line_cr_is_not_a_line_separator():
    buf = io.StringIO()
    click.echo("abcdefgh\rij", file=buf, max_width=8)
    assert buf.getvalue() == "abcde...\n"


def test_r3_non_sgr_csi_sequence_not_counted():
    buf = io.StringIO()
    click.echo("\033[2Kabcdefghij", file=buf, max_width=6, color=True)
    assert buf.getvalue() == "\033[2Kabc...\n"


def test_r3_width_counts_code_points_not_bytes():
    buf = io.StringIO()
    click.echo("héllo wörld", file=buf, max_width=8)
    assert buf.getvalue() == "héllo...\n"
    buf = io.StringIO()
    click.echo("ééééé", file=buf, max_width=5)
    assert buf.getvalue() == "ééééé\n"
