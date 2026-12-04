import os
import pytest
import click
from click.testing import CliRunner


def test_r1_make_env_accepts_env_reset_kwarg():
    runner = CliRunner()
    env_false = runner.make_env(env_reset=False)
    assert isinstance(env_false, dict) or hasattr(env_false, "get")

    env_true = runner.make_env(env_reset=True)
    assert isinstance(env_true, dict) or hasattr(env_true, "get")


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


def test_r1_make_env_and_invoke_with_explicit_env_reset_true(monkeypatch):
    monkeypatch.setenv("HOST_R1_TEST", "should_be_hidden")
    runner = CliRunner()
    env = runner.make_env(env_reset=True)
    assert "HOST_R1_TEST" not in env

    @click.command()
    def cli():
        click.echo(f"HOST={os.environ.get('HOST_R1_TEST', 'unset')}")

    res = runner.invoke(cli, env_reset=True)
    assert res.exit_code == 0
    assert res.output == "HOST=unset\n"


def test_r2_make_env_default_false_inherits_host_env(monkeypatch):
    monkeypatch.setenv("TEST_R2_VAR", "host_value")
    runner = CliRunner()

    default_env = runner.make_env()
    assert "TEST_R2_VAR" not in default_env

    explicit_false_env = runner.make_env(env_reset=False)
    assert "TEST_R2_VAR" not in explicit_false_env


def test_r2_invoke_default_false_inherits_host_env(monkeypatch):
    monkeypatch.setenv("TEST_R2_INVOKE_VAR", "inherited_val")

    @click.command()
    def cli():
        click.echo(os.environ.get("TEST_R2_INVOKE_VAR", "unset"))

    runner = CliRunner()

    res_default = runner.invoke(cli)
    assert res_default.exit_code == 0
    assert res_default.output == "inherited_val\n"

    _ = runner.make_env(env_reset=False)
    res_explicit = runner.invoke(cli, env_reset=False)
    assert res_explicit.exit_code == 0
    assert res_explicit.output == "inherited_val\n"




def test_r3_make_env_reset_true_excludes_host_env(monkeypatch):
    monkeypatch.setenv("HOST_VAR_R3", "secret")
    runner = CliRunner()

    env = runner.make_env(env_reset=True)
    assert "HOST_VAR_R3" not in env


def test_r3_make_env_reset_true_clears_multiple_host_vars(monkeypatch):
    monkeypatch.setenv("HOST_ALPHA", "111")
    monkeypatch.setenv("HOST_BETA", "222")
    runner = CliRunner()

    env = runner.make_env(env_reset=True)
    assert "HOST_ALPHA" not in env
    assert "HOST_BETA" not in env


def test_r3_make_env_reset_true_returns_dict_without_host_vars(monkeypatch):
    monkeypatch.setenv("HOST_VAR_1", "val1")
    monkeypatch.setenv("HOST_VAR_2", "val2")
    runner = CliRunner()
    env_dict = runner.make_env(env_reset=True)
    assert "HOST_VAR_1" not in env_dict
    assert "HOST_VAR_2" not in env_dict


def test_r4_make_env_reset_true_preserves_runner_env(monkeypatch):
    monkeypatch.setenv("HOST_VAR_R4", "host_secret")
    runner = CliRunner(env={"RUNNER_ENV_VAR": "runner_secret"})

    env = runner.make_env(env_reset=True)
    assert env.get("RUNNER_ENV_VAR") == "runner_secret"
    assert "HOST_VAR_R4" not in env


def test_r4_make_env_reset_true_preserves_overrides(monkeypatch):
    monkeypatch.setenv("HOST_VAR_R4B", "host_secret")
    runner = CliRunner(env={"BASE_KEY": "base_val"})

    env = runner.make_env(
        overrides={"OVERRIDE_KEY": "override_val", "BASE_KEY": "new_base_val"},
        env_reset=True,
    )
    assert env.get("OVERRIDE_KEY") == "override_val"
    assert env.get("BASE_KEY") == "new_base_val"
    assert "HOST_VAR_R4B" not in env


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


def test_r4_make_env_reset_true_override_precedence_over_runner_env(monkeypatch):
    monkeypatch.setenv("HOST_PRECEDENCE", "host_val")
    runner = CliRunner(env={"SHARED_KEY": "runner_val", "RUNNER_ONLY": "runner_only"})
    env_dict = runner.make_env(
        overrides={"SHARED_KEY": "override_val", "OVERRIDE_ONLY": "override_only"},
        env_reset=True,
    )
    assert env_dict.get("SHARED_KEY") == "override_val"
    assert env_dict.get("RUNNER_ONLY") == "runner_only"
    assert env_dict.get("OVERRIDE_ONLY") == "override_only"
    assert "HOST_PRECEDENCE" not in env_dict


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


def test_r5_make_env_reset_true_preserves_default_testing_env(monkeypatch):
    monkeypatch.setenv("HOST_VAR_R5", "host_val")
    runner = CliRunner()

    env = runner.make_env(env_reset=True)
    assert env.get("PYTHONDONTWRITEBYTECODE") == "1"
    assert "HOST_VAR_R5" not in env


def test_r5_invoke_reset_true_preserves_default_testing_env(monkeypatch):
    monkeypatch.setenv("HOST_VAR_R5B", "host_val")

    @click.command()
    def cli():
        click.echo(f"PYTHONDONTWRITEBYTECODE={os.environ.get('PYTHONDONTWRITEBYTECODE', 'unset')}")
        click.echo(f"HOST_VAR={os.environ.get('HOST_VAR_R5B', 'unset')}")

    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    assert result.exit_code == 0
    assert result.output == "PYTHONDONTWRITEBYTECODE=1\nHOST_VAR=unset\n"


def test_r5_invoke_reset_true_allows_overriding_default_testing_env(monkeypatch):
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "host_value")

    @click.command()
    def cli():
        click.echo(f"PYTHONDONTWRITEBYTECODE={os.environ.get('PYTHONDONTWRITEBYTECODE')}")

    runner = CliRunner()
    res = runner.invoke(cli, env={"PYTHONDONTWRITEBYTECODE": "0"}, env_reset=True)
    assert res.exit_code == 0
    assert res.output == "PYTHONDONTWRITEBYTECODE=0\n"


def test_r6_invoke_reset_true_host_env_unavailable_during_execution(monkeypatch):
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


