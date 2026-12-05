import io

import click
import pytest
from click.core import ParameterSource
from click.shell_completion import ShellComplete
from click.testing import CliRunner


# ---------------------------------------------------------------------------
# R1: Default behavior, inheritance, and Context.to_info_dict()
# ---------------------------------------------------------------------------


def test_r1_root_default_and_to_info_dict():
    @click.command("demo")
    @click.option("--a", type=int)
    @click.option("--b", type=int)
    def cmd(a, b):
        click.echo(f"{a}:{b}")

    ctx_default = click.Context(cmd, info_name="demo")
    assert ctx_default.collect_errors is False
    assert "collect_errors" not in ctx_default.to_info_dict()

    ctx_false = click.Context(cmd, info_name="demo", collect_errors=False)
    assert ctx_false.collect_errors is False
    assert "collect_errors" not in ctx_false.to_info_dict()

    ctx_true = click.Context(cmd, info_name="demo", collect_errors=True)
    assert ctx_true.collect_errors is True
    assert ctx_true.to_info_dict()["collect_errors"] is True

    # Default collect_errors=False keeps standard abort-on-first-error behavior.
    with pytest.raises(click.BadParameter) as exc_info:
        cmd.main(["--a", "bad1", "--b", "bad2"], standalone_mode=False)
    assert type(exc_info.value) is click.BadParameter


def test_r1_group_and_chain_inheritance_and_override():
    @click.group(context_settings={"collect_errors": True})
    def cli():
        pass

    @cli.command()
    @click.option("--a", type=int)
    @click.option("--b", type=int)
    @click.pass_context
    def inherited(ctx, a, b):
        click.echo(f"{ctx.collect_errors}|{ctx.to_info_dict().get('collect_errors')}")

    @cli.command(context_settings={"collect_errors": False})
    @click.option("--a", type=int)
    @click.option("--b", type=int)
    @click.pass_context
    def disabled(ctx, a, b):
        click.echo(f"{ctx.collect_errors}|{'collect_errors' in ctx.to_info_dict()}")

    runner = CliRunner()
    r_ok = runner.invoke(cli, ["inherited"])
    assert r_ok.exit_code == 0
    assert r_ok.output.strip() == "True|True"

    r_dis = runner.invoke(cli, ["disabled"])
    assert r_dis.exit_code == 0
    assert r_dis.output.strip() == "False|False"

    with pytest.raises(click.MultiUsageError) as exc_inh:
        cli.main(["inherited", "--a", "x", "--b", "y"], standalone_mode=False)
    assert len(exc_inh.value.errors) == 2

    with pytest.raises(click.BadParameter) as exc_dis:
        cli.main(["disabled", "--a", "x", "--b", "y"], standalone_mode=False)
    assert type(exc_dis.value) is click.BadParameter

    # Chained group inheritance and per-subcommand override.
    @click.group(chain=True, context_settings={"collect_errors": True})
    def chained():
        pass

    @chained.command()
    @click.option("--x", type=int)
    @click.option("--y", type=int)
    def step1(x, y):
        click.echo(f"s1:{x}:{y}")

    @chained.command(context_settings={"collect_errors": False})
    @click.option("--p", type=int)
    @click.option("--q", type=int)
    def step2(p, q):
        click.echo(f"s2:{p}:{q}")

    with pytest.raises(click.MultiUsageError) as exc_c1:
        chained.main(["step1", "--x", "bad", "--y", "bad"], standalone_mode=False)
    assert len(exc_c1.value.errors) == 2

    with pytest.raises(click.BadParameter) as exc_c2:
        chained.main(["step2", "--p", "bad", "--q", "bad"], standalone_mode=False)
    assert type(exc_c2.value) is click.BadParameter


def test_r1_direct_child_context_inheritance_and_override():
    @click.command()
    def parent_cmd():
        pass

    @click.command()
    def child_cmd():
        pass

    p_true = click.Context(parent_cmd, collect_errors=True)
    p_false = click.Context(parent_cmd, collect_errors=False)

    assert click.Context(child_cmd, parent=p_true).collect_errors is True
    assert click.Context(child_cmd, parent=p_true, collect_errors=False).collect_errors is False
    assert click.Context(child_cmd, parent=p_false).collect_errors is False
    assert click.Context(child_cmd, parent=p_false, collect_errors=True).collect_errors is True


# ---------------------------------------------------------------------------
# R2: Error-count raising semantics (0 / 1 / >= 2)
# ---------------------------------------------------------------------------


def test_r2_zero_errors_and_single_error_passthrough():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    @click.option("--host", required=True)
    @click.option("--flag", is_flag=True)
    @click.argument("coords", nargs=2, type=int, required=False)
    def cmd(port, host, flag, coords):
        click.echo(f"{host}:{port}:{flag}:{coords}")

    runner = CliRunner()
    ok = runner.invoke(cmd, ["--port", "8080", "--host", "localhost", "--flag", "1", "2"])
    assert ok.exit_code == 0
    assert ok.output.strip() == "localhost:8080:True:(1, 2)"

    with pytest.raises(click.NoSuchOption) as exc_nso:
        cmd.main(["--host", "h", "--nope"], standalone_mode=False)
    assert type(exc_nso.value) is click.NoSuchOption

    with pytest.raises(click.BadOptionUsage) as exc_bou:
        cmd.main(["--host", "h", "--port"], standalone_mode=False)
    assert type(exc_bou.value) is click.BadOptionUsage

    with pytest.raises(click.BadOptionUsage) as exc_bou2:
        cmd.main(["--host", "h", "--flag=yes"], standalone_mode=False)
    assert type(exc_bou2.value) is click.BadOptionUsage

    with pytest.raises(click.BadParameter) as exc_bp:
        cmd.main(["--host", "h", "--port", "abc"], standalone_mode=False)
    assert type(exc_bp.value) is click.BadParameter

    with pytest.raises(click.MissingParameter) as exc_mp:
        cmd.main(["--port", "80"], standalone_mode=False)
    assert type(exc_mp.value) is click.MissingParameter

    with pytest.raises(click.BadArgumentUsage) as exc_bau:
        cmd.main(["--host", "h", "1"], standalone_mode=False)
    assert type(exc_bau.value) is click.BadArgumentUsage

    with pytest.raises(click.UsageError) as exc_ue:
        cmd.main(["--host", "h", "1", "2", "extra"], standalone_mode=False)
    assert type(exc_ue.value) is click.UsageError


def test_r2_multiple_errors_raise_multi_usage_error():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--a", type=int)
    @click.option("--b", type=int)
    @click.option("--c", required=True)
    def cmd(a, b, c):
        pass

    with pytest.raises(click.MultiUsageError) as exc_two:
        cmd.main(["--a", "bad1", "--c", "ok", "--b", "bad2"], standalone_mode=False)
    err = exc_two.value
    assert isinstance(err, click.UsageError)
    assert err.exit_code == 2
    assert isinstance(err.errors, tuple)
    assert len(err.errors) == 2
    assert err.ctx is not None

    with pytest.raises(click.MultiUsageError) as exc_three:
        cmd.main(["--a", "bad1", "--b", "bad2"], standalone_mode=False)
    assert len(exc_three.value.errors) == 3


# ---------------------------------------------------------------------------
# R3: Eager options short-circuit cleanly
# ---------------------------------------------------------------------------


def test_r3_help_and_version_short_circuit_despite_errors():
    @click.command(context_settings={"collect_errors": True})
    @click.version_option("2.5.0")
    @click.option("--port", type=int)
    @click.option("--pair", nargs=2, type=int)
    @click.option("--host", required=True)
    def serve(port, pair, host):
        pass

    runner = CliRunner()

    res_help = runner.invoke(serve, ["--unknown", "--port", "abc", "extra", "--help"])
    assert res_help.exit_code == 0
    assert "Usage:" in res_help.output

    res_ver = runner.invoke(serve, ["--unknown", "--port", "abc", "--version"])
    assert res_ver.exit_code == 0
    assert "2.5.0" in res_ver.output

    res_pair_help = runner.invoke(serve, ["--pair", "--help"])
    assert res_pair_help.exit_code == 0
    assert "Usage:" in res_pair_help.output


def test_r3_custom_eager_option_short_circuit_and_eager_error():
    ran = []

    def eager_exit(ctx, param, value):
        if value:
            ran.append("eager_exit")
            click.echo("EAGER_DONE")
            ctx.exit(0)

    def non_eager_cb(ctx, param, value):
        ran.append("non_eager")
        return value

    @click.command(context_settings={"collect_errors": True})
    @click.option(
        "--diag",
        is_flag=True,
        is_eager=True,
        expose_value=False,
        callback=eager_exit,
    )
    @click.option("--port", type=int, callback=non_eager_cb)
    @click.option("--req", required=True)
    def cli(port, req):
        pass

    runner = CliRunner()
    res = runner.invoke(cli, ["--unknown", "--port", "bad", "--diag", "extra"])
    assert res.exit_code == 0
    assert "EAGER_DONE" in res.output
    assert ran == ["eager_exit"]

    def eager_fail(ctx, param, value):
        if value:
            raise click.BadParameter("eager boom", ctx=ctx, param=param)

    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    @click.option("--check", is_flag=True, is_eager=True, callback=eager_fail)
    def cli2(port, check):
        pass

    with pytest.raises(click.MultiUsageError) as exc:
        cli2.main(["--port", "bad", "--check"], standalone_mode=False)
    assert len(exc.value.errors) == 2
    assert "eager boom" in exc.value.errors[0].format_message()
    assert "--port" in exc.value.errors[1].format_message()


# ---------------------------------------------------------------------------
# R4: Non-aborting parser recovery and mixed short-option clusters
# ---------------------------------------------------------------------------


def test_r4_parser_recovery_unknown_fuzzy_and_bad_option_usage():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    @click.option("--flag", is_flag=True)
    @click.option("--pair", nargs=2, type=int)
    def cmd(port, flag, pair):
        pass

    with pytest.raises(click.MultiUsageError) as exc:
        cmd.main(["--prot", "--flag=1", "--pair", "onlyone"], standalone_mode=False)
    errs = exc.value.errors
    assert [type(e) for e in errs] == [
        click.NoSuchOption,
        click.BadOptionUsage,
        click.BadOptionUsage,
    ]
    assert errs[0].option_name == "--prot"
    assert "Did you mean" in errs[0].format_message()
    assert "--port" in errs[0].format_message()
    assert errs[1].option_name == "--flag"
    assert errs[2].option_name == "--pair"
    assert not any("extra argument" in e.format_message() for e in errs)

    # Explicit attached partial value starting with '-' must not be re-parsed as an option.
    with pytest.raises(click.MultiUsageError) as exc2:
        cmd.main(["--flag=1", "--pair=-only"], standalone_mode=False)
    assert [type(e) for e in exc2.value.errors] == [click.BadOptionUsage, click.BadOptionUsage]



def test_r4_mixed_short_clusters_flags_and_value_options():
    observed = {}

    def record_v(ctx, param, value):
        observed["v"] = value
        return value

    def record_p(ctx, param, value):
        observed["p"] = value
        return value

    @click.command(context_settings={"collect_errors": True})
    @click.option("-v", is_flag=True, callback=record_v)
    @click.option("-p", type=int, callback=record_p)
    @click.option("-q", nargs=2, type=int)
    def cmd(v, p, q):
        pass

    observed.clear()
    with pytest.raises(click.MultiUsageError) as exc1:
        cmd.main(["-xvy"], standalone_mode=False)
    assert [type(e) for e in exc1.value.errors] == [click.NoSuchOption, click.NoSuchOption]
    assert [e.option_name for e in exc1.value.errors] == ["-x", "-y"]
    assert observed["v"] is True

    observed.clear()
    with pytest.raises(click.MultiUsageError) as exc2:
        cmd.main(["-xvp", "8080", "-z"], standalone_mode=False)
    assert [e.option_name for e in exc2.value.errors] == ["-x", "-z"]
    assert observed["v"] is True
    assert observed["p"] == 8080

    observed.clear()
    with pytest.raises(click.MultiUsageError) as exc3:
        cmd.main(["-xp9090", "-z"], standalone_mode=False)
    assert [e.option_name for e in exc3.value.errors] == ["-x", "-z"]
    assert observed["p"] == 9090

    with pytest.raises(click.MultiUsageError) as exc4:
        cmd.main(["-xp"], standalone_mode=False)
    assert [type(e) for e in exc4.value.errors] == [click.NoSuchOption, click.BadOptionUsage]
    assert exc4.value.errors[0].option_name == "-x"
    assert exc4.value.errors[1].option_name == "-p"

    with pytest.raises(click.MultiUsageError) as exc5:
        cmd.main(["-xq1"], standalone_mode=False)
    assert [type(e) for e in exc5.value.errors] == [click.NoSuchOption, click.BadOptionUsage]
    assert not any("extra argument" in e.format_message() for e in exc5.value.errors)


def test_r4_no_duplicate_missing_parameter_for_parser_failed_params():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int, required=True)
    @click.option("--pair", nargs=2, type=int, multiple=True)
    @click.argument("coords", nargs=2, type=int, required=True)
    def cmd(port, pair, coords):
        pass

    with pytest.raises(click.MultiUsageError) as exc:
        cmd.main(["1", "--port"], standalone_mode=False)
    errs = exc.value.errors
    assert [type(e) for e in errs] == [click.BadOptionUsage, click.BadArgumentUsage]
    assert not any(isinstance(e, click.MissingParameter) for e in errs)

    with pytest.raises(click.MultiUsageError) as exc2:
        cmd.main(["--port", "80", "1", "2", "--pair", "bad", "2", "--pair"], standalone_mode=False)
    assert [type(e) for e in exc2.value.errors] == [click.BadOptionUsage, click.BadParameter]


def test_r4_double_dash_ignore_unknown_and_token_normalize():
    @click.command(
        context_settings={
            "collect_errors": True,
            "ignore_unknown_options": True,
            "token_normalize_func": str.lower,
        }
    )
    @click.option("--port", type=int)
    @click.option("--host", required=True)
    @click.argument("rest", nargs=-1)
    def cmd(port, host, rest):
        click.echo(f"{host}:{port}:{list(rest)}")

    runner = CliRunner()
    ok = runner.invoke(cmd, ["--PORT", "80", "--HOST", "box", "-xz", "--mystery", "--", "--literal"])
    assert ok.exit_code == 0
    assert ok.output.strip() == "box:80:['-xz', '--mystery', '--literal']"

    with pytest.raises(click.MultiUsageError) as exc:
        cmd.main(["--PORT", "bad", "--mystery", "--", "--literal"], standalone_mode=False)
    assert [type(e) for e in exc.value.errors] == [click.BadParameter, click.MissingParameter]

    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    def strict(port):
        pass

    with pytest.raises(click.MultiUsageError) as exc2:
        strict.main(["--port", "bad", "--", "--not-an-option"], standalone_mode=False)
    errs2 = exc2.value.errors
    assert len(errs2) == 2
    assert isinstance(errs2[0], click.BadParameter)
    assert type(errs2[1]) is click.UsageError
    assert "Got unexpected extra argument (--not-an-option)" in errs2[1].format_message()

# ---------------------------------------------------------------------------
# R5: Parameter error recovery, callback safety, and feature-switch preservation
# ---------------------------------------------------------------------------


def test_r5_type_failure_skips_callback_and_callback_errors_collect():
    cb_log = []

    def port_cb(ctx, param, value):
        cb_log.append(("port", value))
        if value is not None and value < 1024:
            ctx.fail("port must be >= 1024")
        return value

    def mode_cb(ctx, param, value):
        cb_log.append(("mode", value))
        if value == "bad":
            raise click.BadParameter("disallowed mode", ctx=ctx, param=param)
        if value == "crash":
            raise RuntimeError("unexpected callback bug")
        if value == "abort":
            raise click.Abort()
        return value

    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int, callback=port_cb)
    @click.option("--mode", callback=mode_cb)
    def cmd(port, mode):
        pass

    cb_log.clear()
    with pytest.raises(click.MultiUsageError) as exc1:
        cmd.main(["--port", "abc", "--mode", "bad"], standalone_mode=False)
    assert cb_log == [("mode", "bad")]
    assert len(exc1.value.errors) == 2

    cb_log.clear()
    with pytest.raises(click.MultiUsageError) as exc2:
        cmd.main(["--port", "80", "--mode", "bad"], standalone_mode=False)
    assert cb_log == [("port", 80), ("mode", "bad")]
    assert len(exc2.value.errors) == 2
    assert "port must be >= 1024" in exc2.value.errors[0].format_message()
    assert "disallowed mode" in exc2.value.errors[1].format_message()

    with pytest.raises(RuntimeError, match="unexpected callback bug"):
        cmd.main(["--port", "abc", "--mode", "crash"], standalone_mode=False)

    with pytest.raises(click.Abort):
        cmd.main(["--port", "abc", "--mode", "abort"], standalone_mode=False)


def test_r5_feature_switch_preserves_winner_and_arbitration(monkeypatch):
    snapshot = {}

    def inspect_slot(ctx, param, value):
        snapshot["val"] = ctx.params.get("target")
        snapshot["src"] = ctx.get_parameter_source("target")
        return value

    @click.command(context_settings={"collect_errors": True})
    @click.option("--good", "target", flag_value=10, default=True)
    @click.option("--bad-env", "target", envvar="CLICK_COLLECT_BAD_NUM", type=int)
    @click.option("--probe", type=int, default=1, callback=inspect_slot)
    def feat_env(target, probe):
        pass

    monkeypatch.setenv("CLICK_COLLECT_BAD_NUM", "not-an-int")
    with pytest.raises(click.MultiUsageError) as exc1:
        feat_env.main(["--unknown"], standalone_mode=False)
    assert snapshot["val"] == 10
    assert snapshot["src"] == ParameterSource.DEFAULT
    assert len(exc1.value.errors) == 2

    snapshot2 = {}

    def fail_cb(ctx, param, value):
        raise click.BadParameter("sibling failed", ctx=ctx, param=param)

    def inspect_slot2(ctx, param, value):
        snapshot2["val"] = ctx.params.get("mode")
        snapshot2["src"] = ctx.get_parameter_source("mode")
        return value

    @click.command(context_settings={"collect_errors": True})
    @click.option("--fast", "mode", flag_value="fast")
    @click.option("--slow", "mode", flag_value="slow", callback=fail_cb)
    @click.option("--probe", type=int, default=1, callback=inspect_slot2)
    def feat_cli(mode, probe):
        pass

    with pytest.raises(click.MultiUsageError) as exc2:
        feat_cli.main(["--fast", "--unknown"], standalone_mode=False)
    assert snapshot2["val"] == "fast"
    assert snapshot2["src"] == ParameterSource.COMMANDLINE
    assert len(exc2.value.errors) == 2

    snapshot3 = {}

    def inspect_slot3(ctx, param, value):
        snapshot3["val"] = ctx.params.get("choice")
        snapshot3["src"] = ctx.get_parameter_source("choice")
        return value

    @click.command(context_settings={"collect_errors": True})
    @click.option("--bad-first", "choice", envvar="CLICK_COLLECT_BAD_NUM", type=int)
    @click.option("--fallback", "choice", flag_value=42, default=True)
    @click.option("--probe", type=int, default=1, callback=inspect_slot3)
    def feat_empty_first(choice, probe):
        pass

    with pytest.raises(click.MultiUsageError) as exc3:
        feat_empty_first.main(["--unknown"], standalone_mode=False)
    assert snapshot3["val"] == 42
    assert snapshot3["src"] == ParameterSource.DEFAULT
    assert len(exc3.value.errors) == 2

    # Case 4: Failing option on an empty slot with no fallback must not leave a stale source.
    snapshot4 = {}

    def inspect_slot4(ctx, param, value):
        snapshot4["src"] = ctx.get_parameter_source("solo")
        return value

    @click.command(context_settings={"collect_errors": True})
    @click.option("--bad-solo", "solo", envvar="CLICK_COLLECT_BAD_NUM", type=int)
    @click.option("--probe", type=int, default=1, callback=inspect_slot4)
    def feat_solo_fail(solo, probe):
        pass

    with pytest.raises(click.MultiUsageError) as exc4:
        feat_solo_fail.main(["--unknown"], standalone_mode=False)
    assert snapshot4["src"] is None
    assert len(exc4.value.errors) == 2


# ---------------------------------------------------------------------------
# R6: Per-occurrence multiple=True, multi-token nargs, and per-slot Tuple
# ---------------------------------------------------------------------------


def test_r6_multiple_and_nargs_collect_every_failing_token():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--num", type=int, multiple=True)
    @click.option("--triple", nargs=3, type=int)
    @click.argument("vals", nargs=-1, type=int)
    def cmd(num, triple, vals):
        pass

    with pytest.raises(click.MultiUsageError) as exc:
        cmd.main(
            [
                "--num", "a", "--num", "10", "--num", "b",
                "--triple", "t1", "5", "t3",
                "v1", "9", "v3",
            ],
            standalone_mode=False,
        )
    errs = exc.value.errors
    assert len(errs) == 6
    msgs = [e.format_message() for e in errs]
    assert "'--num'" in msgs[0] and "'a'" in msgs[0]
    assert "'--num'" in msgs[1] and "'b'" in msgs[1]
    assert "'--triple'" in msgs[2] and "'t1'" in msgs[2]
    assert "'--triple'" in msgs[3] and "'t3'" in msgs[3]
    assert "VALS" in msgs[4] and "'v1'" in msgs[4] and errs[4].param.name == "vals"
    assert "VALS" in msgs[5] and "'v3'" in msgs[5] and errs[5].param.name == "vals"
    for e in errs:
        assert isinstance(e, click.BadParameter)
        assert e.param is not None
        assert e.ctx is not None

    # Single failing token in multiple or nargs > 1 passes through as BadParameter.
    with pytest.raises(click.BadParameter) as exc_m1:
        cmd.main(["--num", "a", "--num", "10"], standalone_mode=False)
    assert type(exc_m1.value) is click.BadParameter

    with pytest.raises(click.BadParameter) as exc_n1:
        cmd.main(["--triple", "1", "bad", "3"], standalone_mode=False)
    assert type(exc_n1.value) is click.BadParameter


def test_r6_tuple_per_slot_collection_and_wrong_length():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--item", type=click.Tuple([int, click.Choice(["a", "b"]), float]))
    def cmd(item):
        pass

    with pytest.raises(click.MultiUsageError) as exc:
        cmd.main(["--item", "bad_int", "z", "bad_float"], standalone_mode=False)
    errs = exc.value.errors
    assert len(errs) == 3
    assert "'bad_int'" in errs[0].format_message()
    assert "'z'" in errs[1].format_message()
    assert "'bad_float'" in errs[2].format_message()
    for e in errs:
        assert isinstance(e, click.BadParameter)
        assert e.param is not None and e.ctx is not None

    with pytest.raises(click.BadParameter) as exc_one:
        cmd.main(["--item", "7", "z", "1.5"], standalone_mode=False)
    assert type(exc_one.value) is click.BadParameter

    ctx = click.Context(cmd, collect_errors=True)
    tup = click.Tuple([int, click.Choice(["a", "b"]), float])
    with pytest.raises(click.BadParameter) as exc_len:
        tup.convert(("1",), None, ctx)
    assert type(exc_len.value) is click.BadParameter
    assert "3 values" in exc_len.value.format_message()

    ctx_off = click.Context(cmd, collect_errors=False)
    with pytest.raises(click.BadParameter) as exc_off:
        tup.convert(("bad_int", "z", "bad_float"), None, ctx_off)
    assert type(exc_off.value) is click.BadParameter


def test_r6_multiple_tuple_occurrence_then_slot_order():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--pair", type=(int, click.Choice(["a", "b"])), multiple=True)
    @click.option("--token", prompt="Token", required=True)
    def cmd(pair, token):
        pass

    with pytest.raises(click.BadParameter) as exc_single:
        cmd.main(["--pair", "bad", "a", "--token", "secret"], standalone_mode=False)
    assert type(exc_single.value) is click.BadParameter

    with pytest.raises(click.MultiUsageError) as exc_multi:
        cmd.main(
            ["--pair", "bad1", "z1", "--pair", "5", "z2", "--token", "secret"],
            standalone_mode=False,
        )
    msgs = [e.format_message() for e in exc_multi.value.errors]
    assert len(msgs) == 3
    assert "'bad1'" in msgs[0]
    assert "'z1'" in msgs[1]
    assert "'z2'" in msgs[2]


# ---------------------------------------------------------------------------
# R7: Extra arguments and prompt suppression
# ---------------------------------------------------------------------------


def test_r7_extra_arguments_singular_plural_and_allow_extra():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    def cmd(port):
        pass

    with pytest.raises(click.MultiUsageError) as exc1:
        cmd.main(["--port", "bad", "one"], standalone_mode=False)
    assert len(exc1.value.errors) == 2
    assert exc1.value.errors[1].format_message() == "Got unexpected extra argument (one)"

    with pytest.raises(click.MultiUsageError) as exc2:
        cmd.main(["--port", "bad", "one", "two"], standalone_mode=False)
    assert len(exc2.value.errors) == 2
    assert exc2.value.errors[1].format_message() == "Got unexpected extra arguments (one two)"

    @click.command(context_settings={"collect_errors": True, "allow_extra_args": True})
    @click.option("--a", type=int)
    @click.option("--b", type=int)
    def allow_cmd(a, b):
        pass

    with pytest.raises(click.MultiUsageError) as exc3:
        allow_cmd.main(["--a", "bad1", "--b", "bad2", "extra1", "extra2"], standalone_mode=False)
    assert len(exc3.value.errors) == 2
    assert not any("extra argument" in e.format_message() for e in exc3.value.errors)


def test_r7_prompt_suppression_after_error_and_normal_prompt_without_errors():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    @click.option("--req-tok", prompt="ReqToken", required=True)
    @click.option("--opt-tok", prompt="OptToken", required=False)
    def cmd(port, req_tok, opt_tok):
        click.echo(f"{port}|{req_tok}|{opt_tok}")

    runner = CliRunner()

    res_ok = runner.invoke(cmd, ["--port", "443"], input="sec1\nopt2\n")
    assert res_ok.exit_code == 0
    assert "443|sec1|opt2" in res_ok.output

    res_param_err = runner.invoke(cmd, ["--port", "bad"], input="")
    assert res_param_err.exit_code == 2
    assert "ReqToken" not in res_param_err.output
    assert "OptToken" not in res_param_err.output
    assert "Error: Multiple usage errors (2):" in res_param_err.output
    assert "  - Missing option '--req-tok'." in res_param_err.output
    assert "--opt-tok" not in res_param_err.output

    res_parser_err = runner.invoke(cmd, ["--unknown"], input="")
    assert res_parser_err.exit_code == 2
    assert "ReqToken" not in res_parser_err.output
    assert "OptToken" not in res_parser_err.output
    assert "Error: Multiple usage errors (2):" in res_parser_err.output
    assert "  - No such option '--unknown'." in res_parser_err.output
    assert "  - Missing option '--req-tok'." in res_parser_err.output

    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    @click.option("--secret", prompt="Secret", prompt_required=False)
    def cmd_opt_prompt(port, secret):
        pass

    res_flag_prompt = runner.invoke(cmd_opt_prompt, ["--unknown", "--port", "bad", "--secret"], input="")
    assert res_flag_prompt.exit_code == 2
    assert "Secret" not in res_flag_prompt.output


# ---------------------------------------------------------------------------
# R8: resilient_parsing=True and standalone_mode
# ---------------------------------------------------------------------------


def test_r8_resilient_parsing_and_shell_complete():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int, required=True)
    @click.option("--host", required=True)
    @click.option("--pair", type=(int, click.Choice(["alpha", "beta"])))
    def cmd(port, host, pair):
        pass

    ctx = cmd.make_context(
        "cmd",
        ["--unknown", "--port", "bad", "--pair", "x", "y", "extra"],
        resilient_parsing=True,
    )
    assert ctx.collect_errors is True
    assert ctx.resilient_parsing is True
    assert ctx.params["port"] is None

    sc = ShellComplete(cmd, {"collect_errors": True}, "cmd", "_CMD_COMPLETE")
    completions = sc.get_completions(["--unknown", "--port", "bad"], "--h")
    assert any(item.value == "--host" for item in completions)


def test_r8_standalone_mode_false_and_true():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    @click.option("--host", required=True)
    @click.option("-v", is_flag=True)
    def serve(port, host, v):
        click.echo(f"{host}:{port}")

    with pytest.raises(click.MultiUsageError) as exc:
        serve.main(["-xvy", "--port", "abc", "extra"], standalone_mode=False)
    assert len(exc.value.errors) == 5

    runner = CliRunner()
    res = runner.invoke(serve, ["-xvy", "--port", "abc", "extra"])
    assert res.exit_code == 2
    assert res.output.count("Usage:") == 1
    assert "Error: Multiple usage errors (5):" in res.output
    assert "  - No such option '-x'." in res.output
    assert "  - No such option '-y'." in res.output
    assert "  - Invalid value for '--port': 'abc' is not a valid integer." in res.output
    assert "  - Missing option '--host'." in res.output
    assert "  - Got unexpected extra argument (extra)" in res.output


# ---------------------------------------------------------------------------
# R9: MultiUsageError validation and formatting
# ---------------------------------------------------------------------------


def test_r9_multi_usage_error_validation_and_attributes():
    assert click.MultiUsageError is click.exceptions.MultiUsageError
    assert issubclass(click.MultiUsageError, click.UsageError)
    assert click.MultiUsageError.exit_code == 2

    with pytest.raises(ValueError, match=r"^MultiUsageError requires at least one error\.$"):
        click.MultiUsageError([])

    with pytest.raises(ValueError, match=r"^MultiUsageError requires at least one error\.$"):
        click.MultiUsageError(())

    with pytest.raises(TypeError):
        click.MultiUsageError([click.UsageError("ok"), ValueError("nope")])  # type: ignore[list-item]

    with pytest.raises(TypeError):
        click.MultiUsageError([click.ClickException("not a usage error")])  # type: ignore[list-item]

    @click.command("app")
    def app():
        pass

    ctx1 = click.Context(app, info_name="app")
    ctx2 = click.Context(app, info_name="other")
    e1 = click.UsageError("first", ctx=ctx1)
    e2 = click.UsageError("second")

    source_list = [e1, e2]
    err_default_ctx = click.MultiUsageError(source_list)
    source_list.append(click.UsageError("mutated"))
    assert err_default_ctx.errors == (e1, e2)
    assert isinstance(err_default_ctx.errors, tuple)
    assert err_default_ctx.ctx is ctx1

    err_explicit_ctx = click.MultiUsageError([e1, e2], ctx=ctx2)
    assert err_explicit_ctx.ctx is ctx2

    err_no_ctx = click.MultiUsageError([e2])
    assert err_no_ctx.ctx is None


def test_r9_multi_usage_error_format_message_and_show():
    @click.command("demo")
    def demo():
        pass

    ctx = click.Context(demo, info_name="demo", collect_errors=True)
    e1 = click.UsageError("alpha problem", ctx=ctx)
    e2 = click.UsageError("beta problem", ctx=ctx)

    err_with_ctx = click.MultiUsageError([e1, e2], ctx=ctx)
    expected_msg = (
        "Multiple usage errors (2):\n"
        "  - alpha problem\n"
        "  - beta problem"
    )
    assert err_with_ctx.format_message() == expected_msg

    buf = io.StringIO()
    err_with_ctx.show(file=buf)
    out = buf.getvalue()
    assert out.count("Usage: demo") == 1
    assert out.count("Try 'demo --help' for help.") == 1
    assert f"Error: {expected_msg}\n" in out

    err_no_ctx = click.MultiUsageError([click.UsageError("only one"), click.UsageError("only two")])
    buf_no_ctx = io.StringIO()
    err_no_ctx.show(file=buf_no_ctx)
    assert buf_no_ctx.getvalue() == (
        "Error: Multiple usage errors (2):\n"
        "  - only one\n"
        "  - only two\n"
    )


# ---------------------------------------------------------------------------
# R10: Deterministic three-phase ordering
# ---------------------------------------------------------------------------


def test_r10_three_phase_ordering_parser_param_extra():
    def eager_err(ctx, param, value):
        if value:
            raise click.BadParameter("eager failure", ctx=ctx, param=param)

    @click.command(context_settings={"collect_errors": True})
    @click.option("--first", type=int)
    @click.option("--second", required=True)
    @click.option("--third", type=(int, click.Choice(["ok"])), multiple=True)
    @click.option("--eager", is_flag=True, is_eager=True, callback=eager_err)
    def cmd(first, second, third, eager):
        pass

    with pytest.raises(click.MultiUsageError) as exc:
        cmd.main(
            [
                "--third", "t1", "bad_c",
                "--first", "f1",
                "extra_pos",
                "--bogus-a",
                "-xy",
                "--eager",
            ],
            standalone_mode=False,
        )
    msgs = [e.format_message() for e in exc.value.errors]
    assert len(msgs) == 9, msgs
    assert "--bogus-a" in msgs[0]
    assert "'-x'" in msgs[1]
    assert "'-y'" in msgs[2]
    assert "eager failure" in msgs[3]
    assert "'t1'" in msgs[4]
    assert "'bad_c'" in msgs[5]
    assert "'f1'" in msgs[6]
    assert "Missing option '--second'." in msgs[7]
    assert msgs[8] == "Got unexpected extra argument (extra_pos)"


def test_r10_invocation_order_and_uninvoked_declaration_order():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--alpha", type=int)
    @click.option("--beta", required=True)
    @click.option("--gamma", type=int)
    @click.option("--delta", required=True)
    def cmd(alpha, beta, gamma, delta):
        pass

    with pytest.raises(click.MultiUsageError) as exc:
        cmd.main(["--gamma", "g_bad", "--alpha", "a_bad", "extra1", "extra2"], standalone_mode=False)
    msgs = [e.format_message() for e in exc.value.errors]
    assert len(msgs) == 5
    assert "'--gamma'" in msgs[0]
    assert "'--alpha'" in msgs[1]
    assert "Missing option '--beta'." in msgs[2]
    assert "Missing option '--delta'." in msgs[3]
    assert msgs[4] == "Got unexpected extra arguments (extra1 extra2)"


# ---------------------------------------------------------------------------
# Additional coverage for edge cases, context reuse, custom types, and prompts
# ---------------------------------------------------------------------------


def test_r1_collect_errors_false_preserves_extra_args_and_deprecated():
    @click.command(context_settings={"collect_errors": False})
    @click.option("--port", type=int)
    def strict_cmd(port):
        pass

    with pytest.raises(click.UsageError) as exc_extra:
        strict_cmd.main(["unexpected"], standalone_mode=False)
    assert type(exc_extra.value) is click.UsageError
    assert exc_extra.value.format_message() == "Got unexpected extra argument (unexpected)"

    # Existing Click deprecated option behavior is preserved under collect_errors=True.
    @click.command(context_settings={"collect_errors": True})
    @click.option("--old", deprecated=True, default="d")
    def dep_cmd(old):
        click.echo(f"old={old}")

    runner = CliRunner()
    res_def = runner.invoke(dep_cmd, [], color=True)
    assert res_def.exit_code == 0
    assert res_def.stdout == "old=d\n"
    assert res_def.stderr == ""

    res_map = runner.invoke(dep_cmd, [], default_map={"old": "m"}, color=True)
    assert res_map.exit_code == 0
    assert res_map.stdout == "old=m\n"
    assert res_map.stderr == ""

    res_cli = runner.invoke(dep_cmd, ["--old", "x"], color=True)
    assert res_cli.exit_code == 0
    assert res_cli.stdout == "old=x\n"
    assert res_cli.stderr == "\x1b[31mDeprecationWarning: The option 'old' is deprecated.\x1b[0m\n"


def test_r2_reused_context_parse_args_resets_collected_state():
    @click.command()
    @click.option("--port", type=int, required=True)
    @click.option("--host", required=True)
    def cmd(port, host):
        pass

    ctx = click.Context(cmd, info_name="cmd", collect_errors=True)

    # First parse fails --port in parser and --host as missing.
    with pytest.raises(click.MultiUsageError) as exc1:
        cmd.parse_args(ctx, ["--port"])
    assert [type(e) for e in exc1.value.errors] == [click.BadOptionUsage, click.MissingParameter]

    # Second parse on the same ctx must reset prior errors and parser-failed param state,
    # so omitting --port now reports MissingParameter instead of being suppressed.
    with pytest.raises(click.MissingParameter) as exc2:
        cmd.parse_args(ctx, ["--host", "localhost"])
    assert type(exc2.value) is click.MissingParameter
    assert exc2.value.param is not None and exc2.value.param.name == "port"

    # Third parse with valid arguments must succeed cleanly.
    rest = cmd.parse_args(ctx, ["--port", "8080", "--host", "localhost"])
    assert rest == []
    assert ctx.params["port"] == 8080
    assert ctx.params["host"] == "localhost"


def test_r6_custom_param_type_binds_ctx_and_param_and_direct_single_error():
    @click.command("other")
    def other_cmd():
        pass

    other_ctx = click.Context(other_cmd, info_name="other")
    other_param = click.Option(["--other"])

    class UnboundBadType(click.ParamType):
        name = "unbound"

        def convert(self, value, param, ctx):
            if value == "ok":
                return "ok"
            if value == "pre":
                raise click.BadParameter("prebound error", ctx=other_ctx, param=other_param)
            raise click.BadParameter(f"unbound:{value}")

    @click.command(context_settings={"collect_errors": True})
    @click.option("--vals", type=UnboundBadType(), multiple=True)
    @click.option("--pair", type=click.Tuple([UnboundBadType(), UnboundBadType()]))
    def cmd(vals, pair):
        pass

    vals_opt = cmd.params[0]
    pair_opt = cmd.params[1]
    ctx = click.Context(cmd, info_name="cmd", collect_errors=True)

    # Multiple option: unbound error gets bound to ctx and param; prebound error keeps its own.
    with pytest.raises(click.MultiUsageError) as exc_m:
        vals_opt.type_cast_value(ctx, ("bad1", "pre"))
    e_unbound, e_prebound = exc_m.value.errors
    assert isinstance(e_unbound, click.BadParameter)
    assert e_unbound.ctx is ctx
    assert e_unbound.param is vals_opt
    assert "'--vals'" in e_unbound.format_message()
    assert isinstance(e_prebound, click.BadParameter)
    assert e_prebound.ctx is other_ctx
    assert e_prebound.param is other_param

    # Single failing element in direct type_cast_value raises BadParameter, not MultiUsageError.
    with pytest.raises(click.BadParameter) as exc_m_one:
        vals_opt.type_cast_value(ctx, ("bad1", "ok"))
    assert type(exc_m_one.value) is click.BadParameter
    assert exc_m_one.value.ctx is ctx
    assert exc_m_one.value.param is vals_opt

    # Tuple direct convert: unbound slot gets ctx/param; prebound slot keeps its own; single raises BadParameter.
    with pytest.raises(click.MultiUsageError) as exc_t:
        pair_opt.type.convert(("bad1", "pre"), pair_opt, ctx)
    t_unbound, t_prebound = exc_t.value.errors
    assert t_unbound.ctx is ctx
    assert t_unbound.param is pair_opt
    assert t_prebound.ctx is other_ctx
    assert t_prebound.param is other_param

    with pytest.raises(click.BadParameter) as exc_t_one:
        pair_opt.type.convert(("bad1", "ok"), pair_opt, ctx)
    assert type(exc_t_one.value) is click.BadParameter
    assert exc_t_one.value.ctx is ctx
    assert exc_t_one.value.param is pair_opt


def test_r7_flag_value_prompt_required_false_normal_and_resilient():
    @click.command(context_settings={"collect_errors": True})
    @click.option("--port", type=int)
    @click.option("--secret", prompt="Secret", prompt_required=False)
    @click.option("--mode", is_flag=False, flag_value="auto")
    def cmd(port, secret, mode):
        click.echo(f"{port}|{secret}|{mode}")

    runner = CliRunner()

    # With zero prior errors, bare --secret (prompt_required=False) prompts normally.
    res_prompt = runner.invoke(cmd, ["--port", "80", "--secret"], input="s3cr3t\n")
    assert res_prompt.exit_code == 0
    assert "Secret:" in res_prompt.output
    assert "80|s3cr3t|None" in res_prompt.output

    # Non-prompt flag_value option invoked bare resolves to its flag_value without prompting.
    res_flag = runner.invoke(cmd, ["--mode"], input="")
    assert res_flag.exit_code == 0
    assert res_flag.output.strip() == "None|None|auto"

    # Under resilient_parsing=True, bare --secret does not prompt.
    ctx = cmd.make_context("cmd", ["--secret"], resilient_parsing=True)
    assert ctx.params["secret"] is None
