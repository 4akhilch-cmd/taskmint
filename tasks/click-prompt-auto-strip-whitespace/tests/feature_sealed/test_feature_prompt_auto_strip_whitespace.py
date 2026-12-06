import _taskmint_obs as _tm
import click
from click.testing import CliRunner

def test_c001():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  alice  \n')
    _tm.obs(0, (result.exit_code, result.output))
    _tm.obs(1, ())

def test_c002():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  alice  \n')
    _tm.obs(2, (result.exit_code, result.output))
    _tm.obs(3, ())

def test_c003():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name')
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  alice  \n')
    _tm.obs(4, (result.exit_code, result.output))
    _tm.obs(5, ())

def test_c004():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input=' \t hello world \t \n')
    _tm.obs(6, (result.exit_code, result.output))
    _tm.obs(7, ())

def test_c005():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Choice', type=click.Choice(['foo', 'bar']), auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  foo  \n')
    _tm.obs(8, (result.exit_code, result.output))
    _tm.obs(9, ())

def test_c006():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Value', value_proc=lambda x: f'proc({x})', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  test  \n')
    _tm.obs(10, (result.exit_code, result.output))
    _tm.obs(11, ())

def test_c007():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input=' \t hello \t \n')
    _tm.obs(12, (result.exit_code, result.output))
    _tm.obs(13, ())

def test_c008():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Value', value_proc=lambda x: f'proc({x})', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  test  \n')
    _tm.obs(14, (result.exit_code, result.output))
    _tm.obs(15, ())

def test_c009():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Choice', type=click.Choice(['foo', 'bar']), auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  foo  \nfoo\n')
    _tm.obs(16, (result.exit_code, result.output))
    _tm.obs(17, ())

def test_c010():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='fallback', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \n')
    _tm.obs(18, (result.exit_code, result.output))
    _tm.obs(19, ())

def test_c011():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \nvalid_name\n')
    _tm.obs(20, (result.exit_code, result.output))
    _tm.obs(21, ())

def test_c012():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='fallback', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \n')
    _tm.obs(22, (result.exit_code, result.output))
    _tm.obs(23, ())

def test_c013():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Secret', hide_input=True)
        b = click.prompt('Secret2', hide_input=True, auto_strip=True)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  s1  \n  s2  \n')
    _tm.obs(24, (result.exit_code, result.output))
    _tm.obs(25, ())

def test_c014():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Name', auto_strip=None)
        b = click.prompt('Secret', hide_input=True, auto_strip=None)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  n  \n  s  \n')
    _tm.obs(26, (result.exit_code, result.output))
    _tm.obs(27, ())

def test_c015():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  my_secret  \n')
    _tm.obs(28, (result.exit_code, result.output))
    _tm.obs(29, ())

def test_c016():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  my_secret  \n')
    _tm.obs(30, (result.exit_code, result.output))
    _tm.obs(31, ())

def test_c017():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123  \nsecret123  \n')
    _tm.obs(32, (result.exit_code, result.output))
    _tm.obs(33, ())

def test_c018():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123  \n  secret123  \n')
    _tm.obs(34, (result.exit_code, result.output))
    _tm.obs(35, ())

def test_c019():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123\nsecret123  \n  secret123\n  secret123\n')
    _tm.obs(36, (result.exit_code, result.output))
    _tm.obs(37, ())

def test_c020(monkeypatch):
    import click.termui
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='\xa0\x0calice\x0c\xa0\n')
    _tm.obs(38, (result.exit_code, result.output))
    monkeypatch.setattr(click.termui, 'visible_prompt_func', lambda _prompt: '\n\xa0\x0calice\x0c\xa0\n')
    _tm.obs(39, (click.prompt('Text', auto_strip=True),))
    _tm.obs(40, ())

def test_c021():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='  fallback  ')
        click.echo(f'VAL:{val}:END')
    result_ws = runner.invoke(cli, input=' \t\xa0\x0c \n')
    _tm.obs(41, (result_ws.exit_code, result_ws.output))
    result_empty = runner.invoke(cli, input='\n')
    _tm.obs(42, (result_empty.exit_code, result_empty.output))
    _tm.obs(43, ())

def test_c022():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Secret', hide_input=True, confirmation_prompt=True)
        b = click.prompt('Secret2', hide_input=True, confirmation_prompt=True, auto_strip=True)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  s1  \ns1\n  s1  \n  s1  \n  s2  \ns2\n')
    _tm.obs(44, (result.exit_code, result.output))
    _tm.obs(45, ())

def test_c023():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='secret\n   secret\n')
    _tm.obs(46, (result.exit_code, result.output))
    _tm.obs(47, ())

def test_c024():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='s2\n  s2  \n')
    _tm.obs(48, (result.exit_code, result.output))
    _tm.obs(49, ())

def test_c025():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='abc\n   \nabc\n')
    _tm.obs(50, (result.exit_code, result.output))
    _tm.obs(51, ())

def test_c026():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='  fallback  ', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    for typed in ('fallback', '  fallback  '):
        result = runner.invoke(cli, input=f'\n{typed}\n')
        _tm.obs(52, (result.exit_code, result.output))
    _tm.obs(53, ())
