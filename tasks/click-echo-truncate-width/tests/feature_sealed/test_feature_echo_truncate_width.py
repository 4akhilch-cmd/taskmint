import _taskmint_obs as _tm
import io
import pytest
import click
from click.testing import CliRunner

def test_r1_echo_none_unchanged():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=None)
    _tm.obs(0, (buf.getvalue(),))

def test_r1_secho_none_unchanged():
    buf = io.StringIO()
    click.secho('abc', file=buf, max_width=None)
    _tm.obs(1, (buf.getvalue(),))

def test_r1_echo_none_long_message_unchanged():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=None)
    _tm.obs(2, (buf.getvalue(),))

def test_r1_echo_none_multiline_unchanged():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=None)
    _tm.obs(3, (buf.getvalue(),))

def test_r2_echo_truncates_with_newline():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(4, (buf.getvalue(),))

def test_r2_echo_truncates_without_newline():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    _tm.obs(5, (buf.getvalue(),))

def test_r2_echo_truncates_at_minimum_width_three():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=3)
    _tm.obs(6, (buf.getvalue(),))

def test_r2_echo_truncates_one_over_width():
    buf = io.StringIO()
    click.echo('abcdefghijk', file=buf, max_width=10)
    _tm.obs(7, (buf.getvalue(),))

def test_r2_echo_truncates_width_four():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=4)
    _tm.obs(8, (buf.getvalue(),))

def test_r2_echo_truncates_width_seven():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=7)
    _tm.obs(9, (buf.getvalue(),))

def test_r3_echo_ansi_preserved():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='green'), file=buf, max_width=10, color=True)
    _tm.obs(10, (buf.getvalue(),))

def test_r3_echo_ansi_does_not_count_toward_width():
    buf = io.StringIO()
    click.echo(click.style('abcdefghij', fg='green'), file=buf, max_width=10, color=True)
    _tm.obs(11, (buf.getvalue(),))

def test_r3_echo_ansi_truncation_keeps_marker_before_reset():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='red'), file=buf, max_width=6, color=True)
    _tm.obs(12, (buf.getvalue(),))

def test_r4_echo_multiline_truncates_each_line():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(13, (buf.getvalue(),))

def test_r4_echo_multiline_all_long_lines():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n0123456789abcdefghij', file=buf, max_width=10)
    _tm.obs(14, (buf.getvalue(),))

def test_r4_echo_multiline_no_newline():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    _tm.obs(15, (buf.getvalue(),))

def test_r4_echo_multiline_short_lines_untouched():
    buf = io.StringIO()
    click.echo('ab\nabcdefghijklmnopqrst\ncd', file=buf, max_width=10)
    _tm.obs(16, (buf.getvalue(),))

def test_r4_echo_multiline_trailing_newline_not_extra_line():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n', file=buf, max_width=10)
    _tm.obs(17, (buf.getvalue(),))

def test_r5_echo_exact_width_not_truncated():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10)
    _tm.obs(18, (buf.getvalue(),))

def test_r5_echo_exact_width_no_marker():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10, nl=False)
    _tm.obs(19, (buf.getvalue(),))

def test_r5_echo_exact_width_minimum_three():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=3)
    _tm.obs(20, (buf.getvalue(),))

def test_r5_echo_exact_width_multiline():
    buf = io.StringIO()
    click.echo('abcdefghij\nabcdefghijk', file=buf, max_width=10)
    _tm.obs(21, (buf.getvalue(),))

def test_r6_echo_int_stringified_and_truncated():
    buf = io.StringIO()
    click.echo(12345678901234567890, file=buf, max_width=10)
    _tm.obs(22, (buf.getvalue(),))

def test_r6_echo_int_exact_width_not_truncated():
    buf = io.StringIO()
    click.echo(1234567890, file=buf, max_width=10)
    _tm.obs(23, (buf.getvalue(),))

def test_r6_echo_bytes_not_truncated():
    buf = io.BytesIO()
    click.echo(b'abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(24, (buf.getvalue(),))

def test_r6_echo_bytearray_not_truncated():
    buf = io.BytesIO()
    click.echo(bytearray(b'abcdefghijklmnopqrst'), file=buf, max_width=10)
    _tm.obs(25, (buf.getvalue(),))

def test_r7_secho_styles_before_truncation():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', fg='green', file=buf, max_width=10, color=True)
    _tm.obs(26, (buf.getvalue(),))

def test_r7_secho_max_width_not_treated_as_style():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(27, (buf.getvalue(),))

def test_r7_secho_returns_none():
    buf = io.StringIO()
    result = click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    assert result is None

def test_r7_secho_exact_width_styled_not_truncated():
    buf = io.StringIO()
    click.secho('abcdefghij', fg='green', file=buf, max_width=10, color=True)
    _tm.obs(28, (buf.getvalue(),))

def test_r2_cli_echo_truncates(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=10)
    result = runner.invoke(cli, [])
    _tm.obs(29, (result.exit_code,))
    _tm.obs(30, (result.output,))

def test_r7_cli_secho_truncates(runner):

    @click.command()
    def cli():
        click.secho('abcdefghijklmnopqrst', fg='green', max_width=10)
    result = runner.invoke(cli, [])
    _tm.obs(31, (result.exit_code,))
    _tm.obs(32, (result.output,))

def test_r1_cli_echo_none_unchanged(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=None)
    result = runner.invoke(cli, [])
    _tm.obs(33, (result.exit_code,))
    _tm.obs(34, (result.output,))

def test_r3_multi_style_line():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    _tm.obs(35, (buf.getvalue(),))

def test_r3_codes_after_cut_preserved_in_order():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=6, color=True)
    _tm.obs(36, (buf.getvalue(),))

def test_r3_multi_style_without_color_strips_after_truncation():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=False)
    _tm.obs(37, (buf.getvalue(),))

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_r2_width_below_three_raises(width):
    buf = io.StringIO()
    with pytest.raises(ValueError, match='max_width must be at least 3'):
        click.echo('abcdef', file=buf, max_width=width)
    _tm.obs(38, (buf.getvalue(),))

def test_r4_crlf_line_endings_kept():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r\nxy', file=buf, max_width=10)
    _tm.obs(39, (buf.getvalue(),))

def test_r4_cr_does_not_count_toward_width():
    buf = io.StringIO()
    click.echo('abcdefghij\r\nx', file=buf, max_width=10)
    _tm.obs(40, (buf.getvalue(),))

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_r7_secho_width_below_three_raises(width):
    buf = io.StringIO()
    with pytest.raises(ValueError, match='^max_width must be at least 3\\.$'):
        click.secho('abcdef', fg='green', file=buf, max_width=width, color=True)
    _tm.obs(41, (buf.getvalue(),))

def test_r3_echo_ansi_at_max_width_three():
    buf = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf, max_width=3, color=True)
    _tm.obs(42, (buf.getvalue(),))
    buf_plain = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf_plain, max_width=3, color=False)
    _tm.obs(43, (buf_plain.getvalue(),))
    buf_exact = io.StringIO()
    click.echo(click.style('abc', fg='green'), file=buf_exact, max_width=3, color=True)
    _tm.obs(44, (buf_exact.getvalue(),))

def test_r3_echo_ansi_followed_by_plain_text():
    s = click.style('abc', fg='red') + 'defghijklmnop'
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    _tm.obs(45, (buf.getvalue(),))

def test_r1_echo_and_secho_docstrings_document_max_width():
    assert click.echo.__doc__ is not None
    _tm.obs(46, (click.echo.__doc__,))
    assert click.secho.__doc__ is not None
    _tm.obs(47, (click.secho.__doc__,))

def test_r4_trailing_cr_at_end_of_message_kept_and_not_counted():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r', file=buf, max_width=8)
    _tm.obs(48, (buf.getvalue(),))

def test_r4_mid_line_cr_is_not_a_line_separator():
    buf = io.StringIO()
    click.echo('abcdefgh\rij', file=buf, max_width=8)
    _tm.obs(49, (buf.getvalue(),))

def test_r3_non_sgr_csi_sequence_not_counted():
    buf = io.StringIO()
    click.echo('\x1b[2Kabcdefghij', file=buf, max_width=6, color=True)
    _tm.obs(50, (buf.getvalue(),))

def test_r3_width_counts_code_points_not_bytes():
    buf = io.StringIO()
    click.echo('héllo wörld', file=buf, max_width=8)
    _tm.obs(51, (buf.getvalue(),))
    buf = io.StringIO()
    click.echo('ééééé', file=buf, max_width=5)
    _tm.obs(52, (buf.getvalue(),))
