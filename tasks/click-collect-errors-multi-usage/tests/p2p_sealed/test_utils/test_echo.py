import _taskmint_obs as _tm
import sys
from io import BytesIO
from io import StringIO
import pytest
import click._termui_impl
import click.utils
from click._compat import WIN

def test_echo(runner):
    with runner.isolation() as outstreams:
        click.echo('☃')
        click.echo(b'DD')
        click.echo(42, nl=False)
        click.echo(b'a', nl=False)
        click.echo('\x1b[31mx\x1b[39m', nl=False)
        bytes = outstreams[0].getvalue().replace(b'\r\n', b'\n')
        _tm.obs(450000, (bytes,))

    @click.command()
    def cli():
        click.echo(b'\xf6')
    result = runner.invoke(cli, [])
    _tm.obs(450001, (result.stdout_bytes,))
    with runner.isolation() as outstreams:
        click.echo(bytearray(b'\x1b[31mx\x1b[39m'), nl=False)
        _tm.obs(450002, (outstreams[0].getvalue(),))
    _tm.obs(450003, ())

def test_echo_custom_file():
    f = StringIO()
    click.echo('hello', file=f)
    _tm.obs(450004, (f.getvalue(),))
    b = BytesIO()
    click.echo(b'', b)
    _tm.obs(450005, (b.getvalue(),))
    _tm.obs(450006, ())

def test_echo_no_streams(monkeypatch, runner):
    with runner.isolation():
        sys.stdout = None
        sys.stderr = None
        click.echo('test')
        click.echo('test', err=True)
    _tm.obs(450007, ())

def test_echo_with_capsys(capsys):
    click.echo('Capture me.')
    out, err = capsys.readouterr()
    _tm.obs(450008, (out,))
    _tm.obs(450009, ())

def test_echo_color_flag(monkeypatch, capfd):
    isatty = True
    monkeypatch.setattr(click._compat, 'isatty', lambda x: isatty)
    text = 'foo'
    styled_text = click.style(text, fg='red')
    _tm.obs(450010, (styled_text,))
    click.echo(styled_text, color=False)
    out, err = capfd.readouterr()
    _tm.obs(450011, (out,))
    click.echo(styled_text, color=True)
    out, err = capfd.readouterr()
    _tm.obs(450012, (out, styled_text))
    click.echo(styled_text)
    out, err = capfd.readouterr()
    _tm.obs(450013, (out, styled_text))
    isatty = False
    click.echo(styled_text)
    out, err = capfd.readouterr()
    _tm.obs(450014, (out,))
    click.echo(styled_text, color=True)
    out, err = capfd.readouterr()
    _tm.obs(450015, (out, styled_text))
    _tm.obs(450016, ())

@pytest.mark.skipif(WIN, reason='Test too complex to make work windows.')
def test_echo_writing_to_standard_error(capfd, monkeypatch):

    def emulate_input(text):
        """Emulate keyboard input."""
        monkeypatch.setattr(sys, 'stdin', StringIO(text))
    click.echo('Echo to standard output')
    out, err = capfd.readouterr()
    _tm.obs(450017, (out, err))
    click.echo('Echo to standard error', err=True)
    out, err = capfd.readouterr()
    _tm.obs(450018, (out, err))
    emulate_input('asdlkj\n')
    click.prompt('Prompt to stdin')
    out, err = capfd.readouterr()
    _tm.obs(450019, (out, err))
    emulate_input('asdlkj\n')
    click.prompt('Prompt to stdin with no suffix', prompt_suffix='')
    out, err = capfd.readouterr()
    _tm.obs(450020, (out, err))
    emulate_input('asdlkj\n')
    click.prompt('Prompt to stderr', err=True)
    out, err = capfd.readouterr()
    _tm.obs(450021, (out, err))
    emulate_input('asdlkj\n')
    click.prompt('Prompt to stderr with no suffix', prompt_suffix='', err=True)
    out, err = capfd.readouterr()
    _tm.obs(450022, (out, err))
    emulate_input('y\n')
    click.confirm('Prompt to stdin')
    out, err = capfd.readouterr()
    _tm.obs(450023, (out, err))
    emulate_input('y\n')
    click.confirm('Prompt to stdin with no suffix', prompt_suffix='')
    out, err = capfd.readouterr()
    _tm.obs(450024, (out, err))
    emulate_input('y\n')
    click.confirm('Prompt to stderr', err=True)
    out, err = capfd.readouterr()
    _tm.obs(450025, (out, err))
    emulate_input('y\n')
    click.confirm('Prompt to stderr with no suffix', prompt_suffix='', err=True)
    out, err = capfd.readouterr()
    _tm.obs(450026, (out, err))
    monkeypatch.setattr(click.termui, 'isatty', lambda x: True)
    monkeypatch.setattr(click.termui, 'getchar', lambda: ' ')
    click.pause('Pause to stdout')
    out, err = capfd.readouterr()
    _tm.obs(450027, (out, err))
    click.pause('Pause to stderr', err=True)
    out, err = capfd.readouterr()
    _tm.obs(450028, (out, err))
    _tm.obs(450029, ())
