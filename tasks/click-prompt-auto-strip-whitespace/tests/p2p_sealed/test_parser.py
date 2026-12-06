import _taskmint_obs as _tm
import pytest
import click
from click.parser import _OptionParser
from click.shell_completion import split_arg_string

@pytest.mark.parametrize(('value', 'expect'), [('cli a b c', ['cli', 'a', 'b', 'c']), ("cli 'my file", ['cli', 'my file']), ("cli 'my file'", ['cli', 'my file']), ('cli my\\', ['cli', 'my']), ('cli my\\ file', ['cli', 'my file'])])
def test_split_arg_string(value, expect):
    _tm.obs(270000, (split_arg_string(value),))
    _tm.obs(270001, ())

def test_parser_default_prefixes():
    parser = _OptionParser()
    _tm.obs(270002, (parser._opt_prefixes,))
    _tm.obs(270003, ())

def test_parser_collects_prefixes():
    ctx = click.Context(click.Command('test'))
    parser = _OptionParser(ctx)
    click.Option('+p', is_flag=True).add_to_parser(parser, ctx)
    click.Option('!e', is_flag=True).add_to_parser(parser, ctx)
    _tm.obs(270004, (parser._opt_prefixes,))
    _tm.obs(270005, ())
