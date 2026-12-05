import _taskmint_obs as _tm
import click
from click.testing import CliRunner

def test_r1_accepts_auto_strip_param_true():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  alice  \n')
    _tm.obs(0, (result.exit_code,))
    _tm.obs(1, (result.output,))

def test_r1_accepts_auto_strip_param_false():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  alice  \n')
    _tm.obs(2, (result.exit_code,))
    _tm.obs(3, (result.output,))

def test_r1_default_auto_strip_is_true():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name')
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  alice  \n')
    _tm.obs(4, (result.exit_code,))
    _tm.obs(5, (result.output,))

def test_r2_auto_strip_true_strips_leading_trailing_whitespace():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input=' \t hello world \t \n')
    _tm.obs(6, (result.exit_code,))
    _tm.obs(7, (result.output,))

def test_r2_auto_strip_true_before_choice_conversion():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Choice', type=click.Choice(['foo', 'bar']), auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  foo  \n')
    _tm.obs(8, (result.exit_code,))
    _tm.obs(9, (result.output,))

def test_r2_auto_strip_true_before_value_proc():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Value', value_proc=lambda x: f'proc({x})', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  test  \n')
    _tm.obs(10, (result.exit_code,))
    _tm.obs(11, (result.output,))

def test_r3_auto_strip_false_preserves_whitespace():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input=' \t hello \t \n')
    _tm.obs(12, (result.exit_code,))
    _tm.obs(13, (result.output,))

def test_r3_auto_strip_false_with_value_proc():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Value', value_proc=lambda x: f'proc({x})', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  test  \n')
    _tm.obs(14, (result.exit_code,))
    _tm.obs(15, (result.output,))

def test_r3_auto_strip_false_fails_choice_match():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Choice', type=click.Choice(['foo', 'bar']), auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  foo  \nfoo\n')
    _tm.obs(16, (result.exit_code,))
    _tm.obs(17, (result.output,))
    _tm.obs(18, (result.output,))

def test_r4_whitespace_only_returns_default():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='fallback', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \n')
    _tm.obs(19, (result.exit_code,))
    _tm.obs(20, (result.output,))

def test_r4_whitespace_only_without_default_reprompts():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \nvalid_name\n')
    _tm.obs(21, (result.exit_code,))
    _tm.obs(22, (result.output,))

def test_r4_auto_strip_false_whitespace_only_keeps_spaces():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='fallback', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \n')
    _tm.obs(23, (result.exit_code,))
    _tm.obs(24, (result.output,))

def test_r5_hide_input_omitted_preserves_but_explicit_true_strips():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Secret', hide_input=True)
        b = click.prompt('Secret2', hide_input=True, auto_strip=True)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  s1  \n  s2  \n')
    _tm.obs(25, (result.exit_code,))
    _tm.obs(26, (result.output,))

def test_r5_explicit_none_behaves_like_omitted():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Name', auto_strip=None)
        b = click.prompt('Secret', hide_input=True, auto_strip=None)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  n  \n  s  \n')
    _tm.obs(27, (result.exit_code,))
    _tm.obs(28, (result.output,))

def test_r5_hide_input_explicit_auto_strip_true():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  my_secret  \n')
    _tm.obs(29, (result.exit_code,))
    _tm.obs(30, (result.output,))

def test_r5_hide_input_explicit_auto_strip_false():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  my_secret  \n')
    _tm.obs(31, (result.exit_code,))
    _tm.obs(32, (result.output,))

def test_r6_confirmation_prompt_auto_strip_true_matches():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123  \nsecret123  \n')
    _tm.obs(33, (result.exit_code,))
    _tm.obs(34, (result.output,))

def test_r6_confirmation_prompt_auto_strip_false_matches():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123  \n  secret123  \n')
    _tm.obs(35, (result.exit_code,))
    _tm.obs(36, (result.output,))

def test_r6_confirmation_prompt_mismatch_when_auto_strip_false():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123\nsecret123  \n  secret123\n  secret123\n')
    _tm.obs(37, (result.exit_code,))
    _tm.obs(38, (result.output,))
    _tm.obs(39, (result.output,))

def test_r2_auto_strip_strips_unicode_and_control_whitespace(monkeypatch):
    import click.termui
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='\xa0\x0calice\x0c\xa0\n')
    _tm.obs(40, (result.exit_code,))
    _tm.obs(41, (result.output,))
    monkeypatch.setattr(click.termui, 'visible_prompt_func', lambda _prompt: '\n\xa0\x0calice\x0c\xa0\n')
    _tm.obs(42, (click.prompt('Text', auto_strip=True),))

def test_r4_default_value_not_stripped():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='  fallback  ')
        click.echo(f'VAL:{val}:END')
    result_ws = runner.invoke(cli, input=' \t\xa0\x0c \n')
    _tm.obs(43, (result_ws.exit_code,))
    _tm.obs(44, (result_ws.output,))
    result_empty = runner.invoke(cli, input='\n')
    _tm.obs(45, (result_empty.exit_code,))
    _tm.obs(46, (result_empty.output,))

def test_r5_hide_input_confirmation_omitted_preserves_and_explicit_true_strips():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Secret', hide_input=True, confirmation_prompt=True)
        b = click.prompt('Secret2', hide_input=True, confirmation_prompt=True, auto_strip=True)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  s1  \ns1\n  s1  \n  s1  \n  s2  \ns2\n')
    _tm.obs(47, (result.exit_code,))
    _tm.obs(48, (result.output,))
    _tm.obs(49, (result.output,))

def test_r6_confirmation_strips_leading_whitespace():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='secret\n   secret\n')
    _tm.obs(50, (result.exit_code,))
    _tm.obs(51, (result.output,))
    _tm.obs(52, (result.output,))

def test_r6_hidden_confirmation_stripped_when_explicitly_enabled():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='s2\n  s2  \n')
    _tm.obs(53, (result.exit_code,))
    _tm.obs(54, (result.output,))
    _tm.obs(55, (result.output,))

def test_r6_whitespace_only_confirmation_is_empty_and_repeated():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='abc\n   \nabc\n')
    _tm.obs(56, (result.exit_code,))
    _tm.obs(57, (result.output,))
    _tm.obs(58, (result.output,))

def test_r6_default_confirmed_after_stripping():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='  fallback  ', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    for typed in ('fallback', '  fallback  '):
        result = runner.invoke(cli, input=f'\n{typed}\n')
        _tm.obs(59, (result.exit_code,))
        _tm.obs(60, (result.output,))
        _tm.obs(61, (result.output,))
