import click
from click.testing import CliRunner


def test_r1_accepts_auto_strip_param_true():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Name", auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  alice  \n")
    assert result.exit_code == 0
    assert "VAL:alice:END" in result.output


def test_r1_accepts_auto_strip_param_false():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Name", auto_strip=False)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  alice  \n")
    assert result.exit_code == 0
    assert "VAL:  alice  :END" in result.output


def test_r1_default_auto_strip_is_true():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Name")
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  alice  \n")
    assert result.exit_code == 0
    assert "VAL:alice:END" in result.output


def test_r2_auto_strip_true_strips_leading_trailing_whitespace():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Text", auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input=" \t hello world \t \n")
    assert result.exit_code == 0
    assert "VAL:hello world:END" in result.output


def test_r2_auto_strip_true_before_choice_conversion():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt(
            "Choice", type=click.Choice(["foo", "bar"]), auto_strip=True
        )
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  foo  \n")
    assert result.exit_code == 0
    assert "VAL:foo:END" in result.output


def test_r2_auto_strip_true_before_value_proc():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt(
            "Value", value_proc=lambda x: f"proc({x})", auto_strip=True
        )
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  test  \n")
    assert result.exit_code == 0
    assert "VAL:proc(test):END" in result.output


def test_r3_auto_strip_false_preserves_whitespace():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Text", auto_strip=False)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input=" \t hello \t \n")
    assert result.exit_code == 0
    assert "VAL: \t hello \t :END" in result.output


def test_r3_auto_strip_false_with_value_proc():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt(
            "Value", value_proc=lambda x: f"proc({x})", auto_strip=False
        )
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  test  \n")
    assert result.exit_code == 0
    assert "VAL:proc(  test  ):END" in result.output


def test_r3_auto_strip_false_fails_choice_match():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt(
            "Choice", type=click.Choice(["foo", "bar"]), auto_strip=False
        )
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  foo  \nfoo\n")
    assert result.exit_code == 0
    assert "Error: '  foo  ' is not one of 'foo', 'bar'." in result.output
    assert "VAL:foo:END" in result.output


def test_r4_whitespace_only_returns_default():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Name", default="fallback", auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="   \n")
    assert result.exit_code == 0
    assert "VAL:fallback:END" in result.output


def test_r4_whitespace_only_without_default_reprompts():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Name", auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="   \nvalid_name\n")
    assert result.exit_code == 0
    assert "VAL:valid_name:END" in result.output


def test_r4_auto_strip_false_whitespace_only_keeps_spaces():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Name", default="fallback", auto_strip=False)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="   \n")
    assert result.exit_code == 0
    assert "VAL:   :END" in result.output


def test_r5_hide_input_omitted_preserves_but_explicit_true_strips():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt("Secret", hide_input=True)
        b = click.prompt("Secret2", hide_input=True, auto_strip=True)
        click.echo(f"A:{a}:B:{b}:END")

    result = runner.invoke(cli, input="  s1  \n  s2  \n")
    assert result.exit_code == 0, result.output
    assert "A:  s1  :B:s2:END" in result.output


def test_r5_explicit_none_behaves_like_omitted():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt("Name", auto_strip=None)
        b = click.prompt("Secret", hide_input=True, auto_strip=None)
        click.echo(f"A:{a}:B:{b}:END")

    result = runner.invoke(cli, input="  n  \n  s  \n")
    assert result.exit_code == 0, result.output
    assert "A:n:B:  s  :END" in result.output


def test_r5_hide_input_explicit_auto_strip_true():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Secret", hide_input=True, auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  my_secret  \n")
    assert result.exit_code == 0
    assert "VAL:my_secret:END" in result.output


def test_r5_hide_input_explicit_auto_strip_false():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Secret", hide_input=True, auto_strip=False)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  my_secret  \n")
    assert result.exit_code == 0
    assert "VAL:  my_secret  :END" in result.output


def test_r6_confirmation_prompt_auto_strip_true_matches():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Password", confirmation_prompt=True, auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  secret123  \nsecret123  \n")
    assert result.exit_code == 0
    assert "VAL:secret123:END" in result.output


def test_r6_confirmation_prompt_auto_strip_false_matches():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Password", confirmation_prompt=True, auto_strip=False)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="  secret123  \n  secret123  \n")
    assert result.exit_code == 0
    assert "VAL:  secret123  :END" in result.output


def test_r6_confirmation_prompt_mismatch_when_auto_strip_false():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Password", confirmation_prompt=True, auto_strip=False)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(
        cli, input="  secret123\nsecret123  \n  secret123\n  secret123\n"
    )
    assert result.exit_code == 0
    assert "Error: The two entered values do not match." in result.output
    assert "VAL:  secret123:END" in result.output


def test_r2_auto_strip_strips_unicode_and_control_whitespace(monkeypatch):
    import click.termui

    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Text", auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="\u00a0\x0calice\x0c\u00a0\n")
    assert result.exit_code == 0, result.output
    assert "VAL:alice:END" in result.output

    monkeypatch.setattr(
        click.termui,
        "visible_prompt_func",
        lambda _prompt: "\n\u00a0\x0calice\x0c\u00a0\n",
    )
    assert click.prompt("Text", auto_strip=True) == "alice"


def test_r4_default_value_not_stripped():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Name", default="  fallback  ")
        click.echo(f"VAL:{val}:END")

    result_ws = runner.invoke(cli, input=" \t\u00a0\x0c \n")
    assert result_ws.exit_code == 0, result_ws.output
    assert "VAL:  fallback  :END" in result_ws.output

    result_empty = runner.invoke(cli, input="\n")
    assert result_empty.exit_code == 0, result_empty.output
    assert "VAL:  fallback  :END" in result_empty.output


def test_r5_hide_input_confirmation_omitted_preserves_and_explicit_true_strips():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt("Secret", hide_input=True, confirmation_prompt=True)
        b = click.prompt(
            "Secret2", hide_input=True, confirmation_prompt=True, auto_strip=True
        )
        click.echo(f"A:{a}:B:{b}:END")

    result = runner.invoke(
        cli, input="  s1  \ns1\n  s1  \n  s1  \n  s2  \ns2\n"
    )
    assert result.exit_code == 0, result.output
    assert "Error: The two entered values do not match." in result.output
    assert "A:  s1  :B:s2:END" in result.output


def test_r6_confirmation_strips_leading_whitespace():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Password", confirmation_prompt=True, auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="secret\n   secret\n")
    assert result.exit_code == 0, result.output
    assert "do not match" not in result.output
    assert "VAL:secret:END" in result.output


def test_r6_hidden_confirmation_stripped_when_explicitly_enabled():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Secret", hide_input=True, confirmation_prompt=True, auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="s2\n  s2  \n")
    assert result.exit_code == 0, result.output
    assert "do not match" not in result.output
    assert "VAL:s2:END" in result.output


def test_r6_whitespace_only_confirmation_is_empty_and_repeated():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Password", confirmation_prompt=True, auto_strip=True)
        click.echo(f"VAL:{val}:END")

    result = runner.invoke(cli, input="abc\n   \nabc\n")
    assert result.exit_code == 0, result.output
    assert "do not match" not in result.output
    assert "VAL:abc:END" in result.output


def test_r6_default_confirmed_after_stripping():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt("Name", default="  fallback  ", confirmation_prompt=True, auto_strip=True)
        click.echo(f"VAL:{val}:END")

    for typed in ("fallback", "  fallback  "):
        result = runner.invoke(cli, input=f"\n{typed}\n")
        assert result.exit_code == 0, result.output
        assert "do not match" not in result.output
        assert "VAL:  fallback  :END" in result.output

