import _taskmint_obs as _tm
import copy
import pickle
from decimal import Decimal
from fractions import Fraction
import pytest
import click
from click._utils import Sentinel
from click._utils import UNSET

def test_unset_sentinel():
    value = UNSET
    assert value
    assert value is UNSET
    assert value == UNSET
    _tm.obs(510000, (repr(value), str(value), bool(value)))
    real_values = (None, True, False, 0, 1, 0.0, 1.0, 0j, 1j, Decimal(0), Decimal(1), Fraction(0, 1), Fraction(1, 1), '', 'a', 'UNSET', 'Sentinel.UNSET', [1], 1, {1: 'a'}, set(), set([1]), frozenset(), frozenset([1]), range(0), range(1))
    for real_value in real_values:
        assert value != real_value
        assert value is not real_value
    assert value not in real_values
    _tm.obs(510001, ())

@pytest.mark.parametrize('sentinel', tuple(Sentinel))
@pytest.mark.parametrize('duplicate', (copy.copy, copy.deepcopy, lambda value: pickle.loads(pickle.dumps(value))), ids=('copy', 'deepcopy', 'pickle'))
def test_sentinel_duplication_preserves_identity(sentinel, duplicate):
    assert duplicate(sentinel) is sentinel
    _tm.obs(510002, ())

@pytest.mark.parametrize('duplicate', (copy.copy, copy.deepcopy, lambda value: pickle.loads(pickle.dumps(value))), ids=('copy', 'deepcopy', 'pickle'))
def test_parameter_duplication(duplicate):
    option = click.Option(['--name'])
    assert option.default is UNSET
    duplicated = duplicate(option)
    assert duplicated.default is UNSET
    _tm.obs(510003, (duplicated.name,))
    _tm.obs(510004, ())
