# Spec-vs-Test Fairness Audit (All 15 Graded Click Tasks)

**Scope:** Read-only audit of all 15 tasks under `tasks/` (`instruction.md` vs. plain unsealed `tests/feature/*.py`).
**Issue types:**
- **(a) Unstated assertion:** test asserts exact wording, attribute, ordering, type, or behavior not stated in a numbered rule `R<n>`.
- **(b) Ambiguous rule:** a rule admits two reasonable readings and the test enforces one.
- **(c) Untested rule / sub-clause:** a numbered rule (or explicit sub-clause) has no feature test checking it. *(Note: every top-level rule `R1..Rn` across all 15 tasks has >= 1 `test_rN_*` test; findings of type (c) below are untested sub-clauses.)*

---

## Per-Task Audit Tables (15 Tasks)

### 1. `click-choice-normalization-hint` (7 rules, 32 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r3_suggestion_suffix_uses_gettext` | (b) | **Medium** | Assertion: `assert any('Did you mean' in c and 'develop' not in c for c in calls)` (L256). Closest rule R3: `looked up at call time through the _ gettext alias ... (for example _("Did you mean {choice!r}?"))`. A solver using an f-string `_(f"Did you mean {choice!r}?")` passes the literal wording but fails `'develop' not in c`. | In R3, add: "Pass the unformatted template string `\"Did you mean {choice!r}?\"` to `_()` and call `.format(choice=...)` afterward (do not pre-interpolate with an f-string)." |
| `test_r1_to_info_dict_unchanged` | (a) | Low | Assertion: `assert click.Choice(['develop', 'deploy'], suggest=True).to_info_dict() == expected` (omitting `suggest`). Closest text is in `Constraints`, not R1–R7. | Add to R1: "`Choice.to_info_dict()` remains unchanged regardless of `suggest`." |

### 2. `click-cli-runner-env-reset` (6 rules, 17 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r5_invoke_reset_true_visible_to_subprocess` | (b) | Low | Assertion: spawns `subprocess.run([sys.executable, "-c", probe])` and asserts `res.output == "unset yes\n"` (L234). Closest rule R5: `the process environment (os.environ) contains exactly the variables from self.env and env`. A solver replacing `os.environ` with a plain `dict` instead of mutating `os.environ` in place would fail subprocess inheritance. | In R3/R5, add: "Mutate the real `os.environ` mapping in place (do not replace `os.environ` with a plain `dict`) so child processes see the isolated environment." |

### 3. `click-collect-errors-multi-usage` (10 rules, 28 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r2_reused_context_parse_args_resets_collected_state` | (a) | **High** | Assertion: calls `cmd.parse_args(ctx, ...)` three times on the **same `Context`** and asserts `exc2` is a single `MissingParameter` for `--port` rather than retaining prior errors/suppression state (L962–977). Closest rules R1–R2/R4 never mention reusing one `Context` across multiple `parse_args()` calls. | In R2, add: "Each call to `parse_args(ctx, ...)` starts from a fresh error list and parser-failure set, clearing any state from an earlier `parse_args` call on the same `Context`." |
| `test_r3_custom_eager_option_short_circuit_and_eager_error` | (b) | **Medium** | Assertion: eager callback raising `BadParameter("eager boom")` is collected as `errors[0]` alongside non-eager `--port` error (`len(exc.value.errors) == 2`, L261–265). Closest rule R3 only describes eager callbacks that call `ctx.exit()`; a solver might let an eager `UsageError` abort immediately. | In R3, add: "If an eager option's callback raises a `UsageError` instead of exiting, collect it first (R10) and continue validating remaining parameters." |
| `test_r1_collect_errors_false_preserves_extra_args_and_deprecated` | (a) | Low | Assertion: `assert res_cli.stderr == "\x1b[31mDeprecationWarning: The option 'old' is deprecated.\x1b[0m\n"` (L949). Matches Click 8.5.1 existing behavior (R1 "all Click parsing and exception behavior remains unchanged"), no fix needed unless Click's default ANSI styling changes. | *(No change required; preserves Click 8.5.1 baseline.)* |

### 4. `click-combo-choice-normalization-hint-and-echo-truncate-width` (14 rules, 79 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_p1_r3_suggestion_suffix_uses_gettext` | (b) | **Medium** | Inherited directly from `click-choice-normalization-hint` (exact union of parent tests; 0 extra combo tests). Same f-string vs `.format()` gettext hazard as Task 1. | Apply the same R3 `.format()` clarification from Task 1 to Part 1 R3. |
| `test_p2_r1_echo_and_secho_docstrings_document_max_width` | (a) | **Medium-Low** | Assertion: `assert "max_width" in click.echo.__doc__` and `assert "max_width" in click.secho.__doc__`. Requirement is buried in Part 2 `Constraints`, not in numbered rules R8–R14 (easy to miss in a 109-line combo spec). | Move the docstring requirement into Part 2 R8 (or add a bullet under R8). |

### 5. `click-combo-cli-runner-env-reset-and-echo-truncate-width` (13 rules, 64 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_p2_r1_echo_and_secho_docstrings_document_max_width` | (a) | **Medium-Low** | Inherited directly from `click-echo-truncate-width` (exact union of parent tests; 0 extra combo tests). Docstring assertion lives in `Constraints` rather than Part 2 R7–R13. | Add docstring requirement to Part 2 R7. |
| `test_p1_r5_invoke_reset_true_visible_to_subprocess` | (b) | Low | Inherited from `click-cli-runner-env-reset`; same in-place `os.environ` mutation note as Task 2. | Same 1-sentence note in Part 1 R3/R5. |

### 6. `click-composite-shell-completion-runner` (11 rules, 30 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r7_*` (invalid shell `ValueError`) | (a) | Low | Asserts exact message `f"Unsupported shell {shell!r}. Expected one of: 'bash', 'fish', 'powershell', 'zsh'."` — already quoted verbatim in R7. | *(Clean; R3 fallback and R4 partial-suppression gaps were already patched in prior triage.)* |
| *(All 30 tests)* | — | Clean | Every assertion across R1–R11 (slot tracking, `Tuple.shell_complete`, `--` boundary, `chain=True`, wire protocols, quoting, env teardown) matches R1–R11 directly. | *(No fairness changes needed.)* |

### 7. `click-echo-truncate-width` (7 rules, 47 tests / 53 parametrized items)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r1_echo_and_secho_docstrings_document_max_width` | (a) | **Medium-Low** | Assertion: `assert "max_width" in click.echo.__doc__` and `assert "max_width" in click.secho.__doc__` (L356–359). Stated only in `Constraints`, not in R1–R7. | Add to R1: "Document `max_width` in both `click.echo.__doc__` and `click.secho.__doc__`." |
| `test_r7_secho_width_below_three_raises` | (a) | Low | Assertion: `pytest.raises(ValueError, match=r"^max_width must be at least 3\.$")` (L319). Exact trailing period is stated in `Public interface` (not in R2/R7), while `test_r2_width_below_three_raises` omits the trailing `\.`. | Repeat the exact `ValueError("max_width must be at least 3.")` contract in R2. |

### 8. `click-echo-truncate-width-minimal-spec` (7 rules, 47 tests / 53 parametrized items)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r1_echo_and_secho_docstrings_document_max_width` | (a) | **Medium-Low** | Byte-identical test suite to Task 7; removing `Examples` did not break any rule coverage because R1–R7 + `Public interface` + `Constraints` remain intact, but the docstring assertion is still only in `Constraints`. | Add the docstring requirement into R1 (same as Task 7). |

### 9. `click-help-theme-sgr-wrapping` (10 rules, 24 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r2_wrap_empty_lines_and_raw_blocks_stay_unstyled` | (b) | **High** | Assertion: `assert lines == ["  \x1b[36mfirst para\x1b[0m", "", "  \x1b[36msecond para\x1b[0m"]` and `assert w_raw == "  \x1b[32mline one\x1b[0m\n  \x1b[32mline two\x1b[0m"` (L123, L132). Closest rule R2 only says *"Empty lines (including paragraph separators under `preserve_paragraphs=True` and empty lines inside `\b` blocks) stay completely empty with zero ANSI codes"*; it never states that SGR state must carry across `\n\n` paragraph breaks or `\b` block newlines (baseline Click wraps paragraphs independently). **Two independent solvers (`new-8`, `hydrogen-4`) failed this test.** | In R2, add: "Active SGR state carries across `\n\n` paragraph breaks and across `\b` block newlines: close with `\x1b[0m` before each break and reopen after the next non-empty line's indent." |

### 10. `click-inherited-group-options` (11 rules, 28 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r4_invoked_subcommand_and_ancestor_close_lifecycle` | (a) | **Medium-Low** | Assertion: `assert events == [("root", "mid", True), ("mid", "leaf"), "leaf", "anc_close"]` (L441). Checks that `ctx.invoked_subcommand` stays intact on every group and `call_on_close` registered in an ancestor option callback runs only after the leaf finishes. Closest rule R4 covers binding order before callbacks, not `invoked_subcommand` or `call_on_close` timing. | In R4, add: "Binding must preserve `ctx.invoked_subcommand` on each ancestor group and keep ancestor `call_on_close` callbacks deferred until the full subcommand invocation exits." |
| `test_r1_option_inherit_and_validation` (R1 sub-clause) | (c) | Low | R1 states `Option.to_info_dict()` omits `"inherit"` when `False`, and `inherit=True` on a plain `Command` behaves like a regular option (checked), while no dedicated test verifies `to_info_dict()` on a non-inherited option omits `"inherit"` beyond baseline P2P `test_info_dict.py`. | *(Low risk; covered indirectly by Click's P2P `test_info_dict.py`.)* |

### 11. `click-path-extension-metavar` (8 rules, 27 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| *(Untested sub-clause of R4 / Public interface)* | (c) | Low | Public interface says `e.g. FILE[.json|.yaml] when the path is file-only and extensions are set`, leaving `dir_okay=True` (`PATH[...]`) unspecified; all 27 tests use `dir_okay=False`, so no solver is penalized, though the `dir_okay=True` contract is untested. | In R4, clarify: "Append `[.ext1|.ext2]` to the base metavar (`FILE`, `DIRECTORY`, or `PATH`) whenever `extensions` is set." |

### 12. `click-prompt-auto-strip-whitespace` (6 rules, 26 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r2_auto_strip_strips_unicode_and_control_whitespace` | (a) | **Medium-Low** | Assertion: `monkeypatch.setattr(click.termui, "visible_prompt_func", ...)` and `assert click.prompt("Text", auto_strip=True) == "alice"` (L278–283). Assumes `click.prompt` reads through `click.termui.visible_prompt_func` (normal Click behavior, but a solver that imports `visible_prompt_func` by value in a helper or bypasses it would fail). | In R2, add: "Strip the string returned by Click's existing `visible_prompt_func`/`hidden_prompt_func` using Python's `str.strip()` (handling Unicode and control whitespace)." |
| `test_r4_default_value_not_stripped` | (b) | Low | Assertion: `default="  fallback  "` is returned unstripped (`VAL:  fallback  :END`, L300). Stated in `Clarifications` (under confirmation prompt), not in R4 itself. | In R4, add: "The `default` value itself is never stripped." |

### 13. `click-response-file-expansion` (11 rules, 22 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r4_unclosed_quote_raises_response_file_error` | (b) | **High** | Assertion: `assert r.exception.filename == "bad.rsp"` AND `assert r.exception.chain == (os.path.realpath("bad.rsp"),)` (L127–128). Closest rule R4 says `filename set to the offending file's path, chain set to the active canonical include chain`. Two reasonable readings of "offending file's path": raw/relative path `"bad.rsp"` vs resolved/canonical path `os.path.realpath("bad.rsp")`. | In R4 and R6, state explicitly: "`filename` is the path string as referenced in the token (not `os.path.realpath`), whereas `chain` stores canonical `os.path.realpath` paths." |
| `test_r11_shell_completion_file_item_and_resilient_args` | (b) | **Medium** | Assertion: for bare prefix `incomplete == "@"`, `assert items_bare[0].type == "file"` and `assert items_bare[0].value == ""` (L442–444). Compare R3 (*"A token equal to `P` (bare prefix) is kept literally as `P`"*) with R11 (*"`incomplete` starts with `P` and does not start with `P + P`"*): a solver applying R3's bare-prefix rule to R11 will fail `items_bare`. | In R11, add: "This includes the bare prefix `incomplete == P`, which returns `[CompletionItem(\"\", type=\"file\")]`." |
| *(R8 `allow_interspersed_args=True` sub-clause)* | (c) | Low | R8 states: *"In a `Group` with `allow_interspersed_args=True`, group-level expansion continues across the stream until `--` or end of input."* Zero tests in `test_feature_response_file_expansion.py` mention `allow_interspersed_args`. | Add a test for `Group(allow_interspersed_args=True)` or trim the untested clause from R8. |

### 14. `click-transactional-chain-rollback` (11 rules, 24 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r1_group_decorators_command_collection_and_info_dict` | (c) | Low | R1 states: *"a non-chained group's info dict is unchanged"*. The test checks `g2.to_info_dict(ctx)` (`chain=True, continue`) and `g3.to_info_dict(ctx3)` (`chain=True, abort`), but never checks `g.to_info_dict(...)` (`chain=False`) omits `"chain_error_policy"` (covered only by P2P `test_info_dict.py`). | *(Low risk; covered by Click's P2P `test_info_dict.py`.)* |
| `test_r2_rollback_exception_still_runs_remaining_and_at_most_once` | (b) | Low | Assertion: `with pytest.raises(ValueError, match="rb boom")` and `assert order == ["rb3", "rb2_bad", "rb1", "close2", "close1"]` (L102–106). R2 explicitly specifies `contextlib.ExitStack` semantics and LIFO rollbacks before closes, so this is well-specified. | *(Clean.)* |

### 15. `click-union-param-type` (10 rules, 24 tests)

| Test Name | Issue Type | Risk | Quote (Assertion & Closest Rule) | Suggested One-Sentence Instruction Fix |
|---|---|---|---|---|
| `test_r5_call_on_close_and_with_resource_lifo_rollback_and_parent` | (b) | **Medium-Low** | Assertion: `assert events == ["enter:b1", "exit:b1", "cb:b1", "enter:b2", "body:ok:b2:x", "exit:b2", "cb:b2", "parent_close"]` (L389). Assumes `ctx.call_on_close` and `ctx.with_resource` share a single unified LIFO stack (which Click's `Context._exit_stack` does), so rolling back a failed branch unwinds both in strict interleaved registration order rather than "all `with_resource` then all `call_on_close`". | In R5, add: "Because Click stores `call_on_close` and `with_resource` on the same `ExitStack`, unwind both together in strict reverse registration order." |
| `test_r6_metavar_synthesis_dedup_show_choices_and_override` | (a) | Low | Assertion: `assert pc.make_metavar(ctx) == "INTEGER RANGE"` (L443) for two `IntRange` members with different bounds. Deduplication of identical member metavars IS stated in R6 ("deduplicates preserving order"), so this is fair. | *(Clean.)* |

---

## Top 10 Findings Across All 15 Tasks (Ranked by Risk That a Correct Independent Solver Fails)

1. **`click-help-theme-sgr-wrapping` — `test_r2_wrap_empty_lines_and_raw_blocks_stay_unstyled` (Type b, HIGH):** Asserts SGR state carries across `\n\n` paragraph breaks and `\b` raw-block newlines even though R2 only says empty lines stay empty and Click's baseline wraps paragraphs independently. *(Already caused 2 independent solver failures: `new-8`, `hydrogen-4`.)*
2. **`click-collect-errors-multi-usage` — `test_r2_reused_context_parse_args_resets_collected_state` (Type a, HIGH):** Asserts calling `parse_args(ctx, ...)` multiple times on the same `Context` clears prior collected errors and parser-failure suppression state; no rule in R1–R10 mentions `Context` reuse across `parse_args` calls.
3. **`click-response-file-expansion` — `test_r4_unclosed_quote_raises_response_file_error` (Type b, HIGH):** Asserts `exc.filename == "bad.rsp"` (raw/relative token path) while `exc.chain == (os.path.realpath("bad.rsp"),)` (canonical path); R4 only says "offending file's path", which a solver can reasonably populate with `realpath`.
4. **`click-choice-normalization-hint` (+ `combo-choice-...`) — `test_r3_suggestion_suffix_uses_gettext` (Type b, MEDIUM):** Asserts `'develop' not in c` on the string passed to `_()`, which fails if a solver writes `_(f"Did you mean {choice!r}?")` instead of `_("Did you mean {choice!r}?").format(choice=...)`; R3's parenthetical example does not explicitly warn against f-strings.
5. **`click-response-file-expansion` — `test_r11_shell_completion_file_item_and_resilient_args` (Type b, MEDIUM):** Asserts bare `incomplete == "@"` returns `[CompletionItem("", type="file")]`, which conflicts with an intuitive carryover of R3's rule that bare `P` is treated literally rather than as a response file.
6. **`click-collect-errors-multi-usage` — `test_r3_custom_eager_option_short_circuit_and_eager_error` (Type b, MEDIUM):** Asserts an eager option callback raising `UsageError` is collected first and parsing continues to non-eager parameters; R3 only discusses eager options that call `ctx.exit()`.
7. **`click-echo-truncate-width` (+ `minimal-spec`, both `combo` tasks) — `test_r1_echo_and_secho_docstrings_document_max_width` (Type a, MEDIUM-LOW):** Asserts `"max_width"` appears in both `click.echo.__doc__` and `click.secho.__doc__`; the requirement is in `Constraints`, not in any numbered rule `R1..R7`, making it easy to overlook (especially inside the 109-line combo specs).
8. **`click-inherited-group-options` — `test_r4_invoked_subcommand_and_ancestor_close_lifecycle` (Type a, MEDIUM-LOW):** Asserts `ctx.invoked_subcommand` preservation and deferred ancestor `call_on_close` execution until after the leaf exits; not explicitly called out in R4.
9. **`click-union-param-type` — `test_r5_call_on_close_and_with_resource_lifo_rollback_and_parent` (Type b, MEDIUM-LOW):** Asserts strict interleaved LIFO unwinding across `with_resource` and `call_on_close` on the shared `Context` exit stack; R5 mentions LIFO but doesn't explicitly state they must be interleaved on one stack.
10. **`click-prompt-auto-strip-whitespace` — `test_r2_auto_strip_strips_unicode_and_control_whitespace` (Type a, MEDIUM-LOW):** Monkeypatches `click.termui.visible_prompt_func` directly, assuming `click.prompt` continues to invoke that module attribute at call time rather than importing or wrapping it differently.

*(Untested sub-clauses noted as Type c, low solver-failure risk: `allow_interspersed_args=True` in `click-response-file-expansion` R8; `dir_okay=True` metavar in `click-path-extension-metavar` R4; non-chained `to_info_dict()` in `click-transactional-chain-rollback` R1.)*

DONE
