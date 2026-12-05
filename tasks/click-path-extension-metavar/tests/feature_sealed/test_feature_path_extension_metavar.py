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

def test_r1_no_extensions_accepts_any_suffix(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a.txt'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    _tm.obs(0, (result.exit_code,))
    assert result.output.strip() == str(p)

def test_r1_no_extensions_accepts_no_suffix(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    _tm.obs(1, (result.exit_code,))
    assert result.output.strip() == str(p)

def test_r1_no_extensions_help_metavar_unchanged(runner):
    cli = make_cli(None)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(2, (result.exit_code,))
    _tm.obs(3, (result.output,))
    _tm.obs(4, (result.output,))

def test_r2_allowed_suffixes_accepted(runner, tmp_path):
    cli = make_cli(['.json', '.yaml'])
    for name in ('a.json', 'a.yaml'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        _tm.obs(5, (result.exit_code,))
        assert result.output.strip() == str(p)

def test_r2_allowed_suffixes_case_insensitive(runner, tmp_path):
    cli = make_cli(['.json', '.yaml'])
    for name in ('a.JSON', 'a.YAML', 'a.Json', 'a.Yaml'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        _tm.obs(6, (result.exit_code,))
        assert result.output.strip() == str(p)

def test_r3_disallowed_suffix_exact_message(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    _tm.obs(7, (result.exit_code,))
    _tm.obs(8, (result.output,))

def test_r3_disallowed_suffix_other_extension(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.md').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.md'])
    _tm.obs(9, (result.exit_code,))
    _tm.obs(10, (result.output,))

def test_r4_help_metavar_shows_extensions(runner):
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(11, (result.exit_code,))
    _tm.obs(12, (result.output,))

def test_r4_usage_line_unchanged_option_line_shows_extensions(runner):
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(13, (result.exit_code,))
    _tm.obs(14, (result.output,))
    _tm.obs(15, (result.output,))

def test_r4_extension_order_preserved(runner):
    cli = make_cli(['.yaml', '.json'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(16, (result.exit_code,))
    _tm.obs(17, (result.output,))
    _tm.obs(18, (result.output,))

def test_r5_dotless_extensions_validate(runner, tmp_path):
    cli = make_cli(['json', 'yaml'])
    for name in ('a.json', 'a.yaml', 'a.JSON'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        _tm.obs(19, (result.exit_code,))

def test_r5_dotless_extensions_reject_disallowed(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['json', 'yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    _tm.obs(20, (result.exit_code,))
    _tm.obs(21, (result.output,))

def test_r5_dotless_extensions_metavar(runner):
    cli = make_cli(['json', 'yaml'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(22, (result.exit_code,))
    _tm.obs(23, (result.output,))
    _tm.obs(24, (result.output,))

def test_r6_missing_path_priority(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'missing.txt'])
    _tm.obs(25, (result.exit_code,))
    _tm.obs(26, (result.output,))

def test_r6_missing_path_priority_with_allowed_suffix(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'missing.json'])
    _tm.obs(27, (result.exit_code,))
    _tm.obs(28, (result.output,))

def test_r7_no_suffix_rejected(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a').write_text('')
    cli = make_cli(['.json'])
    result = runner.invoke(cli, ['--cfg', 'a'])
    _tm.obs(29, (result.exit_code,))
    _tm.obs(30, (result.output,))

def test_r7_no_suffix_rejected_single_extension_message(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'data').write_text('')
    cli = make_cli(['.yaml'])
    result = runner.invoke(cli, ['--cfg', 'data'])
    _tm.obs(31, (result.exit_code,))
    _tm.obs(32, (result.output,))

def test_r7_no_suffix_accepted_when_no_constraint(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    _tm.obs(33, (result.exit_code,))

def test_r2_single_extension_metavar(runner):
    cli = make_cli(['.json'])
    result = runner.invoke(cli, ['--help'])
    _tm.obs(34, (result.exit_code,))
    _tm.obs(35, (result.output,))
    _tm.obs(36, (result.output,))

def test_r3_extension_constraint_without_exists(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    _tm.obs(37, (result.exit_code,))
    _tm.obs(38, (result.output,))

def test_r2_extension_constraint_without_exists_accepts(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.json').write_text('')
    cli = make_cli(['.json', '.yaml'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'a.json'])
    _tm.obs(39, (result.exit_code,))
    _tm.obs(40, (result.output.strip(),))

def test_r8_multi_dot_uses_last_suffix(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.tar.gz').write_text('')
    result = runner.invoke(make_cli(['.gz']), ['--cfg', 'a.tar.gz'])
    _tm.obs(41, (result.exit_code,))
    result = runner.invoke(make_cli(['.tar']), ['--cfg', 'a.tar.gz'])
    _tm.obs(42, (result.exit_code,))
    _tm.obs(43, (result.output,))

def test_r8_nonexistent_output_file_checked(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'out.txt'])
    _tm.obs(44, (result.exit_code,))
    _tm.obs(45, (result.output,))
    result = runner.invoke(cli, ['--cfg', 'out.json'])
    _tm.obs(46, (result.exit_code,))
    _tm.obs(47, (result.output.strip(),))

def test_r8_dash_exempt_with_allow_dash(runner):
    cli = make_cli(['.json'], exists=False, allow_dash=True)
    result = runner.invoke(cli, ['--cfg', '-'])
    _tm.obs(48, (result.exit_code,))
    _tm.obs(49, (result.output.strip(),))

def test_r8_dash_checked_without_allow_dash(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json'], exists=False)
    result = runner.invoke(cli, ['--cfg', '-'])
    _tm.obs(50, (result.exit_code,))
    _tm.obs(51, (result.output,))

def test_r8_dot_in_parent_directory_is_not_a_suffix(runner, tmp_path):
    d = tmp_path / 'conf.json'
    d.mkdir()
    p = d / 'settings'
    p.write_text('')
    result = runner.invoke(make_cli(['.json']), ['--cfg', str(p)])
    _tm.obs(52, (result.exit_code,))
    _tm.obs(53, (result.output,))

def test_r1_argument_help_unchanged_without_extensions(runner):

    @click.command()
    @click.option('--cfg', type=click.Path(dir_okay=False, extensions=['.json']))
    @click.argument('src', type=click.Path())
    def cli(cfg, src):
        click.echo(src)
    result = runner.invoke(cli, ['--help'])
    _tm.obs(54, (result.exit_code,))
    _tm.obs(55, (result.output,))
    _tm.obs(56, (result.output,))
