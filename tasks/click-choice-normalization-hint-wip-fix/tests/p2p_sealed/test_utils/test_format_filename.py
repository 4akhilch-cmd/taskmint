import _taskmint_obs as _tm
import click

def test_filename_formatting():
    _tm.obs(470000, (click.format_filename(b'foo.txt'), click.format_filename(b'/x/foo.txt'), click.format_filename('/x/foo.txt'), click.format_filename('/x/foo.txt', shorten=True), click.format_filename('/x/�.txt', shorten=True)))
    _tm.obs(470001, ())
