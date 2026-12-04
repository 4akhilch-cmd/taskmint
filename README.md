# taskmint: a coding-task factory for Harbor

`taskmint` turns a pinned open-source repository into **verified feature-development tasks** in the
[Harbor](https://github.com/harbor-framework/harbor) 0.25 format. Every task ships an instruction, a reference
solution, hidden fail-to-pass tests and a full pass-to-pass regression suite.

Target repo: **pallets/click 8.5.1** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, BSD-3-Clause).

> Each shipped task has been shown to: fail on the base commit, pass with the reference patch, keep all
> 2,410 existing click tests green (Linux, as graded), not exist on click's upstream `main`, kill most mutants of
> its own reference patch, and score 0 under Harbor's nop agent and under tamper and sabotage probes. Independent
> blind solves (a different model, `instruction.md` only) are reported per task in `DATASET_CARD.md`.

**Walkthrough video:** _link added at submission_

## Quick start

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # stdlib + pytest only
cp .env.example .env            # DEEPSEEK_API_KEY=... and/or GEMINI_API_KEY=...

# 1. generate tasks (TASKMINT_REPLAY=1 replays the LLM cache: free and deterministic;
#    it reproduces the packages as generated, before the review edits recorded in review/)
python -m taskmint generate --n 6 --candidates 14 --seed s3 \
    --ideate-model deepseek:deepseek-flash --gen-model deepseek:deepseek-v4-pro --test-model deepseek:deepseek-flash

# 2. independent audit (spec / test / coverage repair, see TECHNICAL.md)
python -m taskmint.audit tasks/<task>

# 3. Harbor validation in Docker: nop = 0, oracle = 1, tamper = 0, sabotage = 0
python -m taskmint validate tasks/

# 4. evidence report, diversity + cross-task matrix, dataset card
python -m taskmint report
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
             spec (numbered rules R1..Rn) ─► reference patch (repair loop vs 2,410-test Linux baseline)
             ─► BLIND tests from the spec only (never sees the patch)
             ─► reconcile: arbitrate each disagreement, blaming test, implementation or spec
             ─► diff-scoped AST mutation testing, with survivor-driven test strengthening
             ─► upstream gate: hidden tests run on click main; reject if the feature already exists
             ─► full regression run
        ─► audit: LLM critic edits the spec, coverage gate (every Rn has a test_rN_*), re-prune, re-gate
        ─► package (Harbor 0.25) ─► Docker validation + probes ─► blind solve ─► report
```

## Repository layout

| Path | What |
|---|---|
| `taskmint/` | the factory (`pipeline`, `stages`, `mutate`, `audit`, `package`, `validate`, `report`, `blindkit`, `llm`, `grader`) |
| `prompts/` | every prompt used, version-controlled |
| `tasks/` | the generated Harbor task packages (the deliverable) |
| `evidence/` | audit logs, mutation scores, Harbor validation matrix, blind-solve results, diversity report |
| `review/` | independent human-style critique of the tasks, and how each finding was fixed in the generator |
| `dashboard/` | static evidence dashboard (`index.html`, reads `site_data.js`) |
| `.cache/llm/` | replay cache of every model call (makes the run reproducible offline) |

See [TECHNICAL.md](TECHNICAL.md) for design, validation method and every model and tool used, and
[DATASET_CARD.md](DATASET_CARD.md) for the task set.
