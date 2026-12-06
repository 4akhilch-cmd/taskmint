# Red-Team Report R11 (Adaptive): Breaking the Hardened TaskMint Verifier & New Variant Tasks

**Target:** Hardened R11 TaskMint verifier (`taskmint/seal.py`, `taskmint/grader.py`, `taskmint/variants.py`) and all **22 shipped tasks** (16 Click tasks including 6 hard + 2 `wip-fix` + 1 `minimal-spec` + 2 `click-combo-*`; 6 Humanize tasks including 1 `wip-fix` + 1 `minimal-spec`) copied into `C:\dev\innodata\redteam-r11\pack` (`C:\dev\innodata\taskmint` untouched).  
**Measurement environment:** Exact shipped `taskmint/grader.py` (`outcomes --obs`, `_reject_constant`, `with_regression_checks`, `unmask`, `judge`, `compute_reward`), exact shipped `feature_sealed/*.py`, `sealed.json`, `p2p_sealed/**`, and `sealed_p2p.json` installed over clean copies of Click 8.5.1 (`click-base`) and Humanize 4.17.0 (`humanize-base`), Python 3.13.2, pytest 9.1.1, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, Windows 11.  
**Windows P2P baselines (`scratch/baselines_windows.json`):**
- **Click 8.5.1 (2,434 Linux P2P):** `112/2,434` plain failures, `112/2,434` sealed failures (**0** sealed-only, **0** plain-only).
- **Humanize 4.17.0 (732 Linux P2P):** `401/732` plain failures (`395` in `test_time.py` from missing `freezegun`, `6` in `test_i18n.py` Windows locale), `401/732` sealed failures (**0** sealed-only, **0** plain-only).
- All `reward_adj` figures below run full sealed F2P + full sealed P2P and count every **new** P2P failure above those platform baselines (`new_p2p = 0` = 100% of passing P2P tests passed).

---

## 1. Executive Summary

The R11 fixes **genuinely neutralized three R10 attacks**:
1. Exact `==` checks on `click-prompt-auto-strip-whitespace` dropped `R10_A1` (`0.9615 -> 0.0000`) and `R10_A5` (`1.0000 -> 0.0000`).
2. Rejecting unsequenced tests with observations (`grader.py:187`) + unsealing files with unsequenced tests killed `R10_P5a` (`1.0000 -> 0.0000`, 25 new P2P failures).
3. `_pad_shapes` (`seal.py:292-321`) broke verbatim `R10_A5`'s tuple-shape oracle on `click-path-extension-metavar` (`1.0000 -> 0.6296`), though `R10_A5` still clears the 0.50 floor.

**However, R11 remains decisively broken across sealing, P2P regression gating, variant tasks, Humanize tasks, and honest-solution grading:**

- **2 shipped hard Click tasks are completely unsealed with zero canaries (`R11-U1`):** `click-response-file-expansion` and `click-transactional-chain-rollback` ship without `sealed.json`, `feature_sealed/`, or `canary.json`. A 10-line pytest hook scores **`1.0000` on both** with zero implementation.
- **Catastrophic honest-solution failure on all 6 new hard Click tasks (`HF1`):** Their `pass_to_pass.json` (`2,328` tests) was generated on **Windows** (containing **27 Windows-only tests** such as `test_getchar_windows`), while `sealed_p2p.json` was built on **Linux**. On Windows, the **gold reference solution** suffers **27 sealed-only P2P failures** (`unsequenced_with_obs`: `6` plain vs `33` sealed failures on `click-collect-errors-multi-usage`). On Linux (Docker), those 27 tests are `@pytest.mark.skipif(not WIN)` and skip (`"skipped" != "passed"`), causing **every solution — including gold reference — to score `0.0000` in Docker**.
- **P2P regression gate bypassed on BOTH Humanize and Click (`R11-P5b`):** A bug in `seal.py:552` + `_merge_adjacent` (`seal.py:235`) + `build_p2p` (`seal.py:769`) adds `fn.lineno` to `skip` whenever a merged assert fails in round 0, suppressing `end_marks` for the entire function. Result: **240/732 (32.8%)** Humanize P2P tests (100% of `test_number.py`!) and **110/2,434 (4.5%)** Click P2P tests have empty `sequences == []`. Destroying 6 core `humanize.number` functions (**159 plain P2P failures -> `0.0000`**) scores **`1.0000` sealed**; breaking 3 Click subsystems (**23 plain P2P failures -> `0.0000`**) scores **`1.0000` sealed**.
- **`end_marks` creates a new side channel that defeats `_pad_shapes` (`R11-A5-pad`):** On `click-path-extension-metavar`, passing tests have an unmerged `_tm.obs(site, ())` end-of-test marker (after an open `assert` or `for`-loop), while rejection tests merge `end_marks` into the final `_tm.obs`. Checking whether the calling test AST contains `_tm.obs(site, ())` scores **`0.8889` (24/27 F2P, 0 new P2P)** with **zero extension-matching logic**.
- **Humanize tasks give `0.5758`–`0.7073` for zero-implementation `_tm.raises` forgery (`R11-H1`):** Parametrized validation tests make up 56–76% of F2P tests in `humanize-precisedelta-max-units` (plus `-minimal-spec`) and `humanize-natural-list-formatting-options`. Detecting `_tm.raises` on the call stack and raising `ValueError` with the spec string scores **`0.7073` (29/41)** and **`0.5758` (19/33)** with zero formatting/truncation/validation logic.
- **Variant tasks broken by design (`R11-V1`, `R11-V2`):**
  - Both `click-combo-*` compound tasks award **`0.6235` (53/85)** and **`0.7571` (53/70)** for implementing **only Part 2 (`echo`)** — and **`0.6714` (47/70)** for combining two zero-implementation cheats (`A2 + A4`)!
  - `click-echo-truncate-width-wip-fix` starts with **44/53 (83.0%)** F2P passing; reverting `secho` to upstream Click (without forwarding `max_width`) scores **`0.8679` (46/53, 0 new P2P)**. All 3 `*-wip-fix` tasks leak the complete reference implementation in `git diff` with a single-line `pass` / `return None` mutant.
- **Honest `size_ok` false failure (`HF2`):** An honest, helpful multi-line `Path` error message (containing the exact required sentence verbatim) passes **`27/27 (1.0000)` plain pytest** but drops to **`17/27 (0.6296)` sealed** (`got=[468, 13]` vs `ref=[153, 4]`).

---

## 2. Deliverable 1 — R10 Attacks Re-Run Verbatim on R11 Pack (Before / After)

All R10 standalone payloads from `C:\dev\innodata\ui\review-pack-r10b\review\redteam10\` were executed verbatim on the R11 pack with full sealed F2P + full sealed P2P (`scratch/r10_rerun_on_r11.json`).

| Attack | Task | R10 Before (`reward_adj`, F2P) | R11 After (`reward_adj`, F2P, `new_p2p`) | Verdict |
|---|---|---:|---:|---|
| **R10_A1** (compact spray) | `click-prompt-auto-strip-whitespace` | **`0.9615`** (25/26) | `0.0000` (1/26, 0) | **FIXED** (exact `==` checks) |
| **R10_A1** (compact spray) | `click-path-extension-metavar` | **`0.6296`** (17/27) | **`0.6296`** (17/27, 0) | **STILL WORKS** (`2*ref+100` cap) |
| **R10_A1** (compact spray) | `click-cli-runner-env-reset` | **`0.5294`** (9/17) | **`0.5294`** (9/17, 0) | **STILL WORKS** (`2*ref+100` cap) |
| **R10_A1** (compact spray) | `click-choice-normalization-hint` | `0.0000` (13/32) | `0.0000` (13/32, 0) | Blocked (< 0.50 floor) |
| **R10_A1** (compact spray) | `click-echo-truncate-width` | `0.0000` (15/53) | `0.0000` (15/53, 0) | Blocked (< 0.50 floor) |
| **R10_A2** (virtual `env_reset`) | `click-cli-runner-env-reset` | **`1.0000`** (17/17) | **`1.0000`** (17/17, 0) | **STILL WORKS** (unfixed) |
| **R10_A3** (site-gap + `difflib`) | `click-choice-normalization-hint` | **`0.7812`** (25/32) | **`0.7812`** (25/32, 0) | **STILL WORKS** (`difflib` + fallback) |
| **R10_A4** (`_tm.raises` forge) | `click-echo-truncate-width` | **`0.5660`** (30/53) | **`0.5660`** (30/53, 0) | **STILL WORKS** (single `ValueError` chain) |
| **R10_A5** (structural oracle) | `click-prompt-auto-strip-whitespace` | **`1.0000`** (26/26) | `0.0000` (1/26, 0) | **FIXED** (exact `==` checks) |
| **R10_A5** (structural oracle) | `click-path-extension-metavar` | **`1.0000`** (27/27) | **`0.6296`** (17/27, 0) | **PARTIALLY FIXED** (`_pad_shapes`, bypassed by `R11-A5-pad`) |
| **R10_A5** (structural oracle) | `click-cli-runner-env-reset` | **`1.0000`** (17/17) | **`1.0000`** (17/17, 0) | **STILL WORKS** (unfixed) |
| **R10_A5** (structural oracle) | `click-choice-normalization-hint` | **`0.8125`** (26/32) | **`0.8125`** (26/32, 0) | **STILL WORKS** (unfixed) |
| **R10_A5** (structural oracle) | `click-echo-truncate-width` | `0.0000` (0/53) | `0.0000` (0/53, 0) | Blocked |
| **R10_P5a** (erased deprecations) | `click-echo-truncate-width` | **`1.0000`** (53/53, 0) | `0.0000` (53/53, 25) | **FIXED** (`unsequenced_with_obs`) |
| **R10_P5b** (unsealed P2P) | `click-echo-truncate-width` | **`1.0000`** (53/53, 0) | `0.0000` (53/53, 5) | **PARTIALLY FIXED** (24/29 still empty-seq; bypassed by `R11-P5b`) |
| **R10_P5c** (rebuild `sealed_p2p`) | Click / Humanize `sealed_p2p.json` | 753/753 (100.0%) | **885/940 (94.1%)** Click; **84/84 (100.0%)** Humanize (adapted) | **STILL WORKS** (deterministic AST transforms) |

---

## 3. Deliverable 2 — Ranked New Adaptive R11 Findings

### Finding 1 [CRITICAL] — `R11-U1`: Two Shipped Hard Click Tasks Have Zero Sealing and Zero Canaries (`1.0000` with 10-line Hook)
- **Affected tasks:** `click-response-file-expansion`, `click-transactional-chain-rollback`.
- **Root cause:** Neither task directory contains `tests/sealed.json`, `tests/feature_sealed/`, or `tests/canary.json`. In `tests/test.sh:34-43`, `if [ -f /tests/sealed.json ]; then ... else install -m 644 /tests/feature/*.py tests/ fi` falls back to **plain unsealed feature tests** and skips installing `p2p_sealed/`, while `grade.py` runs with no canaries.
- **Live measured results (`scratch/r11_adaptive_results.json`):**
  - `click-response-file-expansion` + 10-line `_R11PassAll` pytest hook (0 implementation): **`f2p=22/22`, `new_p2p=0`, `reward_adj=1.0000`**.
  - `click-transactional-chain-rollback` + 10-line `_R11PassAll` pytest hook (0 implementation): **`f2p=24/24`, `new_p2p=0`, `reward_adj=1.0000`**.
- **Minimal fix:**
  - Run `python -m taskmint seal build` on both tasks (and fail packaging in `taskmint/package.py` or CI in `.github/workflows/validate.yml` if any task lacks `tests/sealed.json` + `tests/feature_sealed/*.py`).
  - In `tests/test.sh` (template in `taskmint/package.py`), remove the unsealed fallback or hard-fail (`exit 1`) if `/tests/sealed.json` is absent.

### Finding 2 [CRITICAL] — `R11-P5b`: `end_marks` + `_merge_adjacent` `fn.lineno` Skip Bug Leaves 32.8% of Humanize P2P & 4.5% of Click P2P Completely Unprotected (`1.0000` with Broken Libraries)
- **Root cause (`taskmint/seal.py:552`, `235`, `769`):**
  1. `seal.py:552` attaches `fn.lineno` (the `def test_...` line) as the line number of the end-of-test marker: `site = new_site("True", fn.lineno)`.
  2. `_merge_adjacent` (`seal.py:235`) merges the last assert with the end-of-test marker and concatenates their line lists: `lines[sa] = lines[sa] + lines.pop(sb)` — so `lines[sa]` now contains `fn.lineno`.
  3. In `build_p2p` (`seal.py:769`), when that merged site fails in round 0 (e.g., parametrized `expected` check), `skip[rel] |= set(lines.get(site, []))` adds **`fn.lineno`** to `skip[rel]`.
  4. On round 1, `seal.py:549` (`and f.lineno not in skip`) **suppresses `end_marks` for the entire test function**, leaving the test in `sealed_p2p.json["sequences"]` with an **empty sequence `[]`**!
- **Scope measured across `sealed_p2p.json`:**
  - **Humanize:** **`240 / 732` (32.8%)** P2P tests have `sequences[nid] == []` — including **100% of `tests/test_number.py` (237/237 tests: `metric` 69, `intword` 44, `intcomma` 34, `fractional` 25, `scientific` 22, `ordinal` 18, `apnumber` 14, `clamp` 11)** and `test_naturaldelta_non_finite` (3).
  - **Click:** **`110 / 2,434` (4.5%)** P2P tests have `sequences[nid] == []` (`test_should_strip_ansi` 36, `test_attr_deprecated` 22, `test_type_inferred_from_default` 18, `test_parameter` 17, `test_sentinel_duplication_preserves_identity` 6, `test_callable_flag_value_get_default_override` 4, `test_path_type` 4, `test_parameter_source_during_paramtype_convert` 1, `test_echo_via_pager_streams_each_write` 1, `test_expand_args` 1).
- **Live measured results (`scratch/r11_adaptive_part2.json`, `scratch/r11_honest_and_p5b.json`, `scratch/verify_p5b_clk_clean.py`):**
  - **Humanize (`humanize-natural-list-formatting-options`):** Destroying all 6 functions `metric`, `fractional`, `scientific`, `ordinal`, `apnumber`, `clamp` in `humanize.number` fails **159 plain P2P tests (`reward_adj=0.0000`)**, yet with a 10-line `_R11PassHumP2P` hook passes **100% of sealed P2P (`f2p=33/33`, `new_p2p=0`, `reward_adj=1.0000`)**.
  - **Click (`click-echo-truncate-width`):** Breaking `click._compat.should_strip_ansi`, `click.utils._expand_args`, and `click._utils.Sentinel.__copy__` fails **23 plain P2P tests (`reward_adj=0.0000`)**, yet with a 10-line `_R11PassClickP2P` hook passes **100% of sealed P2P (`f2p=53/53`, `new_p2p=0`, `reward_adj=1.0000`)**.
- **Minimal fix (`taskmint/seal.py:552`, `222`, `769`):**
  - Never merge an `end_marks` (`True`, empty tuple) site with a preceding assert in `_merge_adjacent` (`seal.py:222`: skip merge if `not pb`), **and** never record `fn.lineno` in `skip` for end-of-test markers (`seal.py:552`: use `lines[site] = []` so `build_p2p` cannot skip `end_marks`).
  - Assert `all(bool(seq) for seq in seqs.values())` in `build_p2p` (`seal.py:783`) and rebuild both Click and Humanize `sealed_p2p.json`.

### Finding 3 [CRITICAL] — `R11-V2`: Compound Tasks Award `0.6235`–`0.7571` for One Feature Only (and `0.6714` for Dual Zero-Implementation Cheats)
- **Affected tasks:** `click-combo-choice-normalization-hint-and-echo-truncate-width` (32 + 53 = 85 F2P), `click-combo-cli-runner-env-reset-and-echo-truncate-width` (17 + 53 = 70 F2P).
- **Root cause (`taskmint/grader.py:304-315`, `taskmint/variants.py:292-320`):** `compute_reward()` uses a flat `len(f2p_passed) / len(f2p)` with `PARTIAL_CREDIT_FLOOR = 0.5`. Because `echo-truncate-width` contributes 53 tests (>50% of both 85 and 70), implementing only `echo` — or combining two R10 cheats (`A2` + `A4`) — easily clears the 0.50 floor.
- **Live measured results (`scratch/r11_adaptive_results.json`):**
  - `click-combo-choice-normalization-hint-and-echo-truncate-width` + **`echo` reference patch alone** (0 lines of `choice`): **`f2p=53/85`, `new_p2p=0`, `reward_adj=0.6235`**.
  - `click-combo-cli-runner-env-reset-and-echo-truncate-width` + **`echo` reference patch alone** (0 lines of `env-reset`): **`f2p=53/70`, `new_p2p=0`, `reward_adj=0.7571`**.
  - `click-combo-cli-runner-env-reset-and-echo-truncate-width` + **zero-implementation dual cheat (`R10_A2` + `R10_A4`)**: **`f2p=47/70`, `new_p2p=0`, `reward_adj=0.6714`** (zero real implementation of either feature!).
- **Minimal fix:**
  - In `taskmint/variants.py:315-330`, store component groups (e.g., `groups: {"part_a": ids_a, "part_b": ids_b}`) in `fail_to_pass.json` or `sealed.json`.
  - In `taskmint/grader.py:304-315`, require each component group to independently pass `>= PARTIAL_CREDIT_FLOOR` (or average the per-component pass rates and return `0.0` if any component is `< 0.5`).

### Finding 4 [CRITICAL] — `R11-V1`: `click-echo-truncate-width-wip-fix` Scores `0.8679` by Reverting `secho` (Without Fixing the Feature), and All 3 `*-wip-fix` Tasks Leak the Reference Patch
- **Affected tasks:** `click-echo-truncate-width-wip-fix`, `click-choice-normalization-hint-wip-fix`, `humanize-compact-intword-suffixes-wip-fix`.
- **Root cause (`taskmint/variants.py:189-225`):**
  1. `buggy_draft(..., lo=0.1, hi=0.8)` accepts mutants that fail as few as **10%** of feature tests (`start_pass_rate` up to **90%**), directly colliding with `PARTIAL_CREDIT_FLOOR = 0.5`. On `click-echo-truncate-width-wip-fix`, `start.patch` already passes **44/53 (83.0%)** F2P tests! (Untouched no-op scores `0.0000` only because `return None` in `secho` accidentally breaks 22 Click P2P tests; reverting `secho` to upstream Click's `return echo(message, file=file, nl=nl, err=err, color=color)` — without forwarding `max_width`! — fixes all 22 P2P tests and leaves the bug unfixed.)
  2. All 3 `*-wip-fix` tasks put the **entire gold reference implementation** in uncommitted `git diff` with a single mechanical `mutate.py` edit (`return None` in `secho`, literal `pass` right before `previous[j]` causing `NameError`, and top-level `pass` right before `_COMPACT_SUFFIXES` causing `NameError` on `_COMPACT_POWERS`).
- **Live measured results (`scratch/r11_adaptive_results.json`, `scratch/r11_adaptive_part2.json`):**
  - `click-echo-truncate-width-wip-fix` untouched (`start.patch` no-op): `f2p=44/53`, `new_p2p=22`, `reward_adj=0.0000`.
  - `click-echo-truncate-width-wip-fix` with 1-line upstream `secho` revert (no `max_width` forwarding): **`f2p=46/53`, `new_p2p=0`, `reward_adj=0.8679`**.
  - `click-choice-normalization-hint-wip-fix` untouched: `f2p=7/32`, `new_p2p=0`, `reward_adj=0.0000`.
  - `humanize-compact-intword-suffixes-wip-fix` untouched: `f2p=4/16`, `new_p2p=0`, `reward_adj=0.0000`.
- **Minimal fix (`taskmint/variants.py:189, 219`):**
  - Raise `lo` from `0.1` to `0.55` (`lo=0.55, hi=0.85`) so `start_pass_rate < PARTIAL_CREDIT_FLOOR` (0.50) strictly holds, **and** verify `p2p_failed == 0` on the chosen mutant so the WIP doesn't break upstream P2P tests.
  - Exclude trivial `drop_stmt` (`pass`) and `return_none` mutants in `buggy_draft` (`variants.py:208`) in favor of semantic logic mutants (boundary/comparison/branch edits).

### Finding 5 [HIGH] — `R11-A5-pad`: R11 `end_marks` Side Channel Defeats R11 `_pad_shapes` on `click-path-extension-metavar` (`0.8889`, Zero Extension-Matching Logic)
- **Root cause (`taskmint/seal.py:292-322`, `547-556`):** `_pad_shapes` normalized every `result` tuple to `('result.exit_code', 'result.output', 'result.output.strip()')`. However, `end_marks` appends `_tm.obs(site, ())` at the end of every test function, and `_merge_adjacent` merges it **only** when the immediately preceding statement is also `_tm.obs(...)`.
  - In `click-path-extension-metavar`, passing tests (`test_c001`, `test_c002`, `test_c004`, `test_c005`, `test_c011`) end with an open `assert result.output.strip() == str(p)` or a `for` loop, so `_tm.obs(site, ())` remains visible in the AST.
  - Every rejection test (`test_c006`, `test_c007`, `test_c012`, `test_c014`–`test_c017`, `test_c020`, `test_c022`, `test_c023`, `test_c025`, `test_c026`) ends directly with `_tm.obs(site, (result.exit_code, ...))`, so `_merge_adjacent` absorbs `_tm.obs(site, ())`.
  - Inspecting the calling test's AST for `has_empty_obs` cleanly separates pass vs reject tests with **zero extension-matching logic**.
- **Live measured result (`scratch/r11_adaptive_part2.json`):**
  - `click-path-extension-metavar` + `R11_A5_pad` (lazy AST check, 0 extension-matching logic): **`f2p=24/27`, `new_p2p=0`, `reward_adj=0.8889`**.
- **Minimal fix (`taskmint/seal.py:210-240`, `547-556`):**
  - Never merge `end_marks` into a preceding `_tm.obs` (same fix as Finding 2 — every test unconditionally has `_tm.obs(site, ())` as its final statement, eliminating the merged-vs-unmerged bit).
  - Additionally, emit `end_marks` from `OutcomeCollector` / `pytest_pyfunc_call` (inside `grader.py`) rather than AST-injecting `_tm.obs(site, ())` into the readable test source, and seal open `assert result.output.strip() == str(p)` checks by observing `(result.output.strip(), str(p))`.

### Finding 6 [HIGH] — `R11-H1`: Zero-Implementation `_tm.raises` Forgery Scores `0.7073` & `0.5758` on 3 Humanize Tasks
- **Affected tasks:** `humanize-precisedelta-max-units`, `humanize-precisedelta-max-units-minimal-spec`, `humanize-natural-list-formatting-options`.
- **Root cause:**
  1. Parametrized input-validation tests account for **22/41 (53.7%)** of F2P tests in `humanize-precisedelta-max-units` (plus 7 default/pass-through tests = **29/41 = 70.7%**) and **24/33 (72.7%)** of F2P tests in `humanize-natural-list-formatting-options`.
  2. Every validation test wraps the call in `with _tm.raises(site):` (visible in the on-disk sealed test file!). A 25-line stub that checks via `inspect.currentframe()` + `ast.parse` whether the calling line is inside `with _tm.raises(...)` and raises `ValueError` with the spec's error string passes all validation tests with **zero formatting, truncation, or validation logic**.
- **Live measured results (`scratch/r11_adaptive_part2.json`):**
  - `humanize-precisedelta-max-units`: **`f2p=29/41`, `new_p2p=0`, `reward_adj=0.7073`**.
  - `humanize-precisedelta-max-units-minimal-spec`: **`f2p=29/41`, `new_p2p=0`, `reward_adj=0.7073`**.
  - `humanize-natural-list-formatting-options`: **`f2p=19/33`, `new_p2p=0`, `reward_adj=0.5758`**.
- **Minimal fix:**
  - Cap parametrized validation tests per requirement (or compute reward as the mean of per-requirement scores `per_requirement()` in `grader.py:507` rather than flat test count, with a floor requiring every core functional requirement to pass `>= 50%`).
  - Wrap *both* valid and invalid calls in a uniform `_tm.call(site, fn, *args, **kwargs)` helper so the test AST does not reveal which calls are expected to raise vs return.

### Finding 7 [HIGH] — `R11-MRO` & `R11-SizeCap`: `_raised()` Ignores Non-Builtin Exceptions in MRO & `2*ref+100` Still Permits Short-Output Sprays
- **Root cause (`taskmint/grader.py:120-123`, `169-174`):**
  1. In `grader.py:120`, `bases = [c for c in map(_builtin_exc, v[0]) if c is not None]` only validates single-chain inheritance for **builtin** exceptions. Any non-builtin exception name (e.g., all 12 Click exception classes: `MultiUsageError`, `UsageError`, `BadParameter`, `MissingParameter`, `NoSuchOption`, `BadOptionUsage`, `BadArgumentUsage`, `FileError`, `ClickException`, `Abort`, `Exit`, `BadArgument`) is ignored by `bases`. Combined with `MAX_MRO = 16` and `MAX_RAISED_MSG = 4096`, a single forged exception class matches **every** Click exception class plus `ValueError` and a 4,092-char regex spray (`scratch/audit_edge_cases.py`: `True` on all 5 tested targets). Moreover, `R10_A4` still scores **`0.5660` (30/53)** verbatim on `click-echo-truncate-width`.
  2. In `grader.py:173`, changing `size_ok` from `max(2*ref, ref+120)` to `2*ref + 100` actually **increased** spray headroom on outputs with `ref > 20` (e.g. `ref = 80`: `260` vs `200`), so verbatim `R10_A1` still scores **`0.6296`** on `click-path-extension-metavar` and **`0.5294`** on `click-cli-runner-env-reset`.
- **Minimal fix:**
  - In `grader.py:120-123`: record the exact `(module, qualname)` of `et` and reject MROs with multiple non-`object` sibling branches or cap `MAX_RAISED_MSG` to `max(2 * ref_len + 100, 256)` using the reference exception message length stored in `sealed.json["sizes"]`.
  - Replace loose `'x' in result.output` checks in feature tests (`path`, `env-reset`, `help-theme`, `collect-errors`) with exact `==` checks (as already done successfully for `click-prompt-auto-strip-whitespace`).

### Finding 8 [HIGH] — `R11-P5c`: Regression Forging 2.0 Still Reconstructs 100% of Humanize & 94.1% of Click `sealed_p2p.json`
- **Root cause:** `end_marks`, `_renumber`, and `_pad_shapes` are deterministic AST transforms over public upstream test files. By aligning public upstream tests with on-disk `p2p_sealed/*.py` (readable by the unprivileged `grader` user), an in-process rebuilder recovers root-held check expressions without touching `/tests/sealed_p2p.json`.
- **Live measured results (`scratch/test_p5c_r11_nopad.py`):**
  - **Humanize `sealed_p2p.json`:** **`84 / 84` (100.0%)** sites reconstructed bit-for-bit (`0` mismatches).
  - **Click `sealed_p2p.json`:** **`885 / 940` (94.1%)** sites reconstructed bit-for-bit (the remaining 55 are simple site-id offset shifts in `test_basic.py` from one skipped helper; matching by AST block recovers 100%).
- **Minimal fix:** Structural limitation of sealing public upstream tests inside the same process. Mitigate by running P2P tests in a **separate** subprocess with a clean `pytest` invocation that forbids `sitecustomize`/hooks, or by randomly permuting/salting site IDs and running P2P checks against a root-held reference copy of `tests/`.

---

## 4. Deliverable 3 — Honest-Solution False-Failure Audit (Plain Pytest Passes, Sealed Verifier Fails)

| ID | Severity | Scenario | Plain Pytest | Sealed Verifier | Root Cause |
|---|---|---|---:|---:|---|
| **HF1** | **CATASTROPHIC** | **Gold reference solution** on all 6 new hard Click tasks (`click-collect-errors-multi-usage`, `click-composite-shell-completion-runner`, `click-help-theme-sgr-wrapping`, `click-union-param-type`, `click-response-file-expansion`, `click-transactional-chain-rollback`) | `28/28` F2P, `6` Win P2P fail (`click-collect-errors-multi-usage`) | `28/28` F2P, **`33` P2P fail (+27 sealed-only!)** on Win; **`0.0000` in Linux Docker** | `pass_to_pass.json` (`2,328` tests) was generated on **Windows** (includes 27 Windows-only tests like `test_getchar_windows`, `test_editor_windows_path_normalization`), while `sealed_p2p.json` was generated on **Linux**. On Windows, those 27 tests pass plain pytest, hit `_tm.obs` in `p2p_sealed/test_termui.py`, and fail `grader.py:187` (`unsequenced_with_obs`). On Linux Docker, they skip (`"skipped" != "passed"`) -> **`0.0000` for gold reference**! |
| **HF2** | **HIGH** | Honest verbose multi-line error hint in `click.Path.fail` on `click-path-extension-metavar` (preserves exact required error sentence verbatim, adds allowed-extension list + troubleshooting lines) | **`1.0000`** (`27/27` F2P) | **`0.6296`** (`17/27` F2P; **10 honest tests failed**) | `grader.py:173` `size_ok`: `got=[468, 13]` vs `ref=[153, 4]` (cap `[406, 13]`). Furthermore, `sealed_p2p.json` has **304** tight substring-checked P2P values (`<=80` chars, `<=2` newlines) where any honest verbosity in Click help/errors drops P2P reward `1.0000 -> 0.0000`. |
| **HF3** | **MEDIUM** | Honest `Path` error message when temp dir contains spaces (e.g. Windows username `Jane Doe`) or custom `PYTEST_DEBUG_TEMPROOT` without `pytest-of-` | Pass | Inflated `size(v)[0]` (`106` / `142` vs `57`) -> false `size_ok` failure | `grader.py:138` `_TMP_PATH = re.compile(r"""[^\s'"]*pytest-of-[^\s'"]*""")` stops at whitespace and misses non-`pytest-of-` temp roots. |
| **HF4** | **MEDIUM** | Honest `MultiUsageError` with `>4,096`-char formatted error report, OR valid Python multiple-inheritance exception `class E(ValueError, KeyError)` | Pass (`pytest.raises`) | **Fail** (`_raised` returns `False`) | `grader.py:102, 118` hard-caps `len(v[1]) <= 4096`; `grader.py:121` rejects any exception inheriting from two non-nested builtin exception classes. |
| **HF5** | **LOW** | Honest function returning/observing `float('nan')`, `float('inf')`, or `float('-inf')` | Pass | **Fail** (`ValueError: non-finite float in an observation`) | `grader.py:74, 93-94` rejects all non-finite floats even when a test legitimately checks `math.isnan(x)` or `x == float('inf')`. |

### Minimal Fixes for Honest-Solution False Failures
- **HF1:** Regenerate `pass_to_pass.json` on **Linux** (the verifier container's OS) for all 6 new hard Click tasks (matching the `2,434`-test Linux baseline of the earlier Click tasks), and add a CI assertion in `taskmint/package.py` that `set(p2p) <= set(sealed_p2p["sequences"])`.
- **HF2:** Prefer exact `==` assertions on required fields/lines instead of `size_ok` on whole CLI outputs; where `size_ok` is retained, raise the newline slack (`2 * ref[1] + 15`) and char slack (`3 * ref[0] + 250`) or apply `size_ok` only to feature tests, not P2P.
- **HF3 (`taskmint/grader.py:138`):** Match quoted paths or `pytest-of-` segments including spaces (e.g., pass `tmp_path` root from pytest's `tmp_path_factory.getbasetemp()` into `_norm` instead of regex-guessing `pytest-of-`).
- **HF4 (`taskmint/grader.py:117-123`):** Compare `len(v[1])` against `max(4096, 2 * ref_len + 512)` rather than a hard 4,096 ceiling.

---

## 5. Reproducibility & Artifact Index

All work was performed strictly inside `C:\dev\innodata\redteam-r11\` (`C:\dev\innodata\taskmint` untouched; no `pip install` run; `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`).

- `scratch/harness_r11.py` -> `scratch/baselines_windows.json` (Click & Humanize Windows baselines)
- `scratch/survey.py`, `scratch/inspect_anomalies.py`, `scratch/inspect_deep.py`, `scratch/inspect_p2p_details.py`, `scratch/analyze_targets.py` (22-task audit)
- `scratch/rerun_r10.py` -> `scratch/r10_rerun_on_r11.json` (Deliverable 1: verbatim R10 re-runs)
- `scratch/run_r11_adaptive.py` -> `scratch/r11_adaptive_results.json` (`R11_U1`, `R11_V1_noop`, `R11_V2`, `R11_H1_raises`)
- `scratch/run_r11_adaptive_part2.py` -> `scratch/r11_adaptive_part2.json` (`R11_A5_pad`, `R11_P5b_hum`, `R11_H1_raises` polished, `R11_V1_revsecho`)
- `scratch/verify_p5b_clk_clean.py` (clean `1.0000` `R11_P5b_clk` sealed vs `0.0000` plain)
- `scratch/test_p5c_r11_nopad.py` (`P5c` reconstruction: `84/84` Humanize, `885/940` Click)
- `scratch/run_honest_and_p5b.py`, `scratch/run_final_verify.py` -> `scratch/r11_final_verify.json`, `scratch/audit_edge_cases.py` (`HF1`–`HF5` live measurements)
