# Brief: canary v3, make the verifier's canaries statistically indistinguishable

Repo: C:\dev\innodata\taskmint. Read first: review/CRITIQUE_R5.md (findings 1 and 2 and payloads A/B/C),
taskmint/canary.py, taskmint/grader.py (install_canaries, verify), factory_tests/test_factory.py.

Background: at grading time grade.py swaps k hidden feature tests for "canary" variants (one expected value
changed, validated to FAIL against the reference) and gives reward 0 unless every canary is reported failed.
Round 5 showed (a) variants look unnatural ('FILE'->'FILF', '\033[0m'->'\033[0n'), so an AST/heuristic detector
finds them 79-100% of the time and scores 0.92-0.97 without implementing anything; (b) parametrized tests and
tests without a single-line literal in an `assert x == literal` are never eligible, so passing exactly those
is a guaranteed partial-credit exploit.

## What to change (only taskmint/canary.py, taskmint/grader.py:install_canaries, factory_tests/, new files you add)
1. Natural perturbations only. Remove _bump_char entirely. Allowed edits (each must keep the test plausible):
   - replace an expected literal with ANOTHER literal of the same type that already appears in the same test
     file (prefer ones used in the same kind of assertion), or in tasks/<task>/instruction.md;
   - ints: replace with another int that appears in the file, or an exit code from {0, 1, 2};
   - booleans / None in comparisons: True<->False, `is None`<->`is not None` only where both forms appear in the file;
   - `in` <-> `not in` where both forms appear in the file.
   Never produce a token that appears nowhere else in the file or instruction.
2. Every hidden test function must be eligible: support parametrized tests (the variant replaces the whole
   function; all of its parametrized node ids become canaries and are excluded from scoring), asserts that are
   calls/attributes/booleans, multi-line literals, `pytest.raises(match=...)` patterns, etc. Goal: every test
   function has >= 1 validated variant. Report coverage per task.
3. k scales with size: k = max(3, ceil(0.2 * number of test functions)). install_canaries must return all node
   ids of the swapped functions (parametrized ids are `file::name[...]`; take them from fail_to_pass.json).
4. Keep validation exactly as now: a variant is kept only if, with the reference patch, the original passes and
   the variant fails (canary.build on Windows; linux_calibrate re-validates in CI). Do not change verify()'s
   reward logic otherwise.
5. Measure resistance: add taskmint/canary_attack.py that implements the strongest detector you can (start from
   Payload A in CRITIQUE_R5.md: literal rarity, cross-test literal reuse, odd exit codes, edit-distance to other
   literals, anything else) and Payload B (pass only never-eligible tests). Monte-Carlo 500 grading runs per task
   (random canary draws exactly like grader.install_canaries) and write evidence/canary_resistance.json with,
   per task: detector top-k hit rate, the attacker's expected reward and its 95th percentile, for the old
   pool (git show HEAD:tasks/<t>/tests/canary.json) and the new one.
   Target: expected attacker reward close to 0 on every task.
6. Rebuild pools: `python -m taskmint.canary tasks/*/` (uses work/ worktrees; the repo .venv python works).
7. Add unit tests in factory_tests/ for the new rules (no unnatural tokens, parametrized coverage, k scaling).
   `python -m pytest factory_tests -q -p no:cacheprovider` must pass except test_package_is_hardened_and_complete
   (that one is fixed later by re-hardening).
Write a summary with the before/after numbers to review/CANARY_V3_DONE.md. Do not commit. Do not edit
tasks/*/tests/feature/*.py, instruction.md or solution.patch.
