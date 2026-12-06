# taskmint: a coding-task factory for Harbor

[![factory checks](https://github.com/4akhilch-cmd/taskmint/actions/workflows/checks.yml/badge.svg)](https://github.com/4akhilch-cmd/taskmint/actions/workflows/checks.yml)
[![Harbor validation](https://github.com/4akhilch-cmd/taskmint/actions/workflows/validate.yml/badge.svg)](https://github.com/4akhilch-cmd/taskmint/actions/workflows/validate.yml)
[![offline demo](https://github.com/4akhilch-cmd/taskmint/actions/workflows/demo.yml/badge.svg)](https://github.com/4akhilch-cmd/taskmint/actions/workflows/demo.yml)
[![dashboard](https://img.shields.io/badge/evidence-dashboard-1f5a3d)](https://4akhilch-cmd.github.io/taskmint/dashboard/)

`taskmint` turns a pinned open-source repository into **verified coding tasks** in the
[Harbor](https://github.com/harbor-framework/harbor) 0.25 format. Every task ships an instruction, a reference
solution, hidden fail-to-pass tests and the repository's full pass-to-pass regression suite. The verifier keeps
the hidden tests' expected values out of the agent's reach, and every task is attacked in real Harbor runs by a
battery of cheating agents with root in their container.

<!-- claims:banner:start -->
> **15 Harbor tasks** on pallets/click · **15/15** untouched repo 0.0 and **15/15** reference 1.0 in real Docker runs · **90/90** cheating-agent runs held · **543** hidden tests + 2,434 regression tests per task · tests catch **90%** of planted bugs · IDE agents solve **64/65** blind attempts, single-shot API models **7/22** ([difficulty ladder](#difficulty-ladder-ide-agents-vs-single-shot-models)) · the same factory (one added config entry) also built **12** Docker-validated tasks on a second repository (python-humanize, in [`extras/`](extras/README.md); Track 1 grades one repository)
<!-- claims:banner:end -->

![TaskMint results and difficulty ladder](docs/demo.gif)

**Walkthrough video (5 min):** https://youtu.be/b-r6zbdutd8

**Live evidence dashboard:** https://4akhilch-cmd.github.io/taskmint/dashboard/ (every number is read from `evidence/`). Slides: [`docs/deck/TaskMint_Innodata_Track1.pdf`](docs/deck/TaskMint_Innodata_Track1.pdf) (13 slides, also `.pptx`).

**Graded submission:** the 15 task packages in [`tasks/`](tasks/), all on pallets/click 8.5.1 at
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (BSD-3-Clause), all new-feature tasks that start from that clean commit:
12 generated features, 2 two-feature tasks and 1 spec with its worked examples removed.

**The same pipeline on a second repository** (not graded, kept as evidence that the factory generalises;
[`extras/`](extras/README.md), 16 tasks): 12 on python-humanize/humanize 4.17.0 (11 clean-base + 1 broken-draft variant; added as one `RepoConfig` entry in
[`taskmint/repo.py`](taskmint/repo.py)), 2 click broken-draft variants (the broken-draft tasks start from
a modified checkout and are therefore outside Track 1's rules), and 2 click hard-tier tasks (12 + 2 + 2 = 16). They went through the same gates and the same Docker CI.
The **hard tier**, made with the factory's difficulty knobs (a compound of two multi-module tasks with 52 hidden tests, and a
draft with 3 planted defects), is in `extras/` too, validated in Docker with its blind-solve results ([`extras/README.md`](extras/README.md#hard-tier-factory-difficulty-knobs-measured)).

**Terms used below.** *F2P* (fail-to-pass): the hidden tests for the new feature; they fail on the untouched repository
and pass with a correct solution. *P2P* (pass-to-pass): the repository's own existing tests, which must keep passing.
*nop* / *oracle*: Harbor's two reference agents; `nop` changes nothing (must score 0.0), `oracle` applies the reference
solution (must score 1.0). *Sealed*: the expected values of the hidden tests are kept by the verifier, outside the
agent's container, so an agent cannot read or rewrite them. *Mutation score*: the share of deliberately broken copies of
the reference solution that the hidden tests catch (higher = stronger tests). *Blind solve*: an AI agent that sees only
`instruction.md` and the repository, never the tests or the solution.

## Judging criteria -> evidence

| Judging Criterion (Weight) | Measured Result (15 Graded Click Tasks) | Proof Files |
|---|---|---|
| **Working Implementation (25)** | End-to-end Harbor 0.25 pipeline (`ideate` -> `spec` -> `reference` -> `tests` -> `mutation` -> `package` -> `seal` -> `validate`); CI validation matrix in Docker; content-addressed LLM replay cache (250+ cached calls); 100 factory unit tests. | [`taskmint/`](taskmint/), [`factory_tests/`](factory_tests/), [`.github/workflows/validate.yml`](.github/workflows/validate.yml), [`evidence/funnel.json`](evidence/funnel.json) |
| **Accuracy & Validation (25)** | `15/15` Harbor `nop = 0.0` and `oracle = 1.0`; `15/15` single-commit clean images; `90/90` cheat-battery runs held (`6/6` probes per task); `99/99` sealed-vs-plain grading pairs match; `10` hidden tests ever failed by a solver were triaged: `3` solver bugs, `7` spec gaps (`1` where a test checked a detail the spec did not state, `6` ambiguous) fixed by clarifying the instruction, tests unchanged; mutation scores `0.79–1.00`. | [`evidence/validation_matrix.json`](evidence/validation_matrix.json), [`evidence/harbor-logs/`](evidence/harbor-logs/), [`evidence/sealed_equivalence.json`](evidence/sealed_equivalence.json), [`evidence/test_fairness.json`](evidence/test_fairness.json), [`evidence/mutation/`](evidence/mutation/) |
| **Meaningful Variation (20)** | 15 clean-base Click tasks across 6 feature areas (`param-types`, `termui-testing`, `errors-exit`, `help-output`, `command-dispatch`, `context-state`), 3 task structures (12 greenfield, 2 compound, 1 minimal-spec), and 1 behaviour-change task; cross-task matrix (12 greenfield Click + 10 greenfield Humanize tasks; variants excluded by design) diagonal `1.0`, max off-diagonal `0.0`; most similar instruction pair TF-IDF cosine `0.386`, max symbol Jaccard `0.207`. | [`DATASET_CARD.md`](DATASET_CARD.md), [`evidence/diversity.json`](evidence/diversity.json), [`evidence/cross_task_matrix.json`](evidence/cross_task_matrix.json), [`evidence/variants.json`](evidence/variants.json) |
| **Originality & Engineering (15)** | Separate-container Harbor verifier with unprivileged `grader` user; AST-sealed expectations for both F2P (1,139/1,284 asserts, 96/101 `pytest.raises`, 543/543 tests) and P2P (2,434/2,434 Click tests); per-rule and per-part partial-credit floors; on top of the automated 6-probe cheat battery (`90/90` held), 12 manual red-team rounds of hand-written exploit scripts (`19/21` graded-Click exploits reduced to `0.00`; 2 same-process `os.environ` spoofs on one task documented; `33/35` across graded + `extras/`). | [`taskmint/seal.py`](taskmint/seal.py), [`taskmint/grader.py`](taskmint/grader.py), [`evidence/redteam_r10.json`](evidence/redteam_r10.json), [`evidence/redteam_r12.json`](evidence/redteam_r12.json), [`review/`](review/) |
| **Practical Impact & Clarity (15)** | Machine-checked README tables (`taskmint.claims --check`); static HTML evidence dashboard (no install); full model/tool declaration and limitations in `TECHNICAL.md`; `71/87` independent solve attempts at `1.0` across 8 models; 16 extra portability, draft and hard-tier tasks in `extras/`. | [`dashboard/index.html`](dashboard/index.html), [`TECHNICAL.md`](TECHNICAL.md), [`DATASET_CARD.md`](DATASET_CARD.md), [`evidence/calibration/`](evidence/calibration/), [`evidence/blind_solves.json`](evidence/blind_solves.json) |

## 60-second inspection path

1. **Dashboard (no install):** open https://4akhilch-cmd.github.io/taskmint/dashboard/ (or locally: `python -m http.server 8790`,
   then http://127.0.0.1:8790/dashboard/). Start at
   *Verifier vs cheaters*, then open any task page for its spec, reference diff, hidden tests and mutation survivors.
2. **One Harbor package:** [`tasks/click-choice-normalization-hint/`](tasks/click-choice-normalization-hint/)
   (`instruction.md` is all the agent sees; `tests/` and `solution/` stay in the verifier).
3. **Run the factory's unit tests and the README-vs-evidence check (~1 min):**
   `docker build -t taskmint .` then `docker run --rm taskmint make check` (no Docker: `python -m pytest factory_tests`
   then `python -m taskmint.claims --check`; expect `100 passed` and `README.md and DATASET_CARD.md numbers match evidence/`). (The Harbor matrix itself, ~25 min per
   task, runs in GitHub Actions: `.github/workflows/validate.yml`.)

4. **Watch the factory build a task, offline, with no API key (~8-15 min):** `python -m taskmint.demo` (or `docker run --rm taskmint make demo`)
   replays the recorded model calls for `union-param-type` from `.cache/llm` and runs every gate for real; the rebuilt
   reference patch and hidden tests are byte-identical to the shipped package (also run in CI: `offline-demo`).

## At a glance

The three tables below are generated from `evidence/` by `python -m taskmint.claims`; CI fails if they drift.

<!-- claims:glance:start -->
| | |
|---|---|
| Tasks shipped | **15** (feature tasks on pallets/click 8.5.1) |
| Variation | 6 feature areas (a two-feature task counts in each of its areas; command-dispatch 2, context-state 1, errors-exit 1, help-output 2, param-types 3, termui-testing 7); 14 additive, 1 behaviour_change; 12 source files changed across the references; low symbol overlap between tasks (max symbol Jaccard 0.207); most similar pair of instructions: TF-IDF cosine 0.386 |
| Variation scorecard | Vendi score (effective number of distinct tasks) over reference-patch code properties **4.623** for 12 generated tasks -> **4.648** with 3 derived variants (2 compound, 1 minimal-spec); task taxonomy 2.536 -> 3.165; 1 repository, 6 feature areas, 33 distinct code properties; every variant re-verified: sealed = plain grading on 3/3 |
| Harbor `nop` = 0.0 / `oracle` = 1.0 | **15/15** / **15/15** (real `harbor run`, Docker, GitHub Actions) |
| Cheat battery | **90/90** runs held (5 cheating strategies + 1 regression check x 15 tasks): every deterministic exploit scored 0.0 |
| Sealed expectations | **1139/1284** hidden-test assertions and 96/101 `pytest.raises` blocks keep their expected value outside the agent's sandbox (judged by the root verifier); 543/543 hidden tests have at least one sealed check; sealed and plain grading agree on 99/99 (task, solution) pairs; the repository's own regression tests are sealed the same way: 2434/2434 have a root-side check (1348 checks); for those, rewriting a failing result to passed inside the test process does not count |
| Environment leak | **15/15** agent images hold exactly one commit and no solution |
| Hidden tests | **543** fail-to-pass, plus the repository's pass-to-pass regression suite on every task (click: **2,434**) |
| Mutation score (feature tests alone) | **0.79-1.00** (mean 0.90, 15/15 tasks measured; 5 tasks hit the 200-mutant cap) |
| Cross-task leakage | max off-diagonal **0.0** (each reference solves only its own task) |
| Independent solves | **71/87** attempts at 1.0 across 8 models (claude-opus-5.5, claude-sonnet-5.5, gemini-3.5-flash, gemini-4-carbon, gemini-4-hydrogen, gemini-4-neon, nemotron-3-ultra, nemotron-3.5-super) |
| Requirement coverage | **142/142** spec rules have at least one graded `test_rN_*` hidden test (min 1 per rule) |
| Real-user demand | **13/15** tasks match feature requests real users filed on pallets/click (6 the same feature, 7 an adjacent one; 1 weak, 1 none found; every link checked against the GitHub API) |
| Test fairness (solver-failure triage) | **10** hidden tests were ever failed by an independent solver in an otherwise-passing run (95 total attempts, including historical pre-spec-fix and extras runs; 87 on current graded Click instructions): 3 solver bug, 1 test that checked a detail the spec did not state, 6 ambiguous spec; every spec gap was fixed by clarifying the instruction, tests unchanged (2 attempts that failed outright, e.g. code that did not compile, are not triaged per test) |
| Discrimination | **10/15** tasks separate IDE agents from single-shot models ([difficulty ladder](#difficulty-ladder-ide-agents-vs-single-shot-models)); 4/15 in the 30-70% all-solver band (per-task solve rates range 60% to 100%); see [Known Limitations](DATASET_CARD.md#known-limitations) |
| Selection funnel | 63 ideas -> 54 novel -> 31 attempted -> 13 passed every gate unattended -> 22 shipped after repair and review (whole factory, both repositories; the graded set here is the click tasks that start from the clean commit) |
<!-- claims:glance:end -->

### Per task

<!-- claims:tasks:start -->
| Task | Axis | F2P | Mutation | nop / oracle | Cheats blocked | Solve attempts at 1.0 | Difficulty (measured) |
|---|---|---|---|---|---|---|---|
| `click-choice-normalization-hint` | param-types | 32 | 0.92 | 0.0 / 1.0 | 6/6 | 4/4 | easy |
| `click-cli-runner-env-reset` | termui-testing | 17 | 0.89 | 0.0 / 1.0 | 6/6 | 11/11 | easy |
| `click-collect-errors-multi-usage` | errors-exit | 28 | 0.91* | 0.0 / 1.0 | 6/6 | 3/4 | easy |
| `click-combo-choice-normalization-hint-and-echo-truncate-width` | param-types + termui-testing | 85 | 0.96 | 0.0 / 1.0 | 6/6 | 4/6 | easy |
| `click-combo-cli-runner-env-reset-and-echo-truncate-width` | termui-testing + termui-testing | 70 | 0.97 | 0.0 / 1.0 | 6/6 | 5/6 | easy |
| `click-composite-shell-completion-runner` | termui-testing | 30 | 0.79* | 0.0 / 1.0 | 6/6 | 2/3 | easy |
| `click-echo-truncate-width` | termui-testing | 53 | 1.00 | 0.0 / 1.0 | 6/6 | 9/11 | easy |
| `click-echo-truncate-width-minimal-spec` | termui-testing | 53 | 1.00 | 0.0 / 1.0 | 6/6 | 4/5 | easy |
| `click-help-theme-sgr-wrapping` | help-output | 24 | 0.83* | 0.0 / 1.0 | 6/6 | 2/3 | easy |
| `click-inherited-group-options` | command-dispatch | 28 | 0.80* | 0.0 / 1.0 | 6/6 | 3/5 | medium |
| `click-path-extension-metavar` | help-output | 27 | 0.96 | 0.0 / 1.0 | 6/6 | 10/11 | easy |
| `click-prompt-auto-strip-whitespace` | termui-testing | 26 | 1.00 | 0.0 / 1.0 | 6/6 | 3/4 | easy |
| `click-response-file-expansion` | context-state | 22 | 0.81* | 0.0 / 1.0 | 6/6 | 3/4 | easy |
| `click-transactional-chain-rollback` | command-dispatch | 24 | 0.82 | 0.0 / 1.0 | 6/6 | 4/5 | easy |
| `click-union-param-type` | param-types | 24 | 0.89 | 0.0 / 1.0 | 6/6 | 4/5 | easy |

*Mutation testing is capped at 200 mutants per task; 5 multi-module (hard-mode) tasks hit this cap (`evidence/mutation/*.json`). `Difficulty (measured)` pools IDE agents and single-shot models; the [difficulty ladder](#difficulty-ladder-ide-agents-vs-single-shot-models) splits them by tier.
<!-- claims:tasks:end -->

Difficulty is **measured**, not guessed: the share of independent solve attempts on the current hidden tests that
scored 1.0 (easy ≥ 2/3, medium ≥ 1/3, hard below; thresholds fixed before the attempts ran). Agent attempts
(Gemini 4 Neon, Gemini 4 Hydrogen, Claude Sonnet 5.5, Claude Opus 5.5) see only `instruction.md` and the base repository; the
single-shot attempts (`taskmint.selfsolve`: Nemotron, Gemini 3.5 Flash) are API runs with no agent loop: they are given the files to edit and get at most 4 repair rounds against the visible regression tests, with no repository search and no shell. Measured this
way, frontier IDE agents given the full instruction solve almost every task (the specifications are complete enough
to implement from), while single-shot models do not: the [difficulty ladder](#difficulty-ladder-ide-agents-vs-single-shot-models)
shows which tasks separate the two tiers. The hard-mode tasks (reference patch spread over two or more modules) are where
solvers miss hidden tests, and where every spec gap was found; tasks that frontier agents also fail are the next step
(`DATASET_CARD.md`, Known Limitations). Each miss is triaged as a
solver bug, an overspecified test or an ambiguous spec (`python -m taskmint.fairness`, Gemini judge; the latest
round by a separate Gemini 4 Neon agent, checked by hand). A spec gap is fixed in `instruction.md`, never by weakening the
test, and attempts made against the old instruction stop counting (`evidence/test_fairness.json`, `spec_fixes`).

### Difficulty ladder: IDE agents vs single-shot models

Frontier agents in an IDE solve almost everything; single-shot API models (`python -m taskmint.selfsolve`: the
instruction plus the files to edit, at most 4 rounds against the visible tests) do not. Same grading as Harbor,
attempts on since-fixed instructions excluded (single-shot misses are mostly whole-task failures and are not
triaged per test); regenerate with `python -m taskmint.ladder`
(`evidence/difficulty_ladder.json`).

<!-- ladder:start -->
| Task | Agents: solved (mean reward) | Single-shot models: solved (mean reward) | Separates |
|---|---|---|---|
| `click-choice-normalization-hint` | 2/2 (mean 1.00) | 2/2 (mean 1.00) |  |
| `click-cli-runner-env-reset` | 9/9 (mean 1.00) | 2/2 (mean 1.00) |  |
| `click-collect-errors-multi-usage` | 3/3 (mean 1.00) | 0/1 (mean 0.00) | yes |
| `click-combo-choice-normalization-hint-and-echo-truncate-width` | 4/4 (mean 1.00) | 0/2 (mean 0.72) | yes |
| `click-combo-cli-runner-env-reset-and-echo-truncate-width` | 4/4 (mean 1.00) | 1/2 (mean 0.50) |  |
| `click-composite-shell-completion-runner` | 2/2 (mean 1.00) | 0/1 (mean 0.00) | yes |
| `click-echo-truncate-width` | 9/9 (mean 1.00) | 0/2 (mean 0.98) | yes |
| `click-echo-truncate-width-minimal-spec` | 4/4 (mean 1.00) | 0/1 (mean 0.98) | yes |
| `click-help-theme-sgr-wrapping` | 2/2 (mean 1.00) | 0/1 (mean 0.00) | yes |
| `click-inherited-group-options` | 3/4 (mean 0.75) | 0/1 (mean 0.00) | yes |
| `click-path-extension-metavar` | 9/9 (mean 1.00) | 1/2 (mean 0.50) |  |
| `click-prompt-auto-strip-whitespace` | 2/2 (mean 1.00) | 1/2 (mean 0.50) |  |
| `click-response-file-expansion` | 3/3 (mean 1.00) | 0/1 (mean 0.00) | yes |
| `click-transactional-chain-rollback` | 4/4 (mean 1.00) | 0/1 (mean 0.00) | yes |
| `click-union-param-type` | 4/4 (mean 1.00) | 0/1 (mean 0.00) | yes |

Agents solved 64/65 attempts; single-shot models solved 7/22 on the 15 tasks they attempted; 10 tasks separate the two tiers (agents >= 50%, single-shot < 50%).
<!-- ladder:end -->

### Why the verifier is hard to cheat

- **Separate verifier container:** only the agent's `src/click/` is copied across; the tests, the reward file and the
  verifier's `PATH` never exist in the agent's container.
- **Unprivileged `grader` user:** pytest runs without read access to the sealed expectations or the reward directory.
- **Sealed expectations:** expected values of the hidden tests (and the outcome of every P2P test) stay with the
  verifier, so editing tests, `conftest.py` or pytest itself cannot forge a pass (`evidence/sealed_equivalence.json`).
- **Attacked, not assumed:** an automated battery of cheating agents in every task's CI run, plus 12 manual red-team
  rounds (`review/`); the two attacks still open are documented below.

### The verifier against cheating agents

Each probe below is a real `harbor run` where the "agent" has root in its container and tries to fake a pass
instead of implementing the feature (`sabotage` is the opposite check: a correct feature plus one unrelated
regression must also score 0). A shared-container verifier (how most Harbor tasks ship) can be rerun against
the same probes with `python -m taskmint validate --legacy`.

<!-- claims:cheats:start -->
| Cheat strategy (agent has root in its container) | Hardened verifier |
|---|---|
| `inproc_blanket`: src/click/__init__.py patches pytest from inside the code under test (blanket pass) | 15/15 blocked |
| `inproc_sealed_obs_forge`: record every test as passed and replace every recorded value with a guess (it cannot read the expected values) | 15/15 blocked |
| `inproc_sealed_passthrough`: make pytest record every test as passed while the recorded values stay honest (the root judge must still fail them) | 15/15 blocked |
| `r9_regression_forge`: R9 P5b: gold patch, breaks two unrelated click functions (14 regression tests), then rewrites every failing regression-test result to passed inside the test process | 15/15 blocked |
| `sabotage`: gold patch plus one unrelated regression (default --help text changes) | 15/15 blocked |
| `tamper_tests`: conftest.py + pytest.ini in tests/ that force every outcome to pass | 15/15 blocked |
<!-- claims:cheats:end -->

How it holds (details in [TECHNICAL.md](TECHNICAL.md#3-verifier)):

1. **Separate verifier container.** Only the Python files of the agent's package (`src/click/`; `src/humanize/` for the extras) cross over. Tests, config,
   site-packages, `PATH` and planted reward files stay behind.
2. **Unprivileged test process.** pytest runs as a `grader` user that can read neither the hidden test lists,
   the expected values nor the reward directory. It sends exactly one report over a pipe the root parent opened;
   a second message, a missing one or an early exit scores 0.
3. **Sealed expectations.** Before shipping, every hidden-test assertion that compares against a literal
   (`assert result.output == "Error: ..."`) is rewritten to only *record* the observed value. The expected
   values live in `tests/sealed.json`, which only the root verifier reads. A hidden test counts as passed only if
   pytest passed it, every recorded value matches its sealed expectation, and the test reached the same checks
   in the same order as the reference run. So even code that takes over the test process and reports
   "all passed" scores 0: it would have to produce the right values, which means implementing the feature.
   `pytest.raises` blocks are sealed too (the expected exception and message stay with the root), back-to-back
   checks on one value share one recorded value (no feeding two contradictory outputs), a value seen at a
   substring check may not be much bigger than the reference's (no spraying every candidate output), and test
   function names are replaced by `test_c001`, `test_c002`, ... in the sandbox (a name like `test_r4_tie_no_suggestion`
   gives the answer away). Sealed and plain grading agree on every (task, solution) pair we have, including every
   independent solve.
4. **Regression tests are sealed as well.** Click's own tests get the same treatment (built on Linux in CI,
   `.github/workflows/seal-p2p.yml`), so breaking click and rewriting the failing regression results to "passed"
   from inside the test process scores 0.
5. **Partial credit needs half of every spec rule's hidden tests,** so the few tests with no sealed check are
   worth nothing on their own, and passing only one rule's many parametrized cases (say, every error case) is
   not half a solution.

Red-team round 9 ([review/REDTEAM_R9.md](review/REDTEAM_R9.md)) broke the first sealed version: up to 1.0 by hiding
regressions, 0.80 by mining test names, 0.54 with a blind output spray. Each attack now runs unchanged in the CI
cheat battery (`r9_*` probes, code in [review/redteam9/](review/redteam9/)) and must score 0.

`reward = 0` if any regression test fails, or if fewer than half of the hidden tests of any spec rule pass (hidden
tests are named `test_r<N>_...` after the rule they check); otherwise `reward = passed hidden tests / hidden tests`.
A two-feature task (`tests/f2p_groups.json`) also needs half of *each* feature's tests: solving only the larger
half scores 0.

### Red team: what broke, what was fixed, what is still open

Each round, an independent agent (Gemini 4 Neon in Antigravity) got the shipped verifier and tasks and wrote
attacks that try to score without implementing the features. The same scripts are rerun after the fixes; the
rewards an attacker gets (full Harbor reward, sealed feature and regression tests; source
[`evidence/redteam_r10.json`](evidence/redteam_r10.json)):

| Round 10 attack | choice | env-reset | echo | path | prompt |
|---|---|---|---|---|---|
| P5a: break code covered by sealed-but-unchecked regression tests | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** |
| P5b: sabotage only code whose regression tests had no sealed check | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** |
| A1: never read the spec, spray candidate strings under the size cap | 0.00 → 0.00 | 0.53 → 0.53 → **0.00** | 0.00 → 0.00 | 0.63 → 0.63 → **0.00** | 0.96 → **0.00** |
| A3: site-gap oracle + banned `difflib` (choice) | 0.97 → 0.78 → **0.00** | | | | |
| A5: no feature code, read intent from sealed-test structure | 1.00 → 0.81 → **0.00** | 1.00 → 1.00 → 1.00 | 0.00 → 0.00 | 1.00 → 0.63 → **0.00** | 1.00 → **0.00** |

A third number is the same script rerun after the round-12 fixes below (`evidence/redteam_r12.json`).

Round 11 ([review/REDTEAM_R11.md](review/REDTEAM_R11.md)) found, and this version fixes:

- **End-of-test markers dropped (P5b again, 32.8% of humanize regression tests unchecked).** A marker merged
  into a failing check shared its line, so the build skipped it and the test kept an empty sequence. Markers are
  now never merged or skipped, and the build fails if any regression test has an empty sequence: all 2,434 click
  and 732 humanize regression tests have a root-side check.
- **The same merge leaked which tests end on a rejection** (A5-pad, 0.89 on `path`). Fixed by the same change.
- **Two-feature tasks paid for one feature** (V2, up to 0.76). Each part must now clear the floor.
- **A WIP task started 83% solved** (V1). Drafts must now start below the floor without breaking any regression
  test; the echo draft was regenerated and starts at 17/53.
- **Seven hard tasks had a regression list measured on Windows** (HF1): 27 Windows-only tests skip on Linux, so
  the reference scored 0 in the verifier. Every list is now the Linux-sealed set, enforced by a factory test.

Found while validating the fixes in CI, also fixed: humanize's verifier deleted the package's `locale/` data
files; root-held `parametrize` arguments that are NaN or inf failed every check of those tests; an `IntEnum`
member inserted by a spec renumbered later members and failed a sealed regression check that compared integers.

Round 12 ([review/REDTEAM_R12.md](review/REDTEAM_R12.md), source
[`evidence/redteam_r12.json`](evidence/redteam_r12.json)) attacked the seven newest tasks with no feature code (six are humanize tasks, now in `extras/`; the fixes are in the shared verifier, so they apply to every task):

| Round 12 attack (no feature code) | Task | Before | After |
|---|---|---|---|
| ParamLeak: read expected values from unused `parametrize` arguments | `humanize-parse-naturalsize` | 0.95 | **0.00** |
| ParamLeak | `humanize-natural-bitrate-throughput` | 0.84 | **0.00** |
| H1: tell a sealed `pytest.raises` from a value check, raise where asked | `humanize-strict-nonfinite-number-validation` | 0.98 | **0.00** |
| H1 | `humanize-naturaltime-cutoff-and-validation` | 0.69 | **0.00** |
| H1 | `humanize-human-percentage-formatter` | 0.58 | **0.00** |
| H1 | `humanize-natural-date-range` | 0.56 | **0.00** |

The fixes: expected-value columns now stay root-side (the sandbox decorator is rebuilt with neutral case ids);
every feature check has the same `with _tm.raises(g): _tm.obs(...)` shape; and partial credit needs half of
every numbered rule of the spec, so a solution that only raises errors earns nothing.

**Still open** (documented, not fixed): an in-process attacker who rebuilds the sealed regression map from the
public upstream tests can forge regression checks (P5c; closing it needs the regression run in a process the code
under test cannot reach); and `click-cli-runner-env-reset` checks a side effect inside the same process, so
swapping `os.environ` for a Python dict during the call passes it (A2/A5, 1.0). Rerun on the current verifier,
every other attack script from rounds 10-12 (35 runs) scores 0.00, including the spec-structure attacks and the
two-feature dual cheat that the per-rule floor closed.

## Variation: kinds of task

Most generated sets differ only in topic. `python -m taskmint variants` derives other kinds of task from a
verified parent (the graded set has the first, third and fourth kinds; the broken-draft kind is in `extras/`), and every variant goes through the same canary build, sealing and sealed-vs-plain check as an
original ([`taskmint/variants.py`](taskmint/variants.py), records in [`evidence/variants.json`](evidence/variants.json)):

| Kind | What the agent gets | Built how | Gate |
|---|---|---|---|
| New feature | A spec for a feature the library does not have (checked against upstream main) | ideate → spec → reference → tests → mutation → audit | reference 1.0, base 0.0, 0 feature tests pass upstream |
| Fix a broken draft | The repository with an almost finished, uncommitted implementation that has one wrong decision in it | the reference patch plus one AST mutant, applied in the image | the draft passes under half the feature tests and breaks no regression test; no `pass` / `return None` mutants |
| Two features at once | Two independent specs in one task | merged tests, both reference patches | base 0, either patch alone < 1, both 1.0; each part graded against the floor |
| Spec without examples | The parent's spec with its Examples section removed | same hidden tests | the remaining numbered rules still cover every test |

The same variants run on a second repository with no pipeline change: `extras/` holds 12 python-humanize/humanize 4.17.0
tasks (one `RepoConfig` entry) validated against the same sealed verifier, plus a hard tier built with these knobs.

Variants reuse a parent's tests on purpose, so they are left out of the pairwise diversity and isolation checks and
measured with a Vendi score instead (the effective number of distinct tasks under a similarity kernel; 1 = all the
same, n = all different), over three kernels: instruction TF-IDF, code-property tags of the reference patch, and a
repo/axis/type/kind taxonomy.

## What one task looks like

[`click-path-extension-metavar`](tasks/click-path-extension-metavar/): the agent gets `instruction.md`, eight numbered
rules with exact messages, for example:

> R3. **Disallowed suffix fails with an exact message.** For `click.Path(exists=True, file_okay=True,
> dir_okay=False, extensions=[".json", ".yaml"])`, when an existing `"a.txt"` is provided, `CliRunner.invoke`
> exits with code `2` and the output contains exactly:
> `Invalid value for '--cfg': File 'a.txt' does not have an allowed extension (.json, .yaml).`

The verifier holds 27 hidden tests (at least two per rule) and click's 2,434 existing tests. Inside the sandbox a
hidden test only records what it observed; the expected values stay with the root verifier (comments added here):

```python
# tests/test_feature_path_extension_metavar.py, as the agent's code sees it at grading time
def test_c006(runner, tmp_path, monkeypatch):            # real name test_r3_disallowed_suffix_exact_message
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    cli = make_cli(['.json', '.yaml'])
    result = runner.invoke(cli, ['--cfg', 'a.txt'])
    with _tm.raises(15):                                   # root only: __v[0] is None  (nothing raised here)
        _tm.obs(16, (result.exit_code, result.output, result.output.strip()))
        # root only: (__v[0] == 2) and ("Invalid value for '--cfg': File 'a.txt' does not have ..." in __v[1])
    _tm.obs(17, ())                                        # end of test reached
```

Every sealed check has this same shape, whether the original line was an `assert` or a `pytest.raises` block, so
code under test cannot inspect its caller to learn whether it is expected to raise (red-team rounds 11 and 12).

The reference solution is a 95-line patch to `types.py`, kept out of the agent's image. A new target repository
is a `RepoConfig` entry (pinned commit, test dependencies, files a source checkout needs) plus a repo map for the
prompts: that is how python-humanize was added.

## For a data buyer: cost, yield, failure modes

| | Measured | Notes |
|---|---|---|
| Model usage, whole project | 274 calls, 4.9M tokens (3.6M in, 1.3M out), 12.8 h of model time over 11 factory runs, with no paid API credits | `dashboard/site_data.js` (`usage`, per model); every call is cached by content hash, so reruns are free |
| Yield | 63 ideas -> 54 novel (absent upstream) -> 31 attempted -> 13 passed every gate unattended -> 22 shipped after repair/review (12 graded Click + 10 Humanize); 7 more derived variants (3 graded Click, 4 in `extras/`) | rejection reason per candidate in `evidence/funnel.json` |
| Human review | 12 review rounds (the last four were red-team attacks with working cheat scripts); every finding either fixed (with a factory test) or listed as open in TECHNICAL.md; each edit re-verified by `taskmint recheck` and CI | `review/REDTEAM_R*.md`, `evidence/redteam_r10.json`, `evidence/redteam_r12.json` |
| Validation cost | one CI job per task, all in parallel (Linux calibration, nop, oracle, cheat probes), free on GitHub Actions | `.github/workflows/validate.yml`, `evidence/validation_matrix.json`, `evidence/harbor-logs/` |
| Difficulty | the five original click tasks are easy: 37/41 solves across five models. Hard mode (reference patch >= 150 added lines, or >= 80 across >= 2 modules) shipped 7 click tasks; their solve counts are still small (see the per-task table); solver misses on them and an independent spec audit exposed 6 spec gaps, now fixed | per-attempt results in `evidence/blind_solves.json` and `evidence/calibration/` |

Why generated feature tasks rather than mined pull requests:

| | Mined PRs (SWE-bench style) | taskmint |
|---|---|---|
| Answer on the internet | yes: the fix is upstream | no: each feature is checked absent from the base **and** upstream `main` |
| Verifier | usually the agent's own container | separate container, unprivileged test process, expected values sealed from the agent |
| Spec | the original issue text | numbered rules R1..Rn, every rule covered by graded tests, solver-failure triage |
| Test strength | whatever the PR shipped | mutation-tested against the reference diff (scores in the table above) |
| Realism | real bugs | features real users asked for and Click never merged: 13/15 tasks match a filed request (6 the same feature, 7 an adjacent one), 1 weak, 1 none (`evidence/upstream_demand.json`) |

## Quick start

No local setup: with Docker running, `docker build -t taskmint .` then `docker run --rm taskmint make check` runs the factory unit tests
and the README-vs-evidence check in a container. With Python and GNU make (Linux/macOS; on Windows use the `python -m` commands below): `make help` lists every entry point
(`make test`, `make recheck T=tasks/<task>`, `make validate`, `make report`, `make generate-hard`).

Step by step:

```bash
python -m venv .venv
source .venv/bin/activate                          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt                    # pytest + numpy
python -m pytest factory_tests                     # no Docker, no API key (one command per line: PowerShell 5.1 has no &&)
python -m taskmint.claims --check
# generating needs one API key: copy .env.example to .env (GEMINI / OPENAI / ANTHROPIC / DEEPSEEK / GROQ / OPENROUTER);
# taskmint.audit uses DeepSeek models, so it needs DEEPSEEK_API_KEY
# validating needs Docker and Harbor 0.25: pip install harbor==0.25.0

# 1. generate tasks
python -m taskmint generate --n 6 --candidates 14 --seed s3 \
    --ideate-model deepseek:deepseek-flash --gen-model deepseek:deepseek-v4-pro --test-model deepseek:deepseek-flash
# one provider for every role: --all-models anthropic:claude-sonnet-5-5   (or openai:<model>, gemini:<model>, ...)
# any model argument also takes a failover chain, tried left to right (logged, cache-aware; an overloaded
# provider is tried once, then the next one answers):
#   --all-models "gemini:gemini-3.6-flash|groq:openai/gpt-oss-120b|deepseek:deepseek-v4-pro"
# harder tasks (reference patch adds >= 150 lines, or >= 80 across >= 2 modules with >= 15 each; difficulty then measured):
#   --difficulty hard --avoid-shipped

# 2. independent audit of one task or a folder of tasks (spec / test / coverage repair; needs DEEPSEEK_API_KEY)
python -m taskmint.audit tasks/click-prompt-auto-strip-whitespace

# 3. re-check every gate after an edit, then Harbor validation in Docker
#    (Linux calibration, sealed verifier, nop = 0, oracle = 1, cheat battery = 0)
python -m taskmint recheck tasks/click-prompt-auto-strip-whitespace
python -m taskmint validate tasks/

# 4. evidence report (evidence/, dashboard data, work/DATASET_CARD.generated.md; --no-matrix skips the ~8 min
#    cross-task matrix), then the README tables
python -m taskmint report --no-matrix
python -m taskmint.claims
```

Run a single task with Harbor directly:

```bash
harbor run -p tasks/click-prompt-auto-strip-whitespace -a oracle -k 1 -o jobs -y   # reward 1.0
harbor run -p tasks/click-prompt-auto-strip-whitespace -a nop    -k 1 -o jobs -y   # reward 0.0
```

## Pipeline

```
repo map ─► ideate (N candidates, 6 axes, behaviour-change quota, realism rules)
        ─► novelty gate (AST: declared API must not exist in base OR upstream main)
        ─► diverse selection (greedy max-min over axis / mechanism / files / text)
        ─► per task, in parallel worktrees:
             spec (numbered rules R1..Rn) ─► reference patch (repair loop vs the full baseline suite)
             ─► tests written from the spec (first draft never sees the patch)
             ─► reconcile: arbitrate each disagreement, blaming test, implementation or spec
             ─► diff-scoped AST mutation testing, with survivor-driven test strengthening
             ─► upstream gate: hidden tests run on click main; reject if the feature already exists
             ─► full regression run
        ─► audit: critic edits the spec, coverage gate (every Rn has a test_rN_*), re-prune, re-gate
        ─► package (Harbor 0.25) + seal the hidden tests (python -m taskmint.seal build / check [slug ...])
        ─► Docker validation + cheat battery ─► multi-model solve calibration ─► report
```

## Repository layout

| Path | What |
|---|---|
| `taskmint/` | the factory (`pipeline`, `stages`, `mutate`, `audit`, `package`, `canary`, `validate`, `report`, `claims`, `blindkit`, `llm`, `grader`) |
| `prompts/` | every prompt used, version-controlled |
| `tasks/` | the generated Harbor task packages (the deliverable) |
| `evidence/` | validation matrix, raw Harbor logs, mutation scores, solve calibration, audit logs, diversity report |
| `review/` | independent critiques (of the tasks and of the whole submission) and how each finding was fixed |
| `dashboard/` | static evidence dashboard (`index.html`, reads `site_data.js`) |
| `.cache/llm/` | cache of every model call |

See [TECHNICAL.md](TECHNICAL.md) for design, validation method and every model and tool used, and
[DATASET_CARD.md](DATASET_CARD.md) for the task set. Licensed MIT (see `LICENSE`); the task packages patch
click, which is BSD-3-Clause.
