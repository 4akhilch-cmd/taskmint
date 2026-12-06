import _taskmint_obs as _tm
import sys
import pytest
import click

class RecordingStderr:
    """A stderr stand-in that records what is written to it.

    With ``interrupt_at=N``, the ``N``-th ``isatty()`` call raises
    ``KeyboardInterrupt``. ``echo()`` calls ``isatty()`` before writing, which is where
    the unhandled traceback ended.
    """

    def __init__(self, interrupt_at=None):
        self.text = ''
        self.interrupt_at = interrupt_at
        self.isatty_calls = 0

    def isatty(self):
        self.isatty_calls += 1
        if self.isatty_calls == self.interrupt_at:
            raise KeyboardInterrupt
        return False

    def write(self, value):
        self.text += value
        return len(value)

    def flush(self):
        pass

def _interrupt_prompt(text):
    """Stand in for ``input()`` when the user presses Ctrl-C at a prompt."""
    raise KeyboardInterrupt

def _prompting_command():

    @click.command()
    @click.option('--name', prompt='Name')
    def cli(name):
        click.echo(name)
    return cli

def _interrupting_command():

    @click.command()
    def cli():
        raise KeyboardInterrupt
    return cli

def _exit_code(cli, stderr, monkeypatch):
    """Run *cli* in standalone mode and return its exit code."""
    monkeypatch.setattr(sys, 'stderr', stderr)
    try:
        cli.main([], 'cli')
    except SystemExit as e:
        return e.code
    except KeyboardInterrupt:
        pytest.fail('KeyboardInterrupt escaped Command.main()')
    pytest.fail('Command.main() returned without exiting')

@pytest.mark.parametrize(('source', 'interrupt_at'), [('prompt', None), ('prompt', 1), ('body', None), ('body', 1), ('body', 2)])
def test_interrupt_while_reporting_abort(monkeypatch, source, interrupt_at):
    if source == 'prompt':
        monkeypatch.setattr('click.termui.visible_prompt_func', _interrupt_prompt)
        cli = _prompting_command()
    else:
        cli = _interrupting_command()
    stderr = RecordingStderr(interrupt_at=interrupt_at)
    _tm.obs(100000, (_exit_code(cli, stderr, monkeypatch),))
    if interrupt_at is None:
        _tm.obs(100001, (stderr.text,))
    _tm.obs(100002, ())

def test_interrupt_while_reporting_error(monkeypatch):

    class InterruptedReport(click.ClickException):
        exit_code = 3

        def show(self, file=None):
            raise KeyboardInterrupt

    @click.command()
    def cli():
        raise InterruptedReport('boom')
    _tm.obs(100003, (_exit_code(cli, RecordingStderr(), monkeypatch),))
    _tm.obs(100004, ())

def test_late_interrupt_with_disabled_standalone_mode(monkeypatch):

    class InterruptedAbort(click.Abort):

        def __init__(self):
            raise KeyboardInterrupt
    monkeypatch.setattr(click.core, 'Abort', InterruptedAbort)
    cli = _interrupting_command()
    monkeypatch.setattr(sys, 'stderr', RecordingStderr())
    with _tm.raises(100005):
        cli.main([], 'cli', standalone_mode=False)
    _tm.obs(100006, ())

def test_interrupt_while_exiting_after_success(monkeypatch):

    @click.command()
    def cli():
        click.echo('done')
    real_exit = sys.exit
    codes = []

    def interrupted_exit(code=None):
        codes.append(code)
        if len(codes) == 1:
            raise KeyboardInterrupt
        real_exit(code)
    monkeypatch.setattr(sys, 'exit', interrupted_exit)
    _tm.obs(100007, (_exit_code(cli, RecordingStderr(), monkeypatch), codes))
    _tm.obs(100008, ())
