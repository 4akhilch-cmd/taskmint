# Support Isolated Environment Execution in CliRunner

CLI test suites need to execute commands in a clean environment without inheriting host environment variables. `CliRunner` needs support for isolated environment execution via an `env_reset` parameter.

## Requirements

1. **R1**: `CliRunner.invoke` and `CliRunner.make_env` must accept an optional `env_reset: bool = False` keyword argument.
2. **R2**: `env_reset` must default to `False`. When `env_reset=False`, behaviour is unchanged: `make_env` returns a mapping containing only `self.env` and `overrides` (it does not copy host `os.environ`), and `invoke` still lets the command see host variables unless they are overridden or unset.
3. **R3**: When `env_reset=True`, `CliRunner.make_env` constructs the environment starting from an empty state and does not copy host `os.environ` variables.
4. **R4**: When `env_reset=True`, base runner environment variables defined in `self.env` and user-provided overrides passed via `env` to `invoke` or `make_env` are still applied to the target environment dictionary.
5. **R5**: While `CliRunner.invoke(..., env_reset=True)` executes the command, the process environment (`os.environ`) contains exactly the variables from `self.env` and `env` (keys whose value is `None` are absent); host variables not listed there are unavailable to the command.
6. **R6**: After `invoke(..., env_reset=True)` returns, `os.environ` is restored to exactly its state before the call (same keys and values), including when the command raises an exception, calls `sys.exit`/raises `SystemExit`, or modifies `os.environ` itself.

## Public interface

- `click.testing.CliRunner.make_env(overrides: cabc.Mapping[str, str | None] | None = None, env_reset: bool = False) -> cabc.Mapping[str, str | None]`
- `click.testing.CliRunner.invoke(cli: Command, args: str | cabc.Sequence[str] | None = None, input: str | bytes | t.IO[t.Any] | None = None, env: cabc.Mapping[str, str | None] | None = None, catch_exceptions: bool | None = None, color: bool = False, env_reset: bool = False, **extra: t.Any) -> Result`

## Examples

### Example 1: Executing a command with isolated environment variables

```python
import os
import click
from click.testing import CliRunner

@click.command()
def cli():
    click.echo(f"HOST_VAR={os.environ.get('HOST_VAR', 'unset')}")
    click.echo(f"CUSTOM_VAR={os.environ.get('CUSTOM_VAR', 'unset')}")

os.environ["HOST_VAR"] = "secret"
runner = CliRunner()

# Default behavior (env_reset=False) inherits host os.environ:
# Output stdout: "HOST_VAR=secret\nCUSTOM_VAR=unset\n"
res_default = runner.invoke(cli)

# Isolated behavior (env_reset=True) excludes host os.environ while preserving explicit env:
# Output stdout: "HOST_VAR=unset\nCUSTOM_VAR=value\n"
res_isolated = runner.invoke(cli, env={"CUSTOM_VAR": "value"}, env_reset=True)
```

## Constraints

- Existing public behavior must not change when `env_reset=False` (default).
- All existing Click tests must pass without modification.
- Do not modify existing test files.
- No new external dependencies may be added.
