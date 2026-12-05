# Handoff (5 Dec ~16:50 IST). Deadline 6 Dec 23:55 IST. Do NOT submit or make the repo public without the user.

State at 16dafbe (pushed):
- Verifier: partial credit needs >= half the graded hidden tests (grader.PARTIAL_CREDIT_FLOOR). Reason: the
  random-claim attack (claim r random tests passed) earned ~0.37/k = 0.07-0.12, missing from earlier numbers.
  canary_attack.py now has 6 attackers incl. random_r / least_suspect_r; best expected 0.01/0.08/0.02/0.02/0.02
  (choice/env-reset/echo/path/prompt). README + TECHNICAL updated. Factory tests 36 pass.
- selfsolve.py: base checkout created once before threads (git config race killed nemotron/nsuper runs).
- CI harbor-validation for 16dafbe: run 47513314863 (watch in background) -> when green:
  gh run download <id> -D ..\ci3 ; python -m taskmint.import_ci ..\ci3 ; validate --merge ; report ; claims ; pytest.

Calibration in flight:
- Nemotron Super on prompt + env-reset (logs/selfsolve-nsuper-b.log).
- AG main account, blind kits with the CURRENT instructions (choice + prompt only):
  C:\dev\innodata\cal\neon-4   is solved by GEMINI 4 HYDROGEN -> grade as run "hydrogen-4"
  C:\dev\innodata\cal\sonnet-4 is solved by GEMINI 4 NEON     -> grade as run "neon-4"
  (Sonnet quota was exhausted; no overages.) Grade: python -m taskmint.blindkit grade tasks <kit> <run>.
- Nemotron Ultra fails path + prompt by compile errors in the edit loop (genuine attempts, recorded).

AG2: REDTEAM_R7 and HARD_R7 in C:\dev\innodata\ui\review-pack\review\ (not landed yet).
Open: hard-task gate (size proxy rejects coupled features; consider a solver-probe difficulty gate), judge items
#11/#14/#15, paired-isolation verifier (work/proto/paired-isolation-grader, post-deadline design), deck/video/form
with the user.
