# Brief: round-6 ideation, find and prototype what would make TaskMint win first place

You are a senior engineer + ML-evaluation researcher joining TaskMint (Innodata AI Hackathon, Track 1: a factory
that generates verified feature-implementation tasks for coding agents, packaged for Harbor 0.25).
Deadline: 6 Dec 2026 23:55 IST. Judges: Innodata (a data vendor that sells evaluation/training data to AI labs).

## Read first (all in C:\dev\innodata\taskmint)
README.md, TECHNICAL.md, review/LANDSCAPE.md (competitors + research, with a ranked roadmap),
review/CRITIQUE_R5.md (latest red-team), taskmint/ (pipeline.py, stages.py, grader.py, validate.py,
fairness.py, claims.py, repo.py), prompts/, one task end to end (tasks/click-choice-normalization-hint/),
evidence/ (validation_matrix.json, mutation/, calibration/, test_fairness.json, funnel.json).

## Your job
1. Think hard, as a judge from Innodata would: what is missing, weak, unconvincing or overclaimed? What would a
   lab buying these tasks ask for (throughput, cost per task, diversity, difficulty control, licence, audit trail,
   contamination, reproducibility, ease of adding a new repo)? Use the research in LANDSCAPE.md and anything you
   know (FeatureBench, SWE-smith, SWE-rebench, harden-v0 hacker-fixer loops, UTBoost, IRT difficulty, Ambig-SWE).
2. Produce at least 15 concrete improvement ideas. For each: what, why it matters to the judges, how to build it
   in this codebase (files/functions), effort in hours, risk, and how we would PROVE it works (evidence file).
3. Rank them by (judge impact) / (effort) for the time left. Mark the top 5.
4. Prototype the top 2-3 that are buildable in a few hours, ONLY under work/proto/<idea-name>/ (new files; copy
   modules there if you need to change them). Each prototype gets a README.md with how to run it and real output
   you got from running it. Do not stop at a design: run it.
5. Write everything to review/IDEAS_R6.md (ranked table first, then details, then prototype results).

## Rules
- Do NOT edit anything outside work/proto/ and review/IDEAS_R6.md. Other agents are editing taskmint/canary.py,
  taskmint/grader.py, factory_tests/ and the dashboard right now; tasks/ must stay untouched.
- Do not commit, push, or call paid APIs. Models are available via `python -m taskmint ...` only if you need them;
  prefer deterministic prototypes.
- Be honest: if an idea is weak or already done, say so. No marketing language.
