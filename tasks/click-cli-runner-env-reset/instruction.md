# Support Isolated Environment Execution in CliRunner

CLI test suites need to execute commands in a clean environment without inheriting host environment variables. `CliRunner` needs support for isolated environment execution via an `env_reset` parameter.

## Requirements

1. **R1**: `CliRunner.invoke` and `CliRunner.make_env` must accept an optional `env_reset: bool = False` keyword argument.
2. **R2**: `env_reset` must default to `False`. When `env_reset=False`, standard environment variable inheritance behavior is maintained.
3. **R3**: When `env_reset=True`, `CliRunner.make_env` constructs the environment starting from an empty state and does not copy host `os.environ` variables, except that it preserves the host `PYTHONDONTWRITEBYTECODE` value if present (see R5).
4. **R4**: When `env_reset=True`, base runner environment variables defined in `self.env` and user-provided overrides passed via `env` to `invoke` or `make_env` are still applied to the target environment dictionary.
5. **R5**: When `env_reset=True`, `PYTHONDONTWRITEBYTECODE` is copied from the current host `os.environ` (if present) before applying `self.env` and user overrides. This copied value can be overridden by `self.env` or user-provided `env`/`overrides` like any other key.
6. **R6**: When `CliRunner.invoke(..., env_reset=True)` executes, host environment variables not explicitly set in `self.env`, `env`, or default testing environment variables are unavailable to the invoked command, and host `os.environ` is restored after `invoke` completes.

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

## Clarifications
- When `env_reset=False` (the default), `make_env` returns a mapping containing only `self.env` and `overrides`; it does not copy host `os.environ` into the returned mapping. Host environment inheritance still happens later during `invoke`, so commands see host variables unless they are overridden or unset.
- The test environment has `PYTHONDONTWRITEBYTECODE=1` already present in `os.environ`. Therefore `make_env(env_reset=True)` and `invoke(..., env_reset=True)` are expected to retain that value unless it is overridden.
- When `env_reset=True`, `invoke` clears the process `os.environ` before applying the constructed environment and restores the original `os.environ` after the command completes, including when the command raises an exception or calls `SystemExit`.
