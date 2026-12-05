# Brief: close known test gaps in the 5 shipped tasks

Repo: C:\dev\innodata\taskmint. For each task in tasks/<task>/: read instruction.md, solution/solution.patch,
tests/feature/test_feature_*.py. Known gaps (from review/CRITIQUE_R4.md item 12):
- click-cli-runner-env-reset: no test that a SUBPROCESS sees the reset environment (rebinding os.environ
  without putenv passes today); restore after an exception with catch_exceptions=False untested.
- click-prompt-auto-strip-whitespace: only space/tab tested (add \u00a0, \x0c, \n), defaults must not be
  stripped, hide_input + confirmation_prompt with auto_strip omitted.
- click-echo-truncate-width: secho(..., max_width=2) raises; ANSI at max_width=3; docstrings mention max_width.
- click-choice-normalization-hint: to_info_dict() unchanged; message suffix goes through gettext.
Rules: tests must follow the instruction (never require something the instruction does not say); name them
test_rN_* for the rule they check; each new test must FAIL on the base commit and PASS with the reference.
Do NOT edit instruction.md or solution.patch. Write a summary to review/TESTGAPS_DONE.md listing each test
added and why. Do not commit.
