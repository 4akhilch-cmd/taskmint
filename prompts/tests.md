You are writing the hidden acceptance tests for a feature task in the click repository (pallets/click {base_ref}). You have NOT seen any implementation: write tests purely from the specification below, as a QA engineer would. Any correct implementation of the specification must pass; incomplete or wrong ones must fail.

SPECIFICATION (instruction.md given to the implementer):
{instruction}

Style reference (an excerpt of click's own tests):
```python
{style}
```

{feedback}

Rules:
- One pytest module. Import only `pytest`, `click`, `click.testing` and the standard library.
- Name each test `test_r<N>_<what>` where N is the requirement number it verifies. Cover EVERY requirement R1..Rn with at least 2 tests, including edge cases and error paths named in the spec. 12-30 tests total.
- Test only behaviour the specification states. Never assert on anything the spec leaves unspecified (internal names, exact wording not given in the spec, ordering not given, etc.).
- Use `click.testing.CliRunner` (`runner.invoke(cli, args)`) for CLI behaviour; check `result.exit_code` and `result.output`. For exceptions use `pytest.raises`.
- Tests must be deterministic and fast: no network, no sleeping, no real terminal, no reliance on environment variables unless set via `monkeypatch` or `CliRunner(env=...)`. Use `tmp_path` for files.
- Warnings are turned into errors in this test suite: do not trigger DeprecationWarning or other warnings.
- Every test must FAIL on the current click (feature not implemented yet): do not write tests that merely re-check pre-existing behaviour.
- Feature detection: tests must fail cleanly (assertion error or TypeError at call time), so put feature usage inside each test function, not at module import time.

Return ONLY the Python source of the test module (no markdown fences).
