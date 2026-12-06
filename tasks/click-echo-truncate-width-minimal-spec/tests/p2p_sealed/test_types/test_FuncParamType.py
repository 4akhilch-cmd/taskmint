import _taskmint_obs as _tm
import pytest
import click

@pytest.mark.parametrize(('error_message', 'expected'), [('bad value: nope', 'bad value: nope'), ('', 'nope')])
def test_func_param_type_uses_value_error_message(error_message, expected):

    def parse(value):
        raise ValueError(error_message if error_message else '')
    func_type = click.types.FuncParamType(parse)
    with _tm.raises(350000) as exc_info:
        func_type.convert('nope', None, None)
    _tm.obs(350001, (exc_info.value.message,))
    _tm.obs(350002, ())
