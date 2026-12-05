import _taskmint_obs as _tm
import pytest
import click

@pytest.mark.parametrize('type', [click.File(mode='r'), click.File(mode='r', lazy=True)])
def test_file_surrogates(type, tmp_path):
    path = tmp_path / '\udcff'
    match = "(�': No such file or directory|Illegal byte sequence|Invalid or incomplete multibyte or wide character)"
    with pytest.raises(click.BadParameter, match=match):
        type.convert(path, None, None)
    _tm.obs(330000, ())
