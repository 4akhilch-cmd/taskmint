import _taskmint_obs as _tm
import io
import pytest
import click
from click.testing import CliRunner

def test_c001():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=None)
    _tm.obs(0, (buf.getvalue(),))

def test_c002():
    buf = io.StringIO()
    click.secho('abc', file=buf, max_width=None)
    _tm.obs(1, (buf.getvalue(),))

def test_c003():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=None)
    _tm.obs(2, (buf.getvalue(),))

def test_c004():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=None)
    _tm.obs(3, (buf.getvalue(),))

def test_c005():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(4, (buf.getvalue(),))

def test_c006():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    _tm.obs(5, (buf.getvalue(),))

def test_c007():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=3)
    _tm.obs(6, (buf.getvalue(),))

def test_c008():
    buf = io.StringIO()
    click.echo('abcdefghijk', file=buf, max_width=10)
    _tm.obs(7, (buf.getvalue(),))

def test_c009():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=4)
    _tm.obs(8, (buf.getvalue(),))

def test_c010():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=7)
    _tm.obs(9, (buf.getvalue(),))

def test_c011():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='green'), file=buf, max_width=10, color=True)
    _tm.obs(10, (buf.getvalue(),))

def test_c012():
    buf = io.StringIO()
    click.echo(click.style('abcdefghij', fg='green'), file=buf, max_width=10, color=True)
    _tm.obs(11, (buf.getvalue(),))

def test_c013():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='red'), file=buf, max_width=6, color=True)
    _tm.obs(12, (buf.getvalue(),))

def test_c014():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(13, (buf.getvalue(),))

def test_c015():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n0123456789abcdefghij', file=buf, max_width=10)
    _tm.obs(14, (buf.getvalue(),))

def test_c016():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    _tm.obs(15, (buf.getvalue(),))

def test_c017():
    buf = io.StringIO()
    click.echo('ab\nabcdefghijklmnopqrst\ncd', file=buf, max_width=10)
    _tm.obs(16, (buf.getvalue(),))

def test_c018():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n', file=buf, max_width=10)
    _tm.obs(17, (buf.getvalue(),))

def test_c019():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10)
    _tm.obs(18, (buf.getvalue(),))

def test_c020():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10, nl=False)
    _tm.obs(19, (buf.getvalue(),))

def test_c021():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=3)
    _tm.obs(20, (buf.getvalue(),))

def test_c022():
    buf = io.StringIO()
    click.echo('abcdefghij\nabcdefghijk', file=buf, max_width=10)
    _tm.obs(21, (buf.getvalue(),))

def test_c023():
    buf = io.StringIO()
    click.echo(12345678901234567890, file=buf, max_width=10)
    _tm.obs(22, (buf.getvalue(),))

def test_c024():
    buf = io.StringIO()
    click.echo(1234567890, file=buf, max_width=10)
    _tm.obs(23, (buf.getvalue(),))

def test_c025():
    buf = io.BytesIO()
    click.echo(b'abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(24, (buf.getvalue(),))

def test_c026():
    buf = io.BytesIO()
    click.echo(bytearray(b'abcdefghijklmnopqrst'), file=buf, max_width=10)
    _tm.obs(25, (buf.getvalue(),))

def test_c027():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', fg='green', file=buf, max_width=10, color=True)
    _tm.obs(26, (buf.getvalue(),))

def test_c028():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(27, (buf.getvalue(),))

def test_c029():
    buf = io.StringIO()
    result = click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(28, (result,))

def test_c030():
    buf = io.StringIO()
    click.secho('abcdefghij', fg='green', file=buf, max_width=10, color=True)
    _tm.obs(29, (buf.getvalue(),))

def test_c031(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=10)
    result = runner.invoke(cli, [])
    _tm.obs(30, (result.exit_code, result.output))

def test_c032(runner):

    @click.command()
    def cli():
        click.secho('abcdefghijklmnopqrst', fg='green', max_width=10)
    result = runner.invoke(cli, [])
    _tm.obs(32, (result.exit_code, result.output))

def test_c033(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=None)
    result = runner.invoke(cli, [])
    _tm.obs(34, (result.exit_code, result.output))

def test_c034():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    _tm.obs(36, (buf.getvalue(),))

def test_c035():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=6, color=True)
    _tm.obs(37, (buf.getvalue(),))

def test_c036():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=False)
    _tm.obs(38, (buf.getvalue(),))

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c037(width):
    buf = io.StringIO()
    with _tm.raises(39):
        click.echo('abcdef', file=buf, max_width=width)
    _tm.obs(40, (buf.getvalue(),))

def test_c038():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r\nxy', file=buf, max_width=10)
    _tm.obs(41, (buf.getvalue(),))

def test_c039():
    buf = io.StringIO()
    click.echo('abcdefghij\r\nx', file=buf, max_width=10)
    _tm.obs(42, (buf.getvalue(),))

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c040(width):
    buf = io.StringIO()
    with _tm.raises(43):
        click.secho('abcdef', fg='green', file=buf, max_width=width, color=True)
    _tm.obs(44, (buf.getvalue(),))

def test_c041():
    buf = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf, max_width=3, color=True)
    _tm.obs(45, (buf.getvalue(),))
    buf_plain = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf_plain, max_width=3, color=False)
    _tm.obs(46, (buf_plain.getvalue(),))
    buf_exact = io.StringIO()
    click.echo(click.style('abc', fg='green'), file=buf_exact, max_width=3, color=True)
    _tm.obs(47, (buf_exact.getvalue(),))

def test_c042():
    s = click.style('abc', fg='red') + 'defghijklmnop'
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    _tm.obs(48, (buf.getvalue(),))

def test_c043():
    _tm.obs(49, (click.echo.__doc__, click.secho.__doc__))

def test_c044():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r', file=buf, max_width=8)
    _tm.obs(53, (buf.getvalue(),))

def test_c045():
    buf = io.StringIO()
    click.echo('abcdefgh\rij', file=buf, max_width=8)
    _tm.obs(54, (buf.getvalue(),))

def test_c046():
    buf = io.StringIO()
    click.echo('\x1b[2Kabcdefghij', file=buf, max_width=6, color=True)
    _tm.obs(55, (buf.getvalue(),))

def test_c047():
    buf = io.StringIO()
    click.echo('héllo wörld', file=buf, max_width=8)
    _tm.obs(56, (buf.getvalue(),))
    buf = io.StringIO()
    click.echo('ééééé', file=buf, max_width=5)
    _tm.obs(57, (buf.getvalue(),))
