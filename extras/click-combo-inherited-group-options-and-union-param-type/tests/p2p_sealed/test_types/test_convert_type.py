import _taskmint_obs as _tm
import datetime
import uuid
import pytest
import click

@pytest.mark.parametrize('default', [[], (), set(), {1, 2}, frozenset(), frozenset(['git']), {}, {'a': 1}])
def test_convert_type_from_container_default(default):
    assert click.types.convert_type(None, default) is click.STRING
    _tm.obs(390000, ())

@pytest.mark.parametrize(('container_type', 'value', 'expected'), [(set, 'a,b,c', {'a', ',', 'b', 'c'}), (frozenset, 'abc', frozenset({'a', 'b', 'c'}))])
def test_explicit_container_type_splits_string(container_type, value, expected):
    param_type = click.types.convert_type(container_type)
    assert isinstance(param_type, click.types.FuncParamType)
    _tm.obs(390001, (param_type.convert(value, None, None),))
    _tm.obs(390002, ())

@pytest.mark.parametrize(('default', 'expected'), [(None, click.STRING), ('git', click.STRING), (5, click.INT), (1.5, click.FLOAT), (True, click.BOOL), ([], click.STRING), ((), click.STRING), ([1, 2], click.INT), ((1, 2), click.INT), ([1.5, 2.5], click.FLOAT), ([1, 'git'], click.INT), ({1, 2}, click.STRING), (frozenset({1, 2}), click.STRING), ({'a': 1}, click.STRING), (uuid.UUID(int=0), click.STRING), (datetime.datetime(2026, 1, 1), click.STRING), (b'git', click.STRING), (object(), click.STRING)])
def test_type_inferred_from_default(default, expected):
    assert click.types.convert_type(None, default) is expected
    _tm.obs(390003, ())

def test_type_inferred_from_nested_sequence_default():
    param_type = click.types.convert_type(None, [(1, 'git')])
    assert isinstance(param_type, click.Tuple)
    assert param_type.types == [click.INT, click.STRING]
    _tm.obs(390004, ())

def test_explicit_dict_type_rejects_string():
    param_type = click.types.convert_type(dict)
    assert isinstance(param_type, click.types.FuncParamType)
    with _tm.raises(390005):
        param_type.convert('abc', None, None)
    _tm.obs(390006, ())
