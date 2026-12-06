# new-2: re-attempt after a spec fix

`humanize-strict-nonfinite-number-validation` scored 0.9024 in run new-1: 4 hidden tests checked objects that only
define `__float__` (a custom class, `fractions.Fraction`), a rule the instruction did not state. R3 and R6 were
amended to state it. The same agent conversation (Gemini 4 Neon, Antigravity) then implemented the task again in a
fresh checkout from the revised TASK.md only: 1.0 (41/41, 0 regressions). It is not a blind solve, because that
conversation had already attempted the task once; it shows that the revised spec is sufficient, not that it is
unambiguous to a newcomer.
