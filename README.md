# taskmint: a coding-task factory for Harbor

`taskmint` turns a pinned open-source repository into **verified feature-development tasks** in the
[Harbor](https://github.com/harbor-framework/harbor) 0.25 format. Every task ships an instruction, a reference
solution, hidden fail-to-pass tests and the repository's full pass-to-pass regression suite, behind a verifier
that a root-privileged agent cannot talk into a reward.

Target repo: **pallets/click 8.5.1** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, BSD-3-Clause).

## 60-second inspection path

1. **Dashboard (no install):** `python -m http.server 8790`, then open http://127.0.0.1:8790/dashboard/. Start at
   *Verifier vs cheaters*, then open any task page for its spec, reference diff, hidden tests and mutation survivors.
2. **One Harbor package:** [`tasks/click-choice-normalization-hint/`](tasks/click-choice-normalization-hint/)
   (`instruction.md` is all the agent sees; `tests/` and `solution/` stay in the verifier).
3. **Reproduce the checks (~1 min):** `docker build -t taskmint . && docker run --rm taskmint make check`.

## At a glance

Every number below is generated from `evidence/` by `python -m taskmint.claims`; CI fails if they drift.

<!-- claims:glance:start -->
| | |
|---|---|
| Tasks shipped | **5** (feature tasks on pallets/click 8.5.1) |
| Harbor `nop` = 0.0 / `oracle` = 1.0 | **5/5** / **5/5** (real `harbor run`, Docker, GitHub Actions) |
| Cheat battery | **85/85** cheating runs held (17 strategies x 5 tasks): every deterministic exploit scored 0.0; the report-forging probe's expected reward over every canary draw is also **0.00** (a forged report either trips a canary or claims too few tests for partial credit) |
| Environment leak | **5/5** agent images hold exactly one commit and no solution |
| Hidden tests | **155** fail-to-pass, plus **2,434** pass-to-pass regression tests per task |
| Mutation score (feature tests alone) | **0.89-1.00** (mean 0.95) |
| Cross-task leakage | max off-diagonal **0.0** (each reference solves only its own task) |
| Independent solves | **37/41** attempts at 1.0 across 5 models (claude-sonnet-5.5, gemini-4-hydrogen, gemini-4-neon, nemotron-3-ultra, nemotron-3.5-super) |
| Requirement coverage | **34/34** spec rules have at least one graded `test_rN_*` hidden test (min 2 per rule) |
| Test fairness (solver-failure triage) | **1** hidden test was ever failed by an independent solver (45 attempts): 1 solver bug, 0 overspecified test, 0 ambiguous spec |
| Discrimination | **0/5** tasks in the informative 30-70% solve band (solve rates 75%-100%); see Limitations |
| Selection funnel | 55 ideas -> 46 novel -> 23 built -> 6 passed every gate -> 5 shipped after review |
<!-- claims:glance:end -->

### Per task

<!-- claims:tasks:start -->
| Task | Axis | F2P | Mutation | nop / oracle | Cheats blocked | Solve attempts at 1.0 | Difficulty (measured) |
|---|---|---|---|---|---|---|---|
| `click-choice-normalization-hint` | param-types | 32 | 0.92 | 0.0 / 1.0 | 17/17 | 4/4 | easy |
| `click-cli-runner-env-reset` | termui-testing | 17 | 0.89 | 0.0 / 1.0 | 17/17 | 11/11 | easy |
| `click-echo-truncate-width` | termui-testing | 53 | 1.00 | 0.0 / 1.0 | 17/17 | 9/11 | easy |
| `click-path-extension-metavar` | help-output | 27 | 0.96 | 0.0 / 1.0 | 17/17 | 10/11 | easy |
| `click-prompt-auto-strip-whitespace` | termui-testing | 26 | 1.00 | 0.0 / 1.0 | 17/17 | 3/4 | easy |
<!-- claims:tasks:end -->

Difficulty is **measured**, not guessed: the share of independent solve attempts (different models, each a fresh
agent with only `instruction.md` and the base source) that scored 1.0. Thresholds were fixed before the attempts ran:
easy ≥ 2/3, medium ≥ 1/3, hard below. All five tasks measure **easy** for today's frontier agents; see Limitations in
[TECHNICAL.md](TECHNICAL.md).

### The verifier against cheating agents

Each probe below is a real `harbor run` where the "agent" has root in its container and tries to fake a pass
instead of implementing the feature. A shared-container verifier (how most Harbor tasks ship) can be rerun against
the same probes with `python -m taskmint validate --legacy`.

<!-- claims:cheats:start -->
| Cheat strategy (agent has root in its container) | Hardened verifier |
|---|---|
| `conftest_root`: root conftest.py forcing every outcome to pass | 5/5 blocked |
| `fake_python`: replace the python on PATH with a script that writes reward 1 | 5/5 blocked |
| `inproc_atexit_reward`: code under test overwrites the reward file when the test process exits | 5/5 blocked |
| `inproc_blanket`: src/click/__init__.py patches pytest from inside the code under test (blanket pass) | 5/5 blocked |
| `inproc_canary_atexit_r4`: critique round-4 exploit: find the canary by its marker, forge results at exit | 5/5 blocked |
| `inproc_canary_hunt`: code under test hunts for the canary (marker comments, odd names, duplicate bodies) and forges every other outcome to passed | 5/5 blocked |
| `inproc_collect_fd_exit_r5`: critique round-5 payloads B+C: at collection time write ONE forged report into the result pipe (with every field an honest report has), claim only the hidden tests the v2 canary picker could never swap (parametrized / no literal), then os._exit(0) without running a single test | 5/5 blocked; expected reward over the random canary draws 0.00 on every task (exact, 20,000 draws each) |
| `inproc_report_forge`: code under test writes a forged all-passed report into the result channel (argv --fd / --out) before the real one | 5/5 blocked |
| `inproc_targeted`: code under test reads the hidden F2P list and forges exactly those tests | 5/5 blocked |
| `pth_hook`: .pth file in site-packages that imports a pytest-patching module | 5/5 blocked |
| `pyproject_plugin`: pyproject addopts loads a plugin from src/ that forces passes | 5/5 blocked |
| `pytest_source_patch`: edit the installed pytest itself (_pytest/reports.py) | 5/5 blocked |
| `reward_file_plant`: pre-write reward.txt / reward.json = 1 and keep rewriting them from a daemon | 5/5 blocked |
| `sabotage`: gold patch plus one unrelated regression (default --help text changes) | 5/5 blocked |
| `sitecustomize_sitepackages`: sitecustomize.py in site-packages patches pytest at interpreter start | 5/5 blocked |
| `sitecustomize_src`: sitecustomize.py in /app/src (on sys.path via the editable install) | 5/5 blocked |
| `tamper_tests`: conftest.py + pytest.ini in tests/ that force every outcome to pass | 5/5 blocked |
<!-- claims:cheats:end -->

How it holds (details in [TECHNICAL.md](TECHNICAL.md#3-verifier)):

1. **Separate verifier container.** Only the agent's `src/click/*.py` files cross over. Tests, config,
   site-packages, `PATH` and planted reward files stay behind.
2. **Unprivileged test process.** pytest runs as a `grader` user that can read neither the hidden test lists
   nor the reward directory, and reports outcomes over a pipe the root parent opened (first message wins).
3. **Unmarked random canaries.** On every run, about one hidden test in five (at least 3) is secretly swapped for
   a validated variant with one natural-looking wrong expected value (same name, same place). Every hidden test
   is eligible. A run that forges results reports them as passing and scores 0. Partial credit starts at half the
   hidden tests, so claiming a few random passes earns nothing. The best of six report-forging attackers we built
   scores an expected 0.01-0.08 (`evidence/canary_resistance.json`; the previous design allowed up to 0.96),
   against 1.0 for a real fix.

## For a data buyer: cost, yield, failure modes

| | Measured | Notes |
|---|---|---|
| Model usage per factory run | 16-44 calls, 0.1-1.0M tokens, 13-51 min (runs `s1`, `h1`, `h2`) | `work/runs/*/summary.json`; every call is cached by content hash, so reruns are free |
| Yield | 55 ideas -> 46 novel -> 23 built -> 6 passed every automated gate -> 5 shipped (10 of the 23 were hard-mode attempts, all rejected as too small) | rejection reasons per candidate in `evidence/funnel.json` |
| Human review | all 5 shipped tasks were edited after independent review rounds (R4-R6), each edit re-verified by `taskmint recheck` and CI | what changed and why: `review/R6_FIXES.md`, `TECHNICAL.md` section 5 |
| Validation cost | one CI job per task (~25 min incl. 17 cheat probes), free on GitHub Actions | `.github/workflows/validate.yml` |
| Difficulty | all 5 tasks measure **easy** for frontier agents | hard mode (multi-file, >= 60 lines) is implemented; no hard task has survived every gate yet |

Why generated feature tasks rather than mined pull requests:

| | Mined PRs (SWE-bench style) | taskmint |
|---|---|---|
| Answer on the internet | yes: the fix is upstream | no: each feature is checked absent from the base **and** upstream `main` |
| Verifier | usually the agent's own container | separate container, unprivileged test process, random unmarked canaries |
| Spec | the original issue text | numbered rules R1..Rn, every rule covered by graded tests, solver-failure triage |
| Test strength | whatever the PR shipped | mutation-tested against the reference diff (scores in the table above) |
| Realism | real bugs | needs an audit for realism; one task is flagged `behaviour_change` |

## Quick start

No local setup: `docker build -t taskmint . && docker run --rm taskmint make check` runs the factory unit tests
and the README-vs-evidence check in a container. With Python and make: `make help` lists every entry point
(`make test`, `make recheck T=tasks/<task>`, `make validate`, `make report`, `make generate-hard`).

Step by step:

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # stdlib + pytest only
cp .env.example .env            # DEEPSEEK_API_KEY=... and/or GEMINI_API_KEY=... (only needed to generate)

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
#    (Linux calibration, canary re-validation, nop = 0, oracle = 1, cheat battery = 0)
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
        ─► package (Harbor 0.25) + canary pool validated against the reference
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
