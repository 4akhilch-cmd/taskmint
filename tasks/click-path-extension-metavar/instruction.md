# Show allowed file extensions in click.Path metavar and validation

Users need `click.Path` options to advertise and enforce accepted file extensions in help output, instead of only discovering an invalid suffix after a failed run.

## Requirements

R1. **No constraint keeps current behaviour.** When `extensions` is `None`, `click.Path` accepts files with any or no suffix, and help/usage output is exactly as before this feature.

R2. **Allowed suffixes are accepted case-insensitively.** With `extensions=[".json", ".yaml"]`, converting `"a.json"` and `"a.yaml"` succeeds. `"a.JSON"` and `"a.YAML"` also succeed.

R3. **Disallowed suffix fails with an exact message.** For `click.Path(exists=True, file_okay=True, dir_okay=False, extensions=[".json", ".yaml"])`, when an existing `"a.txt"` is provided, `CliRunner.invoke` exits with code `2` and the output contains exactly:

`Invalid value for '--cfg': File 'a.txt' does not have an allowed extension (.json, .yaml).`

R4. **Help shows the extension constraint.** Under the same option, the options list in the `--help` output contains `--cfg FILE[.json|.yaml]` (the usage line itself stays `Usage: cli [OPTIONS]`). The extension list appears in the same order as the normalized `extensions` sequence; a single extension renders as `FILE[.json]`.

R5. **Extensions are normalized.** Passing `extensions=["json", "yaml"]` behaves identically to `extensions=[".json", ".yaml"]`, including validation and rendered metavar.

R6. **Missing-path checks take priority.** With `exists=True`, `file_okay=True`, `dir_okay=False`, and `extensions=[".json", ".yaml"]`, a missing `"missing.txt"` exits with code `2` and the output contains exactly:

`Invalid value for '--cfg': File 'missing.txt' does not exist.`

R7. **Files with no suffix are rejected.** When an existing file `"a"` is passed with `extensions=[".json"]`, invocation exits with code `2` and the output contains exactly:

`Invalid value for '--cfg': File 'a' does not have an allowed extension (.json).`

R8. **What counts as the suffix, and where the check applies.** The suffix is the part of the final path component from its last dot, as returned by `os.path.splitext` (so `"a.tar.gz"` has suffix `.gz` and matches `extensions=[".gz"]`). The check also applies when `exists=False` and the path does not exist yet (e.g. an output file): `"out.txt"` with `extensions=[".json"]` and `exists=False` fails with the R3 message. With `allow_dash=True`, the value `"-"` is exempt from the check.

## Public interface

`click.Path.__init__` gains one new optional argument appended after `executable`:

```python
extensions: Sequence[str] | None = None
```

The value is a sequence of accepted file suffixes. Each string may omit or include the leading dot; omitted dots are normalized to a single leading dot. The extension constraint is only applied when `extensions` is not `None`.

`click.Path.get_metavar` must reflect the constraint in the help metavar, e.g. `FILE[.json|.yaml]` when the path is file-only and extensions are set. No other public names are added, removed, or changed.

## Examples

Disallowed suffix:

```python
import click
from click.testing import CliRunner

@click.command()
@click.option(
    "--cfg",
    type=click.Path(
        exists=True, file_okay=True, dir_okay=False,
        extensions=[".json", ".yaml"],
    ),
)
def cli(cfg):
    click.echo(cfg)

runner = CliRunner()
with runner.isolated_filesystem():
    open("a.txt", "w").close()
    result = runner.invoke(cli, ["--cfg", "a.txt"])
```

Expected: `result.exit_code == 2`, and `result.output` contains:

```text
Invalid value for '--cfg': File 'a.txt' does not have an allowed extension (.json, .yaml).
```

Help output:

```python
result = runner.invoke(cli, ["--help"])
```

Expected: `result.exit_code == 0`, `result.output` contains `Usage: cli [OPTIONS]` and the option line `--cfg FILE[.json|.yaml]`.

## Constraints

- Existing public behaviour must not change except as stated in R1–R8.
- All existing tests must keep passing; do not modify existing tests.
- No new dependencies.
- Keep the implementation within `src/click/types.py`.
