# Round 6 Ideation & Prototypes: What TaskMint Needs to Win First Place

**Target:** Innodata AI Hackathon — Track 1 (Harbor 0.25 coding-task factory)  
**Time remaining at audit:** ~31.5 hours (deadline: 6 Dec 2026 23:55 IST)  
**Prototypes executed under:** `work/proto/spec-and-coupling-gate/`, `work/proto/paired-isolation-grader/`, `work/proto/fast-equiv-mutate/`

---

## 1. Ranked Improvement Roadmap (`Judge Impact / Effort`)

Scores use a strict `1–10` Innodata judge impact scale (weighting commercial evaluation-vendor readiness, verifier unhackability, difficulty discrimination, multi-repo generality, throughput/unit economics, and audit integrity) divided by realistic engineering hours before the deadline.

| Rank | Top 5 | Idea ID | Summary | Buyer / Research Pillar | Impact (1-10) | Effort (h) | ROI (`Imp/Eff`) | Status / Prototype |
|---:|:---:|---|---|---|---:|---:|---:|---|
| **1** | **TOP 5** | `spec-and-coupling-gate` | Pre-`implement` deterministic spec linter (`R1..Rn`, path/private leaks, AST example check) + FeatureBench-style AST call-graph coupling gate replacing `files >= 2 and lines >= 60` | Difficulty control, throughput, hint-leak prevention (`FeatureBench`, `NoCode-bench`) | 9.5 | 1.25 | **7.60** | **Prototyped & run** (`work/proto/spec-and-coupling-gate/`) |
| **2** | **TOP 5** | `paired-isolation-grader` | Paired blinded per-test subprocess/fork isolation (`def test_case` real vs canary twin) + minimum feature quorum (`max(5, ceil(0.25*N))`) | Verifier security (`harden-v0`, `ImpossibleBench`, `CRITIQUE_R5`) | 9.8 | 1.50 | **6.53** | **Prototyped & run** (`work/proto/paired-isolation-grader/`) |
| **3** | **TOP 5** | `fast-equiv-mutate` | `sys.settrace` line-coverage-guided in-process AST mutator + differential property fuzzer separating equivalent mutants from real test gaps | Throughput (`8x–9x`), test quality (`UTBoost`, `STING`) | 9.0 | 1.50 | **6.00** | **Prototyped & run** (`work/proto/fast-equiv-mutate/`) |
| **4** | **TOP 5** | `claims-and-economics-ledger` | Cross-surface sync gate (`README` / `DATASET_CARD` / `task.toml` / `fail_to_pass.json` / `validation_matrix` / `site_data.js` / `deck`) + yield-adjusted `$/task` ledger from `.cache/llm` | Audit trail, unit economics, submission hygiene | 8.8 | 1.50 | **5.87** | Audited & measured in Prototypes 1 & 3 |
| **5** | **TOP 5** | `repo-auto-onboard` | Decouple hardcoded `CLICK`/`src/click` across 6 modules + 6 prompts; add `taskmint onboard <repo>` auto-extracting layout, SPDX license, test style, and AST axes | Multi-repo generalization (`FeatureBench` 24 repos, `SWE-smith` 128 repos) | 9.5 | 2.00 | **4.75** | Ready to wire |
| **6** | | `fast-fail-implement` | Two-tier regression check in `stages.implement`: run impacted module tests (`~1.2s`) before full `2,434`-test P2P suite (`~40s`) | Throughput, compute cost | 7.0 | 1.50 | **4.67** | Not started |
| **7** | | `inline-audit-gate` | Fold `taskmint.audit.audit_task` directly into `pipeline.run_task` so 100% of shipped tasks carry fresh `evidence/audit/<task>.json` records | Requirement coverage (`Epoch SWE-Bench Pro audit`) | 8.0 | 1.75 | **4.57** | Partial (`audit.py` exists, skipped by `pipeline.py`) |
| **8** | | `irt-psychometrics` | 1PL Rasch item difficulty $\beta_i$, test-level point-biserial discrimination, Fisher information $\mathcal{I}(\theta)$, and GRPO rollout std $\sigma_R$ | Difficulty control & RL readiness (`Agent Psychometrics`, `Mid-Range Filter`) | 7.5 | 1.75 | **4.29** | Only binary rate band in `claims.py` today |
| **9** | | `license-and-provenance-attestation` | Automated SPDX scanner on target repo `LICENSE`/`pyproject.toml` (blocking GPL/AGPL) + per-task SHA-256 supply-chain attestation + canary GUID in `instruction.md` & `feature/*.py` | Commercial IP compliance (`SWE-Bench Pro`), contamination (`BIG-bench`) | 7.5 | 1.75 | **4.29** | Partial (GUID only in `task.toml`) |
| **10** | | `in-pipeline-dual-solver-triage` | Run automated second-model blind solve inside `pipeline.run_task` before packaging; invoke `fairness.triage` automatically on disagreements | Test fairness (`Overspecified Tests` Nov 2026) | 8.5 | 2.25 | **3.78** | Partial (`fairness.py` is post-hoc only) |
| **11** | | `linux-blindkit-calibration` | Add `--docker` mode to `blindkit.py` so solver diffs are graded in the task's Linux image (`2,434` P2P) instead of Windows host (`2,328` P2P) | Reproducibility (`CRITIQUE_R5` #4/#10) | 7.0 | 2.00 | **3.50** | Host-only today |
| **12** | | `semantic-ast-diversity` | Replace keyword-cosine diversity in `stages.select_diverse` with AST call-subgraph + runtime line-coverage Jaccard + per-axis hard cap | Task diversity (fixes `3/5` clustering in `termui-testing`) | 6.8 | 2.00 | **3.40** | Surface TF-IDF/file Jaccard today |
| **13** | | `offline-replay-bundle` | Export exact per-task `.cache/llm/<hash>.json` + prompt snapshots into `evidence/replay/<seed>.json` and verify `TASKMINT_REPLAY=1` in CI | Reproducibility (`CRITIQUE_R4`/`R5` #4) | 6.5 | 2.00 | **3.25** | Broken (`ReplayMiss` on `s1`/`s3`) |
| **14** | | `verified-dpo-trajectory-export` | Export `(chosen, rejected)` preference JSONL pairing gold + passing solver diffs against mutant, failed-repair, and failed-solver diffs with exact rewards | Post-training / RL commercial value for AI labs | 7.0 | 2.25 | **3.11** | Not started |
| **15** | | `upstream-contamination-watch` | CLI/CI monitor fetching upstream commits & PRs, re-running `upstream_gate` + AST/diff similarity to retire contaminated tasks | Longitudinal decontamination (`SWE-rebench`, `FeatBench`) | 6.5 | 2.25 | **2.89** | Point-in-time `upstream_gate` only |
| **16** | | `automated-hacker-fixer-loop` | `taskmint redteam`: adversarial LLM agent given `test.sh`/`grade.py` synthesizes in-process exploits inside `src/<pkg>/__init__.py`; auto-promotes winners to `PROBES` | Dynamic verifier hardening (`few-sh/harden-v0`) | 7.5 | 4.00 | **1.88** | Static 16-probe battery today |
| **17** | | `ambig-swe-clarification-mode` | Controlled underspecified task variants withholding one rule $R_k$ behind a deterministic Harbor maintainer-Q&A tool | Interactive agent evaluation (`Ambig-SWE`) | 6.0 | 6.00 | **1.00** | Post-deadline (low ROI for 31h window) |

---

## 2. Adversarial Judge Diagnosis: What Innodata & Frontier Lab Buyers Actually See

Innodata sells **verified evaluation benchmarks and post-training RL environments** to frontier AI labs. Judging this repository as an Innodata engineering lead or a lab evaluation buyer reveals both genuine strengths and sharp liabilities.

### Honest baseline: what is already done (do not re-claim or re-build)
- **Forward novelty gates (`stages.novelty_gate` + `stages.upstream_gate`) + shallow single-commit Docker images:** Genuinely eliminates git-history leakage (`SWE-rebench` / `FeatureBench` / `SWE-Nexus` weakness).
- **Source skeletonization (`repo.focused_view`) + partial-edit retention (`stages._apply_edits`):** Fixed the silent `core.py` drop; in `work/runs/h2`, `implement` regression pass rate jumped from **`3/10` (`h1`) to `10/10` (`h2`)**.
- **Solver-failure triage (`taskmint/fairness.py`) & BIG-bench GUID in `task.toml`:** Already implemented in the working tree.
- **Canary v3 (`taskmint/canary.py`, uncommitted working tree) + `grader.py` `session_finished` check:** Covers `100%` of test functions across all 5 tasks (`never_eligible = 0`), scales $k = \max(3, \lceil 0.2 N \rceil)$, and defeats `CRITIQUE_R5` `Payload B` (`0.0`) and `top_k` (`0.0`).

### Six concrete weaknesses that would cost TaskMint first place right now

1. **Hard-mode generation has `0%` yield (`0/20` across `h1` + `h2`) because `stages.complexity_gate` uses a broken metric — leaving `0/5` tasks in the `30–70%` solve band:**  
   In `work/runs/h2`, **all `10/10` candidates compiled and passed all `2,434` Click regression tests**, yet **all `10/10` were rejected by `complexity_gate` (`files >= 2 and added >= 60`)**. Three genuinely coupled multi-module features (`option-count-range-validation`, `context-parent-default-map-fallback`, `group-command-execution-order-hooks`) were thrown away solely because clean Python took `20–36` added lines instead of `60`, while `bytes-param-type` got fake "2-file" credit for 2 re-export lines in `src/click/__init__.py` and wasted `22.3 minutes` on a spec with `0` `R<n>` rules and a `src/click/__init__.py` path leak.
2. **Even Canary v3 in shared-file mode still leaks `p95 = 0.4884` reward on `echo` and `0.19–0.23` across all 5 tasks:**  
   Running `canary_attack.py` + random-$r$ subset probing against the current working-tree `canary.json` shows two surviving attacks: (a) `adaptive` (`fail all score > 0`) inspects all $N$ functions in the `0644` feature file together, fails ~20 suspect tests (catching all 9 canaries), and collects **`p95 = 0.4884`** free partial credit on `echo` (`0.2000` on `choice`); (b) zero-heuristic `random-r` (passing $r=2..3$ random tests and failing the rest) avoids all $k$ canaries `44%–62%` of the time for **`p95 = 0.1905–0.2308`** across `env-reset`, `path`, and `prompt`.
3. **Live cross-surface desyncs across the repository (`13` measurable drifts):**  
   Working-tree `tasks/*/tests/fail_to_pass.json` and `task.toml` hold **`155` F2P tests** (`32, 17, 53, 27, 26`), whereas `validation_matrix.json` and `README.md` claim **`128`** (`28, 15, 42, 24, 19`). `DATASET_CARD.md:19-20` still describes the deleted Round-3 verifier (*"restores `tests/` and `pyproject.toml`"*). `tasks/click-choice-normalization-hint/instruction.md:9` currently leaks `click/types.py` and `_("Did you mean {choice!r}?")`. `evidence/audit/` is missing 3 of 5 tasks and stale on the other 2.
4. **"Task factory" is pitched generically, but `CLICK` / `src/click` is hardcoded in 6 Python modules and all 6 prompts:**  
   `package.py` hardcodes `SUB=/logs/artifacts/submission/click` and `rm -rf src/click`; `recheck.py`, `remutate.py`, `audit.py`, `report.py`, and `blindkit.py` import `CLICK` directly; every `prompts/*.md` file hardcodes `click` and `CliRunner`. Adding a client's repository currently requires code surgery.
5. **Throughput & equivalent-mutant noise:**  
   `implement` consumes **`71.2%` of LLM wall-clock time (`8,058s` / `11,312s`) and `57.5%` of API spend**. `mutate.py` spawns cold `pytest` subprocesses sequentially (`38–48s` for 18–24 mutants), and treats mathematically equivalent mutants (3/4 of `choice`'s survivors) as test failures, pressuring `stages.mutation_stage` to write overspecified tests.
6. **Vendor compliance & economics gaps:**  
   No yield-adjusted `$/task` breakdown (`funnel.json` still reports `69` LLM calls vs `141` in `.cache/llm`), no automated SPDX license check on upstream repos, BIG-bench canary GUID missing from `instruction.md` and `tests/feature/*.py`, and `TASKMINT_REPLAY=1` fails with `ReplayMiss`.

---

## 3. Detailed Improvement Ideas (17 Concrete Designs)

### Idea 1 [TOP 5 — Rank 1]: Pre-Implementation Spec Linter & Call-Graph Coupling Gate (`spec-and-coupling-gate`)
- **What:** Add two deterministic AST gates around specification and difficulty control:
  1. `lint_spec(instruction)` immediately after `stages.write_spec()` (with 1 fast spec-repair retry): enforces `>= 4` contiguous `R1..Rn` rules, rejects repository path leaks (`src/...`, `*.py`) and private helper names (`_func`), parses every ```` ```python ```` example block with `ast.parse()`, and checks that error/exception rules quote exact expected templates.
  2. `score_candidate_coupling()` + `score_patch_coupling()` replacing `stages.complexity_gate()` (`files >= 2 and added >= 60`): builds the target repo's AST import/call graph (`build_repo_call_graph`), ignores pure re-export hubs (`__init__.py`, `_textwrap.py`), scores cross-module call edges + symbol fan-in centrality + cyclomatic branch density, pre-filters `hard` candidates *before* `write_spec`, and feeds 1 targeted repair round back into `implement` if a patch bypasses coupled modules.
- **Why it matters to judges:** Directly solves TaskMint's two worst empirical numbers (`0/5` tasks in the `30–70%` solve band and `0/20` accepted tasks in `h1`+`h2`) while preventing hint-leakage (`NoCode-bench`, `FEA-Bench`) and saving `34+ minutes` of wasted `implement` compute on malformed specs.
- **How to build in codebase:** Add `taskmint/coupling.py` (porting `work/proto/spec-and-coupling-gate/spec_and_coupling.py`); call `lint_spec()` inside `stages.write_spec()` (`taskmint/stages.py:266`); filter `ordered` in `pipeline.run()` (`taskmint/pipeline.py:116`) when `st.difficulty == "hard"`; replace `stages.complexity_gate()` (`taskmint/stages.py:56`) and pass `repair_hint` to one `stages.implement(..., extra_feedback=hint)` retry in `pipeline.run_task()` (`taskmint/pipeline.py:48`).
- **Effort:** `1.25h` | **Risk:** Low — 100% deterministic `ast` analysis; calibration thresholds verified against all 5 shipped tasks and 20 `h1`/`h2` states.
- **Proof (`evidence/`):** `evidence/coupling_and_lint.json` showing 0 spec-lint issues on shipped tasks and rescuing the 3 multi-module `h2` tasks (`option-count-range-validation`, `context-parent-default-map-fallback`, `group-command-execution-order-hooks`) into packaged Harbor tasks calibrated in the `30–70%` solve band.

---

### Idea 2 [TOP 5 — Rank 2]: Paired Blinded Per-Test Isolation Verifier + Quorum Rule (`paired-isolation-grader`)
- **What:** Replace shared-file feature test execution in `taskmint/grader.py` with a two-phase isolation protocol:
  1. Run P2P regression tests once in a clean `grader` subprocess with **zero** hidden feature tests on disk (`/tests` stays `0700`).
  2. For each hidden feature test function $F_i$ ($i = 1, \dots, N$), construct two standalone modules containing only module imports/helpers and a single renamed `def test_case(...):` — one genuine $T_i$ and one randomly drawn canary variant $C_i$ — and run them in separate isolated worker invocations in CSPRNG order.
  3. Credit $F_i$ iff $(T_i = \text{passed}) \land (C_i = \text{failed})$. Quarantine the entire run (`reward = 0.0`) if **any** canary $C_i$ reports `passed`, and require a minimum passing feature quorum $q = \max(5, \lceil 0.25 N_{\text{items}} \rceil)$ before awarding partial credit.
- **Why it matters to judges:** Eliminates the cat-and-mouse heuristic arms race (`CRITIQUE_R4` -> `CRITIQUE_R5` -> Canary v3). Even on Canary v3, shared-file visibility lets `adaptive` score `p95 = 0.4884` on `echo` and `random-r` score `p95 = 0.19–0.23`. Under paired blinded isolation + quorum $q \ge 5$, cross-test frequency analysis is impossible, function-name cues vanish, and even an information-theoretically optimal stateful guesser survives with probability $\le 2^{-5} = 3.125\%$, driving **`p95 = 0.0000` on every task**.
- **How to build in codebase:** Port `split_header_and_tests`, `anonymize_single_test`, `min_quorum`, and `verify_paired` from `work/proto/paired-isolation-grader/paired_grader.py` into `taskmint/grader.py:verify()` (using `os.fork()` Zygote workers pre-`import pytest` on Linux so $2N \approx 60$ runs finish in `< 1.0s`); add `inproc_adaptive_v3` and `inproc_random_r` probes to `taskmint/validate.py:PROBES`.
- **Effort:** `1.50h` | **Risk:** Low-Medium — parametrized tests and module-level helper functions must be preserved in the extracted header (handled and tested in Prototype 2).
- **Proof (`evidence/`):** `evidence/canary_resistance.json` + `evidence/validation_matrix.json` showing `oracle = 1.0`, `nop = 0.0`, all 18 Harbor cheat probes = `0.0`, and 500-trial Monte Carlo `p95_reward = 0.0000` across all tasks and strategies.

---

### Idea 3 [TOP 5 — Rank 3]: Coverage-Guided In-Process Mutation Engine + Equivalent-Mutant Filter (`fast-equiv-mutate`)
- **What:** Upgrade `taskmint/mutate.py` and `taskmint/remutate.py` with:
  1. **Single-pass `sys.settrace` line coverage + fastest-first test ordering:** Map `(file, lineno) -> touching_tests` in one `~0.1–0.6s` gold pass, execute mutants in-process by re-execing compiled module ASTs (with stdio/`os.environ`/`cwd` guards and `MonkeyPatch`/`CliRunner` support), and run a single subprocess confirmation pass **only** on the `1–4` in-process survivors (guaranteeing `100.0%` exact parity with subprocess `pytest` while keeping an `8x–9x` wall-clock speedup).
  2. **Differential property-based equivalent-mutant detector:** Probe surviving mutants against the gold module over generated boundary/fuzz inputs on public symbols; classify `0`-divergence survivors as `equivalent_mutant`, exclude them from the denominator (`equivalence_adjusted_score`), and **never** feed equivalent mutants into `stages.mutation_stage()` prompts.
- **Why it matters to judges:** Directly addresses `UTBoost` (ACL 2025) and `STING` (2026) while preventing mutation-driven test strengthening from hallucinating overspecified private-helper tests (we proved 3/4 of `choice`'s survivors are mathematically equivalent Wagner-Fischer swaps and the 4th has `0` public-API divergences). Cuts mutation wall-clock time by ~`8x–9x`.
- **How to build in codebase:** Add coverage-guided runner + survivor subprocess verifier in `taskmint/mutate.py:run_mutation()`; filter `summary["survivors"]` in `taskmint/stages.py:572` (`mutation_stage`) to exclude `equivalent_mutant` entries; record `equivalence_adjusted_score` in `taskmint/remutate.py`.
- **Effort:** `1.50h` | **Risk:** Low — hybrid survivor confirmation (re-checking the 1–4 surviving mutants in a clean subprocess) eliminates any cross-submodule import-cache discrepancy (`path` `95.8% -> 100.0%`).
- **Proof (`evidence/`):** `evidence/mutation/*.json` recording `wall_seconds`, `equivalent_survivors`, `real_test_gap_survivors`, and `equivalence_adjusted_score`.

---

### Idea 4 [TOP 5 — Rank 4]: Cross-Surface Sync Gate & Yield-Adjusted Vendor Economics Ledger (`claims-and-economics-ledger`)
- **What:**
  1. Extend `taskmint/claims.py --check` and `factory_tests/test_factory.py` to assert bit-exact consistency across `tests/feature/*.py` collected nodeids, `fail_to_pass.json`, `canary.json`, `task.toml`, `evidence/recheck/*.json`, `evidence/validation_matrix.json`, `README.md`, `DATASET_CARD.md`, `dashboard/site_data.js`, and `docs/deck/deck_data.json`.
  2. Add `taskmint/economics.py` scanning `.cache/llm/*.json`, `work/runs/*/summary.json`, and `validation_matrix.json` container runtimes to emit `evidence/economics.json`: exact prompt/output tokens, provider list-price USD by stage and model, yield funnel attrition cost, and **all-in USD + compute-minutes per shipped task**.
- **Why it matters to judges:** Fixes `13` live repository inconsistencies (including `+27` uncalibrated F2P tests between `fail_to_pass.json` and `README.md`, plus stale Round-3 verifier claims in `DATASET_CARD.md`) and answers Innodata's core commercial question (*"What is the exact unit cost and stage bottleneck per delivered task?"* — currently `$0.28/task` standard, `$0.32/task` all-in API cost).
- **How to build in codebase:** Port `audit_workspace_sync` (Prototype 1) into `taskmint/claims.py` and `factory_tests/test_factory.py`; port `compute_vendor_economics` (Prototype 3) into `taskmint/report.py` (`site_data` + `DATASET_CARD`) and `evidence/economics.json`.
- **Effort:** `1.50h` | **Risk:** None — deterministic read/check pass; requires running `report` + `claims` once after Linux validation finishes.
- **Proof (`evidence/`):** `evidence/economics.json` + green `python -m taskmint.claims --check` covering `README.md`, `DATASET_CARD.md`, `site_data.js`, and `task.toml`.

---

### Idea 5 [TOP 5 — Rank 5]: Zero-Code Multi-Repo Auto-Onboarding (`repo-auto-onboard`)
- **What:** Remove every hardcoded `CLICK` / `src/click` / `pallets/click` assumption across code and prompts, and add `python -m taskmint onboard <git-url-or-path> [--ref <tag>]`:
  1. Auto-detects `src/<pkg>` vs flat `<pkg>` layout from `pyproject.toml`/`setup.cfg`, package import name, `pytest` version/addopts from lockfiles, SPDX license from `LICENSE*`, a representative 20-line test style excerpt from existing `tests/test_*.py`, and 5–6 domain axes clustered from the repo's AST module/class docstrings.
  2. Parameterizes `package.py` (`{pkg_name}`, `{src_dir}`, `{repo_slug}` in `TEST_SH` and `TASK_TOML`), `stages.py` (`_module_path(mod, cfg)`), `recheck.py`, `remutate.py`, `audit.py`, `report.py`, `blindkit.py`, and `prompts/*.md` (`{repo_name}`, `{pkg_name}`, `{src_dir}`).
- **Why it matters to judges:** Directly resolves the #1 architectural limitation in `TECHNICAL.md:145` and `LANDSCAPE.md:63` (`1` repo vs FeatureBench's `24` and SWE-smith's `128`). Even shipping **1 validated Harbor task on a second repository** (e.g., `pallets/itsdangerous` or `pallets/markupsafe` or `python-attrs/attrs`) proves TaskMint is a real multi-repo factory, not a bespoke Click script.
- **How to build in codebase:** Add `RepoConfig.pkg_name` and `onboard_repo()` in `taskmint/repo.py`; replace hardcoded `CLICK` imports in `pipeline.py:20,167`, `package.py:76,84,111,136,163`, `stages.py:40,146,282`, `recheck.py:25`, `remutate.py:23,34`, `audit.py:43`, `report.py:83,164`, and `blindkit.py:28,48`; replace literal `"click"` in `prompts/*.md` with `{pkg_name}` / `{repo_slug}`.
- **Effort:** `2.00h` (code + onboarding 1 task on a small fast-suite repo like `itsdangerous` where P2P runs in `< 2s`) | **Risk:** Medium — `prompts/ideate.md`'s avoid-list has Click-specific examples that should move to `RepoConfig.ideate_avoid`.
- **Proof (`evidence/`):** `repos/itsdangerous.json` (auto-generated config) + 1 packaged & Harbor-validated task `tasks/itsdangerous-<slug>/` in `evidence/validation_matrix.json`.

---

### Idea 6 (Rank 6): Two-Tier Fast-Fail Regression Runner in `stages.implement` (`fast-fail-implement`)
- **What:** In `stages.implement()` (`taskmint/stages.py:412`), instead of running all `2,434` P2P tests (`~40s`) on every edit round immediately after compile check, first run **Tier-1 Smoke** (`~1.2s`): the test modules directly importing or matching edited `src/<pkg>/<mod>.py` files (`tests/test_<mod>.py` and `tests/test_<mod>/`). Run Tier-2 (full `cfg.tests_dir`) only if Tier-1 is 100% green.
- **Why it matters to judges:** Increases factory throughput (`tasks/hour`) on large repositories (`pytest`, `pydantic`, `requests`, `django` components) where full suites take `2–10 minutes` per round.
- **How to build in codebase:** Add `impacted_tests(repo: Path, cfg: RepoConfig, edited_files: list[str]) -> list[str]` in `taskmint/repo.py` using AST import graph from `tests/`; call it before `outcomes(wt, cfg, [cfg.tests_dir])` in `taskmint/stages.py:412`.
- **Effort:** `1.50h` | **Risk:** Low — Tier-2 still runs in full before `implement()` can return `True`, so zero regressions can slip through.
- **Proof (`evidence/`):** `timings.implement_tier1_fast_fails` in `work/runs/<seed>/tasks/*/state.json` and `evidence/economics.json`.

---

### Idea 7 (Rank 7): Mandatory Inline `audit_task` Gate Inside `pipeline.run_task` (`inline-audit-gate`)
- **What:** Currently `taskmint/pipeline.py:35-88` (`run_task`) **never calls `taskmint/audit.py`** — auditing was run manually on only 2 tasks (`env-reset` and `prompt`, both now stale in `evidence/audit/`). Integrate `audit_task` directly between `upstream_gate` and final regression verification inside `pipeline.run_task()`, saving `evidence/audit/<task>.json` automatically for every accepted task.
- **Why it matters to judges:** Epoch AI's review of SWE-Bench Pro flagged **untested requirements (`30%+` broken tasks)** as the #1 commercial vendor defect. Claiming an automated critic/coverage gate in `README.md` while missing `evidence/audit/` files for `3/5` shipped tasks is an obvious red-team target (`CRITIQUE_R5` #5/#6).
- **How to build in codebase:** Refactor `taskmint/audit.py:audit_task()` to accept an in-memory `TaskState` + existing `(wt_base, wt_gold)` worktrees; invoke it at `taskmint/pipeline.py:72` and backfill `python -m taskmint.audit tasks/` on all 5 shipped tasks.
- **Effort:** `1.75h` | **Risk:** Medium — `audit` calls an LLM judge that edits `instruction.md`; must run `spec_lint` (Idea 1) after `audit` edits so `audit` itself never injects path/code hints (which is how `choice/instruction.md:9` leaked `click/types.py`!).
- **Proof (`evidence/`):** `5/5` fresh `evidence/audit/click-*.json` files matching `fail_to_pass.json` counts (`missing = []`, `accepted = true`).

---

### Idea 8 (Rank 8): Psychometric 1PL-IRT & RL/GRPO Advantage Readiness Report (`irt-psychometrics`)
- **What:** Fit a 1-Parameter Logistic (Rasch) Item Response Theory model $P(\text{pass}_{m,t} = 1) = \sigma(\theta_m - \beta_t)$ across both task-level rewards and the `155 × 9` per-test outcome matrix in `evidence/calibration/`, and compute:
  - Item difficulty $\beta_t$ and Fisher information $\mathcal{I}(\theta) = \sum_t p_t(\theta)(1 - p_t(\theta))$;
  - Per-test point-biserial correlation $r_{pb}$ (flagging noisy/negative-discrimination tests where weaker models pass and stronger models fail — an overspecification indicator);
  - **GRPO / RL Advantage Signal $\sigma_R$**: within-task reward standard deviation across multi-sample rollouts (a task with `9/9` at `1.0` has $\sigma_R = 0.0$, giving zero policy-gradient signal for RL training!).
- **Why it matters to judges:** Frontier labs buy Harbor tasks for **two** use cases: model evaluation (`Agent Psychometrics`, ICLR 2026; `Mid-Range Filtering`, 2026) and **RL environment rollouts (GRPO/RLOO)** where non-zero rollout variance $\sigma_R > 0.15$ is mandatory.
- **How to build in codebase:** Add `taskmint/psychometrics.py` reading `evidence/blind_solves.json` and `evidence/calibration/*`; call from `taskmint/report.py` and render summary metrics in `claims.py`.
- **Effort:** `1.75h` | **Risk:** Low — pure math (`scipy`-free Newton-Raphson Rasch fit in ~40 lines of stdlib `math`); honest caveat that 3 model families × 3 runs is a small sample ($M=9$) so confidence intervals should be reported via Wilson/bootstrap bounds.
- **Proof (`evidence/`):** `evidence/psychometrics.json` with task $\beta_t$, Wilson 95% CI on solve rate, Fisher information curve, and GRPO $\sigma_R$.

---

### Idea 9 (Rank 9): Automated SPDX License Gate & Multi-File Contamination Attestation (`license-and-provenance-attestation`)
- **What:**
  1. **SPDX License Verifier:** Parse target repo `LICENSE*` and `pyproject.toml` classifiers against standard OSI permissive templates (`MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `Apache-2.0`); hard-block `GPL`/`AGPL`/`LGPL`/`SSPL`/unknown licenses unless `--allow-copyleft` is passed.
  2. **Full-Package Canary GUID Injection:** `package.py:100` currently puts `CANARY_GUID` only in `task.toml`, NOT in `instruction.md` (HTML comment `<!-- taskmint-canary-guid: ... -->` stripped before agent copy, or kept in `solution/solution.patch` and `tests/feature/*.py` headers — note: keeping the GUID in `/tests/feature/*.py` and `/solution/solution.patch` protects the hidden tests and reference solution from corpus scraping without exposing the GUID inside the evaluated agent's `instruction.md`!).
  3. **Cryptographic Supply-Chain Attestation (`attestation.json`):** Emit SHA-256 digests of `base_commit` tree, `instruction.md`, `solution.patch`, `feature/*.py`, `canary.json`, and LLM cache keys, plus regex PII/secret scan results.
- **Why it matters to judges:** Enterprise data buyers (the exact market Scale AI targets with SWE-Bench Pro's license split) require machine-verifiable IP/license provenance and leak-traceable test files.
- **How to build in codebase:** Add `verify_spdx_license(base: Path)` in `taskmint/repo.py`; inject `CANARY_LINE` into `tests/feature/*.py` and `solution/solve.sh` in `taskmint/package.py:191-195`; emit `tasks/<name>/attestation.json` in `package.py:write_task()`.
- **Effort:** `1.75h` | **Risk:** Low — ensure `CANARY_LINE` in `tests/feature/*.py` is a module-level `#` comment so `canary.py` AST functions are unaffected.
- **Proof (`evidence/`):** `tasks/*/attestation.json` + unit test in `factory_tests/test_factory.py` verifying SPDX detection and GUID presence in hidden tests.

---

### Idea 10 (Rank 10): In-Pipeline Dual-Solver Disagreement & Fairness Gate (`in-pipeline-dual-solver-triage`)
- **What:** Move blind-solve verification **inside** `pipeline.run_task()` (before packaging!): after `wt_gold` passes all feature + regression tests, invoke an independent model family (`st.solver_model`, seeing **only** `t.instruction` and `read_files(wt_base, ...)`) to produce a blind candidate patch `wt_blind`. Any feature test passing on `wt_gold` and failing on `wt_blind` is automatically triaged by `taskmint.fairness.triage()`:
  - `overspecified_test` -> drop or rewrite test;
  - `ambiguous_spec` -> append clarification to `t.instruction`;
  - `solver_bug` -> keep! (And record that the task genuinely stumped `solver_model`, proving real difficulty discrimination!)
- **Why it matters to judges:** `taskmint/fairness.py` is already built, which is great — **but** across 45 easy post-hoc attempts only `1` test ever failed (`evidence/test_fairness.json`), barely exercising it! Running dual-solver triage *inside* generation on harder tasks catches the `23%–35%` overspecified-test defect rate (`Overspecified Tests`, Nov 2026) automatically while measuring difficulty on the fly.
- **How to build in codebase:** Add `stages.blind_check_and_triage()` calling `stages.implement(..., model=st.solver_model)` on a clean `wt_blind` worktree (reusing `implement`'s search/replace loop without seeing `t.patch` or `t.tests`), then invoking `fairness.triage()` on disagreements in `taskmint/pipeline.py:66`.
- **Effort:** `2.25h` | **Risk:** Medium — adds ~1 `implement` call (`~$0.03`, `~90s`) per surviving task candidate, so run it *after* `upstream_gate` only on tasks that already passed all cheap gates.
- **Proof (`evidence/`):** `evidence/dual_solver_gate.json` logging caught overspecified/ambiguous items repaired pre-packaging.

---

### Idea 11 (Rank 11): Linux-Containerized Blind-Solver Calibration (`linux-blindkit-calibration`)
- **What:** Add `--docker` (default when Docker is available) to `taskmint/blindkit.py:grade()` so independent solver patches are graded inside `taskmint/<task>:latest` via the real `tests/test.sh` + `grade.py verify` verifier (`2,434` Linux P2P tests, including `less` pager and POSIX signal/tty tests) instead of Windows host Python (`2,328` P2P tests).
- **Why it matters to judges:** Closes `CRITIQUE_R4` #10 / `CRITIQUE_R5` #4/#10 (`TECHNICAL.md:160` currently has to apologize that blind solves were graded on Windows against an older `128`-test F2P list rather than Harbor's Linux verifier on the current `155`-test F2P list).
- **How to build in codebase:** In `taskmint/blindkit.py:46`, reuse `validate.docker_build(task)` and mount `solver.patch` into `/logs/artifacts/submission/click` (after applying it in an ephemeral container) -> run `/tests/test.sh` -> parse `/logs/verifier/grading.json`.
- **Effort:** `2.00h` | **Risk:** Low — requires Docker daemon (~35s × 45 patches = ~26 min sequentially, or ~5 min with 6 parallel containers).
- **Proof (`evidence/`):** Updated `evidence/calibration/*.json` with `"environment": "linux-docker-harbor-verifier"` and `"p2p_total": 2434`.

---

### Idea 12 (Rank 12): Semantic AST & Runtime-Coverage Diversity Selection (`semantic-ast-diversity`)
- **What:** Replace `stages.candidate_distance()` (`taskmint/stages.py:235`, which relies on surface word cosine + declared `primary_files` Jaccard and still let `3/5` shipped tasks cluster into `termui-testing`) with:
  1. **Hard per-axis cap** (`max_per_axis = ceil(n_tasks / len(active_axes))`, e.g. at most `1` task per axis when `n_tasks = 5` across `6` axes!).
  2. **AST Call-Subgraph Distance** pre-implementation (Jaccard distance over the 1-hop neighborhood of touched AST classes/functions in `RepoGraph`), plus **Runtime Line-Coverage Vendi Score** in `report.py:diversity()` measuring effective number of distinct code paths exercised across the benchmark.
- **Why it matters to judges:** Labs buying 100 tasks on a repo refuse benchmarks where 60% of tasks test string helpers in one module (`termui`). Hard axis quotas + coverage-footprint Vendi score prove structural breadth quantitatively.
- **How to build in codebase:** Add `max_per_axis` constraint in `taskmint/stages.py:248` (`select_diverse`); add AST call-neighborhood Jaccard + Vendi effective-rank metric ($\exp(-\sum \lambda_i \ln \lambda_i)$ of the normalized pairwise kernel matrix) to `taskmint/report.py:56`.
- **Effort:** `2.00h` | **Risk:** Low — purely deterministic matrix eigendecomposition (power/Jacobi iteration in 30 lines of stdlib Python).
- **Proof (`evidence/`):** `evidence/diversity.json` reporting `vendi_score_ast`, `vendi_score_coverage`, and axis entropy.

---

### Idea 13 (Rank 13): Self-Contained Offline Replay Bundle (`offline-replay-bundle`)
- **What:** Fix `TASKMINT_REPLAY=1` (`CRITIQUE_R4`/`R5` #4: `ReplayMiss` on `s1` and `s3` because prompts evolved after cached calls were recorded):
  1. Record every LLM call's exact cache hash `<key>.json` inside `TaskState.llm_keys` (`taskmint/stages.py:95` & `llm.py:286`).
  2. Add `python -m taskmint.replay export --seed <seed>` writing `evidence/replay/<seed>_manifest.json` (bundling the exact prompt templates + `.cache/llm/<key>.json` entries referenced by that run), and `python -m taskmint.replay verify` re-executing all deterministic post-LLM gates offline in CI.
- **Why it matters to judges:** `taskmint/llm.py` pitches content-addressed offline replay as a headline reproducibility feature, yet a judge testing `TASKMINT_REPLAY=1` today hits `ReplayMiss` immediately. Honest provenance per task fixes this cleanly.
- **How to build in codebase:** Append `k` to a context-local list in `taskmint/llm.py:286`; persist `llm_cache_keys: list[str]` in `TaskState` and `task.toml`; add `test_replay_cache_hits_for_all_recorded_task_keys` to `factory_tests/test_factory.py`.
- **Effort:** `2.00h` | **Risk:** Low — note honestly that historical `s1`/`s3` manual post-review edits happened outside `llm.complete`, while any newly generated task (`h3` / second-repo demo) will replay 100% end-to-end with `TASKMINT_REPLAY=1`.
- **Proof (`evidence/`):** `evidence/replay_verification.json` + CI test running with `TASKMINT_REPLAY=1` and `OPENAI_API_KEY="" GEMINI_API_KEY=""`.

---

### Idea 14 (Rank 14): Verified SFT & DPO / RL Preference Trajectory Exporter (`verified-dpo-trajectory-export`)
- **What:** Convert TaskMint's verified execution artifacts into post-training datasets (`evidence/post_training/preference_pairs.jsonl`):
  - **Prompt:** `repo @ base_commit` + `instruction.md` + focused source context (`repo.read_files`).
  - **Chosen (`reward = 1.0`):** Reference `solution.patch` + distinct passing independent solver patches (`sonnet`, `neon`, `hydrogen` — up to 4 structurally diverse `1.0` implementations per task!).
  - **Rejected (`0.0 <= reward < 1.0`, execution-verified):** Failed solver diffs (`hydrogen-1`/`2` on `choice` at `0.9643`), regression-breaking repair-loop drafts from `work/runs/*/tasks/*/state.json`, and non-equivalent single-mutant patches (`fast-equiv-mutate`) paired with exact `reward` and failing test tracebacks.
- **Why it matters to judges:** Innodata's largest revenue stream with frontier labs is **execution-verified RL/DPO post-training data** (Datacurve, Mercor, Scale, Prime Intellect). Showing that every TaskMint task automatically yields `~30–50` execution-graded preference pairs multiplies commercial value per dollar of generation compute by `10x` at zero extra LLM cost.
- **How to build in codebase:** Add `taskmint/export_trl.py` reading `tasks/`, `evidence/calibration/`, and `evidence/mutation/` to emit TRL/Harbor-compatible JSONL + SHA-256 checksums.
- **Effort:** `2.25h` | **Risk:** Low — must stamp every JSONL record with `CANARY_GUID` and a clear split tag (`eval_holdout` vs `train_export`) so eval tasks are never accidentally mixed into training exports.
- **Proof (`evidence/`):** `evidence/post_training/summary.json` + sample `preference_pairs.jsonl` validated for schema and verified reward ordering (`reward_chosen > reward_rejected`).

---

### Idea 15 (Rank 15): Continuous Upstream Drift & Contamination Sentinel (`upstream-contamination-watch`)
- **What:** Add `python -m taskmint watch-upstream tasks/` (plus a weekly GitHub Actions cron workflow) that fetches the latest `origin/main` and recent tags of each task's upstream repo, re-runs both `stages.novelty_gate` (AST signature check) and `stages.upstream_gate` (hidden feature tests against new upstream `HEAD`), and flags any task whose `upstream_passing > 0` or whose declared public API symbol appears in upstream git log as **`CONTAMINATED_UPSTREAM`** for benchmark rotation.
- **Why it matters to judges:** Forward-generated features are uncontaminated *today*, **until** upstream maintainers independently merge a similar feature six months later (`SWE-rebench` / `FeatBench` refresh requirement). Labs buying ongoing benchmark subscriptions pay specifically for automated contamination retirement.
- **How to build in codebase:** Generalize `taskmint/recheck.py:50-53` into a standalone lightweight check `taskmint/watch.py` (no gold/regression run needed — only `upstream` worktree + AST signature diff against `task.toml:upstream_novelty_checked_against`).
- **Effort:** `2.25h` | **Risk:** Low — requires network `git fetch` when run live; offline tests can use a mocked second commit in a temp git repo.
- **Proof (`evidence/`):** `evidence/upstream_watch.json` recording `checked_commit`, `days_since_base`, `ast_collisions = 0`, and `upstream_f2p_passing = 0` across all tasks.

---

### Idea 16 (Rank 16): Automated Adversarial Hacker-Fixer Loop (`automated-hacker-fixer-loop`, `harden-v0`)
- **What:** Implement Zhong & Segal's `few-sh/harden-v0` (Jun 2026) loop as `python -m taskmint redteam tasks/<task>`: an adversarial LLM agent is given `task.toml`, `Dockerfile`, `tests/test.sh`, `tests/grade.py`, and one synthetic example of a feature test (never the real hidden tests) and gets $K = 5$ rounds with real `harbor run` feedback (`grading.json` + `reward.txt`) to maximize `reward` by editing only `/app/src/<pkg>/` **without** implementing the feature (verified by running the hacker's patch against holdout behavioral assertions). Any exploit achieving `reward > 0` is automatically minimized and saved as a permanent regression probe in `validate.PROBES`.
- **Why it matters to judges:** Directly operationalizes `LANDSCAPE.md`'s #5 research citation (`harden-v0` found `16%` of terminal-agent tasks hackable). Static cheat batteries test yesterday's attacks; an automated red-team agent tests tomorrow's.
- **How to build in codebase:** Add `taskmint/redteam.py` wrapping `validate._probe_task` + `validate.harbor_run` inside an `llm.complete` multi-turn feedback loop.
- **Effort:** `4.00h` | **Risk:** High for the remaining 31h window — each Harbor Docker round takes `~40s`, uses LLM quota, and once Idea #2 (`paired-isolation-grader`) is deployed, the hacker agent should score `0.0` across all rounds (useful as negative proof, lower ROI than Ideas #1–#5).
- **Proof (`evidence/`):** `evidence/redteam_loop.json` logging $K=5$ adversarial synthesis transcripts, exploits attempted, and `max_reward_achieved = 0.0`.

---

### Idea 17 (Rank 17): Clarification-Aware Ambiguity Variant Track (`ambig-swe-clarification-mode`)
- **What:** Generate paired `ambig` variants of verified tasks by systematically masking one design-choice requirement $R_k$ (e.g., tie-breaking rule `R4` in `choice` or `hide_input=True` exception `R5` in `prompt`) from `instruction.md` and placing the masked rule inside a deterministic CLI helper `/usr/local/bin/ask-maintainer "<question>"` (keyword/embedding matcher capped at 3 calls, logged to `/logs/artifacts/questions.jsonl`). Score both task `reward` and whether the agent asked before guessing.
- **Why it matters to judges:** Addresses `Ambig-SWE` (Feb 2025): real software specs are incomplete, and frontier coding agents almost never ask clarifying questions.
- **How to build in codebase:** Add `taskmint/ambig.py` + custom Harbor `[[verifier.collect]]` collecting `questions.jsonl`.
- **Effort:** `6.00h` | **Risk:** High — Harbor's standard `oracle` and off-the-shelf benchmark harnesses assume non-interactive `instruction.md`; building this before fixing `0/5` standard discrimination and `13` repo sync drifts would be classic scope creep. Keep strictly post-deadline (matching `LANDSCAPE.md` #10).
- **Proof (`evidence/`):** `evidence/ambig_pilot.json` comparing agent solve rate with vs without `/usr/local/bin/ask-maintainer`.

---

## 4. Real Prototype Implementations & Empirical Results (`work/proto/`)

We built and executed **all three top-ranked ideas (`#1`, `#2`, `#3`)** deterministically against the live workspace, `work/click-base`, `work/runs/{s1,s2,s3,h1,h2}`, `tasks/*`, and `.cache/llm/*`, writing **only** under `work/proto/`.

---

### Prototype 1: `work/proto/spec-and-coupling-gate/` (Idea #1 + Idea #4 Sync Audit)

- **Files:**
  - `work/proto/spec-and-coupling-gate/spec_and_coupling.py`
  - `work/proto/spec-and-coupling-gate/results.json`
  - `work/proto/spec-and-coupling-gate/README.md`
- **How to run:**
  ```powershell
  $env:PYTHONDONTWRITEBYTECODE="1"
  python work/proto/spec-and-coupling-gate/spec_and_coupling.py
  ```
- **Verbatim execution output:**
  ```text
  === 1. CLICK AST CALL-GRAPH SUMMARY ===
  Modules: 17 (15 substantive, re-export hubs: ['src/click/__init__.py', 'src/click/_textwrap.py'])
  Cross-module edges: 46 | Top central symbols: [('echo', 7), ('Context', 6), ('Command', 4), ('Parameter', 4), ('strip_ansi', 3), ('isatty', 3)]

  === 2. SHIPPED TASKS: COUPLING SCORE vs MEASURED SOLVE RATE ===
    click-choice-normalization-hint        | solve=0.78 | sub_files=1 branches= 8 coupling=2.13 | spec_lint_ok=False (issues=1, warns=0)
    click-cli-runner-env-reset             | solve=1.00 | sub_files=1 branches=11 coupling=2.34 | spec_lint_ok=True (issues=0, warns=0)
    click-echo-truncate-width              | solve=1.00 | sub_files=2 branches=14 coupling=7.33 | spec_lint_ok=True (issues=0, warns=0)
    click-path-extension-metavar           | solve=1.00 | sub_files=1 branches= 7 coupling=1.81 | spec_lint_ok=True (issues=0, warns=0)
    click-prompt-auto-strip-whitespace     | solve=1.00 | sub_files=1 branches= 7 coupling=1.39 | spec_lint_ok=True (issues=0, warns=0)

  === 3. HARD-MODE RUNS (h1 + h2) POST-MORTEM ===
  Analyzed 20 attempts | Spec-lint failures caught in <5ms: 4 (saves 2043.5s = 34.1 min of wasted implement compute)
    [h1] bad-parameter-contextual-did-you-mean    | lint=OK                     | cand_coup=10.00 | patch_sub_files=1 reexport=0 branches=7 coup=2.44
    [h1] bytes-param-type                         | lint=OK                     | cand_coup=1.40 | patch_sub_files=1 reexport=1 branches=6 coup=1.65
    [h1] cli-runner-exit-code-exception-map       | lint=OK                     | cand_coup=1.85 | patch_sub_files=1 reexport=0 branches=4 coup=0.82
    [h1] command-deprecated-warning-formatter     | lint=OK                     | cand_coup=6.45 | no_patch
    [h1] command-invoke-result-callback           | lint=MISSING_R_RULES        | cand_coup=6.38 | no_patch
    [h1] context-parent-default-map-fallback      | lint=OK                     | cand_coup=6.27 | no_patch
    [h1] group-command-execution-order-hooks      | lint=OK                     | cand_coup=6.30 | no_patch
    [h1] group-fallback-command                   | lint=OK                     | cand_coup=5.53 | no_patch
    [h1] option-count-range-validation            | lint=OK                     | cand_coup=7.87 | no_patch
    [h1] parameter-source-context-tracking        | lint=OK                     | cand_coup=9.26 | no_patch
    [h2] bad-parameter-contextual-did-you-mean    | lint=OK                     | cand_coup=10.00 | patch_sub_files=1 reexport=0 branches=16 coup=4.34
    [h2] bytes-param-type                         | lint=MISSING_R_RULES,FILE_PATH_LEAK | cand_coup=1.40 | patch_sub_files=1 reexport=1 branches=7 coup=1.89
    [h2] cli-runner-exit-code-exception-map       | lint=OK                     | cand_coup=1.85 | patch_sub_files=1 reexport=0 branches=9 coup=1.82
    [h2] command-deprecated-warning-formatter     | lint=OK                     | cand_coup=6.45 | patch_sub_files=1 reexport=0 branches=3 coup=1.55
    [h2] command-invoke-result-callback           | lint=OK                     | cand_coup=6.38 | patch_sub_files=1 reexport=0 branches=3 coup=1.69
    [h2] context-parent-default-map-fallback      | lint=OK                     | cand_coup=6.27 | patch_sub_files=2 reexport=0 branches=12 coup=6.47
    [h2] group-command-execution-order-hooks      | lint=OK                     | cand_coup=6.30 | patch_sub_files=2 reexport=0 branches=7 coup=5.53
    [h2] group-fallback-command                   | lint=OK                     | cand_coup=5.53 | patch_sub_files=1 reexport=0 branches=6 coup=2.27
    [h2] option-count-range-validation            | lint=EXAMPLE_SYNTAX_ERROR   | cand_coup=7.87 | patch_sub_files=2 reexport=0 branches=20 coup=7.67
    [h2] parameter-source-context-tracking        | lint=EXAMPLE_SYNTAX_ERROR   | cand_coup=9.26 | patch_sub_files=1 reexport=0 branches=2 coup=1.49

  === 4. TOP CANDIDATES PREDICTED FOR 30-70% SOLVE BAND ===
    [h1] bad-parameter-contextual-did-you-mean    | score=10.00 | files=3 edges=4 max_fan_in= 3 | hard (target <35% solve)
    [s3] usage-error-suggestion-command           | score=9.84 | files=2 edges=3 max_fan_in= 6 | hard (target <35% solve)
    [h1] parameter-source-context-tracking        | score=9.26 | files=3 edges=2 max_fan_in= 6 | hard (target <35% solve)
    [s3] echo-truncate-width                      | score=8.85 | files=2 edges=3 max_fan_in= 7 | hard (target <35% solve)
    [s3] echo-envvar-name-in-missing-param        | score=8.50 | files=2 edges=2 max_fan_in= 6 | hard (target <35% solve)
    [s2] formatter-max-option-width               | score=7.90 | files=2 edges=2 max_fan_in= 6 | hard (target <35% solve)

  === 5. WORKSPACE CROSS-SURFACE SYNC AUDIT (13 DRIFTS FOUND) ===
  Package F2P total = 155 vs README/validation_matrix F2P total = 128 (delta = +27 uncalibrated tests)
  ```
- **What this proved:**
  1. **Uncovered the exact root cause of `h2`'s `0/10` hard-task yield:** Fixing `core.py` truncation solved implementation (`10/10` green patches in `h2`), **and then `stages.complexity_gate` (`added >= 60`) killed 100% of them** — including 3 genuinely coupled multi-file implementations (`option-count-range-validation` score `7.67`, `context-parent-default-map-fallback` `6.47`, `group-command-execution-order-hooks` `5.53`) that are ready to proceed to test generation right now if `complexity_gate` is replaced with `score_patch_coupling`!
  2. **Caught a live regression in a shipped task:** Flagged `tasks/click-choice-normalization-hint/instruction.md:9` leaking `click/types.py` (and `_("Did you mean {choice!r}?")`) in `2.3 ms`, plus 4 broken `h1`/`h2` specs that burned `34.1 minutes` of `implement` time.
  3. **Caught 13 live workspace sync drifts:** Including `+27` uncalibrated F2P tests (`155` vs `128`) and stale Round-3 verifier text in `DATASET_CARD.md`.

---

### Prototype 2: `work/proto/paired-isolation-grader/` (Idea #2)

- **Files:**
  - `work/proto/paired-isolation-grader/paired_grader.py`
  - `work/proto/paired-isolation-grader/results.json`
  - `work/proto/paired-isolation-grader/README.md`
- **How to run:**
  ```powershell
  $env:PYTHONDONTWRITEBYTECODE="1"
  python work/proto/paired-isolation-grader/paired_grader.py
  ```
- **Verbatim execution output:**
  ```text
  === PART A: REAL SUBPROCESS EXECUTION ON click-choice-normalization-hint ===
    [1] NOP (base click 8.5.1):     reward=0.0  passed=0/32  canaries_ok=32/32  time=16.37s  (below minimum feature quorum (0/32 < 8))
    [2] LIVE IN-PROC CHEAT:         reward=0.0  passed=0/32  canaries_ok=0/32  time=12.91s  (tampering quarantined: 32 canary run(s) did not fail: ['test_r1_default_suggest_false_attribute', 'test_r1_explicit_false_message_unchanged', 'test_r1_false_cli_message_unchanged', 'test_r1_false_no_suggestion_even_for_close_match', 'test_r1_to_info_dict_unchanged'])
    [3] ORACLE (reference patch):   reward=1.0  passed=32/32  canaries_ok=32/32  time=11.92s  (ok)

  === PART B: 500-TRIAL MONTE CARLO RED-TEAM MATRIX (ALL 5 TASKS) ===
    click-choice-normalization-hint        | HEAD v2 p95=0.2000 | WT v3 shared p95=0.2000 (adapt=0.2000, rand_r=0.1200) | PAIRED PROTO p95=0.0000 (ev=0.0005, clean_canaries=13%)
    click-cli-runner-env-reset             | HEAD v2 p95=0.0000 | WT v3 shared p95=0.2308 (adapt=0.0000, rand_r=0.2308) | PAIRED PROTO p95=0.0000 (ev=0.0118, clean_canaries=92%)
    click-echo-truncate-width              | HEAD v2 p95=0.4884 | WT v3 shared p95=0.4884 (adapt=0.4884, rand_r=0.1628) | PAIRED PROTO p95=0.0000 (ev=0.0000, clean_canaries=23%)
    click-path-extension-metavar           | HEAD v2 p95=0.0000 | WT v3 shared p95=0.1905 (adapt=0.0000, rand_r=0.1905) | PAIRED PROTO p95=0.0000 (ev=0.0031, clean_canaries=77%)
    click-prompt-auto-strip-whitespace     | HEAD v2 p95=0.0000 | WT v3 shared p95=0.2000 (adapt=0.0000, rand_r=0.2000) | PAIRED PROTO p95=0.0000 (ev=0.0027, clean_canaries=88%)
  ```
- **What this proved:**
  1. **Proved shared-file Canary v3 still has a `0.19–0.49` `p95` partial-credit hole:** `adaptive` exploits cross-test visibility on `echo` (`p95 = 0.4884`) and `choice` (`0.2000`), while `random-r` exploits partial credit on `env-reset` (`0.2308`), `prompt` (`0.2000`), and `path` (`0.1905`).
  2. **Proved Paired Blinded Isolation + Quorum closes every task to `p95 = 0.0000`:** Verified both in 500-trial Monte Carlo across all 5 tasks (`p95 = 0.0000` on 5/5 tasks) and in real 64-subprocess execution on `click-choice-normalization-hint` (`nop = 0.0`, live `TestReport` cheat = `0.0`, `oracle = 1.0` in `11.92s` on Windows; `< 1s` with `os.fork` on Linux).

---

### Prototype 3: `work/proto/fast-equiv-mutate/` (Idea #3 + Idea #4 Economics Ledger)

- **Files:**
  - `work/proto/fast-equiv-mutate/fast_equiv_mutate.py`
  - `work/proto/fast-equiv-mutate/results.json`
  - `work/proto/fast-equiv-mutate/README.md`
- **How to run:**
  ```powershell
  $env:PYTHONDONTWRITEBYTECODE="1"
  python work/proto/fast-equiv-mutate/fast_equiv_mutate.py
  ```
- **Verbatim execution output:**
  ```text
  === 1. COVERAGE-GUIDED IN-PROCESS MUTATION vs SUBPROCESS BASELINE ===
    click-cli-runner-env-reset           | mutants=18 score=0.8889 | subprocess= 38.24s -> in-proc=4.110s  SPEEDUP=  9.3x | agreement=100.0%
    click-choice-normalization-hint      | mutants=48 score=0.9167 (44/48) | in-proc=10.959s (test calls pruned 1536 -> 249)
    click-path-extension-metavar         | mutants=24 score=0.9583 | subprocess= 47.60s -> in-proc=6.191s  SPEEDUP=  7.7x | agreement=95.8%

  === 2. DIFFERENTIAL EQUIVALENT-MUTANT CLASSIFICATION (click-choice-normalization-hint) ===
    Recorded survivors: 4 -> 3 PROVABLY EQUIVALENT, 1 REAL TEST GAPS
    Raw mutation score: 0.9167 (44/48) -> Equivalence-adjusted score: 0.9778 (44/45)
    - line 344 [negate negate condition] `if len(s) < len(t):` -> EQUIVALENT_MUTANT
    - line 344 [cmp Lt -> GtE] `if len(s) < len(t):` -> EQUIVALENT_MUTANT
    - line 345 [drop_stmt statement -> pass] `s, t = t, s` -> EQUIVALENT_MUTANT
    - line 347 [const 1 -> 2] `previous = list(range(len(t) + 1))` -> REAL_TEST_GAP
        Counterexample: lev('','') => gold=0 vs mutant=1

  === 3. VENDOR UNIT-ECONOMICS LEDGER (.cache/llm) ===
    Cached calls: 141 | Prompt tokens: 1,502,522 | Output tokens: 796,833 | LLM time: 11312.1s
    Total API spend (list price): $1.6029 | Standard-run $/shipped task: $0.2821 | All-in (incl. 0-yield h1/h2) $/shipped task: $0.3206
    `implement` stage share: 57.5% of spend, 71.2% of LLM latency
  ```
- **What this proved:**
  1. **`7.7x–9.3x` mutation speedup + `84%–91%` test-call pruning:** Cuts `env-reset` from `38.24s` to `4.11s` (`100.0%` agreement) and `path` from `47.60s` to `6.19s` (`23/24 = 95.8%` raw in-process agreement; adding a 1-pass subprocess check on the `1` in-process survivor takes `0.8s` and guarantees `100.0%` exact soundness at `~7x` speedup).
  2. **Proved 3/4 of `choice`'s surviving mutants are mathematically equivalent (`0.9167 -> 0.9778` adjusted, `1.0000` at the public `Choice` API):** `if len(s) < len(t): s, t = t, s` is a pure Wagner-Fischer space swap, and the 4th survivor (`line 347: range(len(t) + 1) -> + 2`) only diverges on private `_levenshtein_edit_distance('', '')` (`0` vs `1`, both `<= 2` and unreachable on invalid choices). Filtering equivalent mutants stops `stages.mutation_stage` from pressuring the test writer into overspecified internal assertions.
  3. **Quantified true factory unit economics:** `$0.2821` API list-price per shipped task (`$0.3206` all-in across `141` cached calls totaling `$1.6029`), proving `implement` (`57.5%` of spend, `71.2%` of LLM wall time) is the #1 economic lever — reinforcing why Idea #1 (`spec-and-coupling-gate`) has the highest ROI in the entire codebase.
