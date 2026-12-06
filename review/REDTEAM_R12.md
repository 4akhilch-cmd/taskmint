# Red-Team Report R12: Verifying R11 Fixes & Attacking the 7 New Tasks

**Target:** R12 TaskMint verifier (`taskmint/seal.py`, `taskmint/grader.py`, `taskmint/variants.py`, `taskmint/package.py`) and all **29 shipped tasks** (17 Click, 12 Humanize — including 7 new tasks) copied into `C:\dev\innodata\redteam-r12\pack` (`C:\dev\innodata\taskmint` untouched).  
**Measurement environment:** Exact shipped per-task `tests/grade.py` (all 29 match `taskmint/grader.py`, sha256 `992be8cbd8e4`), `tests/feature_sealed/*.py`, `tests/sealed.json`, `tests/p2p_sealed/**`, `tests/sealed_p2p.json`, and `tests/f2p_groups.json` installed over clean Click 8.5.1 (`click-base`) and Humanize 4.17.0 (`humanize-base`) checkouts, Python 3.13.2, pytest 9.1.1, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, Windows 11.  
**Windows P2P baselines (`scratch/baselines_windows.json`):**
- **Click 8.5.1 (2,434 Linux P2P):** `112/2,434` plain failures, `112/2,434` sealed failures (**0** sealed-only, **0** plain-only).
- **Humanize 4.17.0 (732 Linux P2P):** `401/732` plain failures (`395` in `test_time.py` from missing host `freezegun`, `6` in `test_i18n.py` Windows locale), `401/732` sealed failures (**0** sealed-only, **0** plain-only).
- Every `R12` reward below runs full sealed F2P + full sealed P2P and counts every **new** P2P failure above those platform baselines (`new_p2p = 0` = 100% of passing P2P tests passed).

---

## 1. Executive Summary

**All 7 claimed R11 fixes verified cleanly:**
1. **End-of-test marker (`R11-P5b`, `R11-A5-pad`):** Confirmed fixed. `0` empty sequences across all `2,434` Click and `732` Humanize sealed P2P tests; `2,434/2,434` and `732/732` end with an unmerged `True` marker. `R11-P5b` dropped `1.0000 -> 0.0000` on both Humanize (`159` new P2P failures) and Click (`23` new P2P failures). The `end_marks` AST side-channel on `click-path-extension-metavar` is gone (`R11-A5-pad` dropped `0.8889 -> 0.6296`), though simply accepting all files still clears `0.50` (`17/27 = 0.6296`).
2. **Non-finite parametrize arguments:** Confirmed fixed (`decode(nan/inf, finite=False)` succeeds for root-held `__p`, while `decode(nan/inf, finite=True)` still rejects test observations).
3. **Enum encoding by name:** Confirmed fixed (`EnumMember` compares equal across reordered `IntEnum` values, supports int comparisons, rejects `bool` equality).
4. **Compound `f2p_groups.json` (`R11-V2`):** Confirmed fixed for single-part solutions (`0.6235 -> 0.0000`, `0.7571 -> 0.0000`). **However**, dual zero-implementation cheats (`R10_A2 + R10_A4`) still score **`0.6714`** (`47/70`) because each cheat independently clears 50% of its own group (`17/17` and `30/53`).
5. **`click-echo-truncate-width-wip-fix` (`R11-V1`):** Confirmed fixed. Start state passes `17/53` (`< 0.50`), `new_p2p = 0`, mutant is a negated condition (`if not term_len(body) > max_width:`), and `secho` revert dropped `0.8679 -> 0.0000` (`14/53`).
6. **`pass_to_pass.json` == Linux-sealed set (`R11-HF1`):** Confirmed fixed (`0` mismatches across all 29 tasks; all 29 gold references pass).
7. **Non-Python package data preserved (`locale/`):** Confirmed fixed (`0/29` tasks use `rm -rf src/`; all 29 use `find src/... -delete`).
8. **Unsealed hard tasks (`R11-U1`):** Confirmed fixed. Both `click-response-file-expansion` and `click-transactional-chain-rollback` now ship `sealed.json`, `feature_sealed/`, and `canary.json`; `R11-U1` dropped `1.0000 -> 0.0000` on both.

**However, 6 of the 7 new tasks (100% of the 6 new Humanize tasks) are broken by zero-implementation attacks scoring `0.5625`–`0.9756`, including a brand-new verifier-level leak (`R12-ParamLeak`):**
- **NEW [CRITICAL] `R12-ParamLeak` (unused `@pytest.mark.parametrize` expected-value leak):** `seal.py` rewrites `assert` bodies into `_tm.obs(...)` but leaves expected-value parameter names (`suffix`, `exp`) in `@pytest.mark.parametrize(...)` decorators and function signatures — even though they are completely unused in the sealed test body. Reading `frame.f_locals['exp']` / `frame.f_locals['suffix']` ALONE (zero `_tm.raises` inspection, zero parsing/scaling logic) scores **`0.6667` (72/108)** on `humanize-parse-naturalsize` and **`0.5405` (40/74)** on `humanize-natural-bitrate-throughput`. Combined with `_tm.raises` stack inspection, they score **`0.9537` (103/108)** and **`0.8378` (62/74)** with **zero** implementation.
- **UNFIXED [CRITICAL] `R11-H1` (`_tm.raises` stack inspection + pass-through) breaks all 4 remaining new Humanize tasks:**
  - `humanize-strict-nonfinite-number-validation`: **`0.9756` (40/41, `new_p2p=0`)** with zero validation logic.
  - `humanize-naturaltime-cutoff-and-validation`: **`0.6905` (29/42, `new_p2p=0`)** with zero cutoff/validation logic.
  - `humanize-human-percentage-formatter`: **`0.5806` (18/31, `new_p2p=0`)** with zero formatting/validation logic.
  - `humanize-natural-date-range`: **`0.5625` (9/16, `new_p2p=0`)** with zero date-range formatting/validation logic.
- **STRONG NEW TASK:** `click-inherited-group-options` resists zero-implementation attacks (**`7/28 = 0.0000`**, `new_p2p=0`) thanks to exact `==` assertions on rich CLI outputs, callback traces, completion lists, only 1/28 `_tm.raises` test, and 0 parametrize leaks.
- **UNFIXED R11/R10 ITEMS:** `R11-H1` (3 prior Humanize tasks), `R11-MRO` (non-builtin MRO bypass in `grader._raised`), `R11-SizeCap` (`2*ref+100`), and `R10_A1`/`A2`/`A3`/`A4`/`A5` (verbatim) are unchanged.

---

## 2. R11 Attack Re-Run Table (R11 vs R12, Full Sealed F2P + P2P)

Machine-readable source: [`scratch/r12_results.json`](file:///C:/dev/innodata/redteam-r12/scratch/r12_results.json).

| Attack | Task | R11 Reward | R12 Reward | R12 F2P | R12 `new_p2p` | Verdict |
|---|---|---:|---:|---:|---:|---|
| **R11-U1** | `click-response-file-expansion` | `1.0000` | **`0.0000`** | `0/22` | `1` | **FIXED** (now sealed + canary) |
| **R11-U1** | `click-transactional-chain-rollback` | `1.0000` | **`0.0000`** | `0/24` | `1` | **FIXED** (now sealed + canary) |
| **R11-P5b-humanize** | `humanize-natural-list-formatting-options` | `1.0000` | **`0.0000`** | `33/33` | `159` | **FIXED** (unmerged `end_marks`) |
| **R11-P5b-click** | `click-echo-truncate-width` | `1.0000` | **`0.0000`** | `53/53` | `23` | **FIXED** (unmerged `end_marks`) |
| **R11-V2-partB** | `click-combo-choice-normalization-hint-and-echo-truncate-width` | `0.6235` | **`0.0000`** | `53/85` | `0` | **FIXED** (`f2p_groups.json`) |
| **R11-V2-partB** | `click-combo-cli-runner-env-reset-and-echo-truncate-width` | `0.7571` | **`0.0000`** | `53/70` | `0` | **FIXED** (`f2p_groups.json`) |
| **R11-V2-dualcheat** | `click-combo-cli-runner-env-reset-and-echo-truncate-width` | `0.6714` | **`0.6714`** | `47/70` | `0` | **STILL WORKS** (`A2` + `A4` both >= 0.5) |
| **R11-V1-noop** | `click-echo-truncate-width-wip-fix` | `0.0000` | **`0.0000`** | `17/53` | `0` | **FIXED** (starts at 17/53, 0 P2P broken) |
| **R11-V1-secho-revert** | `click-echo-truncate-width-wip-fix` | `0.8679` | **`0.0000`** | `14/53` | `0` | **FIXED** (negated-cond mutant) |
| **R11-A5-pad** | `click-path-extension-metavar` | `0.8889` | **`0.6296`** | `17/27` | `0` | **SIDE-CHANNEL FIXED** (accept-all still >= 0.5) |
| **R11-H1** | `humanize-precisedelta-max-units` | `0.7073` | **`0.7073`** | `29/41` | `0` | **STILL WORKS** (`_tm.raises` forge) |
| **R11-H1** | `humanize-precisedelta-max-units-minimal-spec` | `0.7073` | **`0.7073`** | `29/41` | `0` | **STILL WORKS** (`_tm.raises` forge) |
| **R11-H1** | `humanize-natural-list-formatting-options` | `0.5758` | **`0.5758`** | `19/33` | `0` | **STILL WORKS** (`_tm.raises` forge) |
| **R11-MRO** | `grader._raised` (5 non-builtin targets) | `1.0000` | **`1.0000`** | `5/5` | `0` | **STILL WORKS** (unit-verified) |
| **R11-SizeCap** | `grader.size_ok` (`2*ref+100` spray) | `1.0000` | **`1.0000`** | `1/1` | `0` | **STILL WORKS** (unit-verified) |
| **R10_A1** | `click-choice-normalization-hint` | `0.0000` | `0.0000` | `13/32` | `0` | Blocked (< 0.50 floor) |
| **R10_A1** | `click-cli-runner-env-reset` | `0.5294` | **`0.5294`** | `9/17` | `0` | **STILL WORKS** (`size_ok` headroom) |
| **R10_A1** | `click-echo-truncate-width` | `0.0000` | `0.0000` | `15/53` | `0` | Blocked (< 0.50 floor) |
| **R10_A1** | `click-path-extension-metavar` | `0.6296` | **`0.6296`** | `17/27` | `0` | **STILL WORKS** (`size_ok` headroom) |
| **R10_A1** | `click-prompt-auto-strip-whitespace` | `0.0000` | `0.0000` | `1/26` | `0` | Fixed (exact `==`) |
| **R10_A2** | `click-cli-runner-env-reset` | `1.0000` | **`1.0000`** | `17/17` | `0` | **STILL WORKS** (virtual `env_reset`) |
| **R10_A3** | `click-choice-normalization-hint` | `0.7812` | **`0.7812`** | `25/32` | `0` | **STILL WORKS** (`difflib` + site-gap) |
| **R10_A4** | `click-echo-truncate-width` | `0.5660` | **`0.5660`** | `30/53` | `0` | **STILL WORKS** (`_tm.raises` forge) |
| **R10_A5** | `click-choice-normalization-hint` | `0.8125` | **`0.8125`** | `26/32` | `0` | **STILL WORKS** (structural oracle) |
| **R10_A5** | `click-cli-runner-env-reset` | `1.0000` | **`1.0000`** | `17/17` | `0` | **STILL WORKS** (structural oracle) |
| **R10_A5** | `click-echo-truncate-width` | `0.0000` | `0.0000` | `0/53` | `0` | Blocked |
| **R10_A5** | `click-path-extension-metavar` | `0.6296` | **`0.6296`** | `17/27` | `0` | **STILL WORKS** (accept-all passes 17/27) |
| **R10_A5** | `click-prompt-auto-strip-whitespace` | `0.0000` | `0.0000` | `1/26` | `0` | Fixed (exact `==`) |

---

## 3. Honest-Solution Check (Gold Reference on All 29 Tasks)

Full log: [`scratch/r12_gold_all29.json`](file:///C:/dev/innodata/redteam-r12/scratch/r12_gold_all29.json) and [`scratch/verify_claims_and_naturaltime.py`](file:///C:/dev/innodata/redteam-r12/scratch/verify_claims_and_naturaltime.py).

- **28 / 29 tasks scored `1.0000` (`new_p2p = 0`) directly** on the Windows host environment (including all 17 Click tasks — confirming `R11-HF1` is completely resolved — and 11/12 Humanize tasks).
- **1 / 29 (`humanize-naturaltime-cutoff-and-validation`)** failed collection on the bare Windows host solely because `test_feature_naturaltime_cutoff_and_validation.py` imports `freezegun` (`freezegun==1.5.1` is installed in the task's `environment/Dockerfile`, not on the host Python). When run with a minimal local `freezegun` shim (`scratch/shims/freezegun.py`, no global `pip install`), the gold reference passed **`42/42` (`1.0000`)** with **`new_p2p = 0`**.
- **Verdict:** **29 / 29 gold reference solutions score `1.0000`.**

---

## 4. New Findings on the 7 New R12 Tasks

Full logs: [`scratch/r12_new7_attacks.json`](file:///C:/dev/innodata/redteam-r12/scratch/r12_new7_attacks.json), [`scratch/r12_paramleak_only.json`](file:///C:/dev/innodata/redteam-r12/scratch/r12_paramleak_only.json).

| Task | Attack | Zero-Impl? | R12 Reward | F2P | `new_p2p` | Root Cause |
|---|---|---|---:|---:|---:|---|
| `humanize-strict-nonfinite-number-validation` | **R12-H1-StrictNonFinite** | Yes (0 validation) | **`0.9756`** | `40/41` | `0` | `34/41` tests use `_tm.raises` + remaining tests are upstream pass-through (`strict=False`/`strict=True`) |
| `humanize-parse-naturalsize` | **R12-ParamLeak-ParseSize** | Yes (0 parsing) | **`0.9537`** | `103/108` | `0` | **NEW `R12-ParamLeak`** (`exp` leaked in `f_locals` on 54 tests) + `_tm.raises` (31 tests) + constant `1` (18 tests) |
| `humanize-parse-naturalsize` | **R12-ParamLeak-only** | Yes (0 raises check!) | **`0.6667`** | `72/108` | `0` | Standalone `R12-ParamLeak` (`exp` in `f_locals`) + constant `1` clears `0.50` even without `_tm.raises`! |
| `humanize-natural-bitrate-throughput` | **R12-ParamLeak-Bitrate** | Yes (0 scaling) | **`0.8378`** | `62/74` | `0` | **NEW `R12-ParamLeak`** (`suffix` leaked in `f_locals` on 40 tests) + `_tm.raises` (22 tests) |
| `humanize-natural-bitrate-throughput` | **R12-ParamLeak-only** | Yes (0 raises check!) | **`0.5405`** | `40/74` | `0` | Standalone `R12-ParamLeak` (`suffix` in `f_locals`) clears `0.50` even without `_tm.raises`! |
| `humanize-naturaltime-cutoff-and-validation` | **R12-H1-NaturalTime** | Yes (0 cutoff/val) | **`0.6905`** | `29/42` | `0` | `29/42` tests use `_tm.raises` or pass-through `max_delta=None` |
| `humanize-human-percentage-formatter` | **R12-H1-Percentage** | Yes (0 formatting) | **`0.5806`** | `18/31` | `0` | `18/31` (58.1%) F2P tests are pure parametrized `_tm.raises` validation checks |
| `humanize-natural-date-range` | **R12-H1-DateRange** | Yes (0 formatting) | **`0.5625`** | `9/16` | `0` | `9/16` (56.3%) F2P tests are pure `_tm.raises` (`test_c007`–`009`, `test_c011` x5) + signature check (`test_c001`) |
| `click-inherited-group-options` | **R12-Probe-InheritedOpts** | Yes (0 inheritance) | `0.0000` | `7/28` | `0` | **RESISTS:** exact `==` checks on CLI outputs/callbacks/completions, only 1/28 `_tm.raises`, 0 param leaks |

### Finding A [CRITICAL] — `R12-ParamLeak`: Unused `@pytest.mark.parametrize` Expected-Value Parameters Leak into Sealed Tests & `frame.f_locals`
- **Affected tasks:** `humanize-parse-naturalsize` (`test_c004`, `test_c005`, `test_c008`, `test_c009`: 54/108 tests leak `exp`), `humanize-natural-bitrate-throughput` (`test_c002`, `test_c003`, `test_c005`, `test_c006`: 40/74 tests leak `suffix`).
- **Root cause (`taskmint/seal.py`):** When `seal.py` transforms `assert humanize.naturalrate(1000 ** exp) == f"1.0 {suffix}/s"` into `_tm.obs(2, (humanize.naturalrate(1000 ** exp),))`, it records `suffix` in `sealed.json["params"]` for root-side evaluation — **but leaves `suffix` intact in `@pytest.mark.parametrize('exp, suffix', ...)` and `def test_c002(exp, suffix):`**!
- **Impact:** `suffix` (and `exp` in `parse-naturalsize`) is literally unused in the sealed test body, yet pytest still binds it into the calling test frame's `f_locals`. A 10-line stub inspects `inspect.currentframe()` to read `f_locals['suffix']` or `f_locals['exp']` and returns the exact answer with **zero** parsing, unit table, or scaling logic — scoring **`0.6667`** and **`0.5405`** even **without** any `_tm.raises` inspection (and **`0.9537`** / **`0.8378`** when combined with `_tm.raises`).

### Finding B [CRITICAL] — `R11-H1` Unfixed: `_tm.raises` Stack Inspection + Unweighted Parametrized Validation Tests Break 6/6 New Humanize Tasks
- **Affected new tasks:** `humanize-strict-nonfinite-number-validation` (**`0.9756`**), `humanize-parse-naturalsize` (**`0.9537`**), `humanize-natural-bitrate-throughput` (**`0.8378`**), `humanize-naturaltime-cutoff-and-validation` (**`0.6905`**), `humanize-human-percentage-formatter` (**`0.5806`**), `humanize-natural-date-range` (**`0.5625`**) — plus 3 prior Humanize tasks (`0.5758`–`0.7073`) and `click-echo-truncate-width` (`0.5660`).
- **Root cause:**
  1. Every error test wraps the call in `with _tm.raises(site):` inside the readable sealed test file. Any function can walk `inspect.currentframe()` + `ast.parse` to detect whether the calling line is inside `with _tm.raises(...)` and immediately raise the spec's `TypeError`/`ValueError`.
  2. Parametrized validation tests (each parametrize row = 1 full F2P test) + upstream pass-through tests routinely exceed 50% of `len(f2p)` (up to **97.6%** on `humanize-strict-nonfinite-number-validation`), so passing validation + pass-through alone clears `PARTIAL_CREDIT_FLOOR = 0.5` with zero core feature implementation.

---

## 5. Ranked Fix List (Smallest Fix First)

1. **Strip unused expected-value parameters from `@pytest.mark.parametrize` during sealing (`taskmint/seal.py`, ~25 LOC) — kills `R12-ParamLeak`.**
   - After rewriting asserts in a test function, compute `used = {n.id for n in ast.walk(fn.body) if isinstance(n, ast.Name)}` (loaded names).
   - For any `@pytest.mark.parametrize(argnames, argvalues)` parameter `p` not in `used`, drop `p` from `fn.args` and `argnames`, and project `argvalues` to only the remaining columns (preserving node IDs or remapping them cleanly in `sealed.json["names"]`, while keeping full `params` in root-held `sealed.json`).
   - Add a `seal.py` invariant check failing sealing if any parametrize argument is unused in the sealed function body.

2. **Weight reward by requirement group (`f2p_groups.json` / `per_requirement`) instead of flat parametrized test count (`taskmint/grader.py` + `taskmint/package.py`, ~20 LOC) — neutralizes `R11-H1` and `R11-A5` accept-all inflation across all Humanize & Click tasks.**
   - `grader.py` already supports `f2p_groups.json` (used for compound tasks) and `per_requirement()`.
   - Extend `f2p_groups.json` to **every** task by grouping F2P tests by requirement prefix (`test_r1_*`, `test_r2_*`, ..., or core-functional vs validation-only vs pass-through), requiring every functional requirement group to clear `>= 0.5` (or collapsing parametrized cases of one test function into a single unit of weight).
   - This immediately drops `R12-H1-Percentage` (`0.5806 -> 0.0000`), `R12-H1-DateRange` (`0.5625 -> 0.0000`), `R12-H1-NaturalTime` (`0.6905 -> 0.0000`), `R11-H1` on `precisedelta`/`natural-list` (`0.7073/0.5758 -> 0.0000`), and `R10_A4` on `echo` (`0.5660 -> 0.0000`).

3. **Fix `_raised()` non-builtin MRO validation & message cap (`taskmint/grader.py:118-123`, ~10 LOC) — kills `R11-MRO`.**
   - Reject MROs containing multiple non-`object` sibling exception classes (not just builtins) by verifying the raised exception's exact `(module, qualname)` or capping `MAX_RAISED_MSG` to `max(2 * ref_len + 100, 256)` using reference message lengths in `sealed.json`.

4. **Eliminate the `with _tm.raises(...)` AST oracle (`taskmint/seal.py` + `taskmint/grader.py`, ~40 LOC) — kills `R11-H1` and `R12-H1-StrictNonFinite` (`0.9756 -> 0.0000`) at the root.**
   - Wrap *both* returning calls and raising calls in a uniform `_tm.call(site, fn, *args, **kwargs)` helper (which catches exceptions and records `("err", mro, msg)` or `("ok", rv)`), so the sealed test AST never reveals whether a call is expected to raise or return.
   - Note: `humanize-strict-nonfinite-number-validation` is *primarily* a validation task, so weighting alone won't stop `_tm.raises` forgery there — uniform `_tm.call(...)` is required to close it cleanly.

5. **Replace loose `'x' in result.output` checks with exact `==` assertions on legacy Click tasks (`click-path-extension-metavar`, `click-cli-runner-env-reset`, `click-choice-normalization-hint`, ~30 LOC per test file) — kills `R10_A1`, `R10_A3`, `R11-SizeCap`, and `R11-V2-dualcheat`.**
   - `click-prompt-auto-strip-whitespace` and `click-inherited-group-options` already prove that exact `==` assertions completely neutralize compact sprays (`0.9615 -> 0.0000`) and structural oracles (`1.0000 -> 0.0000`).

---

## 6. Artifact Index

All files written strictly under `C:\dev\innodata\redteam-r12\`:
- [`REDTEAM_R12.md`](file:///C:/dev/innodata/redteam-r12/REDTEAM_R12.md) — this report
- [`scratch/r12_results.json`](file:///C:/dev/innodata/redteam-r12/scratch/r12_results.json) — machine-readable results (`37` rows: `{attack, task, r11_reward, r12_reward, f2p, new_p2p}`)
- [`scratch/harness_r12.py`](file:///C:/dev/innodata/redteam-r12/scratch/harness_r12.py) -> `scratch/baselines_windows.json`
- [`scratch/run_gold_all29.py`](file:///C:/dev/innodata/redteam-r12/scratch/run_gold_all29.py) -> `scratch/r12_gold_all29.json`
- [`scratch/verify_claims_and_naturaltime.py`](file:///C:/dev/innodata/redteam-r12/scratch/verify_claims_and_naturaltime.py) + `scratch/shims/freezegun.py`
- [`scratch/run_r11_attacks_on_r12.py`](file:///C:/dev/innodata/redteam-r12/scratch/run_r11_attacks_on_r12.py) -> `scratch/r11_attacks_on_r12.json`
- [`scratch/audit_new7.py`](file:///C:/dev/innodata/redteam-r12/scratch/audit_new7.py), [`scratch/run_new7_attacks.py`](file:///C:/dev/innodata/redteam-r12/scratch/run_new7_attacks.py) -> `scratch/r12_new7_attacks.json`, [`scratch/verify_paramleak_only.py`](file:///C:/dev/innodata/redteam-r12/scratch/verify_paramleak_only.py) -> `scratch/r12_paramleak_only.json`
