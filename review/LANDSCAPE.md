# Landscape: who else builds coding tasks for agents, and where TaskMint stands

Research date: 5 Dec 2026. Figures are as reported by each source (mostly arXiv preprints and vendor pages),
not re-measured by us.

## 1. Similar projects

### Academic task factories (closest to what we build)

| Project | How tasks are made | Scale | Weakness we can point at |
|---|---|---|---|
| **SWE-smith** | injects synthetic bugs into 128 Python repos, keeps those that break tests | ~50k tasks | bug-fix only, artificial bugs |
| **SWE-rebench / V2** | mines real merged PRs continuously, decontaminates by date | 21k (Python), 32k (20 langs) | bug-fix/issue tasks; tests = whatever the PR shipped |
| **R2E-Gym** | commits + generated tests + back-translated issue text | ~8k | tests generated, weak verification of the tests themselves |
| **SWE-Next / SWE-Nexus (2026)** | execution-grounded synthesis; tasks composed from test execution | 600 tasks / 105 repos (Nexus) | mined from history, so the solution exists in public git |
| **FeatureBench (ICLR 2026)** | feature tasks found by tracing tests through a dependency graph across PRs | 200 eval tasks, 3,825 envs, 24 repos | features are historical: upstream already has them |
| **FeatBench** | realistic NL feature requests, no code hints | evolving, refreshed every ~6 months | historical PRs again |
| **FEA-Bench / NoCode-bench** | PRs that add functions; spec from PR text or doc changes | 1,401 / ~600 | hints leak the signatures |

Key numbers: on feature work agents score far lower than on SWE-bench Verified (FeatureBench: Claude Opus 4.5
11.0% vs 74.4% on Verified; FeatBench best 29.9%). Feature implementation is the hard, under-served category.

### Commercial (the market Innodata itself sells into)

Scale AI (SWE-Bench Pro: 1,865 human-verified tasks, copyleft + private repos), Datacurve (coding-specialist
RL environments), Mercor, Turing, Surge AI, Mechanize, Fleet, HUD, Prime Intellect, Patronus. These sell
**human-built or human-verified** environments to frontier labs. Quality is their selling point, and it is also
where audits hurt them: Epoch AI rates SWE-Bench Pro "flawed", citing audits that estimate 30%+ of its tasks are
broken, mostly **requirements that are never tested**.

### Verifier security / reward hacking

* **Hacker-fixer loops** (Zhong & Segal, Jun 2026, `few-sh/harden-v0`): 323 of 1,968 tasks (16%) across five
  terminal-agent benchmarks were hackable by frontier models from the task text alone. An automated loop (hacker
  agent, fixer agent, solver agent) patches verifiers until exploits stop.
* **EvilGenie**, **ImpossibleBench**: Codex and Claude Code observed hard-coding tests and editing test files.
  ImpossibleBench makes tests deliberately wrong so any pass = cheating (the same idea as our canaries).

### Test quality

* **UTBoost** (ACL 2025): SWE-bench tests are often too weak. 15.7% of "passing" patches on Verified were wrong;
  24% of leaderboard entries changed. **STING (2026)** argues for mutation-based gap detection.
* **Overspecified tests** (Nov 2026): judges flag 23% of SWE-bench Verified and 35% of SWE-Bench Pro tasks as
  testing details the spec never states.
* **Ambig-SWE**: agents rarely ask for clarification. Underspecified specs silently become noise.

### Difficulty

* **Agent psychometrics / IRT** (ICLR 2026 workshop) and **mid-range filtering** (2026): tasks with a 30-70%
  solve rate carry the most information. Tasks every model solves (like ours today) only show "the floor".

## 2. Where TaskMint is different

| Industry problem (source) | TaskMint mechanism | Evidence |
|---|---|---|
| Mined tasks: the answer is in public git history (all mining factories) | **forward-generated features**: base commit image holds one commit; the hidden tests are run against upstream `main` and must fail there | `evidence/recheck/*: upstream_passing = 0` |
| Weak tests let wrong patches pass (UTBoost) | **mutation-scored hidden tests**, strengthened until mutants die; score 0.89-1.00 | `evidence/mutation/` |
| Requirements never tested: main defect in SWE-Bench Pro audits (Epoch) | **requirement-coverage gate**: every rule Rn needs a graded `test_rN_*` | `evidence/recheck/*: requirements` |
| Tests check unstated details (overspecified-tests paper) | audit critic + independent solvers from 3 model families; every solver failure is triaged | `evidence/calibration/`, `evidence/test_fairness.json` |
| 16% of tasks hackable (hacker-fixer paper) | separate verifier container, unprivileged pytest, private result pipe, **randomized canary tests**, 16-agent cheat battery from 5 red-team rounds, each run in Harbor | `evidence/validation_matrix.json`, `evidence/canary_resistance.json` |
| Human verification does not scale (vendors) | every gate is a program; CI re-runs it; README numbers are checked against evidence on every push | `.github/workflows/` |

Honest gaps vs the field: one repository (FeatureBench: 24), 5 shipped tasks (vs hundreds), and difficulty is
"easy" for frontier models (vs 11-30% solve rates on mined feature benchmarks).

## 3. Feature roadmap (ranked by value for the judges / effort before the deadline)

| # | Feature | Why (research link) | Effort | Status |
|---|---|---|---|---|
| 1 | Fix silent source truncation (core.py was never shown to the implementer) | every core.py idea failed (11/11); unlocks the hard tasks | S | **done 5 Dec**, A/B re-run `h2` vs `h1` |
| 2 | Keep partially applied edits, whole-block "closest text" hints | 54 of 70 hard-batch failures were edit mismatches | S | **done 5 Dec** |
| 3 | Canary v3: natural perturbations, every test eligible, k scales | red-team R5 detector scored 0.92-0.97 | M | in progress (agent) |
| 4 | Solver-failure triage (`taskmint.fairness`): each hidden test a blind solver fails is classified solver bug / overspecified test / ambiguous spec | overspecified-tests paper, Ambig-SWE | S | next |
| 5 | Payload A/B/C as CI probes; automated hacker loop (`taskmint redteam`) | harden-v0 | M | B+C probe added; loop later |
| 6 | Training-data canary GUID in every task file (BIG-bench convention) | contamination of future corpora | S | next |
| 7 | Discrimination / IRT summary per task (solve rate band, 30-70% target) | agent psychometrics | S | next (report) |
| 8 | Hard tasks that frontier models fail sometimes | FeatureBench 11%, mid-range filter | M | running (`h2`) |
| 9 | Second repository to show the factory generalises | FeatureBench 24 repos | L | after deadline |
| 10 | Clarification-aware variant (agent may ask a simulated user) | Ambig-SWE | L | after deadline |

## Sources

- SWE-smith: https://arxiv.org/pdf/2504.21798
- SWE-Nexus: https://arxiv.org/pdf/2610.20038 ; SWE-Next: https://arxiv.org/pdf/2603.20691
- FeatureBench: https://arxiv.org/abs/2602.10975 ; FeatBench: https://arxiv.org/html/2509.22237v2 ; FEA-Bench: https://arxiv.org/pdf/2503.06680
- SWE-Bench Pro: https://arxiv.org/abs/2509.16941 ; Epoch review: https://epoch.ai/benchmarks/swe-bench-pro/review
- RL-environment vendors: https://www.patronus.ai/resources/rl-environment-companies ; https://www.rl-list.com/ ; https://origindatapartners.com/guides/rl-environment-companies
- Hacker-fixer loops: https://arxiv.org/html/2606.08960 ; EvilGenie: https://arxiv.org/html/2511.21654v1
- UTBoost: https://arxiv.org/abs/2506.09289 ; STING: https://arxiv.org/html/2604.01518v1
- Overspecified tests: https://arxiv.org/pdf/2611.31839 ; Ambig-SWE: https://arxiv.org/pdf/2502.13069
- Agent psychometrics: https://arxiv.org/abs/2604.00594 ; mid-range filter: https://arxiv.org/pdf/2603.23749
- Harbor / Terminal-Bench 2.0: https://www.tbench.ai/news/announcement-2-0
