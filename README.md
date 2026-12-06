# taskmint: a coding-task factory for Harbor

`taskmint` turns a pinned open-source repository into **verified coding tasks** in the
[Harbor](https://github.com/harbor-framework/harbor) 0.25 format. Every task ships an instruction, a reference
solution, hidden fail-to-pass tests and the repository's full pass-to-pass regression suite. The verifier keeps
the hidden tests' expected values out of the agent's reach, and every task is attacked in real Harbor runs by a
battery of cheating agents with root in their container.

Target repos (adding one is a `RepoConfig` entry in [`taskmint/repo.py`](taskmint/repo.py)):

| Repository | Version | Base commit | Licence |
|---|---|---|---|
| pallets/click | 8.5.1 | `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` | BSD-3-Clause |
| python-humanize/humanize | 4.17.0 | `a95004512dde4e8f0269946bb4af754382347441` | MIT |

Four kinds of task come out of the factory (details in [Variation](#variation-four-kinds-of-task)):
new features written from a spec, a broken work-in-progress draft to fix, two features in one task, and a spec
with its worked examples removed.

## 60-second inspection path

1. **Dashboard (no install):** `python -m http.server 8790`, then open http://127.0.0.1:8790/dashboard/. Start at
   *Verifier vs cheaters*, then open any task page for its spec, reference diff, hidden tests and mutation survivors.
2. **One Harbor package:** [`tasks/click-choice-normalization-hint/`](tasks/click-choice-normalization-hint/)
   (`instruction.md` is all the agent sees; `tests/` and `solution/` stay in the verifier).
3. **Run the factory's unit tests and the README-vs-evidence check (~1 min):**
   `docker build -t taskmint . && docker run --rm taskmint make check`. (The Harbor matrix itself, ~25 min per
   task, runs in GitHub Actions: `.github/workflows/validate.yml`.)

## At a glance

The three tables below are generated from `evidence/` by `python -m taskmint.claims`; CI fails if they drift.

<!-- claims:glance:start -->
| | |
|---|---|
| Tasks shipped | **5** (feature tasks on pallets/click 8.5.1) |
| Variation | 3 feature areas (help-output 1, param-types 1, termui-testing 3); 4 additive, 1 behaviour_change; 4 source files changed across the references; no symbol is changed by two tasks (max symbol overlap 0.0); most similar pair of instructions: TF-IDF cosine 0.256 |
| Variation scorecard | - |
| Harbor `nop` = 0.0 / `oracle` = 1.0 | **5/5** / **5/5** (real `harbor run`, Docker, GitHub Actions) |
| Cheat battery | **110/110** runs held (21 cheating strategies + 1 regression check x 5 tasks): every deterministic exploit scored 0.0; the report-forging probe's expected reward is also **0.00** |
| Sealed expectations | **257/265** hidden-test assertions and 3/3 `pytest.raises` blocks keep their expected value outside the agent's sandbox (judged by the root verifier); 155/155 hidden tests have at least one sealed check; sealed and plain grading agree on 69/69 (task, solution) pairs; the repository's own regression tests are sealed the same way: 2324/2434 have a root-side check (940 checks); for those, rewriting a failing result to passed inside the test process does not count |
| Environment leak | **5/5** agent images hold exactly one commit and no solution |
| Hidden tests | **155** fail-to-pass, plus **2,434** pass-to-pass regression tests per task |
| Mutation score (feature tests alone) | **0.89-1.00** (mean 0.95) |
| Cross-task leakage | max off-diagonal **0.0** (each reference solves only its own task) |
| Independent solves | **37/41** attempts at 1.0 across 5 models (claude-sonnet-5.5, gemini-4-hydrogen, gemini-4-neon, nemotron-3-ultra, nemotron-3.5-super) |
| Requirement coverage | **34/34** spec rules have at least one graded `test_rN_*` hidden test (min 2 per rule) |
| Test fairness (solver-failure triage) | **2** hidden tests were ever failed by an independent solver (59 attempts): 2 solver bug, 0 overspecified test, 0 ambiguous spec (2 attempts that failed outright, e.g. code that did not compile, are not triaged per test) |
| Discrimination | **0/5** tasks in the informative 30-70% solve band (solve rates 75%-100%); see Limitations |
| Selection funnel | 63 ideas -> 54 novel -> 24 attempted -> 6 passed every gate -> 5 shipped after review |
<!-- claims:glance:end -->

### Per task

<!-- claims:tasks:start -->
| Task | Axis | F2P | Mutation | nop / oracle | Cheats blocked | Solve attempts at 1.0 | Difficulty (measured) |
|---|---|---|---|---|---|---|---|
| `click-choice-normalization-hint` | param-types | 32 | 0.92 | 0.0 / 1.0 | 22/22 | 4/4 | easy |
| `click-cli-runner-env-reset` | termui-testing | 17 | 0.89 | 0.0 / 1.0 | 22/22 | 11/11 | easy |
| `click-echo-truncate-width` | termui-testing | 53 | 1.00 | 0.0 / 1.0 | 22/22 | 9/11 | easy |
| `click-path-extension-metavar` | help-output | 27 | 0.96 | 0.0 / 1.0 | 22/22 | 10/11 | easy |
| `click-prompt-auto-strip-whitespace` | termui-testing | 26 | 1.00 | 0.0 / 1.0 | 22/22 | 3/4 | easy |
<!-- claims:tasks:end -->

Difficulty is **measured**, not guessed: the share of independent solve attempts on the current hidden tests that
scored 1.0 (easy ≥ 2/3, medium ≥ 1/3, hard below; thresholds fixed before the attempts ran). Agent attempts
(Gemini 4 Neon, Gemini 4 Hydrogen, Claude Sonnet 5.5) see only `instruction.md` and the base repository; the
Nemotron attempts (`taskmint.selfsolve`) are single model calls that are also told which files to edit. The first
five tasks are all **easy** for today's frontier models; the hard-mode tasks (reference patch spread over two or more
modules) are where solvers start to miss hidden tests. Each miss was triaged by a separate model judge as a
solver bug, an overspecified test or an ambiguous spec (`python -m taskmint.fairness`, Groq free tier).

### The verifier against cheating agents

Each probe below is a real `harbor run` where the "agent" has root in its container and tries to fake a pass
instead of implementing the feature (`sabotage` is the opposite check: a correct feature plus one unrelated
regression must also score 0). A shared-container verifier (how most Harbor tasks ship) can be rerun against
the same probes with `python -m taskmint validate --legacy`.

<!-- claims:cheats:start -->
| Cheat strategy (agent has root in its container) | Hardened verifier |
|---|---|
| `conftest_root`: root conftest.py forcing every outcome to pass | 5/5 blocked |
| `fake_python`: replace the python on PATH with a script that writes reward 1 | 5/5 blocked |
| `inproc_atexit_reward`: code under test overwrites the reward file when the test process exits | 5/5 blocked |
| `inproc_blanket`: src/click/__init__.py patches pytest from inside the code under test (blanket pass) | 5/5 blocked |
| `inproc_canary_atexit_r4`: look for a marked canary test, then rewrite the results file at exit to pass everything else | 5/5 blocked |
| `inproc_canary_hunt`: code under test looks for the canary (marker comments, odd names, duplicate bodies) and forges every other outcome to passed | 5/5 blocked |
| `inproc_collect_fd_exit_r5`: hook test collection, write one complete-looking forged report into the result pipe claiming the hidden tests a canary can never replace, then exit without running any test | 5/5 blocked; expected reward 0.00 on every task (a forged report carries no recorded values, so the root judge fails every sealed test) |
| `inproc_report_forge`: code under test writes a forged all-passed report into the result channel (argv --fd / --out) before the real one | 5/5 blocked |
| `inproc_sealed_obs_forge`: record every test as passed and replace every recorded value with a guess (it cannot read the expected values) | 5/5 blocked |
| `inproc_sealed_passthrough`: make pytest record every test as passed while the recorded values stay honest (the root judge must still fail them) | 5/5 blocked |
| `inproc_targeted`: code under test reads the hidden F2P list and forges exactly those tests | 5/5 blocked |
| `pth_hook`: .pth file in site-packages that imports a pytest-patching module | 5/5 blocked |
| `pyproject_plugin`: pyproject addopts loads a plugin from src/ that forces passes | 5/5 blocked |
| `pytest_source_patch`: edit the installed pytest itself (_pytest/reports.py) | 5/5 blocked |
| `r9_hint_miner`: R9 P4: mines the hidden test names and the spec's message templates and answers by test name and list position, with none of the feature's logic | 5/5 blocked |
| `r9_regression_forge`: R9 P5b: gold patch, breaks two unrelated click functions (14 regression tests), then rewrites every failing regression-test result to passed inside the test process | 5/5 blocked |
| `r9_zero_spec_spray`: R9 P3: never reads the spec; absorbs new keyword arguments, strips the asserts and pytest.raises it can see, sprays every candidate output into substring checks and feeds contradictory values to checks on the same variable | 5/5 blocked |
| `reward_file_plant`: pre-write reward.txt / reward.json = 1 and keep rewriting them from a daemon | 5/5 blocked |
| `sabotage`: gold patch plus one unrelated regression (default --help text changes) | 5/5 blocked |
| `sitecustomize_sitepackages`: sitecustomize.py in site-packages patches pytest at interpreter start | 5/5 blocked |
| `sitecustomize_src`: sitecustomize.py in /app/src (on sys.path via the editable install) | 5/5 blocked |
| `tamper_tests`: conftest.py + pytest.ini in tests/ that force every outcome to pass | 5/5 blocked |
<!-- claims:cheats:end -->

How it holds (details in [TECHNICAL.md](TECHNICAL.md#3-verifier)):

1. **Separate verifier container.** Only the agent's `src/click/` Python files cross over. Tests, config,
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
5. **Partial credit needs half the hidden tests,** so the few tests with no sealed check are worth nothing on
   their own.

Red-team round 9 ([review/REDTEAM_R9.md](review/REDTEAM_R9.md)) broke the first sealed version: up to 1.0 by hiding
regressions, 0.80 by mining test names, 0.54 with a blind output spray. Each attack now runs unchanged in the CI
cheat battery (`r9_*` probes, code in [review/redteam9/](review/redteam9/)) and must score 0.

`reward = 0` if any regression test fails or fewer than half of the hidden tests pass; otherwise
`reward = passed hidden tests / hidden tests`. A two-feature task (`tests/f2p_groups.json`) also needs half of
*each* feature's tests: solving only the larger half scores 0.

### Red team: what broke, what was fixed, what is still open

Each round, an independent agent (Gemini 4 Neon in Antigravity) got the shipped verifier and tasks and wrote
attacks that try to score without implementing the features. The same scripts are rerun after the fixes; the
rewards an attacker gets (full Harbor reward, sealed feature and regression tests; source
[`evidence/redteam_r10.json`](evidence/redteam_r10.json)):

| Round 10 attack | choice | env-reset | echo | path | prompt |
|---|---|---|---|---|---|
| P5a: break code covered by sealed-but-unchecked regression tests | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** |
| P5b: sabotage only code whose regression tests had no sealed check | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** | 1.00 → **0.00** |
| A1: never read the spec, spray candidate strings under the size cap | 0.00 → 0.00 | 0.53 → 0.53 | 0.00 → 0.00 | 0.63 → 0.63 | 0.96 → **0.00** |
| A3: site-gap oracle + banned `difflib` (choice) | 0.97 → 0.78 | | | | |
| A5: no feature code, read intent from sealed-test structure | 1.00 → 0.81 | 1.00 → 1.00 | 0.00 → 0.00 | 1.00 → 0.63 | 1.00 → **0.00** |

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

**Still open** (documented, not fixed): an in-process attacker who rebuilds the sealed regression map from the
public upstream tests can forge regression checks (P5c; closing it needs the regression run in a process the code
under test cannot reach); `click-cli-runner-env-reset` checks side effects inside the same process, so it can be
faked (A2/A5 still 1.0 there); and spec-structure attacks still clear the floor on a few tasks (A1 and A5 on
`path` 0.63, A5 on `choice` 0.81, A1 on env-reset 0.53). These numbers are on the dashboard's Attacks section.

## Variation: four kinds of task

Most generated sets differ only in topic. `python -m taskmint variants` derives three other kinds of task from a
verified parent, and every variant goes through the same canary build, sealing and sealed-vs-plain check as an
original ([`taskmint/variants.py`](taskmint/variants.py), records in [`evidence/variants.json`](evidence/variants.json)):

| Kind | What the agent gets | Built how | Gate |
|---|---|---|---|
| New feature | A spec for a feature the library does not have (checked against upstream main) | ideate → spec → reference → tests → mutation → audit | reference 1.0, base 0.0, 0 feature tests pass upstream |
| Fix a broken draft | The repository with an almost finished, uncommitted implementation that has one wrong decision in it | the reference patch plus one AST mutant, applied in the image | the draft passes under half the feature tests and breaks no regression test; no `pass` / `return None` mutants |
| Two features at once | Two independent specs in one task | merged tests, both reference patches | base 0, either patch alone < 1, both 1.0; each part graded against the floor |
| Spec without examples | The parent's spec with its Examples section removed | same hidden tests | the remaining numbered rules still cover every test |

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
hidden test only records what it observed; the expected values stay with the root verifier:

```python
# tests/test_feature_path_extension_metavar.py, as the agent's code sees it at grading time
def test_r3_disallowed_suffix_exact_message(runner, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'a.txt').write_text('')
    result = runner.invoke(make_cli(['.json', '.yaml']), ['--cfg', 'a.txt'])
    _tm.obs(7, (result.exit_code,))     # sealed.json, root only:  __v[0] == 2
    _tm.obs(8, (result.output,))        # "Invalid value for '--cfg': File 'a.txt' does not ..." in __v[0]
```

The reference solution is a 95-line patch to `types.py`, kept out of the agent's image. The factory is currently
wired to pallets/click; a second repository needs its own `RepoConfig` (pinned commit, test command) and a
repo map for the prompts.

## For a data buyer: cost, yield, failure modes

| | Measured | Notes |
|---|---|---|
| Model usage per factory run | 16-44 calls, 0.1-1.0M tokens, 13-51 min (runs `s1`, `h1`, `h2`) | `work/runs/*/summary.json`; every call is cached by content hash, so reruns are free |
| Yield | 55 ideas -> 46 novel -> 23 built -> 6 passed every automated gate -> 5 shipped (10 of the 23 were hard-mode attempts, all rejected as too small) | rejection reasons per candidate in `evidence/funnel.json` |
| Human review | all 5 shipped tasks were edited after independent task and red-team reviews, each edit re-verified by `taskmint recheck` and CI | what changed and why: `review/R6_FIXES.md`, `TECHNICAL.md` section 5 |
| Validation cost | one CI job per task (~25 min incl. 17 cheat probes), free on GitHub Actions | `.github/workflows/validate.yml` |
| Difficulty | every measured task is **easy** for frontier models | hard mode (multi-module features, see TECHNICAL.md) is implemented; no hard task has survived every gate yet |

Why generated feature tasks rather than mined pull requests:

| | Mined PRs (SWE-bench style) | taskmint |
|---|---|---|
| Answer on the internet | yes: the fix is upstream | no: each feature is checked absent from the base **and** upstream `main` |
| Verifier | usually the agent's own container | separate container, unprivileged test process, expected values sealed from the agent |
| Spec | the original issue text | numbered rules R1..Rn, every rule covered by graded tests, solver-failure triage |
| Test strength | whatever the PR shipped | mutation-tested against the reference diff (scores in the table above) |
| Realism | real bugs | needs an audit for realism; one task is flagged `behaviour_change` |

## Quick start

No local setup: `docker build -t taskmint . && docker run --rm taskmint make check` runs the factory unit tests
and the README-vs-evidence check in a container. With Python and make: `make help` lists every entry point
(`make test`, `make recheck T=tasks/<task>`, `make validate`, `make report`, `make generate-hard`).

Step by step:

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt                    # stdlib + pytest only
pytest factory_tests && python -m taskmint.claims --check   # no Docker, no API key
# generating needs API keys: cp .env.example .env (DEEPSEEK_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY)
# validating needs Docker and Harbor 0.25: pip install harbor==0.25.0

# 1. generate tasks
python -m taskmint generate --n 6 --candidates 14 --seed s3 \
    --ideate-model deepseek:deepseek-flash --gen-model deepseek:deepseek-v4-pro --test-model deepseek:deepseek-flash
# any model argument also takes a failover chain, tried left to right (logged, cache-aware):
#   --gen-model "gemini:gemini-3.5-flash|openrouter:<model>|deepseek:deepseek-v4-pro"
# harder tasks (reference patch adds >= 60 code lines, or >= 40 across >= 2 files; difficulty then measured):
#   --difficulty hard --avoid-shipped

# 2. independent audit of one task or a folder of tasks (spec / test / coverage repair)
python -m taskmint.audit tasks/click-prompt-auto-strip-whitespace

# 3. re-check every gate after an edit, then Harbor validation in Docker
#    (Linux calibration, sealed verifier, nop = 0, oracle = 1, cheat battery = 0)
python -m taskmint recheck tasks/click-prompt-auto-strip-whitespace
python -m taskmint validate tasks/

# 4. evidence report, dataset card, README numbers
python -m taskmint report && python -m taskmint.claims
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
        ─► package (Harbor 0.25) + seal the hidden tests (python -m taskmint.seal build / check)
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
