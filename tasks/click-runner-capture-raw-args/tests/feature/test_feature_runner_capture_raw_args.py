import pytest
import click
from click.testing import CliRunner


def _make_cli():
    @click.command()
    @click.argument("value", required=False)
    def cli(value):
        click.echo(value if value is not None else "")

    return cli


def test_r1_args_is_list_of_str():
    runner = CliRunner()
    cli = _make_cli()
    result = runner.invoke(cli, ["3"])
    assert isinstance(result.args, list)
    assert all(isinstance(a, str) for a in result.args)
    assert result.args == ["3"]


def test_r1_args_none_becomes_empty_list():
    runner = CliRunner()
    cli = _make_cli()
    result = runner.invoke(cli, None)
    assert result.args == []


def test_r1_args_empty_string_becomes_empty_list():
    runner = CliRunner()
    cli = _make_cli()
    result = runner.invoke(cli, "")
    assert result.args == []


def test_r1_args_empty_sequence_becomes_empty_list():
    runner = CliRunner()
    cli = _make_cli()
    result = runner.invoke(cli, [])
    assert result.args == []


def test_r1_args_preserves_order():
    runner = CliRunner()

    @click.command()
    @click.option("--a")
    @click.option("--b")
    @click.argument("c")
    def cli(a, b, c):
        click.echo(f"{a}{b}{c}")

    result = runner.invoke(cli, ["--a", "1", "--b", "2", "3"])
    assert result.args == ["--a", "1", "--b", "2", "3"]


def test_r2_non_string_items_converted():
    runner = CliRunner()
    cli = _make_cli()
    result = runner.invoke(cli, [1, 2])
    assert result.args == ["1", "2"]


def test_r2_non_string_mixed_with_strings():
    runner = CliRunner()

    @click.command()
    @click.option("--n", type=int)
    @click.argument("value")
    def cli(n, value):
        click.echo(f"{n}:{value}")

    result = runner.invoke(cli, ["--n", 5, 7])
    assert result.args == ["--n", "5", "7"]


def test_r3_record_args_false_success():
    runner = CliRunner()
    cli = _make_cli()
    result = runner.invoke(cli, ["3"], record_args=False)
    assert result.exit_code == 0
    assert result.args is None


def test_r3_record_args_false_nonzero_exit():
    runner = CliRunner()

    @click.command()
    def cli():
        raise SystemExit(3)

    result = runner.invoke(cli, [], record_args=False)
    assert result.exit_code == 3
    assert result.args is None


def test_r3_record_args_false_caught_exception():
    runner = CliRunner()

    @click.command()
    def cli():
        raise RuntimeError("boom")

    result = runner.invoke(cli, [], record_args=False)
    assert result.exception is not None
    assert result.args is None


def test_r3_record_args_default_true():
    runner = CliRunner()
    cli = _make_cli()
    result = runner.invoke(cli, ["x"])
    assert result.args == ["x"]


def test_r4_args_excludes_program_name():
    runner = CliRunner()
    cli = _make_cli()
    result = runner.invoke(cli, ["hello"])
    assert result.args == ["hello"]
    assert "cli" not in result.args


def test_r4_args_independent_of_output():
    runner = CliRunner()

    @click.command()
    @click.argument("value")
    def cli(value):
        click.echo("some output")
        click.echo("some error", err=True)

    result = runner.invoke(cli, ["abc"])
    assert result.output == "some output\nsome error\n"
    assert result.args == ["abc"]


def test_r5_string_args_split_like_shell():
    runner = CliRunner()

    @click.command()
    @click.option("--name")
    def cli(name):
        click.echo(name)

    result = runner.invoke(cli, "--name 'a b'")
    assert result.args == ["--name", "a b"]


def test_r5_sequence_args_not_reparsed():
    runner = CliRunner()

    @click.command()
    @click.option("--name")
    def cli(name):
        click.echo(name)

    result = runner.invoke(cli, ["--name", "a b"])
    assert result.args == ["--name", "a b"]


def test_r5_sequence_args_quotes_preserved():
    runner = CliRunner()

    @click.command()
    @click.argument("value")
    def cli(value):
        click.echo(value)

    result = runner.invoke(cli, ["'a b'"])
    assert result.args == ["'a b'"]


def test_r6_args_on_system_exit():
    runner = CliRunner()

    @click.command()
    @click.argument("value")
    def cli(value):
        raise SystemExit(2)

    result = runner.invoke(cli, ["ok"])
    assert result.exit_code == 2
    assert result.args == ["ok"]


def test_r6_args_on_parse_error():
    runner = CliRunner()

    @click.command()
    @click.option("--count", type=int)
    def cli(count):
        click.echo(count)

    result = runner.invoke(cli, ["--count", "notanint"])
    assert result.exit_code == 2
    assert result.args == ["--count", "notanint"]


def test_r6_args_on_caught_exception():
    runner = CliRunner()

    @click.command()
    @click.argument("value")
    def cli(value):
        raise ValueError("boom")

    result = runner.invoke(cli, ["abc"])
    assert result.exception is not None
    assert result.args == ["abc"]


def test_r6_args_on_missing_argument_error():
    runner = CliRunner()

    @click.command()
    @click.argument("value")
    def cli(value):
        click.echo(value)

    result = runner.invoke(cli, [])
    assert result.exit_code == 2
    assert result.args == []


def test_result_init_accepts_args_parameter():
    result = click.testing.Result(
        runner=None,
        stdout_bytes=b"",
        stderr_bytes=b"",
        output_bytes=b"",
        return_value=None,
        exit_code=0,
        exception=None,
        args=["a", "b"],
    )
    assert result.args == ["a", "b"]


def test_result_init_default_args_none():
    result = click.testing.Result(
        runner=None,
        stdout_bytes=b"",
        stderr_bytes=b"",
        output_bytes=b"",
        return_value=None,
        exit_code=0,
        exception=None,
    )
    assert result.args is None


def test_args_does_not_alter_output():
    runner = CliRunner()

    @click.command()
    @click.argument("value")
    def cli(value):
        click.echo(value)

    result = runner.invoke(cli, ["xyz"])
    assert result.output == "xyz\n"
    assert result.exit_code == 0
    assert result.args == ["xyz"]
