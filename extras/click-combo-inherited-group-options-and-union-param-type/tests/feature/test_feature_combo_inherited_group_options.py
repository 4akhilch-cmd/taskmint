from __future__ import annotations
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


# ---- Part 2 ----

import contextlib
import os
import typing as t

import pytest

import click
import click.shell_completion
from click.testing import CliRunner


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# --- R1: Construction, flattening, and validation ---


def test_r1_construction_flattening_and_defaults() -> None:
    assert click.UnionType is click.types.UnionType

    u = click.UnionType([int, str])
    assert isinstance(u, click.ParamType)
    assert not isinstance(u, click.types.CompositeParamType)
    assert u.types == (click.INT, click.STRING)
    assert u.name == "integer|text"
    assert u.arity == 1
    assert u.is_composite is False

    named = click.UnionType([int, str], name="id_or_label")
    assert named.name == "id_or_label"

    dedup = click.UnionType([click.IntRange(1, 10), click.IntRange(20, 30)])
    assert dedup.name == "integer range"

    nested = click.UnionType(
        [click.UnionType([int, float]), int | str, t.Union[bool, click.UUID]]
    )
    assert nested.types == (
        click.INT,
        click.FLOAT,
        click.INT,
        click.STRING,
        click.BOOL,
        click.UUID,
    )


def test_r1_rejects_none_and_nonetype_at_any_depth() -> None:
    expected = (
        r"^UnionType does not accept None or NoneType;"
        r" use required=False or default=None instead\.$"
    )
    for bad in [
        [int, None],
        [None, int],
        [int, type(None)],
        [type(None), int],
        [int | None, str],
        [t.Optional[int], str],
        [t.Union[int, None], str],
    ]:
        with pytest.raises(TypeError, match=expected):
            click.UnionType(bad)


def test_r1_rejects_too_few_types_mixed_arity_and_uninstantiated() -> None:
    for bad in [[], [int]]:
        with pytest.raises(TypeError, match=r"^UnionType requires at least two types\.$"):
            click.UnionType(bad)

    for bad in [
        [int, click.Tuple([int, int])],
        [click.Tuple([int, int]), click.Tuple([int, int, int])],
        [(int, int), str],
    ]:
        with pytest.raises(
            TypeError, match=r"^All UnionType members must have the same arity\.$"
        ):
            click.UnionType(bad)

    with pytest.raises(AssertionError):
        click.UnionType([click.IntRange, int])


# --- R2: | composition and convert_type ---


def test_r2_pipe_operator_and_chaining() -> None:
    ch = click.Choice(["a", "b"])
    assert (click.INT | ch).types == (click.INT, ch)
    assert (int | ch).types == (click.INT, ch)
    assert (ch | int).types == (ch, click.INT)
    assert ((int | float) | ch).types == (click.INT, click.FLOAT, ch)
    assert (click.INT | ch | click.FLOAT).types == (click.INT, ch, click.FLOAT)

    fn = lambda s: f"fn:{s}"
    assert (click.INT | fn).convert("hi", None, None) == "fn:hi"
    assert (fn | click.INT).convert("hi", None, None) == "fn:hi"

    comp_lr = (int, int) | click.Tuple([str, float])
    comp_rl = click.Tuple([str, float]) | (int, int)
    assert comp_lr.arity == 2 and comp_rl.arity == 2


def test_r2_convert_type_and_cli_type_resolution(runner: CliRunner) -> None:
    ch = click.Choice(["auto"])
    assert click.types.convert_type(int | float).types == (click.INT, click.FLOAT)
    assert click.types.convert_type(t.Union[int, float]).types == (
        click.INT,
        click.FLOAT,
    )
    assert click.types.convert_type(t.Union[int, float] | ch).types == (
        click.INT,
        click.FLOAT,
        ch,
    )

    @click.command()
    @click.option("--num", type=int | float)
    @click.argument("mode", type=t.Union[int, click.Choice(["auto"])])
    def cli(num, mode):
        click.echo(f"{type(num).__name__}:{num}|{type(mode).__name__}:{mode}")

    res = runner.invoke(cli, ["--num", "3.5", "auto"])
    assert res.exit_code == 0
    assert res.output == "float:3.5|str:auto\n"


def test_r2_pipe_and_convert_type_invalid_operands() -> None:
    expected = (
        r"^UnionType does not accept None or NoneType;"
        r" use required=False or default=None instead\.$"
    )
    assert isinstance(click.INT | str, click.UnionType)

    for make in [
        lambda: click.INT | None,
        lambda: None | click.INT,
        lambda: click.INT | type(None),
        lambda: type(None) | click.INT,
        lambda: click.types.convert_type(int | None),
        lambda: click.types.convert_type(t.Optional[int]),
    ]:
        with pytest.raises(TypeError, match=expected):
            make()

    for make in [
        lambda: click.INT | 42,
        lambda: 42 | click.INT,
        lambda: click.INT | "text",
        lambda: "text" | click.INT,
    ]:
        with pytest.raises(TypeError):
            make()


# --- R3: Uniform arity, nargs, multiple, and -- ---


def test_r3_scalar_arity_allows_variadic_argument_nargs_and_sentinel(
    runner: CliRunner,
) -> None:
    u = click.INT | click.Choice(["-auto", "none"])
    assert u.arity == 1 and u.is_composite is False

    @click.command()
    @click.option("--pair", type=u, nargs=2)
    @click.argument("items", type=u, nargs=-1)
    def cli(pair, items):
        click.echo(f"{pair!r}|{items!r}")

    res = runner.invoke(cli, ["--pair", "7", "none", "--", "-5", "-auto", "42"])
    assert res.exit_code == 0
    assert res.output == "(7, 'none')|(-5, '-auto', 42)\n"

    res_empty = runner.invoke(cli, [])
    assert res_empty.exit_code == 0
    assert res_empty.output == "None|()\n"


def test_r3_composite_arity_infers_nargs_and_supports_multiple(
    runner: CliRunner,
) -> None:
    comp = click.Tuple([int, int]) | click.Tuple([str, float])
    assert comp.arity == 2 and comp.is_composite is True

    opt_inferred = click.Option(["--p"], type=comp)
    assert opt_inferred.nargs == 2
    opt_explicit = click.Option(["--p"], type=comp, nargs=2)
    assert opt_explicit.nargs == 2

    @click.command()
    @click.option("--p", type=comp, multiple=True)
    def cli(p):
        click.echo(repr(p))

    res = runner.invoke(cli, ["--p", "1", "2", "--p", "label", "3.5"])
    assert res.exit_code == 0
    assert res.output == "((1, 2), ('label', 3.5))\n"


def test_r3_composite_arity_rejects_mismatched_nargs() -> None:
    comp = click.Tuple([int, int]) | click.Tuple([str, float])
    for bad_nargs in [1, -1, 3]:
        with pytest.raises(
            ValueError,
            match=rf"^'nargs' must be 2 \(or None\) for type .*, but it was {bad_nargs}\.$",
        ):
            click.Option(["--p"], type=comp, nargs=bad_nargs)


# --- R4: Ordered conversion, error aggregation, and context ---


def test_r4_ordered_conversion_short_circuit_and_none() -> None:
    calls: list[str] = []

    class RecordingType(click.ParamType):
        name = "rec"

        def __init__(self, label: str, ok: bool = True) -> None:
            self.label = label
            self.ok = ok

        def convert(self, value, param, ctx):
            calls.append(self.label)
            if not self.ok:
                self.fail(f"bad {self.label}", param, ctx)
            return f"{self.label}:{value}"

    u = RecordingType("first", ok=True) | RecordingType("second", ok=True)
    assert u(None) is None
    assert calls == []
    assert u.convert("x", None, None) == "first:x"
    assert calls == ["first"]

    int_first = click.INT | click.FLOAT
    float_first = click.FLOAT | click.INT
    assert int_first.convert("42", None, None) == 42
    assert type(int_first.convert("42", None, None)) is int
    assert int_first.convert("3.14", None, None) == 3.14
    assert type(float_first.convert("42", None, None)) is float

    class BoomType(click.ParamType):
        name = "boom"

        def convert(self, value, param, ctx):
            raise RuntimeError("unexpected")

    with pytest.raises(RuntimeError, match="unexpected"):
        (BoomType() | click.STRING).convert("x", None, None)


def test_r4_combined_bad_parameter_cli_and_standalone_mode(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option(
        "--port", type=click.IntRange(1, 65535) | click.Choice(["auto", "none"])
    )
    def serve(port):
        click.echo(repr(port))

    bad = runner.invoke(serve, ["--port", "0"])
    assert bad.exit_code == 2
    expected_msg = (
        "0 is not in the range 1<=x<=65535.; '0' is not one of 'auto', 'none'."
    )
    assert f"Invalid value for '--port': {expected_msg}" in bad.output

    with pytest.raises(click.BadParameter) as exc_info:
        serve.main(["--port", "0"], standalone_mode=False)
    assert exc_info.value.message == expected_msg


def test_r4_context_forwarding_normalize_default_map_and_source(
    runner: CliRunner,
) -> None:
    @click.command(context_settings={"token_normalize_func": str.lower})
    @click.option(
        "--val",
        type=click.INT | click.Choice(["auto", "none"]),
        default="auto",
    )
    @click.pass_context
    def cli(ctx, val):
        src = ctx.get_parameter_source("val")
        click.echo(f"{val!r}:{src.name}")

    r1 = runner.invoke(cli, ["--val", "AUTO"])
    assert r1.exit_code == 0 and r1.output == "'auto':COMMANDLINE\n"

    r2 = runner.invoke(cli, [], default_map={"val": "NONE"})
    assert r2.exit_code == 0 and r2.output == "'none':DEFAULT_MAP\n"

    r3 = runner.invoke(cli, [])
    assert r3.exit_code == 0 and r3.output == "'auto':DEFAULT\n"


# --- R5: Transactional Context resource rollback ---


def test_r5_file_rollback_in_failed_tuple_branch(
    runner: CliRunner, tmp_path
) -> None:
    opened: list[t.IO[t.Any]] = []
    closed_before_second_branch: list[bool] = []

    class TrackingFile(click.File):
        def convert(self, value, param, ctx):
            fh = super().convert(value, param, ctx)
            opened.append(fh)
            return fh

    class ProbeString(click.ParamType):
        name = "text"

        def convert(self, value, param, ctx):
            closed_before_second_branch.append(opened[0].closed)
            return str(value)

    @click.command()
    @click.option(
        "--target",
        type=click.Tuple([TrackingFile("r"), click.INT])
        | click.Tuple([ProbeString(), click.STRING]),
    )
    def run(target):
        click.echo(f"{target!r} closed={opened[0].closed}")

    sample = tmp_path / "a.txt"
    sample.write_text("hi", encoding="utf-8")

    res = runner.invoke(run, ["--target", str(sample), "not-an-int"])
    assert res.exit_code == 0
    assert closed_before_second_branch == [True]
    assert res.output == f"({str(sample)!r}, 'not-an-int') closed=True\n"


def test_r5_call_on_close_and_with_resource_lifo_rollback_and_parent(
    runner: CliRunner,
) -> None:
    events: list[str] = []

    class ResourceType(click.ParamType):
        name = "res"

        def __init__(self, tag: str, should_fail: bool = False) -> None:
            self.tag = tag
            self.should_fail = should_fail

        def convert(self, value, param, ctx):
            if ctx is not None:
                ctx.call_on_close(lambda: events.append(f"cb:{self.tag}"))

                @contextlib.contextmanager
                def cm():
                    events.append(f"enter:{self.tag}")
                    try:
                        yield
                    finally:
                        events.append(f"exit:{self.tag}")

                ctx.with_resource(cm())
            if self.should_fail:
                self.fail(f"fail:{self.tag}", param, ctx)
            return f"ok:{self.tag}:{value}"

    @click.group()
    @click.pass_context
    def grp(ctx):
        ctx.call_on_close(lambda: events.append("parent_close"))

    @grp.command()
    @click.option(
        "--v",
        type=ResourceType("b1", should_fail=True)
        | ResourceType("b2", should_fail=False),
    )
    def sub(v):
        events.append(f"body:{v}")

    res = runner.invoke(grp, ["sub", "--v", "x"])
    assert res.exit_code == 0
    assert events == [
        "enter:b1",
        "exit:b1",
        "cb:b1",
        "enter:b2",
        "body:ok:b2:x",
        "exit:b2",
        "cb:b2",
        "parent_close",
    ]

    # Pre-existing resource on the same context stays intact across rollback.
    events.clear()
    with click.Context(sub) as ctx:
        ctx.call_on_close(lambda: events.append("pre_existing"))
        val = (
            ResourceType("f1", should_fail=True)
            | ResourceType("s2", should_fail=False)
        ).convert("y", None, ctx)
        assert val == "ok:s2:y"
        assert events == ["enter:f1", "exit:f1", "cb:f1", "enter:s2"]
    assert events == [
        "enter:f1",
        "exit:f1",
        "cb:f1",
        "enter:s2",
        "exit:s2",
        "cb:s2",
        "pre_existing",
    ]


# --- R6: Metavar synthesis and Option help ranges ---


def test_r6_metavar_synthesis_dedup_show_choices_and_override(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option("--a", type=click.IntRange(1, 65535) | click.Choice(["auto", "none"]))
    @click.option(
        "--b",
        type=click.IntRange(1, 65535) | click.Choice(["auto", "none"]),
        show_choices=False,
    )
    @click.option("--c", type=click.IntRange(1, 10) | click.IntRange(20, 30))
    @click.option("--d", type=click.INT | click.STRING, metavar="CUSTOM")
    def cli(a, b, c, d):
        pass

    with click.Context(cli) as ctx:
        pa, pb, pc, pd = cli.params
        assert pa.make_metavar(ctx) == "INTEGER RANGE|[auto|none]"
        assert pb.make_metavar(ctx) == "INTEGER RANGE|[TEXT]"
        assert pc.make_metavar(ctx) == "INTEGER RANGE"
        assert pd.make_metavar(ctx) == "CUSTOM"

    help_out = runner.invoke(cli, ["--help"]).output
    assert "--a INTEGER RANGE|[auto|none]" in help_out
    assert "--b INTEGER RANGE|[TEXT]" in help_out
    assert "--d CUSTOM" in help_out


def test_r6_option_help_extra_range_single_multiple_and_none(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option("--single", type=click.IntRange(1, 65535) | click.Choice(["auto"]))
    @click.option(
        "--multi",
        type=click.IntRange(1, 10) | click.FloatRange(0.0, 1.0, min_open=True),
    )
    @click.option("--dup", type=click.IntRange(0, 10) | click.FloatRange(0, 10))
    @click.option("--none-range", type=click.INT | click.Choice(["auto"]))
    def cli(single, multi, dup, none_range):
        pass

    with click.Context(cli) as ctx:
        p_single, p_multi, p_dup, p_none = cli.params
        assert p_single.get_help_extra(ctx)["range"] == "1<=x<=65535"
        assert p_multi.get_help_extra(ctx)["range"] == "1<=x<=10 | 0.0<x<=1.0"
        assert p_dup.get_help_extra(ctx)["range"] == "0<=x<=10"
        assert "range" not in p_none.get_help_extra(ctx)

    help_out = runner.invoke(cli, ["--help"]).output
    assert "[1<=x<=65535]" in help_out
    assert "[1<=x<=10 | 0.0<x<=1.0]" in help_out


# --- R7: Environment-variable splitting ---


def test_r7_envvar_list_splitter_selection_and_splitting() -> None:
    class CommaType(click.ParamType):
        name = "comma"
        envvar_list_splitter = ","

        def convert(self, value, param, ctx):
            return value

    u_path = click.INT | click.Path()
    assert u_path.envvar_list_splitter == os.path.pathsep
    assert u_path.split_envvar_value(f"1{os.path.pathsep}/tmp") == ["1", "/tmp"]

    u_comma_first = CommaType() | click.Path()
    assert u_comma_first.envvar_list_splitter == ","
    assert u_comma_first.split_envvar_value("a,b,c") == ["a", "b", "c"]

    u_path_first = click.Path() | CommaType()
    assert u_path_first.envvar_list_splitter == os.path.pathsep

    u_ws = click.INT | click.Choice(["auto"])
    assert u_ws.envvar_list_splitter is None
    assert u_ws.split_envvar_value("  10   auto  ") == ["10", "auto"]
    assert u_ws.split_envvar_value("") == []


def test_r7_envvar_and_default_map_cli_integration(runner: CliRunner) -> None:
    @click.command()
    @click.option(
        "--items",
        type=click.INT | click.Path(),
        multiple=True,
        envvar="UNION_ITEMS",
    )
    @click.option("--pair", type=click.INT | click.Choice(["auto"]), nargs=2)
    @click.pass_context
    def cli(ctx, items, pair):
        src = ctx.get_parameter_source("items")
        click.echo(f"{items!r}|{pair!r}|{src.name}")

    res = runner.invoke(
        cli,
        [],
        env={"UNION_ITEMS": f"42{os.path.pathsep}/tmp/file"},
        default_map={"pair": "7 auto"},
    )
    assert res.exit_code == 0
    assert res.output == "(42, '/tmp/file')|(7, 'auto')|ENVIRONMENT\n"


# --- R8: click.prompt() choice display ---


def test_r8_prompt_displays_flattened_dedup_choices_and_reprompts(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option(
        "--port",
        type=click.IntRange(1, 65535) | click.Choice(["auto", "none"]),
        prompt="Port",
    )
    def serve(port):
        mode = click.prompt(
            "Mode",
            type=t.Union[int, click.Choice(["a", "b"]), click.Choice(["b", "c"])],
        )
        click.echo(f"{port}|{mode}")

    res = runner.invoke(serve, input="0\nauto\nbad\nc\n")
    assert res.exit_code == 0
    assert "Port (auto, none): " in res.output
    assert (
        "Error: 0 is not in the range 1<=x<=65535.; '0' is not one of 'auto', 'none'."
        in res.output
    )
    assert "Mode (a, b, c): " in res.output
    assert "auto|c\n" in res.output


def test_r8_prompt_hides_choices_when_disabled_or_absent(
    runner: CliRunner,
) -> None:
    @click.command()
    def cli():
        v1 = click.prompt(
            "Hidden", type=click.INT | click.Choice(["x", "y"]), show_choices=False
        )
        v2 = click.prompt("Nums", type=click.INT | click.FLOAT)
        v3 = click.prompt("Empty", type=click.INT | click.Choice([]))
        click.echo(f"{v1}|{v2}|{v3}")

    res = runner.invoke(cli, input="x\n2.5\n9\n")
    assert res.exit_code == 0
    assert "Hidden: " in res.output and "Hidden (" not in res.output
    assert "Nums: " in res.output and "Nums (" not in res.output
    assert "Empty: " in res.output and "Empty (" not in res.output
    assert "x|2.5|9\n" in res.output


# --- R9: Shell completion merging and ordering ---


def test_r9_shell_complete_plain_before_file_and_dedup() -> None:
    @click.command()
    @click.argument(
        "src", type=click.File() | click.Path() | click.Choice(["stdin", "stderr"])
    )
    def ingest(src):
        pass

    comp = click.shell_completion.ShellComplete(ingest, {}, "ingest", "INGEST_COMPLETE")
    items = comp.get_completions([], "st")
    assert [(i.type, i.value) for i in items] == [
        ("plain", "stdin"),
        ("plain", "stderr"),
        ("file", "st"),
    ]

    class HelpItems(click.ParamType):
        name = "hi"

        def __init__(self, entries):
            self._entries = entries

        def shell_complete(self, ctx, param, incomplete):
            return self._entries

    u = (
        click.Path(file_okay=False, dir_okay=True)
        | HelpItems(
            [
                click.shell_completion.CompletionItem("alpha", help="first"),
                click.shell_completion.CompletionItem("beta"),
            ]
        )
        | click.File()
        | HelpItems(
            [
                click.shell_completion.CompletionItem("alpha", help="second"),
                click.shell_completion.CompletionItem("gamma"),
            ]
        )
    )

    @click.command()
    @click.argument("target", type=u)
    def cmd(target):
        pass

    bash = click.shell_completion.BashComplete(cmd, {}, "cmd", "CMD_COMPLETE")
    res = bash.get_completions([], "a")
    assert [(i.type, i.value, i.help) for i in res] == [
        ("plain", "alpha", "first"),
        ("plain", "beta", None),
        ("plain", "gamma", None),
        ("dir", "a", None),
        ("file", "a", None),
    ]


def test_r9_shell_complete_custom_param_callback_precedence() -> None:
    def custom_complete(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem("override")]

    @click.command()
    @click.option(
        "--src",
        type=click.File() | click.Choice(["stdin"]),
        shell_complete=custom_complete,
    )
    def cli(src):
        pass

    comp = click.shell_completion.ShellComplete(cli, {}, "cli", "CLI_COMPLETE")
    items = comp.get_completions(["--src"], "")
    assert [(i.type, i.value) for i in items] == [("plain", "override")]


# --- R10: Introspection via to_info_dict() ---


def test_r10_union_to_info_dict_structure() -> None:
    u = click.INT | click.Choice(["auto"])
    assert u.to_info_dict() == {
        "param_type": "UnionType",
        "name": "integer|choice",
        "types": [
            click.INT.to_info_dict(),
            click.Choice(["auto"]).to_info_dict(),
        ],
    }

    named = click.UnionType([int, float], name="number")
    assert named.to_info_dict() == {
        "param_type": "UnionType",
        "name": "number",
        "types": [click.INT.to_info_dict(), click.FLOAT.to_info_dict()],
    }


def test_r10_to_info_dict_propagates_through_param_command_context() -> None:
    @click.command()
    @click.option("--val", type=click.INT | click.Choice(["auto"]))
    def cli(val):
        pass

    with click.Context(cli) as ctx:
        expected_type = {
            "param_type": "UnionType",
            "name": "integer|choice",
            "types": [
                click.INT.to_info_dict(),
                click.Choice(["auto"]).to_info_dict(),
            ],
        }
        assert cli.params[0].to_info_dict()["type"] == expected_type
        cmd_info = cli.to_info_dict(ctx)
        assert cmd_info["params"][0]["type"] == expected_type
        ctx_info = ctx.to_info_dict()
        assert ctx_info["command"]["params"][0]["type"] == expected_type
