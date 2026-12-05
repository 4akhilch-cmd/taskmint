Write the task statement (`instruction.md`) for an AI coding agent that will implement this feature in the humanize repository (python-humanize/humanize {base_ref}, checked out at /app). The agent sees ONLY this document and the repository.

Feature plan:
```json
{candidate}
```

Relevant current source (for your grounding only; do not paste it):
{sources}

Rules for the document:
- Write it like a precise issue/ticket from a maintainer to a strong engineer. Not a tutorial: do not explain how to implement it, do not name private helpers to edit, do not include code that would be the solution.
- State the user need in 1-2 sentences, then a **Requirements** section with numbered rules `R1.` ... `Rn.` (4-8 rules). Each rule must be independently testable through the public API and must state exact observable results: return values, output text, exit codes, exception types, and EXACT error message strings in backticks wherever an error message is involved.
- Include a **Public interface** section listing every new or changed public name, parameter, default value and type exactly.
- Include 1-3 short **Examples** that show usage and the exact expected output (plain Python calls with the exact returned strings). Examples must be consistent with the rules.
- Include a **Constraints** section: existing public behaviour must not change except as stated; all existing tests must keep passing; do not modify existing tests; no new dependencies.
- Everything a test could check must be stated. Do not leave formatting, ordering, wording, or edge-case behaviour implicit.
- Keep it under 650 words. Markdown. Start with a `# ` title.

Return ONLY the markdown document.
