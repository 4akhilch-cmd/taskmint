import _taskmint_obs as _tm
import os
import pytest
import click
from click.testing import CliRunner

def test_r1_isolation_accepts_env_reset_kwarg(monkeypatch):
    monkeypatch.setenv('HOST_R1_ISO', 'x')
    runner = CliRunner()
    with runner.isolation(env_reset=False):
        _tm.obs(0, (os.environ,))
    with runner.isolation(env_reset=True):
        _tm.obs(1, (os.environ,))

def test_r2_isolation_default_keeps_host_env(monkeypatch):
    monkeypatch.setenv('HOST_R2_ISO', 'kept')
    runner = CliRunner(env={'R2_SET': 's'})
    with runner.isolation(env_reset=False):
        _tm.obs(2, (os.environ,))
    with runner.isolation():
        _tm.obs(3, (os.environ,))
        _tm.obs(4, (os.environ,))

def test_r3_isolation_reset_true_environ_is_exactly_runner_and_env(monkeypatch):
    monkeypatch.setenv('HOST_R3_A', '1')
    runner = CliRunner(env={'BASE': 'b', 'GONE': None})
    with runner.isolation(env={'EXTRA': 'e', 'BASE': 'b2'}, env_reset=True):
        _tm.obs(5, (dict(os.environ),))

def test_r3_isolation_reset_true_restores_environ_after_block(monkeypatch):
    monkeypatch.setenv('HOST_R3_B', 'keep')
    before = dict(os.environ)
    runner = CliRunner()
    with runner.isolation(env={'TMP_R3': 't'}, env_reset=True):
        os.environ['ADDED_INSIDE'] = 'z'
    assert dict(os.environ) == before

def test_r5_invoke_reset_true_environ_has_no_host_keys(monkeypatch):
    monkeypatch.setenv('HOST_R5_ANY', 'h')
    runner = CliRunner(env={'ONLY': '1'})

    @click.command()
    def cli():
        click.echo(','.join(sorted(os.environ)))
    res = runner.invoke(cli, env_reset=True)
    _tm.obs(6, (res.exit_code,))
    _tm.obs(7, (res.output,))

def test_r1_invoke_accepts_env_reset_kwarg(monkeypatch):
    monkeypatch.setenv('TEST_R1_HOST', 'present')

    @click.command()
    def cli():
        click.echo(f"TEST_R1_HOST={os.environ.get('TEST_R1_HOST', 'unset')}")
    runner = CliRunner()
    result_false = runner.invoke(cli, env_reset=False)
    _tm.obs(8, (result_false.exit_code,))
    _tm.obs(9, (result_false.output,))
    result_true = runner.invoke(cli, env_reset=True)
    _tm.obs(10, (result_true.exit_code,))
    _tm.obs(11, (result_true.output,))

def test_r2_invoke_default_false_inherits_host_env(monkeypatch):
    monkeypatch.setenv('TEST_R2_INVOKE_VAR', 'inherited_val')

    @click.command()
    def cli():
        click.echo(os.environ.get('TEST_R2_INVOKE_VAR', 'unset'))
    runner = CliRunner()
    res_default = runner.invoke(cli)
    _tm.obs(12, (res_default.exit_code,))
    _tm.obs(13, (res_default.output,))
    res_explicit = runner.invoke(cli, env_reset=False)
    _tm.obs(14, (res_explicit.exit_code,))
    _tm.obs(15, (res_explicit.output,))

def test_r4_invoke_reset_true_applies_runner_and_explicit_env(monkeypatch):
    monkeypatch.setenv('HOST_SECRET_R4', 'should_not_see')
    runner = CliRunner(env={'RUNNER_SETTING': 'runner_ok'})

    @click.command()
    def cli():
        click.echo(f"RUNNER={os.environ.get('RUNNER_SETTING', 'unset')}")
        click.echo(f"INVOKE={os.environ.get('INVOKE_SETTING', 'unset')}")
        click.echo(f"HOST={os.environ.get('HOST_SECRET_R4', 'unset')}")
    result = runner.invoke(cli, env={'INVOKE_SETTING': 'invoke_ok'}, env_reset=True)
    _tm.obs(16, (result.exit_code,))
    _tm.obs(17, (result.output,))

def test_r4_invoke_reset_true_env_param_overrides_runner_env(monkeypatch):
    monkeypatch.setenv('HOST_VAR_INVOKE', 'host_val')
    runner = CliRunner(env={'VAR_A': 'base_a', 'VAR_B': 'base_b'})

    @click.command()
    def cli():
        click.echo(f"VAR_A={os.environ.get('VAR_A')}")
        click.echo(f"VAR_B={os.environ.get('VAR_B')}")
        click.echo(f"HOST={os.environ.get('HOST_VAR_INVOKE', 'unset')}")
    res = runner.invoke(cli, env={'VAR_A': 'custom_a'}, env_reset=True)
    _tm.obs(18, (res.exit_code,))
    _tm.obs(19, (res.output,))

def test_r5_invoke_reset_true_host_env_unavailable_during_execution(monkeypatch):
    monkeypatch.setenv('SECRET_API_KEY', 'super_secret_123')

    @click.command()
    def cli():
        key = os.environ.get('SECRET_API_KEY')
        click.echo(f"KEY={('found' if key else 'not_found')}")
    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    _tm.obs(20, (result.exit_code,))
    _tm.obs(21, (result.output,))

def test_r6_invoke_reset_true_restores_host_environ_after_completion(monkeypatch):
    monkeypatch.setenv('PRESERVED_HOST_VAR', 'original_state')

    @click.command()
    def cli():
        _tm.obs(22, (os.environ,))
        click.echo('inside_cli')
    runner = CliRunner()
    result = runner.invoke(cli, env={'TEMP_CLI_VAR': 'temp_val'}, env_reset=True)
    _tm.obs(23, (result.exit_code,))
    _tm.obs(24, (result.output,))
    _tm.obs(25, (os.environ,))
    _tm.obs(26, (os.environ,))

def test_r6_invoke_reset_true_restores_host_environ_on_command_exception(monkeypatch):
    monkeypatch.setenv('CRASH_TEST_VAR', 'must_be_restored')

    @click.command()
    def cli():
        _tm.obs(27, (os.environ,))
        raise RuntimeError('simulated failure')
    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    assert isinstance(result.exception, RuntimeError)
    _tm.obs(28, (str(result.exception),))
    _tm.obs(29, (os.environ,))

def test_r6_invoke_reset_true_restores_host_environ_when_cli_modifies_environ(monkeypatch):
    monkeypatch.setenv('HOST_EXISTING', 'original_value')

    @click.command()
    def cli():
        os.environ['HOST_EXISTING'] = 'modified_inside_cli'
        os.environ['NEWLY_ADDED'] = 'added_inside_cli'
    runner = CliRunner()
    res = runner.invoke(cli, env_reset=True)
    _tm.obs(30, (res.exit_code,))
    _tm.obs(31, (os.environ,))
    _tm.obs(32, (os.environ,))

def test_r6_invoke_reset_true_restores_host_environ_on_system_exit(monkeypatch):
    import sys
    monkeypatch.setenv('HOST_VAR', 'secret')
    before = dict(os.environ)

    @click.command()
    def cli():
        os.environ['LEAK'] = 'x'
        sys.exit(3)
    res = CliRunner().invoke(cli, env={'CUSTOM_VAR': 'v'}, env_reset=True)
    _tm.obs(33, (res.exit_code,))
    assert dict(os.environ) == before

def test_r5_invoke_reset_true_none_value_absent(monkeypatch):
    monkeypatch.setenv('HOST_VAR', 'secret')

    @click.command()
    def cli():
        click.echo(','.join(sorted((k for k in os.environ if k in ('A', 'B', 'HOST_VAR')))))
    res = CliRunner(env={'A': '1', 'B': '2'}).invoke(cli, env={'B': None}, env_reset=True)
    _tm.obs(34, (res.exit_code,))
    _tm.obs(35, (res.output,))

def test_r5_invoke_reset_true_visible_to_subprocess(monkeypatch):
    import subprocess
    import sys
    monkeypatch.setenv('SUBPROC_HOST', 'leak')
    monkeypatch.delenv('SUBPROC_SET', raising=False)
    probe = "import os; print(os.environ.get('SUBPROC_HOST', 'unset'), os.environ.get('SUBPROC_SET', 'unset'))"

    @click.command()
    def cli():
        proc = subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True, check=True)
        click.echo(proc.stdout.strip())
    res = CliRunner().invoke(cli, env={'SUBPROC_SET': 'yes'}, env_reset=True)
    _tm.obs(36, (res.exit_code,))
    _tm.obs(37, (res.output,))
    after = subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True, check=True)
    _tm.obs(38, (after.stdout.strip(),))

def test_r6_invoke_reset_true_restores_environ_on_uncaught_exception(monkeypatch):
    monkeypatch.setenv('HOST_UNCAUGHT_R6', 'original')
    before = dict(os.environ)

    @click.command()
    def cli():
        _tm.obs(39, (os.environ,))
        os.environ['LEAK_UNCAUGHT'] = 'dirty'
        raise RuntimeError('boom')
    runner = CliRunner()
    with pytest.raises(RuntimeError, match='boom'):
        runner.invoke(cli, env={'TEMP_UNCAUGHT': 'tmp'}, catch_exceptions=False, env_reset=True)
    assert dict(os.environ) == before
