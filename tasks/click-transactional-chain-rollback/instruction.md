# Transactional chained pipelines, `Context.call_on_rollback`, and atomic file abort

**User need:** Chained pipelines (`cli extract transform load`) need failure hooks that undo partial work, atomic output files that are discarded—not committed—when the command or a later stage fails, leak-free cleanup of stage contexts that never ran, and an opt-in mode that keeps running remaining stages and reports all failures together.

## Public interface

- `click.Context.call_on_rollback(f: t.Callable[[], t.Any]) -> t.Callable[[], t.Any]` — registers `f`, returns `f` itself (usable as a decorator). No validation, like `call_on_close`.
- `click.Group(..., chain_error_policy: t.Literal["abort", "continue"] = "abort")` — new keyword argument after `result_callback`, stored as public attribute `Group.chain_error_policy`; accepted by `@click.group(...)`, `Group.group(...)` and `CommandCollection`.
- `click.ChainError(ClickException)`, exported from `click` and `click.exceptions`:
  - `ChainError(failures: cabc.Sequence[tuple[int, str, BaseException]], results: cabc.Sequence[tuple[int, str, t.Any]])`
  - `failures` / `results`: lists of `(position, name, exception)` / `(position, name, return_value)`, kept in the given order (stage order when raised by Click). `position` is the stage's 1-based position in the invocation; `name` is the stage context's `info_name` (the resolved name, after `token_normalize_func`).
  - `exit_code: int` instance attribute (R9); `message`, `str(err)` and `format_message()` all return the summary of R10.

## Requirements

R1. **Configuration.** A `chain_error_policy` other than the exact strings `"abort"`/`"continue"` (including `None`) raises `ValueError`: `chain_error_policy must be 'abort' or 'continue', not {value!r}.` `"continue"` with `chain=False` raises `TypeError`: `chain_error_policy='continue' requires chain=True.` (`"abort"` with `chain=False` is allowed and has no effect). The `ValueError` check precedes the `TypeError` check; both precede the existing chain-mode optional-argument `RuntimeError`. For a chained group (`chain=True`), `Group.to_info_dict(ctx)` gains key `"chain_error_policy"`; a non-chained group's info dict is unchanged, and so are all other keys.

R2. **Rollback semantics.** A context is *torn down* when its outermost `with ctx:` exits or `ctx.exit()`/`ctx.close()` is called. Teardown is *abnormal* when any `BaseException` leaves the context other than `click.exceptions.Exit` with `exit_code == 0` (so `Exception`, `ClickException`, `Abort`, `KeyboardInterrupt`, `Exit(n != 0)`). On abnormal teardown, rollback callbacks run once each, with no arguments, newest first (LIFO), all before any `call_on_close` callback or `with_resource` exit of the same context, which then run as today. `ctx.exit(code)` with `code != 0` likewise runs rollbacks before closes. If a rollback callback raises, remaining rollback and close callbacks still run and the new exception propagates (`contextlib.ExitStack` semantics). Clean teardown (no exception, `Exit(0)`, `ctx.exit(0)`, explicit `ctx.close()`) discards rollback callbacks uncalled. After every teardown the context holds no rollback callbacks, so each callback runs at most once. This applies to plain commands, non-chained and chained groups alike.

R3. **Nested contexts.** Rollback callbacks belong only to the context they were registered on; inner contexts are torn down before their parent. For a non-chained group whose subcommand raises: subcommand rollbacks, subcommand closes, group rollbacks, group closes. A context created by `Context.invoke(command)` is torn down when that call returns or raises, so its rollbacks run only if that call raises (even if the caller catches it). Shell completion and `resilient_parsing=True` contexts never run rollback callbacks and never create or replace atomic output files.

R4. **Atomic files.** Every `click.File("w", atomic=True)` parameter value (lazy or not, including `multiple=True`/`nargs`) replaces its target on clean teardown (as today) and, on abnormal teardown, instead discards its temporary file: the target is byte-for-byte unchanged (or still absent) and no extra file remains in its directory. The discard happens in the rollback phase, after rollback callbacks registered later than the parameter's conversion. A lazy file never written is not opened or created by a discard. Exiting a `with click.open_file(path, "w", atomic=True)` block (`lazy=True` or `False`) via an exception discards the same way; explicit `close()` still commits. Non-atomic files and `"-"` are unchanged.

R5. **Chain success.** In chain mode all stage contexts are created (parsed) before any stage runs, as today. A stage's context is not torn down when its callback returns; it stays open until the chain finishes, so an earlier stage's atomic target keeps its old content while later stages run. When every stage succeeds, stage contexts are torn down cleanly in stage order (1..N)—atomic files commit in stage order, no rollback callback fires—and only then is `result_callback` called with the list of return values (as today). If `result_callback` raises, committed stages stay committed and the group context is torn down abnormally.

R6. **Abort policy (`"abort"`, default).** When stage *k* raises anything other than `Exit(0)`: later stages are not invoked; every stage context not yet torn down—executed or not—is torn down abnormally in reverse stage order (N..1), each running its rollbacks (LIFO) then its closes; `result_callback` is skipped; the original exception propagates unchanged (output and exit code identical to Click 8.5.1) and then rolls back the group context. Under both policies, a parsing/resolution error while building stage contexts (`UsageError`, `NoSuchCommand`, …) runs no stage callback, tears down the already-built earlier stage contexts abnormally in reverse order, and propagates unchanged.

R7. **`Exit(0)`.** Under both policies, `Exit(0)` from stage *k* (directly or via `ctx.exit(0)`) stops the chain without any rollback: later stages are not invoked, every remaining stage context is torn down cleanly in stage order (committing completed stages), `result_callback` is skipped, and `Exit(0)` propagates—except in `"continue"` mode with ≥1 already-recorded failure, where `ChainError` is raised instead.

R8. **Continue policy.** In `"continue"` mode, a recoverable failure (`ClickException`, `Abort`, or `Exit(n != 0)` raised while invoking stage *k*) immediately tears down stage *k* abnormally (rollbacks LIFO, then closes), is recorded without being printed individually, and the chain continues with stage *k+1*. Successful stages stay open and commit in stage order at the end, even if others failed. Any other exception (non-Click `Exception`, `KeyboardInterrupt`, `EOFError`) aborts the chain exactly as in R6: still-open stages (including earlier successful ones) roll back N..1, recorded failures are discarded, and the exception propagates unchanged. After all stages: zero failures → `result_callback` runs normally; ≥1 failure → `result_callback` is skipped and `ChainError` is raised after all stage contexts are torn down (which also rolls back the group context).

R9. **`ChainError` data.** `failures` contains one entry per failed stage and `results` one entry per successful stage, each in stage order. `exit_code` is that of the first failure: `ClickException.exit_code`, `1` for `Abort`, `n` for `Exit(n)`.

R10. **`ChainError` message.** Header `Chain failed in {count} command(s):` (`count = len(failures)`), then one line per failure `  - {name} (stage {position}): {detail}` (two leading spaces), joined with `\n`, no trailing newline. `detail` is `exc.format_message()` for a `ClickException` (no usage text), `Aborted!` for `Abort`, `Exited with code {n}.` for `Exit(n)`.

R11. **Entry points.** With `standalone_mode=True`, `main()` prints `Error: {summary}` to stderr and exits with `ChainError.exit_code`; with `standalone_mode=False`, `ChainError` propagates. `CliRunner.invoke` reflects both (`result.exit_code`; `result.exception` is `SystemExit` or the `ChainError`).

## Examples

```python
@click.group(chain=True)
def cli(): pass

@cli.command()
@click.argument("out", type=click.File("w", atomic=True))
def write(out): out.write("new")

@cli.command()
@click.pass_context
def boom(ctx):
    ctx.call_on_rollback(lambda: click.echo("undo boom"))
    raise click.ClickException("disk full")

# isolated filesystem, out.txt contains "old":
r = CliRunner().invoke(cli, ["write", "out.txt", "boom"])
assert r.exit_code == 1 and r.output == "undo boom\nError: disk full\n"
assert open("out.txt").read() == "old" and os.listdir() == ["out.txt"]
```

```python
@click.group(chain=True, chain_error_policy="continue")
def cli(): pass

@cli.result_callback()
def done(results): click.echo("never printed")

@cli.command()
def ok(): return 1

@cli.command()
def bad(): raise click.UsageError("bad input")

@cli.command()
@click.pass_context
def stop(ctx): ctx.exit(3)

r = CliRunner().invoke(cli, ["ok", "bad", "stop", "ok"])
assert r.exit_code == 2
assert r.output == ("Error: Chain failed in 2 command(s):\n"
                    "  - bad (stage 2): bad input\n"
                    "  - stop (stage 3): Exited with code 3.\n")
# standalone_mode=False: ChainError, results == [(1, "ok", 1), (4, "ok", 1)]
```

```python
@click.command()
@click.option("--code", type=int, default=0)
@click.pass_context
def cli(ctx, code):
    ctx.call_on_close(lambda: click.echo("close"))
    ctx.call_on_rollback(lambda: click.echo("rb1"))
    ctx.call_on_rollback(lambda: click.echo("rb2"))
    ctx.exit(code)
# --code 1 -> "rb2\nrb1\nclose\n", exit 1;  --code 0 -> "close\n", exit 0
```

## Constraints

Existing public behavior must not change except where specified above. All existing tests must continue to pass; do not modify existing tests. No new dependencies. Warnings are errors under pytest.
