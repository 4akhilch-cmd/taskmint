import _taskmint_obs as _tm
import io
import pytest
import click
from click.testing import CliRunner

def test_c001():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=None)
    with _tm.raises(0):
        _tm.obs(1, (buf.getvalue(),))
    _tm.obs(2, ())

def test_c002():
    buf = io.StringIO()
    click.secho('abc', file=buf, max_width=None)
    with _tm.raises(3):
        _tm.obs(4, (buf.getvalue(),))
    _tm.obs(5, ())

def test_c003():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=None)
    with _tm.raises(6):
        _tm.obs(7, (buf.getvalue(),))
    _tm.obs(8, ())

def test_c004():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=None)
    with _tm.raises(9):
        _tm.obs(10, (buf.getvalue(),))
    _tm.obs(11, ())

def test_c005():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(12):
        _tm.obs(13, (buf.getvalue(),))
    _tm.obs(14, ())

def test_c006():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    with _tm.raises(15):
        _tm.obs(16, (buf.getvalue(),))
    _tm.obs(17, ())

def test_c007():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=3)
    with _tm.raises(18):
        _tm.obs(19, (buf.getvalue(),))
    _tm.obs(20, ())

def test_c008():
    buf = io.StringIO()
    click.echo('abcdefghijk', file=buf, max_width=10)
    with _tm.raises(21):
        _tm.obs(22, (buf.getvalue(),))
    _tm.obs(23, ())

def test_c009():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=4)
    with _tm.raises(24):
        _tm.obs(25, (buf.getvalue(),))
    _tm.obs(26, ())

def test_c010():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=7)
    with _tm.raises(27):
        _tm.obs(28, (buf.getvalue(),))
    _tm.obs(29, ())

def test_c011():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='green'), file=buf, max_width=10, color=True)
    with _tm.raises(30):
        _tm.obs(31, (buf.getvalue(),))
    _tm.obs(32, ())

def test_c012():
    buf = io.StringIO()
    click.echo(click.style('abcdefghij', fg='green'), file=buf, max_width=10, color=True)
    with _tm.raises(33):
        _tm.obs(34, (buf.getvalue(),))
    _tm.obs(35, ())

def test_c013():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='red'), file=buf, max_width=6, color=True)
    with _tm.raises(36):
        _tm.obs(37, (buf.getvalue(),))
    _tm.obs(38, ())

def test_c014():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(39):
        _tm.obs(40, (buf.getvalue(),))
    _tm.obs(41, ())

def test_c015():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n0123456789abcdefghij', file=buf, max_width=10)
    with _tm.raises(42):
        _tm.obs(43, (buf.getvalue(),))
    _tm.obs(44, ())

def test_c016():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    with _tm.raises(45):
        _tm.obs(46, (buf.getvalue(),))
    _tm.obs(47, ())

def test_c017():
    buf = io.StringIO()
    click.echo('ab\nabcdefghijklmnopqrst\ncd', file=buf, max_width=10)
    with _tm.raises(48):
        _tm.obs(49, (buf.getvalue(),))
    _tm.obs(50, ())

def test_c018():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n', file=buf, max_width=10)
    with _tm.raises(51):
        _tm.obs(52, (buf.getvalue(),))
    _tm.obs(53, ())

def test_c019():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10)
    with _tm.raises(54):
        _tm.obs(55, (buf.getvalue(),))
    _tm.obs(56, ())

def test_c020():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10, nl=False)
    with _tm.raises(57):
        _tm.obs(58, (buf.getvalue(),))
    _tm.obs(59, ())

def test_c021():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=3)
    with _tm.raises(60):
        _tm.obs(61, (buf.getvalue(),))
    _tm.obs(62, ())

def test_c022():
    buf = io.StringIO()
    click.echo('abcdefghij\nabcdefghijk', file=buf, max_width=10)
    with _tm.raises(63):
        _tm.obs(64, (buf.getvalue(),))
    _tm.obs(65, ())

def test_c023():
    buf = io.StringIO()
    click.echo(12345678901234567890, file=buf, max_width=10)
    with _tm.raises(66):
        _tm.obs(67, (buf.getvalue(),))
    _tm.obs(68, ())

def test_c024():
    buf = io.StringIO()
    click.echo(1234567890, file=buf, max_width=10)
    with _tm.raises(69):
        _tm.obs(70, (buf.getvalue(),))
    _tm.obs(71, ())

def test_c025():
    buf = io.BytesIO()
    click.echo(b'abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(72):
        _tm.obs(73, (buf.getvalue(),))
    _tm.obs(74, ())

def test_c026():
    buf = io.BytesIO()
    click.echo(bytearray(b'abcdefghijklmnopqrst'), file=buf, max_width=10)
    with _tm.raises(75):
        _tm.obs(76, (buf.getvalue(),))
    _tm.obs(77, ())

def test_c027():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', fg='green', file=buf, max_width=10, color=True)
    with _tm.raises(78):
        _tm.obs(79, (buf.getvalue(),))
    _tm.obs(80, ())

def test_c028():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(81):
        _tm.obs(82, (buf.getvalue(),))
    _tm.obs(83, ())

def test_c029():
    buf = io.StringIO()
    result = click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(84):
        _tm.obs(85, (result,))
    _tm.obs(86, ())

def test_c030():
    buf = io.StringIO()
    click.secho('abcdefghij', fg='green', file=buf, max_width=10, color=True)
    with _tm.raises(87):
        _tm.obs(88, (buf.getvalue(),))
    _tm.obs(89, ())

def test_c031(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=10)
    result = runner.invoke(cli, [])
    with _tm.raises(90):
        _tm.obs(91, (result.exit_code, result.output))
    _tm.obs(92, ())

def test_c032(runner):

    @click.command()
    def cli():
        click.secho('abcdefghijklmnopqrst', fg='green', max_width=10)
    result = runner.invoke(cli, [])
    with _tm.raises(93):
        _tm.obs(94, (result.exit_code, result.output))
    _tm.obs(95, ())

def test_c033(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=None)
    result = runner.invoke(cli, [])
    with _tm.raises(96):
        _tm.obs(97, (result.exit_code, result.output))
    _tm.obs(98, ())

def test_c034():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    with _tm.raises(99):
        _tm.obs(100, (buf.getvalue(),))
    _tm.obs(101, ())

def test_c035():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=6, color=True)
    with _tm.raises(102):
        _tm.obs(103, (buf.getvalue(),))
    _tm.obs(104, ())

def test_c036():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=False)
    with _tm.raises(105):
        _tm.obs(106, (buf.getvalue(),))
    _tm.obs(107, ())

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c037(width):
    buf = io.StringIO()
    with _tm.raises(108):
        _tm.obs(109, (click.echo('abcdef', file=buf, max_width=width),))
    with _tm.raises(110):
        _tm.obs(111, (buf.getvalue(),))
    _tm.obs(112, ())

def test_c038():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r\nxy', file=buf, max_width=10)
    with _tm.raises(113):
        _tm.obs(114, (buf.getvalue(),))
    _tm.obs(115, ())

def test_c039():
    buf = io.StringIO()
    click.echo('abcdefghij\r\nx', file=buf, max_width=10)
    with _tm.raises(116):
        _tm.obs(117, (buf.getvalue(),))
    _tm.obs(118, ())

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c040(width):
    buf = io.StringIO()
    with _tm.raises(119):
        _tm.obs(120, (click.secho('abcdef', fg='green', file=buf, max_width=width, color=True),))
    with _tm.raises(121):
        _tm.obs(122, (buf.getvalue(),))
    _tm.obs(123, ())

def test_c041():
    buf = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf, max_width=3, color=True)
    with _tm.raises(124):
        _tm.obs(125, (buf.getvalue(),))
    buf_plain = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf_plain, max_width=3, color=False)
    with _tm.raises(126):
        _tm.obs(127, (buf_plain.getvalue(),))
    buf_exact = io.StringIO()
    click.echo(click.style('abc', fg='green'), file=buf_exact, max_width=3, color=True)
    with _tm.raises(128):
        _tm.obs(129, (buf_exact.getvalue(),))
    _tm.obs(130, ())

def test_c042():
    s = click.style('abc', fg='red') + 'defghijklmnop'
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    with _tm.raises(131):
        _tm.obs(132, (buf.getvalue(),))
    _tm.obs(133, ())

def test_c043():
    with _tm.raises(134):
        _tm.obs(135, (click.echo.__doc__, click.secho.__doc__))
    _tm.obs(136, ())

def test_c044():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r', file=buf, max_width=8)
    with _tm.raises(137):
        _tm.obs(138, (buf.getvalue(),))
    _tm.obs(139, ())

def test_c045():
    buf = io.StringIO()
    click.echo('abcdefgh\rij', file=buf, max_width=8)
    with _tm.raises(140):
        _tm.obs(141, (buf.getvalue(),))
    _tm.obs(142, ())

def test_c046():
    buf = io.StringIO()
    click.echo('\x1b[2Kabcdefghij', file=buf, max_width=6, color=True)
    with _tm.raises(143):
        _tm.obs(144, (buf.getvalue(),))
    _tm.obs(145, ())

def test_c047():
    buf = io.StringIO()
    click.echo('héllo wörld', file=buf, max_width=8)
    with _tm.raises(146):
        _tm.obs(147, (buf.getvalue(),))
    buf = io.StringIO()
    click.echo('ééééé', file=buf, max_width=5)
    with _tm.raises(148):
        _tm.obs(149, (buf.getvalue(),))
    _tm.obs(150, ())
