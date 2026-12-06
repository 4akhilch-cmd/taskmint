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
    with _tm.raises(0):
        _tm.obs(1, (result.exit_code, result.output))
    _tm.obs(2, ())

def test_c002():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  alice  \n')
    with _tm.raises(3):
        _tm.obs(4, (result.exit_code, result.output))
    _tm.obs(5, ())

def test_c003():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name')
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  alice  \n')
    with _tm.raises(6):
        _tm.obs(7, (result.exit_code, result.output))
    _tm.obs(8, ())

def test_c004():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input=' \t hello world \t \n')
    with _tm.raises(9):
        _tm.obs(10, (result.exit_code, result.output))
    _tm.obs(11, ())

def test_c005():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Choice', type=click.Choice(['foo', 'bar']), auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  foo  \n')
    with _tm.raises(12):
        _tm.obs(13, (result.exit_code, result.output))
    _tm.obs(14, ())

def test_c006():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Value', value_proc=lambda x: f'proc({x})', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  test  \n')
    with _tm.raises(15):
        _tm.obs(16, (result.exit_code, result.output))
    _tm.obs(17, ())

def test_c007():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input=' \t hello \t \n')
    with _tm.raises(18):
        _tm.obs(19, (result.exit_code, result.output))
    _tm.obs(20, ())

def test_c008():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Value', value_proc=lambda x: f'proc({x})', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  test  \n')
    with _tm.raises(21):
        _tm.obs(22, (result.exit_code, result.output))
    _tm.obs(23, ())

def test_c009():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Choice', type=click.Choice(['foo', 'bar']), auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  foo  \nfoo\n')
    with _tm.raises(24):
        _tm.obs(25, (result.exit_code, result.output))
    _tm.obs(26, ())

def test_c010():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='fallback', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \n')
    with _tm.raises(27):
        _tm.obs(28, (result.exit_code, result.output))
    _tm.obs(29, ())

def test_c011():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \nvalid_name\n')
    with _tm.raises(30):
        _tm.obs(31, (result.exit_code, result.output))
    _tm.obs(32, ())

def test_c012():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='fallback', auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='   \n')
    with _tm.raises(33):
        _tm.obs(34, (result.exit_code, result.output))
    _tm.obs(35, ())

def test_c013():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Secret', hide_input=True)
        b = click.prompt('Secret2', hide_input=True, auto_strip=True)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  s1  \n  s2  \n')
    with _tm.raises(36):
        _tm.obs(37, (result.exit_code, result.output))
    _tm.obs(38, ())

def test_c014():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Name', auto_strip=None)
        b = click.prompt('Secret', hide_input=True, auto_strip=None)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  n  \n  s  \n')
    with _tm.raises(39):
        _tm.obs(40, (result.exit_code, result.output))
    _tm.obs(41, ())

def test_c015():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  my_secret  \n')
    with _tm.raises(42):
        _tm.obs(43, (result.exit_code, result.output))
    _tm.obs(44, ())

def test_c016():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  my_secret  \n')
    with _tm.raises(45):
        _tm.obs(46, (result.exit_code, result.output))
    _tm.obs(47, ())

def test_c017():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123  \nsecret123  \n')
    with _tm.raises(48):
        _tm.obs(49, (result.exit_code, result.output))
    _tm.obs(50, ())

def test_c018():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123  \n  secret123  \n')
    with _tm.raises(51):
        _tm.obs(52, (result.exit_code, result.output))
    _tm.obs(53, ())

def test_c019():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=False)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='  secret123\nsecret123  \n  secret123\n  secret123\n')
    with _tm.raises(54):
        _tm.obs(55, (result.exit_code, result.output))
    _tm.obs(56, ())

def test_c020(monkeypatch):
    import click.termui
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Text', auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='\xa0\x0calice\x0c\xa0\n')
    with _tm.raises(57):
        _tm.obs(58, (result.exit_code, result.output))
    monkeypatch.setattr(click.termui, 'visible_prompt_func', lambda _prompt: '\n\xa0\x0calice\x0c\xa0\n')
    with _tm.raises(59):
        _tm.obs(60, (click.prompt('Text', auto_strip=True),))
    _tm.obs(61, ())

def test_c021():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='  fallback  ')
        click.echo(f'VAL:{val}:END')
    result_ws = runner.invoke(cli, input=' \t\xa0\x0c \n')
    with _tm.raises(62):
        _tm.obs(63, (result_ws.exit_code, result_ws.output))
    result_empty = runner.invoke(cli, input='\n')
    with _tm.raises(64):
        _tm.obs(65, (result_empty.exit_code, result_empty.output))
    _tm.obs(66, ())

def test_c022():
    runner = CliRunner()

    @click.command()
    def cli():
        a = click.prompt('Secret', hide_input=True, confirmation_prompt=True)
        b = click.prompt('Secret2', hide_input=True, confirmation_prompt=True, auto_strip=True)
        click.echo(f'A:{a}:B:{b}:END')
    result = runner.invoke(cli, input='  s1  \ns1\n  s1  \n  s1  \n  s2  \ns2\n')
    with _tm.raises(67):
        _tm.obs(68, (result.exit_code, result.output))
    _tm.obs(69, ())

def test_c023():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='secret\n   secret\n')
    with _tm.raises(70):
        _tm.obs(71, (result.exit_code, result.output))
    _tm.obs(72, ())

def test_c024():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Secret', hide_input=True, confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='s2\n  s2  \n')
    with _tm.raises(73):
        _tm.obs(74, (result.exit_code, result.output))
    _tm.obs(75, ())

def test_c025():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Password', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    result = runner.invoke(cli, input='abc\n   \nabc\n')
    with _tm.raises(76):
        _tm.obs(77, (result.exit_code, result.output))
    _tm.obs(78, ())

def test_c026():
    runner = CliRunner()

    @click.command()
    def cli():
        val = click.prompt('Name', default='  fallback  ', confirmation_prompt=True, auto_strip=True)
        click.echo(f'VAL:{val}:END')
    for typed in ('fallback', '  fallback  '):
        result = runner.invoke(cli, input=f'\n{typed}\n')
        with _tm.raises(79):
            _tm.obs(80, (result.exit_code, result.output))
    _tm.obs(81, ())
