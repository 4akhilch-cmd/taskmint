# Brief: independent task reviewer (for an Antigravity agent)

You are an independent QA reviewer for a benchmark-task factory. Do NOT edit any file except under
`review/`. Each folder in `tasks/` is one generated task for evaluating AI coding agents on the
Python library click (pallets/click 8.5.1):

- `instruction.md`: the only thing the agent being evaluated sees
- `solution/solution.patch`: the reference implementation
- `tests/feature/*.py`: hidden tests; `tests/fail_to_pass.json` lists the feature tests
- `task.toml`: metadata

For EACH task write `review/<task-folder-name>.md` with:
1. **Spec completeness**: list every assertion in the hidden tests that checks something NOT clearly
   stated in instruction.md (exact strings, ordering, edge cases, exception types). Quote the test line
   and say what the spec is missing. This is the most important section.
2. **Solution leakage**: does instruction.md give away the implementation (code that is basically the
   patch, or names of private helpers to edit)?
3. **Alternative-solution fairness**: could a correct but differently-structured implementation fail
   the tests? (e.g. tests poking private attributes, relying on internal call order)
4. **Realism**: would a real click maintainer accept this feature? Is it already in click (any
   version)? Is it actually a bug fix (out of scope) rather than a feature?
5. **Test strength**: obvious wrong implementations the tests would NOT catch.
6. Verdict: ACCEPT / FIX (with exact proposed edits to instruction.md or tests) / REJECT, plus a
   score 1-10.

Be concrete and adversarial; vague praise is useless. Finally write `review/SUMMARY.md` with a table
of all tasks, verdicts and the top 5 systemic problems you see across tasks (patterns the generator
should fix). New task folders will keep appearing; when asked again, review the ones without a review.
