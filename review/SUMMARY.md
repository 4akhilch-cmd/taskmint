# Task review summary

Reviewed against `review/BRIEF.md`. Repo: pallets/click 8.5.1 (base `cf19179e`).

| Task | Verdict | Score | Main reason |
|---|---|---|---|
| [click-cli-runner-env-reset](click-cli-runner-env-reset.md) | **FIX** | 4/10 | R5 claims CliRunner sets `PYTHONDONTWRITEBYTECODE`. It doesn't: the value comes from the Dockerfile `ENV`, and the reference copies it from the host, which breaks its own R3. The return shape of `make_env` and the snapshot-restore behaviour aren't specified, so the tests only accept the reference design. The SystemExit test is missing from `fail_to_pass.json`. The feature itself is low-realism and unsafe (it clears the real `os.environ`). |
| [click-prompt-auto-strip-whitespace](click-prompt-auto-strip-whitespace.md) | **FIX** | 6/10 | R5 (`hide_input` defaults to not stripping) has **no test**: lines 169–171 of the test file are blank where it was dropped. The stated signature `auto_strip: bool = True` makes R5 impossible to implement and conflicts with the reference's sentinel. Making stripping the default silently changes every `click.prompt` and every `Option(prompt=True)`, which maintainers likely wouldn't accept. Otherwise the tests are black-box and fair. |

## Top 5 systemic problems (generator fixes)

1. **Instructions state made-up facts about the upstream code, and the reference is bent to match the environment instead of the spec.** "Default testing environment variables set by `CliRunner` (such as `PYTHONDONTWRITEBYTECODE`)" doesn't exist in click. The tests pass only because of `ENV PYTHONDONTWRITEBYTECODE=1` in the Dockerfile. *Fix:* for each factual claim about existing code in `instruction.md` (names, defaults, existing behaviour), grep the base commit and reject the task if the claim isn't there. Run the F2P tests once with the Dockerfile `ENV` vars unset or changed to catch tests that depend on the environment.

2. **Requirements with no test, and drift between the test file and `fail_to_pass.json`.** Prompt R5 is untested (a test was evidently deleted, leaving blank lines). The env-reset SystemExit test is in the file but not graded (21 tests vs 20 ids, while `task.toml` says 20). *Fix:* enforce a check that every R*n* has at least one F2P test named `test_rN_*` covering its main claim (not only its explicit override). Assert that `set(collected test ids) == set(fail_to_pass.json)` and that `fail_to_pass_count` matches. Treat a mutation score below about 0.85 as a signal to look for untested requirements.

3. **The "Public interface" section contradicts the requirements or the reference.** The prompt task says `auto_strip: bool = True` but needs a "was it passed?" sentinel. The env-reset task keeps the `make_env` docstring/type "environment overrides" while the reference returns a complete env. *Fix:* generate the interface section from the reference patch's actual signatures. Check that each "defaults to X unless Y" requirement can be implemented with the declared signature.

4. **Semantics are left unspecified where they decide the design, so tests reject valid alternatives.** Examples: whether `make_env(env_reset=True)` may express unsetting via `None` values, snapshot vs keyed restore of `os.environ`, whether stripped-vs-stripped comparison applies to the confirmation prompt, whether `default` is stripped, and how `Option(prompt=True)` is affected. *Fix:* for each assertion, have an LLM pass ask "could a different but reasonable reading of the spec fail this line?" and require the answer to be written into the spec. Misleading test names (e.g. `test_r2_..._inherits_host_env` asserting the var is **absent**) should fail linting.

5. **Implementation hints in requirement text, weak or near-empty assertions, and features maintainers wouldn't take.** Examples: "via `val.strip()` prior to checking whether the input is empty", "`make_env` constructs the environment starting from an empty state", `assert isinstance(env, dict) or hasattr(env, "get")`, and tests that only look at the variables they set themselves (so whitelist leaks and rebinding `os.environ` without calling `putenv` pass). On realism: one task flips a default for every prompt without a deprecation path. The other adds an API that a one-liner `env={k: None for k in os.environ}` already covers while risking `PATH`/`SYSTEMROOT` removal. *Fix:* state observable behaviour only. Add a hard negative check per task (completeness, subprocess visibility, Unicode whitespace). Add a realism gate: reject behaviour-change tasks whose new default changes existing public behaviour without an opt-in, and reject additive features that existing public API already covers.

## Round 2 (new tasks) and how each finding was handled

| Task | Reviewer | Verdict | Action |
|---|---|---|---|
| [click-choice-normalization-hint](click-choice-normalization-hint.md) | Claude Opus 5.5 (Antigravity) | FIX 7/10 | Fixed: real distance-2 tests (an off-by-one threshold used to pass), suggestion rendered with `repr()` and translatable, ties counted over distinct strings, `token_normalize_func` specified and tested, dead test code removed, `task_type` corrected to additive. 23 → 28 F2P. Re-verified (`evidence/recheck/`, CI). |
| [click-echo-truncate-width](click-echo-truncate-width.md) | Claude Opus 5.5 (Antigravity) | FIX 5/10 | Fixed: `max_width < 3` now raises `ValueError` (spec + patch), ANSI handling specified for multi-style lines, CR-LF line endings kept, `versionchanged` corrected, four near-duplicate width tests replaced by multi-style / CR-LF / invalid-width tests. 37 → 42 F2P. Re-verified. |
| click-runner-capture-raw-args | Claude Opus 5.5 (Antigravity) | REJECT 3/10 | **Withdrawn.** Moved to `rejected/` with its review. The reference silently changed `bytes` argv handling. |
| click-path-extension-metavar | engineer review (Antigravity Claude quota exhausted) | FIX | Fixed: self-contradicting usage-line rule and stale "Clarifications" block removed; suffix semantics (`os.path.splitext`), non-existent output files, and `-` with `allow_dash` specified and tested. 21 → 24 F2P. Re-verified. |
| click-cli-runner-env-reset (round 2) | Linux calibration + earlier Opus review | FIX | Fixed: the made-up `PYTHONDONTWRITEBYTECODE` rule (R5) removed from spec, tests and reference. Linux calibration had already shown those tests depended on the Dockerfile, not the feature. Clarifications turned into numbered rules R5/R6 (exact environment during the call, exact restore incl. `SystemExit`); missing `SystemExit` test added. 19 F2P. Re-verified. |

## Round 3: judge-style critique of the whole repository (fresh Claude reviewer, read-only)

| Finding | Action |
|---|---|
| Prompt R5 (`hide_input` turns default stripping off) untested; Public interface `auto_strip: bool = True` contradicted R5 | Fixed: `auto_strip: bool \| None = None` in spec and reference (no sentinel). Two R5 tests added (omitted vs explicit under `hide_input`, explicit `None`). The "add new test cases" constraint, which `test.sh` makes impossible, was removed. 17 → 19 F2P. |
| Env-reset: `make_env(env_reset=True)` returned the same mapping as the default, so R3 and its tests were vacuous; `isinstance(...) or hasattr(...)` assertion | Fixed: `make_env` is no longer changed. R3 now specifies `isolation(env_reset=True)` (exact environment, exact restore). Vacuous tests removed; exact-environment tests for `isolation` and `invoke` and an `isolation()` default test added. 19 → 15 F2P. |
| Choice `test_r6_token_normalize_func_applied` passed without normalization (raw distance already 2) | Fixed: the input has raw distance 3 and normalized distance 1. |
| Audit critic's "untested requirements" was advisory | Now a hard gate in `taskmint/audit.py`. |
| Blind-solve result for env-reset recorded against an older spec; docs implied every task was blind-solved | The grader now stores each solver diff (`evidence/blind/<task>/`) and flags whether the solver saw the current instruction. Docs report blind solves per task. |
| Funnel and Harbor logs not checkable from the repo | `evidence/funnel.json` and `evidence/harbor-logs/` are committed. |
| Agent-installed pytest plugins could load in the verifier | `test.sh` sets `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`. |
| Mutation score counted only feature tests, although the verifier also runs the regression suite | Both scores are now reported: `mutation_score` (feature tests only) and `mutation_score_with_regression` (plus the changed module's existing tests). |
