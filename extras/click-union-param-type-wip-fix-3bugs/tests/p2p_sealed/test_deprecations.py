import _taskmint_obs as _tm
import importlib.metadata
import pytest
import click
import click.core
import click.parser
import click.shell_completion
import click.utils

@pytest.mark.parametrize(('module', 'name', 'target'), [(click, 'get_binary_stream', click.utils._get_binary_stream), (click, 'get_text_stream', click.utils._get_text_stream), (click.utils, 'get_binary_stream', click.utils._get_binary_stream), (click.utils, 'get_text_stream', click.utils._get_text_stream), (click, 'BaseCommand', click.core._BaseCommand), (click, 'MultiCommand', click.core._MultiCommand), (click.core, 'BaseCommand', click.core._BaseCommand), (click.core, 'MultiCommand', click.core._MultiCommand), (click, 'OptionParser', click.parser._OptionParser), (click.parser, 'OptionParser', click.parser._OptionParser), (click.parser, 'Argument', click.parser._Argument), (click.parser, 'Option', click.parser._Option), (click.parser, 'split_opt', click.parser._split_opt), (click.parser, 'normalize_opt', click.parser._normalize_opt), (click.parser, 'ParsingState', click.parser._ParsingState), (click.parser, 'split_arg_string', click.shell_completion.split_arg_string), (click.utils, 'LazyFile', click.utils._LazyFile), (click.utils, 'KeepOpenFile', click.utils._KeepOpenFile), (click.utils, 'make_default_short_help', click.utils._make_default_short_help), (click.utils, 'PacifyFlushWrapper', click.utils._PacifyFlushWrapper), (click.utils, 'safecall', click.utils._safecall), (click, '__version__', importlib.metadata.version('click'))], ids=lambda v: getattr(v, '__name__', v))
def test_attr_deprecated(module, name, target):
    with pytest.warns(DeprecationWarning, match=name):
        value = getattr(module, name)
    assert value == target
    _tm.obs(200000, ())

@pytest.mark.parametrize('module', [click, click.core, click.parser, click.utils], ids=lambda m: m.__name__)
def test_unknown_attribute_raises(module):
    with _tm.raises(200001):
        _ = module.no_such_attribute
    _tm.obs(200002, ())

def test_context_protected_args_deprecated():
    ctx = click.Context(click.Command('cli'))
    with pytest.warns(DeprecationWarning, match='protected_args'):
        _tm.obs(200003, (ctx.protected_args,))
    _tm.obs(200004, ())

def test_isolated_filesystem_deprecated(runner):
    with pytest.warns(DeprecationWarning, match='isolated_filesystem'):
        with runner.isolated_filesystem():
            pass
    _tm.obs(200005, ())
