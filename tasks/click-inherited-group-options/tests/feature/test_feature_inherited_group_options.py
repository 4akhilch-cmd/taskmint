import pytest
import click
from click.testing import CliRunner


# R1: Option configuration and validation
def test_r1_inherit_attribute_and_to_info_dict():
    opt_true = click.Option(["--verbose"], is_flag=True, inherit=True)
    assert opt_true.inherit is True
    assert opt_true.to_info_dict()["inherit"] is True

    opt_false = click.Option(["--quiet"], is_flag=True)
    assert opt_false.inherit is False
    assert "inherit" not in opt_false.to_info_dict()


def test_r1_inherit_with_is_eager_raises_type_error():
    with pytest.raises(TypeError, match="^Inherited options cannot be eager\\.$"):
        click.Option(["--version"], is_flag=True, is_eager=True, inherit=True)

    # Allowed on plain Command (behaves like regular option)
    @click.command()
    @click.option("--name", inherit=True, default="world")
    def cmd(name):
        click.echo(name)

    r = CliRunner().invoke(cmd, ["--name", "alice"])
    assert r.exit_code == 0 and r.output == "alice\n"


# R2: Descendant propagation
def test_r2_propagates_to_nested_groups_and_leaf_commands():
    @click.group()
    @click.option("--env", default="dev", inherit=True)
    def root(env):
        click.echo(f"root:{env}")

    @root.group()
    def mid():
        click.echo("mid")

    @mid.command()
    def leaf():
        click.echo("leaf")

    r = CliRunner().invoke(root, ["mid", "leaf", "--env", "prod"])
    assert r.exit_code == 0
    assert r.output == "root:prod\nmid\nleaf\n"


def test_r2_respects_token_normalize_func_and_non_inherit_stays_local():
    @click.group(context_settings={"token_normalize_func": str.lower})
    @click.option("--env", default="dev", inherit=True)
    @click.option("--local-only", is_flag=True)
    def cli(env, local_only):
        click.echo(f"env={env}")

    @cli.command()
    def run():
        click.echo("run")

    runner = CliRunner()
    r1 = runner.invoke(cli, ["run", "--ENV", "staging"])
    assert r1.exit_code == 0 and r1.output == "env=staging\nrun\n"

    r2 = runner.invoke(cli, ["run", "--local-only"])
    assert r2.exit_code == 2


# R3: Shadowing across subtrees
def test_r3_shadowing_by_name_or_flag_across_entire_subtree():
    @click.group()
    @click.option("-f", "--format", "fmt", default="text", inherit=True)
    def root(fmt):
        click.echo(f"root:{fmt}")

    @root.group()
    @click.option("-f", "--file", default="none")
    def mid(file):
        click.echo(f"mid:{file}")

    @mid.command()
    def leaf():
        click.echo("leaf")

    runner = CliRunner()
    # mid defines -f (even with inherit=False), shadowing root's -f/--format on mid AND leaf
    r = runner.invoke(root, ["mid", "leaf", "--format", "json"])
    assert r.exit_code == 2


def test_r3_nested_group_inherit_shadows_root_for_descendants():
    @click.group()
    @click.option("--mode", default="root_def", inherit=True)
    def root(mode):
        click.echo(f"root:{mode}")

    @root.group()
    @click.option("--mode", default="mid_def", inherit=True)
    def mid(mode):
        click.echo(f"mid:{mode}")

    @mid.command()
    @click.pass_context
    def leaf(ctx):
        click.echo(f"leaf:{ctx.get_inherited_param('mode')}")

    r = CliRunner().invoke(root, ["mid", "leaf", "--mode", "custom"])
    assert r.exit_code == 0
    assert r.output == "root:root_def\nmid:custom\nleaf:custom\n"


# R4: Ancestor binding before callbacks run
def test_r4_post_subcommand_binds_before_ancestor_callback():
    events = []

    @click.group()
    @click.option("--config", default="default.cfg", inherit=True)
    @click.pass_context
    def cli(ctx, config):
        events.append(("group", config, ctx.get_parameter_source("config").name))

    @cli.command()
    def run():
        events.append(("run",))

    r = CliRunner().invoke(cli, ["run", "--config", "prod.cfg"])
    assert r.exit_code == 0
    assert events == [("group", "prod.cfg", "COMMANDLINE"), ("run",)]


def test_r4_child_callback_does_not_receive_inherited_kwarg():
    @click.group()
    @click.option("--debug", is_flag=True, inherit=True)
    def cli(debug):
        click.echo(f"debug={debug}")

    @cli.command()
    def sub():
        click.echo("ok")

    r = CliRunner().invoke(cli, ["sub", "--debug"])
    assert r.exit_code == 0
    assert r.output == "debug=True\nok\n"


# R5: Cross-level merging and ParameterSource precedence
def test_r5_count_multiple_and_scalar_cross_level_merge():
    @click.group()
    @click.option("-v", count=True, inherit=True)
    @click.option("--tag", multiple=True, inherit=True)
    @click.option("--mode", default="a", inherit=True)
    def cli(v, tag, mode):
        click.echo(f"v={v}|tag={list(tag)}|mode={mode}")

    @cli.command()
    def run():
        pass

    r = CliRunner().invoke(
        cli,
        ["-v", "--tag", "t1", "--mode", "first", "run", "-vv", "--tag", "t2", "--mode", "second"],
    )
    assert r.exit_code == 0
    assert r.output == "v=3|tag=['t1', 't2']|mode=second\n"


def test_r5_omitting_on_descendant_never_downgrades_ancestor_source():
    @click.group()
    @click.option("--mode", default="dev", inherit=True)
    @click.pass_context
    def cli(ctx, mode):
        click.echo(f"{mode}:{ctx.get_parameter_source('mode').name}")

    @cli.command()
    def run():
        pass

    r = CliRunner().invoke(cli, ["--mode", "prod", "run"])
    assert r.exit_code == 0
    assert r.output == "prod:COMMANDLINE\n"


# R6: Short-option clustering and -- boundary
def test_r6_mixed_short_option_clustering():
    @click.group()
    @click.option("-v", count=True, inherit=True)
    def cli(v):
        click.echo(f"v={v}")

    @cli.command()
    @click.option("-x", is_flag=True)
    @click.option("-o", default="")
    def run(x, o):
        click.echo(f"x={x},o={o}")

    runner = CliRunner()
    r1 = runner.invoke(cli, ["run", "-vx"])
    assert r1.exit_code == 0 and r1.output == "v=1\nx=True,o=\n"

    r2 = runner.invoke(cli, ["run", "-xvo", "out.txt"])
    assert r2.exit_code == 0 and r2.output == "v=1\nx=True,o=out.txt\n"


def test_r6_double_dash_treats_inherited_flags_as_positional():
    @click.group()
    @click.option("-v", "--verbose", count=True, inherit=True)
    def cli(verbose):
        click.echo(f"v={verbose}")

    @cli.command()
    @click.argument("items", nargs=-1)
    def run(items):
        click.echo(" ".join(items))

    r = CliRunner().invoke(cli, ["run", "-v", "--", "-v", "--verbose"])
    assert r.exit_code == 0
    assert r.output == "v=1\n-v --verbose\n"


# R7: Chained groups
def test_r7_chained_group_accumulates_across_stages():
    @click.group(chain=True)
    @click.option("-v", count=True, inherit=True)
    @click.option("--tag", multiple=True, inherit=True)
    @click.option("--mode", default="init", inherit=True)
    def cli(v, tag, mode):
        click.echo(f"g:v={v},tag={list(tag)},mode={mode}")

    @cli.command()
    def s1():
        click.echo("s1")

    @cli.command()
    def s2():
        click.echo("s2")

    r = CliRunner().invoke(
        cli, ["s1", "-v", "--tag", "a", "--mode", "m1", "s2", "-vv", "--tag", "b", "--mode", "m2"]
    )
    assert r.exit_code == 0
    assert r.output == "g:v=3,tag=['a', 'b'],mode=m2\ns1\ns2\n"


def test_r7_chained_group_respects_local_shadowing():
    @click.group(chain=True)
    @click.option("--mode", default="root", inherit=True)
    def cli(mode):
        click.echo(f"g:{mode}")

    @cli.command()
    @click.option("--mode", default="local")
    def s1(mode):
        click.echo(f"s1:{mode}")

    @cli.command()
    def s2():
        click.echo("s2")

    r = CliRunner().invoke(cli, ["s1", "--mode", "local_val", "s2", "--mode", "group_val"])
    assert r.exit_code == 0
    assert r.output == "g:group_val\ns1:local_val\ns2\n"


# R8: Validation, callbacks, and --help isolation
def test_r8_validation_and_callback_use_ancestor_context():
    seen = []

    def cb(ctx, param, value):
        seen.append(ctx.info_name)
        return value

    @click.group()
    @click.option("--num", type=int, inherit=True, callback=cb)
    def cli(num):
        click.echo(f"num={num}")

    @cli.command()
    def run():
        pass

    runner = CliRunner()
    r_ok = runner.invoke(cli, ["run", "--num", "42"])
    assert r_ok.exit_code == 0 and r_ok.output == "num=42\n"
    assert all(name == "cli" for name in seen)

    r_bad = runner.invoke(cli, ["run", "--num", "notanint"], standalone_mode=False)
    assert isinstance(r_bad.exception, click.BadParameter)
    assert r_bad.exception.ctx.info_name == "cli"


def test_r8_subcommand_help_exits_zero_without_running_ancestor_callback():
    called = []

    @click.group()
    @click.option("--env", default="dev", inherit=True)
    def cli(env):
        called.append(env)

    @cli.command()
    def run():
        called.append("run")

    r = CliRunner().invoke(cli, ["run", "--help"])
    assert r.exit_code == 0
    assert called == []


# R9: Help rendering (Inherited Options section)
def test_r9_inherited_options_section_order_nearest_to_root():
    @click.group()
    @click.option("--root-opt", inherit=True, help="From root.")
    @click.option("--root-hidden", inherit=True, hidden=True, help="Hidden.")
    def root(root_opt, root_hidden):
        pass

    @root.group()
    @click.option("--mid-opt", inherit=True, help="From mid.")
    def mid(mid_opt):
        pass

    @mid.command()
    def leaf():
        pass

    out = CliRunner().invoke(root, ["mid", "leaf", "--help"]).output
    assert "Inherited Options:" in out
    assert "--root-hidden" not in out
    assert out.index("--mid-opt") < out.index("--root-opt")


def test_r9_inherited_options_section_omitted_when_none_visible():
    @click.group()
    @click.option("--fmt", inherit=True, help="Format.")
    def cli(fmt):
        pass

    @cli.command()
    @click.option("--fmt", help="Local format.")
    def shadowed(fmt):
        pass

    out = CliRunner().invoke(cli, ["shadowed", "--help"]).output
    assert "Inherited Options:" not in out


# R10: Shell completion
def test_r10_shell_completion_inherited_names_and_suppression():
    from click.shell_completion import ShellComplete

    @click.group()
    @click.option("--format", type=click.Choice(["json", "yaml"]), inherit=True)
    @click.option("-v", "--verbose", count=True, inherit=True)
    def cli(format, verbose):
        pass

    @cli.command()
    def export():
        pass

    comp = ShellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    assert [i.value for i in comp.get_completions(["export"], "--f")] == ["--format"]
    # Suppressed when already provided before or after subcommand
    assert comp.get_completions(["--format", "json", "export"], "--f") == []
    assert comp.get_completions(["export", "--format", "json"], "--f") == []
    # Count option is NOT suppressed after first use
    assert "--verbose" in [i.value for i in comp.get_completions(["-v", "export"], "--v")]


def test_r10_shell_completion_inherited_option_values():
    from click.shell_completion import ShellComplete

    @click.group()
    @click.option("--format", type=click.Choice(["json", "yaml"]), inherit=True)
    def cli(format):
        pass

    @cli.command()
    def export():
        pass

    comp = ShellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    assert [i.value for i in comp.get_completions(["export", "--format"], "j")] == ["json"]


# R11: Context.get_inherited_param
def test_r11_get_inherited_param_walks_to_root_and_preserves_falsy():
    cmd_root = click.Command("root")
    cmd_mid = click.Command("mid")
    cmd_leaf = click.Command("leaf")

    root_ctx = click.Context(cmd_root)
    root_ctx.params["a"] = "from_root"
    root_ctx.params["falsy_none"] = None
    root_ctx.params["falsy_false"] = False
    root_ctx.params["falsy_zero"] = 0

    mid_ctx = click.Context(cmd_mid, parent=root_ctx)
    mid_ctx.params["a"] = "from_mid"
    mid_ctx.params["falsy_none"] = None

    leaf_ctx = click.Context(cmd_leaf, parent=mid_ctx)

    assert leaf_ctx.get_inherited_param("a") == "from_mid"
    assert leaf_ctx.get_inherited_param("falsy_none", "fallback") is None
    assert leaf_ctx.get_inherited_param("falsy_false", True) is False
    assert leaf_ctx.get_inherited_param("falsy_zero", 99) == 0


def test_r11_get_inherited_param_returns_default_when_missing():
    root_ctx = click.Context(click.Command("root"))
    child_ctx = click.Context(click.Command("child"), parent=root_ctx)
    assert child_ctx.get_inherited_param("nope") is None
    assert child_ctx.get_inherited_param("nope", "default_val") == "default_val"

def test_r4_invoked_subcommand_and_ancestor_close_lifecycle():
    events = []

    def reg_close(ctx, param, value):
        ctx.call_on_close(lambda: events.append("anc_close"))
        return value

    @click.group()
    @click.option("--init", default="x", callback=reg_close)
    @click.option("--flag", is_flag=True, inherit=True)
    @click.pass_context
    def root(ctx, init, flag):
        events.append(("root", ctx.invoked_subcommand, flag))

    @root.group()
    @click.pass_context
    def mid(ctx):
        events.append(("mid", ctx.invoked_subcommand))

    @mid.command()
    def leaf():
        events.append("leaf")

    r = CliRunner().invoke(root, ["mid", "leaf", "--flag"])
    assert r.exit_code == 0
    assert events == [("root", "mid", True), ("mid", "leaf"), "leaf", "anc_close"]


def test_r5_boolean_flag_with_secondary_opts_rightmost_wins():
    @click.group()
    @click.option("--color/--no-color", default=False, inherit=True)
    def cli(color):
        click.echo(f"color={color}")

    @cli.command()
    def run():
        pass

    runner = CliRunner()
    r1 = runner.invoke(cli, ["run", "--color"])
    assert r1.exit_code == 0 and r1.output == "color=True\n"

    r2 = runner.invoke(cli, ["--color", "run", "--no-color"])
    assert r2.exit_code == 0 and r2.output == "color=False\n"


def test_r7_nested_chained_group_under_root_with_inherited_option():
    events = []

    @click.group()
    @click.option("-v", count=True, inherit=True)
    def root(v):
        events.append(("root", v))

    @root.group(chain=True)
    def pipe():
        events.append("pipe")

    @pipe.command()
    def step1():
        events.append("step1")

    @pipe.command()
    def step2():
        events.append("step2")

    r = CliRunner().invoke(root, ["pipe", "step1", "-v", "step2", "-vv"])
    assert r.exit_code == 0
    assert events == [("root", 3), "pipe", "step1", "step2"]


def test_r3_shadowing_by_param_name_only_with_distinct_flags():
    @click.group()
    @click.option("--root-mode", "mode", default="r", inherit=True, help="Root mode.")
    def cli(mode):
        click.echo(f"root:{mode}")

    @cli.command()
    @click.option("--local-mode", "mode", default="l", help="Local mode.")
    def run(mode):
        click.echo(f"run:{mode}")

    runner = CliRunner()
    # --root-mode is shadowed because local option shares param name "mode"
    r = runner.invoke(cli, ["run", "--root-mode", "x"])
    assert r.exit_code == 2
    assert "Inherited Options:" not in runner.invoke(cli, ["run", "--help"]).output


def test_r3_shadowing_by_overlapping_flag_only_with_distinct_names():
    @click.group()
    @click.option("-f", "--format", "parent_fmt", default="text", inherit=True, help="Fmt.")
    def cli(parent_fmt):
        click.echo(f"root:{parent_fmt}")

    @cli.command()
    @click.option("-f", "--file", "local_file", default="a.txt", help="File.")
    def run(local_file):
        click.echo(f"run:{local_file}")

    runner = CliRunner()
    # --format is shadowed because local option overlaps on -f
    r = runner.invoke(cli, ["run", "--format", "json"])
    assert r.exit_code == 2
    assert "Inherited Options:" not in runner.invoke(cli, ["run", "--help"]).output


def test_r2_non_inherited_groups_and_chained_groups_coexist_with_inherited():
    # Verify non-inherited regular and chained groups preserve behavior alongside inherited
    @click.group()
    @click.pass_context
    def plain(ctx):
        click.echo(f"plain:{ctx.invoked_subcommand}")

    @plain.command()
    def psub():
        click.echo("psub")

    @click.group(chain=True)
    def plain_chain():
        click.echo("pchain")

    @plain_chain.command()
    def pc1():
        click.echo("pc1")

    @plain_chain.command()
    def pc2():
        click.echo("pc2")

    @click.group()
    @click.option("--flag", is_flag=True, inherit=True)
    def inh(flag):
        click.echo(f"inh:{flag}")

    @inh.command()
    def isub():
        click.echo("isub")

    runner = CliRunner()
    assert runner.invoke(plain, ["psub"]).output == "plain:psub\npsub\n"
    assert runner.invoke(plain_chain, ["pc1", "pc2"]).output == "pchain\npc1\npc2\n"
    assert runner.invoke(inh, ["isub", "--flag"]).output == "inh:True\nisub\n"
