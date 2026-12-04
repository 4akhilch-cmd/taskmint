# Review: click-choice-normalization-hint

Files reviewed: `instruction.md`, `solution/solution.patch`, `tests/feature/test_feature_choice_normalization_hint.py` (23 tests), `tests/fail_to_pass.json` (23 ids, matches the file), `task.toml`, `environment/Dockerfile`. I checked upstream behaviour against the installed click 8.5.0 (`types.py`, `exceptions.py`). I ran the reference Levenshtein function on every test input; the results are in `scratch/probe.py` output.

## 1. Spec completeness (most important)

This is the most precisely specified task so far. The algorithm (Levenshtein, unit costs, no transpositions), the threshold, the tie rule and the exact suffix are all stated. Gaps:

| # | Test line(s) | What the spec is missing |
|---|---|---|
| 1 | `test_r6_case_insensitive_suggestion_uses_normalized_choice`: `assert msg == "'FOOO' is not one of 'foo', 'bar'. Did you mean 'foo'?"` | This relies on the **existing** behaviour that, with `case_sensitive=False`, the choice list in the message is case-folded (`'foo', 'bar'`, not `'Foo', 'Bar'`). R6 points at it ("the same normalized choice strings that appear in the existing invalid-choice list"), but most agents won't know the existing list is lowercased. It's derivable by running the code, so this is a minor issue. |
| 2 | `test_r3_single_choice_distance_two`: `"'hxllo' is not 'hello'. Did you mean 'hello'?"` | This depends on the existing `ngettext` **singular** form (`is not 'hello'`, not `is not one of`). R3 says "original message followed by…", which covers it. Fine. |
| 3 | (untested) | The quoting of the suggestion isn't specified. R3 says `Did you mean '<normalized choice>'?` with literal single quotes, but the reference uses `{suggested!r}`. For a choice containing `'` the two differ: `repr("it's")` is `"it's"` (double quotes). The existing list already uses `repr` (`'its' is not one of "it's", 'x'.`, which I verified). The spec should say "rendered with `repr()`, like the choice list". |
| 4 | (untested) | Duplicate normalized choices aren't covered. `Choice(["a", "A"], case_sensitive=False)` normalizes to two equal `'a'` entries. Under the reference they "tie" and nothing is suggested, even though the suggestion would be the same string. The spec should say whether ties are counted over distinct strings. |
| 5 | (untested) | `ctx.token_normalize_func`: `_normalized_mapping(ctx)` applies it, but every test passes `ctx=None` or a context without a normalize func. The spec says "normalized" without saying it includes `token_normalize_func`. |
| 6 | (untested) | Enum and non-`str` choices (`Choice(MyEnum)`, `Choice([1, 2])`). `normalize_choice` uses `enum.name` / `str()`. Not specified or tested. |

No hidden exact strings beyond what the spec quotes. The method-level tests use the public `get_invalid_choice_message` (added in 8.2).

## 2. Solution leakage

Low. The spec states *what* to compute (Levenshtein with given costs, threshold, tie rule), which is necessary for exact-output tests. It doesn't name the private helper `_levenshtein_edit_distance` or say where to put it. Naming the public `get_invalid_choice_message` is fair because the tests call it.

## 3. Alternative-solution fairness

Good. Every assertion goes through the public method or a `CliRunner` invocation. These would all pass:
- appending the suffix inside `convert()`/`fail()` *as well as* in `get_invalid_choice_message`,
- any correct Levenshtein implementation (recursive, full matrix, `functools.lru_cache`).

One trap: an agent that reuses click's existing `difflib.get_close_matches` (used in `exceptions.py` L255/L291 for `NoSuchOption`/`NoSuchCommand`) would fail. That's a deliberate spec decision (Levenshtein is specified), so it's fair. The spec should still say up front that `difflib` must not be used, because using it is what a maintainer would actually do.

## 4. Realism

- Not in click. The installed 8.5.0 has "Did you mean" only for unknown options and commands (`exceptions.py` L29–30, using `difflib`), not for `Choice` values.
- It is a feature, not a bug fix.
- A maintainer would plausibly accept the idea: many users have asked for typo suggestions on choices. They would push back on the details:
  - **Consistency.** Option/command suggestions use `difflib.get_close_matches` and the wording `"Did you mean {possibility}?"`. A second, hand-rolled Levenshtein with a different threshold model is unlikely to be merged.
  - **i18n regression.** The reference appends `f" Did you mean {suggested!r}?"` without `_()`, so the new text can't be translated. Every other user-facing string in `types.py` goes through `gettext`.
  - **Wrong version directive.** The patch adds `.. versionchanged:: 8.5.1` to a release that already shipped. It should be the next minor (8.6.0).
- `task.toml` says `task_type = "behaviour_change"`, but the feature is opt-in (`suggest=False` by default), so it is additive. The folder name `choice-normalization-hint` doesn't describe the feature (typo suggestion).

## 5. Test strength (wrong implementations that would pass)

1. **Off-by-one threshold is not caught.** I computed every positive test with the reference Levenshtein. **All 9 suggestion-positive inputs are at distance 1**: `develp`, `fooo`, `fo`, `alph`, `alpa`, `develp` (3-choice), `DEVELP`, `FOOO`, `hxllo`. Two tests are named "distance_two" (`test_r3_distance_two_suggestion` with `'alpa'`→`'alpha'`, and `test_r3_single_choice_distance_two` with `'hxllo'`→`'hello'`), but both are actually distance **1**. An implementation using `min_distance <= 1` (or `< 2`) passes all 23 tests. The only distance-2 cases (`abxy`, `bac`) are ties, so they expect no suggestion either way.
2. **Wrong tie rule above the threshold.** Nothing tests a unique minimum at distance 2 alongside another choice at distance 2+k.
3. **Not using repr for the suggestion.** `f" Did you mean '{s}'?"` passes all tests, because no choice contains a quote.
4. **Ignoring `token_normalize_func`** passes.
5. `test_r6_case_insensitive_suggestion_uses_normalized_choice` has dead code. Lines 122–123 compute `msg` for `'FOO'`, then immediately overwrite it. A `'FOO'` input normalizes to `'foo'`, which is a *valid* choice, so it doesn't belong in an invalid-message test anyway.
6. On the plus side, `test_r2_transposition_not_used` (`bac` vs `abc`/`acb`: Levenshtein 2/2, tie) does catch Damerau/OSA implementations, which would give `abc` = 1 and suggest it.

## 6. Verdict: **FIX**. Score **7/10**

Proposed edits:

**instruction.md**
- R3: replace `Did you mean '<normalized choice>'?` with *"`Did you mean {choice!r}?`, where `{choice}` is the normalized choice, rendered with `repr()` exactly like the entries of the existing choice list."*
- R4: add *"Ties are evaluated over the distinct normalized choice strings; if all minimal-distance choices normalize to the same string, that string is suggested."* Or explicitly say duplicates count as a tie. Then update the patch to match.
- R6: add *"Normalization is the same as `Choice.normalize_choice(value, ctx)`, including case folding when `case_sensitive=False` and `ctx.token_normalize_func` when a context is given."*
- Add a constraint: *"Do not use `difflib`; use the exact Levenshtein definition in R2."*
- Add: *"The appended text must be translatable (wrapped in Click's `_()` gettext helper)."*

**solution.patch**: use `_(" Did you mean {choice!r}?").format(choice=suggested)`, and change `versionchanged:: 8.5.1` to the next unreleased version.

**tests**
- Add true distance-2 positives:
  ```python
  def test_r3_true_distance_two_suggests():
      c = click.Choice(["alpha", "omega"], suggest=True)
      assert c.get_invalid_choice_message("alxa", ctx=None).endswith(" Did you mean 'alpha'?")
      # alxa->alpha: substitute x->p, insert h = 2; alxa->omega = 4

  def test_r3_unique_min_at_two_with_runner_up():
      c = click.Choice(["abcdef", "abxxxx"], suggest=True)
      assert c.get_invalid_choice_message("abcdxy", ctx=None).endswith(" Did you mean 'abcdef'?")
      # abcdef: 2, abxxxx: 3 (verified with the reference algorithm)
  ```
- Rename `test_r3_distance_two_suggestion` to `test_r3_distance_one_insertion_suggests` and `test_r3_single_choice_distance_two` to `test_r3_single_choice_distance_one`. Delete the dead lines 122–123.
- Add a quote-containing choice test: `Choice(["it's", "xyz"], suggest=True)` with input `"its"` expects the suffix ` Did you mean "it's"?`.
- Add a `token_normalize_func` test via `click.Context(cmd, token_normalize_func=str.lower)`.
- Fix `task.toml` (`task_type = "additive"`), and rename the folder or task to `click-choice-suggest-close-match`.
