# Brief: deep market + research sweep, steal the best ideas, make TaskMint the obvious #1

Use your FULL capabilities: think long, browse the web extensively, open GitHub repos and read their code and
READMEs, read papers, LinkedIn/X posts, company pages, blog posts, leaderboards, Hugging Face datasets. Do not
stop at the first page of results. Aim for 30+ distinct sources. Verify claims by opening the primary source.

## What TaskMint is (read the pack first)
A factory that GENERATES new, verified feature-implementation tasks for coding agents from a real repository
(pallets/click), packaged for Harbor 0.25 (Innodata AI Hackathon, Track 1; judges are Innodata, a data vendor
selling evaluation/RL data to AI labs; deadline 6 Dec 2026 23:55 IST). Pipeline: ideate -> novelty gate ->
spec -> reference implementation -> hidden tests -> arbitration -> mutation testing -> upstream gate -> audit
-> package -> Harbor validation in Docker (nop/oracle/cheat battery) -> multi-model solve calibration ->
solver-failure triage. Hardened separate-container verifier with randomized canary tests.
Read: README.md, TECHNICAL.md, LANDSCAPE.md (what we already know about competitors), one task folder.

## Your focus
RESEARCH + BUILD. Papers and technical blogs from 2025-2026 on: generating coding tasks/environments, verifier
hardening and reward hacking, test adequacy (mutation testing, UTBoost, STING), spec ambiguity, difficulty
calibration (IRT, mid-range filtering), contamination, task diversity metrics, multi-repo generalisation,
LLM-as-judge for task quality. Then PROTOTYPE the 2 best ideas you found that are buildable in a few hours,
under work/proto/<idea>/ (run them on our real tasks and record the real output in a README there).
Do not edit taskmint/, tasks/, factory_tests/ or dashboard/ (other agents are working there).

## For every project / product / paper you find
- What it does, scale, who is behind it, link (primary source).
- Its 2-3 best ideas that TaskMint does NOT have yet, and exactly how we would adapt one into TaskMint
  (which stage of our pipeline, what new file or check, what evidence it would produce).
- Anything they do worse than us (so we can say it in the pitch, with evidence).

## Deliverable
Write review/RESEARCH_R6.md with:
1. A table of every source (name, type, link, one-line takeaway).
2. TOP 10 ideas to adopt, ranked by (impact on judges) / (effort in hours), each with: the source it comes from,
   the concrete design for OUR codebase, effort, risk, and how we would prove it works.
3. "Pitch ammunition": 5-10 one-line, sourced, verifiable comparisons (e.g. "X audits found 30% of SWE-Bench
   Pro tasks broken; every TaskMint rule has a graded test, checked in CI").
4. Gaps where we are honestly behind and the cheapest credible way to close each.
Be concrete and honest. No marketing fluff, no invented numbers: every number needs a link.
Do not edit any project file other than review/RESEARCH_R6.md.
