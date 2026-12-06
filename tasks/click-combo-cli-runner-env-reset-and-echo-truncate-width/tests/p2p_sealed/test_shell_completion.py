import _taskmint_obs as _tm
import io
import textwrap
import warnings
from collections.abc import Mapping
import pytest
import click.shell_completion
from click.core import Argument
from click.core import Command
from click.core import Group
from click.core import Option
from click.shell_completion import add_completion_class
from click.shell_completion import CompletionItem
from click.shell_completion import FishComplete
from click.shell_completion import PowerShellComplete
from click.shell_completion import shell_complete
from click.shell_completion import ShellComplete
from click.types import Choice
from click.types import File
from click.types import Path

def _get_completions(cli, args, incomplete):
    comp = ShellComplete(cli, {}, cli.name, '_CLICK_COMPLETE')
    return comp.get_completions(args, incomplete)

def _get_words(cli, args, incomplete):
    return [c.value for c in _get_completions(cli, args, incomplete)]

def test_command():
    cli = Command('cli', params=[Option(['-t', '--test'])])
    _tm.obs(280000, (_get_words(cli, [], ''), _get_words(cli, [], '-'), _get_words(cli, [], '--'), _get_words(cli, [], '--t'), _get_words(cli, ['-t', 'a'], '-')))
    _tm.obs(280001, ())

def test_group():
    cli = Group('cli', params=[Option(['-a'])], commands=[Command('x'), Command('y')])
    _tm.obs(280002, (_get_words(cli, [], ''), _get_words(cli, [], '-')))
    _tm.obs(280003, ())

@pytest.mark.parametrize(('args', 'word', 'expect'), [([], '', ['get']), (['get'], '', ['full']), (['get', 'full'], '', ['data']), (['get', 'full'], '-', ['--verbose', '--help']), (['get', 'full', 'data'], '', []), (['get', 'full', 'data'], '-', ['-a', '--help'])])
def test_nested_group(args: list[str], word: str, expect: list[str]) -> None:
    cli = Group('cli', commands=[Group('get', commands=[Group('full', params=[Option(['--verbose'])], commands=[Command('data', params=[Option(['-a'])])])])])
    _tm.obs(280004, (_get_words(cli, args, word),))
    _tm.obs(280005, ())

def test_group_command_same_option():
    cli = Group('cli', params=[Option(['-a'])], commands=[Command('x', params=[Option(['-a'])])])
    _tm.obs(280006, (_get_words(cli, [], '-'), _get_words(cli, ['-a', 'a'], '-'), _get_words(cli, ['-a', 'a', 'x'], '-'), _get_words(cli, ['-a', 'a', 'x', '-a', 'a'], '-')))
    _tm.obs(280007, ())

def test_chained():
    cli = Group('cli', chain=True, commands=[Command('set', params=[Option(['-y'])]), Command('start'), Group('get', commands=[Command('full')])])
    _tm.obs(280008, (_get_words(cli, [], ''), _get_words(cli, [], 's'), _get_words(cli, ['set', 'start'], ''), _get_words(cli, ['get'], ''), _get_words(cli, ['get', 'full'], ''), _get_words(cli, ['get'], 's')))
    _tm.obs(280009, ())

def test_help_option():
    cli = Group('cli', commands=[Command('with'), Command('no', add_help_option=False)])
    _tm.obs(280010, (_get_words(cli, ['with'], '--'), _get_words(cli, ['no'], '--')))
    _tm.obs(280011, ())

def test_argument_order():
    cli = Command('cli', params=[Argument(['plain']), Argument(['c1'], type=Choice(['a1', 'a2', 'b'])), Argument(['c2'], type=Choice(['c1', 'c2', 'd']))])
    _tm.obs(280012, (_get_words(cli, [], ''), _get_words(cli, [], 'a'), _get_words(cli, ['x'], 'a'), _get_words(cli, ['x', 'b'], 'd')))
    _tm.obs(280013, ())

def test_argument_default():
    cli = Command('cli', add_help_option=False, params=[Argument(['a'], type=Choice(['a']), default='a'), Argument(['b'], type=Choice(['b']), default='b')])
    _tm.obs(280014, (_get_words(cli, [], ''), _get_words(cli, ['a'], 'b'), _get_words(cli, ['x'], 'b')))
    _tm.obs(280015, ())

def test_type_choice():
    cli = Command('cli', params=[Option(['-c'], type=Choice(['a1', 'a2', 'b']))])
    _tm.obs(280016, (_get_words(cli, ['-c'], ''), _get_words(cli, ['-c'], 'a'), _get_words(cli, ['-c'], 'a2')))
    _tm.obs(280017, ())

def test_choice_special_characters():
    cli = Command('cli', params=[Option(['-c'], type=Choice(['!1', '!2', '+3']))])
    _tm.obs(280018, (_get_words(cli, ['-c'], ''), _get_words(cli, ['-c'], '!'), _get_words(cli, ['-c'], '!2')))
    _tm.obs(280019, ())

def test_choice_conflicting_prefix():
    cli = Command('cli', params=[Option(['-c'], type=Choice(['!1', '!2', '+3'])), Option(['+p'], is_flag=True)])
    _tm.obs(280020, (_get_words(cli, ['-c'], ''), _get_words(cli, ['-c'], '+')))
    _tm.obs(280021, ())

def test_option_count():
    cli = Command('cli', params=[Option(['-c'], count=True)])
    _tm.obs(280022, (_get_words(cli, ['-c'], ''), _get_words(cli, ['-c'], '-')))
    _tm.obs(280023, ())

def test_option_optional():
    cli = Command('cli', add_help_option=False, params=[Option(['--name'], is_flag=False, flag_value='value'), Option(['--flag'], is_flag=True)])
    _tm.obs(280024, (_get_words(cli, ['--name'], ''), _get_words(cli, ['--name'], '-'), _get_words(cli, ['--name', '--flag'], '-')))
    _tm.obs(280025, ())

@pytest.mark.parametrize(('type', 'expect'), [(File(), 'file'), (Path(), 'file'), (Path(file_okay=False), 'dir')])
def test_path_types(type, expect):
    cli = Command('cli', params=[Option(['-f'], type=type)])
    out = _get_completions(cli, ['-f'], 'ab')
    _tm.obs(280026, (len(out),))
    c = out[0]
    _tm.obs(280027, (c.value, c.type))
    _tm.obs(280028, ())

def test_absolute_path():
    cli = Command('cli', params=[Option(['-f'], type=Path())])
    out = _get_completions(cli, ['-f'], '/ab')
    _tm.obs(280029, (len(out),))
    c = out[0]
    _tm.obs(280030, (c.value,))
    _tm.obs(280031, ())

def test_option_flag():
    cli = Command('cli', add_help_option=False, params=[Option(['--on/--off']), Argument(['a'], type=Choice(['a1', 'a2', 'b']))])
    _tm.obs(280032, (_get_words(cli, [], '--'), _get_words(cli, ['--on'], 'a')))
    _tm.obs(280033, ())

def test_flag_option_with_nargs_option():
    cli = Command('cli', add_help_option=False, params=[Argument(['a'], type=Choice(['a1', 'a2', 'b'])), Option(['--flag'], is_flag=True), Option(['-c'], type=Choice(['p', 'q']), nargs=2)])
    _tm.obs(280034, (_get_words(cli, ['a1', '--flag', '-c'], ''),))
    _tm.obs(280035, ())

def test_option_custom():

    def custom(ctx, param, incomplete):
        return [incomplete.upper()]
    cli = Command('cli', params=[Argument(['x']), Argument(['y']), Argument(['z'], shell_complete=custom)])
    _tm.obs(280036, (_get_words(cli, ['a', 'b'], ''), _get_words(cli, ['a', 'b'], 'c')))
    _tm.obs(280037, ())

def test_option_multiple():
    cli = Command('type', params=[Option(['-m'], type=Choice(['a', 'b']), multiple=True), Option(['-f'])])
    _tm.obs(280038, (_get_words(cli, ['-m'], ''), _get_words(cli, ['-m', 'a'], '-'), _get_words(cli, ['-m', 'a', '-m'], ''), _get_words(cli, ['-c', 'f'], '-')))
    _tm.obs(280039, ())

def test_option_nargs():
    cli = Command('cli', params=[Option(['-c'], type=Choice(['a', 'b']), nargs=2)])
    _tm.obs(280040, (_get_words(cli, ['-c'], ''), _get_words(cli, ['-c', 'a'], ''), _get_words(cli, ['-c', 'a', 'b'], '')))
    _tm.obs(280041, ())

def test_argument_nargs():
    cli = Command('cli', params=[Argument(['x'], type=Choice(['a', 'b']), nargs=2), Argument(['y'], type=Choice(['c', 'd']), nargs=-1), Option(['-z'])])
    _tm.obs(280042, (_get_words(cli, [], ''), _get_words(cli, ['a'], ''), _get_words(cli, ['a', 'b'], ''), _get_words(cli, ['a', 'b', 'c'], ''), _get_words(cli, ['a', 'b', 'c', 'd'], ''), _get_words(cli, ['a', '-z', '1'], ''), _get_words(cli, ['a', '-z', '1', 'b'], '')))
    _tm.obs(280043, ())

def test_double_dash():
    cli = Command('cli', add_help_option=False, params=[Option(['--opt']), Argument(['name'], type=Choice(['name', '--', '-o', '--opt']))])
    _tm.obs(280044, (_get_words(cli, [], '-'), _get_words(cli, ['value'], '-'), _get_words(cli, [], ''), _get_words(cli, ['--'], '')))
    _tm.obs(280045, ())

def test_hidden():
    cli = Group('cli', commands=[Command('hidden', add_help_option=False, hidden=True, params=[Option(['-a']), Option(['-b'], type=Choice(['a', 'b']), hidden=True)])])
    _tm.obs(280046, (_get_words(cli, [], ''), _get_words(cli, [], 'hidden'), _get_words(cli, ['hidden'], '-'), _get_words(cli, ['hidden', '-b'], '')))
    _tm.obs(280047, ())

def test_add_different_name():
    cli = Group('cli', commands={'renamed': Command('original')})
    words = _get_words(cli, [], '')
    _tm.obs(280048, (words,))
    _tm.obs(280049, ())

def test_completion_item_data():
    c = CompletionItem('test', a=1)
    _tm.obs(280050, (c.a, c.b))
    _tm.obs(280051, ())

@pytest.fixture()
def _patch_for_completion(monkeypatch):
    monkeypatch.setattr('click.shell_completion.BashComplete._check_version', lambda self: True)

@pytest.mark.parametrize('shell', ['bash', 'zsh', 'fish'])
@pytest.mark.usefixtures('_patch_for_completion')
def test_full_source(runner, shell):
    cli = Group('cli', commands=[Command('a'), Command('b')])
    result = runner.invoke(cli, env={'_CLI_COMPLETE': f'{shell}_source'})
    _tm.obs(280052, (result.output,))
    _tm.obs(280053, ())

def test_full_source_powershell(runner):
    cli = Group('cli', commands=[Command('a'), Command('b')])
    result = runner.invoke(cli, env={'_CLI_COMPLETE': 'powershell_source'})
    _tm.obs(280054, (result.output,))
    _tm.obs(280055, ())

@pytest.mark.parametrize(('shell', 'env', 'expect'), [('bash', {'COMP_WORDS': '', 'COMP_CWORD': '0'}, 'plain,a\nplain,b\n'), ('bash', {'COMP_WORDS': 'a b', 'COMP_CWORD': '1'}, 'plain,b\n'), ('zsh', {'COMP_WORDS': '', 'COMP_CWORD': '0'}, 'plain\na\n_\nplain\nb\nbee\n'), ('zsh', {'COMP_WORDS': 'a b', 'COMP_CWORD': '1'}, 'plain\nb\nbee\n'), ('fish', {'COMP_WORDS': '', 'COMP_CWORD': ''}, 'plain,a\nplain,b\tbee\n'), ('fish', {'COMP_WORDS': 'a b', 'COMP_CWORD': 'b'}, 'plain,b\tbee\n'), ('fish', {'COMP_WORDS': 'a "b', 'COMP_CWORD': '"b'}, 'plain,b\tbee\n'), ('powershell', {'COMP_WORDS': '', 'COMP_CWORD': '0'}, 'plain\na\n_\nplain\nb\nbee\n'), ('powershell', {'COMP_WORDS': 'a b', 'COMP_CWORD': '1'}, 'plain\nb\nbee\n')])
@pytest.mark.usefixtures('_patch_for_completion')
def test_full_complete(runner, shell, env, expect):
    cli = Group('cli', commands=[Command('a'), Command('b', help='bee')])
    env['_CLI_COMPLETE'] = f'{shell}_complete'
    result = runner.invoke(cli, env=env)
    _tm.obs(280056, (result.output,))
    _tm.obs(280057, ())

def test_source_uses_lf_line_endings(monkeypatch):
    stdout = io.BytesIO()
    stream = io.TextIOWrapper(stdout, encoding='utf-8', newline='\r\n')
    monkeypatch.setattr('click.utils._default_text_stdout', lambda: stream)
    cli = Group('cli', commands=[Command('a'), Command('b')])
    _tm.obs(280058, (shell_complete(cli, {}, 'cli', '_CLI_COMPLETE', 'zsh_source'),))
    stream.flush()
    output = stdout.getvalue()
    _tm.obs(280059, (output,))
    _tm.obs(280060, ())

@pytest.mark.parametrize(('env', 'expect'), [({'COMP_WORDS': '', 'COMP_CWORD': '0'}, textwrap.dedent('                    plain\n                    a\n                    _\n                    plain\n                    b\n                    bee\n                    plain\n                    c\\:d\n                    cee:dee\n                    plain\n                    c:e\n                    _\n                ')), ({'COMP_WORDS': 'a c', 'COMP_CWORD': '1'}, textwrap.dedent('                    plain\n                    c\\:d\n                    cee:dee\n                    plain\n                    c:e\n                    _\n                ')), ({'COMP_WORDS': 'a c:', 'COMP_CWORD': '1'}, textwrap.dedent('                    plain\n                    c\\:d\n                    cee:dee\n                    plain\n                    c:e\n                    _\n                '))])
@pytest.mark.usefixtures('_patch_for_completion')
def test_zsh_full_complete_with_colons(runner, env: Mapping[str, str], expect: str) -> None:
    cli = Group('cli', commands=[Command('a'), Command('b', help='bee'), Command('c:d', help='cee:dee'), Command('c:e')])
    result = runner.invoke(cli, env={**env, '_CLI_COMPLETE': 'zsh_complete'})
    _tm.obs(280061, (result.output,))
    _tm.obs(280062, ())

@pytest.mark.usefixtures('_patch_for_completion')
def test_context_settings(runner):

    def complete(ctx, param, incomplete):
        return ctx.obj['choices']
    cli = Command('cli', params=[Argument('x', shell_complete=complete)])
    result = runner.invoke(cli, obj={'choices': ['a', 'b']}, env={'COMP_WORDS': '', 'COMP_CWORD': '0', '_CLI_COMPLETE': 'bash_complete'})
    _tm.obs(280063, (result.output,))
    _tm.obs(280064, ())

@pytest.mark.parametrize(('value', 'expect'), [(False, ['au', 'al']), (True, ['al'])])
def test_choice_case_sensitive(value, expect):
    cli = Command('cli', params=[Option(['-a'], type=Choice(['Au', 'al', 'Bc'], case_sensitive=value))])
    completions = _get_words(cli, ['-a'], 'a')
    _tm.obs(280065, (completions,))
    _tm.obs(280066, ())

@pytest.fixture()
def _restore_available_shells(tmpdir):
    prev_available_shells = click.shell_completion._available_shells.copy()
    click.shell_completion._available_shells.clear()
    yield
    click.shell_completion._available_shells.clear()
    click.shell_completion._available_shells.update(prev_available_shells)

@pytest.mark.usefixtures('_restore_available_shells')
def test_add_completion_class():
    _tm.obs(280067, (click.shell_completion._available_shells,))

    class MyshComplete(ShellComplete):
        name = 'mysh'
        source_template = 'dummy source'
    _tm.obs(280068, (click.shell_completion._available_shells,))
    assert add_completion_class(MyshComplete) is MyshComplete
    assert 'mysh' in click.shell_completion._available_shells
    assert click.shell_completion._available_shells['mysh'] is MyshComplete
    _tm.obs(280069, ())

@pytest.mark.usefixtures('_restore_available_shells')
def test_add_completion_class_with_name():
    _tm.obs(280070, (click.shell_completion._available_shells,))

    class MyshComplete(ShellComplete):
        name = 'not_mysh'
        source_template = 'dummy source'
    _tm.obs(280071, (click.shell_completion._available_shells,))
    assert add_completion_class(MyshComplete, name='mysh') is MyshComplete
    assert 'mysh' in click.shell_completion._available_shells
    assert 'not_mysh' not in click.shell_completion._available_shells
    assert click.shell_completion._available_shells['mysh'] is MyshComplete
    _tm.obs(280072, ())

@pytest.mark.usefixtures('_restore_available_shells')
def test_add_completion_class_decorator():
    _tm.obs(280073, (click.shell_completion._available_shells,))

    @add_completion_class
    class MyshComplete(ShellComplete):
        name = 'mysh'
        source_template = 'dummy source'
    assert 'mysh' in click.shell_completion._available_shells
    assert click.shell_completion._available_shells['mysh'] is MyshComplete
    _tm.obs(280074, ())

@pytest.mark.filterwarnings('default::ResourceWarning')
def test_files_closed(tmp_path) -> None:
    config_file = str(tmp_path / 'foo.txt')
    with open(config_file, 'w') as f:
        f.write('bar')

    @click.group()
    @click.option('--config-file', default=config_file, type=click.File(mode='r'))
    @click.pass_context
    def cli(ctx, config_file):
        pass
    with warnings.catch_warnings(record=True) as current_warnings:
        assert not current_warnings, 'There should be no warnings to start'
        _get_completions(cli, args=[], incomplete='')
        assert not current_warnings, 'There should be no warnings after either'
    _tm.obs(280075, ())

def test_fish_format_completion_escapes_help():
    fc = FishComplete(Command('x'), {}, 'x', '_X_COMPLETE')
    item = CompletionItem('--at', help='first\nsecond\tthird')
    _tm.obs(280076, (fc.format_completion(item),))
    _tm.obs(280077, ())

def test_powershell_format_completion_escapes_help():
    pc = PowerShellComplete(Command('x'), {}, 'x', '_X_COMPLETE')
    item = CompletionItem('--at', help='first\nsecond\r\nthird')
    _tm.obs(280078, (pc.format_completion(item),))
    item = CompletionItem('--at')
    _tm.obs(280079, (pc.format_completion(item),))
    _tm.obs(280080, ())
