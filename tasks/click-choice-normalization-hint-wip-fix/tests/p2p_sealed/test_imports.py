import _taskmint_obs as _tm
import json
import subprocess
import sys
from click._compat import WIN
IMPORT_TEST = b"import builtins\n\nfound_imports = set()\nreal_import = builtins.__import__\nimport sys\n\ndef tracking_import(module, locals=None, globals=None, fromlist=None,\n                    level=0):\n    rv = real_import(module, locals, globals, fromlist, level)\n    if globals and globals['__name__'].startswith('click') and level == 0:\n        found_imports.add(module)\n    return rv\nbuiltins.__import__ = tracking_import\n\nimport click\nrv = list(found_imports)\nimport json\nclick.echo(json.dumps(rv))\n"
ALLOWED_IMPORTS = {'__future__', 'abc', 'codecs', 'collections', 'collections.abc', 'configparser', 'contextlib', 'datetime', 'enum', 'errno', 'fcntl', 'functools', 'gettext', 'inspect', 'io', 'itertools', 'os', 're', 'stat', 'struct', 'sys', 'threading', 'types', 'typing', 'uuid', 'weakref'}
if WIN:
    ALLOWED_IMPORTS.update({'ctypes', 'ctypes._layout', 'ctypes.wintypes', 'msvcrt', 'time'})

def test_light_imports():
    c = subprocess.Popen([sys.executable, '-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    rv = c.communicate(IMPORT_TEST)[0]
    rv = rv.decode('utf-8')
    imported = json.loads(rv)
    for module in imported:
        if module == 'click' or module.startswith('click.'):
            continue
        assert module in ALLOWED_IMPORTS
    _tm.obs(230000, ())
