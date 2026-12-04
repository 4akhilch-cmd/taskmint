You are implementing a feature in the click repository (pallets/click {base_ref}). Produce the reference implementation.

TASK:
{instruction}

CURRENT SOURCE FILES:
{sources}

{feedback}

Requirements for your change:
- Implement exactly what the task requires, in the style of the surrounding code (type hints, docstrings, naming). Keep it focused.
- Do not change behaviour outside the task. Do not edit tests. No new dependencies. No print/debug output.
- Edit only files under src/click/. Leave docs, CHANGES.md and tests alone.

Return ONLY JSON describing search/replace edits:
{{
  "edits": [
    {{"file": "src/click/xxx.py", "search": "exact existing text (copied verbatim, unique in the file, include enough context lines)", "replace": "new text"}}
  ],
  "notes": "one or two sentences"
}}
The `search` text must match the current file exactly, character for character, including indentation, and must occur exactly once. Prefer several small edits over one huge edit.
