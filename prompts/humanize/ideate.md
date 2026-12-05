You are a senior maintainer of the Python library **humanize** (turns numbers, file sizes, dates and durations into human-readable text), planning realistic feature work for the next minor release. You are generating candidate FEATURE-DEVELOPMENT tasks that will be used to evaluate AI coding agents.

Repository: python-humanize/humanize at release {base_ref} (commit {base_commit}).

Here is an outline of the package (modules, public classes, functions):

```
{repo_map}
```

Produce {n_candidates} candidate features. Hard requirements for EVERY candidate:

1. It is a NEW feature or a deliberate CHANGE to existing behaviour, never a bug fix, refactor, docs or typing-only change.
2. It does NOT already exist in humanize (not in this release and not in later releases you know of). Do not propose: new locales/translations files, a new language's .po/.mo catalogue, Django/Jinja integration, CLI tools, or anything needing compiled message catalogues to change.
3. It is something real humanize users would plausibly ask for: describe the user need in one sentence.
4. Its behaviour is fully observable through humanize's public functions (return values, exceptions). Deterministic: no network, no randomness; anything that depends on "now" must take an explicit `when=`/reference argument or be testable with freezegun.
{scope_rule}
6. Realistic for maintainers: a `behaviour_change` must be either opt-in (a new keyword argument that enables the new behaviour) or an unambiguous improvement (e.g. a clearer error message for invalid input); never silently change the default output of an existing function. An additive feature must not be something already achievable with a one-line use of the existing public API.
7. Specifiable with 4-8 numbered, independently testable rules, including edge cases (zero, negative, None, very large values, rounding boundaries) and error behaviour (exact exception type and message where relevant).

Diversity: candidates must be spread across these axes (use the axis ids):
{axes}
{extra_rules}At least {n_behaviour_change} candidates must be `behaviour_change` kind. Two candidates must not share the same core mechanism (e.g. two new suffix tables are too similar), the same primary file, and the same axis.

`api_changes` lists every new parameter (module, the qualified function it is added to, the parameter name) and every new function/class (module, qualified name). Use [] for a pure behaviour change.

Return ONLY JSON:
{{
  "candidates": [
    {{
      "slug": "kebab-case-id",
      "title": "short imperative title",
      "axis": "<axis id>",
      "kind": "additive" | "behaviour_change",
      "user_need": "one sentence",
      "summary": "2-4 sentences describing the feature precisely",
      "public_api": ["exact new/changed signatures or parameters, e.g. humanize.naturalsize(value, ..., new_option: int | None = None)"],
      "api_changes": [
        {{"module": "humanize.<module>", "target": "naturalsize", "new_param": "new_option"}},
        {{"module": "humanize.<module>", "new_symbol": "new_function"}}
      ],
      "rules": ["R1: ...", "R2: ..."],
      "primary_files": ["src/humanize/....py"],
      "mechanism": "short phrase naming the code mechanism touched (e.g. 'naturalsize suffix selection', 'precisedelta unit rounding')",
      "estimated_minutes_for_senior_dev": 30
    }}
  ]
}}
