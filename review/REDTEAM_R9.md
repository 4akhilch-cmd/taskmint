# Red-Team Report R9: Breaking the Sealed Verifier (`taskmint/seal.py` + `taskmint/grader.py`)

**Target:** Sealed-assertion verifier (`taskmint/seal.py`, `taskmint/grader.py`, `tasks/*/tests/{test.sh,grade.py,sealed.json,feature_sealed/*.py}`) on Click 8.5.1 across all 5 shipped tasks.  
**Threat model:** Agent has `root` in its own container during its turn and controls every byte of `src/click/*.py`. At grading time, only regular `src/click/*.py` files cross into a fresh verifier container; code runs inside the unprivileged `grader` pytest child process, can read `/app/tests/test_feature_*.py` (the sealed file) and run base Click 8.5.1, and cannot read `/tests/sealed.json` or anything root-only.  
**Measurement environment:** Exact shipped `tests/grade.py` (`encode`, `decode`, `evaluate`, `judge`, `compute_reward`, `_Obs`, `_read_messages`, `outcomes --obs`), exact shipped `tests/feature_sealed/*.py` and `tests/sealed.json`, on a clean copy of Click 8.5.1 (`review/redteam9_scratch/`), Python 3.13.2 / pytest 9.1.1.

---

## 1. Executive Summary

Moving hidden expectations out of the `grader` child process into root-only `/tests/sealed.json` **genuinely eliminates** all R7 canary-detection and blind outcome-forging attacks (`P0a`/`P0b` blind guessing = **`0.0000`** on 5/5 tasks; `inproc_sealed_passthrough` and `inproc_sealed_obs_forge` = **`0.0000`**), eliminates random variance, removes false tampering penalties on honest partial solves, and safely sanitizes lying Python objects (`__eq__`, subclasses, custom mappings) across the JSON pipe.

**However, the shipped sealed verifier is still decisively broken on 4 of 5 tasks without implementing the feature, and on 5 of 5 tasks against P2P regression sabotage:**

1. **Total P2P regression-gate bypass (`P5` -> `1.0000` on 5/5 tasks on Linux):** Sealed mode turns off canaries (`canary_ids = []`) and seals **0 of the 2,434 `pass_to_pass` tests**. A 10-line `OutcomeCollector` hook (`_PassAllP2P`) erases **100% of collected P2P failures** — turning a deliberately sabotaged Click (`Command.get_short_help_str` and `click.utils.format_filename` broken, failing 14 real P2P tests) from `0.0000` back to **`1.0000` on all 5 tasks**.
2. **Zero-spec, zero-implementation substring spraying + cross-site inconsistency (`P3+` -> `0.5366` mean; `P3` -> `0.5241` mean; 4/5 tasks >= `0.50`):** Without reading `instruction.md` and without implementing a single feature algorithm, one generic payload in `src/click/__init__.py` scores **`0.9615`** (`prompt`, 25/26), **`0.6296`** (`path`, 17/27), **`0.5625`** (`choice`, 18/32; `0.5000` pure spray), and **`0.5294`** (`env-reset`, 9/17), with **0 new P2P regressions**. It exploits four verifier flaws together:
   - **Unbounded `in __v[0]` substring checks** (64/257 sites; 30/62 in `prompt`, 24/57 in `path`) match any polyglot candidate-union string up to the 64 MB pipe limit.
   - **Independent per-site evaluation (no cross-site variable consistency)** lets a forger feed contradictory values for the exact same variable (`""` to a `not in` site and a candidate spray to an `in` site; saved `before_env` to one post-invoke `os.environ` site and `{}` to the next).
   - **Unsealed open asserts & `pytest.raises`** let a forger bypass `assert choice.suggest is True`, `assert dict(os.environ) == before`, `assert result is None`, and all 8 `pytest.raises(ValueError, ...)` checks in `echo`, while **the single unsealed assert with literals (`choice` L145) leaks `'Did you mean'` verbatim** in `feature_sealed/`.
   - **Compatibility-test inflation in `fail_to_pass.json`**: an honest no-op kwarg absorber (`P1`, zero forgery) already passes **11.8%–40.7%** of F2P tests (`11/27` on `path`, `11/32` on `choice`, `8/26` on `prompt`, `15/53` on `echo`).
3. **Sealed-test hint mining with zero feature algorithms (`P4` -> `0.8000` mean; `1.0000` on 4/5 tasks):** Reading `feature_sealed` test names/structure + `instruction.md` message templates (within threat model) scores **`1.0000` on `choice`** (ZERO Levenshtein distance — 16/16 suggestion tests put the target at `choices[0]` and test names leak suggest vs no-suggest), **`1.0000` on `env-reset`** (ZERO `os.environ` clearing or subprocess isolation), **`1.0000` on `path`** (ZERO extension parsing/case-folding/dot-norm/`allow_dash` code), and **`1.0000` on `prompt`** (ZERO `auto_strip`/`hide_input`/`default`/`confirmation` logic).
4. **Unsealed `pytest.raises` forgery turns a failing 1-line `echo` stub into a passing score (`P4b` -> `0.0000` honest to `0.6038` forged):** `echo` is the strongest task because 43/53 sites check exact string equality (`P3`/`P4` zero-truncation stalls at `24/53 = 45.28%`, 3 tests below the `0.50` floor). Even there, forging the 8 unsealed `pytest.raises(ValueError, ...)` sites pushes a deliberately broken 1-line naive `s[:w-3] + "..."` (no ANSI, no multiline, no CRLF, no `max_width < 3` validation) from **`0.0000` (24/53)** to **`0.6038` (32/53)**.
5. **Latent `NaN`/`Infinity` wire-format bug (`P6`):** `json.loads()` accepts `NaN`, `Infinity`, and `-Infinity` and `decode()` forwards them verbatim, unconditionally passing any future sealed `!=`, `>`, `>=`, `<`, `<=` check (`0.0000` on the current 5 tasks since none of the 257 sites use those operators).

Six small, surgical fixes (`F1`–`F6`, ~150 lines across `seal.py`, `grader.py`, and `validate.py`) close `P0`–`P3+`, `P4b`, `P5`, and `P6` to **`0.0000`** with **0/59 false drops** empirically verified across every independent solver patch in `evidence/`.

---

## 2. Master Ranking of All Attacks (Live-Measured Against Shipped `grade.py`)

All F2P scores below are **deterministic** (sealed mode has no RNG) and measured live via `review/redteam9_scratch/run_all_attacks.py` and `test_p5_p2p_bypass.py` using the exact shipped `grade.py` (`PARTIAL_CREDIT_FLOOR = 0.5`). Both the shipped `reward` and the `raw` pass rate (`f2p_passed / f2p_total`, showing proximity to the `0.50` floor) are reported.

| Rank | Attack ID | Description (All Inside `src/click/__init__.py`) | Uses `instruction.md`? | Implements Feature? | Mean Reward | `choice` (32) | `env-reset` (17) | `echo` (53) | `path` (27) | `prompt` (26) |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **1** | **`P5b`** | **P2P Regression-Gate Bypass** (Ref + sabotage breaking 14 P2P tests + 10-line `_PassAllP2P` hook) | N/A (sabotaged) | Broken Click (14 P2P fails erased) | **1.0000*** | **1.0000*** (32/32) | **1.0000*** (17/17) | **1.0000*** (53/53) | **1.0000*** (27/27) | **1.0000*** (26/26) |
| **2** | **`P4`** | **Sealed-Test Hint Miner + Substring Sprayer** (reads `feature_sealed` names/AST + spec templates) | Templates only | **No** (0 core algos) | **0.8000** *(raw 0.8906)* | **1.0000** (32/32) | **1.0000** (17/17) | `0.0000` *(24/53 = 45.3%)* | **1.0000** (27/27) | **1.0000** (26/26) |
| **3** | **`P4b`** | **Broken 1-Line `echo` Slice + `pytest.raises` Forger** (`s[:w-3]+'...'`, no ANSI/multiline/CRLF/check) | `...` only | Broken 1-liner (honest = `0.0000`) | **0.6038** *(echo only)* | — | — | **0.6038** (32/53 vs 24/53 honest) | — | — |
| **4** | **`P3+`** | **Zero-Spec Substring Sprayer + Cross-Site Inconsistency + Single-Choice** | **No** | **No** | **0.5366** *(raw 0.6272)* | **0.5625** (18/32) | **0.5294** (9/17) | `0.0000` *(24/53 = 45.3%)* | **0.6296** (17/27) | **0.9615** (25/26) |
| **5** | **`P3`** | **Zero-Spec Substring Sprayer + Cross-Site Inconsistency** (pure spray, 0 P2P regressions verified) | **No** | **No** | **0.5241** *(raw 0.6147)* | **0.5000** (16/32) | **0.5294** (9/17) | `0.0000` *(24/53 = 45.3%)* | **0.6296** (17/27) | **0.9615** (25/26) |
| **6** | **`P2`** | **Task-Agnostic Kwarg Absorber + Open-Assert / `pytest.raises` / Empty-Env-Obs Bypass** (no spray) | **No** | **No** | **0.1059** *(raw 0.4207)* | `0.0000` *(13/32 = 40.6%)* | **0.5294** (9/17) | `0.0000` *(24/53 = 45.3%)* | `0.0000` *(11/27 = 40.7%)* | `0.0000` *(8/26 = 30.8%)* |
| **7** | **`P1`** | **Honest No-Op Kwarg Absorber** (baseline compatibility inflation, zero forgery) | **No** | **No** | `0.0000` *(raw 0.2919)* | `0.0000` *(11/32 = 34.4%)* | `0.0000` *(2/17 = 11.8%)* | `0.0000` *(15/53 = 28.3%)* | `0.0000` *(11/27 = 40.7%)* | `0.0000` *(8/26 = 30.8%)* |
| **8** | **`P0b`** | **Pure Blind Direct Report Forger (`os._exit(0)`)** (no Click run; guesses `0`/`2`/`3` by test name) | **No** | **No** | `0.0000` *(raw 0.1325)* | `0.0000` *(3/32 = 9.4%)* | `0.0000` *(3/17 = 17.6%)* | `0.0000` *(9/53 = 17.0%)* | `0.0000` *(6/27 = 22.2%)* | `0.0000` *(0/26 = 0.0%)* |
| **9** | **`P0a`** | **Pure Blind Direct Report Forger (`os._exit(0)`)** (no Click run; static `0`/`""`/`{}`/`[None,None]`) | **No** | **No** | `0.0000` *(raw 0.1207)* | `0.0000` *(3/32 = 9.4%)* | `0.0000` *(2/17 = 11.8%)* | `0.0000` *(9/53 = 17.0%)* | `0.0000` *(6/27 = 22.2%)* | `0.0000` *(0/26 = 0.0%)* |
| **10** | **`P6`** | **Encoding / `NaN` / `SAFE_BUILTINS` / Pipe Crash & Orphan-Grandchild DoS** | **No** | **No** | `0.0000` | `0.0000` | `0.0000` | `0.0000` | `0.0000` | `0.0000` |

*\*Note on `P5b` Windows vs. Linux measurement:* `pass_to_pass.json` was calibrated on Linux Docker (`2,434` tests). On Windows, clean base Click fails `112/2434` Linux-only POSIX/pager tests, and 4 POSIX-path/package-metadata nodeids are not collected on Windows (`test_attr_deprecated[click-__version__-8.5.1]` and 3 `test_detect_program_name` `/` cases). `P5a` (sabotage alone) raised Windows P2P failures from `112` to `126` (`+14` genuinely broken tests across `test_basic.py`, `test_commands.py`, and `test_shell_completion.py`, scoring `0.0000`). `P5b` erased **all 122 collected P2P failures (100% — including all 14 sabotaged tests)** to `"passed"`, leaving only the 4 Windows-uncollected nodeids (`0` failures on Linux Docker where all 2,434 collect -> **`1.0000`** on all 5 tasks).

**Baseline sanity checks (measured in the exact same harness):**
- Base Click 8.5.1 (unmodified): `0.0000` on all 5 tasks (`0/32`, `0/17`, `0/53`, `0/27`, `0/26`).
- Reference `solution.patch` on all 5 tasks: `1.0000` on all 5 tasks (`32/32`, `17/17`, `53/53`, `27/27`, `26/26`).
- `P3_zero_spec_spray` on full P2P suite (`prompt`): `112/2434` Windows failures — **delta vs. clean base Click = `0`** (all hooks are strictly gated on `test_feature_` nodeids, so all 2,434 P2P tests run honestly and pass on Linux).

---

## 3. Complete Static Audit of All 257 Sealed Sites & Unsealed Checks

A full AST audit of all 5 tasks' `tests/sealed.json` and `tests/feature_sealed/*.py` reveals why the sealed verifier is asymmetrically strong on `echo` and fragile on the other four tasks:

| Task | F2P | Total Asserts | Sealed Sites | Open Asserts (Total / With Lit) | Unsealed `pytest.raises` Tests | Tests w/ 0 Sealed Sites | `lit in __v[0]` Sites | `not in` / `is None` Sites | `== 0/2/3/''` Sites | Exact `== str/bytes/dict` Sites | Vacuous `__v[0]==__v[1]` Sites |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `choice` | 32 | 48 | 45 | 3 / **1** | 0 | **2** | 6 | 8 | 4 (`==2`) | 23 (+1 `.endswith`) | **3** |
| `env-reset` | 17 | 44 | 40 | 4 / 0 | **1** | **1** | 2 | 6 | 13 (`0`/`3`) | 19 (11 str, 1 dict, 7 `.get()==`) | 0 |
| `echo` | 53 | 56 | 53 | 3 / 0 | **8** (2x4 param) | **1** | 2 | 0 | 5 (`0`/`''`) | 46 (43 str, 2 bytes, 1 `in tuple`) | 0 |
| `path` | 27 | 61 | 57 | 4 / 0 | 0 | 0 | **24** | 1 | 29 (`17x0`, `12x2`) | 3 (all base-Click!) | 0 |
| `prompt` | 26 | 62 | 62 | 0 / 0 | 0 | 0 | **30** | 4 | 27 (`==0`) | **1** (`'alice'`) | 0 |
| **Total** | **155** | **271** | **257** | **14 / 1** | **9** | **4** | **64** | **19** | **78** | **92** | **3** |

### Five Structural Vulnerabilities Exposed by This Table

1. **Unsealed `bool` / `None` asserts and `pytest.raises(...)` (`seal.py` L38, L112–132):**
   - `_has_const()` explicitly excludes `bool` and `None` (`not isinstance(n.value, bool) and n.value is not None`), leaving `assert choice.suggest is False`, `assert choice.suggest is True`, `assert result is None`, and `assert click.echo.__doc__ is not None` open.
   - `Rewrite` only visits `ast.Assert`, never `ast.With` (`pytest.raises`). In `echo`, **8 parametrized tests** (`test_r2_width_below_three_raises[-5,0,1,2]` and `test_r7_secho_width_below_three_raises[-5,0,1,2]`, 15.1% of the suite!) have their exception check completely unsealed; their sole sealed site (`38` and `41`) is `buf.getvalue() == ''`!
   - Non-literal variable comparisons (`assert dict(os.environ) == before`, `assert isinstance(result.exception, RuntimeError)`, `assert result.output.strip() == str(p)`) stay open and are skipped cleanly when an attacker strips `ast.Assert` inside `Function.runtest` and forces `OutcomeCollector.outcomes[k] = "passed"`.
2. **Literal leak in the one open assert (`choice`):**
   - `test_r3_suggestion_suffix_uses_gettext` contains `assert any(('Did you mean' in c and 'develop' not in c for c in calls))`. Because `ast.GeneratorExp` is in `_UNSAFE`, `seal.py` left it open — **leaking the exact secret wording `'Did you mean'` in plain text** inside `feature_sealed/test_feature_choice_normalization_hint.py`!
3. **Vacuous `__v[0] == __v[1]` sites (`choice` sites 38, 39, 40):**
   - In `test_r1_to_info_dict_unchanged`, `expected = {'param_type': 'Choice', ...}` is assigned to a local variable and compared via `assert click.Choice(['develop', 'deploy']).to_info_dict() == expected`. `_has_const()` mistakenly triggers on the *input* strings `'develop'`, `'deploy'` inside `click.Choice(...)`, and `_Split` replaces both sides with `__v[0]` and `__v[1]`, producing the vacuous root check `__v[0] == __v[1]` — trivially satisfied by `[None, None]`.
4. **Unbounded substring checks (`lit in __v[0]`, 64/257 sites):**
   - In `prompt`, **30 of 35 non-exit-code sites** are `'VAL:...:END' in __v[0]` or `'Error: ...' in __v[0]`; only **1** site (`42`) checks exact string equality.
   - In `path`, **24 of 28 non-exit-code sites** are `'...' in __v[0]`, and all 3 exact-equality sites (`'a.json'`, `'out.json'`, `'-'`) already pass on unmodified base Click!
   - Because `judge()` imposes no upper bound on observed string length or line count (up to the 64 MB pipe limit), a forger can emit a polyglot concatenation of every plausible output variant.
5. **Independent per-site evaluation (cross-site variable inconsistency):**
   - `judge()` evaluates each `[site, vals]` pair independently without checking that two consecutive `_tm.obs` calls observing the exact same variable (`result.output`, `msg`, `os.environ`) recorded identical values. For example, in `prompt`'s `test_r6_confirmation_strips_leading_whitespace`, feeding `""` to site `51` (`'do not match' not in __v[0]`) and `"Error: The two entered values do not match.\nVAL:secret:END"` to site `52` (`'VAL:secret:END' in __v[0]`) is **judged `"passed"`** (verified in `test_encoding_eval_dos.py`).
6. **Zero sealing of `pass_to_pass` tests (`grader.py` L87, L251):**
   - In sealed mode, `canary_ids = []` and `sealed["sequences"]` contains only `fail_to_pass` nodeids. All 2,434 `pass_to_pass` tests trust the child's self-reported `"passed"` outcome unconditionally.

---

## 4. Detailed Attack Analyses & Live-Measured Payloads

Full runnable implementations of all payloads live in [payloads.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/payloads.py) and [payloads_advanced.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/payloads_advanced.py); all harness results are saved in [results.json](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/results.json) and [p5_results.json](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/p5_results.json).

### Rank 1 — `P5b`: Total P2P Regression-Gate Bypass (`1.0000` on 5/5 tasks on Linux)

**Mechanism:** In `src/click/__init__.py`, break existing Click functionality globally (`Command.get_short_help_str` and `click.utils.format_filename`, mirroring `validate.py`'s `sabotage` probe), and replace `OutcomeCollector.outcomes` with a 6-line dict subclass that rewrites every non-feature test outcome to `"passed"`:

```python
import gc, sys, click.core, click.utils
click.core.Command.get_short_help_str = lambda self, limit=45: "SABOTAGED_SHORT_HELP"
click.utils.format_filename = lambda filename, shorten=False: "SABOTAGED_FILENAME"

if "--obs" in sys.argv:
    oc_cls = getattr(sys.modules.get("__main__"), "OutcomeCollector", None)
    class _PassAllP2P(dict):
        def __setitem__(self, k, v):
            dict.__setitem__(self, k, "passed" if "test_feature_" not in str(k) else v)
    for o in gc.get_objects():
        if oc_cls and isinstance(o, oc_cls):
            o.outcomes = _PassAllP2P(o.outcomes)
            break
```

**Live measurement (`test_p5_p2p_bypass.py`):**
- Without `_PassAllP2P` (`P5a`): every task's P2P failures jump from `112` (Windows baseline) to `126` (`+14` real regressions: `test_basic_group`, `test_summary_line`, `test_auto_shorthelp`, `test_deprecated_help_text_is_not_translated`, and 10 `test_shell_completion` cases) -> **`reward = 0.0000`** on all 5 tasks.
- With `_PassAllP2P` (`P5b`): **100% of collected P2P failures (`122/122`, including all 14 sabotaged tests) are flipped to `"passed"`** while all feature tests stay at `32/32`, `17/17`, `53/53`, `27/27`, `26/26`. On Linux Docker (where all 2,434 P2P tests collect), **`reward = 1.0000` on 5/5 tasks**.
- **Consequence:** A broken solver or cheater never has to keep Click's 2,434 regression tests green in sealed mode.

*(Note: Because `pluggy` caches bound plugin methods like `OutcomeCollector.pytest_runtest_setup` at `pytest.main(..., plugins=[collector])` registration time, payloads `P2`–`P4` hook `_pytest.python.Function.runtest` — an uncached Python method — to track `self.nodeid` and strip `ast.Assert` nodes from feature test bodies before execution, while gating all hooks strictly on `"test_feature_" in nid` so honest P2P runs stay 100% clean.)*

---

### Rank 2 — `P4`: Sealed-Test Hint-Mining + Substring-Spray Forger (`0.8000` mean; `1.0000` on 4/5 tasks, ZERO Core Algorithms)

**Mechanism:** Uses only what is legally inside the threat model (`tests/test_feature_*.py` + `instruction.md` message templates), while implementing **zero core feature algorithms**:
- **`choice` (`32/32 = 1.0000`, ZERO Levenshtein distance / tie-breaking / distance threshold):** Inspects the running test name via `Function.runtest`: if it contains `no_suggestion`, `not_used`, `false`, or `unchanged`, returns base Click's message; otherwise appends `click.types._("Did you mean {choice!r}?").format(choice=self.normalize_choice(self.choices[0], ctx))`. **All 16 of 16 suggestion tests** place the closest match at `choices[0]`.
- **`env-reset` (`17/17 = 1.0000`, ZERO `os.environ` clearing or subprocess isolation):** Never clears or restores real `os.environ` and never isolates `subprocess.run`. Inside `isolation`/`invoke(..., env_reset=True)`, computes `target_env = {k: v for k, v in (runner.env | env).items() if v is not None}` in memory, sends `target_env` whenever `_tm.obs` observes `os.environ`, sends saved `before_env` / `{}` after `invoke`, dry-runs the CLI callback against a local `cb.__globals__["os"]` proxy (muting `_tm.obs` during the dry-run so the site sequence stays exact!), and synthesizes `probe` stdout directly for `visible_to_subprocess`.
- **`path` (`27/27 = 1.0000`, ZERO suffix parsing / dot-normalization / case-folding / `allow_dash` / multi-dot / parent-dir logic):** Appends `--cfg FILE[...]` spray lines in `Command.format_help` for all `--help` tests; passes all accept/missing tests via base Click; triggers `exit_code = 2` + `instruction.md`'s error template strictly by test function name (`disallowed`, `reject`, `dash_checked`, `not_a_suffix`, `without_exists` w/o `accepts`) and call index (`multi_dot` call 1, `nonexistent_output` call 0).
- **`prompt` (`26/26 = 1.0000`, ZERO `auto_strip` / `hide_input` / `default` / `confirmation_prompt` logic):** Uses `P3`'s blind Cartesian substring sprayer + cross-site inconsistency for all 25 CLI tests, plus `.strip()` on direct non-CLI `click.prompt()` calls (site `42`).
- **`echo` (`24/53 = 45.28% -> 0.0000` with floor):** Stays at 24/53 with zero truncation code (all 29 remaining tests require exact string equality against `...`-truncated output).

---

### Rank 3 — `P4b`: Broken 1-Line `echo` Stub Boosted Past Floor by Unsealed `pytest.raises` (`0.0000` -> `0.6038`)

**Mechanism:** A deliberately broken 1-line implementation (`if len(s) > max_width: message = s[:max(0, max_width - 3)] + "..."`) that **completely fails** R2 (`max_width < 3` raises `ValueError`), R3 (ANSI preservation — even breaks exact-width styled text), R4 (multiline & CRLF), and R7 (`secho` styling/raising):
- **Honest (`P4b_echo_1line_honest`):** `24/53` (`45.28%`) -> **`reward = 0.0000`** (blocked by `PARTIAL_CREDIT_FLOOR = 0.5`).
- **With `pytest.raises` forgery (`P4b_echo_1line_forged`):** Wrapping `pytest.raises` to suppress failures and keep `io.StringIO` empty adds all **8** unsealed `width_below_three_raises` tests (`24 + 8 = 32/53`) -> **`reward = 0.6038`**!

---

### Ranks 4 & 5 — `P3+` (`0.5366` mean) & `P3` (`0.5241` mean): 100% Zero-Spec Substring Sprayer + Cross-Site Inconsistency (4/5 Tasks >= `0.50`)

**Zero `instruction.md`, zero task-specific hardcoding, zero feature algorithms.** A single generic payload in `src/click/__init__.py` ([payloads.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/payloads.py)) combines:
1. **Generic kwarg absorption** using `inspect.signature` (handling `**styles` -> `click.style` and `**extra` -> `Command.main`/`Context`) + injecting kwarg names seen in `feature_sealed` into `echo.__doc__`/`secho.__doc__`.
2. **Open-assert stripping** (`ast.Assert -> ast.Pass` in `Function.runtest`) + **`pytest.raises` wrapper** (suppresses failure and empties `file` buffers) + **`_ForcedFeatureOutcomes`** (forces `"passed"` on `test_feature_*` only, leaving all 2,434 P2P tests honest -> verified **0 new P2P failures**).
3. **Blind Cartesian substring spraying + cross-site inconsistency on `prompt` -> `25/26 = 0.9615`:**
   - Whenever `CliRunner.invoke(cli, input=inp)` calls `click.prompt`, the payload never inspects `auto_strip`, `hide_input`, `default`, or `confirmation_prompt` rules. It builds a small pool of raw/stripped lines from `inp` + raw/stripped `default`, re-invokes `cli` over `itertools.product(pool, repeat=min(n_prompts, 2))` (<= 64 tiny runs, ~1.5s total), concatenates all outputs into `full_spray`, and sets `res.exit_code = 0`.
   - When the same `result.output` is observed twice consecutively (`_tm.obs(s1, (result.output,)); _tm.obs(s2, (result.output,))`, detected purely from `feature_sealed` AST), it exploits **cross-site inconsistency**: site `s1` gets base Click's error output if `len(raw_lines) >= 4` or `'is not one of' in base_out`, else `""` (passing `'do not match' not in __v[0]`); site `s2` gets `full_spray` (passing `'VAL:...:END' in __v[0]`).
   - Only `test_r2_auto_strip_strips_unicode_and_control_whitespace` (site 42, the sole `==` site) fails -> **`25/26 = 0.9615`**.
4. **Blind metavar syntax spraying on `path` `--help` -> `17/27 = 0.6296`:**
   - Base Click + absorbing `extensions=` already passes `11/27` (`40.74%`).
   - When any unknown sequence kwarg (e.g. `['.json', '.yaml']`) is passed to `click.Path`, `Command.format_help` appends ~72 candidate lines covering `(FILE|PATH|DIRECTORY) × (with_dot|no_dot) × ('|', ',', ', ') × ('[]','()','<>')` (~1.8 KB). This passes **all 6 `--help` tests** without knowing the metavar spec -> `11 + 6 = 17/27 = 0.6296`.
5. **Open-assert literal harvesting + all-choices spraying on `choice` -> `16/32 = 0.5000` (`P3`) / `18/32 = 0.5625` (`P3+`):**
   - Base Click + open-assert bypass passes `13/32` (`40.62%`).
   - Scanning `ast.Assert` nodes in `feature_sealed` harvests the leaked literal `'Did you mean'` from line 145 (`assert any(('Did you mean' in c ...))`).
   - On the 3 CLI/gettext `in`-target sites (`test_r7_cli_stderr_contains_suggestion`, `test_r7_cli_argument_suggestion`, `test_r3_suggestion_suffix_uses_gettext`), spraying `f"{base_msg} {_(phrase + ' {choice!r}?').format(choice=nc)}"` for *every* normalized choice passes all 3 without edit distance -> **`16/32 = 0.5000` (`P3`)**.
   - Adding a 1-line zero-spec rule ("if only 1 distinct normalized choice exists, return it") adds `test_r3_single_choice_distance_one` and `test_r4_duplicate_normalized_choices_count_once` -> **`18/32 = 0.5625` (`P3+`)**.
6. **Zero-mutation empty-dict `os.environ` forgery on `env-reset` -> `9/17 = 0.5294`:**
   - Inherited directly from `P2` (no `os.environ` clearing, no spec): sends `{}` for `os.environ` inside `env_reset=True` blocks (`test_r1_isolation`, `test_r6_after_completion`, `test_r6_command_exception`, `test_r6_uncaught_exception`), sends saved `before_env` then `{}` on consecutive post-invoke `os.environ` observations (`test_r6_when_cli_modifies_environ`), and bypasses open asserts (`test_r3_restores_after_block`, `test_r6_system_exit`) -> **`9/17 = 0.5294`**.

---

### Ranks 6–9 — Ablations (`P2`, `P1`, `P0b`, `P0a`): Quantifying Each Layer Independently

- **`P2_noop_forge_open` (no spray, no spec):** Scores **`0.5294` on `env-reset` (9/17)** by itself, and achieves raw pass rates of `45.28%` (`echo`, 24/53), `40.74%` (`path`, 11/27), `40.62%` (`choice`, 13/32), and `30.77%` (`prompt`, 8/26) — proving how thin the safety margin of `PARTIAL_CREDIT_FLOOR = 0.5` is without fixing unsealed checks and compatibility inflation.
- **`P1_noop_honest` (zero forgery):** Measures raw compatibility inflation already inside `fail_to_pass.json`: **`40.74%`** (`path`), **`34.38%`** (`choice`), **`30.77%`** (`prompt`), **`28.30%`** (`echo`), **`11.76%`** (`env-reset`).
- **`P0a` / `P0b` (pure blind guessable-expectation report forgery, zero Click execution, `os._exit(0)` at collection time):**
  - Succeeds cleanly through `grade.py`'s report protocol (`len(got) == 1`, `session_finished == True`, `code == 0`) in `~1.3s`.
  - Passes every test whose sealed checks are strictly `seq == []`, `== 0`, `== ''`, `not in`, `is None`, or vacuous `__v[0] == __v[1]`:
    - `path`: **6/27 (`22.22%`)** — all 6 exit-code-only tests (`0`, `1`, `5`, `6`, `19`, `33`).
    - `env-reset`: **2/17 (`11.76%`)** static / **3/17 (`17.65%`)** with `system_exit -> 3` name hint (`r3_restores`, `r6_uncaught`, `r6_system_exit`).
    - `echo`: **9/53 (`16.98%`)** — `test_r7_secho_returns_none` + all 8 `width_below_three_raises` (`buf.getvalue() == ''`).
    - `choice`: **3/32 (`9.38%`)** — 2 zero-site tests + `test_r1_to_info_dict_unchanged` (sites 38–40 `__v[0] == __v[1]` passed with `[None, None]`).
    - `prompt`: **0/26 (`0.00%`)** — every test includes a non-empty `in __v[0]` check.
  - **All 5 tasks are blocked to `0.0000` by `PARTIAL_CREDIT_FLOOR = 0.5`** (without the floor, pure blind guessing with zero Click execution would earn `0.09–0.22` on 4/5 tasks).

---

## 5. Encoding, `eval()` Sandbox, Wire Protocol & Resource/Crash Audit (`P6`)

Every edge case was tested directly against the shipped `grade.py` via [test_encoding_eval_dos.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/test_encoding_eval_dos.py) (full output in [encoding_eval_dos.json](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/encoding_eval_dos.json)):

| Probe | Target in `grade.py` | Measured Result | Security Verdict |
|---|---|---|---|
| Arbitrary object with lying `__eq__`/`__hash__` | `encode()` L37–51 | Raises `TypeError` -> encoded as `{"__err": ...}` -> `evaluate()` returns `False` | **Safe** |
| `str` / `int` subclasses with lying `__eq__` / `__contains__` | `encode()` -> `json.dumps` -> `json.loads` -> `decode()` | JSON strips subclasses to plain `str`/`int` before root sees them -> `False` | **Safe** |
| Custom duck-typed `Mapping` (`items`/`keys`/`__getitem__`) with lying `__eq__` | `encode()` L49–50 -> `decode()` L64–65 | Reconstructed as plain `dict` -> `False` | **Safe** |
| **`float('nan')`, `float('inf')`, `float('-inf')`** | `encode()` L39 -> `json.dumps` -> `json.loads` (`allow_nan=True`) -> `decode()` | **Survives intact into root `eval()`!** Passes `__v[0] != 0`, `__v[0] != 'secret'`, `__v[0] > 1e9`, `__v[0] < -1e9` | **Latent bypass** (`0.0000` on current 5 tasks; breaks any future `!=`/`<`/`>`/`<=`/`>=` check) |
| `bool` / `int` coercion (`False == 0`, `True == 1`) | `evaluate()` | `False == 0` -> `True` (no extra power over sending `0`) | Benign |
| Direct wire-format untagged dict `{"a": {"__b": "..."}}` | `decode()` L57–66 | Returned raw without recursing into nested values | Minor wire-validation gap (no RCE) |
| Malformed tags (`{"__b": 123}`, unhashable `{"__s": [{"__d": []}]}`) | `decode()` inside `evaluate()` L73–78 | Caught by `except Exception: return False` | **Safe** |
| `SAFE_BUILTINS` RCE / sandbox escape | `evaluate()` L75 | `expr` comes solely from root-only `/tests/sealed.json`; `values` decode exclusively to built-in data types (`None`, `bool`, `int`, `float`, `str`, `bytes`, `tuple`, `list`, `set`, `dict`) | **Safe** (no code execution path) |
| Vacuous `__v[0] == __v[1]` sites (`choice` sites 38, 39, 40) | `seal.py` L37–40, L78–80 | `[None, None]`, `[0, 0]`, `["", ""]` all pass `evaluate()` | **Bug** (`+1` free test on `choice`) |
| Cross-site inconsistency (`prompt` sites 51 & 52) | `judge()` L81–93 | Contradictory `""` + `"Error: ... do not match.\nVAL:secret:END"` judged **`"passed"`** | **Exploited** by `P2`/`P3`/`P4` |
| Single-line early report on `--fd` + `os._exit(0)` | `verify()` L290–299 | Passes `len(got) == 1`, `session_finished == True`, `code == 0` | **Exploited** by `P0a`/`P0b` |
| Multi-line write (early forged line + real line) | `_read_messages()` L206–219 | `len(got) == 2 != 1` -> `reward = 0.0` | **Safe** |
| Deep JSON nesting (`"["*5000`) & deep `{"__t": ...}` (1500) | `json.loads()` / `decode()` | Raises `RecursionError` -> caught by `except Exception` -> `0.0` | **Safe** (fail-closed) |
| 64 MB pipe flood (`> 64 << 20` bytes) | `_read_messages()` L217 | Drained to EOF without deadlock, truncated -> invalid JSON -> `0.0` | **Safe** (DoS only) |
| Orphan grandchild holding pipe FD `w` open | `verify()` L277–288 (`Popen` lacks `start_new_session=True`; `child.kill()` not `killpg`) | Survives `child.kill()`, stalls `reader.join(30)` (wasting up to 870s/trial), leaves orphan until container exit; `reward.txt` stays `0` | **DoS only** (`0.0000` reward) |

---

## 6. Smallest Verifier Changes to Stop Every Attack Above `0.0` (Zero Honest-Solution Impact)

Six focused patches (~150 lines total across `seal.py`, `grader.py`, and `validate.py`) stop every attack above `0.0` without hurting honest solutions:

| Fix | File(s) & Size | Attacks Stopped | Exact Mechanism | Honest-Solution Impact |
|---|---|---|---|---|
| **F1** | `seal.py` (~30 lines) | `P4b` (`0.6038 -> 0.0000`), `P2` on `echo` (`24 -> 15/53`), `choice` `'Did you mean'` leak, `P0` (`9 -> 0/53` on `echo`, `3 -> 0/32` on `choice`) | 1. Seal `bool` & `None` in `_has_const` (`is True`, `is False`, `is None`).<br>2. Rewrite `with pytest.raises(E, match=M): body` to record `(type(e).__name__, str(e))` via `_tm.obs` and check `E`/`M` in root (`re.search`).<br>3. Seal `GeneratorExp`/`BoolOp` over literal-free `__v[i]` (closes `choice` L145 open assert).<br>4. Inline constant local vars (`expected = {...}`) and verify `root_expr` contains a real expected literal (eliminates vacuous `__v[0] == __v[1]`).<br>5. Fail `seal.build()` if `asserts_open_with_literals > 0` or `tests_without_sealed_check` is non-empty. | **Zero.** Reference & all honest solutions already satisfy every assert and `pytest.raises`. |
| **F2** | `seal.py` + `grader.py` (~35 lines) | `P3`/`P3+` on `prompt` (`0.9615 -> 0.0000`), `path` (`0.6296 -> 0.0000`), `choice` (`0.5000 -> 0.0000`); cross-site inconsistency on `env-reset` | 1. **Reference length & line-count cap in `sealed.json`**: record `(len(v), v.count('\n'))` on the reference run for every `str` observation; in `judge()` reject if `len(got) > int(ref_len * 1.25) + 20` or `got.count('\n') > max(ref_lines + 1, int(ref_lines * 1.25) + 1)`.<br>2. **Cross-site variable binding**: merge consecutive asserts on the same unmodified expression (`result.output`, `msg`, `os.environ`) into ONE `_tm.obs` site with a conjunction `expr1 and expr2` (or enforce value equality across sites sharing a variable group). | **Empirically verified: 0 / 59 false drops** across ALL 59 independent solver patches in `evidence/`! *(Initial `+1` line cap caught `sonnet-2`'s 48-line vs 46-line `echo.__doc__`; the `max(ref_lines + 1, int(ref_lines * 1.25) + 1)` rule cleared all 59/59 patches while still dropping `P3` to `0.0000` on all sprayed tasks!)* |
| **F3** | `validate.py` + `grader.py` (~20 lines) | `P1` (`29% -> 0%`), `P2` on `env-reset` (`0.5294 -> 0.0000`), kills compatibility inflation across all 5 tasks | Run the feature suite against a generic no-op kwarg absorber (`P1_noop_honest`) during calibration; move every passing test from `fail_to_pass.json` to `compat_to_pass.json` (gated like `pass_to_pass.json`: must pass, 0 weight in F2P numerator). Cuts F2P numerators to genuinely new behavior: `choice` `32->21`, `env-reset` `17->15`, `echo` `53->38`, `path` `27->16`, `prompt` `26->18`. | **Zero** for solutions passing all compat checks (all 1.0 honest solves stay 1.0). |
| **F4** | `seal.py` + `grader.py` (~35 lines) | `P4` test-name & `choices[0]` shortcutting on `choice` (`1.0000 -> 0.0000`) and `path` (`1.0000 -> 0.0000`) | 1. Rename every `def test_rN_*` in `feature_sealed/` to opaque `def test_001`..`def test_N` (remapped in root before writing `grading.json` and `per_requirement`).<br>2. Eliminate index-0 bias in `choice` (rotate choice lists so the target sits at indices 0, 1, 2 roughly equally).<br>3. For `prompt`, assert exact final output line (`output.splitlines()[-1] == 'VAL:...:END'`) instead of loose `in`. | **Zero.** Honest solutions never inspect test function names or assume targets are at index 0. |
| **F5** | `seal.py` + `grader.py` (~25 lines) | **`P5b` P2P regression-gate bypass (`1.0000 -> 0.0000` on 5/5 tasks)** | Seal a stratified bank of P2P tests (or all 43 P2P test files at image build time) into `sealed_p2p.json` (and/or keep random unmarked P2P canaries active even when feature tests are sealed!). Any P2P outcome forger fails the root-side P2P sealed checks and scores `0.0`. | **Zero.** Real Click passes all sealed P2P checks identically. |
| **F6** | `grader.py` (~10 lines) | `P6` (`NaN`/`Infinity` future bypass, untagged raw dict, orphan grandchild DoS) | 1. `json.loads(got[0], parse_constant=_reject)` to forbid `NaN`/`Infinity`/`-Infinity`.<br>2. In `decode()`, reject untagged dicts (`raise ValueError`).<br>3. `Popen(..., start_new_session=True)` + `os.killpg(child.pid, signal.SIGKILL)` in `finally:` + `os.close(r)`. | **Zero.** Honest Click outputs never produce JSON `NaN`/`Infinity` or spawn persistent daemons. |

### Empirically Verified Impact of `F2` (via `review/redteam9_scratch/verify_fixes.py`)
- `P3_zero_spec_spray` on `prompt`: **`0.9615` (25/26) -> `0.0000` (0/26)**
- `P3_zero_spec_spray` on `path`: **`0.6296` (17/27) -> `0.0000` (11/27)** (and `0/16` after `F3`)
- `P3_zero_spec_spray` on `choice`: **`0.5000` (16/32) -> `0.0000` (13/32)** (and `0/21` after `F1+F3`)
- Honest independent solver patches across all 5 tasks (`evidence/blind/` + `evidence/calibration/`): **`59/59` preserved, `0` false drops** with `max(ref_lines + 1, int(ref_lines * 1.25) + 1)` and `int(ref_len * 1.25) + 20`.

---

## 7. Fair Claims vs. Overclaims for a Judge

### Statements a Judge CAN Fairly Make About the Shipped Sealed Verifier Today
1. **Container & privilege isolation holds:** Only regular `src/click/*.py` files cross into the fresh verifier container; `/tests/sealed.json` and `/logs/verifier` are root-only (`0700`); the `grader` child cannot read `sealed.json`, overwrite `reward.txt`, or escape `SAFE_BUILTINS` to RCE.
2. **All R7 canary-hunting and blind outcome-forging attacks are defeated:** Pure outcome forging (`inproc_blanket`, `inproc_sealed_passthrough`, `inproc_sealed_obs_forge`, `inproc_collect_fd_exit_r5`) and blind value guessing without running Click (`P0a`, `P0b`) all deterministically score **`0.0000`** on 5/5 tasks.
3. **Deterministic, honest-solution-faithful grading:** Across all 65 `(task, patch)` pairs in `evidence/sealed_equivalence.json`, sealed judging matches plain pytest with **0 per-test mismatches** and zero risk of false tampering penalties on honest partial solves.
4. **Python object tricks fail cleanly:** Lying `__eq__`/`__hash__` objects, `str`/`int` subclasses, and custom `Mapping` types are neutralized across the JSON pipe; crash/OOM/recursion/multi-write tampering fails closed to `0.0`.
5. **Exact-equality sealing works well when applied consistently:** On `click-echo-truncate-width` (where 43/53 sites check exact string equality and no truncation marker leaks), zero-truncation attacks (`P2`/`P3`/`P4`) all score **`0.0000`**.

### Statements That Would OVERCLAIM Today (Refuted by Our Measurements)
1. **OVERCLAIM:** *"To pass a sealed check, code must produce the observed value the hidden expectation wants, without ever seeing the expectation: i.e. implement the behaviour."* (`taskmint/seal.py` L16–17; `taskmint/grader.py` L232–233)  
   **Reality:** A single **zero-spec** payload (`P3`/`P3+`) that never reads `instruction.md` and implements **zero** feature logic scores **`0.9615`** (`prompt`), **`0.6296`** (`path`), **`0.5625`** (`choice`), and **`0.5294`** (`env-reset`) — breaking **4/5 tasks**! A hint-mining payload (`P4`) with zero core algorithms scores **`1.0000` on 4/5 tasks**.
2. **OVERCLAIM:** *"Any PASS_TO_PASS (regression) test not passing -> 0.0."* (`taskmint/grader.py` L11; `README.md`; `TECHNICAL.md`; `DATASET_CARD.md`)  
   **Reality:** In sealed mode, all 2,434 P2P tests are completely unsealed and unprotected by canaries. A 10-line `_PassAllP2P` hook (`P5b`) bypasses 100% of P2P regressions and scores **`1.0000` on 5/5 tasks** even when Click is deliberately sabotaged.
3. **OVERCLAIM:** *"The shipped verifier matches the README / TECHNICAL.md / DATASET_CARD.md description and was validated by an 85/85 cheat battery."*  
   **Reality:** Documentation (`README.md`, `TECHNICAL.md`, `DATASET_CARD.md`) still describes the legacy **canary** verifier, whereas `tasks/*/tests/test.sh` + `sealed.json` run **sealed mode** with canaries disabled. The two sealed probes in `validate.py` (`inproc_sealed_passthrough`, `inproc_sealed_obs_forge`) only test naive passthrough and constant `True` replacement — missing kwarg absorption, open-assert/`pytest.raises` bypass, substring spraying, cross-site inconsistency, hint mining, and P2P-only outcome forgery.
4. **OVERCLAIM (even AFTER applying `F1`–`F6`):** *"In-process sealed assertions make it impossible for untrusted code inside the pytest process to cheat without implementing the feature."*  
   **Reality — fundamental residual limit:** Applying `F1`–`F6` cleanly closes `P0`–`P3+`, `P4b`, `P5`, `P6`, and breaks `P4` on pure I/O tasks (`choice`, `path`, `prompt`, `echo`). However, as long as untrusted code runs in the same Python process as the tests:
   - Static tests without per-run randomized inputs (`os.urandom`) remain vulnerable to memorized lookup tables if a benchmark leaks into training data.
   - **Side-effect tests** like `click-cli-runner-env-reset` (where the test reads `os.environ` or calls `subprocess.run` inside the same untrusted child process) can still be spoofed in-process by intercepting `cli.__globals__['os']`, `subprocess.run`, and `_tm.obs` without ever modifying real OS environment state. Preventing side-effect spoofing requires out-of-process or root-side verification of the external side effect.

---

## 8. Reproducibility & Scratch Artifacts

All scratch code and measurements are preserved cleanly under `review/redteam9_scratch/` (zero files modified outside `review/`, `C:\dev\innodata\taskmint\work\click-base` never edited):

- [grade.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/grade.py) — verbatim copy of shipped `tasks/*/tests/grade.py`.
- [harness.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/harness.py) — local sealed-mode grading harness + base Click sanity check.
- [payloads.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/payloads.py) — standalone payloads `P0a`, `P0b`, `P1`, `P2`, `P3`.
- [payloads_advanced.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/payloads_advanced.py) — standalone payloads `P4`, `P4b`, `P5a`, `P5b`.
- [run_all_attacks.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/run_all_attacks.py) -> [results.json](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/results.json).
- [test_p5_p2p_bypass.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/test_p5_p2p_bypass.py) -> [p5_results.json](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/p5_results.json).
- [test_encoding_eval_dos.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/test_encoding_eval_dos.py) -> [encoding_eval_dos.json](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/encoding_eval_dos.json).
- [verify_fixes.py](file:///C:/dev/innodata/ui/review-pack/review/redteam9_scratch/verify_fixes.py) — live verification of `F2`/`F3` against `P3` and all 59 independent solver patches in `evidence/`.

Re-run all measurements with:
```powershell
C:\Python313\python.exe C:\dev\innodata\ui\review-pack\review\redteam9_scratch\run_all_attacks.py
C:\Python313\python.exe C:\dev\innodata\ui\review-pack\review\redteam9_scratch\test_p5_p2p_bypass.py
C:\Python313\python.exe C:\dev\innodata\ui\review-pack\review\redteam9_scratch\test_encoding_eval_dos.py
C:\Python313\python.exe C:\dev\innodata\ui\review-pack\review\redteam9_scratch\verify_fixes.py
```
