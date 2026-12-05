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
    assert result.exit_code == 0
    assert result.output.strip() == str(p)


def test_r1_no_extensions_accepts_no_suffix(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    assert result.exit_code == 0
    assert result.output.strip() == str(p)


def test_r1_no_extensions_help_metavar_unchanged(runner):
    cli = make_cli(None)
    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert '--cfg FILE' in result.output
    assert 'FILE[' not in result.output


def test_r2_allowed_suffixes_accepted(runner, tmp_path):
    cli = make_cli(['.json', '.yaml'])
    for name in ('a.json', 'a.yaml'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        assert result.exit_code == 0, result.output
        assert result.output.strip() == str(p)


def test_r2_allowed_suffixes_case_insensitive(runner, tmp_path):
    cli = make_cli(['.json', '.yaml'])
    for name in ('a.JSON', 'a.YAML', 'a.Json', 'a.Yaml'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        assert result.exit_code == 0, result.output
        assert result.output.strip() == str(p)


def test_r3_disallowed_suffix_exact_message(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    assert result.exit_code == 2
    assert (
        '''Invalid value for '--cfg': File 'a.txt' does not have an allowed extension (.json, .yaml).'''
    ) in result.output


def test_r3_disallowed_suffix_other_extension(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.md').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.md'])
    assert result.exit_code == 2
    assert (
        '''Invalid value for '--cfg': File 'a.md' does not have an allowed extension (.json, .yaml).'''
    ) in result.output


def test_r4_help_metavar_shows_extensions(runner):
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert '--cfg FILE[.json|.yaml]' in result.output


def test_r4_usage_line_unchanged_option_line_shows_extensions(runner):
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert 'Usage: cli [OPTIONS]' in result.output
    assert '--cfg FILE[.json|.yaml]' in result.output


def test_r4_extension_order_preserved(runner):
    cli = make_cli(['.yaml', '.json'])
    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert '--cfg FILE[.yaml|.json]' in result.output
    assert 'Usage: cli [OPTIONS]' in result.output


def test_r5_dotless_extensions_validate(runner, tmp_path):
    cli = make_cli(['json', 'yaml'])
    for name in ('a.json', 'a.yaml', 'a.JSON'):
        p = tmp_path / name
        p.write_text('')
        result = runner.invoke(cli, ['--cfg', str(p)])
        assert result.exit_code == 0, result.output


def test_r5_dotless_extensions_reject_disallowed(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['json', 'yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    assert result.exit_code == 2
    assert (
        '''Invalid value for '--cfg': File 'a.txt' does not have an allowed extension (.json, .yaml).'''
    ) in result.output


def test_r5_dotless_extensions_metavar(runner):
    cli = make_cli(['json', 'yaml'])
    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert '--cfg FILE[.json|.yaml]' in result.output
    assert 'Usage: cli [OPTIONS]' in result.output


def test_r6_missing_path_priority(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'missing.txt'])
    assert result.exit_code == 2
    assert (
        '''Invalid value for '--cfg': File 'missing.txt' does not exist.'''
    ) in result.output


def test_r6_missing_path_priority_with_allowed_suffix(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'missing.json'])
    assert result.exit_code == 2
    assert (
        '''Invalid value for '--cfg': File 'missing.json' does not exist.'''
    ) in result.output


def test_r7_no_suffix_rejected(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a').write_text('')
    cli = make_cli(['.json'])
    result = runner.invoke(cli, ['--cfg', 'a'])
    assert result.exit_code == 2
    assert (
        '''Invalid value for '--cfg': File 'a' does not have an allowed extension (.json).'''
    ) in result.output


def test_r7_no_suffix_rejected_single_extension_message(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'data').write_text('')
    cli = make_cli(['.yaml'])
    result = runner.invoke(cli, ['--cfg', 'data'])
    assert result.exit_code == 2
    assert (
        '''Invalid value for '--cfg': File 'data' does not have an allowed extension (.yaml).'''
    ) in result.output


def test_r7_no_suffix_accepted_when_no_constraint(runner, tmp_path):
    cli = make_cli(None)
    p = tmp_path / 'a'
    p.write_text('')
    result = runner.invoke(cli, ['--cfg', str(p)])
    assert result.exit_code == 0


def test_r2_single_extension_metavar(runner):
    cli = make_cli(['.json'])
    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert '--cfg FILE[.json]' in result.output
    assert 'Usage: cli [OPTIONS]' in result.output


def test_r3_extension_constraint_without_exists(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    assert result.exit_code == 2
    assert (
        '''Invalid value for '--cfg': File 'a.txt' does not have an allowed extension (.json, .yaml).'''
    ) in result.output


def test_r2_extension_constraint_without_exists_accepts(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.json').write_text('')
    cli = make_cli(['.json', '.yaml'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'a.json'])
    assert result.exit_code == 0
    assert result.output.strip() == 'a.json'


def test_r8_multi_dot_uses_last_suffix(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.tar.gz').write_text('')
    result = runner.invoke(make_cli(['.gz']), ['--cfg', 'a.tar.gz'])
    assert result.exit_code == 0, result.output
    result = runner.invoke(make_cli(['.tar']), ['--cfg', 'a.tar.gz'])
    assert result.exit_code == 2
    assert "File 'a.tar.gz' does not have an allowed extension (.tar)." in result.output


def test_r8_nonexistent_output_file_checked(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json'], exists=False)
    result = runner.invoke(cli, ['--cfg', 'out.txt'])
    assert result.exit_code == 2
    assert (
        "Invalid value for '--cfg': File 'out.txt' does not have an allowed extension (.json)."
    ) in result.output
    result = runner.invoke(cli, ['--cfg', 'out.json'])
    assert result.exit_code == 0
    assert result.output.strip() == 'out.json'


def test_r8_dash_exempt_with_allow_dash(runner):
    cli = make_cli(['.json'], exists=False, allow_dash=True)
    result = runner.invoke(cli, ['--cfg', '-'])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == '-'


def test_r8_dash_checked_without_allow_dash(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = make_cli(['.json'], exists=False)
    result = runner.invoke(cli, ['--cfg', '-'])
    assert result.exit_code == 2
    assert "File '-' does not have an allowed extension (.json)." in result.output


def test_r8_dot_in_parent_directory_is_not_a_suffix(runner, tmp_path):
    d = tmp_path / 'conf.json'
    d.mkdir()
    p = d / 'settings'
    p.write_text('')
    result = runner.invoke(make_cli(['.json']), ['--cfg', str(p)])
    assert result.exit_code == 2
    assert 'does not have an allowed extension (.json).' in result.output


def test_r1_argument_help_unchanged_without_extensions(runner):
    @click.command()
    @click.option('--cfg', type=click.Path(dir_okay=False, extensions=['.json']))
    @click.argument('src', type=click.Path())
    def cli(cfg, src):
        click.echo(src)

    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert 'Usage: cli [OPTIONS] SRC' in result.output
    assert '--cfg FILE[.json]' in result.output
