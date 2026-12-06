import _taskmint_obs as _tm
import pytest
import click
from click.testing import CliRunner

def test_c001():
    choice = click.Choice(['foo', 'bar'])
    _tm.obs(0, (choice.suggest,))
    _tm.obs(1, ())

def test_c002():
    choice = click.Choice(['foo', 'bar'], suggest=False)
    _tm.obs(2, (choice.get_invalid_choice_message('baz', ctx=None),))
    _tm.obs(3, ())

def test_c003():
    choice = click.Choice(['develop', 'deploy'], suggest=False)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    _tm.obs(4, (msg,))
    _tm.obs(5, ())

def test_c004():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=False))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    _tm.obs(6, (result.exit_code, result.output))
    _tm.obs(7, ())

def test_c005():
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    _tm.obs(8, (choice.get_invalid_choice_message('devalop', ctx=None),))
    _tm.obs(9, ())

def test_c006():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    _tm.obs(10, (choice.get_invalid_choice_message('fooo', ctx=None),))
    _tm.obs(11, ())

def test_c007():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    _tm.obs(12, (choice.get_invalid_choice_message('fo', ctx=None),))
    _tm.obs(13, ())

def test_c008():
    choice = click.Choice(['abc', 'acb'], suggest=True)
    msg = choice.get_invalid_choice_message('bac', ctx=None)
    _tm.obs(14, (msg,))
    _tm.obs(15, ())

def test_c009():
    choice = click.Choice(['beta', 'alpha'], suggest=True)
    _tm.obs(16, (choice.get_invalid_choice_message('alph', ctx=None),))
    _tm.obs(17, ())

def test_c010():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    _tm.obs(18, (choice.get_invalid_choice_message('alpa', ctx=None),))
    _tm.obs(19, ())

def test_c011():
    choice = click.Choice(['destroy', 'deploy', 'develop'], suggest=True)
    _tm.obs(20, (choice.get_invalid_choice_message('develp', ctx=None),))
    _tm.obs(21, ())

def test_c012():
    choice = click.Choice(['cat', 'bat'], suggest=True)
    msg = choice.get_invalid_choice_message('hat', ctx=None)
    _tm.obs(22, (msg,))
    _tm.obs(23, ())

def test_c013():
    choice = click.Choice(['abcd', 'abce'], suggest=True)
    msg = choice.get_invalid_choice_message('abxy', ctx=None)
    _tm.obs(24, (msg,))
    _tm.obs(25, ())

def test_c014():
    choice = click.Choice(['abcdef', 'zzzzzz'], suggest=True)
    msg = choice.get_invalid_choice_message('abcxyz', ctx=None)
    _tm.obs(26, (msg,))
    _tm.obs(27, ())

def test_c015():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    msg = choice.get_invalid_choice_message('quux', ctx=None)
    _tm.obs(28, (msg,))
    _tm.obs(29, ())

def test_c016():
    choice = click.Choice(['develop', 'deploy'], case_sensitive=False, suggest=True)
    _tm.obs(30, (choice.get_invalid_choice_message('DEVELP', ctx=None),))
    _tm.obs(31, ())

def test_c017():
    choice = click.Choice(['Bar', 'Foo'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('FOOO', ctx=None)
    _tm.obs(32, (msg,))
    _tm.obs(33, ())

def test_c018():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    _tm.obs(34, (result.stderr, result.exit_code, result.output))
    _tm.obs(35, ())

def test_c019():

    @click.command()
    @click.option('--env', type=click.Choice(['cat', 'bat'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'hat'])
    _tm.obs(36, (result.stderr, result.exit_code, result.output))
    _tm.obs(37, ())

def test_c020():

    @click.command()
    @click.argument('env', type=click.Choice(['deploy', 'develop'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['develp'])
    _tm.obs(38, (result.stderr, result.exit_code, result.output))
    _tm.obs(39, ())

def test_c021():
    choice = click.Choice(['foo'], suggest=True)
    _tm.obs(40, (choice.suggest,))
    _tm.obs(41, ())

def test_c022():
    choice = click.Choice(['abcdef', 'ghijkl'], suggest=True)
    msg = choice.get_invalid_choice_message('', ctx=None)
    _tm.obs(42, (msg,))
    _tm.obs(43, ())

def test_c023():
    choice = click.Choice(['hello'], suggest=True)
    _tm.obs(44, (choice.get_invalid_choice_message('hxllo', ctx=None),))
    _tm.obs(45, ())

def test_c024():
    choice = click.Choice(['omega', 'alpha'], suggest=True)
    _tm.obs(46, (choice.get_invalid_choice_message('alxa', ctx=None),))
    _tm.obs(47, ())

def test_c025():
    choice = click.Choice(['abcdef', 'abxxxx'], suggest=True)
    _tm.obs(48, (choice.get_invalid_choice_message('abcdxy', ctx=None),))
    _tm.obs(49, ())

def test_c026():
    choice = click.Choice(["it's", 'xyz'], suggest=True)
    _tm.obs(50, (choice.get_invalid_choice_message('its', ctx=None),))
    _tm.obs(51, ())

def test_c027():
    choice = click.Choice(['a', 'A'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('b', ctx=None)
    _tm.obs(52, (msg,))
    _tm.obs(53, ())

def test_c028():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['apply', 'dry-run-now'], suggest=True)
    _tm.obs(54, (choice.get_invalid_choice_message('dry_run_nw', ctx=ctx),))
    _tm.obs(55, ())

def test_c029():
    _tm.obs(56, (click.Choice(['develop', 'deploy']).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=False).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=True).to_info_dict()))
    _tm.obs(57, ())

def test_c030(monkeypatch):
    import gettext
    import click.types
    calls: list[str] = []

    def fake_gettext(message: str) -> str:
        calls.append(message)
        return f'[i18n]{message}'
    monkeypatch.setattr(click.types, '_', fake_gettext)
    monkeypatch.setattr(gettext, 'gettext', fake_gettext)
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    _tm.obs(58, (msg, calls))
    _tm.obs(59, ())

def test_c031():
    choice = click.Choice(['stage', 'staging'], suggest=True)
    _tm.obs(60, (choice.get_invalid_choice_message('stagng', ctx=None),))
    _tm.obs(61, ())

def test_c032():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry_run', 'apply'], suggest=True)
    _tm.obs(62, (choice.get_invalid_choice_message('dry_rn', ctx=ctx),))
    _tm.obs(63, ())
import io
import pytest
import click
from click.testing import CliRunner

def test_c033():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=None)
    _tm.obs(64, (buf.getvalue(),))
    _tm.obs(65, ())

def test_c034():
    buf = io.StringIO()
    click.secho('abc', file=buf, max_width=None)
    _tm.obs(66, (buf.getvalue(),))
    _tm.obs(67, ())

def test_c035():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=None)
    _tm.obs(68, (buf.getvalue(),))
    _tm.obs(69, ())

def test_c036():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=None)
    _tm.obs(70, (buf.getvalue(),))
    _tm.obs(71, ())

def test_c037():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(72, (buf.getvalue(),))
    _tm.obs(73, ())

def test_c038():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    _tm.obs(74, (buf.getvalue(),))
    _tm.obs(75, ())

def test_c039():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=3)
    _tm.obs(76, (buf.getvalue(),))
    _tm.obs(77, ())

def test_c040():
    buf = io.StringIO()
    click.echo('abcdefghijk', file=buf, max_width=10)
    _tm.obs(78, (buf.getvalue(),))
    _tm.obs(79, ())

def test_c041():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=4)
    _tm.obs(80, (buf.getvalue(),))
    _tm.obs(81, ())

def test_c042():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=7)
    _tm.obs(82, (buf.getvalue(),))
    _tm.obs(83, ())

def test_c043():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='green'), file=buf, max_width=10, color=True)
    _tm.obs(84, (buf.getvalue(),))
    _tm.obs(85, ())

def test_c044():
    buf = io.StringIO()
    click.echo(click.style('abcdefghij', fg='green'), file=buf, max_width=10, color=True)
    _tm.obs(86, (buf.getvalue(),))
    _tm.obs(87, ())

def test_c045():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='red'), file=buf, max_width=6, color=True)
    _tm.obs(88, (buf.getvalue(),))
    _tm.obs(89, ())

def test_c046():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(90, (buf.getvalue(),))
    _tm.obs(91, ())

def test_c047():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n0123456789abcdefghij', file=buf, max_width=10)
    _tm.obs(92, (buf.getvalue(),))
    _tm.obs(93, ())

def test_c048():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    _tm.obs(94, (buf.getvalue(),))
    _tm.obs(95, ())

def test_c049():
    buf = io.StringIO()
    click.echo('ab\nabcdefghijklmnopqrst\ncd', file=buf, max_width=10)
    _tm.obs(96, (buf.getvalue(),))
    _tm.obs(97, ())

def test_c050():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n', file=buf, max_width=10)
    _tm.obs(98, (buf.getvalue(),))
    _tm.obs(99, ())

def test_c051():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10)
    _tm.obs(100, (buf.getvalue(),))
    _tm.obs(101, ())

def test_c052():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10, nl=False)
    _tm.obs(102, (buf.getvalue(),))
    _tm.obs(103, ())

def test_c053():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=3)
    _tm.obs(104, (buf.getvalue(),))
    _tm.obs(105, ())

def test_c054():
    buf = io.StringIO()
    click.echo('abcdefghij\nabcdefghijk', file=buf, max_width=10)
    _tm.obs(106, (buf.getvalue(),))
    _tm.obs(107, ())

def test_c055():
    buf = io.StringIO()
    click.echo(12345678901234567890, file=buf, max_width=10)
    _tm.obs(108, (buf.getvalue(),))
    _tm.obs(109, ())

def test_c056():
    buf = io.StringIO()
    click.echo(1234567890, file=buf, max_width=10)
    _tm.obs(110, (buf.getvalue(),))
    _tm.obs(111, ())

def test_c057():
    buf = io.BytesIO()
    click.echo(b'abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(112, (buf.getvalue(),))
    _tm.obs(113, ())

def test_c058():
    buf = io.BytesIO()
    click.echo(bytearray(b'abcdefghijklmnopqrst'), file=buf, max_width=10)
    _tm.obs(114, (buf.getvalue(),))
    _tm.obs(115, ())

def test_c059():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', fg='green', file=buf, max_width=10, color=True)
    _tm.obs(116, (buf.getvalue(),))
    _tm.obs(117, ())

def test_c060():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(118, (buf.getvalue(),))
    _tm.obs(119, ())

def test_c061():
    buf = io.StringIO()
    result = click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    _tm.obs(120, (result,))
    _tm.obs(121, ())

def test_c062():
    buf = io.StringIO()
    click.secho('abcdefghij', fg='green', file=buf, max_width=10, color=True)
    _tm.obs(122, (buf.getvalue(),))
    _tm.obs(123, ())

def test_c063(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=10)
    result = runner.invoke(cli, [])
    _tm.obs(124, (result.exit_code, result.output))
    _tm.obs(125, ())

def test_c064(runner):

    @click.command()
    def cli():
        click.secho('abcdefghijklmnopqrst', fg='green', max_width=10)
    result = runner.invoke(cli, [])
    _tm.obs(126, (result.exit_code, result.output))
    _tm.obs(127, ())

def test_c065(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=None)
    result = runner.invoke(cli, [])
    _tm.obs(128, (result.exit_code, result.output))
    _tm.obs(129, ())

def test_c066():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    _tm.obs(130, (buf.getvalue(),))
    _tm.obs(131, ())

def test_c067():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=6, color=True)
    _tm.obs(132, (buf.getvalue(),))
    _tm.obs(133, ())

def test_c068():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=False)
    _tm.obs(134, (buf.getvalue(),))
    _tm.obs(135, ())

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c069(width):
    buf = io.StringIO()
    with _tm.raises(136):
        click.echo('abcdef', file=buf, max_width=width)
    _tm.obs(137, (buf.getvalue(),))
    _tm.obs(138, ())

def test_c070():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r\nxy', file=buf, max_width=10)
    _tm.obs(139, (buf.getvalue(),))
    _tm.obs(140, ())

def test_c071():
    buf = io.StringIO()
    click.echo('abcdefghij\r\nx', file=buf, max_width=10)
    _tm.obs(141, (buf.getvalue(),))
    _tm.obs(142, ())

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c072(width):
    buf = io.StringIO()
    with _tm.raises(143):
        click.secho('abcdef', fg='green', file=buf, max_width=width, color=True)
    _tm.obs(144, (buf.getvalue(),))
    _tm.obs(145, ())

def test_c073():
    buf = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf, max_width=3, color=True)
    _tm.obs(146, (buf.getvalue(),))
    buf_plain = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf_plain, max_width=3, color=False)
    _tm.obs(147, (buf_plain.getvalue(),))
    buf_exact = io.StringIO()
    click.echo(click.style('abc', fg='green'), file=buf_exact, max_width=3, color=True)
    _tm.obs(148, (buf_exact.getvalue(),))
    _tm.obs(149, ())

def test_c074():
    s = click.style('abc', fg='red') + 'defghijklmnop'
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    _tm.obs(150, (buf.getvalue(),))
    _tm.obs(151, ())

def test_c075():
    _tm.obs(152, (click.echo.__doc__, click.secho.__doc__))
    _tm.obs(153, ())

def test_c076():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r', file=buf, max_width=8)
    _tm.obs(154, (buf.getvalue(),))
    _tm.obs(155, ())

def test_c077():
    buf = io.StringIO()
    click.echo('abcdefgh\rij', file=buf, max_width=8)
    _tm.obs(156, (buf.getvalue(),))
    _tm.obs(157, ())

def test_c078():
    buf = io.StringIO()
    click.echo('\x1b[2Kabcdefghij', file=buf, max_width=6, color=True)
    _tm.obs(158, (buf.getvalue(),))
    _tm.obs(159, ())

def test_c079():
    buf = io.StringIO()
    click.echo('héllo wörld', file=buf, max_width=8)
    _tm.obs(160, (buf.getvalue(),))
    buf = io.StringIO()
    click.echo('ééééé', file=buf, max_width=5)
    _tm.obs(161, (buf.getvalue(),))
    _tm.obs(162, ())
