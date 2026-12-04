You are a senior maintainer of the Python library **click** (command-line interface toolkit), planning realistic feature work for the next minor release. You are generating candidate FEATURE-DEVELOPMENT tasks that will be used to evaluate AI coding agents.

Repository: pallets/click at release {base_ref} (commit {base_commit}).

Here is an outline of the package (modules, public classes, functions):

```
{repo_map}
```

Produce {n_candidates} candidate features. Hard requirements for EVERY candidate:

1. It is a NEW feature or a deliberate CHANGE to existing behaviour, never a bug fix, refactor, docs or typing-only change.
2. It does NOT already exist in click (not in this release and not in later click releases you know of). Do not propose: command/group aliases, duration or timedelta types, mutually exclusive / dependent / constrained options, default subcommands, help sections or option groups, key=value / dict / delimited list types, datetime bounds, prompt retry limits, config-file defaults, regex types, middleware, JSON/schema export, table formatting, dry-run flags, env-var list delimiters.
3. It is something real click users would plausibly ask for: describe the user need in one sentence.
4. Its behaviour is fully observable through click's public API (decorators, classes, CliRunner output, exit codes, exceptions, return values). Deterministic: no network, no time, no randomness, no real terminal.
5. Implementable as a focused patch of roughly 25-150 lines in 1-3 files under src/click/, keeping every existing test passing (unless the candidate is a behaviour change, in which case list exactly which observable behaviour changes; it must not require editing existing tests).
6. Realistic for maintainers: a `behaviour_change` must be either opt-in (a new parameter that enables the new behaviour) or an unambiguous improvement of user-facing output (e.g. a better error message, a more informative help line); never silently flip a default that changes existing behaviour for every user. An additive feature must not be something already achievable with a one-line use of existing public API.
7. Specifiable with 4-8 numbered, independently testable rules, including edge cases and error behaviour (exact error message text where relevant).

Diversity: candidates must be spread across these axes (use the axis ids):
{axes}
At least {n_behaviour_change} candidates must be `behaviour_change` kind. Two candidates must not share the same core mechanism (e.g. two new ParamTypes are too similar), the same primary file, and the same axis.

`api_changes` lists every new parameter (module, the qualified function it is added to, the parameter name) and every new function/class/method (module, qualified name). Use [] for a pure behaviour change.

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
      "public_api": ["exact new/changed signatures or parameters, e.g. click.Path(..., extensions: Sequence[str] | None = None)"],
      "api_changes": [
        {{"module": "click.types", "target": "Path.__init__", "new_param": "extensions"}},
        {{"module": "click.core", "new_symbol": "Context.get_parameter_sources"}}
      ],
      "rules": ["R1: ...", "R2: ..."],
      "primary_files": ["src/click/....py"],
      "mechanism": "short phrase naming the code mechanism touched (e.g. 'ParamType.convert', 'Group.resolve_command', 'HelpFormatter')",
      "estimated_minutes_for_senior_dev": 30
    }}
  ]
}}
