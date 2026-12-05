# Handoff: what is left (5 Dec 2026)

Deadline: 6 Dec 23:55 IST. Do NOT submit or make the repo public without the owner.
Commit trailer for this repo: `Co-Authored-By: <model> <noreply@...>` (tools must be declared).

## State
- Pushed: commit "Verifier: random unmarked canaries..." -> CI run 47487676147 (harbor-validation).
- NOT yet committed (local): README.md, TECHNICAL.md, LICENSE, .env.example, .gitignore,
  factory_tests/, .github/workflows/checks.yml, dashboard/app.js, taskmint/{claims,report,audit,blindkit,
  llm,mutate,remutate,pipeline,recheck}.py, tasks/*/task.toml (metadata + mutation scores).
- Local mutation re-run may still be writing evidence/mutation/*.json and task.toml.

## Steps
1. Check CI: `gh run view 47487676147`. If any task fails, read
   evidence/harbor/<task>/oracle/**/verifier/test-stdout.txt from the artifact
   (`gh run download 47487676147 -n validation-<task>`). oracle must be 1.0, nop and all 16 probes 0.0.
2. When green: `gh run download 47487676147 -n validation-matrix -D evidence/` and download every
   `validation-<task>` artifact; copy each task's `tasks/<task>/tests/*.json` (recalibrated F2P/P2P,
   Linux-pruned canary.json) over the local ones. Put evidence/validation/<task>.json in place, then
   `python -m taskmint validate --merge`.
3. Refresh raw logs in evidence/harbor-logs/<task>/{nop,oracle,<probe>}/ (grading.json, reward.txt, test-stdout.txt).
4. `python -m taskmint report` then `python -m taskmint.claims` then
   `python -m pytest factory_tests -q -p no:cacheprovider` (all must pass).
5. Update P2P count in task.toml (pass_to_pass_count = len(pass_to_pass.json)).
6. Deck: C:\dev\innodata\deck (make_data.py + build.js), re-screenshot dashboard; slide text still says
   tamper/sabotage and "$1.82 ... $0": reword to API spend only.
7. Commit + push; check factory-checks workflow is green.
8. Optional (legacy before/after column): run workflow_dispatch with legacy=true.
9. Video link goes in README "Walkthrough video" and deck slide 12 (owner records it).
