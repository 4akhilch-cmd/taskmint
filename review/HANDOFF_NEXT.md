# Handoff (5 Dec ~19:40 IST). Deadline 6 Dec 23:55 IST. Do NOT submit or make the repo public without the user.

State at 2d04c29 (pushed):
- Verifier = SEALED EXPECTATIONS (taskmint/seal.py + grader.judge). Every hidden assert with a literal is
  rewritten to `_tm.obs(site, values)`; expectations live in root-only tests/sealed.json; root judge requires
  pytest pass + every check + same site sequence as the reference. 257/271 asserts sealed, 151/155 tests have a
  sealed check. seal check: 69/69 (task, solution) pairs grade identically sealed vs plain.
- CI run 47517744921 (a44922d): 5/5 PASS, 95/95 probe runs at 0.0 incl. two new sealed forgers
  (inproc_sealed_passthrough, inproc_sealed_obs_forge). Imported + merged (validate.merge_results()).
  Note: import_ci does not merge; run `python -c "from taskmint.validate import merge_results; merge_results()"`.
- Docs rewritten for the sealed design; CLAIMS_AUDIT_R8 wrong/stale items fixed (pipe = exactly one message,
  reward formula with floor, difficulty wording, selfsolve runs disclosed, sabotage = regression check).
- Factory: symbol edits (`{"symbol": "Group.__init__", "mode": "replace|insert_after|insert_before"}`) because
  hard runs died on search/replace misses; a hung test suite is now repair feedback (was a crash).
- Factory tests: 45 pass.

In flight:
- Hard run ag8: 8 multi-module candidates from AG HARD_R7 (work/runs/ag8/candidates.json) ->
  `python -m taskmint generate --difficulty hard --candidates-from ag8 --seed ag8 --n 8 --out work/hard-out`
  log: logs/hard-ag8.log. OpenRouter free daily cap hit -> DeepSeek v4 pro. Accepted tasks land in
  work/hard-out; then: seal build/check, copy to tasks/, push, CI, calibrate.
- AG2 (PID 7292): REDTEAM_R9 on the sealed verifier -> ui/review-pack/review/REDTEAM_R9.md.
- fairness re-run (background) -> evidence/test_fairness.json; then report + claims.
- AG main account quota resets 20:23 IST (Neon + Hydrogen). Pending there: hard-ideas candidates
  (C:\dev\innodata\hard-ideas\BRIEF.md), carbon-1 calibration (C:\dev\innodata\cal\carbon-1, 3 of 5 tasks done).

With the user: deck, video, Hack2skill form. Never enable AI Credit overages.
