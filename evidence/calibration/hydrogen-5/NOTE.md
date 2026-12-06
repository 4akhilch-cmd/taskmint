# hydrogen-5 (Gemini 4 Hydrogen, Antigravity, blind kit div-1)

- `combo-choice-normalization-hint-and-echo-truncate-width`: 1.0
- `echo-truncate-width-minimal-spec`: 1.0
- `inherited-group-options`: 0.0. All 28/28 hidden feature tests pass, but 7 of Click's own public regression tests in
  `tests/test_shell_completion.py` fail (`test_argument_order`, `test_option_flag`, `test_flag_option_with_nargs_option`,
  `test_option_custom`, `test_argument_nargs`, `test_double_dash`, `test_context_settings`): the solver's inherited-option
  processing raises `MissingParameter` during shell completion (`resilient_parsing`). These tests are in the solver's own
  checkout; the run ended (quota) before the solver ran the test suite. Triage: solver bug, not a spec gap; no hidden test
  failed. It is the regression gate (P2P) doing its job: passing every new test is not enough.
- `union-param-type`: not attempted (run ended before it).
