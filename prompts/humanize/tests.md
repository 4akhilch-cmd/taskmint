You are writing the hidden acceptance tests for a feature task in the humanize repository (python-humanize/humanize {base_ref}). You have NOT seen any implementation: write tests purely from the specification below, as a QA engineer would. Any correct implementation of the specification must pass; incomplete or wrong ones must fail.

SPECIFICATION (instruction.md given to the implementer):
{instruction}

Style reference (an excerpt of humanize's own tests):
```python
{style}
```

{feedback}

Rules:
- One pytest module. Import only `pytest`, `humanize`, `freezegun` and the standard library.
- Name each test `test_r<N>_<what>` where N is the requirement number it verifies. Cover EVERY requirement R1..Rn with at least 2 tests, including edge cases and error paths named in the spec. 12-30 tests total.
- Test only behaviour the specification states. Never assert on anything the spec leaves unspecified (internal names, exact wording not given in the spec, rounding not given, etc.).
- Call the public functions directly and compare the returned strings exactly (`assert humanize.f(x) == "..."`). For exceptions use `pytest.raises(..., match=...)` only with messages the spec states.
- Tests must be deterministic and fast: no network, no sleeping. Anything relative to "now" must pass an explicit reference time or freeze time with `freezegun.freeze_time`. Do not change the active locale unless the spec is about localisation, and then restore it (`humanize.i18n.deactivate()`) in a `finally` or fixture.
- Warnings are turned into errors in this test suite: do not trigger DeprecationWarning or other warnings.
- Every test must FAIL on the current humanize (feature not implemented yet): do not write tests that merely re-check pre-existing behaviour.
- Feature detection: tests must fail cleanly (assertion error or TypeError at call time), so put feature usage inside each test function, not at module import time.

Return ONLY the Python source of the test module (no markdown fences).
