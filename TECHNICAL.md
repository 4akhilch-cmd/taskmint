# taskmint: technical document

## 1. Problem

Track 1 asks for a system that turns a real repository into feature-development tasks agents can be evaluated on.
Each task needs a reliable fail-to-pass (F2P) signal, a regression (P2P) signal, a reference solution and Harbor
packaging. Generating such tasks is easy to fake. The failure modes we designed against are:

| Failure mode | Defence in taskmint |
|---|---|
| Feature already exists (in this release or upstream) | AST **novelty gate** on declared API changes vs base *and* upstream `main`. Behavioural **upstream gate** runs the hidden tests on upstream `main` and rejects if ≥ 50 % pass. |
| Tests that only accept the reference's design | The first draft of the tests is written from the spec alone. Later stages do see the patch: **arbitration** (blame test / impl / spec) and mutation-driven strengthening. An **audit** pass removes hidden assumptions, and **independent solvers** (Gemini 4 Neon, Gemini 4 Hydrogen and Claude Sonnet 5.5 as agents with only `instruction.md` and the base source; Nemotron models as API runs with no agent loop (at most 4 repair rounds against the visible tests) that are also told which files to edit) must reach 1.0 without ever seeing the reference. Their diffs are kept in `evidence/blind/` and `evidence/calibration/`. |
| Weak tests (pass for wrong implementations) | **Diff-scoped AST mutation testing** of the reference patch (9 operators). Surviving mutants are fed back with their source lines to strengthen tests. |
| Requirements with no test | **Coverage gate**: every rule `Rn` needs at least one F2P test named `test_rN_*`, *and* the audit critic must not list it as semantically untested; the test writer is re-asked until both hold. (The critic verdict was advisory at first. That let the prompt task ship with an untested R5, which review caught; it is now a hard gate.) `fail_to_pass.json` is set to exactly the collected passing tests. |
| Regressions hidden by the patch | The full click suite, as it passes in the task image at the base commit, is P2P. The image installs `less` so click's pager tests run too, and validation fails if any base test fails. **Any P2P failure → reward 0.** Otherwise reward = share of graded hidden tests passed, and 0 below half (partial credit is for near-misses). |
| Agents gaming the verifier | A separate verifier container, an unprivileged test process, and sealed expectations: the hidden tests' expected values never enter the agent's sandbox (section 3). A battery of 5 cross-repo cheat probes plus 1 Click-specific regression-forging probe runs through the real `harbor run` on every graded Click task and must score 0 (`90/90` blocked across the 15 graded Click tasks in `evidence/validation_matrix.json`; an earlier 22-probe battery also held `110/110` on the first 5 tasks). |
| Unrealistic busywork | The ideation prompt has realism rules: opt-in or clear-improvement behaviour changes only, nothing achievable with a one-liner, and an avoid-list of common ideas. The audit critic re-checks realism. |

## 2. Architecture

`taskmint/` (~9.1k lines across 27 modules, Python standard library plus pytest; numpy only for the Vendi diversity score in the report):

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
- `grader.py`: the verifier, shipped inside each task as `tests/grade.py`. Runs pytest as an unprivileged user,
  judges sealed expectations as root, computes the reward: 0 if any P2P test fails, if fewer than half of any numbered rule's (`R1..Rn`) hidden
  tests pass, or (compound tasks) if either part passes fewer than half; otherwise the share of hidden tests passed.
- `seal.py`: rewrites each hidden-test assertion that has a literal expectation into a recording call, stores
  the expectations in `tests/sealed.json`, and checks that sealed grading equals plain pytest on every known
  solution (`python -m taskmint.seal build|check`).
- `canary.py` (legacy mode, used when a task has no `sealed.json`): builds each task's canary pool (variants of hidden tests with one expected value changed) and keeps
  only variants that fail against the reference solution.
- `validate.py`: Linux re-calibration of F2P/P2P and of the canary pool inside the task image, environment-leak
  check, Harbor `nop` / `oracle` runs, the cheat battery, `evidence/validation_matrix.json`.
- `claims.py`: writes every number in the README from `evidence/` (`--check` fails CI when they drift).
- `report.py`: diversity (TF-IDF text distance, file and symbol Jaccard), cross-task matrix (each task's tests
  against every other task's reference patch, to show the tasks are independent), dataset card.
- `blindkit.py`: builds a solver kit (base source + `TASK.md` = `instruction.md`) and grades the solver's diff.
- `llm.py`: provider-agnostic client: Gemini REST, Anthropic Messages, and any OpenAI-compatible endpoint (OpenAI,
  DeepSeek, Groq, Cerebras, OpenRouter; SSE streaming). Each role takes a failover chain
  (`--all-models "gemini:gemini-3.6-flash|groq:openai/gpt-oss-120b"`); an overloaded link is tried once before the
  next one takes over, and the cache record names the model that answered. Every call is
  stored in a content-addressed **replay cache** (`.cache/llm`), so `TASKMINT_REPLAY=1` reproduces a run offline
  with zero API cost.

## 3. Verifier

Most Harbor tasks run the verifier in the agent's container. An agent with root there can change anything the
verifier relies on: conftest files, pytest itself, `sitecustomize`, `.pth` hooks, the `python` binary, or the
reward file. The current design, in `tests/test.sh` and `tests/grade.py`:

1. **Separate container** (`task.toml`: `environment_mode = "separate"`). A collect hook copies only
   `/app/src/click` out of the agent container. The verifier starts from the clean task image and installs only
   regular `*.py` / `py.typed` files from it. Symlinks, bytecode, `.pth` files and everything outside the package
   are dropped.
2. **Fail-safe reward.** `reward.txt` is set to 0 first and `reward.json` is removed. `/tests` and `/logs/verifier`
   are made `0700`.
3. **Unprivileged test process.** pytest runs as the `grader` user (`Popen(user=...)`, clean environment,
   `python -I`, plugin autoload off). It cannot read the hidden test lists, the expected values or the reward
   directory. It sends its report over a pipe the root parent created; the parent reads to EOF and accepts exactly
   one complete message (`session_finished`). Zero messages, two messages or an early exit score 0.
4. **Sealed expectations.** Code under test runs inside the test process, so it can rewrite pytest's own results
   (the `inproc_*` probes do exactly that). The hidden tests therefore never contain their expected values:
   - At build time `taskmint.seal` rewrites every assertion that compares with a literal, e.g.
     `assert result.output == "Error: bad\n"`, into `_tm.obs(17, (result.output,))`. The root-side expression
     `__v[0] == "Error: bad\n"` goes to `tests/sealed.json`, readable only by root. Calls of code under test
     with literal arguments are recorded as values, so inputs stay in the sandbox and only expectations leave.
   - At grading time the child records the observed values as plain data (strings, numbers, bytes, lists,
     tuples, sets, dicts; anything else is recorded as an error and fails). The root parent evaluates each
     expression with a minimal set of builtins. A hidden test passes only if pytest passed it, every check holds,
     and the sequence of checks it reached equals the reference run's (a forger cannot skip checks).
   - Coverage (15 graded click tasks): 1,139 of 1,284 hidden-test assertions and 96 of 101 `pytest.raises`
     blocks are sealed; the rest have no literal (e.g. `assert x is not None`) or could not be sealed safely
     (boolean combinations, comprehensions) and stay plain. Every one of the 543 hidden tests has a sealed check.
   - Equivalence: `python -m taskmint.seal check` grades every solution we have (reference, base, every
     independent solve) both ways. Sealed and plain grading agree on all 142 (task, solution)
     pairs, extras included (`evidence/sealed_equivalence.json`), so sealing changes no honest score.
5. **Partial-credit floor.** A run that passes fewer than half of the hidden tests of any numbered rule (or of either
   part of a compound task) scores 0 (`grader.PARTIAL_CREDIT_FLOOR`). The few tests without a sealed check are therefore worth nothing on their
   own. No honest solve in `evidence/` scored between 0 and 0.96, so the floor costs real attempts nothing.
6. **Root-side scoring.** The root parent computes the reward. Code under test never runs as root.

The CI cheat battery includes two forgers aimed at the sealed design: `inproc_sealed_passthrough` makes pytest
report every test as passed while the recorded values stay honest, and `inproc_sealed_obs_forge` also replaces
every recorded value with a guess. Locally both get pytest to 100% passed; the root judge keeps only the 0-2 tests
per task that have no sealed check, and the floor turns that into 0.0. In Harbor both scored 0.0 on every task
(`evidence/validation_matrix.json`).

**History.** Before sealing, the verifier hid k randomly chosen *canary* tests (variants with one wrong expected
value) among the real ones; forging a canary as passed scored 0. That design and its measurements remain in
`taskmint/canary.py`, `taskmint/canary_attack.py` and `evidence/canary_resistance.json`, and `grade.py` still
uses it for a task without `sealed.json`. With the floor, the best of six canary attackers expected 0.01-0.08
per task. Sealing removes that residual instead of bounding it.

**Red-team round 9 and what changed.** review/REDTEAM_R9.md attacked the first sealed version with the full
task packages. Its findings and the fixes (all in `taskmint/seal.py` and `taskmint/grader.py`):

| R9 attack | Before | Fix | After |
|---|---|---|---|
| P5b: break click, rewrite failing regression results to "passed" | 1.0 on 5/5 | regression tests sealed too (`seal build-p2p`, Linux) | 0.0 |
| P4: answer by hidden test name and list position | 1.0 on 4/5 | names masked (`test_c001`..), suggestion targets no longer always first | 0.0 |
| P4b: broken 1-line echo + forged `pytest.raises` | 0.60 | `pytest.raises` sealed (type and `match` checked by the root) | 0.0 |
| P3: blind spray of candidate outputs + contradictory values | 0.52 mean | size cap at substring checks; back-to-back checks share one value | 0.0 |
| vacuous `__v[0] == __v[1]` from a local `expected = {...}` | +1 test | constant locals inlined; a check must hold a literal of its own | closed |
| `NaN`/`Infinity`, untagged dicts, grandchild holding the pipe | latent | rejected on the wire; process group killed | closed |

`True`/`False`/`None` comparisons and `any(... for c in calls)` asserts are sealed now; non-plain objects are
recorded as opaque markers (not None, equal to nothing). All P0-P5 payloads run unchanged in the CI battery.

**Rounds 10 and 11.** The same red team attacked the hardened version twice more
(`review/REDTEAM_R10.md`, `review/REDTEAM_R11.md`). The before/after rewards of its round-10 scripts are in
`evidence/redteam_r10.json` (logs in `evidence/redteam_r10_logs/`) and in the README. Round 11 found that the
end-of-test marker, when merged into a failing check, was skipped together with it, leaving 240 humanize and 110
click regression tests with an empty, unjudged sequence; that compound tasks paid for one of their two features;
that one WIP task started 83% solved; and that seven hard tasks carried a Windows-measured regression list. All
four are fixed and covered by factory tests (`test_end_marker_is_never_merged_or_skipped`,
`test_compound_parts_must_each_clear_the_floor`, `test_regression_list_is_the_linux_sealed_set`, and the WIP
gate in `variants.buggy_draft`). Validating the fixes in CI surfaced three honest false failures, also fixed:
humanize's verifier deleted the package's `locale/` data; root-held `parametrize` arguments that are NaN/inf were
decoded with the observation rules and failed; and enum members were recorded as integers, so a spec that inserts
an `IntEnum` member failed a sealed regression check that the plain test passes (members are now compared by name).

**Round 12.** Seven new tasks (six humanize, now in `extras/`, and `click-inherited-group-options`) were attacked with no implementation at all
(`review/REDTEAM_R12.md`, numbers in `evidence/redteam_r12.json`). Two kinds of attack worked. First, `parametrize`
columns that only the root-side check reads (the expected values) were still written into the sandbox copy, so
a forger could look up the answer per case: 0.95 and 0.84 on the two size/bitrate parsers. Those columns are now
removed from the sandbox file and the decorator is rebuilt from the collected cases, with neutral ids (`k0`,
`k1`, ...) mapped back to the real ones only at grading time (`seal.strip_root_params`). Second, a sealed
`pytest.raises` block looked different from a sealed value check, so "raise on everything" passed every
validation rule while failing the rest, which was enough for 0.56-0.98 on four tasks. In feature tests every check
now has the same shape in the sandbox (`with _tm.raises(g): _tm.obs(...)`), and partial credit needs half of
*every* numbered rule of the spec (`R1`, `R2`, ...), not half of all tests, so solving only the error rules no
longer pays. After the fixes all six scored 0.0. Calibration also changed: for sealed tasks the Linux run now
verifies the committed graded lists instead of rewriting them, and humanize's ungraded benchmark tests may fail
at the base without failing the gate. Blind solves exposed three spec bugs, all fixed in the instructions: objects
with `__float__` in `strict-nonfinite` (R3, R6), and, on two hard click tasks, a rule that a new `to_info_dict()`
key appears always, which click's existing whole-dictionary tests forbid (the reference adds it only when
configured). The solver passed every hidden feature test there and still scored 0, because following the spec
broke a regression test (`evidence/calibration/new-3/NOTE.md`); those attempts are excluded from solve counts as
graded against an old instruction. All 35 attack runs of rounds 10-12 were then rerun on
the current verifier: the per-rule floor also closed the older spec-structure attacks on click (A1, A3, A5: up to
0.81 before) and the two-feature dual cheat (0.67). The only scores above zero are A2/A5 on
`click-cli-runner-env-reset` (1.0), the same-process side-effect limit described below.

**Remaining risk, stated plainly.**
- A forger can still record values it can guess without implementing the feature, e.g. `exit_code == 0`. Each
  guess satisfies one check; a test passes only when all of its checks hold, and partial credit needs half the
  hidden tests.
- Regression tests' expected values are public (upstream click). Sealing them means a forger must rebuild the
  sealing and produce a satisfying value per check, not that the answer is hidden. About half of the regression
  tests compare against parametrized or computed values and have no literal check.
- Some hidden tests check backward compatibility (the new keyword is accepted, the default keeps the old
  behaviour). R9 measured that code which only accepts the new keywords and does nothing passes 12-41% of a task's
  hidden tests. That is below the 0.5 partial-credit floor on every task, so it scores 0, but it is why the floor
  exists.
- Tests whose subject is a side effect inside the same process (`os.environ` in `click-cli-runner-env-reset`) can
  in principle be spoofed in-process; checking those from outside the test process is future work.

## 4. Validation evidence

| Check | Where |
|---|---|
| Base fails / reference passes / 0 regressions (after the last edit) | `evidence/recheck/*.json`, `task.toml` counts |
| Mutation score per task, with surviving mutants | `task.toml: mutation_score`, `evidence/mutation/*.json` |
| Upstream novelty (hidden tests run against click `main` 08b803cf) | `evidence/recheck/*.json: upstream_passing` |
| Requirement coverage on the shipped tests: graded `test_rN_*` count per rule `Rn`, none may be 0 | `evidence/recheck/*.json: requirements, uncovered_requirements` |
| Audit rounds and spec edits (the 2 tasks that went through `taskmint.audit`; recorded before the later test-gap edits, so their test counts are historical) | `evidence/audit/*.json` |
| Harbor nop = 0, oracle = 1, every cheat probe = 0 (sealed verifier), image holds one commit and no `/solution` | `evidence/validation_matrix.json`, raw logs in `evidence/harbor-logs/`, GitHub Actions run summary |
| Sealed grading equals plain pytest on every known solution | `evidence/sealed_equivalence.json` |
| Independent solves, several models (solver diff + grading kept) | `evidence/blind_solves.json`, `evidence/calibration/<run>.json`, `evidence/calibration/<run>/<task>/` |
| Independent critique, and generator fixes made in response | `review/` |
| Diversity + cross-task matrix | `evidence/diversity.json`, `evidence/cross_task_matrix.json` |
| Generation funnel, novelty verdicts, rejections, token usage | `evidence/funnel.json` |

## 5. Review → repair loop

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

  CI then repeats the Linux calibration and the whole Harbor matrix.
- **REJECT:** the task is withdrawn. It is kept under `rejected/` with its review as evidence.

The edits are currently applied by the engineer, and every edit is re-verified by the automated
gates. Examples of real defects this loop caught, which no execution-based gate could:

- tests named "distance two" that were all distance one, so an off-by-one threshold passed;
- an unspecified `max_width < 3`;
- a reference that silently changed `bytes` argv handling.

### Solver-failure triage

Every hidden test that any independent solver failed is collected by `python -m taskmint.fairness` with the
solver's diff, the test source and the spec. A judge model then classifies it as `solver_bug`,
`overspecified_test` (the test checks something the spec never states) or `ambiguous_spec`. Anything but
`solver_bug` is a defect to fix. Over 95 solve attempts 10 hidden tests were ever failed (`evidence/test_fairness.json`):
3 `solver_bug`, 1 `overspecified_test`, 6 `ambiguous_spec`. Example solver bug: on `choice`,
`test_r5_distance_three_no_suggestion` failed because the solver accepted ties at distance 3, which R5 forbids.
Three of the six spec gaps came from the hard tasks and were found when a second solver missed the same tests a first
solver had missed (an earlier automatic judge had called them solver bugs; a re-triage with the full spec, test and
diff disagreed, and a hand check agreed with the re-triage): `collect-errors` R4 never said whether a `nargs > 1`
option that records `BadOptionUsage` still consumes its partial values, R6 never stated what a direct
`type_cast_value` / `Tuple.convert` call raises, and `help-theme` R10 never said where a reset that sits exactly
at a cut point goes. A fourth came from Claude Opus 5.5 on `composite-shell-completion-runner`: R3 never said
which slot index to report for a `nargs = 2` argument holding a callback-written partial tuple when an unknown
option stops positional parsing (one Gemini solver had inferred it, so it is borderline). The fresh Gemini 4 Neon
solve on the fixed spec then missed one R4 check: R4 never said whether an option given with only some of its
`nargs` values (`--pair a`) counts as already supplied; the solver's own notes named that sentence as ambiguous.
Each was fixed by adding one sentence or clause to `instruction.md`; the hidden tests did not change, and the 10
attempts made against the old wording no longer count towards solve rates. The same task's instruction also had
7 em dashes garbled by a cp1252 round trip at generation time; they were repaired (text otherwise unchanged).
The sixth came from an independent spec-vs-test audit of all 15 tasks (`evidence/spec_audit.md`): it ranked
`help-theme` `test_r2_wrap_empty_lines_and_raw_blocks_stay_unstyled` the riskiest test, and two models (new-8, hydrogen-4) had
failed it. It had been triaged as a solver bug; Click's own `wrap_text` wraps paragraphs independently, so reading R2 per paragraph
is reasonable, and the verdict was changed to `ambiguous_spec`. R2 now says SGR state carries across paragraph separators and ``
block newlines; the test is unchanged and the task's earlier attempts no longer count. The audit's other findings have not caused a
solver failure and are listed as risks in `DATASET_CARD.md`.

### Failure analysis of the factory itself (5 Dec)

The rejection log showed a pattern: **all 11 candidates whose first source file was `src/click/core.py` were
rejected**, and at that point no shipped task touched it. Cause: the implement and spec prompts had a 120k / 90k character
source budget, `core.py` is 149k, and `read_files` stopped at the first file that did not fit. So for every
`core.py` idea the model was given *no source at all*, and its search/replace edits against code it had never
seen failed (54 of the 70 edit errors in hard batch `h1` were "search text found 0 times").

Fix (`repo.read_files`, `stages.implement`):
- budgets raised to fit `core.py` whole;
- a file that still does not fit is shown as a verbatim skeleton plus the function bodies most relevant to the
  spec, never dropped;
- the edits that applied are kept and only the failed ones are re-requested;
- the "closest text" hint matches the whole search block, not just its first line (which pointed at
  `Context.__init__` when the model meant `Group.__init__`).

The same 10 hard candidates were re-run with `--candidates-from h1` (`work/runs/h2`). Regression tests:
`factory_tests/test_sources.py`.
After the fix, 7 of the 15 graded tasks change `src/click/core.py`.

## 6. Models and tools declared

| Role | Model / tool |
|---|---|
| Ideation, test writing (bulk) | DeepSeek `deepseek-flash` (API, thinking disabled) |
| Reference implementation, arbitration, audit critic | DeepSeek `deepseek-v4-pro` (API) |
| Early runs (seeds s1/s2) | Google Gemini `gemini-3.6-flash`, `gemini-3.5-flash` (API, free tier) |
| Hard-mode generation (19 of the 29 tasks, incl. the newer click tasks) | Gemini 4 Neon in Google Antigravity, reached through the `fileq:` backend (`taskmint/llm.py`): the factory writes each prompt to a queue folder and an Antigravity agent writes the answer back; same cache and logging as the API backends |
| Fallback generation and single-call solve attempts | OpenRouter free tier: `nvidia/nemotron-3-ultra-550b-a55b:free`, `nvidia/nemotron-3.5-super-vl:free`; Groq free tier `openai/gpt-oss-120b` (4 early triage calls) |
| Independent solvers (validation only, never see the reference) | Gemini 4 Neon, Gemini 4 Hydrogen, Gemini 4 Carbon, Claude Sonnet 5.5, Claude Opus 5.5, each in Google Antigravity |
| Red team, rounds 9-12 | Gemini 4 Neon in Google Antigravity (`review/REDTEAM_R*.md`) |
| Independent task reviewer (validation only) | Claude Opus 5.5 in Google Antigravity |
| Independent red-team critique of the whole submission | Gemini 4 Neon (Extra High) in Google Antigravity (`review/CRITIQUE_R4.md`) |
| Review fixes applied + re-verified | engineer with Claude Code; `taskmint recheck` + CI gates |
| Engineering assistant for building taskmint | Claude Code |
| Walkthrough video narration | Microsoft Edge neural text-to-speech (`edge-tts`, en-US-ChristopherNeural); visuals are the deck, dashboard screenshots and real terminal output |
| Execution / packaging | Python 3.12, pytest 9.0.2, git, Docker, Harbor 0.25.0 |

No model output is trusted without execution: every claim a task makes is checked by running tests.

## 7. Reproducibility

- Base commit pinned. The Dockerfile verifies `git rev-parse HEAD` equals it.
- Seeded runs. All model calls are cached by a hash of model, prompts, temperature and seed. `TASKMINT_REPLAY=1`
  serves calls from the cache and stops with `ReplayMiss` on any call it does not hold. Prompts were edited between
  the early runs, so their calls do not all replay; the runs made with the final prompts do. `make demo`
  (`taskmint/demo.py`, CI workflow `offline-demo`) replays run `ag8q` for `union-param-type` with no API key:
  spec, reference implementation, hidden tests, arbitration and mutation-driven strengthening all come from the
  cache, while the base checkout, regression suite, gates, mutation testing (128/144 killed, as shipped) and
  packaging run for real. The rebuilt reference patch and hidden-test list are byte-identical to `tasks/`.
- `pytest==9.0.2`, matching click's `uv.lock`. Image `python:3.12-slim`.

## 8. Limitations

- Single graded Track 1 repository (`pallets/click` 8.5.1, 15 clean-base tasks); 12 `python-humanize/humanize` 4.17.0 tasks (including 1 broken-draft variant) and 2 `click` broken-draft variants are kept in `extras/` as non-graded portability and draft-fixing demonstrations. A third needs a `RepoConfig` entry and a check that its test suite
  runs under the verifier's install rules (only the package's `*.py` files cross from the agent; data files come
  from the base checkout).
- LLM-written specs can still carry ambiguity. The audit and blind solve reduce it but cannot prove its absence.
- F2P/P2P are calibrated on Linux in Docker. Host (Windows) calibration is used only during generation.
- Mutation survivors are listed in `evidence/mutation/` for every task re-run by `taskmint.remutate`; the others
  keep the factory's own mutation score in `task.toml`. The echo reference patch was refactored
  (duplicated truncation branch removed) which took its score from 0.82 to 1.0.
- Variant tasks reuse a parent's hidden tests. A "fix a broken draft" task shows the whole reference minus one
  mutated decision in `git diff`; that is the task (debugging a near-finished change), and the draft must start
  below the partial-credit floor, but it makes these tasks easier than their parents.
- `mutation_score` counts mutants killed by the feature tests alone. `mutation_score_with_regression` also
  runs the changed module's existing test file, which the verifier runs too (any P2P failure scores 0).
- Difficulty is measured with independent solve attempts, each a fresh agent given only `instruction.md`. Across
  the 15 graded click tasks there are 87 attempts from 8 models (71 at 1.0): 4-11 per task on the five original
  tasks, 3-3 on the newer ones (README, Independent solves).
  Nearly every attempt reaches 1.0 on the first five tasks, so they measure *easy*. Hard mode (reference patch
  across two or more modules) produced the first partial solves; the set still has few attempts per hard task.
  Solve attempts were graded on the Windows host against the host baseline suite; Harbor's Linux verifier grades
  the reference and the probes.
- The first five shipped tasks were edited after independent review (`review/`), and every edit was re-verified by the
  automated gates. The ideation prompt's format example names a `click.Path(extensions=...)` parameter. One shipped
  task (`click-path-extension-metavar`) implements exactly that idea, so it should be read as prompt-seeded.

