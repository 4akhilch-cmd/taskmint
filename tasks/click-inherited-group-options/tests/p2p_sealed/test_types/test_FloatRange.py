import _taskmint_obs as _tm
import pytest
import click

@pytest.mark.parametrize(('type', 'value', 'expect'), [(click.FloatRange(0.5, 1.5), '1.2', 1.2), (click.FloatRange(0.5, min_open=True), '0.51', 0.51), (click.FloatRange(max=1.5, max_open=True), '1.49', 1.49), (click.FloatRange(0.5, clamp=True), '-0.0', 0.5), (click.FloatRange(max=1.5, clamp=True), 'inf', 1.5)])
def test_range(type, value, expect):
    _tm.obs(340000, (type.convert(value, None, None),))
    _tm.obs(340001, ())

@pytest.mark.parametrize(('type', 'value', 'expect'), [(click.FloatRange(0.5, min_open=True), 0.5, 'x>0.5'), (click.FloatRange(max=1.5, max_open=True), 1.5, 'x<1.5')])
def test_range_fail(type, value, expect):
    with _tm.raises(340002) as exc_info:
        type.convert(value, None, None)
    _tm.obs(340003, (exc_info.value.message,))
    _tm.obs(340004, ())

def test_float_range_no_clamp_open():
    with _tm.raises(340005):
        click.FloatRange(0, 1, max_open=True, clamp=True)
    sneaky = click.FloatRange(0, 1, max_open=True)
    sneaky.clamp = True
    with _tm.raises(340006):
        sneaky.convert('1.5', None, None)
    _tm.obs(340007, ())
