# Fairness Triage: `click-composite-shell-completion-runner` (`opus-1`)

- **Failed test:** `tests/test_feature_composite_shell_completion_runner.py::test_r3_group_nargs3_partial_and_unknown_option_fallback`
- **Score:** `0.9667` (`29/30` F2P passed, `0` regressions)
- **Overall classification:** **`overspecified_test`** *(with a real `solver_bug` on the first failing assertion at line 759, and an `overspecified_test` assertion immediately after it at line 776)*

---

## 1. Exact Failing Assertion(s) Traced from `solver.diff` and the Test

`test_r3_group_nargs3_partial_and_unknown_option_fallback` has three sub-checks:

1. **Lines 737–741 (`grp` with `nargs=3` `triple` colliding with subcommand `sub`) — PASSES on `solver.diff`.**  
   Because `Group.allow_interspersed_args` is `False`, Click's `_OptionParser._process_args_for_args` calls `_Argument.process(("sub", UNSET, UNSET), state)`, which raises `BadArgumentUsage` (`0 < holes < nargs`). Under `resilient_parsing=True`, `parse_args` catches `UsageError` and returns `state.largs = []`, so `_resolve_context` stays on `grp` with `ctx._completion_tokens = ["sub"]`. `solver.diff`'s `_count_positional_tokens(ctx, ["sub"])` returns `1 < 3`, setting `ctx.completion_index = 1` and returning `["m1", "m2"]`. All five assertions on lines 737–741 pass.

2. **Line 758 (`fallback_cli`, `["--unknown-opt"]`) — PASSES on `solver.diff`.**  
   `_count_positional_tokens(ctx, ["--unknown-opt"])` returns `0 < 1`, returning `["f1", "f2"]`.

3. **Lines 759–762 (`fallback_cli`, `["--preset", "--unknown-opt"]`) — FIRST FAILING ASSERTION:**
   ```python
   assert runner.complete(fallback_cli, ["--preset", "--unknown-opt"]).values == [
       "s1",
       "s2",
   ]
   ```
   - During `fallback_cli.make_context(..., ["--preset", "--unknown-opt"], resilient_parsing=True)`, `--preset`'s eager callback `set_first` sets `ctx.params["first"] = "f1"` and `ctx.set_parameter_source("first", ParameterSource.COMMANDLINE)`. `--unknown-opt` raises `NoSuchOption`, which `resilient_parsing=True` swallows, skipping `_process_args_for_args`.
   - In `solver.diff` (`src/click/shell_completion.py`, lines 265–287), `_resolve_incomplete` sees `tokens = getattr(ctx, "_completion_tokens", None)` is `["--preset", "--unknown-opt"]` (not `None`), so it **skips** `_is_incomplete_argument` and runs:
     ```python
     remaining = _count_positional_tokens(ctx, tokens)  # skips both --preset and --unknown-opt -> 0
     for param in params:
         ...
         if remaining < param.nargs:  # first: 0 < 1 -> True!
             ctx.completion_index = remaining
             return param, incomplete
     ```
   - Because `solver.diff` counts only raw non-option tokens and never consults `ctx.get_parameter_source(param.name)` or `ctx.params`, it returns **`["f1", "f2"]`** instead of **`["s1", "s2"]`**.

4. **Lines 776–778 (`fallback_pair_cli`, `["--preset-pair", "--unknown-opt"]`) — SECOND ASSERTION THAT WOULD ALSO FAIL:**
   ```python
   assert runner.complete(fallback_pair_cli, ["--preset-pair", "--unknown-opt"]).values == [
       "p2"
   ]
   ```
   - `set_pair` sets `ctx.params["pair"] = ("p1",)` and `ctx.set_parameter_source("pair", ParameterSource.COMMANDLINE)`.
   - `solver.diff` again computes `remaining = _count_positional_tokens(ctx, ["--preset-pair", "--unknown-opt"]) == 0 < 2`, sets `ctx.completion_index = 0`, and returns **`["p1"]`** instead of **`["p2"]`**.

*(Note: this is an architectural bug in `solver.diff`'s `_resolve_incomplete`, not a quota-truncation artifact — the solver's patch is syntactically complete and passes 29/30 F2P and all P2P tests.)*

---

## 2. Classification

The test mixes two distinct contracts in its unknown-option fallback block, and **one of them is undocumented in `instruction.md`**:

- **Line 759 (`fallback_cli`, `nargs=1`) -> `solver_bug`.**  
  Base Click's `_is_incomplete_argument` (`src/click/shell_completion.py:648`) checks:
  ```python
  ctx.get_parameter_source(param.name) is not ParameterSource.COMMANDLINE
  ```
  So in unmodified Click 8.5.1, `["--preset", "--unknown-opt"]` already skips `first` and completes `second` (`["s1", "s2"]`). `instruction.md:146` explicitly requires:
  > *"Preserve existing Click public behavior except where specified above."*

  By replacing `_is_incomplete_argument` with pure token counting whenever `_completion_tokens` is set, `solver.diff` regressed existing Click behavior for `ParameterSource.COMMANDLINE` arguments.

- **Line 776 (`fallback_pair_cli`, `nargs=2` partial tuple set by eager callback) -> `overspecified_test`.**  
  `instruction.md` **R3** (lines 34–37) states:
  > *"For an `Argument` with `nargs = k > 1`, even when fewer than `k` tokens cause type conversion failure during `resilient_parsing=True`, completion tracks the count `m` (`0 <= m < k`) of **command-line tokens already consumed** for that argument and sets `ctx.completion_index = m`. Once `k` tokens are consumed, completion advances to the next `Argument` (with `completion_index = 0`) or to `ctx.command`."*  
  > *"Arguments populated only from `default`, `default_map`, or `envvar` (not `ParameterSource.COMMANDLINE`) remain eligible for completion at `completion_index = 0`."*

  `instruction.md` is **silent** on what happens when option parsing aborts on an unknown option before positional parsing runs and an eager callback manually writes a partial tuple `ctx.params["pair"] = ("p1",)` with `ParameterSource.COMMANDLINE` (0 command-line positional tokens consumed). While base Click's `_is_incomplete_argument` (`shell_completion.py:649-653`) recognized `isinstance(value, (tuple, list)) and len(value) < param.nargs` as still incomplete, base Click had no `completion_index` and never specified deriving `ctx.completion_index = len(ctx.params[name])` from a callback-populated partial sequence. Even a solver that fixed line 759 by checking `ParameterSource.COMMANDLINE` would still fail line 776 unless it also guessed this unstated fallback rule.

**Final verdict for `evidence/test_fairness.json`:** **`overspecified_test`** (rule `R3`) — because the test as a whole cannot be guaranteed passable from `instruction.md` alone due to line 776, even though the solver's first failure at line 759 was a real `solver_bug`.

---

## 3. Minimal Spec Sentence to Fix `instruction.md` (R3)

Add one bullet to **R3** (`instruction.md`, right after line 37):

> - If positional parsing did not run (e.g., an unknown option aborted option parsing under `resilient_parsing=True`), argument slot resolution falls back to `Context` state: an argument with `ctx.get_parameter_source(name) is ParameterSource.COMMANDLINE` is treated as having consumed `1` value when `nargs == 1`, or `len(ctx.params[name])` values when `nargs != 1` and `ctx.params.get(name)` is a `tuple` or `list` (and `0` otherwise).
