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

Two kinds of edit are accepted:
- search/replace (above): for small changes inside a function.
- symbol edits, for whole functions, methods or classes, so you never have to copy a long signature:
  {{"file": "src/click/core.py", "symbol": "Group.__init__", "mode": "replace", "replace": "def __init__(self, ...):\n    ..."}}
  `symbol` is `Class.method`, `Class` or `function` (top level of the file). `mode` is `replace` (rewrite the whole
  definition, decorators included: give the complete new definition), `insert_after` or `insert_before` (add new
  definitions next to it). Indentation is fixed for you. Use a symbol edit whenever you change a signature or more
  than a few lines of one function, and to add new methods or helper functions.
- Instead of "edits" you may return {{"patch": "<unified diff of src/click/ against the base commit, as from git diff>",
  "notes": "..."}}; use this if you implemented the change in a checkout of the repository.
