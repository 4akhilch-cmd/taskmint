import _taskmint_obs as _tm
import os
import pytest
import click
from click.testing import CliRunner

def test_c001(monkeypatch):
    monkeypatch.setenv('HOST_R1_ISO', 'x')
    runner = CliRunner()
    with runner.isolation(env_reset=False):
        with _tm.raises(0):
            _tm.obs(1, (os.environ,))
    with runner.isolation(env_reset=True):
        with _tm.raises(2):
            _tm.obs(3, (os.environ,))
    _tm.obs(4, ())

def test_c002(monkeypatch):
    monkeypatch.setenv('HOST_R2_ISO', 'kept')
    runner = CliRunner(env={'R2_SET': 's'})
    with runner.isolation(env_reset=False):
        with _tm.raises(5):
            _tm.obs(6, (os.environ,))
    with runner.isolation():
        with _tm.raises(7):
            _tm.obs(8, (os.environ,))
    _tm.obs(9, ())

def test_c003(monkeypatch):
    monkeypatch.setenv('HOST_R3_A', '1')
    runner = CliRunner(env={'BASE': 'b', 'GONE': None})
    with runner.isolation(env={'EXTRA': 'e', 'BASE': 'b2'}, env_reset=True):
        with _tm.raises(10):
            _tm.obs(11, (dict(os.environ),))
    _tm.obs(12, ())

def test_c004(monkeypatch):
    monkeypatch.setenv('HOST_R3_B', 'keep')
    before = dict(os.environ)
    runner = CliRunner()
    with runner.isolation(env={'TMP_R3': 't'}, env_reset=True):
        os.environ['ADDED_INSIDE'] = 'z'
    assert dict(os.environ) == before
    _tm.obs(13, ())

def test_c005(monkeypatch):
    monkeypatch.setenv('HOST_R5_ANY', 'h')
    runner = CliRunner(env={'ONLY': '1'})

    @click.command()
    def cli():
        click.echo(','.join(sorted(os.environ)))
    res = runner.invoke(cli, env_reset=True)
    with _tm.raises(14):
        _tm.obs(15, (res.exit_code, res.output))
    _tm.obs(16, ())

def test_c006(monkeypatch):
    monkeypatch.setenv('TEST_R1_HOST', 'present')

    @click.command()
    def cli():
        click.echo(f"TEST_R1_HOST={os.environ.get('TEST_R1_HOST', 'unset')}")
    runner = CliRunner()
    result_false = runner.invoke(cli, env_reset=False)
    with _tm.raises(17):
        _tm.obs(18, (result_false.exit_code, result_false.output))
    result_true = runner.invoke(cli, env_reset=True)
    with _tm.raises(19):
        _tm.obs(20, (result_true.exit_code, result_true.output))
    _tm.obs(21, ())

def test_c007(monkeypatch):
    monkeypatch.setenv('TEST_R2_INVOKE_VAR', 'inherited_val')

    @click.command()
    def cli():
        click.echo(os.environ.get('TEST_R2_INVOKE_VAR', 'unset'))
    runner = CliRunner()
    res_default = runner.invoke(cli)
    with _tm.raises(22):
        _tm.obs(23, (res_default.exit_code, res_default.output))
    res_explicit = runner.invoke(cli, env_reset=False)
    with _tm.raises(24):
        _tm.obs(25, (res_explicit.exit_code, res_explicit.output))
    _tm.obs(26, ())

def test_c008(monkeypatch):
    monkeypatch.setenv('HOST_SECRET_R4', 'should_not_see')
    runner = CliRunner(env={'RUNNER_SETTING': 'runner_ok'})

    @click.command()
    def cli():
        click.echo(f"RUNNER={os.environ.get('RUNNER_SETTING', 'unset')}")
        click.echo(f"INVOKE={os.environ.get('INVOKE_SETTING', 'unset')}")
        click.echo(f"HOST={os.environ.get('HOST_SECRET_R4', 'unset')}")
    result = runner.invoke(cli, env={'INVOKE_SETTING': 'invoke_ok'}, env_reset=True)
    with _tm.raises(27):
        _tm.obs(28, (result.exit_code, result.output))
    _tm.obs(29, ())

def test_c009(monkeypatch):
    monkeypatch.setenv('HOST_VAR_INVOKE', 'host_val')
    runner = CliRunner(env={'VAR_A': 'base_a', 'VAR_B': 'base_b'})

    @click.command()
    def cli():
        click.echo(f"VAR_A={os.environ.get('VAR_A')}")
        click.echo(f"VAR_B={os.environ.get('VAR_B')}")
        click.echo(f"HOST={os.environ.get('HOST_VAR_INVOKE', 'unset')}")
    res = runner.invoke(cli, env={'VAR_A': 'custom_a'}, env_reset=True)
    with _tm.raises(30):
        _tm.obs(31, (res.exit_code, res.output))
    _tm.obs(32, ())

def test_c010(monkeypatch):
    monkeypatch.setenv('SECRET_API_KEY', 'super_secret_123')

    @click.command()
    def cli():
        key = os.environ.get('SECRET_API_KEY')
        click.echo(f"KEY={('found' if key else 'not_found')}")
    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    with _tm.raises(33):
        _tm.obs(34, (result.exit_code, result.output))
    _tm.obs(35, ())

def test_c011(monkeypatch):
    monkeypatch.setenv('PRESERVED_HOST_VAR', 'original_state')

    @click.command()
    def cli():
        _tm.obs(36, (os.environ,))
        click.echo('inside_cli')
    runner = CliRunner()
    result = runner.invoke(cli, env={'TEMP_CLI_VAR': 'temp_val'}, env_reset=True)
    with _tm.raises(37):
        _tm.obs(38, (os.environ, result.exit_code, result.output))
    _tm.obs(39, ())

def test_c012(monkeypatch):
    monkeypatch.setenv('CRASH_TEST_VAR', 'must_be_restored')

    @click.command()
    def cli():
        _tm.obs(40, (os.environ,))
        raise RuntimeError('simulated failure')
    runner = CliRunner()
    result = runner.invoke(cli, env_reset=True)
    assert isinstance(result.exception, RuntimeError)
    with _tm.raises(41):
        _tm.obs(42, (str(result.exception), os.environ))
    _tm.obs(43, ())

def test_c013(monkeypatch):
    monkeypatch.setenv('HOST_EXISTING', 'original_value')

    @click.command()
    def cli():
        os.environ['HOST_EXISTING'] = 'modified_inside_cli'
        os.environ['NEWLY_ADDED'] = 'added_inside_cli'
    runner = CliRunner()
    res = runner.invoke(cli, env_reset=True)
    with _tm.raises(44):
        _tm.obs(45, (os.environ, res.exit_code, res.output))
    _tm.obs(46, ())

def test_c014(monkeypatch):
    import sys
    monkeypatch.setenv('HOST_VAR', 'secret')
    before = dict(os.environ)

    @click.command()
    def cli():
        os.environ['LEAK'] = 'x'
        sys.exit(3)
    res = CliRunner().invoke(cli, env={'CUSTOM_VAR': 'v'}, env_reset=True)
    with _tm.raises(47):
        _tm.obs(48, (res.exit_code, res.output))
    assert dict(os.environ) == before
    _tm.obs(49, ())

def test_c015(monkeypatch):
    monkeypatch.setenv('HOST_VAR', 'secret')

    @click.command()
    def cli():
        click.echo(','.join(sorted((k for k in os.environ if k in ('A', 'B', 'HOST_VAR')))))
    res = CliRunner(env={'A': '1', 'B': '2'}).invoke(cli, env={'B': None}, env_reset=True)
    with _tm.raises(50):
        _tm.obs(51, (res.exit_code, res.output))
    _tm.obs(52, ())

def test_c016(monkeypatch):
    import subprocess
    import sys
    monkeypatch.setenv('SUBPROC_HOST', 'leak')
    monkeypatch.delenv('SUBPROC_SET', raising=False)
    probe = "import os; print(os.environ.get('SUBPROC_HOST', 'unset'), os.environ.get('SUBPROC_SET', 'unset'))"

    @click.command()
    def cli():
        proc = subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True, check=True)
        click.echo(proc.stdout.strip())
    res = CliRunner().invoke(cli, env={'SUBPROC_SET': 'yes'}, env_reset=True)
    with _tm.raises(53):
        _tm.obs(54, (res.exit_code, res.output))
    after = subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True, check=True)
    with _tm.raises(55):
        _tm.obs(56, (after.stdout.strip(),))
    _tm.obs(57, ())

def test_c017(monkeypatch):
    monkeypatch.setenv('HOST_UNCAUGHT_R6', 'original')
    before = dict(os.environ)

    @click.command()
    def cli():
        _tm.obs(58, (os.environ,))
        os.environ['LEAK_UNCAUGHT'] = 'dirty'
        raise RuntimeError('boom')
    runner = CliRunner()
    with _tm.raises(59):
        _tm.obs(60, (runner.invoke(cli, env={'TEMP_UNCAUGHT': 'tmp'}, catch_exceptions=False, env_reset=True),))
    assert dict(os.environ) == before
    _tm.obs(61, ())
import io
import pytest
import click
from click.testing import CliRunner

def test_c018():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=None)
    with _tm.raises(62):
        _tm.obs(63, (buf.getvalue(),))
    _tm.obs(64, ())

def test_c019():
    buf = io.StringIO()
    click.secho('abc', file=buf, max_width=None)
    with _tm.raises(65):
        _tm.obs(66, (buf.getvalue(),))
    _tm.obs(67, ())

def test_c020():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=None)
    with _tm.raises(68):
        _tm.obs(69, (buf.getvalue(),))
    _tm.obs(70, ())

def test_c021():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=None)
    with _tm.raises(71):
        _tm.obs(72, (buf.getvalue(),))
    _tm.obs(73, ())

def test_c022():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(74):
        _tm.obs(75, (buf.getvalue(),))
    _tm.obs(76, ())

def test_c023():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    with _tm.raises(77):
        _tm.obs(78, (buf.getvalue(),))
    _tm.obs(79, ())

def test_c024():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=3)
    with _tm.raises(80):
        _tm.obs(81, (buf.getvalue(),))
    _tm.obs(82, ())

def test_c025():
    buf = io.StringIO()
    click.echo('abcdefghijk', file=buf, max_width=10)
    with _tm.raises(83):
        _tm.obs(84, (buf.getvalue(),))
    _tm.obs(85, ())

def test_c026():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=4)
    with _tm.raises(86):
        _tm.obs(87, (buf.getvalue(),))
    _tm.obs(88, ())

def test_c027():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst', file=buf, max_width=7)
    with _tm.raises(89):
        _tm.obs(90, (buf.getvalue(),))
    _tm.obs(91, ())

def test_c028():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='green'), file=buf, max_width=10, color=True)
    with _tm.raises(92):
        _tm.obs(93, (buf.getvalue(),))
    _tm.obs(94, ())

def test_c029():
    buf = io.StringIO()
    click.echo(click.style('abcdefghij', fg='green'), file=buf, max_width=10, color=True)
    with _tm.raises(95):
        _tm.obs(96, (buf.getvalue(),))
    _tm.obs(97, ())

def test_c030():
    buf = io.StringIO()
    click.echo(click.style('abcdefghijklmnopqrst', fg='red'), file=buf, max_width=6, color=True)
    with _tm.raises(98):
        _tm.obs(99, (buf.getvalue(),))
    _tm.obs(100, ())

def test_c031():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(101):
        _tm.obs(102, (buf.getvalue(),))
    _tm.obs(103, ())

def test_c032():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n0123456789abcdefghij', file=buf, max_width=10)
    with _tm.raises(104):
        _tm.obs(105, (buf.getvalue(),))
    _tm.obs(106, ())

def test_c033():
    buf = io.StringIO()
    click.echo('one\nabcdefghijklmnopqrst', file=buf, max_width=10, nl=False)
    with _tm.raises(107):
        _tm.obs(108, (buf.getvalue(),))
    _tm.obs(109, ())

def test_c034():
    buf = io.StringIO()
    click.echo('ab\nabcdefghijklmnopqrst\ncd', file=buf, max_width=10)
    with _tm.raises(110):
        _tm.obs(111, (buf.getvalue(),))
    _tm.obs(112, ())

def test_c035():
    buf = io.StringIO()
    click.echo('abcdefghijklmnopqrst\n', file=buf, max_width=10)
    with _tm.raises(113):
        _tm.obs(114, (buf.getvalue(),))
    _tm.obs(115, ())

def test_c036():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10)
    with _tm.raises(116):
        _tm.obs(117, (buf.getvalue(),))
    _tm.obs(118, ())

def test_c037():
    buf = io.StringIO()
    click.echo('abcdefghij', file=buf, max_width=10, nl=False)
    with _tm.raises(119):
        _tm.obs(120, (buf.getvalue(),))
    _tm.obs(121, ())

def test_c038():
    buf = io.StringIO()
    click.echo('abc', file=buf, max_width=3)
    with _tm.raises(122):
        _tm.obs(123, (buf.getvalue(),))
    _tm.obs(124, ())

def test_c039():
    buf = io.StringIO()
    click.echo('abcdefghij\nabcdefghijk', file=buf, max_width=10)
    with _tm.raises(125):
        _tm.obs(126, (buf.getvalue(),))
    _tm.obs(127, ())

def test_c040():
    buf = io.StringIO()
    click.echo(12345678901234567890, file=buf, max_width=10)
    with _tm.raises(128):
        _tm.obs(129, (buf.getvalue(),))
    _tm.obs(130, ())

def test_c041():
    buf = io.StringIO()
    click.echo(1234567890, file=buf, max_width=10)
    with _tm.raises(131):
        _tm.obs(132, (buf.getvalue(),))
    _tm.obs(133, ())

def test_c042():
    buf = io.BytesIO()
    click.echo(b'abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(134):
        _tm.obs(135, (buf.getvalue(),))
    _tm.obs(136, ())

def test_c043():
    buf = io.BytesIO()
    click.echo(bytearray(b'abcdefghijklmnopqrst'), file=buf, max_width=10)
    with _tm.raises(137):
        _tm.obs(138, (buf.getvalue(),))
    _tm.obs(139, ())

def test_c044():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', fg='green', file=buf, max_width=10, color=True)
    with _tm.raises(140):
        _tm.obs(141, (buf.getvalue(),))
    _tm.obs(142, ())

def test_c045():
    buf = io.StringIO()
    click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(143):
        _tm.obs(144, (buf.getvalue(),))
    _tm.obs(145, ())

def test_c046():
    buf = io.StringIO()
    result = click.secho('abcdefghijklmnopqrst', file=buf, max_width=10)
    with _tm.raises(146):
        _tm.obs(147, (result,))
    _tm.obs(148, ())

def test_c047():
    buf = io.StringIO()
    click.secho('abcdefghij', fg='green', file=buf, max_width=10, color=True)
    with _tm.raises(149):
        _tm.obs(150, (buf.getvalue(),))
    _tm.obs(151, ())

def test_c048(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=10)
    result = runner.invoke(cli, [])
    with _tm.raises(152):
        _tm.obs(153, (result.exit_code, result.output))
    _tm.obs(154, ())

def test_c049(runner):

    @click.command()
    def cli():
        click.secho('abcdefghijklmnopqrst', fg='green', max_width=10)
    result = runner.invoke(cli, [])
    with _tm.raises(155):
        _tm.obs(156, (result.exit_code, result.output))
    _tm.obs(157, ())

def test_c050(runner):

    @click.command()
    def cli():
        click.echo('abcdefghijklmnopqrst', max_width=None)
    result = runner.invoke(cli, [])
    with _tm.raises(158):
        _tm.obs(159, (result.exit_code, result.output))
    _tm.obs(160, ())

def test_c051():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    with _tm.raises(161):
        _tm.obs(162, (buf.getvalue(),))
    _tm.obs(163, ())

def test_c052():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=6, color=True)
    with _tm.raises(164):
        _tm.obs(165, (buf.getvalue(),))
    _tm.obs(166, ())

def test_c053():
    s = click.style('abc', fg='red') + click.style('defghijklmnop', fg='blue')
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=False)
    with _tm.raises(167):
        _tm.obs(168, (buf.getvalue(),))
    _tm.obs(169, ())

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c054(width):
    buf = io.StringIO()
    with _tm.raises(170):
        _tm.obs(171, (click.echo('abcdef', file=buf, max_width=width),))
    with _tm.raises(172):
        _tm.obs(173, (buf.getvalue(),))
    _tm.obs(174, ())

def test_c055():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r\nxy', file=buf, max_width=10)
    with _tm.raises(175):
        _tm.obs(176, (buf.getvalue(),))
    _tm.obs(177, ())

def test_c056():
    buf = io.StringIO()
    click.echo('abcdefghij\r\nx', file=buf, max_width=10)
    with _tm.raises(178):
        _tm.obs(179, (buf.getvalue(),))
    _tm.obs(180, ())

@pytest.mark.parametrize('width', [2, 1, 0, -5])
def test_c057(width):
    buf = io.StringIO()
    with _tm.raises(181):
        _tm.obs(182, (click.secho('abcdef', fg='green', file=buf, max_width=width, color=True),))
    with _tm.raises(183):
        _tm.obs(184, (buf.getvalue(),))
    _tm.obs(185, ())

def test_c058():
    buf = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf, max_width=3, color=True)
    with _tm.raises(186):
        _tm.obs(187, (buf.getvalue(),))
    buf_plain = io.StringIO()
    click.echo(click.style('abcdef', fg='green'), file=buf_plain, max_width=3, color=False)
    with _tm.raises(188):
        _tm.obs(189, (buf_plain.getvalue(),))
    buf_exact = io.StringIO()
    click.echo(click.style('abc', fg='green'), file=buf_exact, max_width=3, color=True)
    with _tm.raises(190):
        _tm.obs(191, (buf_exact.getvalue(),))
    _tm.obs(192, ())

def test_c059():
    s = click.style('abc', fg='red') + 'defghijklmnop'
    buf = io.StringIO()
    click.echo(s, file=buf, max_width=8, color=True)
    with _tm.raises(193):
        _tm.obs(194, (buf.getvalue(),))
    _tm.obs(195, ())

def test_c060():
    with _tm.raises(196):
        _tm.obs(197, (click.echo.__doc__, click.secho.__doc__))
    _tm.obs(198, ())

def test_c061():
    buf = io.StringIO()
    click.echo('abcdefghijklm\r', file=buf, max_width=8)
    with _tm.raises(199):
        _tm.obs(200, (buf.getvalue(),))
    _tm.obs(201, ())

def test_c062():
    buf = io.StringIO()
    click.echo('abcdefgh\rij', file=buf, max_width=8)
    with _tm.raises(202):
        _tm.obs(203, (buf.getvalue(),))
    _tm.obs(204, ())

def test_c063():
    buf = io.StringIO()
    click.echo('\x1b[2Kabcdefghij', file=buf, max_width=6, color=True)
    with _tm.raises(205):
        _tm.obs(206, (buf.getvalue(),))
    _tm.obs(207, ())

def test_c064():
    buf = io.StringIO()
    click.echo('héllo wörld', file=buf, max_width=8)
    with _tm.raises(208):
        _tm.obs(209, (buf.getvalue(),))
    buf = io.StringIO()
    click.echo('ééééé', file=buf, max_width=5)
    with _tm.raises(210):
        _tm.obs(211, (buf.getvalue(),))
    _tm.obs(212, ())
