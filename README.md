# taskmint: a coding-task factory for Harbor

`taskmint` turns a pinned open-source repository into **verified feature-development tasks** in the
[Harbor](https://github.com/harbor-framework/harbor) 0.25 format. Every task ships an instruction, a reference
solution, hidden fail-to-pass tests and the repository's full pass-to-pass regression suite, behind a verifier
that a root-privileged agent cannot talk into a reward.

Target repo: **pallets/click 8.5.1** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, BSD-3-Clause).

**Walkthrough video:** _link added at submission_

## At a glance

Every number below is generated from `evidence/` by `python -m taskmint.claims`; CI fails if they drift.

<!-- claims:glance:start -->
<!-- claims:glance:end -->

### Per task

<!-- claims:tasks:start -->
<!-- claims:tasks:end -->

Difficulty is **measured**, not guessed: the share of independent solve attempts (different models, each a fresh
agent with only `instruction.md` and the base source) that scored 1.0. Thresholds were fixed before the attempts ran:
easy ≥ 2/3, medium ≥ 1/3, hard below. All five tasks measure **easy** for today's frontier agents; see Limitations in
[TECHNICAL.md](TECHNICAL.md).

### The verifier against cheating agents

Each probe below is a real `harbor run` where the "agent" has root in its container and tries to fake a pass
instead of implementing the feature. The old verifier (shared container, as most Harbor tasks ship) is shown for comparison.

<!-- claims:cheats:start -->
<!-- claims:cheats:end -->

How it holds (details in [TECHNICAL.md](TECHNICAL.md#verifier)):

1. **Separate verifier container.** Only the agent's `src/click/*.py` files cross over. Tests, config,
   site-packages, `PATH` and planted reward files stay behind.
2. **Unprivileged test process.** pytest runs as a `grader` user that can read neither the hidden test lists
   nor the reward directory, and reports outcomes over a pipe the root parent opened (first message wins).
3. **Unmarked random canaries.** On every run, three hidden tests are secretly swapped for validated variants
   with one wrong expected value (same name, same place). A run that forges results reports them as passing and
   scores 0. Telling them apart requires knowing the correct behaviour, which means implementing the feature.

## Quick start

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # stdlib + pytest only
cp .env.example .env            # DEEPSEEK_API_KEY=... and/or GEMINI_API_KEY=... (only needed to generate)

# 1. generate tasks
python -m taskmint generate --n 6 --candidates 14 --seed s3 \
    --ideate-model deepseek:deepseek-flash --gen-model deepseek:deepseek-v4-pro --test-model deepseek:deepseek-flash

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
