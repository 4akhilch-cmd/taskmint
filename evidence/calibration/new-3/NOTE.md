# new-3: blind solves that found two spec bugs

Gemini 4 Neon (Antigravity), instruction only. `humanize-scoped-locale-context-manager`: 1.0 (14/14, 0 regressions).

`click-response-file-expansion` and `click-transactional-chain-rollback` both scored 0.0 with every hidden feature
test passing (22/22 and 24/24). The cause was the specs, not the solver: they said the new `to_info_dict()` keys
were added always ("for every group (chained or not)"), while click's existing `tests/test_info_dict.py` compares
whole dictionaries and the reference adds the keys only when response files are configured / the group is
chained. Following the spec broke 1 and 2 regression tests, which zeroes the reward. The solver quoted both
conflicts in its notes. Both instructions now state the conditional rule (hidden tests unchanged; they only check
the configured / chained cases). Run new-4 re-attempts the two tasks from the revised specs.
