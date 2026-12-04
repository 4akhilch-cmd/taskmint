# taskmint: technical document

## 1. Problem

Track 1 asks for a system that turns a real repository into feature-development tasks agents can be evaluated on.
Each task needs a reliable fail-to-pass (F2P) signal, a regression (P2P) signal, a reference solution and Harbor
packaging. Generating such tasks is easy to fake. The failure modes we designed against are:

| Failure mode | Defence in taskmint |
|---|---|
| Feature already exists (in this release or upstream) | AST **novelty gate** on declared API changes vs base *and* upstream `main`. Behavioural **upstream gate** runs the hidden tests on upstream `main` and rejects if ≥ 50 % pass. |
| Tests that only accept the reference's design | Tests are written **blind** from the spec, never from the patch. Disagreements are **arbitrated** (blame test / impl / spec). An **audit** pass removes hidden assumptions. A **blind solver** must reach reward 1.0 from `instruction.md` alone. |
| Weak tests (pass for wrong implementations) | **Diff-scoped AST mutation testing** of the reference patch (9 operators). Surviving mutants are fed back with their source lines to strengthen tests. |
| Requirements with no test | **Coverage gate**: every rule `Rn` needs at least one F2P test named `test_rN_*`, and the test writer is re-asked until it has one. `fail_to_pass.json` is set to exactly the collected passing tests. |
| Regressions hidden by the patch | The full click suite (2,410 tests on Linux, as graded) must stay green. All of it is P2P. **Any P2P failure → reward 0.** |
| Agents gaming the verifier | `test.sh` restores `tests/` and `pyproject.toml` to the base commit, deletes added conftest/ini files, writes a fail-safe `0` first. **Tamper** and **sabotage** probes prove this. |
| Unrealistic busywork | The ideation prompt has realism rules: opt-in or clear-improvement behaviour changes only, nothing achievable with a one-liner, and an avoid-list of common ideas. The audit critic re-checks realism. |

## 2. Architecture

`taskmint/` (about 2.3 k lines, standard library plus pytest only):

- `repo.py`: pinned clone, thread-safe git worktrees per task, patch apply in binary mode (Windows-safe), test
  outcome collection in a subprocess, repo map (AST outline) used to ground ideation.
- `stages.py`: ideate → novelty gate → diverse selection → spec → implement (search/replace edits, fuzzy
  matching, repair loop against the baseline) → blind tests → reconcile → mutation → upstream gate.
- `mutate.py`: AST mutator limited to lines changed by the reference patch. Operators: comparison, boolean
  operator, binary operator, constant, negation, `return None`, drop `raise`, drop `not`, drop statement.
- `audit.py`: an independent critic model rewrites the spec where it is ambiguous, adds and drops tests, re-runs
  coverage, regression and upstream gates, and re-packages.
- `package.py`: Harbor 0.25 package (`task.toml` schema 1.4, `[metadata] base_commit`, Dockerfile fetching the
  exact base commit with `--depth 1`, so no future history leaks into the image).
- `grader.py`: pytest plugin collecting per-test outcomes. Reward = 0 if any P2P test fails, otherwise the fraction
  of F2P tests passing. Ships inside each task as `tests/grade.py`.
- `validate.py`: Linux re-calibration of F2P/P2P inside the task image, Harbor `nop` / `oracle` runs, tamper
  and sabotage probes, `evidence/validation_matrix.json`.
- `report.py`: diversity (TF-IDF text distance, file and symbol Jaccard), cross-task matrix (each task's tests
  against every other task's reference patch, to show the tasks are independent), dataset card.
- `blindkit.py`: builds a solver kit (base source + `TASK.md` = `instruction.md`) and grades the solver's diff.
- `llm.py`: provider-agnostic client (Gemini REST, OpenAI-compatible/DeepSeek, SSE streaming). Every call is
  stored in a content-addressed **replay cache** (`.cache/llm`), so `TASKMINT_REPLAY=1` reproduces a run offline
  with zero API cost.

## 3. Validation evidence

| Check | Where |
|---|---|
| Base fails / reference passes / 0 regressions | `work/runs/<seed>/*.json`, `task.toml` counts |
| Mutation score per task | `task.toml: mutation_score`, `evidence/` |
| Upstream novelty (tests vs click `main` 08b803cf) | `evidence/audit/*.json: upstream` |
| Audit rounds, spec edits, coverage per rule | `evidence/audit/*.json` |
| Harbor nop = 0, oracle = 1, tamper = 0, sabotage = 0 | `evidence/validation_matrix.json` |
| Blind solve by an independent model (reward from the real grader) | `evidence/blind_solves.json` |
| Independent critique, and generator fixes made in response | `review/` |
| Diversity + cross-task matrix | `evidence/report.json` |

## 4. Review → repair loop

Every task also goes to an independent reviewer: a different model, in a separate agent, that has only the
task folder and `review/BRIEF.md`. The reviewer gives one verdict per task, **ACCEPT / FIX / REJECT**,
and must back it with concrete evidence: quoted test lines, distances it computed itself, behaviour it
probed on the base commit.

- **FIX:** the requested edits to `instruction.md`, the reference patch and the tests are applied.
  `python -m taskmint recheck <task>` then re-runs every gate:
  - every feature test must fail at base and pass with the patch;
  - the full regression suite must stay green;
  - the tests must not pass on upstream `main`;
  - `fail_to_pass.json` is rewritten.

  CI then repeats the Linux calibration and the Harbor nop/oracle/tamper/sabotage matrix.
- **REJECT:** the task is withdrawn. It is kept under `rejected/` with its review as evidence.

The edits are currently applied by the engineer, and every edit is re-verified by the automated
gates. Examples of real defects this loop caught, which no execution-based gate could:

- tests named "distance two" that were all distance one, so an off-by-one threshold passed;
- an unspecified `max_width < 3`;
- a reference that silently changed `bytes` argv handling.

## 5. Models and tools declared

| Role | Model / tool |
|---|---|
| Ideation, test writing (bulk) | DeepSeek `deepseek-flash` (API, thinking disabled) |
| Reference implementation, arbitration, audit critic | DeepSeek `deepseek-v4-pro` (API) |
| Early runs (seeds s1/s2) | Google Gemini `gemini-3.6-flash`, `gemini-3.5-flash` (API, free tier) |
| Blind solver (validation only, never sees reference) | Gemini 4 Neon in Google Antigravity |
| Independent task reviewer (validation only) | Claude Opus 5.5 in Google Antigravity |
| Review fixes applied + re-verified | engineer with Claude Code; `taskmint recheck` + CI gates |
| Engineering assistant for building taskmint | Claude Code |
| Execution / packaging | Python 3.12, pytest 9.0.2, git, Docker, Harbor 0.25.0 |

No model output is trusted without execution: every claim a task makes is checked by running tests.

## 6. Reproducibility

- Base commit pinned. The Dockerfile verifies `git rev-parse HEAD` equals it.
- Seeded runs. All model calls are cached by a hash of model, prompts, temperature and seed.
- `pytest==9.0.2`, matching click's `uv.lock`. Image `python:3.12-slim`.

## 7. Limitations

- One target repository (click). `RepoConfig` is generic, but other repos are untested.
- LLM-written specs can still carry ambiguity. The audit and blind solve reduce it but cannot prove its absence.
- F2P/P2P are calibrated on Linux in Docker. Host (Windows) calibration is used only during generation.
- `click-cli-runner-env-reset` has the lowest mutation score (0.60). The surviving mutants are equivalent, or sit
  in pre-existing code that the patch only re-indented (see `evidence/mutation/`). It is also the least
  user-facing task.
- Three of the five tasks touch `termui`/`testing` code paths. They exercise different functions and behaviours
  (cross-task symbol overlap is 0.0), but a larger run would spread across more modules.
- Mutation testing runs the task's feature (F2P) tests only. Mutants caught solely by regression tests are not
  counted, so the reported scores are a lower bound.
- Blind solves come from one independent model per task. One solver is evidence of solvability, not a
  difficulty estimate.
