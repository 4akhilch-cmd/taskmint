from __future__ import annotations

import io

import pytest

import click
from click.testing import CliRunner


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# --- R1: Defaults, compatibility, and HelpTheme validation ---


def test_r1_helptheme_defaults_empty_mappings_and_exports(runner: CliRunner) -> None:
    assert click.HelpTheme is click.formatting.HelpTheme

    empty = click.HelpTheme()
    for slot in (
        "heading",
        "usage",
        "option",
        "metavar",
        "command",
        "deprecated",
        "extra",
        "error",
    ):
        assert getattr(empty, slot) is None

    noop = click.HelpTheme(heading={}, usage={}, option={}, metavar={}, error={})
    assert noop.heading == {}

    @click.command()
    @click.option("-n", "--num", type=int, default=1, show_default=True, help="Count.")
    def plain_cli(num):
        pass

    @click.command(context_settings={"help_theme": noop})
    @click.option("-n", "--num", type=int, default=1, show_default=True, help="Count.")
    def noop_cli(num):
        pass

    r_plain = runner.invoke(plain_cli, ["--help"], prog_name="app", color=True)
    r_noop = runner.invoke(noop_cli, ["--help"], prog_name="app", color=True)
    assert r_noop.output == r_plain.output
    assert "\x1b[" not in r_noop.output


def test_r1_helptheme_and_constructor_validation() -> None:
    assert isinstance(click.HelpTheme(), click.HelpTheme)

    for bad in [
        lambda: click.HelpTheme(heading="red"),
        lambda: click.HelpTheme(usage=123),
        lambda: click.HelpTheme(option={"not_a_style_kwarg": True}),
        lambda: click.HelpTheme(error={"text": "hello"}),
    ]:
        with pytest.raises(TypeError):
            bad()

    for bad in [
        lambda: click.HelpTheme(heading={"fg": "not-a-color"}),
        lambda: click.HelpTheme(heading={"fg": 256}),
        lambda: click.HelpTheme(heading={"fg": -1}),
        lambda: click.HelpTheme(heading={"fg": True}),
        lambda: click.HelpTheme(heading={"bg": (1, 2)}),
        lambda: click.HelpTheme(heading={"fg": (0, 0, 300)}),
    ]:
        with pytest.raises(ValueError):
            bad()

    with pytest.raises(TypeError):
        click.HelpFormatter(theme="invalid")  # type: ignore[arg-type]

    @click.command()
    def dummy():
        pass

    with pytest.raises(TypeError):
        click.Context(dummy, help_theme="invalid")  # type: ignore[arg-type]


# --- R2: SGR-preserving wrapping in wrap_text ---


def test_r2_wrap_closes_and_reopens_after_subsequent_indent() -> None:
    text = "\x1b[31mhello world again\x1b[0m"
    wrapped = click.wrap_text(text, width=12, initial_indent="> ", subsequent_indent="  ")
    assert wrapped == "> \x1b[31mhello\x1b[0m\n  \x1b[31mworld\x1b[0m\n  \x1b[31magain\x1b[0m"
    assert click.unstyle(wrapped) == "> hello\n  world\n  again"

    # Unwrapped single line without line break is returned untouched.
    unclosed = "\x1b[31mshort"
    assert click.wrap_text(unclosed, width=40) == unclosed


def test_r2_wrap_unstyled_break_adds_no_spurious_sgr() -> None:
    # First break has no active SGR; second break has active SGR.
    text = "\x1b[31mhello\x1b[0m \x1b[32mworld again\x1b[0m"
    wrapped = click.wrap_text(text, width=8, subsequent_indent="  ")
    assert wrapped == "\x1b[31mhello\x1b[0m\n  \x1b[32mworld\x1b[0m\n  \x1b[32magain\x1b[0m"


def test_r2_wrap_empty_lines_and_raw_blocks_stay_unstyled() -> None:
    para = "\x1b[36mfirst para\n\nsecond para\x1b[0m"
    w_para = click.wrap_text(
        para,
        width=40,
        initial_indent="  ",
        subsequent_indent="  ",
        preserve_paragraphs=True,
    )
    lines = w_para.split("\n")
    assert lines == ["  \x1b[36mfirst para\x1b[0m", "", "  \x1b[36msecond para\x1b[0m"]

    raw_blk = "\b\n\x1b[32mline one\nline two\x1b[0m"
    w_raw = click.wrap_text(
        raw_blk,
        width=40,
        initial_indent="  ",
        subsequent_indent="  ",
        preserve_paragraphs=True,
    )
    assert w_raw == "  \x1b[32mline one\x1b[0m\n  \x1b[32mline two\x1b[0m"


# --- R3: Cumulative SGR state, partial resets, and non-SGR CSI ---


def test_r3_cumulative_attributes_and_partial_resets() -> None:
    s = (
        "\x1b[1;2;3;4;5;7;8;9;53;38;5;208;48;5;232mhello "
        "\x1b[22;23;25;27;28;29;55;49mworld next\x1b[0m"
    )
    wrapped = click.wrap_text(s, width=12, subsequent_indent="  ")
    assert wrapped.endswith("\n  \x1b[4;38;5;208mnext\x1b[0m")

    # Empty \x1b[m performs full reset; 24 clears underline.
    w_empty = click.wrap_text("\x1b[1;31mhello \x1b[mworld again", width=12, subsequent_indent="  ")
    assert w_empty == "\x1b[1;31mhello \x1b[mworld\n  again"

    w_u = click.wrap_text("\x1b[4;33mhello \x1b[24mworld again\x1b[0m", width=12, subsequent_indent="  ")
    assert w_u == "\x1b[4;33mhello \x1b[24mworld\x1b[0m\n  \x1b[33magain\x1b[0m"


def test_r3_non_sgr_csi_preserved_inline_without_reemission() -> None:
    text = "\x1b[31m\x1b[2Khello \x1b[?25lworld again\x1b[0m"
    wrapped = click.wrap_text(text, width=12, subsequent_indent="  ")
    assert wrapped == "\x1b[31m\x1b[2Khello \x1b[?25lworld\x1b[0m\n  \x1b[31magain\x1b[0m"
    second_line = wrapped.splitlines()[1]
    assert "\x1b[2K" not in second_line
    assert "\x1b[?25l" not in second_line


# --- R4: HelpFormatter themed headings, usage prefix, and visible-width alignment ---


def test_r4_formatter_styles_headings_and_usage_prefix() -> None:
    theme = click.HelpTheme(
        heading={"fg": "cyan", "bold": True},
        usage={"fg": "yellow"},
    )
    fmt = click.HelpFormatter(width=60, theme=theme, color=True)
    fmt.write_usage("mycli", "[OPTIONS]")
    fmt.write_usage("mycli", "", prefix="Run: ")
    with fmt.section("Options"):
        fmt.write_text("Body")

    out = fmt.getvalue()
    assert f"{click.style('Usage:', fg='yellow')} mycli [OPTIONS]\n" in out
    assert f"{click.style('Run:', fg='yellow')} mycli\n" in out
    assert f"{click.style('Options:', fg='cyan', bold=True)}\n" in out
    assert fmt.theme is theme
    assert fmt.color is True


def test_r4_formatter_preserves_visible_width_alignment_in_usage_and_dl() -> None:
    theme = click.HelpTheme(
        heading={"fg": "cyan", "bold": True},
        usage={"fg": "yellow"},
    )
    f_themed = click.HelpFormatter(width=46, theme=theme, color=True)
    f_plain = click.HelpFormatter(width=46)

    for fm in (f_themed, f_plain):
        fm.write_usage("prog", "ARG1 ARG2 ARG3 ARG4 ARG5 ARG6 ARG7 ARG8")
        fm.write_usage("very_long_program_name_exceeding_margin", "ARG1 ARG2 ARG3")
        with fm.section("Options"):
            left_short = (
                click.style("-a, --alpha", fg="green") if fm is f_themed else "-a, --alpha"
            )
            left_long = (
                click.style("--an-extremely-long-option-name-over-thirty-chars", fg="green")
                if fm is f_themed
                else "--an-extremely-long-option-name-over-thirty-chars"
            )
            fm.write_dl(
                [
                    (left_short, "Short option with a description that wraps nicely."),
                    (left_long, "Long option wraps to the next line cleanly."),
                ]
            )

    assert click.unstyle(f_themed.getvalue()) == f_plain.getvalue()


# --- R5: Context inheritance and color gating ---


def test_r5_context_inheritance_override_and_chain(runner: CliRunner) -> None:
    parent_theme = click.HelpTheme(heading={"fg": "cyan"}, usage={"fg": "yellow"})
    child_theme = click.HelpTheme(heading={"fg": "magenta"}, usage={"fg": "green"})

    @click.group(chain=True, context_settings={"help_theme": parent_theme})
    def cli():
        pass

    @cli.command()
    def inherited():
        pass

    @cli.command(context_settings={"help_theme": child_theme})
    def overridden():
        pass

    with click.Context(cli, help_theme=parent_theme) as pctx:
        assert pctx.make_formatter().theme is parent_theme
        with click.Context(inherited, parent=pctx) as c1:
            assert c1.help_theme is parent_theme
            assert c1.make_formatter().theme is parent_theme
        with click.Context(overridden, parent=pctx, help_theme=child_theme) as c2:
            assert c2.help_theme is child_theme
            assert c2.make_formatter().theme is child_theme

    r_inh = runner.invoke(cli, ["inherited", "--help"], color=True)
    assert click.style("Usage:", fg="yellow") in r_inh.output
    assert click.style("Options:", fg="cyan") in r_inh.output

    r_ovr = runner.invoke(cli, ["overridden", "--help"], color=True)
    assert click.style("Usage:", fg="green") in r_ovr.output
    assert click.style("Options:", fg="magenta") in r_ovr.output


def test_r5_color_false_emits_zero_ansi_everywhere(runner: CliRunner) -> None:
    theme = click.HelpTheme(
        heading={"fg": "cyan"},
        usage={"fg": "yellow"},
        option={"fg": "green"},
        metavar={"fg": "magenta"},
        error={"fg": "red"},
    )
    fmt = click.HelpFormatter(theme=theme, color=False)
    fmt.write_usage("app", "[OPTIONS]")
    fmt.write_heading("Options")
    assert "\x1b[" not in fmt.getvalue()

    @click.command(context_settings={"help_theme": theme, "color": False})
    @click.option("-n", "--num", type=int, help="Number.")
    def app(num):
        raise click.ClickException("fail")

    with click.Context(app, help_theme=theme, color=False) as ctx:
        assert "\x1b[" not in ctx.get_help()
        assert "\x1b[" not in ctx.get_usage()

    # Even with CliRunner(color=True), Context(color=False) emits zero ANSI.
    assert "\x1b[" not in runner.invoke(app, ["--help"], color=True).output
    assert "\x1b[" not in runner.invoke(app, [], color=True).output


def test_r5_color_none_gating_color_true_and_to_info_dict(runner: CliRunner) -> None:
    theme = click.HelpTheme(heading={"fg": "cyan"}, option={"fg": "green"})

    @click.command(context_settings={"help_theme": theme})
    @click.option("--val", help="Value.")
    def app_default(val):
        pass

    @click.command(context_settings={"help_theme": theme, "color": True})
    @click.option("--val", help="Value.")
    def app_forced(val):
        pass

    assert "\x1b[" in runner.invoke(app_default, ["--help"], color=True).output
    assert "\x1b[" not in runner.invoke(app_default, ["--help"], color=False).output
    assert "\x1b[" in runner.invoke(app_forced, ["--help"], color=False).output

    with click.Context(app_forced, help_theme=theme, color=True) as ctx:
        info = ctx.to_info_dict()
        assert "\x1b[" not in repr(info)


# --- R6: Themed help elements ---


def test_r6_themed_options_metavars_and_extra_brackets(runner: CliRunner) -> None:
    theme = click.HelpTheme(
        option={"fg": "green"},
        metavar={"fg": "magenta"},
        extra={"dim": True},
    )

    @click.command(context_settings={"help_theme": theme})
    @click.option("-n", "--num", type=int, default=5, show_default=True, help="Count.")
    @click.option("--yes/--no", default=False, help="Toggle.")
    def cli(num, yes):
        pass

    colored = runner.invoke(cli, ["--help"], color=True)
    plain = runner.invoke(cli, ["--help"], color=False)
    assert f"{click.style('-n, --num', fg='green')} {click.style('INTEGER', fg='magenta')}" in colored.output
    assert f"{click.style('--yes', fg='green')} / {click.style('--no', fg='green')}" in colored.output
    assert f"  {click.style('[default: 5]', dim=True)}" in colored.output
    assert click.unstyle(colored.output) == plain.output


def test_r6_themed_arguments_and_deprecated_labels(runner: CliRunner) -> None:
    theme = click.HelpTheme(
        metavar={"fg": "magenta"},
        deprecated={"fg": "red"},
    )

    @click.command(context_settings={"help_theme": theme}, deprecated="use v2")
    @click.option("--old", help="Legacy opt.", deprecated="use --new")
    @click.argument("src", required=False, help="Source file.", deprecated=True)
    def cli(old, src):
        """Main command."""

    colored = runner.invoke(cli, ["--help"], color=True)
    plain = runner.invoke(cli, ["--help"], color=False)
    assert click.style("(DEPRECATED: use v2)", fg="red") in colored.output
    assert click.style("(DEPRECATED: use --new)", fg="red") in colored.output
    assert click.style("[SRC!]", fg="magenta") in colored.output
    assert click.style("(DEPRECATED)", fg="red") in colored.output
    assert click.unstyle(colored.output) == plain.output
    # param.help must not be mutated with ANSI codes.
    assert "\x1b[" not in cli.params[0].help
    assert "\x1b[" not in cli.params[1].help


def test_r6_themed_group_subcommands_and_deprecated_short_help(
    runner: CliRunner,
) -> None:
    theme = click.HelpTheme(
        heading={"fg": "cyan", "bold": True},
        command={"fg": "blue"},
        deprecated={"fg": "red"},
    )

    @click.group(context_settings={"help_theme": theme})
    def cli():
        pass

    @cli.command(deprecated="old sub")
    def deploy():
        """Deploy the service."""

    @cli.command()
    def status():
        """Show status."""

    colored = runner.invoke(cli, ["--help"], color=True)
    plain = runner.invoke(cli, ["--help"], color=False)
    assert click.style("Commands:", fg="cyan", bold=True) in colored.output
    assert click.style("deploy", fg="blue") in colored.output
    assert click.style("status", fg="blue") in colored.output
    assert click.style("(DEPRECATED: old sub)", fg="red") in colored.output
    assert click.unstyle(colored.output) == plain.output


# --- R7: Option.get_help_spec(ctx) plain contract ---


def test_r7_option_get_help_spec_stays_plain_when_themed() -> None:
    theme = click.HelpTheme(option={"fg": "green"}, metavar={"fg": "magenta"})

    @click.command()
    @click.option("-n", "--num", type=int)
    @click.option("--enable/--disable", default=True)
    def cli(num, enable):
        pass

    with click.Context(cli, help_theme=theme, color=True) as ctx:
        opt_num, opt_flag = cli.params
        assert opt_num.get_help_spec(ctx) == "-n, --num INTEGER"
        assert opt_flag.get_help_spec(ctx) == "--enable / --disable"
        assert "\x1b[" not in opt_num.get_help_spec(ctx)
        assert "\x1b[" not in opt_flag.get_help_spec(ctx)
        rec_left, _ = opt_num.get_help_record(ctx)
        assert "\x1b[" in rec_left
        assert click.unstyle(rec_left) == opt_num.get_help_spec(ctx)


def test_r7_hidden_option_get_help_spec_stays_plain_when_themed() -> None:
    theme = click.HelpTheme(option={"fg": "green"}, metavar={"fg": "magenta"})

    @click.command()
    @click.option("--secret", type=str, hidden=True)
    def cli(secret):
        pass

    with click.Context(cli, help_theme=theme, color=True) as ctx:
        opt = cli.params[0]
        assert opt.get_help_record(ctx) is None
        assert opt.get_help_spec(ctx) == "--secret TEXT"
        assert "\x1b[" not in opt.get_help_spec(ctx)


# --- R8: ClickException and UsageError theme snapshotting and show() ---


def test_r8_click_exception_snapshots_theme_across_context_pop(
    runner: CliRunner,
) -> None:
    theme = click.HelpTheme(error={"fg": "red", "bold": True})

    @click.command(context_settings={"help_theme": theme})
    def app():
        raise click.ClickException("boom")

    res = runner.invoke(app, [], color=True)
    assert res.exit_code == 1
    assert f"{click.style('Error:', fg='red', bold=True)} boom" in res.output

    plain = runner.invoke(app, [], color=False)
    assert plain.exit_code == 1
    assert plain.output == "Error: boom\n"

    with pytest.raises(click.ClickException, match="boom"):
        app.main([], standalone_mode=False)


def test_r8_usage_error_styles_usage_try_hint_and_error(runner: CliRunner) -> None:
    theme = click.HelpTheme(
        error={"fg": "red", "bold": True},
        usage={"fg": "yellow"},
        command={"fg": "cyan"},
    )

    @click.command(context_settings={"help_theme": theme})
    @click.option("--port", type=int)
    def app(port):
        pass

    bad_opt = runner.invoke(app, ["--unknown"], color=True)
    assert bad_opt.exit_code == 2
    assert click.style("Usage:", fg="yellow") in bad_opt.output
    assert f"Try '{click.style('app --help', fg='cyan')}' for help." in bad_opt.output
    assert click.style("Error:", fg="red", bold=True) in bad_opt.output

    bad_val = runner.invoke(app, ["--port", "abc"], color=True)
    assert bad_val.exit_code == 2
    assert click.style("Usage:", fg="yellow") in bad_val.output
    assert f"Try '{click.style('app --help', fg='cyan')}' for help." in bad_val.output
    assert f"{click.style('Error:', fg='red', bold=True)} Invalid value for '--port':" in bad_val.output


def test_r8_usage_error_without_ctx_snapshots_active_context_theme() -> None:
    theme = click.HelpTheme(error={"fg": "red", "bold": True})

    @click.command()
    def app():
        pass

    with click.Context(app, help_theme=theme, color=True):
        exc = click.UsageError("detached error")

    # Context is now popped; show() must still apply the snapshotted theme.
    buf = io.StringIO()
    exc.show(file=buf)
    assert buf.getvalue() == f"{click.style('Error:', fg='red', bold=True)} detached error\n"


# --- R9: Compound SGR decomposition and canonical re-emission ---


def test_r9_compound_sgr_partial_reset_and_canonical_order() -> None:
    s = "\x1b[1;31;44mhello \x1b[39mworld again\x1b[0m"
    wrapped = click.wrap_text(s, width=12, subsequent_indent="  ")
    assert wrapped == "\x1b[1;31;44mhello \x1b[39mworld\x1b[0m\n  \x1b[1;44magain\x1b[0m"

    # Leading semicolon resets prior state before setting green.
    semi = "\x1b[1;44mhello \x1b[;32mworld again\x1b[0m"
    assert click.wrap_text(semi, width=12, subsequent_indent="  ") == (
        "\x1b[1;44mhello \x1b[;32mworld\x1b[0m\n  \x1b[32magain\x1b[0m"
    )

    # Canonical re-emission order: ascending attrs, then fg, then bg.
    unordered = "\x1b[44m\x1b[31m\x1b[4m\x1b[1mhello world again\x1b[0m"
    assert click.wrap_text(unordered, width=12, subsequent_indent="  ") == (
        "\x1b[44m\x1b[31m\x1b[4m\x1b[1mhello world\x1b[0m\n  \x1b[1;4;31;44magain\x1b[0m"
    )


def test_r9_extended_256_and_rgb_not_misparsed_as_attributes() -> None:
    # RGB components include 1, 2, 4, 5, 9; none may trigger bold/dim/underline/blink/strike.
    s = "\x1b[38;2;255;1;5;48;2;2;4;9mhello world again\x1b[0m"
    wrapped = click.wrap_text(s, width=12, subsequent_indent="  ")
    assert wrapped == (
        "\x1b[38;2;255;1;5;48;2;2;4;9mhello world\x1b[0m\n"
        "  \x1b[38;2;255;1;5;48;2;2;4;9magain\x1b[0m"
    )

    # Partial fg reset (39) clears 38;5;2 while retaining 48;5;5 only (no dim/blink).
    s2 = "\x1b[38;5;2;48;5;5mhello \x1b[39mworld again\x1b[0m"
    assert click.wrap_text(s2, width=12, subsequent_indent="  ") == (
        "\x1b[38;5;2;48;5;5mhello \x1b[39mworld\x1b[0m\n  \x1b[48;5;5magain\x1b[0m"
    )


# --- R10: Long-word breaking inside styled spans ---


def test_r10_long_word_breaking_closes_and_reopens_sgr() -> None:
    rgb = "\x1b[38;2;255;1;5mabcdefgh\x1b[0m"
    broken = click.wrap_text(rgb, width=4, subsequent_indent=" ")
    assert broken == (
        "\x1b[38;2;255;1;5mabcd\x1b[0m\n"
        " \x1b[38;2;255;1;5mefg\x1b[0m\n"
        " \x1b[38;2;255;1;5mh\x1b[0m"
    )
    assert click.unstyle(broken) == "abcd\n efg\n h"


def test_r10_long_word_breaking_with_mid_word_style_changes() -> None:
    # Full reset sitting right at the cut boundary must not emit dangling escape lines.
    w_reset = click.wrap_text("\x1b[31mab\x1b[0mcd", width=2)
    assert w_reset == "\x1b[31mab\x1b[0m\ncd"

    # Style added mid-word carries both prior and new attributes to subsequent fragments.
    w_mid = click.wrap_text("\x1b[31mab\x1b[1mcdef\x1b[0m", width=3, subsequent_indent=" ")
    assert w_mid == "\x1b[31mab\x1b[1mc\x1b[0m\n \x1b[1;31mde\x1b[0m\n \x1b[1;31mf\x1b[0m"
    assert click.unstyle(w_mid) == "abc\n de\n f"
