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
    with _tm.raises(0):
        _tm.obs(1, (result.exit_code, result.output, result.output.strip()))
    assert result.output.strip() == str(p)
    _tm.obs(2, ())

def test_c002(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    with _tm.raises(3):
        _tm.obs(4, (result.exit_code, result.output, result.output.strip()))
    assert result.output.strip() == str(p)
    _tm.obs(5, ())

def test_c003(runner):
    cli = make_cli(None)
    result = runner.invoke(cli, ['--help'])
    with _tm.raises(6):
        _tm.obs(7, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(8, ())

def test_c004(runner, tmp_path):
    cli = make_cli(['.json', '.yaml'])
    for name in ('a.json', 'a.yaml'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        with _tm.raises(9):
            _tm.obs(10, (result.exit_code, result.output, result.output.strip()))
        assert result.output.strip() == str(p)
    _tm.obs(11, ())

def test_c005(runner, tmp_path):
    cli = make_cli(['.json', '.yaml'])
    for name in ('a.JSON', 'a.YAML', 'a.Json', 'a.Yaml'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        with _tm.raises(12):
            _tm.obs(13, (result.exit_code, result.output, result.output.strip()))
        assert result.output.strip() == str(p)
    _tm.obs(14, ())

def test_c006(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    with _tm.raises(15):
        _tm.obs(16, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(17, ())

def test_c007(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.md').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.md'])
    with _tm.raises(18):
        _tm.obs(19, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(20, ())

def test_c008(runner):
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--help'])
    with _tm.raises(21):
        _tm.obs(22, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(23, ())

def test_c009(runner):
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--help'])
    with _tm.raises(24):
        _tm.obs(25, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(26, ())

def test_c010(runner):
    cli = make_cli(['.yaml', '.json'])
    result = runner.invoke(cli, ['--help'])
    with _tm.raises(27):
        _tm.obs(28, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(29, ())

def test_c011(runner, tmp_path):
    cli = make_cli(['json', 'yaml'])
    for name in ('a.json', 'a.yaml', 'a.JSON'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        with _tm.raises(30):
            _tm.obs(31, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(32, ())

def test_c012(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['json', 'yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    with _tm.raises(33):
        _tm.obs(34, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(35, ())

def test_c013(runner):
    cli = make_cli(['json', 'yaml'])
    result = runner.invoke(cli, ['--help'])
    with _tm.raises(36):
        _tm.obs(37, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(38, ())

def test_c014(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'missing.txt'])
    with _tm.raises(39):
        _tm.obs(40, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(41, ())

def test_c015(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'missing.json'])
    with _tm.raises(42):
        _tm.obs(43, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(44, ())

def test_c016(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a').write_text('')
    cli = make_cli(['.json'])
    result = runner.invoke(cli, ['--cfg', 'a'])
    with _tm.raises(45):
        _tm.obs(46, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(47, ())

def test_c017(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'data').write_text('')
    cli = make_cli(['.yaml'])
    result = runner.invoke(cli, ['--cfg', 'data'])
    with _tm.raises(48):
        _tm.obs(49, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(50, ())

def test_c018(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    with _tm.raises(51):
        _tm.obs(52, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(53, ())

def test_c019(runner):
    cli = make_cli(['.json'])
    result = runner.invoke(cli, ['--help'])
    with _tm.raises(54):
        _tm.obs(55, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(56, ())

def test_c020(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    with _tm.raises(57):
        _tm.obs(58, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(59, ())

def test_c021(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.json').write_text('')
    cli = make_cli(['.json', '.yaml'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'a.json'])
    with _tm.raises(60):
        _tm.obs(61, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(62, ())

def test_c022(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.tar.gz').write_text('')
    result = runner.invoke(make_cli(['.gz']), ['--cfg', 'a.tar.gz'])
    with _tm.raises(63):
        _tm.obs(64, (result.exit_code, result.output, result.output.strip()))
    result = runner.invoke(make_cli(['.tar']), ['--cfg', 'a.tar.gz'])
    with _tm.raises(65):
        _tm.obs(66, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(67, ())

def test_c023(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'out.txt'])
    with _tm.raises(68):
        _tm.obs(69, (result.exit_code, result.output, result.output.strip()))
    result = runner.invoke(cli, ['--cfg', 'out.json'])
    with _tm.raises(70):
        _tm.obs(71, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(72, ())

def test_c024(runner):
    cli = make_cli(['.json'], exists=False, allow_dash=True)
    result = runner.invoke(cli, ['--cfg', '-'])
    with _tm.raises(73):
        _tm.obs(74, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(75, ())

def test_c025(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json'], exists=False)
    result = runner.invoke(cli, ['--cfg', '-'])
    with _tm.raises(76):
        _tm.obs(77, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(78, ())

def test_c026(runner, tmp_path):
    d = tmp_path / 'conf.json'
    d.mkdir()
    p = d / 'settings'
    p.write_text('')
    result = runner.invoke(make_cli(['.json']), ['--cfg', str(p)])
    with _tm.raises(79):
        _tm.obs(80, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(81, ())

def test_c027(runner):

    @click.command()
    @click.option('--cfg', type=click.Path(dir_okay=False, extensions=['.json']))
    @click.argument('src', type=click.Path())
    def cli(cfg, src):
        click.echo(src)
    result = runner.invoke(cli, ['--help'])
    with _tm.raises(82):
        _tm.obs(83, (result.exit_code, result.output, result.output.strip()))
    _tm.obs(84, ())
