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
