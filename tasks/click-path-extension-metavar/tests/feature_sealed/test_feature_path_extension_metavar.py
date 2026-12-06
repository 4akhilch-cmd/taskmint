import _taskmint_obs as _tm
import pytest
import click
from click.testing import CliRunner

def make_cli(extensions, **path_kwargs):
    kwargs = dict(exists=True, file_okay=True, dir_okay=False)
    kwargs.update(path_kwargs)

    @click.command()
    @click.option('--cfg', type=click.Path(extensions=extensions, **kwargs))
    def cli(cfg):
        click.echo(cfg)
    return cli

def test_c001(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a.txt'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    _tm.obs(0, (result.exit_code, result.output, result.output.strip()))
    assert result.output.strip() == str(p)
    _tm.obs(1, ())

def test_c002(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    _tm.obs(2, (result.exit_code, result.output, result.output.strip()))
    assert result.output.strip() == str(p)
    _tm.obs(3, ())

def test_c003(runner):
    cli = make_cli(None)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(4, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(5, ())

def test_c004(runner, tmp_path):
    cli = make_cli(['.json', '.yaml'])
    for name in ('a.json', 'a.yaml'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        _tm.obs(6, (result.exit_code, result.output, result.output.strip()))
        assert result.output.strip() == str(p)
    _tm.obs(7, ())

def test_c005(runner, tmp_path):
    cli = make_cli(['.json', '.yaml'])
    for name in ('a.JSON', 'a.YAML', 'a.Json', 'a.Yaml'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        _tm.obs(8, (result.exit_code, result.output, result.output.strip()))
        assert result.output.strip() == str(p)
    _tm.obs(9, ())

def test_c006(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    _tm.obs(10, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(11, ())

def test_c007(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.md').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.md'])
    _tm.obs(12, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(13, ())

def test_c008(runner):
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(14, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(15, ())

def test_c009(runner):
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(16, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(17, ())

def test_c010(runner):
    cli = make_cli(['.yaml', '.json'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(18, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(19, ())

def test_c011(runner, tmp_path):
    cli = make_cli(['json', 'yaml'])
    for name in ('a.json', 'a.yaml', 'a.JSON'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        _tm.obs(20, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(21, ())

def test_c012(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['json', 'yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    _tm.obs(22, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(23, ())

def test_c013(runner):
    cli = make_cli(['json', 'yaml'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(24, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(25, ())

def test_c014(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'missing.txt'])
    _tm.obs(26, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(27, ())

def test_c015(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'missing.json'])
    _tm.obs(28, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(29, ())

def test_c016(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a').write_text('')
    cli = make_cli(['.json'])
    result = runner.invoke(cli, ['--cfg', 'a'])
    _tm.obs(30, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(31, ())

def test_c017(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'data').write_text('')
    cli = make_cli(['.yaml'])
    result = runner.invoke(cli, ['--cfg', 'data'])
    _tm.obs(32, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(33, ())

def test_c018(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    _tm.obs(34, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(35, ())

def test_c019(runner):
    cli = make_cli(['.json'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(36, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(37, ())

def test_c020(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    _tm.obs(38, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(39, ())

def test_c021(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.json').write_text('')
    cli = make_cli(['.json', '.yaml'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'a.json'])
    _tm.obs(40, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(41, ())

def test_c022(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.tar.gz').write_text('')
    result = runner.invoke(make_cli(['.gz']), ['--cfg', 'a.tar.gz'])
    _tm.obs(42, (result.exit_code, result.output, result.output.strip()))
    result = runner.invoke(make_cli(['.tar']), ['--cfg', 'a.tar.gz'])
    _tm.obs(43, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(44, ())

def test_c023(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'out.txt'])
    _tm.obs(45, (result.exit_code, result.output, result.output.strip()))
    result = runner.invoke(cli, ['--cfg', 'out.json'])
    _tm.obs(46, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(47, ())

def test_c024(runner):
    cli = make_cli(['.json'], exists=False, allow_dash=True)
    result = runner.invoke(cli, ['--cfg', '-'])
    _tm.obs(48, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(49, ())

def test_c025(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json'], exists=False)
    result = runner.invoke(cli, ['--cfg', '-'])
    _tm.obs(50, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(51, ())

def test_c026(runner, tmp_path):
    d = tmp_path / 'conf.json'
    d.mkdir()
    p = d / 'settings'
    p.write_text('')
    result = runner.invoke(make_cli(['.json']), ['--cfg', str(p)])
    _tm.obs(52, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(53, ())

def test_c027(runner):

    @click.command()
    @click.option('--cfg', type=click.Path(dir_okay=False, extensions=['.json']))
    @click.argument('src', type=click.Path())
    def cli(cfg, src):
        click.echo(src)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(54, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(55, ())
