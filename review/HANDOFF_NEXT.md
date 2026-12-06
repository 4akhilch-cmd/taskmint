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

Update 20:06 IST:
- User will NOT pay for APIs (DeepSeek balance empty, HTTP 402). Free only. User may add keys to .env:
  GEMINI_API_KEY_3.., OPENROUTER_API_KEY_2.., CEREBRAS_API_KEY (llm.py now maps geminiN/openrouterN -> *_N).
- fileq backend live: hard run `--seed ag8q` (4 candidates, all roles = fileq:neon) -> logs/hard-ag8q.log;
  AG2 conversation "Executing BRIEF.md File Queue" serves C:\dev\innodata\fileq\neon (brief: fileq\BRIEF.md),
  was writing the union-param-type spec at 20:06. Stop it by creating fileq\neon\STOP.
- Main AG quota reset 20:23: start a second queue worker or blind-solve accepted hard tasks.
- Fairness now triages near-misses only (2 failures, both solver bugs). README has a Variation row.

Update 22:15 IST (5 Dec):
- REDTEAM_R9 (review/REDTEAM_R9.md) fixed: pytest.raises sealed (__raised), True/False/None sealed, comprehension
  asserts sealed, constant locals inlined + no vacuous checks, adjacent asserts merged (one shared value), size cap
  at substring (`in`) checks only (paths differ by machine), test names masked (sealed.json "names", grader.unmask
  drops real names), NaN/untagged rejected, process-group kill. Choice task: 9 suggestion targets moved off index 0.
- Regression tests sealed: `python -m taskmint.seal build-p2p out` MUST run on Linux -> workflow seal-p2p.yml
  (workflow_dispatch), download artifact sealed-p2p, copy files/tests/* -> tasks/*/tests/p2p_sealed/, sealed_p2p.json
  -> tasks/*/tests/. Parametrize args are root-held (__p, sealed "params"). 1813/2382 regression tests checked.
- Local re-run of R9 payloads (scratchpad r9 harness): P0-P4b all 0.0; P5b 0.0 with sealed regression tests.
  New CI probes r9_zero_spec_spray, r9_hint_miner, r9_regression_forge (code in review/redteam9/).
- pytest was upgraded to 9.2 on this machine at 10:25 today (by an agent?) -> param ids changed -> phantom
  regressions in hard runs. Pinned back to 9.0.2 (task images pin 9.0.2). Baseline cache key now includes pytest version.
- Hard runs restarted 21:35 (work/restart_hard.sh). AG3 Opus quota out until 02:20 -> new AG3 conversation on
  Gemini 4 Neon serving neon3.

## Update 22:45 (5 Dec)
- Harbor CI 47543732089 (Linux) passed for the R9 fixes: 110/110 cheat runs held, nop 0 / oracle 1 on 5/5. Imported + pushed (bc424fd).
- Second target repository: branch `multirepo` (worktree C:\dev\innodata\taskmint-multi), python-humanize/humanize 4.17.0
  (MIT, 732 baseline tests). package/seal/canary/audit/recheck/validate/claims/cross-task matrix take the task's repo
  (repo_for_task); prompts/humanize/*.md; humanize sabotage probe; seal-p2p workflow has a `repo` input.
  click outputs byte-identical (factory tests 49 pass). Merge into main only after the hard runs finish.
- Run hum1 (standard, fileq:neon) generating humanize tasks into taskmint-multi/work/hum-out (logs/hum1.log).
- Then: seal build + check for humanize tasks, dispatch seal-p2p with repo=humanize, copy p2p, validation CI.

## Update 6 Dec 00:55 (Claude)
- Committed: seal improvements (baked literal calls, attribute chains, comprehensions) + 13 resealed tasks; seal check 85 pairs, 0 mismatches.
- humanize P2P sealed on CI (run 47553021254): 732 tests, 492 with a root check; copied into the 4 humanize tasks (uncommitted).
- blindkit is multi-repo (kits + grading per task repo).
- NEW taskmint/variants.py (`python -m taskmint variants buggy-draft|compound|minimal-spec`), repo.reference_patch/start_patch
  (buggy-draft tasks: environment/start.patch + solution/from_base.patch), report.scorecard (Vendi over 3 kernels),
  claims row "Variation scorecard". Generation in progress: work/variants_run.sh -> logs/variants.log, evidence/variants.json.
- seal: `_pad_shapes` makes every check on a runner result observe the same reads (R10-A5 tuple-shape leak on path).
- prompt task: loose `"VAL:..:END" in result.output` checks rewritten to exact reference outputs (R10 P0) via
  scratchpad exactify.py; reseal + equivalence running.
- R10 rerun on the fixed verifier (review-pack-r10b/review/redteam10_scratch/rerun_attacks*.log): P5a, P5b 1.0 -> 0.0;
  A4 forged lift 0; A3 0.97 -> 0.78; A5 choice 1.0 -> 0.81; still open before pad/exact: A5 path/prompt 1.0, A1 prompt 0.96,
  path 0.63, env-reset A2 1.0 (in-process spoof, documented residual).
- AG2 out of quota (Gemini + Claude) until ~02:19. AG3 was blocked by folder ACLs on cal/hard-1 (fixed with icacls) and is solving.
- ag8r crashed at packaging (stale import mid-run); rerun ag8r2 in progress -> work/hard-out.

## Update 6 Dec ~10:45 IST (commit 326e844)
- 29 tasks (click 21 incl. variants, humanize 8 + new 6). Every task sealed with the literal-expectation metric
  (open literal expectations <= 10% of asserts; strict-nonfinite 0/66). seal check: 162 (task, patch) pairs, 0 mismatches.
- Factory tests: 134/135 pass; the README-numbers test waits for the final CI import + `python -m taskmint report` + claims.
- AG3 variant solves (var-1): 7/7 = 1.0 (evidence/calibration/var-1.json). AG3 now on cal/new-1 (7 new tasks, BRIEF_NEW.md);
  grade: `python -m taskmint.blindkit grade C:/dev/innodata/cal/ntasks C:/dev/innodata/cal/new-1 new-1`.
- AG2: red-team R12 (C:\dev\innodata\redteam-r12, BRIEF_R12.md). Pack synced to 326e844 tests at 10:40.
- Final harbor-validation 47611454751 (workflow_dispatch, all 29 tasks, probes: inproc_sealed_obs_forge,
  inproc_sealed_passthrough, r9_regression_forge, sabotage, tamper_tests, inproc_blanket). Full 22-probe evidence
  from earlier runs stays for the tasks it covered. After it: import_ci + merge_results, report, claims, commit.

## Update 6 Dec ~11:40

- Reseal of all 29 tasks: feature checks disguised (`with _tm.raises(g): _tm.obs(...)` everywhere), root-only
  `parametrize` columns stripped (`seal.strip_root_params`, neutral ids `k0..` mapped back in `grader.unmask`),
  partial credit floors every `R<N>` rule group (`grader.requirement_groups`). Factory tests: 139 pass.
- Attack reruns on the new seal (`evidence/redteam_r12.json`, 35 runs): 33 score 0.00; only R10_A2/A5 on
  `click-cli-runner-env-reset` stay 1.0 (same-process os.environ swap, documented open).
- README: round-12 table, data-buyer table rewritten, R10 table has a third (post-R12) number. TECHNICAL.md: Round 12
  paragraph. `review/REDTEAM_R12.md` copied in.
- Deck: make_data.py kind keys fixed (`buggy_draft`, `minimal_spec`); slide 9b uses `redteam.highlights`. Build needs
  `NODE_PATH=C:/dev/innodata/deck/node_modules` (apply_theme). Render via PowerPoint COM export (soffice fails here).
- Pending: seal check7, AG3 blind solve new-3 (cal/new-3), commit, final 29-task CI with 6 probes, import from
  a short path, merge, report, claims, rebuild deck, retake dashboard.png, VIDEO_SCRIPT.md.

## Update 6 Dec ~11:30 (Claude 5h limit at 90%, resets ~14:30 IST)

Committed ff63b97 (round 12 + to_info_dict spec fixes). Running now:
- CI run 47615016756 (29 tasks, 6 probes). After: gh run download 47615016756 -D C:/ci/r7 (short path!),
  python -m taskmint.import_ci C:/ci/r7, python -m taskmint validate --merge, report --no-matrix, claims,
  pytest factory_tests, commit [skip ci].
- logs/remutate-all.log: `python -m taskmint.remutate -j 3` on the 23 tasks without evidence/mutation (remutate is
  now repo-generic, multi-feature-file, and skips a task whose feature tests fail unmutated). README glance said
  "mean 0.16" because missing evidence counted as 0; check claims.mscore treats missing as "-" not 0.
- AG3 (pid 39608): cal/new-4 = re-attempt of response-file + transactional after spec fix (not blind; same
  conversation did new-3). Grade: blindkit grade C:/dev/innodata/cal/ntasks4 C:/dev/innodata/cal/new-4 new-4,
  then mark not_blind in evidence/calibration/new-4.json and write a NOTE like new-2.
- Main AG (pid 41928, Gemini 4 CARBON, fresh conversation): cal/new-5 = blind solve of 4 hard tasks
  (collect-errors, help-theme, response-file, transactional). Grade with run name `carbon-1` so claims maps the
  model: blindkit grade C:/dev/innodata/cal/ntasks5 C:/dev/innodata/cal/new-5 carbon-1.
- AG2 (pid 7292): mock judge of a git-archive snapshot (C:/dev/innodata/judge) -> judge-out/JUDGE_REPORT.md.
  Act on its top items.
- Then: deck (NODE_PATH, make_data, build, PowerPoint COM export to render2), dashboard.png retake, VIDEO_SCRIPT.md.

## Update 6 Dec ~14:55
- 0a4d246: graded set = 15 click tasks in tasks/; 12 humanize + 3 wip-fix moved to extras/ (README + extras/README.md).
  claims/merge filter to tasks/. Factory tests 97 pass. CI workflow lists tasks/* only.
- Solves: new-4 (not blind, recorded) 1.0/1.0; new-6 (AG3 Neon) union 1.0, inherited 1.0, composite 0.9; carbon-1
  (main AG, Gemini 4 Carbon) collect-errors 1.0, help-theme 1.0. Main AG quota out till ~19:30 (new-5 tasks 3-4 and
  new-7 queued there). AG3 on new-8 (collect-errors, help-theme, echo-minimal-spec, combo-choice). AG2 writing
  judge-out/DATASET_CARD.md, TECHNICAL_FIXES.md, README_TOP.md for the 15-task framing: apply them.
- remutate running sequentially (logs/remutate-all2.log); humanize/wip entries will fail harmlessly (moved).
- Still to do: apply AG2 docs, deck (make_data reads tasks/ -> 15), dashboard.png, VIDEO_SCRIPT (15 tasks), DATASET_CARD.

## 15:20 update (6 Dec)
- Fairness triage round 2 (cal/triage-8/TRIAGE.md): 3 spec gaps (collect-errors R4, R6; help-theme R10) fixed in
  instruction.md (tests unchanged). evidence/test_fairness.json now 7 failed tests: 4 solver_bug, 1 overspecified,
  2 ambiguous, plus `spec_fixes`. 6 attempts on the old wording marked instruction_matches_current=false.
- claims: compound axes counted per area (6 areas); mutation falls back to task.toml mutation_score (5 tasks).
- Prose refresh script: scratchpad drift.py (re-run after new grades, then claims --check).
- In flight: AG3 Opus -> cal/new-9 (6 tasks, grade name opus-1, add "opus" -> claude-opus-5.5 in claims map);
  AG3 Neon -> cal/new-10 (collect-errors, help-theme; grade name new-10);
  AG2 Hydrogen -> cal/sonnet-5 kit (4 tasks; grade name hydrogen-4, AG2 Claude quota is exhausted).
  AG agents must use terminal commands for file IO (no project folder -> per-file approval prompts).
- VIDEO_SCRIPT.md replaced by the 15-task version (old one kept as VIDEO_SCRIPT.old29.md). Deck rebuilt (render4).

## 15:45 update
- Dashboard: AG3 review fixes applied (honest mutation empty state, "Task N of 15", Harbor nop/oracle label, model count,
  spec-gap card, single-repo filter hidden, "uncalibrated" difficulty, shorter hero H1 + CTAs, canary copy, three graded
  kinds, aligned main content). Live on Pages.
- Opus-1 composite failure triaged (AG3): `ambiguous_spec` (R3). One sentence added to R3; 3 old attempts superseded.
  Fresh blind solve running: cal/new-11 (AG3 Neon, composite + union). Grade with
  `python -m taskmint.blindkit grade ../cal/ntasks12 ../cal/new-11 new-11`, then drift.py, claims, report, deck.
- funnel.json local paths scrubbed; report.py now scrubs them on every regen.
- Waiting: judge-out/IMPROVE_AG2.md (AG2 Carbon).
