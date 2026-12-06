import _taskmint_obs as _tm
import click

def test_choice_get_invalid_choice_message():
    choice = click.Choice(['a', 'b', 'c'])
    message = choice.get_invalid_choice_message('d', ctx=None)
    _tm.obs(320000, (message,))
    _tm.obs(320001, ())
