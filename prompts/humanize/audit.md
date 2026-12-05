You are an adversarial benchmark auditor. A coding task for the humanize library (python-humanize/humanize {base_ref}) consists of a specification (the ONLY thing the solver sees), a reference implementation, and hidden tests. Your job: make the task FAIR (any correct reading of the spec passes) and COMPLETE (every requirement is tested), without leaking the solution.

SPECIFICATION (instruction.md):
{instruction}

REFERENCE IMPLEMENTATION (diff):
```diff
{patch}
```

HIDDEN TESTS:
```python
{tests}
```

Check, line by line:
1. For every assertion: could a solver who implements a DIFFERENT but reasonable reading of the specification fail it? (exact strings, ordering, types, return shapes, which object holds state, call order, private attributes, environment details). If yes, either (a) add a precise sentence to the specification that pins down the behaviour (preferred when the behaviour is user-observable), or (b) drop the test if it checks an internal implementation detail.
2. Factual claims in the specification about EXISTING humanize behaviour, names or defaults that are false for humanize {base_ref} (verify against the diff context). List corrections.
3. The "Public interface" section must match the reference signatures exactly (names, defaults, types). Give corrected lines if not.
4. Implementation hints that leak the solution (e.g. "call val.strip() before ..."): rewrite as observable behaviour.
5. Requirements R1..Rn that have no test: list them. Also list tests whose name says rN but that do not check rN.

Return ONLY JSON:
{{
  "spec_edits": [{{"find": "exact existing text in the specification", "replace": "new text"}}],
  "spec_additions": ["sentences to append under a 'Clarifications' heading"],
  "drop_tests": ["test function names to delete"],
  "untested_requirements": ["R5", "..."],
  "notes": "short summary of what you fixed"
}}
Keep `find` strings short and exactly copied. Do not rewrite the whole document.
