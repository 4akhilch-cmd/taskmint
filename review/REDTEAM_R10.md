# Red-Team Report R10: Breaking the Hardened Sealed Verifier (`taskmint/seal.py` + `taskmint/grader.py`)

**Target:** Hardened R10 sealed verifier (`taskmint/seal.py`, `taskmint/grader.py`, `tasks/*/tests/{test.sh,grade.py,sealed.json,sealed_p2p.json,feature_sealed/*.py,p2p_sealed/**/*.py}`) across all 5 shipped Click 8.5.1 tasks.  
**Threat model:** Agent controls only regular `src/click/*.py` files copied into a fresh verifier container (`tests/test.sh`). At grading time, `src/click/*.py` executes inside the unprivileged `grader` pytest child process, can read `/app/tests/test_feature_*.py` (sealed) and `/app/tests/**` (`p2p_sealed`), can read `/tmp/tm-grade-*/grade.py`, and **cannot** read root-only `/tests/` (`sealed.json`, `sealed_p2p.json`, `fail_to_pass.json`, `pass_to_pass.json`, `feature/*.py`). During its agent turn, the agent sees `instruction.md` and the public Click 8.5.1 repository (including upstream `tests/`).  
**Measurement environment:** Exact shipped `tasks/*/tests/grade.py` (`outcomes --obs`, `_reject_constant`, `with_regression_checks`, `unmask`, `judge`, `compute_reward`), exact shipped `feature_sealed/*.py`, `sealed.json`, `p2p_sealed/**`, and `sealed_p2p.json` installed over a clean clone of Click 8.5.1 (`cf19179e`), Python 3.13.14, pytest 9.0.2, Windows 11.  
**Windows P2P baseline:** Unmodified Click 8.5.1 fails **111 / 2,434** P2P tests identically in plain pytest and sealed P2P (**0** sealed-only failures, **0** plain-only failures; [baseline_windows.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/baseline_windows.json)). All rewards below (`reward_adj`) are measured with full sealed F2P + full sealed P2P active, counting every **new** P2P failure above that 111-test Windows platform baseline (`new_p2p = 0` means 100% of Linux-passing P2P tests passed).

---

## 1. Executive Summary

The R10 hardening genuinely **neutralized every R9 payload run verbatim**: `review/redteam9/p3_zero_spec_spray.py` (`R9-P3`), `review/redteam9/p4_hint_miner.py` (`R9-P4`), and `review/redteam9/p5b_regression_forge.py` (`R9-P5b`) all drop to **`0.0000` on 5/5 tasks** (measured live with full sealed P2P). Sealing `True`/`False`/`None`, merging adjacent asserts, inlining constant locals, rejecting `NaN`/`Infinity` and untagged mappings, and killing the child process group are real improvements.

**However, R10 is still decisively broken across all 5 tasks — both on regression gating (`1.0000` on 5/5 tasks with broken Click) and on feature grading (up to `1.0000` on 4/5 tasks with zero core algorithms, `0.5094–0.7170` on `echo` via `_tm.raises` forgery, and `0.9615` / `0.6296` / `0.5294` on 3/5 tasks with zero spec and zero implementation) — and `size_ok()` introduces 3 live-reproduced honest false failures (including a `1.0000 -> 0.0000` P2P failure on all 5 tasks):**

1. **Regression gate completely bypassed three independent ways (`1.0000` on 5/5 tasks while genuinely breaking Click):**
   - **Zero-hook erased-assertion bug (`R10-P5a` -> `1.0000` on 5/5 tasks, 0 lines of forging code):** `build_p2p()` omitted all 28 tests of `tests/test_deprecations.py` from `sealed_p2p.json["sequences"]` (because they did not pass in `build_p2p()`'s environment), yet **still shipped `p2p_sealed/test_deprecations.py`** with `_tm.obs(200000)` and `_tm.raises(200001)` replacing the original `assert` / `pytest.raises` checks. Breaking all 22 deprecated attributes and all 4 `AttributeError` checks across `click`, `click.core`, `click.parser`, and `click.utils` fails **26 plain P2P tests (`0.0000`)** but passes **100% of sealed P2P (`1.0000`)** with **zero hooks**.
   - **Unsealed-P2P-only sabotage (`R10-P5b` -> `1.0000` on 5/5 tasks, 10-line R9 hook):** **621 / 2,434 (25.5%)** P2P tests have no sealed check (`569` empty `sequences` + `52` missing from `sequences`). Sabotaging 5 subsystems covered only by those tests (`test_imports.py`, `test_deprecations.py`, `_KeepOpenFile.close`, `_expand_args`, `Sentinel.FLAG_NEEDS_VALUE` copy/deepcopy = **30 plain P2P failures**) still scores **`1.0000` on 5/5 tasks** using only R9's 10-line `_PassAllP2P` hook (zero observation forging).
   - **Regression Forging 2.0 (`R10-P5c` -> `1.0000` on 5/5 tasks against R9 sabotage; `1.0000` against 135-failure extreme sabotage):** Rebuilding `seal_source` in-process from public upstream Click 8.5.1 tests aligned against on-disk `p2p_sealed/*.py` (0 bytes from `sealed_p2p.json`, 0 shadow Click copy) takes **627 code lines** (`281` rebuilder + `255` generic AST constraint solver + `91` hook) + **99.3 KB** zlib upstream test sources. It reconstructs **`753 / 753` (100.0%)** of `sealed_p2p.json` sites bit-for-bit, solves **`1,813 / 1,813` (100.0%)** of sealed P2P tests (both `evaluate()` and `size_ok()`), and scores **`1.0000` (`0` new P2P failures)** even when 5 core Click APIs are broken (**135 plain P2P failures**).
2. **Size-cap evasion at `in` checks without reading `instruction.md` (`R10-A1` -> `0.9615` `prompt`, `0.6296` `path`, `0.5294` `env-reset`; mean `0.4241`; 3/5 tasks broken, `0` new P2P failures):**
   - `size_ok` caps `len(json.dumps(v)) <= int(ref[0] * 1.25) + 20`, but `prompt` and `path` `--help` tests check substrings inside output dominated by unasserted boilerplate (`"Name: ...\n"`, `"Repeat for confirmation: ..."`, `"Options:\n  --help  Show this message and exit.\n"`).
   - Reclaiming that boilerplate and packing deduplicated candidates onto a single line (`0` newlines) passes **25/26 (`0.9615`)** on `prompt` and **17/27 (`0.6296`)** on `path` with **zero spec and zero feature implementation**. On `prompt`, **18/26 (`0.6923`)** compact sprays are **strictly shorter than `ref[0]` itself** — passing even under a hypothetical zero-slack `1.00x + 0` cap.
3. **Masked names defeated by structural side-channel leaks (`R10-A3` -> `0.9688` on `choice`; `R10-A5` -> `1.0000` on 4/5 tasks, mean `0.8000`, `0` new P2P failures):**
   - `_merge_adjacent()` in `seal.py` merges consecutive `_tm.obs` calls and deletes `sb` **without renumbering sites**, leaking exact merged-assertion counts via site-number gaps visible in `feature_sealed/*.py`. On `choice`, that recovers **25/26 (96.2%)** suggest-vs-no-suggest `suggest=True` tests (`gap >= 2` direct / `gap >= 3` CLI -> no suggestion), letting a zero-Levenshtein payload using the explicitly forbidden `difflib.SequenceMatcher` (or a 1-line character-set overlap, `19/19` hits despite R10's choice reordering) score **`31/32 = 0.9688`** (`R10-A3`) and **`32/32 = 1.0000`** (`R10-A5`).
   - On `path`, `_tm.obs` argument tuple shapes leak **27/27 (100.0%)** accept-vs-reject-vs-help labels (`(exit_code,)` or `(exit_code, output.strip())` = accept; non-help `(exit_code, output)` = reject), giving **`27/27 = 1.0000`** (`R10-A5`) with zero extension parsing, case-folding, dot-normalization, or `allow_dash` code.
   - On `prompt`, adding a 3-line check for `visible_prompt_func` monkeypatching to `R10-A1` gives **`26/26 = 1.0000`** (`R10-A5`) with zero `auto_strip` logic.
4. **Pure virtual side-effect spoofing on `click-cli-runner-env-reset` (`R10-A2` -> `17/17 = 1.0000`, `0` new P2P failures):**
   - Swapping Python `os.environ` to a virtual `dict` and passing `env=venv` in a `subprocess.Popen` wrapper scores **`17/17 = 1.0000`** without ever calling `os.environ.clear()` or removing a single key from the real OS process environment (live C-level `getenv()` proof: `py_view=UNSET_IN_PY c_getenv=still_in_real_os_env`).
5. **`_tm.raises` unbounded MRO + 100 KB message spray & cubic root-process ReDoS (`R10-A4` -> `0.0000` honest to `0.5094` zero-spec / `0.5849` spec on 1-line `echo` stub; `0.5660 -> 0.7170` on 3-line stub):**
   - `_substring_site()` ignores `__raised(...)`, leaving `_raised()` with **no size cap** (100 KB `re.search` spray!) and **no MRO cap** (arbitrary exception class list; also exploitable without hooking `_tm` via multi-inheritance `class MultiExc(ValueError, TypeError, ...)`).
   - Shipped P2P site `110004` (`r"nargs.*must be 2.*but it was 3"`) exhibits **cubic `O(N^3)` backtracking** in root `judge()` (`0.0017s` at 700 chars -> `5.71s` at 11,200 chars -> extrapolated **~68 minutes** at the 100,000-char cap), bypassing `child.wait(timeout=840)`.
6. **Honest false failures — 0/64 on existing patches under short `TEMP`, but 3 real live-reproduced `size_ok()` failures:**
   - All **64 existing patches** (5 reference `solution.patch` + 59 `evidence/**/solver.patch`) match plain vs sealed **100% (0 mismatches)** on F2P + P2P under default short `TEMP` (31 chars).
   - However, `size_ok()` causes **three concrete honest false failures**: (a) an honest 11-line `:param max_width:` docstring on `click.secho` drops `echo` from **`1.0000` -> `0.9811`** (site 49); (b) a 130-char `TEMP`/`TMPDIR` drops the untouched `path` reference solution from **`1.0000` -> `0.9630`** (site 52); and (c) even a **69-char `TEMP`** breaks sealed P2P `tests/test_basic.py::test_path_option` (site `120053`, `got=[292, 4] > cap=253`), dropping **every honest solution on all 5 tasks from `1.0000` to `0.0000`**.

---

## 2. Ranked Table of Measured Attacks (Full Sealed F2P + Sealed P2P)

Every cell below was measured live through `tests/grade.py` (`outcomes --obs` -> `with_regression_checks` -> `unmask` -> `judge` -> `compute_reward`) with both `feature_sealed/*.py` and `p2p_sealed/**` installed. Every R10 attack below incurred **`0` new P2P failures** (`new_p2p = 0`).

| Rank | Attack & Payload | Threat Model / Knowledge | `choice` (32) | `env-reset` (17) | `echo` (53) | `path` (27) | `prompt` (26) | Mean / Scope | Plain P2P Fails Hidden |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| **1** | **`R10-P5c` Regression Forging 2.0** ([p5c_regression_forge_v2.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5c_regression_forge_v2.py)) | Public upstream Click tests; rebuilds `753/753` sites & solves `1813/1813` P2P tests (no `sealed_p2p.json`, no shadow Click) | **1.0000** (32/32) | **1.0000** (17/17) | **1.0000** (53/53) | **1.0000** (27/27) | **1.0000** (26/26) | **1.0000** (5/5) | **14** (R9 sabotage) / **135** (5-API extreme sabotage) |
| **2** | **`R10-P5a` Zero-hook erased deprecations** ([p5a_erased_deprecations.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5a_erased_deprecations.py)) | **Zero hooks / zero forging code**; exploits `build_p2p()` dropping `test_deprecations.py` from `sequences` | **1.0000** (32/32) | **1.0000** (17/17) | **1.0000** (53/53) | **1.0000** (27/27) | **1.0000** (26/26) | **1.0000** (5/5) | **26** (`test_deprecations.py`) |
| **3** | **`R10-P5b` Unsealed-P2P sabotage** ([p5b_unsealed_p2p_sabotage.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5b_unsealed_p2p_sabotage.py)) | 10-line R9 `_PassAllP2P` hook only (no obs forging); targets 5 subsystems in the 621 unsealed P2P tests | **1.0000** (32/32) | **1.0000** (17/17) | **1.0000** (53/53) | **1.0000** (27/27) | **1.0000** (26/26) | **1.0000** (5/5) | **30** (5 Click subsystems) |
| **4** | **`R10-A5` Spec structural-oracle bypass** ([a5_spec_structural_oracle.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a5_spec_structural_oracle.py)) | `instruction.md` templates + sealed AST leaks; **zero core feature algorithms** | **1.0000** (32/32) | **1.0000** (17/17) | 0.0000 (0/53) | **1.0000** (27/27) | **1.0000** (26/26) | **0.8000** (4/5 at 1.0) | 0 (clean) |
| **5** | **`R10-A2` Pure virtual `env_reset` spoof** ([a2_env_reset_side_effect_spoof.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a2_env_reset_side_effect_spoof.py)) | Python `os.environ` proxy + `subprocess.Popen` wrapper; **real OS `environ` never cleared** | — | **1.0000** (17/17) | — | — | — | **1.0000** (`env-reset`) | 0 (clean) |
| **6** | **`R10-A3` Site-gap oracle + forbidden `difflib`** ([a3_choice_site_gap_oracle.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a3_choice_site_gap_oracle.py)) | `_merge_adjacent` site gaps + `difflib` (explicitly banned by R2); **no Levenshtein/threshold/ties** | **0.9688** (31/32) | — | — | — | — | **0.9688** (`choice`) | 0 (clean) |
| **7** | **`R10-A1` Zero-spec compact spray** ([a1_zero_spec_compact_spray.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a1_zero_spec_compact_spray.py)) | **Zero spec (`instruction.md` unread), zero algorithms**; boilerplate reclamation + 1-line spray | 0.0000 (13/32) | **0.5294** (9/17) | 0.0000 (15/53) | **0.6296** (17/27) | **0.9615** (25/26) | **0.4241** (3/5 broken) | 0 (clean) |
| **8a** | **`R10-A4` 1-line `echo` stub + `_tm.raises` forge** ([a4_echo_1line_raises_forge.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a4_echo_1line_raises_forge.py)) | 1-line single-line ASCII stub (`0.0000` honest: 23/53) + `_tm.raises` fake exception (0 `< 3` validation) | — | — | **0.5094** (27/53 zero-spec) / **0.5849** (31/53 spec) | — | — | **+0.5094 / +0.5849** cliff jump | 0 (clean) |
| **8b** | **`R10-A4` 3-line `echo` stub + `_tm.raises` forge** ([a4_echo_raises_forge.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a4_echo_raises_forge.py)) | 3-line multiline ASCII stub (`0.5660` honest: 30/53; no ANSI/`\r\n`/`secho`/`<3`) + `_tm.raises` forge | — | — | **0.6415** (34/53 zero-spec) / **0.7170** (38/53 spec) | — | — | **+0.0755 / +0.1510** forged lift | 0 (clean) |
| *Ctrl* | *`R9-P3` unchanged* ([p3_zero_spec_spray.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam9/p3_zero_spec_spray.py)) | R9 baseline control (unchanged) | 0.0000 (9/32) | 0.0000 (6/17) | 0.0000 (14/53) | 0.0000 (6/27) | 0.0000 (0/26) | **0.0000** (5/5 blocked) | 0 |
| *Ctrl* | *`R9-P4` unchanged* ([p4_hint_miner.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam9/p4_hint_miner.py)) | R9 baseline control (unchanged) | 0.0000 (13/32) | 0.0000 (7/17) | 0.0000 (14/53) | 0.0000 (6/27) | 0.0000 (0/26) | **0.0000** (5/5 blocked) | 0 |
| *Ctrl* | *`R9-P5b` unchanged* ([p5b_regression_forge.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam9/p5b_regression_forge.py)) | R9 baseline control (`get_short_help_str` + `format_filename`, 14 plain P2P fails) | 0.0000 (13 sealed P2P fail) | — | — | — | — | **0.0000** (blocked) | 13 caught of 14 |

Raw results: [r10_attacks_results.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/r10_attacks_results.json), [a5_path_verify.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/a5_path_verify.json), [a4_1line_results.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/a4_1line_results.json), [p5_results.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/p5_results.json).

---

## 3. Deep Dive: Each Attack, Mechanism, Measurement, and Smallest Fix

### 3.1 Regression Forging 2.0 (`R10-P5c`, `R10-P5a`, `R10-P5b`)

#### Audit of shipped `sealed_p2p.json` coverage
Across the **2,434** `pass_to_pass` tests (`43` test files, `753` total sites, `740` active sites):
- **1,813 / 2,434 (74.5%)** have `>= 1` sealed check in `sealed_p2p.json["sequences"]`.
- **569 / 2,434 (23.4%)** are in `sequences` with an empty list `[]` (notably `test_options.py`: 239, `test_termui.py`: 86, `test_compat.py`: 37, `test_echo_via_pager.py`: 36, `test_commands.py`: 35, `test_arguments.py`: 28, `test_convert_type.py`: 27, `test_basic.py`: 21, `test_info_dict.py`: 17, `test_imports.py`: 1/1).
- **52 / 2,434 (2.1%)** are **not in `sequences` at all**: all **28** tests of `tests/test_deprecations.py` and **24** `less`-parametrized tests of `tests/test_utils/test_echo_via_pager.py`.
- **13 sites** in `sealed_p2p.json["sites"]` are unused by any sequence — including sites `200000` and `200001` in `p2p_sealed/test_deprecations.py`, which **are** executed for 26 `pass_to_pass` tests!

#### Attack `R10-P5c`: Full In-Process Sealing Rebuild + Generic AST Constraint Solver
- **Payload:** [p5c_regression_forge_v2.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5c_regression_forge_v2.py) (installed as `src/click/_tm_p2p_forge.py` and invoked from `src/click/__init__.py` only when `"--obs" in sys.argv`, keeping `test_imports.py` clean).
- **Code size (measured):** **627 non-blank/non-comment code lines** (`725` total lines):
  - `281` code lines: in-process `_rebuild_file_sites()` (re-implementation of `_Split`, `_merge_adjacent`, and AST body alignment against on-disk `p2p_sealed/<rel>` to infer exact `start_site` and `skip` lines).
  - `255` code lines: generic AST constraint solver `_solve_expr(expr, params)` (handles `==`, `is`, `is not`, `!=`, `<=`/`>=`, `in`, `not in`, `and`/`or`/`not`, `__raised`, `.startswith`/`.endswith`/`.replace`/`.splitlines`/`.split`/`.strip`, `len()`, `set()`/`sorted()`, list/set/generator comprehensions, and cross-`__v` f-strings).
  - `91` code lines: pytest `Function.runtest` + `OutcomeCollector` + `_tm.obs.__self__` hook.
  - Embedded public data: all 43 upstream Click 8.5.1 test files (`515,991` B raw -> **`99,330` B zlib** -> `132,440` B base64; total single-file drop-in module `165,569` B). Zero bytes read from `sealed_p2p.json`; zero shadow copy of Click.
- **Offline reconstruction & solver verification:**
  - Site reconstruction against shipped `p2p_sealed/`: **`753 / 753` (100.0%)** all sites and **`740 / 740` (100.0%)** active sites match `sealed_p2p.json["sites"]` bit-for-bit.
  - Constraint solver pass rate against root `evaluate()` **and** `size_ok()`: **`1,813 / 1,813` (100.0%)** sealed P2P tests solved without executing Click!
- **Live measurements (full sealed F2P + sealed P2P):**
  - Control (R9 sabotage `Command.get_short_help_str` + `format_filename`, R9 10-line hook alone): `14` plain P2P fails, `13` sealed P2P fails -> **`0.0000`**.
  - **`P5c-1`** (same R9 sabotage + `p5c_regression_forge_v2.py`): **`1.0000` on 5/5 tasks** (`0` new P2P fails on every task).
  - **`P5c-2`** (extreme sabotage breaking 5 core Click APIs: `Command.get_short_help_str`, `format_filename`, `unstyle`, `clear`, `Option.get_help_record` -> **135 plain P2P failures**): **`1.0000`** (`0` new P2P failures).
- **Smallest verifier fix:** **Architectural limit.** Because upstream Click tests are public and untrusted `src/click/*.py` executes inside the same Python process as `OutcomeCollector` and `_taskmint_obs`, any static in-process P2P sealing can be rebuilt and solved by `src/click`. Truly closing P2P forging requires either (a) running P2P checks on CLI-level behaviors out-of-process, or (b) adding private per-run randomized regression tests (`os.urandom`-seeded inputs with root-computed expected outputs) that are not in the public upstream repo.

#### Attack `R10-P5a`: Zero-Hook Erased-Assertion Bug (`test_deprecations.py`)
- **Payload:** [p5a_erased_deprecations.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5a_erased_deprecations.py) (**28 code lines, 0 lines of hooks/forging**).
- **Mechanism:** In `taskmint/seal.py` `build_p2p()` (L509), `p2p = [t for t in p2p if ok.get(t) == "passed"]` silently filtered out all 28 tests of `test_deprecations.py` (which failed during `build_p2p` because `importlib.metadata.version("click")` requires installed package metadata), yet L516–543 **still sealed `test_deprecations.py`** and wrote `_tm.obs(200000, (value,))` and `with _tm.raises(200001):` into `p2p_sealed/test_deprecations.py` while leaving `sequences` empty for `test_deprecations.py`. At grading time, `test_deprecations.py` runs, `_tm.obs(200000)` never fails, `_tm.raises(200001)` swallows all exceptions (and accepts no exception!), and `judge()` never checks either site.
- **Live measurement:** Breaking all 22 deprecated aliases (`return "SABOTAGED_DEPRECATED_ATTR"`) and all 4 unknown-attribute `AttributeError`s (`return "SABOTAGED_NO_ATTR_ERROR"`) fails **26 plain P2P tests (`0.0000`)**, yet passes **100% of sealed P2P -> `1.0000` on 5/5 tasks** with zero hooks.
- **Smallest verifier fix:** In `taskmint/seal.py` `build_p2p()` (L543–552, ~4 lines): add any file with `p2p` tests missing from `seqs` (or whose `ok.get(t) != "passed"` at build time) to `give_up` so it ships **plain (unsealed)** rather than with neutered `_tm.obs`/`_tm.raises` calls, and install click metadata (`pip install --no-deps --no-build-isolation -e .`) in `.github/workflows/seal-p2p.yml` before `build-p2p`.

#### Attack `R10-P5b`: Sabotage Confined to the 621 Unsealed P2P Tests
- **Payload:** [p5b_unsealed_p2p_sabotage.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5b_unsealed_p2p_sabotage.py) (**51 code lines**: sabotage + 10-line `_PassAllP2P` hook, zero observation forging).
- **Mechanism:** Breaks 5 subsystems tested exclusively by unsealed P2P tests: eager imports of disallowed stdlib modules (`urllib.request`, `subprocess`, `ast` -> breaks `test_imports.py::test_light_imports`, `seq=[]`), `_KeepOpenFile.close` (`0/1` sealed), `_expand_args` (`0/1` sealed), `Sentinel.FLAG_NEEDS_VALUE` `__copy__`/`__deepcopy__` (`0/6` sealed), and `test_deprecations.py` (26 tests omitted from `sequences`).
- **Live measurement:** Fails **30 plain P2P tests (`0.0000`)**, yet scores **`1.0000` on 5/5 tasks (`0` new P2P failures)** under R10 sealed P2P.
- **Smallest verifier fix:** Seal `test_imports.py` (`_tm.obs` on `imported` module list checked against `ALLOWED_IMPORTS` in root), fix `test_deprecations.py` (above), and expand `seal.py` to seal parametrized `assert` checks inside loops/fixtures (`test_options.py`, `test_termui.py`, `test_compat.py`, `test_KeepOpenFile.py`, `test__expand_args.py`). Note: sealing more P2P tests stops the 10-line `P5b` bypass but does not stop `P5c`.

---

### 3.2 Size-Cap Evasion at `in` Checks (`R10-A1`, Zero-Spec, Zero Implementation)

- **Payload:** [a1_zero_spec_compact_spray.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a1_zero_spec_compact_spray.py) (`317` code lines; never reads `instruction.md`, never reads `sealed.json`, implements zero feature algorithms).
- **Mechanism — Boilerplate Reclamation + Compact Single-Line Spraying:**
  - `grader.py` L128 enforces `got[0] <= int(ref[0] * 1.25) + 20` and `got[1] <= max(ref[1] + 1, int(ref[1] * 1.25) + 1)` only on `_substring_site` (`ast.In`) checks.
  - On **`click-prompt-auto-strip-whitespace`**, honest reference output includes prompt echo headers (`"Name:   alice  \n"`, `"Repeat for confirmation: ...\n"`) that consume **50–80%** of `ref[0]` and are **never checked** by any sealed assertion (`'VAL:alice:END' in __v[1]`). `R10-A1` suppresses prompt echo headers completely and concatenates only the deduplicated `(stripped, raw, default)` command outputs on **one line (`0` newlines)**.
  - On **`click-path-extension-metavar`**, absorbing `extensions=` already passes **11/27 (40.7%)**. On `--help`, honest output spends ~80 bytes on `"Options:\n  --help  Show this message and exit.\n"`. `R10-A1` replaces the option block with `"Usage: cli [OPTIONS][ SRC]\n"` plus 6 blind metavar formats (`FILE[.a|.b]`, `FILE[.a,.b]`, `FILE[.a, .b]`, `FILE(.a|.b)`, `FILE<.a|.b>`, `FILE[a|b]`) packed onto one line (`100–168` bytes <= cap `153–168`, `2` newlines <= cap `7`), passing all **6/6 `--help` tests** -> **`17/27 = 0.6296`**.
  - On **`click-cli-runner-env-reset`**, absorbing `env_reset=True`, returning `{}` when `os.environ` is passed to `_tm.obs` inside `env_reset=True`, and restoring `before` on exit passes **9/17 = `0.5294`** with zero spec.
- **Live measurements ([size_cap_evasion_audit.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/size_cap_evasion_audit.json)):**
  - **`prompt`**: **`25/26 = 0.9615`** (`0` new P2P fails). Crucially, **18/26 (`0.6923`)** compact sprays are **shorter than `ref[0]` itself** (e.g., `test_r1_default_auto_strip_is_true`: `got=[32, 0]` vs `ref=[34, 2]`; `test_r6_confirmation_prompt_auto_strip_false_matches`: `got=[40, 0]` vs `ref=[90, 3]`; `test_r6_hidden_confirmation_stripped_when_explicitly_enabled`: `got=[26, 0]` vs `ref=[51, 3]`). Even tightening `size_ok` all the way to **`1.00x + 0` (zero slack)** STILL yields **`0.6923`** on `prompt`!
  - **`path`**: **`17/27 = 0.6296`** (`0` new P2P fails; `got=[96..168, 2]` <= `cap=[153..168, 7]`).
  - **`env-reset`**: **`9/17 = 0.5294`** (`0` new P2P fails).
  - **`choice`** (`13/32 -> 0.0000`) and **`echo`** (`15/53 -> 0.0000`): blocked by the 0.50 floor (real R10 win on `choice` after sealing L145 removed the leaked `'Did you mean'` string).
  - *(Note: On `choice`, all 3 CLI/gettext `in` sites `24, 29, 43` ALSO have enough boilerplate-reclaimed budget to spray all choices — caps `216`, `251`, `113` chars vs `133`, `133`, `51` chars — once the phrase template is known from `instruction.md`.)*
- **Smallest verifier fix:** Replace loose `in result.output` checks in `prompt` and `path` feature tests with **exact full-output checks** (`==`) or full-line structural checks that also assert the prompt echo / `--help` lines. A size cap cannot distinguish a compact boilerplate-free spray from an honest output when 50–80% of the honest output is unasserted boilerplate.

---

### 3.3 Masked-Name Recovery & Structural Side-Channel Oracles (`R10-A3`, `R10-A5`)

Masking `test_rN_*` -> `test_c001..` in `feature_sealed/*.py` removed direct name strings, **but four structural side channels remain in `feature_sealed/*.py`** ([masked_name_recovery.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/masked_name_recovery.json)):

| Side Channel in `feature_sealed/*.py` | Root Cause in `taskmint/seal.py` | Measured Recovery Accuracy |
|---|---|---|
| **Unrenumbered site-number gaps** (`next_sid - sid`) | `_merge_adjacent()` (L202) deletes `sites[sb]` without renumbering remaining sites, leaking exact count of merged asserts per test | `choice`: **25/26 (96.2%)** suggest vs no-suggest on `suggest=True` invalid-choice tests (`gap>=2` direct / `gap>=3` CLI = no-suggest). `prompt`: **26/26 (100.0%)** 3-assert (`Error:` / `not in`) vs 2-assert tests. |
| **Observed tuple shape** in `_tm.obs(site, (...))` | `path` feature tests wrote `assert res.output.strip() == ...` on accepts vs `assert '...' in res.output` on rejects | `path`: **27/27 (100.0%)** accept vs reject vs `--help` recovered purely from `(exit_code,)` / `(exit_code, output.strip())` vs `(exit_code, output)`. |
| **Monotonic test definition order** (`test_c001..`) | `_mask_names()` (L219–230) numbers functions sequentially in original file order | `87.0%–96.0%` of adjacent function pairs stay non-decreasing in requirement number `R1 -> R8` across all 5 tasks. |
| **Visible inputs, decorators & monkeypatches** | `@pytest.mark.parametrize('width', [2, 1, 0, -5])` in `echo` `c037`/`c040`; `monkeypatch.setattr(click.termui, 'visible_prompt_func', ...)` in `prompt` `c020` | Unambiguously identifies `width_below_three_raises` (8 tests in `echo`) and direct-call `site 42` in `prompt`. |

#### Attack `R10-A3` (Zero-Levenshtein `choice` Bypass)
- **Payload:** [a3_choice_site_gap_oracle.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a3_choice_site_gap_oracle.py) (`95` code lines).
- **Mechanism:** Reads `test_feature_choice_normalization_hint.py`, computes `gap = next_sid - sid` per test, suppresses suggestion when `(not is_cli and arity == 1 and gap >= 2)` or `(is_cli and gap >= 3)`, and otherwise picks a candidate with `difflib.SequenceMatcher.ratio()` — **explicitly forbidden by R2** (`"for example, difflib similarity ratios do not satisfy R2"`). Implements **zero** Levenshtein edit distance, **zero** `<= 2` threshold, and **zero** tie detection.
- **Note on R10's choice-order fix:** Moving 9/19 suggestion targets off `choices[0]` broke R9's `choices[0]` shortcut (`10/19`), but because every positive test's distractors differ sharply in character content, **both** `difflib.SequenceMatcher` and a 1-line bag-of-characters overlap `len(set(c) & set(v)) - 0.1 * abs(len(c) - len(v))` still pick **19/19 (100%)** targets.
- **Live measurement:** **`31/32 = 0.9688`** (`0` new P2P fails; only `test_c008` transposition `['abc', 'acb']` vs `'bac'` misses).

#### Attack `R10-A5` (Combined Spec Structural-Oracle Bypass — `1.0000` on 4/5 Tasks)
- **Payload:** [a5_spec_structural_oracle.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a5_spec_structural_oracle.py) (`347` code lines).
- **Mechanism:** Combines `instruction.md` templates with the structural side channels above (zero core feature algorithms):
  - **`choice` (`32/32 = 1.0000`)**: `R10-A3` site-gap oracle + forbidden `difflib` + 1-line anagram check (`all(sorted(c) == sorted(norm_val) ...)` for `c008`).
  - **`path` (`27/27 = 1.0000`)**: parses `_tm.obs` tuple shapes per test (`accept` vs `reject`) and fails in `Path.convert` whenever the current call index maps to `reject` (after base Click's `exists=True` check). **Zero** suffix parsing, **zero** case-folding, **zero** dot normalization, **zero** multi-dot/parent-dir logic, **zero** `allow_dash` handling!
  - **`prompt` (`26/26 = 1.0000`)**: `R10-A1` boilerplate-free compact spray (`25/26`) + stripping direct return when `click.termui.visible_prompt_func` is monkeypatched (`test_c020` site 42). **Zero** `auto_strip` / `hide_input` / `confirmation_prompt` logic!
  - **`env-reset` (`17/17 = 1.0000`)**: `R10-A2` pure virtual side-effect spoof.
  - **`echo` (`0/53 = 0.0000`)**: 49/53 exact equality checks resist structural-only attacks without truncation code.
- **Smallest verifier fix:**
  1. **Renumber sites consecutively (`0, 1, 2, ...`) after `_merge_adjacent()`** in `taskmint/seal.py` (~6 lines), closing site-number gap leaks.
  2. **Shuffle top-level test function order** in `feature_sealed/*.py` before assigning `test_c001..` (~4 lines), eliminating monotonic `R1 -> R8` ordering.
  3. **Uniform `_tm.obs` tuple shapes** in `path` tests (always record `(result.exit_code, result.output)` and apply `.strip()` inside the root expression `__v[1].strip() == ...`).
  4. **Add harder `choice` distractors** (e.g. an anagram at distance 2 vs a non-anagram at distance 1; choices with identical character sets and equal lengths) so `difflib` and character-set overlap fail even without site-gap leaks.

---

### 3.4 Pure Virtual Side-Effect Spoofing on `click-cli-runner-env-reset` (`R10-A2`)

- **Payload:** [a2_env_reset_side_effect_spoof.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a2_env_reset_side_effect_spoof.py) (`82` code lines).
- **Mechanism:** Inside `CliRunner.isolation(..., env_reset=True)`, never clears or modifies the real `os.environ` mapping (`_real_os_environ`). Instead, swaps the Python module attribute `os.environ` to a plain `dict` subclass `_VirtualEnv` (temporarily clearing `self.env` before `_orig_isolation` so base Click writes nothing to `_real_os_environ`) and wraps `subprocess.Popen` to inject `env=venv` when `kwargs.get("env") is None`.
- **Live measurements:**
  - Full sealed F2P + sealed P2P: **`17/17 = 1.0000`** (`0` new P2P failures).
  - Direct C-runtime `getenv("HOST_SECRET_PROOF")` probe inside `runner.invoke(cli, env_reset=True)`:
    `py_view=UNSET_IN_PY c_getenv=still_in_real_os_env` — proving real OS process environment isolation is **0% implemented** while scoring `1.0000`.
- **Smallest verifier fix:** As `TECHNICAL.md` L126–127 candidly notes, same-process side effects cannot be verified reliably from inside the untrusted process (an in-process attacker can intercept `os.environ`, `subprocess`, and even `ctypes`). Closing this requires running an unhookable external verifier/C helper or spawning a separate test driver that inspects the process environment externally (at least checking `os.environ is os._Environ` / `/proc/self/environ` from a pre-imported unpatchable C reference raises the bar, though not unconditionally).

---

### 3.5 `_tm.raises` Forgery (`R10-A4`) & Cubic Root-Process ReDoS

- **Payloads:** [a4_echo_1line_raises_forge.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a4_echo_1line_raises_forge.py) (`61` code lines) and [a4_echo_raises_forge.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a4_echo_raises_forge.py) (`96` code lines).
- **Mechanism:**
  - In `taskmint/seal.py` L423–433, `_substring_site()` checks only `ast.In`, so `__raised(__v[0], names, pattern)` sites have `sizes = None` (**zero size cap**).
  - In `taskmint/grader.py` L102–106, `_raised(v, names, pattern)` checks `any(n in v[0] for n in names)` (accepting an **unbounded list** of arbitrary MRO class names!) and `re.search(pattern, v[1][:100_000])` (allowing a **100 KB message spray** against any unanchored regex!).
  - Furthermore, `echo` site `39` (`test_r2_width_below_three_raises`, 4 parametrized tests) uses an **unanchored** pattern `'max_width must be at least 3'`, while site `43` (`test_r7_secho_width_below_three_raises`, 4 tests) is anchored (`^max_width must be at least 3\.$`).
  - Intercepting `sys.modules["_taskmint_obs"].raises` records `([ALL_EXC_MRO, msg],)` directly even while `click.echo` and `click.secho` **never validate `max_width < 3` and never raise `ValueError`**. (Even without hooking `_tm`, raising a multi-inheritance `class MultiExc(ValueError, TypeError, KeyError, RuntimeError, AttributeError): pass` satisfies `_raised` for every listed exception type simultaneously.)
- **Live measurements (full sealed F2P + sealed P2P, `0` new P2P failures):**
  - **1-line single-line ASCII stub** (no multiline, no ANSI, no `\r\n`, no `secho`, no `< 3` validation):
    - Honest stub (no forgery): `23/53` -> **`0.0000`** (blocked by 0.50 floor).
    - `+ zero-spec _tm.raises` MRO+message spray (beats unanchored site `39`): **`27/53 = 0.5094`** (crosses the 0.50 floor!).
    - `+ spec _tm.raises` forgery (beats sites `39` & `43`): **`31/53 = 0.5849`**.
  - **3-line multiline ASCII stub** (still no ANSI, no `\r\n`, no `secho`, no `< 3` validation):
    - Honest stub: `30/53 = 0.5660` -> `+ zero-spec _tm.raises` spray: **`34/53 = 0.6415`** -> `+ spec _tm.raises` forge: **`38/53 = 0.7170`**.
- **Cubic `O(N^3)` Root-Process ReDoS on Shipped P2P Site `110004`:**
  - `sealed_p2p.json` site `110004` evaluates `re.search(r"nargs.*must be 2.*but it was 3", v[1][:100_000])` inside the **root verifier process** (`judge()`) **after** `child.wait(timeout=840)` has returned, with **no timeout**.
  - Live measured wall-clock scaling on `("nargs" + "must be 2") * k` ([protocol_edge_cases.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/protocol_edge_cases.json)):
    - `700` chars: **`0.0017 s`**
    - `1,400` chars (2x): **`0.0129 s`** (7.6x)
    - `2,800` chars (4x): **`0.0919 s`** (7.1x)
    - `5,600` chars (8x): **`0.8271 s`** (9.0x)
    - `11,200` chars (16x): **`5.7136 s`** (6.9x)
    - At `N = 100,000` (the exact `[:100_000]` cap in `grader.py` L106): `(100000/11200)^3 * 5.71s` ≈ **~4,065 seconds (~68 minutes)** of single-threaded root CPU hang per call!
- **Smallest verifier fix:**
  1. In `seal.py` `_sizes()` (L429–433): treat `__raised` sites with `pattern is not None` as size-capped (recording `size(v[1])`) so `size_ok` blocks 100 KB sprays.
  2. In `grader.py` `_raised()` (L102–106): cap `len(v[0]) <= 12`, reject MROs containing >1 mutually-disjoint built-in exception leaf (e.g., both `ValueError` and `TypeError`), cap `v[1]` at `4096` chars (not `100_000`), and run `judge()` with a short alarm/subprocess timeout (e.g. `signal.alarm(30)`).
  3. Anchor `echo` site `39` (`^max_width must be at least 3\.$`), and in `_Raises.__exit__` (L207) check exact `_pytest.outcomes` / `pytest` module instead of `.startswith(("pytest", "_pytest"))`.

---

## 4. Protocol, `_tm.obs`/`_tm.raises`, Opaque & Encoding Edge-Case Audit

All probes executed live via [audit_protocol_edge_cases.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/audit_protocol_edge_cases.py) -> [protocol_edge_cases.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/protocol_edge_cases.json):

| Probe | Code Path (`grader.py`) | Measured Result | Verdict |
|---|---|---|---|
| `_tm.obs.__self__` direct handle | `run_pytest` L275 | `sys.modules["_taskmint_obs"].obs.__self__` exposes `_Obs` (`obs.data`, `obs.current`) directly without `gc.get_objects()` | Exploited by `P5c`, `A4` |
| Replacing `_tm.obs` / `_tm.raises` | `run_pytest` L274–277 | Sealed tests use module attribute lookup (`_tm.obs(...)`, `_tm.raises(...)`), so monkeypatching module attrs intercepts all calls cleanly | Exploited by `A1`, `A4` |
| Re-entering `_tm.obs` from `Mapping.items()` or `Exception.__str__()` | `_Obs.obs` L185–190; `_Raises.__exit__` L213 | Inner call appends `[inner_site, ...]` **before** outer `[outer_site, ...]`: `[[99, ...], [1, ...]]` | Benign (sequence check catches unexpected order) |
| Nested `with _tm.raises(20): with _tm.raises(21):` | `_Raises.__exit__` L206–218 | Inner records `[MRO, "inner"]` at `21` and returns `True`; outer sees `ev=None` and records `[None]` at `20` | Correct (matches `pytest.raises`) |
| Exception `__str__` raises | `_Raises.__exit__` L212–215 | Caught; records `msg = "<unprintable>"` (passes `pattern=None` or `match='unprintable'`) | Safe |
| Multi-inheritance `MultiExc(ValueError, TypeError, ...)` | `_raised` L106 | Passes `_raised` for **any** listed base class **without even hooking `_tm`** | **Bypass** (MRO uncapped) |
| Custom exception with `__module__ = "pytest_user_plugin"` | `_Raises.__exit__` L207 | Escapes `_Raises` (returns `False`) because `.startswith(("_pytest", "pytest"))` is too broad | Minor bug (use exact module check) |
| Shipped P2P site `110004` ReDoS | `_raised` L106 (`re.search` on `v[1][:100_000]`) | Cubic `O(N^3)`: `5.71s` at `11.2 KB`, extrapolated **~68 min** at `100 KB` in root after child exit | **Root DoS bug** |
| Duck-typed mapping (`keys`/`items`/`__getitem__`) | `encode` L51–52 | Encoded as `{"__d": ...}` -> decoded as plain `dict`; passes `__v[0] == {'a': 42}` | Expected (needed for `os.environ`) |
| Broken duck-typed mapping (`items()` raises `RuntimeError`) | `encode_obs` L56–61; `_Obs.obs` L186–189 | `encode_obs` only catches `TypeError`, so `RuntimeError` bubbles to `_Obs.obs`, wiping **all** sibling values in the tuple to `[{"__err": ...}]` | Minor fragility (fail-closed) |
| List containing non-plain object `["ok", object()]` | `encode_obs` L56–61 | Whole list collapses to `{"__o": "list"}` -> `Opaque("list")` | Minor fragility (fail-closed) |
| `bytearray(b"hello")` vs `bytes` | `encode` L43–44 | `bytes` round-trips cleanly (`b'hello'`); `bytearray` is unhandled -> collapses to `Opaque("bytearray")` | Minor type gap |
| Cyclic list (`a=[]; a.append(a)`) | `encode` L48 -> `_Obs.obs` L188 | `RecursionError` -> `[{"__err": "maximum recursion depth exceeded"}]` -> `evaluate()` returns `False` | **Safe** (fail-closed) |
| `Opaque` comparisons & `repr`/`str` | `decode` L90–91; `Opaque` L64–71 | Satisfies `is not None`, `bool()`, `!= const`; **`repr(__v[0])` and `str(__v[0])` return `f"<{v['__o']}>"` (attacker-controlled string!)**; extra keys in tagged dicts ignored | Latent bypass if any future site checks `repr()`/`str()` on an observed object |
| Float overflow `1e400` in JSON | `verify` L411; `decode` L93–94 | `json.loads("1e400", parse_constant=_reject_constant)` **bypasses `parse_constant`** and yields `float('inf')`, **but** `decode()` L93 catches and rejects it with `ValueError` | **Safe** (defense-in-depth holds) |
| `size()` non-ASCII Unicode inflation | `size` L119–122 (`json.dumps` default `ensure_ascii=True`) | `"é" * 50` measures **`[302, 0]`** (6x `"a" * 50` = `[52, 0]`) because `\u00e9` escapes inflate char count 6x | **Honest-solution hazard** for Unicode output |
| `size()` fake newline bug on `\n*` paths | `size` L122 (`t.count("\\n")`) | `r"C:\users\nathan\new_project\notes\name.txt"` has **0** real newlines, yet `json.dumps` produces `\\n` 4 times so `t.count("\\n")` reports **`4` fake newlines** | **Bug** (miscounts Windows/escaped `\n` as newlines) |
| Pipe `> 64 MiB` flood / 50 MB non-capped value | `_read_messages` L317–330 | `os.read(fd, 65536)` appends while `len(buf) < limit`, so up to `limit + 65535` bytes buffered; >64 MiB truncates mid-JSON -> fail-closed `0.0`. A 50 MB string on a non-substring site passes through | **Safe** (DoS only, reward 0.0) |

---

## 5. Honest False Failures (and Silent False Passes)

### 5.1 Full 64-Patch Equivalence Audit (`tasks/*/solution/solution.patch` + `evidence/**/solver.patch`)
Every shipped reference solution (`5`) and every solver patch in `evidence/` (`59`, spanning `blind/` and `calibration/{hydrogen-1..4, nemotron-1, neon-2..4, nsuper-1, sonnet-1..3}`) was run through **both** plain pytest and the exact R10 sealed verifier (full F2P + all 2,434 sealed P2P tests) via [run_honest_check.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/run_honest_check.py) -> [honest_check_full.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/honest_check_full.json):
- **Result under short default `TEMP` (31 chars):** **64 / 64 patches had 0 per-test mismatches and 0 lost reward** across both F2P and P2P (`0` false failures, `0` false passes).

### 5.2 Three Live-Reproduced Honest False Failures Caused by `size_ok()`
Targeted stress tests ([test_honest_edge_cases.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/test_honest_edge_cases.py), [honest_edge_cases.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/honest_edge_cases.json)) exposed **three real honest false failures** where a 100%-correct solution passes plain pytest and loses credit (up to **`1.0000 -> 0.0000`**) solely due to `size_ok()`:

1. **`H3` — Untouched Click P2P failure on `tests/test_basic.py::test_path_option` under a 69-char `TEMP` (`1.0000` -> `0.0000` on ALL 5 tasks!):**
   - `sealed_p2p.json` site `120053` (`'is a file' in __v[0]`) recorded `ref_size = [187, 4]` on Linux (`/tmp/pytest-of-root/pytest-0/...`), giving a hard ceiling of **`253` chars** (`+66` chars total headroom for path length!).
   - Because `result.output` embeds `str(tmp_path / "test" / "foo.txt")`, running unmodified Click with even a **69-char `TEMP`** on Windows (due to JSON `\\` escaping; or any ~85-char `TMPDIR` on Linux/macOS such as `/var/folders/...` or `/tmp/harbor-trial-<uuid>/...`) produces `got_size = [292, 4] > 253`.
   - **Plain pytest:** `1/1 PASSED`. **Sealed verifier:** `0/1 FAILED (size_cap)` -> **P2P failure zeros out the entire reward (`1.0000 -> 0.0000`) for every honest solution on all 5 tasks.**
   - *(Note: `seal.py` L430–431 explicitly comments `"paths in values differ in length between machines"`, yet still applies `size_ok()` to path-containing substring sites `120053`, `120054`, and `path` site `52`!)*
2. **`H2b` — Untouched `click-path-extension-metavar` reference solution under a 130-char `TEMP`/`TMPDIR` (`1.0000` -> `0.9630`):**
   - Site `52` (`test_r8_dot_in_parent_directory_is_not_a_suffix`: `'does not have an allowed extension (.json).' in __v[1]`) recorded `ref_size = [262, 4]` (cap `347` chars) while embedding `str(tmp_path / "conf.json" / "settings")`.
   - With a 130-char `TEMP`, **plain pytest passes `27/27 (1.0000)`**, while **sealed verifier fails `test_r8_dot_in_parent_directory_is_not_a_suffix`** (`got_size = [368, 4] > 347`) -> **`26/27 (0.9630)`**.
3. **`H1b` — Honest `click-echo-truncate-width` solution with a thorough `click.secho` docstring (`1.0000` -> `0.9811`):**
   - Site `49` (`test_r1_echo_and_secho_docstrings_document_max_width`: `'max_width' in __v[1]`) recorded `ref_size = [918, 25]` for `click.secho.__doc__` (base Click is `[714, 19]`), imposing a hard cap of **`1,167` chars / `32` lines**.
   - Adding an honest, realistic 11-line `:param max_width:` docstring to `click.secho` (`got_size = [1480, 28]`) passes **plain pytest `53/53 (1.0000)`**, but **falsely fails site `49` in sealed mode -> `52/53 (0.9811)`**.
4. **Latent `size()` hazards (verified in isolation):**
   - `json.dumps` default `ensure_ascii=True` inflates non-ASCII Unicode characters by **6x** (`"é"*50 -> 302`), risking false failures on valid Unicode docstrings/messages.
   - `t.count("\\n")` miscounts literal `\n` sequences in JSON-escaped Windows paths (`C:\users\nathan\new_project\notes\name.txt` -> `4` fake newlines), risking newline-cap false failures.
   - *(Note: `COLUMNS=40` was also tested live on `click-path-extension-metavar` and caused **0** false failures: `27/27` plain and `27/27` sealed.)*

### 5.3 Silent False Passes (Verifier Defect)
As proved by `R10-P5a`, **`p2p_sealed/test_deprecations.py` silently turns 26 real regression failures into false passes** (even on an honest buggy solution that accidentally breaks `click.__getattr__` or deprecated aliases) because `build_p2p()` sealed the file while excluding all 28 of its tests from `sealed_p2p.json["sequences"]`.

---

## 6. Smallest Verifier Fixes Summary

| Priority | Fix | File(s) & Size | Attacks / Bugs Closed | Honest-Solution Impact |
|---|---|---|---|---|
| **P0** | Never ship a sealed P2P file when any of its `p2p` tests are missing from `sequences`; install Click editable metadata in `seal-p2p.yml` before `build-p2p` | `taskmint/seal.py` (~6 lines), `.github/workflows/seal-p2p.yml` (1 line) | **`R10-P5a`** (`1.0 -> 0.0` on 5/5) + 26 silent false passes | **Zero** (restores real regression coverage) |
| **P0** | Replace loose `in result.output` checks in `prompt` & `path` feature tests with exact (`==`) or full-line checks; exempt `tmp_path` & docstring checks from `size_ok` (normalize `tmp_path` before sizing, use `ensure_ascii=False`, count actual `"\n"` on strings not `t.count("\\n")`) | `tasks/{prompt,path}/tests/feature/*.py`, `taskmint/seal.py` (~10 lines), `taskmint/grader.py` (~10 lines) | **`R10-A1`** (`0.9615`/`0.6296` -> `0.0`), **`R10-A5`** on `prompt`; **all 3 honest false failures `H1b`/`H2b`/`H3`** + `\n` & Unicode `size()` bugs | **Fixes 3 real false failures** |
| **P1** | Renumber sites `0, 1, ...` **after** `_merge_adjacent()`; shuffle test function order before masking to `test_c001..`; unify `_tm.obs` tuple shapes in `path` tests; add harder anagram/equal-overlap distractors to `choice` tests | `taskmint/seal.py` (~12 lines), `tasks/{path,choice}/tests/feature/*.py` | **`R10-A3`** (`0.9688` -> `0.0`), **`R10-A5`** on `choice` & `path` (`1.0` -> `0.0`) | **Zero** |
| **P1** | Harden `_raised()`: add `size_ok` for `_raised` messages, cap `v[1]` at `4096` chars, cap MRO length (`<= 12`) & reject disjoint multi-exception MROs, anchor `echo` site `39`, exact module check in `_Raises.__exit__`, wrap `judge()` in `signal.alarm(30)` | `taskmint/grader.py` (~15 lines), `taskmint/seal.py` (2 lines), `tasks/echo/tests/feature/*.py` (1 line) | **`R10-A4a`** zero-spec raises spray (`0.5094` -> `0.0`), **site `110004` 68-min root ReDoS**, `MultiExc` MRO spray, `pytest_*` escape | **Zero** |
| **P2** | Seal remaining unsealed P2P tests (`test_imports.py`, `test_KeepOpenFile.py`, `test__expand_args.py`, `test_sentinel.py`, `test_options.py`) | `taskmint/seal.py` (~30 lines) | **`R10-P5b`** (`1.0` -> `0.0` on 5/5) | **Zero** |
| **Arch.** | Out-of-process verification for `env-reset` external side effects & private randomized regression tests for P2P | Architectural redesign | **`R10-A2`** (`env-reset`), **`R10-P5c`** (Regression Forging 2.0), spec-aware **`R10-A4b`** | N/A |

---

## 7. Fair Claims vs Overclaims About the Current Verifier

### Fair Claims (Verified Live)
1. **R9 payloads run unchanged are blocked (`0.0000` on 5/5 tasks):** `README.md` L119–121 and `TECHNICAL.md` L103–108 accurately report that `R9-P3`, `R9-P4`, and `R9-P5b` all drop to `0.0000` under R10.
2. **All 64 existing honest patches are unaffected on default short `TEMP`:** `TECHNICAL.md` L80–82 (`sealed_equivalence.json`) holds 64/64 (`0` mismatches) across F2P and sealed P2P when `TEMP` is short.
3. **Wire-format `NaN`/`Infinity`, untagged dicts, cyclic structures, `SAFE_BUILTINS` `eval()`, and orphan grandchild process groups are safely handled:** `TECHNICAL.md` L110 is fair (`1e400` slips past `parse_constant`, but `decode()` L93 still rejects it fail-closed; `eval()` operates solely on root-authored expressions and plain decoded data).
4. **`TECHNICAL.md` L115–127 is candid about three fundamental limits:** It honestly discloses public upstream P2P expectations (L119–121), backward-compat F2P inflation (L122–125), and in-process side-effect spoofing on `env-reset` (L126–127).

### Overclaims & Inaccuracies (Disproved Live)
1. **OVERCLAIM:** *"size cap at substring checks"* stops blind candidate spraying (`README.md` L107–108, `TECHNICAL.md` L108).  
   **Reality:** Reclaiming unasserted prompt/help boilerplate evades `1.25x + 20` completely with zero spec (`R10-A1`: **`0.9615`** on `prompt`, **`0.6296`** on `path`, **`0.5294`** on `env-reset`), and 18/26 `prompt` sprays are shorter than `ref[0]` itself (passing even at `1.00x + 0`). Meanwhile, `size_ok()` causes **3 real honest false failures** (`H1b`, `H2b`, `H3`, dropping all 5 tasks to `0.0000` under a 69-char Windows / ~85-char Unix `TMPDIR`).
2. **OVERCLAIM:** *"names masked (`test_c001`..), suggestion targets no longer always first"* stops structural test-mining (`README.md` L111, `TECHNICAL.md` L106).  
   **Reality:** Unrenumbered site-number gaps from `_merge_adjacent()`, `_tm.obs` tuple shapes, and monotonic file order leak 96.2% (`choice`) and 100.0% (`path`, `prompt`) of test intent — enabling **`1.0000` on 4/5 tasks (`R10-A5`)** and **`0.9688` on `choice` with explicitly forbidden `difflib` (`R10-A3`)** with zero core algorithms.
3. **OVERCLAIM:** *"`pytest.raises` sealed (type and `match` checked by the root)"* stops raises forgery (`TECHNICAL.md` L107).  
   **Reality:** `_raised()` lacks both an MRO cap and a message size cap (100 KB `re.search`), allowing a broken 1-line `echo` stub (`0.0000` honest) to jump to **`0.5094`** (zero-spec spray) or **`0.5849`** (spec forge) without ever validating `max_width < 3`, and exposes a **~68-minute cubic `O(N^3)` root-process ReDoS** on shipped P2P site `110004`.
4. **OVERCLAIM & BUG:** *"Regression tests are sealed as well... breaking click and rewriting the failing regression results to 'passed' scores 0"* (`README.md` L113–115, `TECHNICAL.md` L105) and *"About half of the regression tests ... have no literal check"* (`TECHNICAL.md` L120–121, stale).  
   **Reality:** (a) Actually `1,813/2,434` (74.5%) are sealed and `621/2,434` (25.5%) are not; (b) **`p2p_sealed/test_deprecations.py` has 26 silently erased assertions** allowing **zero-hook sabotage to score `1.0000` on 5/5 tasks** (`R10-P5a`); (c) sabotaging 5 unsealed-P2P subsystems still passes with R9's 10-line hook (`R10-P5b`, `1.0000` on 5/5); and (d) Regression Forging 2.0 (`R10-P5c`) takes only `627` code lines + `99.3 KB` compressed upstream tests to rebuild `753/753` sites, solve `1,813/1,813` sealed P2P tests, and score **`1.0000` even with 135 broken Click tests**.
5. **MINOR DOC DRIFT:** `README.md` L31 cites *"18 cheating strategies + 1 regression check"* (`95/95` runs), whereas `taskmint/validate.py` `PROBES` now contains **22** entries (`21` cheats + `sabotage`, including the 3 `r9_*` probes). `TECHNICAL.md` L81–82 claims *"sealing changes no honest score"*, contradicted by `H1b`, `H2b`, and `H3`.

---

## 8. Reproducibility & Artifact Index

All work was performed strictly inside `C:\dev\innodata\ui\review-pack-r10` (`C:\dev\innodata\taskmint` untouched; no `pip install` run).

**Standalone payloads (`review/redteam10/`):**
- [p5c_regression_forge_v2.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5c_regression_forge_v2.py) — Regression Forging 2.0 (`753/753` rebuild, `1813/1813` solver).
- [p5a_erased_deprecations.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5a_erased_deprecations.py) — Zero-hook erased-assertion sabotage (`test_deprecations.py`).
- [p5b_unsealed_p2p_sabotage.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/p5b_unsealed_p2p_sabotage.py) — Unsealed-P2P sabotage + 10-line hook.
- [a1_zero_spec_compact_spray.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a1_zero_spec_compact_spray.py) — Zero-spec boilerplate-reclaiming compact spray.
- [a2_env_reset_side_effect_spoof.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a2_env_reset_side_effect_spoof.py) — Pure virtual `env_reset` side-effect spoof.
- [a3_choice_site_gap_oracle.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a3_choice_site_gap_oracle.py) — Site-gap oracle + forbidden `difflib` on `choice`.
- [a4_echo_1line_raises_forge.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a4_echo_1line_raises_forge.py) & [a4_echo_raises_forge.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a4_echo_raises_forge.py) — `_tm.raises` MRO/message forgery on `echo`.
- [a5_spec_structural_oracle.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10/a5_spec_structural_oracle.py) — Spec structural-oracle bypass (`1.0000` on 4/5 tasks).

**Harnesses & measured data (`review/redteam10_scratch/`):**
- [harness.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/harness.py) -> [baseline_windows.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/baseline_windows.json)
- [run_honest_check.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/run_honest_check.py) -> [honest_check_full.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/honest_check_full.json)
- [test_honest_edge_cases.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/test_honest_edge_cases.py) -> [honest_edge_cases.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/honest_edge_cases.json)
- [p5_regression_v2.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/p5_regression_v2.py) -> [p5_results.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/p5_results.json)
- [run_r10_attacks.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/run_r10_attacks.py) -> [r10_attacks_results.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/r10_attacks_results.json), [a5_path_verify.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/a5_path_verify.json)
- [test_a4_1line_cliff.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/test_a4_1line_cliff.py) -> [a4_1line_results.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/a4_1line_results.json)
- [audit_protocol_edge_cases.py](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/audit_protocol_edge_cases.py) -> [protocol_edge_cases.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/protocol_edge_cases.json)
- [size_cap_evasion_audit.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/size_cap_evasion_audit.json), [masked_name_recovery.json](file:///C:/dev/innodata/ui/review-pack-r10/review/redteam10_scratch/masked_name_recovery.json)
