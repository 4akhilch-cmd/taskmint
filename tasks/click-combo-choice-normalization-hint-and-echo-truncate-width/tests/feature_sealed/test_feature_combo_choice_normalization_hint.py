import _taskmint_obs as _tm
import pytest
import click
from click.testing import CliRunner

def test_c001():
    choice = click.Choice(['foo', 'bar'])
    with _tm.raises(0):
        _tm.obs(1, (choice.suggest,))
    _tm.obs(2, ())

def test_c002():
    choice = click.Choice(['foo', 'bar'], suggest=False)
    with _tm.raises(3):
        _tm.obs(4, (choice.get_invalid_choice_message('baz', ctx=None),))
    _tm.obs(5, ())

def test_c003():
    choice = click.Choice(['develop', 'deploy'], suggest=False)
    msg = choice.get_invalid_choice_message('develp', ctx=None)
    with _tm.raises(6):
        _tm.obs(7, (msg,))
    _tm.obs(8, ())

def test_c004():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=False))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    with _tm.raises(9):
        _tm.obs(10, (result.exit_code, result.output))
    _tm.obs(11, ())

def test_c005():
    choice = click.Choice(['develop', 'deploy'], suggest=True)
    with _tm.raises(12):
        _tm.obs(13, (choice.get_invalid_choice_message('devalop', ctx=None),))
    _tm.obs(14, ())

def test_c006():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    with _tm.raises(15):
        _tm.obs(16, (choice.get_invalid_choice_message('fooo', ctx=None),))
    _tm.obs(17, ())

def test_c007():
    choice = click.Choice(['bar', 'foo'], suggest=True)
    with _tm.raises(18):
        _tm.obs(19, (choice.get_invalid_choice_message('fo', ctx=None),))
    _tm.obs(20, ())

def test_c008():
    choice = click.Choice(['abc', 'acb'], suggest=True)
    msg = choice.get_invalid_choice_message('bac', ctx=None)
    with _tm.raises(21):
        _tm.obs(22, (msg,))
    _tm.obs(23, ())

def test_c009():
    choice = click.Choice(['beta', 'alpha'], suggest=True)
    with _tm.raises(24):
        _tm.obs(25, (choice.get_invalid_choice_message('alph', ctx=None),))
    _tm.obs(26, ())

def test_c010():
    choice = click.Choice(['alpha', 'beta'], suggest=True)
    with _tm.raises(27):
        _tm.obs(28, (choice.get_invalid_choice_message('alpa', ctx=None),))
    _tm.obs(29, ())

def test_c011():
    choice = click.Choice(['destroy', 'deploy', 'develop'], suggest=True)
    with _tm.raises(30):
        _tm.obs(31, (choice.get_invalid_choice_message('develp', ctx=None),))
    _tm.obs(32, ())

def test_c012():
    choice = click.Choice(['cat', 'bat'], suggest=True)
    msg = choice.get_invalid_choice_message('hat', ctx=None)
    with _tm.raises(33):
        _tm.obs(34, (msg,))
    _tm.obs(35, ())

def test_c013():
    choice = click.Choice(['abcd', 'abce'], suggest=True)
    msg = choice.get_invalid_choice_message('abxy', ctx=None)
    with _tm.raises(36):
        _tm.obs(37, (msg,))
    _tm.obs(38, ())

def test_c014():
    choice = click.Choice(['abcdef', 'zzzzzz'], suggest=True)
    msg = choice.get_invalid_choice_message('abcxyz', ctx=None)
    with _tm.raises(39):
        _tm.obs(40, (msg,))
    _tm.obs(41, ())

def test_c015():
    choice = click.Choice(['foo', 'bar'], suggest=True)
    msg = choice.get_invalid_choice_message('quux', ctx=None)
    with _tm.raises(42):
        _tm.obs(43, (msg,))
    _tm.obs(44, ())

def test_c016():
    choice = click.Choice(['develop', 'deploy'], case_sensitive=False, suggest=True)
    with _tm.raises(45):
        _tm.obs(46, (choice.get_invalid_choice_message('DEVELP', ctx=None),))
    _tm.obs(47, ())

def test_c017():
    choice = click.Choice(['Bar', 'Foo'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('FOOO', ctx=None)
    with _tm.raises(48):
        _tm.obs(49, (msg,))
    _tm.obs(50, ())

def test_c018():

    @click.command()
    @click.option('--env', type=click.Choice(['develop', 'deploy'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'develp'])
    with _tm.raises(51):
        _tm.obs(52, (result.stderr, result.exit_code, result.output))
    _tm.obs(53, ())

def test_c019():

    @click.command()
    @click.option('--env', type=click.Choice(['cat', 'bat'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['--env', 'hat'])
    with _tm.raises(54):
        _tm.obs(55, (result.stderr, result.exit_code, result.output))
    _tm.obs(56, ())

def test_c020():

    @click.command()
    @click.argument('env', type=click.Choice(['deploy', 'develop'], suggest=True))
    def cli(env):
        pass
    result = CliRunner().invoke(cli, ['develp'])
    with _tm.raises(57):
        _tm.obs(58, (result.stderr, result.exit_code, result.output))
    _tm.obs(59, ())

def test_c021():
    choice = click.Choice(['foo'], suggest=True)
    with _tm.raises(60):
        _tm.obs(61, (choice.suggest,))
    _tm.obs(62, ())

def test_c022():
    choice = click.Choice(['abcdef', 'ghijkl'], suggest=True)
    msg = choice.get_invalid_choice_message('', ctx=None)
    with _tm.raises(63):
        _tm.obs(64, (msg,))
    _tm.obs(65, ())

def test_c023():
    choice = click.Choice(['hello'], suggest=True)
    with _tm.raises(66):
        _tm.obs(67, (choice.get_invalid_choice_message('hxllo', ctx=None),))
    _tm.obs(68, ())

def test_c024():
    choice = click.Choice(['omega', 'alpha'], suggest=True)
    with _tm.raises(69):
        _tm.obs(70, (choice.get_invalid_choice_message('alxa', ctx=None),))
    _tm.obs(71, ())

def test_c025():
    choice = click.Choice(['abcdef', 'abxxxx'], suggest=True)
    with _tm.raises(72):
        _tm.obs(73, (choice.get_invalid_choice_message('abcdxy', ctx=None),))
    _tm.obs(74, ())

def test_c026():
    choice = click.Choice(["it's", 'xyz'], suggest=True)
    with _tm.raises(75):
        _tm.obs(76, (choice.get_invalid_choice_message('its', ctx=None),))
    _tm.obs(77, ())

def test_c027():
    choice = click.Choice(['a', 'A'], case_sensitive=False, suggest=True)
    msg = choice.get_invalid_choice_message('b', ctx=None)
    with _tm.raises(78):
        _tm.obs(79, (msg,))
    _tm.obs(80, ())

def test_c028():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['apply', 'dry-run-now'], suggest=True)
    with _tm.raises(81):
        _tm.obs(82, (choice.get_invalid_choice_message('dry_run_nw', ctx=ctx),))
    _tm.obs(83, ())

def test_c029():
    with _tm.raises(84):
        _tm.obs(85, (click.Choice(['develop', 'deploy']).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=False).to_info_dict(), click.Choice(['develop', 'deploy'], suggest=True).to_info_dict()))
    _tm.obs(86, ())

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
    with _tm.raises(87):
        _tm.obs(88, (msg, calls))
    _tm.obs(89, ())

def test_c031():
    choice = click.Choice(['stage', 'staging'], suggest=True)
    with _tm.raises(90):
        _tm.obs(91, (choice.get_invalid_choice_message('stagng', ctx=None),))
    _tm.obs(92, ())

def test_c032():
    cmd = click.Command('cli')
    ctx = click.Context(cmd, token_normalize_func=lambda s: s.replace('_', '-'))
    choice = click.Choice(['dry_run', 'apply'], suggest=True)
    with _tm.raises(93):
        _tm.obs(94, (choice.get_invalid_choice_message('dry_rn', ctx=ctx),))
    _tm.obs(95, ())
import io
import pytest
import click
from click.testing import CliRunner

def test_c033():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=None)
    with _tm.raises(96):
        _tm.obs(97, (buf.getvalue(),))
    _tm.obs(98, ())

def test_c034():
    buf = io.StringIO()
    click.secho('abc', file=buf, max_width=None)
    with _tm.raises(99):
        _tm.obs(100, (buf.getvalue(),))
    _tm.obs(101, ())

def test_c035():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=None)
    with _tm.raises(102):
        _tm.obs(103, (buf.getvalue(),))
    _tm.obs(104, ())

def test_c036():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=None)
    with _tm.raises(105):
        _tm.obs(106, (buf.getvalue(),))
    _tm.obs(107, ())

def test_c037():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(108):
        _tm.obs(109, (buf.getvalue(),))
    _tm.obs(110, ())

def test_c038():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    with _tm.raises(111):
        _tm.obs(112, (buf.getvalue(),))
    _tm.obs(113, ())

def test_c039():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=3)
    with _tm.raises(114):
        _tm.obs(115, (buf.getvalue(),))
    _tm.obs(116, ())

def test_c040():
    buf = io.StringIO()
    click.echo('abcdefghijk', file=buf, max_width=10)
    with _tm.raises(117):
        _tm.obs(118, (buf.getvalue(),))
    _tm.obs(119, ())

def test_c041():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=4)
    with _tm.raises(120):
        _tm.obs(121, (buf.getvalue(),))
    _tm.obs(122, ())

def test_c042():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=7)
    with _tm.raises(123):
        _tm.obs(124, (buf.getvalue(),))
    _tm.obs(125, ())

def test_c043():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='green'), file=buf, max_width=10, color=True)
    with _tm.raises(126):
        _tm.obs(127, (buf.getvalue(),))
    _tm.obs(128, ())

def test_c044():
    buf = io.StringIO()
    click.echo(click.style('abcdefghij', fg='green'), file=buf, max_width=10, color=True)
    with _tm.raises(129):
        _tm.obs(130, (buf.getvalue(),))
    _tm.obs(131, ())

def test_c045():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='red'), file=buf, max_width=6, color=True)
    with _tm.raises(132):
        _tm.obs(133, (buf.getvalue(),))
    _tm.obs(134, ())

def test_c046():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(135):
        _tm.obs(136, (buf.getvalue(),))
    _tm.obs(137, ())

def test_c047():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n0123456789abcdefghij', file=buf, max_width=10)
    with _tm.raises(138):
        _tm.obs(139, (buf.getvalue(),))
    _tm.obs(140, ())

def test_c048():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    with _tm.raises(141):
        _tm.obs(142, (buf.getvalue(),))
    _tm.obs(143, ())

def test_c049():
    buf = io.StringIO()
    click.echo('ab\nabcdefghijklmnopqrst\ncd', file=buf, max_width=10)
    with _tm.raises(144):
        _tm.obs(145, (buf.getvalue(),))
    _tm.obs(146, ())

def test_c050():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n', file=buf, max_width=10)
    with _tm.raises(147):
        _tm.obs(148, (buf.getvalue(),))
    _tm.obs(149, ())

def test_c051():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10)
    with _tm.raises(150):
        _tm.obs(151, (buf.getvalue(),))
    _tm.obs(152, ())

def test_c052():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10, nl=False)
    with _tm.raises(153):
        _tm.obs(154, (buf.getvalue(),))
    _tm.obs(155, ())

def test_c053():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=3)
    with _tm.raises(156):
        _tm.obs(157, (buf.getvalue(),))
    _tm.obs(158, ())

def test_c054():
    buf = io.StringIO()
    click.echo('abcdefghij\nabcdefghijk', file=buf, max_width=10)
    with _tm.raises(159):
        _tm.obs(160, (buf.getvalue(),))
    _tm.obs(161, ())

def test_c055():
    buf = io.StringIO()
    click.echo(12345678901234567890, file=buf, max_width=10)
    with _tm.raises(162):
        _tm.obs(163, (buf.getvalue(),))
    _tm.obs(164, ())

def test_c056():
    buf = io.StringIO()
    click.echo(1234567890, file=buf, max_width=10)
    with _tm.raises(165):
        _tm.obs(166, (buf.getvalue(),))
    _tm.obs(167, ())

def test_c057():
    buf = io.BytesIO()
    click.echo(b'abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(168):
        _tm.obs(169, (buf.getvalue(),))
    _tm.obs(170, ())

def test_c058():
    buf = io.BytesIO()
    click.echo(bytearray(b'abcdefghijklmnopqrst'), file=buf, max_width=10)
    with _tm.raises(171):
        _tm.obs(172, (buf.getvalue(),))
    _tm.obs(173, ())

def test_c059():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', fg='green', file=buf, max_width=10, color=True)
    with _tm.raises(174):
        _tm.obs(175, (buf.getvalue(),))
    _tm.obs(176, ())

def test_c060():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(177):
        _tm.obs(178, (buf.getvalue(),))
    _tm.obs(179, ())

def test_c061():
    buf = io.StringIO()
    result = click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(180):
        _tm.obs(181, (result,))
    _tm.obs(182, ())

def test_c062():
    buf = io.StringIO()
    click.secho('abcdefghij', fg='green', file=buf, max_width=10, color=True)
    with _tm.raises(183):
        _tm.obs(184, (buf.getvalue(),))
    _tm.obs(185, ())

def test_c063(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=10)
    result = runner.invoke(cli, [])
    with _tm.raises(186):
        _tm.obs(187, (result.exit_code, result.output))
    _tm.obs(188, ())

def test_c064(runner):

    @click.command()
    def cli():
        click.secho('abcdefghijklmnopqrst', fg='green', max_width=10)
    result = runner.invoke(cli, [])
    with _tm.raises(189):
        _tm.obs(190, (result.exit_code, result.output))
    _tm.obs(191, ())

def test_c065(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=None)
    result = runner.invoke(cli, [])
    with _tm.raises(192):
        _tm.obs(193, (result.exit_code, result.output))
    _tm.obs(194, ())

def test_c066():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    with _tm.raises(195):
        _tm.obs(196, (buf.getvalue(),))
    _tm.obs(197, ())

def test_c067():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=6, color=True)
    with _tm.raises(198):
        _tm.obs(199, (buf.getvalue(),))
    _tm.obs(200, ())

def test_c068():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=False)
    with _tm.raises(201):
        _tm.obs(202, (buf.getvalue(),))
    _tm.obs(203, ())

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c069(width):
    buf = io.StringIO()
    with _tm.raises(204):
        _tm.obs(205, (click.echo('abcdef', file=buf, max_width=width),))
    with _tm.raises(206):
        _tm.obs(207, (buf.getvalue(),))
    _tm.obs(208, ())

def test_c070():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r\nxy', file=buf, max_width=10)
    with _tm.raises(209):
        _tm.obs(210, (buf.getvalue(),))
    _tm.obs(211, ())

def test_c071():
    buf = io.StringIO()
    click.echo('abcdefghij\r\nx', file=buf, max_width=10)
    with _tm.raises(212):
        _tm.obs(213, (buf.getvalue(),))
    _tm.obs(214, ())

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c072(width):
    buf = io.StringIO()
    with _tm.raises(215):
        _tm.obs(216, (click.secho('abcdef', fg='green', file=buf, max_width=width, color=True),))
    with _tm.raises(217):
        _tm.obs(218, (buf.getvalue(),))
    _tm.obs(219, ())

def test_c073():
    buf = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf, max_width=3, color=True)
    with _tm.raises(220):
        _tm.obs(221, (buf.getvalue(),))
    buf_plain = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf_plain, max_width=3, color=False)
    with _tm.raises(222):
        _tm.obs(223, (buf_plain.getvalue(),))
    buf_exact = io.StringIO()
    click.echo(click.style('abc', fg='green'), file=buf_exact, max_width=3, color=True)
    with _tm.raises(224):
        _tm.obs(225, (buf_exact.getvalue(),))
    _tm.obs(226, ())

def test_c074():
    s = click.style('abc', fg='red') + 'defghijklmnop'
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    with _tm.raises(227):
        _tm.obs(228, (buf.getvalue(),))
    _tm.obs(229, ())

def test_c075():
    with _tm.raises(230):
        _tm.obs(231, (click.echo.__doc__, click.secho.__doc__))
    _tm.obs(232, ())

def test_c076():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r', file=buf, max_width=8)
    with _tm.raises(233):
        _tm.obs(234, (buf.getvalue(),))
    _tm.obs(235, ())

def test_c077():
    buf = io.StringIO()
    click.echo('abcdefgh\rij', file=buf, max_width=8)
    with _tm.raises(236):
        _tm.obs(237, (buf.getvalue(),))
    _tm.obs(238, ())

def test_c078():
    buf = io.StringIO()
    click.echo('\x1b[2Kabcdefghij', file=buf, max_width=6, color=True)
    with _tm.raises(239):
        _tm.obs(240, (buf.getvalue(),))
    _tm.obs(241, ())

def test_c079():
    buf = io.StringIO()
    click.echo('héllo wörld', file=buf, max_width=8)
    with _tm.raises(242):
        _tm.obs(243, (buf.getvalue(),))
    buf = io.StringIO()
    click.echo('ééééé', file=buf, max_width=5)
    with _tm.raises(244):
        _tm.obs(245, (buf.getvalue(),))
    _tm.obs(246, ())
