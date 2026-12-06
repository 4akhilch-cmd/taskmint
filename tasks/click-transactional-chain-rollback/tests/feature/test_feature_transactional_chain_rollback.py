import os
import pytest
import click
from click.testing import CliRunner


# R1: Configuration
def test_r1_invalid_chain_error_policy_raises_value_error():
    for bad in (None, "invalid", "ABORT", 123, True):
        with pytest.raises(
            ValueError,
            match=f"^chain_error_policy must be 'abort' or 'continue', not {bad!r}\\.$",
        ):
            click.Group(chain_error_policy=bad)


def test_r1_continue_requires_chain_and_check_order():
    with pytest.raises(
        TypeError, match="^chain_error_policy='continue' requires chain=True\\.$"
    ):
        click.Group(chain=False, chain_error_policy="continue")

    opt_arg = click.Argument(["x"], required=False)
    # ValueError precedes TypeError and RuntimeError
    with pytest.raises(ValueError):
        click.Group(chain=False, chain_error_policy="bad", params=[opt_arg])
    # TypeError precedes RuntimeError
    with pytest.raises(TypeError):
        click.Group(chain=False, chain_error_policy="continue", params=[opt_arg])
    # Both valid -> existing chain optional-argument RuntimeError
    with pytest.raises(RuntimeError):
        click.Group(chain=True, chain_error_policy="continue", params=[opt_arg])


def test_r1_group_decorators_command_collection_and_info_dict():
    g = click.Group(chain=False, chain_error_policy="abort")
    assert g.chain_error_policy == "abort"

    @click.group(chain=True, chain_error_policy="continue")
    def g2():
        pass

    assert g2.chain_error_policy == "continue"
    with click.Context(g2) as ctx:
        info = g2.to_info_dict(ctx)
        assert info["chain_error_policy"] == "continue"

    @g.group(chain=True, chain_error_policy="abort")
    def g3():
        pass

    assert g3.chain_error_policy == "abort"
    with click.Context(g3) as ctx3:
        assert g3.to_info_dict(ctx3)["chain_error_policy"] == "abort"

    cc = click.CommandCollection(chain=True, chain_error_policy="continue")
    assert cc.chain_error_policy == "continue"


# R2: Rollback semantics
def test_r2_rollback_lifo_before_close_and_decorator_return():
    runner = CliRunner()

    @click.command()
    @click.option("--code", type=int, default=0)
    @click.pass_context
    def cli(ctx, code):
        ctx.call_on_close(lambda: click.echo("close"))

        @ctx.call_on_rollback
        def rb1():
            click.echo("rb1")

        f2 = ctx.call_on_rollback(lambda: click.echo("rb2"))
        assert callable(rb1) and callable(f2)
        ctx.exit(code)

    r1 = runner.invoke(cli, ["--code", "1"])
    assert r1.exit_code == 1
    assert r1.output == "rb2\nrb1\nclose\n"

    r0 = runner.invoke(cli, ["--code", "0"])
    assert r0.exit_code == 0
    assert r0.output == "close\n"


def test_r2_rollback_exception_still_runs_remaining_and_at_most_once():
    order = []
    cmd = click.Command("t")
    ctx = click.Context(cmd)
    ctx.call_on_close(lambda: order.append("close1"))
    ctx.call_on_close(lambda: order.append("close2"))
    ctx.call_on_rollback(lambda: order.append("rb1"))

    def bad_rb():
        order.append("rb2_bad")
        raise ValueError("rb boom")

    ctx.call_on_rollback(bad_rb)
    ctx.call_on_rollback(lambda: order.append("rb3"))

    with pytest.raises(ValueError, match="rb boom"):
        with ctx:
            raise RuntimeError("orig")

    assert order == ["rb3", "rb2_bad", "rb1", "close2", "close1"]

    # After teardown, no rollback or close callbacks remain
    order.clear()
    ctx.close()
    assert order == []


def test_r2_clean_teardown_and_exit_zero_discard_rollbacks():
    called = []
    cmd = click.Command("t")

    # Explicit close discards rollbacks
    ctx1 = click.Context(cmd)
    ctx1.call_on_rollback(lambda: called.append("rb1"))
    ctx1.close()
    assert called == []

    # Exit(0) discards rollbacks
    ctx2 = click.Context(cmd)
    ctx2.call_on_rollback(lambda: called.append("rb2"))
    with pytest.raises(click.exceptions.Exit):
        with ctx2:
            raise click.exceptions.Exit(0)
    assert called == []

    # KeyboardInterrupt triggers rollbacks
    ctx3 = click.Context(cmd)
    ctx3.call_on_rollback(lambda: called.append("rb3"))
    with pytest.raises(KeyboardInterrupt):
        with ctx3:
            raise KeyboardInterrupt()
    assert called == ["rb3"]


# R3: Nested contexts
def test_r3_nested_group_subcommand_teardown_order():
    order = []

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_close(lambda: order.append("g_close"))
        ctx.call_on_rollback(lambda: order.append("g_rb"))

    @cli.command()
    @click.pass_context
    def sub(ctx):
        ctx.call_on_close(lambda: order.append("sub_close"))
        ctx.call_on_rollback(lambda: order.append("sub_rb"))
        raise click.ClickException("sub failed")

    r = CliRunner().invoke(cli, ["sub"])
    assert r.exit_code == 1
    assert order == ["sub_rb", "sub_close", "g_rb", "g_close"]


def test_r3_context_invoke_and_resilient_parsing(tmp_path):
    order = []

    @click.command()
    @click.pass_context
    def inner(ctx):
        ctx.call_on_rollback(lambda: order.append("inner_rb"))
        raise ValueError("inner fail")

    @click.command()
    @click.pass_context
    def outer(ctx):
        ctx.call_on_rollback(lambda: order.append("outer_rb"))
        try:
            ctx.invoke(inner)
        except ValueError:
            order.append("caught")

    r = CliRunner().invoke(outer, [])
    assert r.exit_code == 0
    assert order == ["inner_rb", "caught"]

    # Resilient parsing and ShellComplete never run rollbacks or create atomic files
    from click.shell_completion import ShellComplete

    target = tmp_path / "out.txt"

    @click.command()
    @click.argument("out", type=click.File("w", atomic=True, lazy=False))
    def wr(out):
        out.write("data")

    comp = ShellComplete(wr, {}, "wr", "_WR_COMPLETE")
    comp.get_completions([str(target)], "")
    assert not target.exists()
    assert list(tmp_path.iterdir()) == []

    rb_called = []
    ctx = click.Context(wr, resilient_parsing=True)
    ctx.call_on_rollback(lambda: rb_called.append(True))
    with pytest.raises(RuntimeError):
        with ctx:
            raise RuntimeError("boom")
    assert rb_called == []


# R4: Atomic files
def test_r4_atomic_file_param_discard_and_lifo_order(tmp_path):
    target = tmp_path / "out.txt"
    target.write_text("old", encoding="utf-8")
    events = []

    @click.command()
    @click.argument("out", type=click.File("w", atomic=True))
    @click.pass_context
    def cmd(ctx, out):
        out.write("new")
        ctx.call_on_rollback(lambda: events.append(len(list(tmp_path.iterdir()))))
        raise click.ClickException("fail")

    r = CliRunner().invoke(cmd, [str(target)])
    assert r.exit_code == 1
    # Rollback registered after param conversion ran while temp file still existed
    assert events == [2]
    assert target.read_text(encoding="utf-8") == "old"
    assert [p.name for p in tmp_path.iterdir()] == ["out.txt"]


def test_r4_open_file_atomic_exception_and_never_written_lazy(tmp_path):
    for lazy in (False, True):
        target = tmp_path / f"f_{lazy}.txt"
        target.write_text("orig", encoding="utf-8")
        with pytest.raises(RuntimeError):
            with click.open_file(str(target), "w", atomic=True, lazy=lazy) as fh:
                fh.write("partial")
                raise RuntimeError("abort")
        assert target.read_text(encoding="utf-8") == "orig"

    # Explicit close still commits
    committed = tmp_path / "committed.txt"
    with click.open_file(str(committed), "w", atomic=True) as fh:
        fh.write("ok")
        fh.close()
    assert committed.read_text(encoding="utf-8") == "ok"

    # Never-written lazy atomic file is not created on discard
    never_dir = tmp_path / "never"
    never_dir.mkdir()
    never_file = never_dir / "absent.txt"

    @click.command()
    @click.argument("out", type=click.File("w", atomic=True, lazy=True))
    def cmd(out):
        raise click.ClickException("boom")

    r = CliRunner().invoke(cmd, [str(never_file)])
    assert r.exit_code == 1
    assert not never_file.exists()
    assert list(never_dir.iterdir()) == []


# R5: Chain success
def test_r5_chain_stages_stay_open_until_all_succeed_then_commit_in_order(tmp_path):
    f1 = tmp_path / "f1.txt"
    f2 = tmp_path / "f2.txt"
    f1.write_text("old1", encoding="utf-8")
    f2.write_text("old2", encoding="utf-8")
    events = []

    @click.group(chain=True)
    def cli():
        pass

    @cli.result_callback()
    def done(results):
        events.append(("rc", f1.read_text(), f2.read_text(), results))

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    @click.pass_context
    def s1(ctx, out):
        ctx.call_on_close(lambda: events.append("s1_close"))
        ctx.call_on_rollback(lambda: events.append("s1_rb"))
        out.write("new1")
        return 10

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    @click.pass_context
    def s2(ctx, out):
        # Stage 1 must not have committed yet
        events.append(("s2_sees_f1", f1.read_text()))
        ctx.call_on_close(lambda: events.append("s2_close"))
        ctx.call_on_rollback(lambda: events.append("s2_rb"))
        out.write("new2")
        return 20

    r = CliRunner().invoke(cli, ["s1", str(f1), "s2", str(f2)])
    assert r.exit_code == 0
    assert events == [
        ("s2_sees_f1", "old1"),
        "s1_close",
        "s2_close",
        ("rc", "new1", "new2", [10, 20]),
    ]


def test_r5_result_callback_error_keeps_committed_stages_and_rolls_back_group(tmp_path):
    f1 = tmp_path / "f1.txt"
    f1.write_text("old", encoding="utf-8")
    events = []

    @click.group(chain=True)
    @click.pass_context
    def cli(ctx):
        ctx.call_on_rollback(lambda: events.append("group_rb"))

    @cli.result_callback()
    def done(results):
        raise click.ClickException("rc failed")

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    def s1(out):
        out.write("committed")
        return 1

    r = CliRunner().invoke(cli, ["s1", str(f1)])
    assert r.exit_code == 1
    assert f1.read_text(encoding="utf-8") == "committed"
    assert events == ["group_rb"]


# R6: Abort policy
def test_r6_abort_rolls_back_all_stages_in_reverse_including_unexecuted(tmp_path):
    f1 = tmp_path / "f1.txt"
    f3 = tmp_path / "f3.txt"
    f1.write_text("old1", encoding="utf-8")
    events = []

    @click.group(chain=True)
    @click.pass_context
    def cli(ctx):
        ctx.call_on_rollback(lambda: events.append("g_rb"))

    @cli.result_callback()
    def done(results):
        events.append("rc_should_not_run")

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    @click.pass_context
    def s1(ctx, out):
        out.write("new1")
        ctx.call_on_close(lambda: events.append("s1_close"))
        ctx.call_on_rollback(lambda: events.append("s1_rb"))

    @cli.command()
    @click.pass_context
    def s2(ctx):
        ctx.call_on_close(lambda: events.append("s2_close"))
        ctx.call_on_rollback(lambda: events.append("s2_rb"))
        raise click.ClickException("disk full")

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True, lazy=False))
    def s3(out):
        events.append("s3_ran")

    r = CliRunner().invoke(cli, ["s1", str(f1), "s2", "s3", str(f3)])
    assert r.exit_code == 1
    assert r.output == "Error: disk full\n"
    assert f1.read_text(encoding="utf-8") == "old1"
    assert not f3.exists()
    assert [p.name for p in tmp_path.iterdir()] == ["f1.txt"]
    assert events == ["s2_rb", "s2_close", "s1_rb", "s1_close", "g_rb"]


def test_r6_parse_error_in_later_stage_rolls_back_earlier_built_stages(tmp_path):
    f1 = tmp_path / "f1.txt"
    ran = []

    @click.group(chain=True)
    def cli():
        pass

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True, lazy=False))
    def s1(out):
        ran.append("s1")

    r = CliRunner().invoke(cli, ["s1", str(f1), "nonexistent"])
    assert r.exit_code == 2
    assert ran == []
    assert list(tmp_path.iterdir()) == []


# R7: Exit(0)
def test_r7_exit_zero_commits_completed_and_skips_later_and_result_callback(tmp_path):
    f1 = tmp_path / "f1.txt"
    f1.write_text("old", encoding="utf-8")
    events = []

    @click.group(chain=True)
    @click.pass_context
    def cli(ctx):
        ctx.call_on_rollback(lambda: events.append("g_rb"))

    @cli.result_callback()
    def done(results):
        events.append("rc")

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    @click.pass_context
    def s1(ctx, out):
        out.write("new")
        ctx.call_on_rollback(lambda: events.append("s1_rb"))

    @cli.command()
    @click.pass_context
    def s2(ctx):
        ctx.call_on_rollback(lambda: events.append("s2_rb"))
        ctx.exit(0)

    @cli.command()
    def s3():
        events.append("s3")

    r = CliRunner().invoke(cli, ["s1", str(f1), "s2", "s3"])
    assert r.exit_code == 0
    assert f1.read_text(encoding="utf-8") == "new"
    assert events == []


def test_r7_exit_zero_in_continue_mode_with_prior_failure_raises_chain_error():
    @click.group(chain=True, chain_error_policy="continue")
    def cli():
        pass

    @cli.command()
    def ok():
        return "v"

    @cli.command()
    def bad():
        raise click.ClickException("boom")

    @cli.command()
    @click.pass_context
    def quit0(ctx):
        ctx.exit(0)

    r = CliRunner().invoke(cli, ["ok", "bad", "quit0", "ok"], standalone_mode=False)
    assert isinstance(r.exception, click.ChainError)
    assert r.exception.results == [(1, "ok", "v")]
    assert len(r.exception.failures) == 1
    assert r.exception.failures[0][:2] == (2, "bad")


# R8: Continue policy
def test_r8_continue_commits_successes_and_rolls_back_failed_stage_immediately(tmp_path):
    f1 = tmp_path / "f1.txt"
    f2 = tmp_path / "f2.txt"
    f3 = tmp_path / "f3.txt"
    f1.write_text("old1", encoding="utf-8")
    f2.write_text("old2", encoding="utf-8")
    f3.write_text("old3", encoding="utf-8")
    events = []

    @click.group(chain=True, chain_error_policy="continue")
    @click.pass_context
    def cli(ctx):
        ctx.call_on_rollback(lambda: events.append("g_rb"))

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    def s1(out):
        out.write("new1")
        return 1

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    @click.pass_context
    def s2(ctx, out):
        out.write("new2")
        ctx.call_on_rollback(lambda: events.append("s2_rb"))
        ctx.call_on_close(lambda: events.append("s2_close"))
        raise click.UsageError("bad s2")

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    def s3(out):
        events.append("s3_ran")
        out.write("new3")
        return 3

    r = CliRunner().invoke(
        cli, ["s1", str(f1), "s2", str(f2), "s3", str(f3)], standalone_mode=False
    )
    assert isinstance(r.exception, click.ChainError)
    assert f1.read_text(encoding="utf-8") == "new1"
    assert f2.read_text(encoding="utf-8") == "old2"
    assert f3.read_text(encoding="utf-8") == "new3"
    # s2 rolled back & closed BEFORE s3 ran; group rolled back on ChainError
    assert events == ["s2_rb", "s2_close", "s3_ran", "g_rb"]


def test_r8_non_click_exception_in_continue_mode_aborts_all(tmp_path):
    f1 = tmp_path / "f1.txt"
    f1.write_text("old1", encoding="utf-8")
    events = []

    @click.group(chain=True, chain_error_policy="continue")
    def cli():
        pass

    @cli.command()
    @click.argument("out", type=click.File("w", atomic=True))
    @click.pass_context
    def s1(ctx, out):
        out.write("new1")
        ctx.call_on_rollback(lambda: events.append("s1_rb"))

    @cli.command()
    def s2():
        raise click.ClickException("recoverable")

    @cli.command()
    def s3():
        raise RuntimeError("fatal")

    r = CliRunner().invoke(cli, ["s1", str(f1), "s2", "s3"], standalone_mode=False)
    assert isinstance(r.exception, RuntimeError)
    assert str(r.exception) == "fatal"
    assert f1.read_text(encoding="utf-8") == "old1"
    assert events == ["s1_rb"]


# R9 & R10: ChainError data and message
def test_r9_r10_chain_error_direct_construction_and_exit_codes():
    e1 = click.ChainError(
        [(2, "bad", click.UsageError("bad input")), (3, "ab", click.Abort())],
        [(1, "ok", 42)],
    )
    assert e1.exit_code == 2
    assert e1.results == [(1, "ok", 42)]
    expected = (
        "Chain failed in 2 command(s):\n"
        "  - bad (stage 2): bad input\n"
        "  - ab (stage 3): Aborted!"
    )
    assert e1.message == expected
    assert str(e1) == expected
    assert e1.format_message() == expected

    e2 = click.ChainError([(1, "stop", click.exceptions.Exit(7))], [])
    assert e2.exit_code == 7
    assert e2.format_message() == (
        "Chain failed in 1 command(s):\n"
        "  - stop (stage 1): Exited with code 7."
    )

    e3 = click.ChainError([(1, "ab", click.Abort())], [])
    assert e3.exit_code == 1


def test_r9_r10_token_normalize_func_stage_name():
    @click.group(
        chain=True,
        chain_error_policy="continue",
        context_settings={"token_normalize_func": str.lower},
    )
    def cli():
        pass

    @cli.command()
    def bad():
        raise click.ClickException("oops")

    r = CliRunner().invoke(cli, ["BAD"], standalone_mode=False)
    assert isinstance(r.exception, click.ChainError)
    assert r.exception.failures[0][:2] == (1, "bad")
    assert "  - bad (stage 1): oops" in r.exception.format_message()


# R11: Entry points
def test_r11_standalone_true_and_false_cli_runner():
    @click.group(chain=True, chain_error_policy="continue")
    def cli():
        pass

    @cli.result_callback()
    def done(results):
        click.echo("never printed")

    @cli.command()
    def ok():
        return 1

    @cli.command()
    def bad():
        raise click.UsageError("bad input")

    @cli.command()
    @click.pass_context
    def stop(ctx):
        ctx.exit(3)

    runner = CliRunner()
    r = runner.invoke(cli, ["ok", "bad", "stop", "ok"])
    assert r.exit_code == 2
    assert isinstance(r.exception, SystemExit)
    assert r.output == (
        "Error: Chain failed in 2 command(s):\n"
        "  - bad (stage 2): bad input\n"
        "  - stop (stage 3): Exited with code 3.\n"
    )

    r_ns = runner.invoke(cli, ["ok", "bad", "stop", "ok"], standalone_mode=False)
    assert isinstance(r_ns.exception, click.ChainError)
    assert r_ns.exception.results == [(1, "ok", 1), (4, "ok", 1)]

def test_r9_chain_error_preserves_order_and_exit_code_from_first_failure():
    e1 = click.ChainError(
        [(1, "a", click.Abort()), (2, "b", click.UsageError("u"))],
        [(3, "c", "ok")],
    )
    assert e1.exit_code == 1
    assert [f[0] for f in e1.failures] == [1, 2]
    assert e1.results == [(3, "c", "ok")]

    e2 = click.ChainError(
        [(2, "x", click.exceptions.Exit(5)), (4, "y", click.ClickException("c"))],
        [],
    )
    assert e2.exit_code == 5


def test_r10_chain_error_message_formatting_all_failure_types():
    err = click.ChainError(
        [
            (1, "u", click.UsageError("missing arg")),
            (2, "a", click.Abort()),
            (3, "e", click.exceptions.Exit(4)),
        ],
        [],
    )
    expected = (
        "Chain failed in 3 command(s):\n"
        "  - u (stage 1): missing arg\n"
        "  - a (stage 2): Aborted!\n"
        "  - e (stage 3): Exited with code 4."
    )
    assert err.format_message() == expected
    assert str(err) == expected
    assert err.message == expected
    assert not expected.endswith("\n")


def test_r11_main_direct_standalone_false_and_true(capsys):
    @click.group(chain=True, chain_error_policy="continue")
    def cli():
        pass

    @cli.command()
    def boom():
        raise click.ClickException("broken")

    with pytest.raises(click.ChainError) as exc_info:
        cli.main(["boom"], prog_name="cli", standalone_mode=False)
    assert exc_info.value.exit_code == 1

    with pytest.raises(SystemExit) as sysexit:
        cli.main(["boom"], prog_name="cli", standalone_mode=True)
    assert sysexit.value.code == 1
    captured = capsys.readouterr()
    assert captured.err == (
        "Error: Chain failed in 1 command(s):\n"
        "  - boom (stage 1): broken\n"
    )
