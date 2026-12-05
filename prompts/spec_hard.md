Write the task specification (`instruction.md`) for an AI coding agent that will implement this feature in the click repository (pallets/click {base_ref}, checked out at `/app`). The agent sees ONLY this document and the repository.

Feature plan:
```json
{candidate}
```

Relevant current source (strictly for factual grounding of existing Click {base_ref} public names, types, defaults, and error style; do NOT paste source code and do NOT reveal internal helper names or files to edit):
{sources}

Rules for the document:
1. **Voice & Zero Spoilers (`DefUse + Declaration`):** Write like an authoritative, unambiguous RFC/issue from a senior maintainer to an experienced engineer.
   - Specify **WHAT** must be observable through the public API, **NEVER HOW** to implement it.
   - **Strictly forbidden:** naming private/internal methods or attributes (anything starting with `_`, or internal hook names like `handle_parse_result`, `consume_value`, `process_value`, `add_to_parser`, `make_parser`), listing which `src/click/*.py` files to edit, or prescribing internal data structures/algorithms unless mathematically required for exact observable output.
2. **Structure:** Start with a `# ` title, a concise **User need** (2–3 sentences), then:
   - **Public interface**: every new or modified public class, method, function, parameter name, type annotation, default value, exception class, attribute, and enum member—verified 100% consistent with Click {base_ref}.
   - **Requirements**: **8–12 numbered rules** (`R1.` .. `Rn.`). Each rule must be independently testable via Click's public API and state exact observable behavior: return values, stdout/stderr output, exit codes, exception classes, ordering/precedence rules, and **EXACT error message templates in backticks** wherever an error message is asserted.
   - **Cross-subsystem interactions (woven into `R1.`–`Rn.`):** Explicitly pin down every relevant interaction with Click's existing mechanisms (at minimum whichever apply among: `Group` & `chain=True`, nested contexts & inheritance, `--` end-of-options sentinel, `resilient_parsing=True` / `ShellComplete`, `token_normalize_func`, `ParameterSource` & `default_map`, `multiple=True` / `nargs`, `standalone_mode=False`, `to_info_dict()`, `CliRunner`, and invalid-argument error validation). Leave NOTHING for the hidden test suite to invent!
   - **Examples**: 2–3 concise, self-contained examples (`CliRunner` / `ShellComplete` / plain Python) demonstrating both happy-path usage and at least one non-trivial edge interaction. Every example must be 100% consistent with `R1.`–`Rn.` and must not contain solution code.
   - **Constraints**: existing public behavior must not change except where explicitly specified; all existing tests must continue to pass; do not modify existing tests; no new dependencies; warnings are errors under pytest.
3. **Fairness Check (STCG = 1):** Before finishing, verify that every edge case a thorough QA engineer would test (ordering, tie-breaking, empty inputs, invalid config arguments, exact message strings, exception types, exit codes) is explicitly stated. Never leave formatting, wording, or precedence implicit.
4. **Length:** Target **750–1,350 words** (concise, high information density, zero fluff). Markdown.

Return ONLY the markdown document.
