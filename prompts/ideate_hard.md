You are a principal maintainer of the Python library **click** (command-line interface toolkit), designing realistic, architecturally substantive feature work for the next minor release. You are generating candidate **HARD FEATURE-DEVELOPMENT** tasks used to separate strong frontier coding agents (30–70% solve band) from weak ones.

Repository: pallets/click at release {base_ref} (commit {base_commit}).

Here is an outline of the package (modules, public classes, functions):

```
{repo_map}
```

### Click Architectural Facts (read carefully before proposing)
- `src/click/decorators.py` (`command`, `group`, `option`, `argument`) forwards `**attrs: t.Any` directly to `Command`/`Group`/`Option`/`Argument`—adding a parameter to a `core.py` class requires **0 lines** in `decorators.py`.
- `src/click/__init__.py` only re-exports symbols (1 line per export).
- Therefore, **neither `src/click/decorators.py` nor `src/click/__init__.py` counts as a substantive module** (unless the feature introduces genuinely new decorator semantics in `decorators.py` with $\ge 15$ lines of logic).
- Already present in Click {base_ref} (do NOT re-propose): `ParameterSource.PROMPT`, `Command.deprecated` stderr warning and help label, `Group.result_callback`, `CliRunner(capture="sys"|"fd")`, `TextWrapper` ANSI-visible width measurement (`term_len`), `PowerShellComplete`.

Produce {n_candidates} candidate features. Hard requirements for EVERY candidate:

1. It is a NEW feature or deliberate opt-in CHANGE to existing behaviour—never a bug fix, refactor, docs, or typing-only change.
2. It does NOT already exist in click {base_ref} or upstream `main` (e.g. `CliRunner.invoke(context_settings=...)`, `Parameter.spec`, `^D`/`^Z` echo). Do not propose overdone cookbook clichés: command/group aliases, duration/timedelta types, mutually exclusive/dependent/constrained options, default subcommands, option groups/help sections, key=value/dict/delimited list types, datetime bounds, prompt retry limits, config-file loaders, regex types, middleware, JSON/schema export, table formatting, dry-run flags, env-var list delimiters, or thin single-hook wrappers (e.g. `BytesParamType`, `min_count`/`max_count`, `before_invoke`/`after_invoke`, parent `did-you-mean` lookups).
3. Realistic user need: describe in 1–2 sentences why real CLI maintainers want this.
4. Fully observable through click's public API (decorators, classes, `CliRunner`, `ShellComplete`, exit codes, exceptions, return values). 100% deterministic: no network, no wall-clock time, no randomness, no real TTY required.
{scope_rule}
6. **True multi-module coupling (anti-passthrough rule):** Every candidate MUST require **substantive logic ($\ge 15$ non-comment code lines each)** in **at least 2 distinct substantive modules** under `src/click/` (prefer 3–4 modules among `core.py`, `parser.py`, `types.py`, `exceptions.py`, `formatting.py`, `_textwrap.py`, `shell_completion.py`, `termui.py`, `_termui_impl.py`, `testing.py`, `utils.py`, `_compat.py`), where module A produces state/tokens/metadata that module B/C consumes or enforces. Do NOT staple two unrelated features together: every module edit must serve one unified user-facing capability.
7. **Deep interaction with existing Click invariants:** Every candidate MUST explicitly engage at least 2 of Click's real internal invariants (e.g. `UNSET` vs. `None`, `ParameterSource` precedence / feature-switch slot arbitration, `iter_params_for_processing` eager-first order, `resilient_parsing=True`, `Group.invoke` callback ordering & `chain=True` context lifecycle, `token_normalize_func`, `Command.main` post-context-pop `ClickException.show()`, `HelpFormatter`/`term_len` wrapping, `ShellComplete` multi-shell wire protocols, `_AtomicFile`/`_LazyFile` cleanup).
8. **Interacting behavioral rules (8–12 rules, zero spoilers):**
   - Provide **8–12 numbered rules** (`R1:` .. `Rn:`), where at least **3 rules specify interactions** between two other rules or between the feature and an existing Click mechanism (e.g. `--` boundary, `resilient_parsing`, `chain=True`, `multiple=True`, `standalone_mode=False`, `to_info_dict()`).
   - Do NOT waste rules on trivial filler like `"R1: Add parameter foo to Class.__init__"`.
   - **Zero spoilers:** Describe ONLY observable public behavior, public signatures, return values, exit codes, and exact error messages—NEVER name private/internal methods (`_match_long_opt`, `_resolve_incomplete`, `handle_parse_result`, `consume_value`, `process_value`) or tell the implementer which method to edit.
9. **Realistic backward compatibility:** Default behavior when the feature is not enabled must leave all 2,400+ existing Click tests passing without modification.

**Strong design archetypes to draw from (invent novel features of this caliber):**
- Streaming parser token transformation / expansion interacting with `Context`, `--`, `Group` boundaries, `ParameterSource`, and `shell_completion`.
- Cross-hierarchy option/state propagation interacting with `Group.invoke` ordering, short-option clustering, shadowing, help rendering, and completion.
- Non-aborting multi-error collection or end-to-end redaction across `parser`, `core`, `types`, `exceptions`, and `termui`.
- Algebraic/composite `ParamType` extensions interacting with `nargs`, `Context` resource rollback, `termui.prompt`, and `shell_completion`.
- Transactional `Group(chain=True)` / `Context` rollback interacting with `exceptions`, `_AtomicFile`, and `_LazyFile`.
- Stateful terminal/ANSI formatting (`_textwrap` + `formatting`) or multi-shell `CliRunner` completion harnesses (`shell_completion` + `types` + `testing`).

Diversity: spread candidates across these axes (use the axis ids):
{axes}
{extra_rules}At least {n_behaviour_change} candidates must be `behaviour_change` kind. No two candidates may share the same primary module pair AND core design archetype.

`api_changes` lists every new public parameter (module, qualified public target, parameter name) and every new public symbol (class, method, function, enum member). Use `[]` for a pure behaviour change.

Return ONLY JSON:
{{
  "candidates": [
    {{
      "slug": "kebab-case-id",
      "title": "short imperative title",
      "axis": "<axis id>",
      "kind": "additive" | "behaviour_change",
      "user_need": "1-2 sentences explaining the real-world CLI problem",
      "summary": "3-5 sentences describing the unified multi-module feature",
      "public_api": ["exact public signatures, defaults, types, and new exception/class names"],
      "api_changes": [
        {{"module": "click.<module>", "target": "PublicClass.__init__", "new_param": "param_name"}},
        {{"module": "click.<module>", "new_symbol": "NewPublicClass"}}
      ],
      "primary_files": ["src/click/module_a.py", "src/click/module_b.py", "src/click/module_c.py"],
      "module_interactions": [
        {{"file": "src/click/module_a.py", "responsibility": "what substantive logic (>=15 LOC) lives here", "depends_on": "which other module/contract it exchanges state with"}},
        {{"file": "src/click/module_b.py", "responsibility": "what substantive logic (>=15 LOC) lives here", "depends_on": "which other module/contract it exchanges state with"}}
      ],
      "existing_invariants_touched": ["e.g. Group(chain=True) context lifecycle", "e.g. resilient_parsing during shell completion"],
      "rules": ["R1: ...", "R2: ...", "... (8-12 interacting observable rules, zero internal method names)"],
      "traps": ["2-4 concrete mistakes a fast single-file implementation will make"],
      "mechanism": "short phrase naming the cross-module interaction pattern",
      "estimated_added_lines": 190,
      "estimated_minutes_for_senior_dev": 120
    }}
  ]
}}
