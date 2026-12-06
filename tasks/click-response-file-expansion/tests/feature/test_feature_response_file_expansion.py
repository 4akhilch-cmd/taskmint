import os
import pytest
import click
from click.testing import CliRunner


# R1: Configuration validation and opt-in default
def test_r1_default_opt_in_and_attributes():
    cmd = click.Command("t")
    ctx = click.Context(cmd)
    assert ctx.response_file_prefix is None
    assert ctx.max_response_file_depth == 8


def test_r1_invalid_prefix_and_depth_raise_value_error():
    cmd = click.Command("t")
    for bad in ("", " ", "\t", "a b", "@\n", 123):
        with pytest.raises(
            ValueError,
            match="^response_file_prefix must be a non-empty string without whitespace\\.$",
        ):
            click.Context(cmd, response_file_prefix=bad)

    for bad_depth in (0, -1, -10, True, False, "8", 2.5):
        with pytest.raises(
            ValueError,
            match="^max_response_file_depth must be an integer >= 1\\.$",
        ):
            click.Context(cmd, max_response_file_depth=bad_depth)


# R2: Context inheritance and metadata
def test_r2_child_context_inherits_and_overrides():
    cmd = click.Command("t")
    parent = click.Context(cmd, response_file_prefix="@", max_response_file_depth=3)
    child = click.Context(cmd, parent=parent)
    assert child.response_file_prefix == "@"
    assert child.max_response_file_depth == 3

    child_override = click.Context(
        cmd, parent=parent, response_file_prefix="+", max_response_file_depth=8
    )
    assert child_override.response_file_prefix == "+"
    assert child_override.max_response_file_depth == 8


def test_r2_to_info_dict_includes_response_file_settings():
    cmd = click.Command("t")
    ctx = click.Context(cmd, response_file_prefix="@", max_response_file_depth=4)
    info = ctx.to_info_dict()
    assert info["response_file_prefix"] == "@"
    assert info["max_response_file_depth"] == 4


# R3: Prefix matching, escaping, and -- boundary
def test_r3_prefix_expand_escape_bare_and_inline(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "val.rsp").write_text("fromfile\n", encoding="utf-8")
    (tmp_path / "opts.rsp").write_text("@@nested\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--name", default="")
    @click.option("--email", default="")
    @click.argument("items", nargs=-1)
    def cli(name, email, items):
        click.echo(f"{name}|{email}|{' '.join(items)}")

    r = CliRunner().invoke(
        cli,
        ["--name", "@val.rsp", "--email=@inline", "@", "@@lit", "@opts.rsp"],
    )
    assert r.exit_code == 0
    assert r.output == "fromfile|@inline|@ @lit @nested\n"


def test_r3_double_dash_stops_expansion_and_unescaping(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.rsp").write_text("expanded\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.argument("items", nargs=-1)
    def cli(items):
        click.echo(" ".join(items))

    r = CliRunner().invoke(cli, ["@a.rsp", "--", "@a.rsp", "@@lit", "@missing.rsp"])
    assert r.exit_code == 0
    assert r.output == "expanded @a.rsp @@lit @missing.rsp\n"


# R4: Response-file syntax and quoting
def test_r4_posix_quoting_comments_blank_lines_and_inline_hash(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "args.rsp").write_text(
        "# leading comment\n"
        "   # indented comment\n"
        "\n"
        '   --title "hello world"\n'
        "--color #ff0000\n"
        "--note 'single quoted'\n",
        encoding="utf-8",
    )

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--title")
    @click.option("--color")
    @click.option("--note")
    def cli(title, color, note):
        click.echo(f"{title}|{color}|{note}")

    r = CliRunner().invoke(cli, ["@args.rsp"])
    assert r.exit_code == 0
    assert r.output == "hello world|#ff0000|single quoted\n"


def test_r4_unclosed_quote_raises_response_file_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "bad.rsp").write_text('--title "unclosed\n', encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--title")
    def cli(title):
        pass

    r = CliRunner().invoke(cli, ["@bad.rsp"], standalone_mode=False)
    assert isinstance(r.exception, click.ResponseFileError)
    assert isinstance(r.exception, click.UsageError)
    assert r.exception.filename == "bad.rsp"
    assert r.exception.chain == (os.path.realpath("bad.rsp"),)
    assert r.exception.format_message().startswith(
        "Invalid syntax in response file 'bad.rsp': "
    )

    r_sa = CliRunner().invoke(cli, ["@bad.rsp"])
    assert r_sa.exit_code == 2


# R5: Relative nested include resolution
def test_r5_relative_nested_include_resolves_against_parent_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    sub = tmp_path / "sub"
    sub.mkdir()
    (tmp_path / "base.rsp").write_text("--mode wrong_cwd\n", encoding="utf-8")
    (sub / "base.rsp").write_text("--mode right_sub\n", encoding="utf-8")
    (sub / "top.rsp").write_text("@base.rsp\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--mode")
    def cli(mode):
        click.echo(mode)

    r = CliRunner().invoke(cli, ["@sub/top.rsp"])
    assert r.exit_code == 0
    assert r.output == "right_sub\n"


def test_r5_absolute_nested_include_used_as_is(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    other = tmp_path / "other"
    other.mkdir()
    abs_file = other / "abs.rsp"
    abs_file.write_text("--val from_abs\n", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "top.rsp").write_text(f"@{abs_file.as_posix()}\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--val")
    def cli(val):
        click.echo(val)

    r = CliRunner().invoke(cli, ["@sub/top.rsp"])
    assert r.exit_code == 0
    assert r.output == "from_abs\n"


# R6: Cycle detection, depth limit, and I/O errors
def test_r6_cycle_detection_and_siblings_allowed(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.rsp").write_text("@b.rsp\n", encoding="utf-8")
    (tmp_path / "b.rsp").write_text("@a.rsp\n", encoding="utf-8")
    (tmp_path / "sib.rsp").write_text("--tag x\n", encoding="utf-8")

    @click.command(
        context_settings={"response_file_prefix": "@", "max_response_file_depth": 1}
    )
    @click.option("--tag", multiple=True)
    def cli(tag):
        click.echo(",".join(tag))

    # Siblings are not a cycle
    r_sib = CliRunner().invoke(cli, ["@sib.rsp", "@sib.rsp"])
    assert r_sib.exit_code == 0
    assert r_sib.output == "x,x\n"

    # Self-include triggers cycle even when max_depth=1 (cycle checked before depth)
    (tmp_path / "self.rsp").write_text("@self.rsp\n", encoding="utf-8")
    r_self = CliRunner().invoke(cli, ["@self.rsp"], standalone_mode=False)
    assert isinstance(r_self.exception, click.ResponseFileError)
    c_self = os.path.realpath("self.rsp")
    assert r_self.exception.chain == (c_self, c_self)
    assert r_self.exception.format_message() == (
        f"Circular response file include detected: {c_self} -> {c_self}"
    )


def test_r6_depth_limit_and_missing_or_invalid_utf8_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "d1.rsp").write_text("@d2.rsp\n", encoding="utf-8")
    (tmp_path / "d2.rsp").write_text("@d3.rsp\n", encoding="utf-8")
    (tmp_path / "d3.rsp").write_text("--x ok\n", encoding="utf-8")
    (tmp_path / "bad_utf8.rsp").write_bytes(b"\xff\xfe\xfd")

    @click.command(
        context_settings={"response_file_prefix": "@", "max_response_file_depth": 2}
    )
    @click.option("--x")
    def cli(x):
        click.echo(x)

    r_dep = CliRunner().invoke(cli, ["@d1.rsp"], standalone_mode=False)
    assert isinstance(r_dep.exception, click.ResponseFileError)
    assert "Maximum response file depth (2) exceeded while including" in (
        r_dep.exception.format_message()
    )

    r_miss = CliRunner().invoke(cli, ["@missing.rsp"], standalone_mode=False)
    assert isinstance(r_miss.exception, click.ResponseFileError)
    assert r_miss.exception.format_message().startswith(
        "Could not read response file 'missing.rsp': "
    )

    r_utf = CliRunner().invoke(cli, ["@bad_utf8.rsp"], standalone_mode=False)
    assert isinstance(r_utf.exception, click.ResponseFileError)
    assert r_utf.exception.format_message().startswith(
        "Could not read response file 'bad_utf8.rsp': "
    )


# R7: -- inside a response file
def test_r7_double_dash_inside_response_file_stops_parent_and_cli(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "inner.rsp").write_text("--opt in -- @inner_after @@in\n", encoding="utf-8")
    (tmp_path / "outer.rsp").write_text("@inner.rsp @outer_after @@out\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--opt", default="d")
    @click.argument("items", nargs=-1)
    def cli(opt, items):
        click.echo(f"{opt}|{' '.join(items)}")

    r = CliRunner().invoke(cli, ["@outer.rsp", "@cli_after", "@@cli"])
    assert r.exit_code == 0
    assert r.output == "in|@inner_after @@in @outer_after @@out @cli_after @@cli\n"


def test_r7_double_dash_inside_response_file_treats_later_flags_as_args(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "stop.rsp").write_text("-- --flag\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--flag", is_flag=True)
    @click.argument("items", nargs=-1)
    def cli(flag, items):
        click.echo(f"{flag}|{' '.join(items)}")

    r = CliRunner().invoke(cli, ["@stop.rsp", "--flag"])
    assert r.exit_code == 0
    assert r.output == "False|--flag --flag\n"


# R8: Group boundaries and subcommand delegation
def test_r8_group_stops_at_subcommand_and_delegates_with_override(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "sub.rsp").write_text("one two\n", encoding="utf-8")
    (tmp_path / "group.rsp").write_text(
        "--verbose run @not-expanded +sub.rsp\n", encoding="utf-8"
    )

    @click.group(context_settings={"response_file_prefix": "@"})
    @click.option("--verbose", is_flag=True)
    def cli(verbose):
        click.echo(f"verbose={verbose}")

    @cli.command(context_settings={"response_file_prefix": "+"})
    @click.argument("items", nargs=-1)
    def run(items):
        click.echo(" ".join(items))

    r = CliRunner().invoke(cli, ["@group.rsp"])
    assert r.exit_code == 0
    assert r.output == "verbose=True\n@not-expanded one two\n"


def test_r8_chained_group_expands_each_subcommand_independently(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "s1.rsp").write_text("--x 1\n", encoding="utf-8")
    (tmp_path / "s2.rsp").write_text("--y 2\n", encoding="utf-8")

    @click.group(chain=True, context_settings={"response_file_prefix": "@"})
    def cli():
        pass

    @cli.command()
    @click.option("--x")
    def first(x):
        click.echo(f"first:{x}")

    @cli.command()
    @click.option("--y")
    def second(y):
        click.echo(f"second:{y}")

    r = CliRunner().invoke(cli, ["first", "@s1.rsp", "second", "@s2.rsp"])
    assert r.exit_code == 0
    assert r.output == "first:1\nsecond:2\n"


# R9: ParameterSource.RESPONSE_FILE and precedence
def test_r9_parameter_source_ordering_and_scalar_precedence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert (
        click.ParameterSource.PROMPT
        < click.ParameterSource.COMMANDLINE
        < click.ParameterSource.RESPONSE_FILE
        < click.ParameterSource.ENVIRONMENT
        < click.ParameterSource.DEFAULT_MAP
        < click.ParameterSource.DEFAULT
    )

    (tmp_path / "opt.rsp").write_text("--mode rf\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--mode", envvar="APP_MODE", default="def")
    @click.pass_context
    def cli(ctx, mode):
        click.echo(f"{mode}:{ctx.get_parameter_source('mode').name}")

    runner = CliRunner()
    # RF overrides ENVIRONMENT
    r1 = runner.invoke(cli, ["@opt.rsp"], env={"APP_MODE": "env"})
    assert r1.exit_code == 0 and r1.output == "rf:RESPONSE_FILE\n"

    # Left-to-right: CLI then RF -> RF wins
    r2 = runner.invoke(cli, ["--mode", "cli", "@opt.rsp"])
    assert r2.exit_code == 0 and r2.output == "rf:RESPONSE_FILE\n"

    # Left-to-right: RF then CLI -> CLI wins
    r3 = runner.invoke(cli, ["@opt.rsp", "--mode", "cli"])
    assert r3.exit_code == 0 and r3.output == "cli:COMMANDLINE\n"


def test_r9_multiple_count_arguments_and_token_normalize(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "m.rsp").write_text("--TAG a\n-v\narg1\n", encoding="utf-8")

    @click.command(
        context_settings={
            "response_file_prefix": "@",
            "token_normalize_func": str.lower,
        }
    )
    @click.option("--tag", multiple=True)
    @click.option("-v", count=True)
    @click.argument("items", nargs=-1)
    @click.pass_context
    def cli(ctx, tag, v, items):
        click.echo(
            f"{list(tag)}:{ctx.get_parameter_source('tag').name}|"
            f"{v}:{ctx.get_parameter_source('v').name}|"
            f"{list(items)}:{ctx.get_parameter_source('items').name}"
        )

    runner = CliRunner()
    r1 = runner.invoke(cli, ["@m.rsp"])
    assert r1.exit_code == 0
    assert r1.output == "['a']:RESPONSE_FILE|1:RESPONSE_FILE|['arg1']:RESPONSE_FILE\n"

    r2 = runner.invoke(cli, ["@m.rsp", "--tag", "b", "-v", "arg2"])
    assert r2.exit_code == 0
    assert r2.output == "['a', 'b']:COMMANDLINE|2:COMMANDLINE|['arg1', 'arg2']:COMMANDLINE\n"


# R10: resilient_parsing=True behavior
def test_r10_resilient_parsing_skips_missing_and_invalid_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "good1.rsp").write_text("--a 1\n", encoding="utf-8")
    (tmp_path / "badq.rsp").write_text('--b "unclosed\n', encoding="utf-8")
    (tmp_path / "good2.rsp").write_text("--c 3\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--a")
    @click.option("--b")
    @click.option("--c")
    def cli(a, b, c):
        pass

    ctx = cli.make_context(
        "cli",
        ["@good1.rsp", "@missing.rsp", "@badq.rsp", "@good2.rsp"],
        resilient_parsing=True,
    )
    assert ctx.params["a"] == "1"
    assert ctx.params["b"] is None
    assert ctx.params["c"] == "3"


def test_r10_resilient_parsing_skips_cycle_and_depth_errors(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "cyc.rsp").write_text("@cyc.rsp\n", encoding="utf-8")
    (tmp_path / "ok.rsp").write_text("--x yes\n", encoding="utf-8")

    @click.command(
        context_settings={"response_file_prefix": "@", "max_response_file_depth": 1}
    )
    @click.option("--x")
    def cli(x):
        pass

    ctx = cli.make_context("cli", ["@cyc.rsp", "@ok.rsp"], resilient_parsing=True)
    assert ctx.params["x"] == "yes"


# R11: Shell completion integration
def test_r11_shell_completion_file_item_and_resilient_args(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from click.shell_completion import ShellComplete

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.option("--mode", type=click.Choice(["dev", "prod"]))
    def build(mode):
        pass

    comp = ShellComplete(build, {}, "build", "_BUILD_COMPLETE")
    items = comp.get_completions(["@missing.rsp"], "@sub/b")
    assert len(items) == 1
    assert items[0].type == "file"
    assert items[0].value == "sub/b"

    items_bare = comp.get_completions([], "@")
    assert len(items_bare) == 1
    assert items_bare[0].type == "file"
    assert items_bare[0].value == ""


def test_r11_shell_completion_disabled_for_escape_and_after_double_dash(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    from click.shell_completion import ShellComplete

    (tmp_path / "dash.rsp").write_text("--\n", encoding="utf-8")

    @click.command(context_settings={"response_file_prefix": "@"})
    @click.argument("target", required=False)
    def build(target):
        pass

    comp = ShellComplete(build, {}, "build", "_BUILD_COMPLETE")

    # Escaped @@ does not return response-file completion
    esc_items = comp.get_completions([], "@@sub")
    assert not (len(esc_items) == 1 and esc_items[0].type == "file")

    # After CLI -- does not return response-file completion
    dd_items = comp.get_completions(["--"], "@sub")
    assert not (len(dd_items) == 1 and dd_items[0].type == "file")

    # After -- inside a valid response file does not return response-file completion
    rf_dd_items = comp.get_completions(["@dash.rsp"], "@sub")
    assert not (len(rf_dd_items) == 1 and rf_dd_items[0].type == "file")
