import _taskmint_obs as _tm
import typing as t
import click

def test_param_type_input_parameter_defaults_at_runtime():
    assert t.get_args(click.ParamType[int]) == (int, t.Any)
    assert t.get_args(click.ParamType[int, str]) == (int, str)
    _tm.obs(370000, ())

def test_param_type_subclass_omitting_input_parameter():

    class DoublingType(click.ParamType[int]):
        name = 'doubling'

        def convert(self, value, param, ctx):
            return int(value) * 2
    doubling = DoublingType()
    _tm.obs(370001, (doubling('21'), doubling(None)))
    _tm.obs(370002, ())
