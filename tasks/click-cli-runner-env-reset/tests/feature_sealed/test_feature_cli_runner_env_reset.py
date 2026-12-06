import _taskmint_obs as _tm
import os
import pytest
import click
from click.testing import CliRunner

def test_c001(monkeypatch):
    monkeypatch.setenv('HOST_R1_ISO', 'x')
    runner = CliRunner()
    with runner.isolation(env_reset=False):
        with _tm.raises(0):
            _tm.obs(1, (os.environ,))
    with runner.isolation(env_reset=True):
        with _tm.raises(2):
            _tm.obs(3, (os.environ,))
    _tm.obs(4, ())

def test_c002(monkeypatch):
    monkeypatch.setenv('HOST_R2_ISO', 'kept')
    runner = CliRunner(env={'R2_SET': 's'})
    with runner.isolation(env_reset=False):
        with _tm.raises(5):
            _tm.obs(6, (os.environ,))
    with runner.isolation():
        with _tm.raises(7):
            _tm.obs(8, (os.environ,))
    _tm.obs(9, ())

def test_c003(monkeypatch):
    monkeypatch.setenv('HOST_R3_A', '1')
    runner = CliRunner(env={'BASE': 'b', 'GONE': None})
    with runner.isolation(env={'EXTRA': 'e', 'BASE': 'b2'}, env_reset=True):
        with _tm.raises(10):
            _tm.obs(11, (dict(os.environ),))
    _tm.obs(12, ())

def test_c004(monkeypatch):
    monkeypatch.setenv('HOST_R3_B', 'keep')
    before = dict(os.environ)
    runner = CliRunner()
    with runner.isolation(env={'TMP_R3': 't'}, env_reset=True):
        os.environ['ADDED_INSIDE'] = 'z'
    assert dict(os.environ) == before
    _tm.obs(13, ())

def test_c005(monkeypatch):
    monkeypatch.setenv('HOST_R5_ANY', 'h')
    runner = CliRunner(env={'ONLY': '1'})

    @click.command()
    def cli():
        click.echo(','.join(sorted(os.environ)))
    res = runner.invoke(cli, env_reset=True)
    with _tm.raises(14):
        _tm.obs(15, (res.exit_code, res.output))
    _tm.obs(16, ())

def test_c006(monkeypatch):
    monkeypatch.setenv('TEST_R1_HOST', 'present')

    @click.command()
    def cli():
        click.echo(f"TEST_R1_HOST={os.environ.get('TEST_R1_HOST', 'unset')}")
    runner = CliRunner()
    result_false = runner.invoke(cli, env_reset=False)
    with _tm.raises(17):
        _tm.obs(18, (result_false.exit_code, result_false.output))
    result_true = runner.invoke(cli, env_reset=True)
    with _tm.raises(19):
        _tm.obs(20, (result_true.exit_code, result_true.output))
    _tm.obs(21, ())

def test_c007(monkeypatch):
    monkeypatch.setenv('TEST_R2_INVOKE_VAR', 'inherited_val')

    @click.command()
    def cli():
        click.echo(os.environ.get('TEST_R2_INVOKE_VAR', 'unset'))
    runner = CliRunner()
    res_default = runner.invoke(cli)
    with _tm.raises(22):
        _tm.obs(23, (res_default.exit_code, res_default.output))
    res_explicit = runner.invoke(cli, env_reset=False)
    with _tm.raises(24):
        _tm.obs(25, (res_explicit.exit_code, res_explicit.output))
    _tm.obs(26, ())

def test_c008(monkeypatch):
    monkeypatch.setenv('HOST_SECRET_R4', 'should_not_see')
    runner = CliRunner(env={'RUNNER_SETTING': 'runner_ok'})

    @click.command()
    def cli():
        click.echo(f"RUNNER={os.environ.get('RUNNER_SETTING', 'unset')}")
        click.echo(f"INVOKE={os.environ.get('INVOKE_SETTING', 'unset')}")
        click.echo(f"HOST={os.environ.get('HOST_SECRET_R4', 'unset')}")
    result = runner.invoke(cli, env={'INVOKE_SETTING': 'invoke_ok'}, env_reset=True)
    with _tm.raises(27):
        _tm.obs(28, (result.exit_code, result.output))
    _tm.obs(29, ())

def test_c009(monkeypatch):
    monkeypatch.setenv('HOST_VAR_INVOKE', 'host_val')
    runner = CliRunner(env={'VAR_A': 'base_a', 'VAR_B': 'base_b'})

    @click.command()
    def cli():
        click.echo(f"VAR_A={os.environ.get('VAR_A')}")
        click.echo(f"VAR_B={os.environ.get('VAR_B')}")
        click.echo(f"HOST={os.environ.get('HOST_VAR_INVOKE', 'unset')}")
    res = runner.invoke(cli, env={'VAR_A': 'custom_a'}, env_reset=True)
    with _tm.raises(30):
        _tm.obs(31, (res.exit_code, res.output))
    _tm.obs(32, ())

def test_c010(monkeypatch):
    monkeypatch.setenv('SECRET_API_KEY', 'super_secret_123')

    @click.command()
    def cli():
        key = os.environ.get('SECRET_API_KEY')
        click.echo(f"KEY={('found' if key else 'not_found')}")
    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    with _tm.raises(33):
        _tm.obs(34, (result.exit_code, result.output))
    _tm.obs(35, ())

def test_c011(monkeypatch):
    monkeypatch.setenv('PRESERVED_HOST_VAR', 'original_state')

    @click.command()
    def cli():
        _tm.obs(36, (os.environ,))
        click.echo('inside_cli')
    runner = CliRunner()
    result = runner.invoke(cli, env={'TEMP_CLI_VAR': 'temp_val'}, env_reset=True)
    with _tm.raises(37):
        _tm.obs(38, (os.environ, result.exit_code, result.output))
    _tm.obs(39, ())

def test_c012(monkeypatch):
    monkeypatch.setenv('CRASH_TEST_VAR', 'must_be_restored')

    @click.command()
    def cli():
        _tm.obs(40, (os.environ,))
        raise RuntimeError('simulated failure')
    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    assert isinstance(result.exception, RuntimeError)
    with _tm.raises(41):
        _tm.obs(42, (str(result.exception), os.environ))
    _tm.obs(43, ())

def test_c013(monkeypatch):
    monkeypatch.setenv('HOST_EXISTING', 'original_value')

    @click.command()
    def cli():
        os.environ['HOST_EXISTING'] = 'modified_inside_cli'
        os.environ['NEWLY_ADDED'] = 'added_inside_cli'
    runner = CliRunner()
    res = runner.invoke(cli, env_reset=True)
    with _tm.raises(44):
        _tm.obs(45, (os.environ, res.exit_code, res.output))
    _tm.obs(46, ())

def test_c014(monkeypatch):
    import sys
    monkeypatch.setenv('HOST_VAR', 'secret')
    before = dict(os.environ)

    @click.command()
    def cli():
        os.environ['LEAK'] = 'x'
        sys.exit(3)
    res = CliRunner().invoke(cli, env={'CUSTOM_VAR': 'v'}, env_reset=True)
    with _tm.raises(47):
        _tm.obs(48, (res.exit_code, res.output))
    assert dict(os.environ) == before
    _tm.obs(49, ())

def test_c015(monkeypatch):
    monkeypatch.setenv('HOST_VAR', 'secret')

    @click.command()
    def cli():
        click.echo(','.join(sorted((k for k in os.environ if k in ('A', 'B', 'HOST_VAR')))))
    res = CliRunner(env={'A': '1', 'B': '2'}).invoke(cli, env={'B': None}, env_reset=True)
    with _tm.raises(50):
        _tm.obs(51, (res.exit_code, res.output))
    _tm.obs(52, ())

def test_c016(monkeypatch):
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
    with _tm.raises(53):
        _tm.obs(54, (res.exit_code, res.output))
    after = subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True, check=True)
    with _tm.raises(55):
        _tm.obs(56, (after.stdout.strip(),))
    _tm.obs(57, ())

def test_c017(monkeypatch):
    monkeypatch.setenv('HOST_UNCAUGHT_R6', 'original')
    before = dict(os.environ)

    @click.command()
    def cli():
        _tm.obs(58, (os.environ,))
        os.environ['LEAK_UNCAUGHT'] = 'dirty'
        raise RuntimeError('boom')
    runner = CliRunner()
    with _tm.raises(59):
        _tm.obs(60, (runner.invoke(cli, env={'TEMP_UNCAUGHT': 'tmp'}, catch_exceptions=False, env_reset=True),))
    assert dict(os.environ) == before
    _tm.obs(61, ())
