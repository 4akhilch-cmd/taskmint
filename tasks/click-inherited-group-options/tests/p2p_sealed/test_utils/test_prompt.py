import _taskmint_obs as _tm
import sys
from io import StringIO
import pytest
import click
from click._compat import WIN

def test_prompt_cast_default(capfd, monkeypatch):
    monkeypatch.setattr(sys, 'stdin', StringIO('\n'))
    value = click.prompt('value', default='100', type=int)
    capfd.readouterr()
    assert isinstance(value, int)
    _tm.obs(500000, ())

def test_prompt_default_round_trips_through_type(capfd, monkeypatch):

    class DoublingType(click.ParamType[int]):
        name = 'doubling'

        def convert(self, value, param, ctx):
            return int(value) * 2
    monkeypatch.setattr(sys, 'stdin', StringIO('\n'))
    value = click.prompt('value', default=5, type=DoublingType())
    capfd.readouterr()
    _tm.obs(500001, (value,))
    _tm.obs(500002, ())

def test_prompt_default_validated_by_type(capfd, monkeypatch):
    monkeypatch.setattr(sys, 'stdin', StringIO('\n7\n'))
    value = click.prompt('value', default=100, type=click.IntRange(0, 10))
    capfd.readouterr()
    _tm.obs(500003, (value,))
    _tm.obs(500004, ())

@pytest.mark.skipif(WIN, reason='Different behavior on windows.')
def test_prompts_abort(monkeypatch, capsys):

    def f(_):
        raise KeyboardInterrupt()
    monkeypatch.setattr('click.termui.hidden_prompt_func', f)
    try:
        click.prompt('Password', hide_input=True)
    except click.Abort:
        click.echo('interrupted')
    out, err = capsys.readouterr()
    _tm.obs(500005, (out,))
    _tm.obs(500006, ())

@pytest.mark.skipif(WIN, reason='Different behavior on windows.')
@pytest.mark.parametrize(('call', 'expected_prompt'), [(lambda: click.prompt('Name'), 'Name: '), (lambda: click.prompt('Pw', hide_input=True), 'Pw: '), (lambda: click.prompt('IP', prompt_suffix='.'), 'IP.'), (lambda: click.confirm('OK'), 'OK [y/N]: ')], ids=['prompt', 'prompt-hidden', 'prompt-custom-suffix', 'confirm'])
def test_full_prompt_passed_to_readline(monkeypatch, call, expected_prompt):
    received = []

    def capture(text):
        received.append(text)
        return 'y'
    monkeypatch.setattr('click.termui.visible_prompt_func', capture)
    monkeypatch.setattr('click.termui.hidden_prompt_func', capture)
    call()
    _tm.obs(500007, (received,))
    _tm.obs(500008, ())

def test_prompts_eof(runner):

    @click.command
    def echo():
        for _ in range(3):
            click.echo(click.prompt('', type=int))
    result = runner.invoke(echo, input='1\n2\n')
    _tm.obs(500009, (result.exit_code,))
    _tm.obs(500010, ())
