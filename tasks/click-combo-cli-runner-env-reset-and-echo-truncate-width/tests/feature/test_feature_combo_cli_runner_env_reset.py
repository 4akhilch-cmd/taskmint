import os
import pytest
import click
from click.testing import CliRunner


def test_r1_isolation_accepts_env_reset_kwarg(monkeypatch):
    monkeypatch.setenv("HOST_R1_ISO", "x")
    runner = CliRunner()
    with runner.isolation(env_reset=False):
        assert os.environ.get("HOST_R1_ISO") == "x"
    with runner.isolation(env_reset=True):
        assert "HOST_R1_ISO" not in os.environ


def test_r2_isolation_default_keeps_host_env(monkeypatch):
    monkeypatch.setenv("HOST_R2_ISO", "kept")
    runner = CliRunner(env={"R2_SET": "s"})
    with runner.isolation(env_reset=False):
        assert os.environ.get("HOST_R2_ISO") == "kept"
    with runner.isolation():
        assert os.environ.get("HOST_R2_ISO") == "kept"
        assert os.environ.get("R2_SET") == "s"


def test_r3_isolation_reset_true_environ_is_exactly_runner_and_env(monkeypatch):
    monkeypatch.setenv("HOST_R3_A", "1")
    runner = CliRunner(env={"BASE": "b", "GONE": None})
    with runner.isolation(env={"EXTRA": "e", "BASE": "b2"}, env_reset=True):
        assert dict(os.environ) == {"BASE": "b2", "EXTRA": "e"}


def test_r3_isolation_reset_true_restores_environ_after_block(monkeypatch):
    monkeypatch.setenv("HOST_R3_B", "keep")
    before = dict(os.environ)
    runner = CliRunner()
    with runner.isolation(env={"TMP_R3": "t"}, env_reset=True):
        os.environ["ADDED_INSIDE"] = "z"
    assert dict(os.environ) == before


def test_r5_invoke_reset_true_environ_has_no_host_keys(monkeypatch):
    monkeypatch.setenv("HOST_R5_ANY", "h")
    runner = CliRunner(env={"ONLY": "1"})

    @click.command()
    def cli():
        click.echo(",".join(sorted(os.environ)))

    res = runner.invoke(cli, env_reset=True)
    assert res.exit_code == 0, res.output
    assert res.output == "ONLY\n"


def test_r1_invoke_accepts_env_reset_kwarg(monkeypatch):
    monkeypatch.setenv("TEST_R1_HOST", "present")

    @click.command()
    def cli():
        click.echo(f"TEST_R1_HOST={os.environ.get('TEST_R1_HOST', 'unset')}")

    runner = CliRunner()
    result_false = runner.invoke(cli, env_reset=False)
    assert result_false.exit_code == 0
    assert "TEST_R1_HOST=present" in result_false.output

    result_true = runner.invoke(cli, env_reset=True)
    assert result_true.exit_code == 0
    assert "TEST_R1_HOST=unset" in result_true.output


def test_r2_invoke_default_false_inherits_host_env(monkeypatch):
    monkeypatch.setenv("TEST_R2_INVOKE_VAR", "inherited_val")

    @click.command()
    def cli():
        click.echo(os.environ.get("TEST_R2_INVOKE_VAR", "unset"))

    runner = CliRunner()

    res_default = runner.invoke(cli)
    assert res_default.exit_code == 0
    assert res_default.output == "inherited_val\n"

    res_explicit = runner.invoke(cli, env_reset=False)
    assert res_explicit.exit_code == 0
    assert res_explicit.output == "inherited_val\n"


def test_r4_invoke_reset_true_applies_runner_and_explicit_env(monkeypatch):
    monkeypatch.setenv("HOST_SECRET_R4", "should_not_see")
    runner = CliRunner(env={"RUNNER_SETTING": "runner_ok"})

    @click.command()
    def cli():
        click.echo(f"RUNNER={os.environ.get('RUNNER_SETTING', 'unset')}")
        click.echo(f"INVOKE={os.environ.get('INVOKE_SETTING', 'unset')}")
        click.echo(f"HOST={os.environ.get('HOST_SECRET_R4', 'unset')}")

    result = runner.invoke(cli, env={"INVOKE_SETTING": "invoke_ok"}, env_reset=True)
    assert result.exit_code == 0
    assert result.output == "RUNNER=runner_ok\nINVOKE=invoke_ok\nHOST=unset\n"


def test_r4_invoke_reset_true_env_param_overrides_runner_env(monkeypatch):
    monkeypatch.setenv("HOST_VAR_INVOKE", "host_val")
    runner = CliRunner(env={"VAR_A": "base_a", "VAR_B": "base_b"})

    @click.command()
    def cli():
        click.echo(f"VAR_A={os.environ.get('VAR_A')}")
        click.echo(f"VAR_B={os.environ.get('VAR_B')}")
        click.echo(f"HOST={os.environ.get('HOST_VAR_INVOKE', 'unset')}")

    res = runner.invoke(cli, env={"VAR_A": "custom_a"}, env_reset=True)
    assert res.exit_code == 0
    assert res.output == "VAR_A=custom_a\nVAR_B=base_b\nHOST=unset\n"


def test_r5_invoke_reset_true_host_env_unavailable_during_execution(monkeypatch):
    monkeypatch.setenv("SECRET_API_KEY", "super_secret_123")

    @click.command()
    def cli():
        key = os.environ.get("SECRET_API_KEY")
        click.echo(f"KEY={'found' if key else 'not_found'}")

    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    assert result.exit_code == 0
    assert result.output == "KEY=not_found\n"


def test_r6_invoke_reset_true_restores_host_environ_after_completion(monkeypatch):
    monkeypatch.setenv("PRESERVED_HOST_VAR", "original_state")

    @click.command()
    def cli():
        assert os.environ.get("PRESERVED_HOST_VAR") is None
        click.echo("inside_cli")

    runner = CliRunner()
    result = runner.invoke(cli, env={"TEMP_CLI_VAR": "temp_val"}, env_reset=True)
    assert result.exit_code == 0
    assert result.output == "inside_cli\n"

    assert os.environ.get("PRESERVED_HOST_VAR") == "original_state"
    assert "TEMP_CLI_VAR" not in os.environ


def test_r6_invoke_reset_true_restores_host_environ_on_command_exception(monkeypatch):
    monkeypatch.setenv("CRASH_TEST_VAR", "must_be_restored")

    @click.command()
    def cli():
        assert os.environ.get("CRASH_TEST_VAR") is None
        raise RuntimeError("simulated failure")

    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    assert isinstance(result.exception, RuntimeError)
    assert str(result.exception) == "simulated failure"

    assert os.environ.get("CRASH_TEST_VAR") == "must_be_restored"


def test_r6_invoke_reset_true_restores_host_environ_when_cli_modifies_environ(monkeypatch):
    monkeypatch.setenv("HOST_EXISTING", "original_value")

    @click.command()
    def cli():
        os.environ["HOST_EXISTING"] = "modified_inside_cli"
        os.environ["NEWLY_ADDED"] = "added_inside_cli"

    runner = CliRunner()
    res = runner.invoke(cli, env_reset=True)
    assert res.exit_code == 0

    assert os.environ.get("HOST_EXISTING") == "original_value"
    assert "NEWLY_ADDED" not in os.environ


def test_r6_invoke_reset_true_restores_host_environ_on_system_exit(monkeypatch):
    import sys
    monkeypatch.setenv("HOST_VAR", "secret")
    before = dict(os.environ)

    @click.command()
    def cli():
        os.environ["LEAK"] = "x"
        sys.exit(3)

    res = CliRunner().invoke(cli, env={"CUSTOM_VAR": "v"}, env_reset=True)
    assert res.exit_code == 3
    assert dict(os.environ) == before


def test_r5_invoke_reset_true_none_value_absent(monkeypatch):
    monkeypatch.setenv("HOST_VAR", "secret")

    @click.command()
    def cli():
        click.echo(",".join(sorted(k for k in os.environ if k in ("A", "B", "HOST_VAR"))))

    res = CliRunner(env={"A": "1", "B": "2"}).invoke(cli, env={"B": None}, env_reset=True)
    assert res.exit_code == 0
    assert res.output == "A\n"


def test_r5_invoke_reset_true_visible_to_subprocess(monkeypatch):
    import subprocess
    import sys

    monkeypatch.setenv("SUBPROC_HOST", "leak")
    monkeypatch.delenv("SUBPROC_SET", raising=False)
    probe = (
        "import os; "
        "print(os.environ.get('SUBPROC_HOST', 'unset'), "
        "os.environ.get('SUBPROC_SET', 'unset'))"
    )

    @click.command()
    def cli():
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            capture_output=True,
            text=True,
            check=True,
        )
        click.echo(proc.stdout.strip())

    res = CliRunner().invoke(cli, env={"SUBPROC_SET": "yes"}, env_reset=True)
    assert res.exit_code == 0, res.output
    assert res.output == "unset yes\n"

    after = subprocess.run(
        [sys.executable, "-c", probe],
        capture_output=True,
        text=True,
        check=True,
    )
    assert after.stdout.strip() == "leak unset"


def test_r6_invoke_reset_true_restores_environ_on_uncaught_exception(monkeypatch):
    monkeypatch.setenv("HOST_UNCAUGHT_R6", "original")
    before = dict(os.environ)

    @click.command()
    def cli():
        assert "HOST_UNCAUGHT_R6" not in os.environ
        os.environ["LEAK_UNCAUGHT"] = "dirty"
        raise RuntimeError("boom")

    runner = CliRunner()
    with pytest.raises(RuntimeError, match="boom"):
        runner.invoke(
            cli,
            env={"TEMP_UNCAUGHT": "tmp"},
            catch_exceptions=False,
            env_reset=True,
        )

    assert dict(os.environ) == before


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
