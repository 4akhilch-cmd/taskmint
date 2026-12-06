import _taskmint_obs as _tm
import click

def test_file_error_surrogates():
    message = click.FileError(filename='\udcff').format_message()
    _tm.obs(210000, (message,))
    _tm.obs(210001, ())
