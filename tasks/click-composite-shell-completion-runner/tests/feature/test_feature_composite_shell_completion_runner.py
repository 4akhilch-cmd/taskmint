from __future__ import annotations

import os

import pytest

import click
import click.shell_completion
from click.testing import CliRunner


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# --- R1: Context.completion_index and Tuple.shell_complete ---


def test_r1_context_completion_index_and_tuple_delegation() -> None:
    @click.command()
    def dummy():
        pass

    tup = click.Tuple([click.Choice(["alpha", "beta"]), click.Choice(["10", "20"])])
    param = click.Option(["--pair"], type=tup)

    with click.Context(dummy) as ctx:
        assert ctx.completion_index == 0
        assert [i.value for i in tup.shell_complete(ctx, param, "")] == [
            "alpha",
            "beta",
        ]
        assert [i.value for i in tup.shell_complete(ctx, param, "a")] == ["alpha"]

        ctx.completion_index = 1
        assert [i.value for i in tup.shell_complete(ctx, param, "")] == ["10", "20"]
        assert [i.value for i in tup.shell_complete(ctx, param, "2")] == ["20"]


def test_r1_tuple_shell_complete_out_of_range_and_empty() -> None:
    @click.command()
    def dummy():
        pass

    tup = click.Tuple([click.Choice(["a"]), click.Choice(["b"])])
    param = click.Option(["--pair"], type=tup)

    with click.Context(dummy) as ctx:
        assert ctx.completion_index == 0
        assert [i.value for i in tup.shell_complete(ctx, param, "")] == ["a"]
        ctx.completion_index = 2
        assert tup.shell_complete(ctx, param, "") == []
        ctx.completion_index = -1
        assert tup.shell_complete(ctx, param, "") == []
        ctx.completion_index = 0
        assert click.Tuple([]).shell_complete(ctx, param, "") == []


# --- R2: Multi-value option slot tracking ---


def test_r2_multi_value_option_slot_progression_and_advance(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option(
        "--triple",
        type=(
            click.Choice(["r", "w"]),
            click.Choice(["json", "yaml"]),
            click.Choice(["fast", "slow"]),
        ),
    )
    @click.argument("target", type=click.Choice(["dev", "prod"]))
    def cli(triple, target):
        pass

    assert runner.complete(cli, ["--triple"]).values == ["r", "w"]
    assert runner.complete(cli, ["--triple", "r"]).values == ["json", "yaml"]
    assert runner.complete(cli, ["--triple", "r", "json"]).values == ["fast", "slow"]
    assert runner.complete(cli, ["--triple", "r", "json", "fast"]).values == [
        "dev",
        "prod",
    ]


def test_r2_multi_value_option_inline_equals_and_single_value(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option(
        "--pair",
        type=(click.Choice(["read", "write"]), click.Choice(["json", "yaml"])),
    )
    @click.option("--single", type=click.Choice(["s1", "s2"]))
    @click.argument("dest", type=click.Choice(["d1", "d2"]))
    def cli(pair, single, dest):
        pass

    assert runner.complete(cli, [], "--pair=r").values == ["read"]
    assert runner.complete(cli, ["--pair=read"]).values == ["json", "yaml"]
    assert runner.complete(cli, ["--pair=read", "json"]).values == ["d1", "d2"]
    assert runner.complete(cli, ["--single=s1"]).values == ["d1", "d2"]
    assert runner.complete(cli, [], "--single=s").values == ["s1", "s2"]


def test_r2_multi_value_option_multiple_repetitions(runner: CliRunner) -> None:
    @click.command()
    @click.option(
        "--pair",
        type=(click.Choice(["read", "write"]), click.Choice(["json", "yaml"])),
        multiple=True,
    )
    @click.argument("dest", type=click.Choice(["dev", "prod"]))
    def cli(pair, dest):
        pass

    assert runner.complete(cli, ["--pair", "read", "json", "--pair"]).values == [
        "read",
        "write",
    ]
    assert runner.complete(
        cli, ["--pair", "read", "json", "--pair", "write"]
    ).values == ["json", "yaml"]
    assert runner.complete(cli, ["--pair", "read", "json", "--pair=write"]).values == [
        "json",
        "yaml",
    ]
    assert runner.complete(
        cli, ["--pair", "read", "json", "--pair=write", "yaml"]
    ).values == ["dev", "prod"]


# --- R3: Multi-value and variadic argument slot tracking ---


def test_r3_multi_value_argument_partial_resilient_and_advance(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.argument(
        "first",
        type=(click.Choice(["dev", "prod"]), click.Choice(["us", "eu"])),
    )
    @click.argument("second", type=click.Choice(["east", "west"]))
    def cli(first, second):
        pass

    assert runner.complete(cli, []).values == ["dev", "prod"]
    assert runner.complete(cli, ["dev"]).values == ["us", "eu"]
    # Even if first token is invalid under resilient_parsing, slot advances to 1.
    assert runner.complete(cli, ["invalid"]).values == ["us", "eu"]
    assert runner.complete(cli, ["dev", "us"]).values == ["east", "west"]
    assert runner.complete(cli, ["dev", "us", "east"]).values == []


def test_r3_variadic_argument_tracks_consumed_slot_index(
    runner: CliRunner,
) -> None:
    seen: list[int] = []

    def complete_slot(ctx, param, incomplete):
        seen.append(ctx.completion_index)
        return [click.shell_completion.CompletionItem(f"idx{ctx.completion_index}")]

    @click.command()
    @click.argument("items", nargs=-1, shell_complete=complete_slot)
    def cli(items):
        pass

    assert runner.complete(cli, []).values == ["idx0"]
    assert runner.complete(cli, ["a"]).values == ["idx1"]
    assert runner.complete(cli, ["a", "b"]).values == ["idx2"]
    assert seen == [0, 1, 2]


def test_r3_default_and_envvar_argument_stays_completable_at_zero(
    runner: CliRunner,
) -> None:
    indices: list[int] = []

    def complete_arg(ctx, param, incomplete):
        indices.append(ctx.completion_index)
        return [click.shell_completion.CompletionItem("v1")]

    @click.command()
    @click.argument(
        "target",
        default="v1",
        envvar="TARGET_VAR",
        shell_complete=complete_arg,
    )
    def cli(target):
        pass

    assert runner.complete(cli, []).values == ["v1"]
    assert runner.complete(cli, [], env={"TARGET_VAR": "v1"}).values == ["v1"]
    assert runner.complete(cli, [], default_map={"target": "v1"}).values == ["v1"]
    assert indices == [0, 0, 0]
    assert runner.complete(cli, ["v1"]).values == []


# --- R4: Normalized option matching and non-multiple option suppression ---


def test_r4_normalized_option_prefix_matching(runner: CliRunner) -> None:
    @click.command(context_settings={"token_normalize_func": str.lower})
    @click.option("--verbose", is_flag=True)
    @click.option("--flag/--no-flag", default=False)
    @click.option(
        "--pair",
        type=(click.Choice(["a", "b"]), click.Choice(["1", "2"])),
    )
    def cli(verbose, flag, pair):
        pass

    assert runner.complete(cli, [], "--VER").values == ["--verbose"]
    assert runner.complete(cli, [], "--NO-F").values == ["--no-flag"]
    assert runner.complete(cli, ["--PAIR", "a"]).values == ["1", "2"]


def test_r4_non_multiple_option_suppression_across_spellings(
    runner: CliRunner,
) -> None:
    @click.command(context_settings={"token_normalize_func": str.lower})
    @click.option("--flag/--no-flag", default=False)
    @click.option("--port", type=int)
    @click.option("--tag", multiple=True)
    def cli(flag, port, tag):
        pass

    assert runner.complete(cli, ["--flag"], "--f").values == []
    assert runner.complete(cli, ["--flag"], "--n").values == []
    assert runner.complete(cli, ["--no-flag"], "--f").values == []
    assert runner.complete(cli, ["--NO-FLAG"], "--f").values == []
    assert runner.complete(cli, ["--port=80"], "--p").values == []
    assert runner.complete(cli, ["--PORT=80"], "--p").values == []
    assert runner.complete(cli, ["--tag", "x"], "--t").values == ["--tag"]


# --- R5: -- sentinel and Group(chain=True) transitions ---


def test_r5_double_dash_stops_option_completion_and_advances_positionals(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option("--opt", type=click.Choice(["o1"]))
    @click.argument(
        "pair",
        type=(click.Choice(["-first", "other"]), click.Choice(["-second", "two"])),
    )
    def cli(opt, pair):
        pass

    assert runner.complete(cli, ["--"], "-").values == ["-first"]
    assert runner.complete(cli, ["--", "-first"], "-").values == ["-second"]
    assert runner.complete(cli, ["--opt", "--"], "-").values == ["-first"]


def test_r5_chained_group_transitions_after_fixed_nargs_argument(
    runner: CliRunner,
) -> None:
    @click.group(chain=True)
    def cli():
        pass

    @cli.command()
    @click.argument("pair", type=(click.Choice(["a", "b"]), click.Choice(["1", "2"])))
    def first(pair):
        pass

    @cli.command()
    @click.argument("region", type=click.Choice(["us", "eu"]))
    def second(region):
        pass

    assert runner.complete(cli, ["first"]).values == ["a", "b"]
    assert runner.complete(cli, ["first", "a"]).values == ["1", "2"]
    assert runner.complete(cli, ["first", "a", "1"]).values == ["second"]
    assert runner.complete(cli, ["first", "a", "1", "second"]).values == ["us", "eu"]


# --- R6: CliRunner.complete(..., shell=None) direct mode ---


def test_r6_clirunner_complete_direct_mode_result_fields(runner: CliRunner) -> None:
    @click.command()
    @click.argument("env", type=click.Choice(["dev", "prod"]))
    def cli(env):
        pass

    res = runner.complete(cli, [], "d")
    assert isinstance(res, click.testing.CompletionResult)
    assert res.shell is None
    assert res.formatted is None
    assert res.exit_code == 0
    assert res.values == ["dev"]
    assert len(res.items) == 1 and res.items[0].value == "dev"


def test_r6_clirunner_complete_direct_mode_string_args_and_ctx_extra(
    runner: CliRunner,
) -> None:
    def complete_from_obj(ctx, param, incomplete):
        return [click.shell_completion.CompletionItem(f"{ctx.obj}:{incomplete}")]

    @click.command()
    @click.option("--skip", type=str)
    @click.argument("item", shell_complete=complete_from_obj)
    def cli(skip, item):
        pass

    res = runner.complete(cli, "--skip 'a b'", "xy", obj="CTX")
    assert res.exit_code == 0
    assert res.formatted is None
    assert res.values == ["CTX:xy"]


# --- R7: CliRunner.complete(..., shell=name) wire-protocol mode ---


def test_r7_clirunner_complete_wire_validation_and_four_shells(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option(
        "--pair",
        type=(click.Choice(["read", "write"]), click.Choice(["json", "yaml"])),
    )
    def cli(pair):
        pass

    for bad_shell in ("csh", "", "tcsh"):
        with pytest.raises(
            ValueError,
            match=(
                rf"^Unsupported shell {bad_shell!r}\. Expected one of:"
                r" 'bash', 'fish', 'powershell', 'zsh'\.$"
            ),
        ):
            runner.complete(cli, [], "", shell=bad_shell)

    for sh in ("bash", "zsh", "fish", "powershell"):
        res = runner.complete(cli, ["--pair", "read"], "j", shell=sh, prog_name="my-app.v1")
        assert res.exit_code == 0
        assert res.shell == sh
        assert isinstance(res.formatted, str) and len(res.formatted) > 0
        assert res.values == ["json"]


def test_r7_clirunner_complete_fish_vs_indexed_shells_duplicate_last_token(
    runner: CliRunner,
) -> None:
    def echo_complete(ctx, param, incomplete):
        return [
            click.shell_completion.CompletionItem(
                f"{ctx.params.get('first')}|{incomplete}"
            )
        ]

    @click.command()
    @click.argument("first")
    @click.argument("second", shell_complete=echo_complete)
    def cli(first, second):
        pass

    # Incomplete matches last arg; Fish COMP_CWORD string handling must not drop first arg.
    for sh in ("bash", "zsh", "fish", "powershell"):
        res = runner.complete(cli, ["same"], "same", shell=sh)
        assert res.exit_code == 0
        assert res.values == ["same|same"]


# --- R8: Multi-shell wire stdout parsing ---


def test_r8_zsh_conditional_colon_unescaping(runner: CliRunner) -> None:
    def complete_zsh(ctx, param, incomplete):
        return [
            click.shell_completion.CompletionItem("host:80", help="with help"),
            click.shell_completion.CompletionItem(r"raw\:val"),
            click.shell_completion.CompletionItem("plain:nohelp"),
        ]

    @click.command()
    @click.argument("item", shell_complete=complete_zsh)
    def cli(item):
        pass

    zsh = runner.complete(cli, [], "", shell="zsh")
    assert zsh.exit_code == 0
    assert [(i.value, i.help) for i in zsh.items] == [
        ("host:80", "with help"),
        (r"raw\:val", None),
        ("plain:nohelp", None),
    ]


def test_r8_fish_newline_help_and_bash_powershell_wire_parsing(
    runner: CliRunner,
) -> None:
    def complete_items(ctx, param, incomplete):
        return [
            click.shell_completion.CompletionItem("alpha", help="line1\nline2"),
            click.shell_completion.CompletionItem("beta"),
        ]

    @click.command()
    @click.argument("item", shell_complete=complete_items)
    def cli(item):
        pass

    fish = runner.complete(cli, [], "", shell="fish")
    assert [(i.type, i.value, i.help) for i in fish.items] == [
        ("plain", "alpha", "line1\nline2"),
        ("plain", "beta", None),
    ]

    bash = runner.complete(cli, [], "", shell="bash")
    assert [(i.type, i.value, i.help) for i in bash.items] == [
        ("plain", "alpha", None),
        ("plain", "beta", None),
    ]

    ps = runner.complete(cli, [], "", shell="powershell")
    assert [(i.type, i.value, i.help) for i in ps.items] == [
        ("plain", "alpha", "line1 line2"),
        ("plain", "beta", None),
    ]


def test_r8_wire_parsing_empty_completions_and_file_type(runner: CliRunner) -> None:
    @click.command()
    @click.argument("choice", type=click.Choice(["aaa"]))
    def empty_cli(choice):
        pass

    @click.command()
    @click.argument("path", type=click.File())
    def file_cli(path):
        pass

    for sh in ("bash", "zsh", "fish", "powershell"):
        empty = runner.complete(empty_cli, [], "zzz", shell=sh)
        assert empty.exit_code == 0 and empty.items == [] and empty.values == []

        fres = runner.complete(file_cli, [], "", shell=sh)
        assert fres.exit_code == 0
        assert [(i.type, i.value) for i in fres.items] == [("file", "")]


# --- R9: Quoting and space-containing tokens across all four shells ---


def test_r9_space_containing_args_and_incomplete_across_all_shells(
    runner: CliRunner,
) -> None:
    def complete_second(ctx, param, incomplete):
        return [
            click.shell_completion.CompletionItem(
                f"{ctx.params.get('first')}|{incomplete}", help="ok"
            )
        ]

    @click.command()
    @click.argument("first")
    @click.argument("second", shell_complete=complete_second)
    def cli(first, second):
        pass

    for sh in ("bash", "zsh", "fish", "powershell"):
        res = runner.complete(cli, ["my file"], "hello world", shell=sh)
        assert res.exit_code == 0
        assert res.values == ["my file|hello world"]


def test_r9_space_containing_option_values_across_all_shells(
    runner: CliRunner,
) -> None:
    def complete_slot(ctx, param, incomplete):
        return [
            click.shell_completion.CompletionItem(
                f"s{ctx.completion_index}:{incomplete}"
            )
        ]

    @click.command()
    @click.option("--pair", nargs=2, shell_complete=complete_slot)
    def cli(pair):
        pass

    for sh in ("bash", "zsh", "fish", "powershell"):
        res = runner.complete(cli, ["--pair", "val with space"], "part two", shell=sh)
        assert res.exit_code == 0
        assert res.values == ["s1:part two"]


# --- R10: Environment merging and clean teardown ---


def test_r10_env_merging_override_and_unset_none() -> None:
    def complete_env(ctx, param, incomplete):
        val = (
            f"{os.environ.get('KEEP')}|"
            f"{os.environ.get('OVR')}|"
            f"{os.environ.get('DROP')}|"
            f"{os.environ.get('ADD')}"
        )
        return [click.shell_completion.CompletionItem(val)]

    @click.command()
    @click.argument("x", shell_complete=complete_env)
    def cli(x):
        pass

    runner = CliRunner(env={"KEEP": "k", "OVR": "old", "DROP": "gone"})
    for sh in (None, "bash", "zsh", "fish", "powershell"):
        res = runner.complete(
            cli,
            [],
            "",
            shell=sh,
            env={"OVR": "new", "DROP": None, "ADD": "yes"},
        )
        assert res.values == ["k|new|None|yes"]


def test_r10_env_restoration_no_leak_and_exception_cleanup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("COMP_WORDS", "pre_words")
    monkeypatch.delenv("COMP_CWORD", raising=False)
    monkeypatch.delenv("_LEAK_CLI_COMPLETE", raising=False)

    def boom_complete(ctx, param, incomplete):
        raise RuntimeError("boom")

    @click.command()
    @click.argument("x", type=click.Choice(["a"]))
    def ok_cli(x):
        pass

    @click.command()
    @click.argument("x", shell_complete=boom_complete)
    def fail_cli(x):
        pass

    runner = CliRunner(env={"RUNNER_ONLY": "1"})
    for sh in ("bash", "zsh", "fish", "powershell"):
        runner.complete(ok_cli, [], "", shell=sh, prog_name="leak-cli")
        assert os.environ.get("COMP_WORDS") == "pre_words"
        assert "COMP_CWORD" not in os.environ
        assert "_LEAK_CLI_COMPLETE" not in os.environ
        assert "RUNNER_ONLY" not in os.environ

    with pytest.raises(RuntimeError, match="boom"):
        runner.complete(fail_cli, [], "", shell="bash", prog_name="leak-cli")
    assert os.environ.get("COMP_WORDS") == "pre_words"
    assert "COMP_CWORD" not in os.environ
    assert "_LEAK_CLI_COMPLETE" not in os.environ
    assert "RUNNER_ONLY" not in os.environ


# --- R11: Backward compatibility with existing shell_completion APIs ---


def test_r11_existing_shell_complete_matches_runner_complete_direct(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option("--pair", type=(click.Choice(["a", "b"]), click.Choice(["1", "2"])))
    def cli(pair):
        pass

    direct_api = click.shell_completion.ShellComplete(cli, {}, "cli", "_CLI_COMPLETE")
    items_sc = direct_api.get_completions(["--pair", "a"], "")
    res = runner.complete(cli, ["--pair", "a"], "")
    assert [i.value for i in items_sc] == ["1", "2"]
    assert res.values == [i.value for i in items_sc]


def test_r11_existing_shell_classes_and_wire_formats_remain_consistent(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.argument("mode", type=click.Choice(["alpha", "beta"]))
    def cli(mode):
        pass

    assert click.shell_completion.get_completion_class("bash") is click.shell_completion.BashComplete
    assert click.shell_completion.get_completion_class("zsh") is click.shell_completion.ZshComplete
    assert click.shell_completion.get_completion_class("fish") is click.shell_completion.FishComplete
    assert click.shell_completion.get_completion_class("powershell") is click.shell_completion.PowerShellComplete

    bash_res = runner.complete(cli, [], "a", shell="bash")
    assert bash_res.formatted == "plain,alpha\n"
    zsh_res = runner.complete(cli, [], "a", shell="zsh")
    assert zsh_res.formatted == "plain\nalpha\n_\n"
    ps_res = runner.complete(cli, [], "a", shell="powershell")
    assert ps_res.formatted == "plain\nalpha\n_\n"


# --- Additional edge cases covering resilient partial counts and option suppression ---


def test_r3_variadic_and_nargs3_count_invalid_tokens_under_resilient_parsing(
    runner: CliRunner,
) -> None:
    seen: list[int] = []

    def record_slot(ctx, param, incomplete):
        seen.append(ctx.completion_index)
        return [click.shell_completion.CompletionItem(f"slot{ctx.completion_index}")]

    @click.command()
    @click.argument("nums", type=int, nargs=-1, shell_complete=record_slot)
    def var_int_cli(nums):
        pass

    assert runner.complete(var_int_cli, []).values == ["slot0"]
    assert runner.complete(var_int_cli, ["not_an_int"]).values == ["slot1"]
    assert runner.complete(var_int_cli, ["not_an_int", "also_bad"]).values == ["slot2"]
    assert seen == [0, 1, 2]

    @click.command()
    @click.argument(
        "triple",
        type=(click.Choice(["x1"]), click.Choice(["x2"]), click.Choice(["x3"])),
    )
    @click.argument("tail", type=click.Choice(["done"]))
    def triple_cli(triple, tail):
        pass

    assert runner.complete(triple_cli, []).values == ["x1"]
    assert runner.complete(triple_cli, ["bad1"]).values == ["x2"]
    assert runner.complete(triple_cli, ["bad1", "bad2"]).values == ["x3"]
    assert runner.complete(triple_cli, ["bad1", "bad2", "bad3"]).values == ["done"]


def test_r3_two_arguments_first_nargs1_invalid_and_second_nargs3_partial(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.argument("head", type=int)
    @click.argument(
        "mid",
        type=(click.Choice(["x"]), click.Choice(["y"]), click.Choice(["z"])),
    )
    @click.argument("end", type=click.Choice(["finish"]))
    def cli(head, mid, end):
        pass

    assert runner.complete(cli, ["bad_int"]).values == ["x"]
    assert runner.complete(cli, ["10", "x"]).values == ["y"]
    assert runner.complete(cli, ["10", "x", "y"]).values == ["z"]
    assert runner.complete(cli, ["10", "x", "y", "z"]).values == ["finish"]


def test_r4_option_completion_without_normalize_func_and_partial_suppression(
    runner: CliRunner,
) -> None:
    @click.command()
    @click.option("--verbose", is_flag=True)
    @click.option(
        "-p",
        "--pair",
        type=(click.Choice(["a", "b"]), click.Choice(["1", "2"])),
    )
    @click.option("--tag", multiple=True)
    def cli(verbose, pair, tag):
        pass

    # Without token_normalize_func, standard prefix completion still works.
    assert runner.complete(cli, [], "--v").values == ["--verbose"]
    assert runner.complete(cli, ["--verbose"], "--v").values == []

    # Partially supplied non-multiple multi-value option (long or short) is suppressed.
    long_partial = runner.complete(cli, ["--pair", "a"], "--").values
    assert "--pair" not in long_partial
    assert "--verbose" in long_partial

    short_partial = runner.complete(cli, ["-p", "a"], "-").values
    assert "-p" not in short_partial
    assert "--pair" not in short_partial
    assert "--verbose" in short_partial

    # Multiple option remains available even after prior occurrences.
    assert runner.complete(cli, ["--tag", "x"], "--t").values == ["--tag"]


def test_r5_chained_group_nargs3_partial_and_transition(runner: CliRunner) -> None:
    @click.group(chain=True)
    def cli():
        pass

    @cli.command()
    @click.argument(
        "triple",
        type=(click.Choice(["a"]), click.Choice(["b"]), click.Choice(["c"])),
    )
    def first(triple):
        pass

    @cli.command()
    @click.argument("dest", type=click.Choice(["done"]))
    def second(dest):
        pass

    assert runner.complete(cli, ["first"]).values == ["a"]
    assert runner.complete(cli, ["first", "a"]).values == ["b"]
    assert runner.complete(cli, ["first", "a", "b"]).values == ["c"]
    assert runner.complete(cli, ["first", "a", "b", "c"]).values == ["second"]
    assert runner.complete(cli, ["first", "a", "b", "c", "second"]).values == ["done"]


def test_r3_group_nargs3_partial_and_unknown_option_fallback(
    runner: CliRunner,
) -> None:
    # A Group with a nargs=3 Tuple argument whose slot-0 value collides with a
    # subcommand name must consume the partial argument tokens rather than
    # leaking them into subcommand resolution.
    @click.group()
    @click.argument(
        "triple",
        type=(click.Choice(["sub", "alt"]), click.Choice(["m1", "m2"]), click.Choice(["e1"])),
    )
    def grp(triple):
        pass

    @grp.command()
    @click.argument("leaf", type=click.Choice(["leaf_val"]))
    def sub(leaf):
        pass

    assert runner.complete(grp, []).values == ["sub", "alt"]
    assert runner.complete(grp, ["sub"]).values == ["m1", "m2"]
    assert runner.complete(grp, ["sub", "m1"]).values == ["e1"]
    assert runner.complete(grp, ["sub", "m1", "e1"]).values == ["sub"]
    assert runner.complete(grp, ["sub", "m1", "e1", "sub"]).values == ["leaf_val"]

    # When an unknown option aborts option parsing before positional parsing,
    # arguments still resolve their slot from Context parameter state.
    def set_first(ctx, param, value):
        if value:
            ctx.params["first"] = "f1"
            ctx.set_parameter_source("first", click.ParameterSource.COMMANDLINE)
        return value

    @click.command()
    @click.option("--preset", is_flag=True, is_eager=True, expose_value=False, callback=set_first)
    @click.argument("first", type=click.Choice(["f1", "f2"]))
    @click.argument("second", type=click.Choice(["s1", "s2"]))
    def fallback_cli(first, second):
        pass

    assert runner.complete(fallback_cli, ["--unknown-opt"]).values == ["f1", "f2"]
    assert runner.complete(fallback_cli, ["--preset", "--unknown-opt"]).values == [
        "s1",
        "s2",
    ]

    def set_pair(ctx, param, value):
        if value:
            ctx.params["pair"] = ("p1",)
            ctx.set_parameter_source("pair", click.ParameterSource.COMMANDLINE)
        return value

    @click.command()
    @click.option("--preset-pair", is_flag=True, is_eager=True, expose_value=False, callback=set_pair)
    @click.argument("pair", type=(click.Choice(["p1"]), click.Choice(["p2"])))
    def fallback_pair_cli(pair):
        pass

    assert runner.complete(fallback_pair_cli, ["--preset-pair", "--unknown-opt"]).values == [
        "p2"
    ]
