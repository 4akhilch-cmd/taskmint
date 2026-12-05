# Brief: round-6 independent quality review of the 5 shipped tasks (act as the Innodata judge)

The review pack is in this folder: tasks/ (5 Harbor task packages), README.md, TECHNICAL.md, LANDSCAPE.md.
Each task: instruction.md (the ONLY thing the evaluated agent sees), tests/feature/*.py (hidden fail-to-pass
tests), solution/solution.patch (reference), task.toml (metadata).

Audits of SWE-bench Verified / SWE-Bench Pro found the main defects are: (a) requirements that no test checks,
(b) tests that check details the spec never states (overspecified), (c) ambiguous specs, (d) weak tests that a
wrong implementation passes. Hunt for exactly these, task by task, with line-level evidence.

For every task:
1. For each rule R1..Rn in instruction.md: which hidden tests check it; is it checked strongly (would an
   off-by-one / wrong-branch implementation fail?).
2. For each hidden test: which sentence of instruction.md justifies EVERY assertion it makes. List any assertion
   that is not justified (overspecified), quoting both.
3. Ambiguities: places where two reasonable implementations disagree and a test picks one. Quote both readings.
4. Weak spots: write down a plausible WRONG implementation that would still pass all hidden tests (be concrete:
   which function, which line differs).
5. Realism: would a real click maintainer accept this feature and this API? Anything awkward?
6. Leaks: does instruction.md give away implementation details it should not (file names, exact algorithm)?

Write review/TASK_REVIEW_R6.md (in this folder): a summary table (task, #overspecified, #ambiguous, #weak spots,
#unchecked rules, verdict) then details with quotes. Severity-rank every finding. Be specific and adversarial:
a finding without a quote and a line number does not count. Do not edit any task file.
