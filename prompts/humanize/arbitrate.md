A feature task for humanize (python-humanize/humanize {base_ref}) has a disagreement between its reference implementation and its acceptance tests. The SPECIFICATION is the single source of truth.

SPECIFICATION:
{instruction}

REFERENCE IMPLEMENTATION (diff):
```diff
{patch}
```

ACCEPTANCE TESTS:
```python
{tests}
```

FAILING TESTS AND OUTPUT (implementation applied):
```
{failures}
```

For each failing test decide who is wrong according to the specification:
- "test": the test asserts something the specification does not say, or says differently. Fix or delete the test.
- "impl": the implementation violates the specification. Describe precisely what to change.
- "spec": the specification is genuinely ambiguous about this point. Give the exact sentence to add to the specification so it becomes unambiguous (prefer the behaviour the implementation already has if it is reasonable).

Return ONLY JSON:
{{
  "verdicts": [{{"test": "test name", "blame": "test|impl|spec", "reason": "..."}}],
  "fixed_tests": "FULL corrected python test module if any blame is 'test' or 'spec', else empty string",
  "impl_feedback": "precise instructions for fixing the implementation if any blame is 'impl', else empty string",
  "spec_additions": ["sentences to append to the relevant requirement, if any blame is 'spec'"]
}}
