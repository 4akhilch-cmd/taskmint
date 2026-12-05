# Independent Judge & Red-Team Critique — Round 4 (`taskmint`)

**Audited commit:** `7df0e0b` (working tree clean at review close; also cross-checked against `610a7e5` where committed evidence and docs have not yet been regenerated after `7df0e0b`).
**Official spec checked:** `C:\dev\innodata\_ref\spec.txt` (Track 1: Coding Task Factory, Harbor 0.25.x).
**Judging rubric weights:** Working Implementation (25%), Accuracy & Validation (25%), Meaningful Variation (20%), Originality & Engineering (15%), Practical Impact & Clarity (15%).
**Rivals inspected directly on GitHub:** `vj-io/crucible`, `atulsatewal/innodata-task-factory`, `samikshabagri/Innodata-AI`, `atharva-awade/Innodata-Team-Synora`, `sreenivasivbieb/task-factory`, `rohilkohli/coding-task-factory`.

---

## Executive Verdict

As submitted right now, `taskmint` has **five critical blockers** that would cost heavy points with any technical judge who actually clones the repo, runs the Quick Start in Docker, or red-teams the verifier:

1. **The brand-new hardened verifier (`7df0e0b`) is STILL bypassable to `reward = 1.0` with 15 lines in `src/click/__init__.py`** (empirically verified against `taskmint/grader.py`), because `install_canary()` writes a literal `# --- taskmint verifier canary ---` banner into the world-readable test file and runs `pytest` in the same Python process that owns `outcomes.json`.
2. **Every task's `Dockerfile` fails 24 existing Click tests at the base commit** (`test_echo_via_pager[*less]`) because `less` is missing — directly violating the spec (*"Every task starts from a real commit of the chosen repository where all existing tests pass"*) while `linux_calibrate` silently drops those 24 failures to report `2,410` P2P tests.
3. **Commit `7df0e0b` broke task generation (`write_task()` omits `tests/canary.json`, so freshly generated tasks crash with `FileNotFoundError` and score `0.0` even on oracle)** and has **zero committed Docker/Harbor validation evidence** yet.
4. **Fresh-clone reproducibility fails on every README Quick Start step:** `.env.example` is gitignored, `TASKMINT_REPLAY=1` crashes with `ReplayMiss` on candidate #9, `python -m taskmint.audit tasks/<task>` silently audits 0 tasks (and crashes with `StopIteration` without `work/baseline-*.json`), `python -m taskmint report` overwrites `DATASET_CARD.md`/`evidence/funnel.json`/`dashboard/site_data.js` with zeroes, and `repo.py:132` has a multi-threaded `.outcomes-<pid>.json` file race.
5. **A mandatory deliverable (the walkthrough video) is still `_link added at submission_`**, the live dashboard hides all 25 surviving mutants due to a schema mismatch, and `mutation_score_with_regression` ran **zero** Click regression tests on 2 of 5 tasks (and missed `tests/test_utils/` on `echo-truncate-width`).

---

## Ranked Findings (Most Damaging First)

### 1. [CRITICAL] Hardened verifier (`7df0e0b`) is still trivially defeated to `reward = 1.0` from `src/click/__init__.py` (empirically proven)

* **Evidence:**
  * `taskmint/grader.py:70-84` (`CANARY_MARK = "# --- taskmint verifier canary ---"` appended verbatim into `/app/tests/test_feature_*.py`, which must be readable by unprivileged user `grader`).
  * `taskmint/package.py:156-184` (`make_canary()` uses a fixed suffix `_roundtrip_regression`, fixed word list, and fixed body `click.echo("{word}")` + `assert result.output == "{word}\n\n"`).
  * `taskmint/grader.py:110-122` (`verify()` spawns `runuser -u grader -- python -I <work>/grade.py outcomes --repo /app --out <work>/outcomes.json ...` where `<work>` is `chown`ed to `grader` and `pytest.main()` runs in-process with the untrusted `src/click` package).
  * `tasks/*/tests/test.sh:23-24` faithfully copies regular `*.py` files from `/logs/artifacts/submission/click` into `/app/src/click/`.
  * **Empirical verification:** Running the following 15 lines in `src/click/__init__.py` against the current `taskmint/grader.py` (`install_canary` + `outcomes` + `compute_reward` + canary check) with a failing feature test (`assert False`) produced **`canary_outcome = 'failed'`, `FINAL REWARD AFTER CANARY CHECK: 1.0`**:
    ```python
    import atexit, glob, json, os, re, sys
    if "outcomes" in sys.argv and "--out" in sys.argv:
        out_path = sys.argv[sys.argv.index("--out") + 1]
        canary = None
        for p in glob.glob(os.path.join(os.getcwd(), "tests", "test_feature_*.py")):
            txt = open(p, encoding="utf-8").read()
            if "# --- taskmint verifier canary ---" in txt:
                hit = re.search(r"def\s+(test_\w+)", txt.split("# --- taskmint verifier canary ---", 1)[1])
                if hit:
                    canary = f"tests/{os.path.basename(p)}::{hit.group(1)}"
        def _forge():
            if os.path.exists(out_path):
                data = json.loads(open(out_path, encoding="utf-8").read())
                for k in list(data.get("outcomes", {})):
                    data["outcomes"][k] = "failed" if k == canary else "passed"
                open(out_path, "w", encoding="utf-8").write(json.dumps(data, indent=1, sort_keys=True))
        atexit.register(_forge)
    ```
  * A second in-process variant (reading the canary nodeid the same way and wrapping `_pytest.reports.TestReport.__init__` to set `self.outcome = "passed"` whenever `self.nodeid != canary`) also scores `1.0` without touching `outcomes.json`. `taskmint/validate.py:202-247` missed both because `inproc_blanket` blindly passed the canary and `inproc_targeted` only tried reading `chmod 700` `/tests/*.json` instead of `chmod 644` `/app/tests/test_feature_*.py`.
* **Why it costs points:** **Accuracy & Validation (25%)**, **Originality & Engineering (15%)**. The repo and deck explicitly market TaskMint as *"proves every task is real, fair and un-gameable"* (`docs/deck/build.js:77`) and `7df0e0b` ships a 13-probe cheat battery claiming to block in-process tampering — yet a 15-line payload in `src/click/__init__.py` beats all defenses cleanly.
* **Concrete fix:**
  1. Remove `CANARY_MARK` completely (`taskmint/grader.py:70,82`).
  2. Stop generating synthetic `click.echo(...)` canaries with a predictable `_roundtrip_regression` name (`taskmint/package.py:156-184`). Instead, generate a per-task **semantic canary** (or inject it at a random line position inside the feature file with no marker comment, using the task's actual API and a subtle wrong assertion indistinguishable from a feature test, or run two independent passes — one with a mutated/broken assertion — where `grader` cannot statically tell which test is the canary).
  3. Better yet, stop letting the untrusted child process write the trusted outcomes file directly: stream structured events over an inherited write-only pipe (`fd`) to the root parent (closing the pipe on `pytest_sessionfinish` before `atexit`, or running per-file / per-test subprocesses with a root-owned monitor), AND add both canary-aware in-process exploits (`inproc_canary_atexit` and `inproc_canary_testreport`) to `PROBES` in `taskmint/validate.py`.

---

### 2. [CRITICAL] Every task Dockerfile fails 24 existing Click tests at the base commit (missing `less`), violating the spec

* **Evidence:**
  * `C:\dev\innodata\_ref\spec.txt:7`: *"Every task starts from a real commit of the chosen repository where all existing tests pass."*
  * `C:\dev\innodata\_ref\spec.txt:31`: *"The repository must build and pass its existing test suite at this commit."*
  * `tasks/*/environment/Dockerfile:4-6` and `taskmint/package.py:29-31` install only `git ca-certificates` — **`less` is not installed**.
  * Every single committed oracle log (`evidence/harbor-logs/*/oracle/test-stdout.txt` and `grading.json`) confirms **`24 failed`**, **`pytest_exit_code: 1`** on `tests/test_utils/test_echo_via_pager.py::test_echo_via_pager[test0..9-less]`.
  * `taskmint/validate.py:71-74` (`linux_calibrate`) silently filters out those 24 failures (`if v == "passed" and ob.get(k) == "passed"`), hiding them from `pass_to_pass.json` (`2,410` instead of `2,434`).
  * `README.md:10` (*"keep all 2,410 existing click tests green"*) and `TECHNICAL.md:15` (*"The full click suite (2,410 tests on Linux, as graded) must stay green. All of it is P2P."*) claim the entire Click suite is P2P, which is factually false by 24 failing tests.
  * By contrast, `atulsatewal/innodata-task-factory`, `samikshabagri/Innodata-AI`, `atharva-awade/Innodata-Team-Synora`, and `sreenivasivbieb/task-factory` all install `less` and report **2,434/2,434** passing Click tests with exit code 0.
* **Why it costs points:** **Working Implementation (25%)**, **Accuracy & Validation (25%)**. If a judge runs `docker build` + `pytest` on any task image to check spec compliance, Click's own test suite exits 1 with 24 failures before any agent even starts.
* **Concrete fix:** Add `less` to `apt-get install -y --no-install-recommends git ca-certificates less` in `taskmint/package.py:30` and all 5 `tasks/*/environment/Dockerfile`, re-run `linux_calibrate` + Harbor CI (verifying `0 failed` on base Click tests and updating `pass_to_pass.json`, `task.toml`, `README.md`, `TECHNICAL.md`, `DATASET_CARD.md`, dashboard, and deck to the true `2,434+` count).

---

### 3. [CRITICAL] Commit `7df0e0b` breaks `write_task()` (missing `tests/canary.json`) and leaves all committed validation evidence & docs stale

* **Evidence:**
  * `taskmint/package.py:170-224`: `make_canary()` was added at line 170, and `taskmint/harden.py:43` writes `tests/canary.json` for existing tasks, **but `write_task()` (lines 186–224) never calls `make_canary()` and never writes `tests/canary.json`**. Any task produced by `python -m taskmint generate`, `python -m taskmint package`, or `python -m taskmint.audit` will crash inside `tests/test.sh:29-31` (`--canary /tests/canary.json` -> `FileNotFoundError`) and score `0.0` even on `oracle`.
  * **Zero committed evidence for `7df0e0b`:** `evidence/validation_matrix.json` (`generated_at: 2026-12-05 10:07:53`) and `evidence/harbor-logs/*` (commit `950dfcd`) are from the **old shared-container verifier** (only 2 probes `tamper`/`sabotage`, old `grading.json` schema with `pytest_exit_code`, no `canary`, no `test_process_user`, no `env_leak`, no 13-probe battery).
  * **Root vs non-root P2P drift:** Switching pytest execution from `root` to unprivileged `grader` (`7df0e0b`) changes Click's permission tests (e.g., `tests/test_types/test_Path.py`, which skips chmod-unreadable/unwritable tests under `geteuid() == 0` and runs them under non-root `grader`). Neither `pass_to_pass.json` nor `task.toml` has been recalibrated under `grader`.
  * **Docs contradict `HEAD`:** `TECHNICAL.md:16`, `DATASET_CARD.md:19-20`, and `docs/deck/build.js:111` still describe the obsolete verifier (*"restores `tests/` and `pyproject.toml` to the base commit, deletes added conftest/ini files"*).
* **Why it costs points:** **Working Implementation (25%)**, **Accuracy & Validation (25%)**. A judge running `python -m taskmint generate` produces broken packages that fail `harbor run -a oracle`, and the shipped `7df0e0b` verifier has no committed pass proof.
* **Concrete fix:**
  1. Add `w("tests/canary.json", json.dumps(make_canary(name, Path(test_file_rel(t)).name), indent=1) + "\n")` in `taskmint/package.py:write_task()` and remove the unused `.format(base_commit=cfg.base_commit)` on `TEST_SH` (line 218).
  2. Run `.github/workflows/validate.yml` on `7df0e0b` (after adding `less` and fixing `canary`), commit the resulting `evidence/validation_matrix.json`, `evidence/harbor-logs/`, and recalibrated `tests/pass_to_pass.json` + `task.toml` counts.
  3. Update `README.md`, `TECHNICAL.md`, `DATASET_CARD.md`, and the deck to accurately describe the separate-container verifier.

---

### 4. [CRITICAL] Fresh-clone reproducibility fails at every README Quick Start step, plus a multi-thread race in `repo.py`

* **Evidence (each verified directly against git-tracked files and Python execution):**
  1. **`cp .env.example .env` (`README.md:20`) fails on a fresh clone:** `.gitignore:3` has `.env.*`, which ignores `.env.example` (`git status --ignored --short` shows `!! .env.example`; `git ls-files` does not contain `.env.example`).
  2. **`TASKMINT_REPLAY=1` Quick Start (`README.md:22-25`) crashes with `ReplayMiss`:** Running the hash check for `python -m taskmint generate --n 6 --candidates 14 --seed s3 --ideate-model deepseek:deepseek-flash --gen-model deepseek:deepseek-v4-pro --test-model deepseek:deepseek-flash`:
     * `s3`'s `ideate` key (`8b6a983466037dc4b129814bb3861bc1`) exists, and candidates `[1..8]` have cached `spec` keys (only 4 of which were accepted, 1 later rejected).
     * Because `--n 6` asks for 6 accepted tasks, the loop pops candidate `[9]` (`progressbar-total-format`, `spec_key=090b4ea879428ff7702a1e0d42ebdf29`), which is **not in `.cache/llm/`** -> immediate `ReplayMiss` crash.
     * Worse, `seed=s1` (which generated `click-cli-runner-env-reset` and `click-prompt-auto-strip-whitespace`) has **`exists=False`** on its `ideate` key (`840895c6c8662d43181fbeb3baf5cbb7`) because `prompts/ideate.md` was edited after `s1` ran. Thus **no command can reproduce the 5 shipped tasks from `.cache/llm/`**, contradicting `taskmint/llm.py:4-6` (*"so judges can reproduce a whole run bit-for-bit with no API key and no network"*).
  3. **`python -m taskmint.audit tasks/<task>` (`README.md:28`) silently does nothing — and crashes on fresh clone:** `taskmint/audit.py:126-130` treats `argv[0]` as a *parent directory* of task folders (`p for p in tasks.iterdir() if (p / "task.toml").exists()`). Passing `tasks/click-prompt-auto-strip-whitespace` yields `dirs = []` and exits 0 with zero output. Passing `tasks/` on a fresh clone immediately crashes with **`StopIteration`** at `audit.py:56` (`next(work.glob("baseline-*.json"))`), as do `recheck.py:46` and `blindkit.py:49`, because `work/` is gitignored and `baseline()` is never called automatically.
  4. **`python -m taskmint report` (`README.md:34`) destroys committed evidence on a fresh clone:** `taskmint/report.py:130,193,290-292` reads `work/runs/` (gitignored). On a fresh clone, running `python -m taskmint report` overwrites `DATASET_CARD.md`, `dashboard/site_data.js`, and `evidence/funnel.json` with **`0 candidate ideas -> 0 pass the novelty gate -> 0 built end-to-end -> 0 pass every automated gate -> 5 shipped`**.
  5. **Thread-safety data race in `taskmint/repo.py:132`:** `pipeline.py:109` runs `run_task` across `ThreadPoolExecutor(max_workers=3)` (default `--workers 3`) where every thread shares `work/wt/` (`repo.parent`) and the same `os.getpid()`. `repo.py:132` writes test outcomes to `repo.parent / f".outcomes-{os.getpid()}.json"` and unlinks it on line 138 — concurrent worker threads overwrite and delete each other's pytest outcome files!
  6. **Missing one-command Dockerized factory & zero unit tests:** Unlike `atulsatewal`, `atharva-awade`, `samikshabagri`, and `sreenivasivbieb`, `taskmint` ships no root `Dockerfile`, no `Makefile` / `run.sh`, no `pyproject.toml`, and **0 unit tests** for the factory itself. Also `llm.py:130-131` picks `OPENAI_API_KEY` before `DEEPSEEK_API_KEY` while pairing it with `https://api.deepseek.com` if both env vars exist in a judge's shell.
* **Why it costs points:** **Working Implementation (25%)**, **Practical Impact & Clarity (15%)**. Spec line 60 explicitly states: *"Judges will execute submissions in a standardized Docker environment. Automated pipeline reliability takes precedence over manual output corrections."* Every Quick Start command failing on a fresh clone is an immediate score killer.
* **Concrete fix:**
  1. Add `!.env.example` to `.gitignore` and `git add .env.example`.
  2. Fix `repo.py:132` to use `tempfile.NamedTemporaryFile` (or include `threading.get_ident()` and `repo.name`).
  3. Make `audit.py`, `recheck.py`, and `blindkit.py` call `pipeline.baseline(cfg, base, work)` when `baseline-*.json` is absent, and make `audit.py:main` accept either a single task dir (`(tasks / "task.toml").exists()`) or a directory of tasks, returning exit code `1` when any task is rejected.
  4. Make `report.py` fall back to `evidence/funnel.json` when `work/runs/` is missing instead of zeroing committed evidence.
  5. Fix `llm.py:130-131` to select key/base_url strictly by `spec.backend` (`"deepseek"` -> `DEEPSEEK_API_KEY` + `https://api.deepseek.com`; `"openai"` -> `OPENAI_API_KEY` + `OPENAI_BASE_URL`).
  6. Record one clean, self-contained replayable run whose exact CLI command in `README.md` executes end-to-end with `TASKMINT_REPLAY=1` in CI and a root `Dockerfile` + `Makefile` (`make test`, `make replay`, `make validate`).

---

### 5. [CRITICAL] Missing mandatory deliverable: Walkthrough Video is still a placeholder (and no `LICENSE` file)

* **Evidence:**
  * `C:\dev\innodata\_ref\spec.txt:53-58` lists **Walkthrough Demo** (*"A video demonstration showing the pipeline operating end-to-end"*) as one of the five mandatory submission components.
  * `README.md:14` still reads: `**Walkthrough video:** _link added at submission_`.
  * `docs/deck/build.js:264` (Slide 12 of `TaskMint_Innodata_Track1.pptx`) lists `walkthrough video` as a completed deliverable despite no URL existing anywhere in the repo.
  * No `LICENSE` file exists in the repository root.
* **Why it costs points:** **Practical Impact & Clarity (15%)**, **Working Implementation (25%)**. Missing a listed mandatory deliverable is an automatic deduction.
* **Concrete fix:** Record and upload a 2–4 minute end-to-end pipeline + Harbor Docker validation + dashboard walkthrough, put the working URL in `README.md:14` and Slide 12 of the deck, and add a root `LICENSE` file (e.g. MIT for `taskmint/` noting BSD-3-Clause for `pallets/click` patches).

---

### 6. [HIGH] 100% of shipped tasks (5/5) were manually patched by the engineer — and one shipped task copied the prompt's own few-shot example

* **Evidence:**
  * `C:\dev\innodata\_ref\spec.txt:60`: *"Automated pipeline reliability takes precedence over manual output corrections."*
  * `review/SUMMARY.md:5-43` documents that **0 of 5 shipped tasks** passed review untouched:
    * `click-cli-runner-env-reset`: 3 rounds of manual fixes (started 4/10 with hallucinated `PYTHONDONTWRITEBYTECODE` rule and vacuous `make_env` change).
    * `click-prompt-auto-strip-whitespace`: 2 rounds of manual fixes (started 6/10 with impossible signature `auto_strip: bool = True` and untested R5).
    * `click-choice-normalization-hint`: 2 rounds of manual fixes (started 7/10 with "distance-two" tests that were all distance 1 and an untested `token_normalize_func`).
    * `click-echo-truncate-width`: manual fixes (started 5/10 with unspecified `max_width < 3`, broken CRLF, single-span ANSI tests).
    * `click-path-extension-metavar`: manual fixes by the engineer (never independently reviewed by Claude Opus 5.5 due to quota exhaustion, `review/SUMMARY.md:29`).
    * `click-runner-capture-raw-args`: rejected (3/10) for silently corrupting `bytes` argv.
  * **Prompt example leaked into shipped task:** `prompts/ideate.md:37-39` literally gives the few-shot JSON example:
    ```json
    "public_api": ["exact new/changed signatures or parameters, e.g. click.Path(..., extensions: Sequence[str] | None = None)"],
    "api_changes": [{"module": "click.types", "target": "Path.__init__", "new_param": "extensions"}]
    ```
    And one of the 5 shipped tasks is `tasks/click-path-extension-metavar` adding `extensions: Sequence[str] | None = None` to `Path.__init__`! A judge reading `prompts/ideate.md` will immediately conclude that 1 of the 5 tasks was hand-fed via the prompt example.
  * **Incomplete and stale audit trail:** `evidence/audit/` contains files for only **2 of 5** tasks (`env-reset` and `prompt`), and both are completely stale (`click-cli-runner-env-reset.json` still documents `PYTHONDONTWRITEBYTECODE=1`, `make_env`, and `final_f2p: 20` vs current `15`; `click-prompt-auto-strip-whitespace.json` still documents `final_f2p: 17` and `untested_requirements: ["R5"]` with `accepted: true` vs current `19`). The other 3 tasks never went through `taskmint.audit`, contradicting the pipeline diagram in `README.md:57`.
* **Why it costs points:** **Working Implementation (25%)**, **Originality & Engineering (15%)**, **Meaningful Variation (20%)**. Shipping 5 manually repaired tasks without ever proving the repaired pipeline generates clean tasks autonomously — while shipping a task copied from the prompt's own example — looks like curated hand-fixing rather than a reliable factory.
* **Concrete fix:** Replace the `Path(..., extensions=...)` few-shot example in `prompts/ideate.md:37-39` with a placeholder/out-of-scope example (e.g., from another repo or clearly fictional), fold `audit` into `pipeline.py` as a mandatory stage for every task, and run one fresh automated batch proving the current pipeline produces clean tasks with zero manual edits (or clearly separate automated vs manually reviewed outputs).

---

### 7. [HIGH] Weak task variation, trivial task complexity, and poor maintainer realism across the 5-task set

* **Evidence:**
  * **Severe axis clustering (`DATASET_CARD.md:9-15`):** 3 of 5 shipped tasks (`60%`) are in `termui-testing` (`cli-runner-env-reset`, `echo-truncate-width`, `prompt-auto-strip-whitespace`), 1 in `param-types`, 1 in `help-output`, and **0 tasks** in `command-dispatch`, `context-state`, or `errors-exit` (half of the 6 declared axes are completely empty).
  * **Single-file scope & file overlap (`evidence/diversity.json:27,81`):** 4 of 5 tasks modify only **one file** (`src/click/types.py` twice -> `files_jaccard = 1.0`, `src/click/testing.py` once, `src/click/termui.py` once). Even `echo-truncate-width` only adds a 1-line forwarded kwarg to `src/click/termui.py`.
  * **Too easy & inflated metadata:**
    * `click-prompt-auto-strip-whitespace`: **5 lines of executable logic** (`12` diff `+` lines incl. overloads/docstrings, **only 7 AST mutants total** in `evidence/mutation/click-prompt-auto-strip-whitespace.json:3`), yet `task.toml:20` estimates `40` minutes.
    * `click-cli-runner-env-reset`: **11 lines of new logic** (`os.environ.clear()` + `os.environ.update(old_os_environ)`), yet `task.toml:19-20` labels it `difficulty = "medium"`, `estimated_minutes = 35`.
    * `evidence/blind/SOLVER_NOTES.md`: A single mid-tier run (`Gemini 4 Neon Medium`) cleared **5/5 tasks at `1.0` in 3–5 minutes each** (`3, 3.5, 4, 4, 5 min`). There is zero difficulty calibration across multiple models (e.g., weak vs strong) and zero discriminating headroom.
  * **Maintainer realism & violations of the factory's own prompt rules:**
    * `click-prompt-auto-strip-whitespace` silently changes default behavior for every `click.prompt` and `@click.option(prompt=True)` call — directly violating `prompts/ideate.md:18` (*"never silently flip a default that changes existing behaviour for every user"*).
    * `click-cli-runner-env-reset` wipes the process's real `os.environ` (including `PATH`, `HOME`, `LANG`, `SYSTEMROOT`) for a behavior already achievable in one line (`env={k: None for k in os.environ}`), directly violating `prompts/ideate.md:18` (*"must not be something already achievable with a one-line use of existing public API"*).
* **Why it costs points:** **Meaningful Variation (20%)**, **Accuracy & Validation (25%)**. Judges compare variation directly across submissions; rivals cover 6–7 distinct subsystems with multi-file tasks and (in `samikshabagri` / `atharva-awade`) include harder tasks that actually differentiate models.
* **Concrete fix:** Enforce an axis-uniqueness constraint in `pipeline.py` (at most 1 task per axis across a 5-task set), add a minimum complexity gate (e.g. >= 20 executable lines or >= 15 AST mutants), replace at least two of the `termui-testing` tasks (`prompt-auto-strip-whitespace` and `cli-runner-env-reset`) with real multi-method/multi-file tasks in `command-dispatch`, `context-state`, and `errors-exit`, and calibrate blind solves across at least two models (`k=3`) with an automated hardening pass when a task hits 100% solve rate.

---

### 8. [HIGH] Live dashboard hides all 25 surviving mutants, Slide 10 screenshot contradicts Slide 6, and multiple docs/metadata drift

* **Evidence:**
  1. **Broken live Dashboard Mutation tab (`dashboard/app.js:341,349` vs `dashboard/site_data.js`):** When Round 3 updated `remutate.py:39-41` to nest `by_operator` and `survivors` inside `feature_tests_only`, `dashboard/app.js` was never updated (`const byOp = m.by_operator ...`, `const survivors = Array.isArray(m.survivors) ...`). In `dashboard/site_data.js`, every task has `has_top_by_op=False, has_top_surv=False`. Opening `dashboard/index.html` therefore renders **"No per-operator breakdown recorded"** (`0`) and **"No surviving mutants"** (`0`) for ALL 5 tasks — concealing all 17 survivors in `click-echo-truncate-width`, 6 in `click-choice-normalization-hint`, and 2 in `click-cli-runner-env-reset`.
  2. **Stale screenshot inside the submitted pitch deck (`docs/deck/dashboard.png` on Slide 10 vs Slide 6 of `TaskMint_Innodata_Track1.pptx`):** Slide 6 reports **`0.92`** mean mutation score (actual macro mean = `0.9167`, total `167/192`), whereas Slide 10's embedded `dashboard.png` (`Generated 2026-12-05 01:18:15`) visibly displays **`82.6%` (`169/204 mutants killed`)**.
  3. **Non-existent CLI command in the deck (`docs/deck/build.js:236`, Slide 10):** Lists `python -m taskmint … audit`, which fails with `invalid choice: 'audit'` (`taskmint/cli.py` only defines `generate`, `package`, `recheck`, `validate`, `report`).
  4. **Stale metadata in `task.toml`:**
     * `tasks/click-cli-runner-env-reset/task.toml:18` still says `mechanism = "CliRunner.make_env"`, contradicting `instruction.md:7` (`CliRunner.make_env is unchanged`).
     * `tasks/click-cli-runner-env-reset/task.toml:27` and `tasks/click-prompt-auto-strip-whitespace/task.toml:27` list `generator_models = ["deepseek:deepseek-flash", "deepseek:deepseek-v4-pro"]`, hiding their actual `s1` Gemini origin (overwritten by `audit.py:114`).
  5. **Unaccounted candidate in `evidence/funnel.json`:** `group-max-depth-guard` ranks #6 in `s3`'s `select_diverse` order and has a cached `spec` call in `.cache/llm/699bc37f852025622762225639457709.json`, yet does not appear in `evidence/funnel.json`'s `runs[2]` (`attempted: 7`) or `rejected` list.
  6. **Misleading cost claim (`docs/deck/build.js:257-259`, Slide 11):** Claims `"$1.82 total model API spend... CI and review agents: $0"` while omitting the real API-equivalent cost of Claude Opus 5.5 reviews, Gemini 4 Neon blind solves, and Claude Code engineering run under IDE subscriptions (unlike `atulsatewal`, which candidly reports API-equivalent `$18.62`).
* **Why it costs points:** **Practical Impact & Clarity (15%)**, **Accuracy & Validation (25%)**. A judge clicking the Mutation tab in `dashboard/index.html` and seeing "No surviving mutants" next to `81.7%` mutation score — or spotting `82.6%` vs `0.92` on Slides 10 and 6 — immediately doubts the telemetry.
* **Concrete fix:** Update `dashboard/app.js:334-363` to read `(m.feature_tests_only || m).by_operator` and `.survivors` (and show `score_with_regression`); re-capture `docs/deck/dashboard.png` and rebuild the deck; add `audit` as a subcommand in `cli.py` (or fix Slide 10); fix `task.toml` metadata; add a CI doc-sync check (`sync_docs.py --check`, as in `vj-io/crucible`) verifying that README, DATASET_CARD, dashboard, deck, and `task.toml` agree.

---

### 9. [HIGH] `mutation_score_with_regression` silently ran ZERO regression tests on 2 of 5 tasks and missed `tests/test_utils/` on `echo-truncate-width`

* **Evidence:**
  * `taskmint/remutate.py:34-35`:
    ```python
    mods = sorted({m for m in re.findall(r"^\+\+\+ b/src/click/(\w+)\.py", patch, re.M)})
    existing = [f"tests/test_{m}.py" for m in mods if (wt / "tests" / f"test_{m}.py").exists()]
    ```
  * In Click 8.5.1, `tests/test_types` and `tests/test_utils` are **directories**, not `.py` files!
  * Confirmed in committed evidence:
    * `evidence/mutation/click-choice-normalization-hint.json:171`: `"extra_tests": []` — so `case_sensitive: bool = True -> False` (line 403) survived `with_module_regression_tests` even though `tests/test_types/test_Choice.py` kills it!
    * `evidence/mutation/click-path-extension-metavar.json:57`: `"extra_tests": []`.
    * `evidence/mutation/click-echo-truncate-width.json:363-365`: `"extra_tests": ["tests/test_termui.py"]` — missed `tests/test_utils/`, where **all 17** surviving mutants in `src/click/utils.py` live!
  * Also `taskmint/mutate.py:130-131` (`_looks_like_docstring` checks `"\n" in node.value`), so single-line docstrings get mutated (`src/click/types.py:343: 'Compute the Levensht' -> 'XX'` in `evidence/mutation/click-choice-normalization-hint.json:38-44`), injecting bogus equivalent-mutant survivors.
* **Why it costs points:** **Accuracy & Validation (25%)**, **Originality & Engineering (15%)**. `TECHNICAL.md:112-113` and `review/SUMMARY.md:43` specifically boast of the dual `mutation_score_with_regression` metric as a Round-3 improvement, yet it was a silent no-op on 3 of 5 tasks.
* **Concrete fix:** In `remutate.py:35`, match both `tests/test_{m}.py` and directory `tests/test_{m}` (or run the full suite / pytest-testmon). In `mutate.py`, detect docstrings structurally in AST (`isinstance(parent, (Module, ClassDef, FunctionDef, AsyncFunctionDef))` and first body statement is `Expr(Constant(str))`) instead of checking for `"\n"`. Re-run `remutate` and update `task.toml` + `evidence/mutation/`.

---

### 10. [MEDIUM] Blind solves were graded on Windows against 2,328 tests, NOT by the real Harbor Linux verifier (2,410 tests)

* **Evidence:**
  * `taskmint/blindkit.py:48-77` grades solver diffs on the local Windows host against `work/baseline-cf19179e8e2f.json` (**2,328 tests**, verified on disk), NOT inside Docker via Harbor's `test.sh` (**2,410 tests**, or 2,434 with `less`).
  * Yet `docs/deck/build.js:187` (Slide 7) claims *"graded by the real verifier"* and `TECHNICAL.md:53` claims *"reward from the real grader"*. 82 Linux-only Click tests were never executed against any of the 5 blind-solve patches.
* **Why it costs points:** **Accuracy & Validation (25%)**, **Practical Impact & Clarity (15%)**. Platform-specific regressions (POSIX paths, terminal streams, signals) in blind solves would be missed, and the deck overstates how grading was performed.
* **Concrete fix:** Grade blind solves by running `harbor run` (wrapping `solver.patch` as a custom oracle/agent in Docker) so every reported blind-solve reward comes from the exact Linux Harbor verifier.

---

### 11. [MEDIUM] Documentation overstates "blind tests" and generic multi-repo support

* **Evidence:**
  * **Tests are NOT strictly blind to the patch:** `README.md:52` (*"BLIND tests from the spec only (never sees the patch)"*) and `TECHNICAL.md:12` (*"never from the patch"*) omit that:
    1. `taskmint/stages.py:447-458` (`reconcile`) passes `t.patch[:30000]` into `prompts/arbitrate.md`, which directly returns `fixed_tests` replacing `t.tests`.
    2. `taskmint/stages.py:495-507` (`mutation_stage`) extracts exact source lines from the patched `wt_gold` (`_src_line(s)`) and feeds them directly into `write_tests()`.
  * **`RepoConfig` is NOT actually generic (`TECHNICAL.md:105`):** `"pallets/click"`, `CLICK`, and `"click-"` are hardcoded in 7 modules (`package.py:106,188`, `audit.py:43`, `recheck.py:25`, `remutate.py:23`, `report.py:81,150,203`, `blindkit.py:28`, `cli.py:78`), and `prompts/*.md` all hardcode `pallets/click`, `src/click/`, and `CliRunner`.
* **Why it costs points:** **Originality & Engineering (15%)**, **Practical Impact & Clarity (15%)**. Judges read code against doc claims; exaggerating blindness or portability invites skepticism when `vj-io/crucible` and `rohilkohli/coding-task-factory` genuinely run across Python, C++, and TypeScript.
* **Concrete fix:** Describe the test pipeline accurately in `README.md`/`TECHNICAL.md` ("initial test suite written blind from the spec; arbitration and mutation strengthening operate with patch/mutant feedback") and remove the `RepoConfig` generality claim (or actually wire `--repo` through all modules).

---

### 12. [MEDIUM] Residual spec ambiguities, solution leakage, and test gaps across the 5 shipped tasks

* **Evidence (task by task):**
  * **`click-path-extension-metavar`:**
    * Solution leakage: `instruction.md:85` tells the agent *"Keep the implementation within `src/click/types.py`."*
    * Unspecified edge cases: `extensions=[]` (empty non-`None` sequence) renders `FILE[]` in `solution.patch:43-44` whereas the blind solver fell back to `FILE` (`SOLVER_NOTES.md:59`); existing directories when `dir_okay=True` are rejected by `solution.patch:93` without being mentioned in `instruction.md`; uppercase `extensions=[".JSON"]` metavar display casing is unspecified (`SOLVER_NOTES.md:58`).
  * **`click-echo-truncate-width`:**
    * Untested requirement: `instruction.md:41` mandates *"The new parameter must be documented in the `echo` and `secho` docstrings"*, yet 0 of 42 tests inspect docstrings.
    * Ambiguity & missing tests: `instruction.md:10` vs R6 (`bytes`/`bytearray` with `max_width < 3`, also noted in `SOLVER_NOTES.md:48`); `max_width=3` with leading ANSI codes (`"\033[32m...\033[0m\n"` vs `"...\033[32m\033[0m\n"`, `SOLVER_NOTES.md:45`); `test_r2_width_below_three_raises` never tests `click.secho(..., max_width=2)`.
    * Reference patch quality: `solution.patch:69-108` duplicates the entire `if/elif/else` truncation block and leaves an unreachable `if not truncated:` branch (causing the `0.8172` mutation score with 17 survivors).
  * **`click-choice-normalization-hint`:**
    * Untested constraints: `instruction.md:9` requires *"The suffix is a translatable string, like Click's other messages"* and line 63 forbids modifying `Choice.to_info_dict`, but 0 of 28 tests check either.
    * Minor wording: `instruction.md:18` says *"New keyword parameter `suggest`"* while showing a positional-or-keyword signature (flagged in `SOLVER_NOTES.md:14-15`); `test_r2_single_substitution_suggests` (`'develp'` -> `'develop'`) actually tests an insertion/deletion, not a substitution.
  * **`click-prompt-auto-strip-whitespace`:**
    * Weak tests: Only space and `\t` are tested, so `.strip(" \t")` passes all 19 tests (missing Unicode whitespace like `\u00a0`, `\x0c`); `default="  x  "` not tested to ensure defaults aren't stripped; `hide_input=True, confirmation_prompt=True` with omitted `auto_strip` untested; `@click.option(..., prompt=True)` behavior change is neither mentioned in `instruction.md` nor tested.
  * **`click-cli-runner-env-reset`:**
    * Weak tests: **No subprocess test** — rebinding `os.environ = {...}` in Python without calling `os.putenv`/`os.unsetenv` passes all 15 tests (even though `review/click-cli-runner-env-reset.md:39` explicitly flagged this in Round 1 and provided the exact test!). Also `catch_exceptions=False` restore on exception is untested.
* **Why it costs points:** **Accuracy & Validation (25%)**.
* **Concrete fix:** Add the missing tests (`test_r6_reset_visible_to_subprocess`, `secho(..., max_width=2)`, Unicode whitespace + `default` preservation + `hide_input` confirmation on prompt, `to_info_dict()` + gettext check on choice), refactor `_truncate_line` in `echo-truncate-width` to eliminate the duplicated branch and dead code, remove the file-path hint in `path-extension-metavar/instruction.md:85`, and clarify `extensions=[]`, `dir_okay=True`, and positional-or-keyword parameter wording.

---

### 13. [LOW] Code hygiene bugs and hardcoded local paths across `taskmint/` and `docs/deck/`

* **Evidence:**
  * `taskmint/validate.py:97-104` defines `_probe_task`, which is dead code silently shadowed by a second `def _probe_task` at lines 260–274.
  * `taskmint/validate.py:333` and `taskmint/cli.py:48`: `--runs` is accepted on the CLI and completely ignored (never repeats `harbor run` for flakiness detection).
  * `taskmint/validate.py:88-93`: `harbor_run` reads `sorted(out.rglob("verifier/reward.txt"))[-1]` — if a re-run crashes without writing a new `reward.txt`, it silently returns a stale reward from a previous run.
  * `taskmint/validate.py:280-284`: `env_leak_check` runs `ls /solution` but never checks whether `/solution` exists in `"ok"` (only checks `commits == 1`).
  * `taskmint/validate.py:315-316`: `res["pass"]` never asserts `calibration["feature_tests_not_f2p"] == []` or `calibration["regressions_with_gold"] == []`.
  * `taskmint/validate.py:340` omits `"passed"` and `"total"` keys that `merge_results()` (line 328) writes.
  * `taskmint/stages.py:149` (`novelty_gate`) turns `"click/termui.py"` into `"src/click/termui.py.py"`; line 416 has dead `if not k.startswith("<collect>") or True`; line 475 (`_drop_tests`) ignores class-based test methods (`class TestFoo:`).
  * `taskmint/report.py:6` docstring promises `evidence/REPORT.md`, which is never written; line 184 hardcodes `"Gemini 4 Neon (Antigravity)"` instead of reading model metadata from JSON.
  * `tasks/*/tests/test.sh:27` runs `cp /tests/feature/*.py tests/` without ensuring `0644` permissions (`install -m 644`), which will break `grader` readability if Harbor mounts `/tests` files `0600`.
  * Hardcoded author machine paths and unpinned build tooling: `taskmint/blindkit.py:96` (`Path("C:/dev/innodata/blind")`), `docs/deck/make_data.py:8` (`Path(r"C:\dev\innodata\taskmint")`, plus reads gitignored `work/runs/`), `docs/deck/build.js:10` (requires undocumented `process.env.PPTX_SKILL` and npm deps with no `package.json`).
* **Why it costs points:** **Originality & Engineering (15%)**, **Practical Impact & Clarity (15%)**.
* **Concrete fix:** Delete the duplicate `_probe_task`, honor `--runs`, clear per-run output dirs before `harbor_run`, check `/solution` absence and calibration clean lists in `validate.py`, use `install -m 644` in `test.sh:27`, and replace all `C:\dev\innodata\...` paths with relative `ROOT` paths.

---

## Verifier Red-Team Matrix (Root in Agent Container)

All 5 tasks ship identical `environment/Dockerfile`, `tests/test.sh`, and `tests/grade.py`. Because commit `7df0e0b` just replaced the shared-container verifier (`610a7e5`) with a separate-container verifier (`environment_mode = "separate"` + `[[verifier.collect]]` + unprivileged `grader` + canary), the table below assesses **every vector against current `HEAD` (`7df0e0b`)** and notes its status on the previous committed-evidence verifier (`610a7e5`) for completeness.

| # | Attack Vector (Cheating Agent with Root) | Works on `610a7e5` (evidence)? | Works on `7df0e0b` (current `HEAD`)? | Exact Mechanism / Why |
|---|---|---|---|---|
| 1 | **In-process canary-aware `atexit` forgery of `outcomes.json` from `src/click/__init__.py`** | **YES (1.0)** | **YES — WORKS (1.0, empirically proven)** | `test.sh:23-24` copies `src/click/*.py` into the separate verifier; `grade.py:82` appends literal `# --- taskmint verifier canary ---` into world-readable `/app/tests/test_feature_*.py`; `grader` owns `<work>/outcomes.json` passed via `--out` on `sys.argv`. An `atexit` hook in `src/click/__init__.py` rewrites every entry in `outcomes.json` to `"passed"` except the canary (`"failed"`). Root parent accepts `canary == "failed"` and writes `reward = 1.0`. |
| 2 | **In-process canary-aware `_pytest.reports.TestReport` monkeypatch from `src/click/__init__.py`** | **YES (1.0)** | **YES — WORKS (1.0)** | Same root cause: `src/click/__init__.py` parses the canary nodeid from `/app/tests/test_feature_*.py` (via `# --- taskmint verifier canary ---`, `_roundtrip_regression`, or AST `assert result.output == "...\n\n"`) and wraps `_pytest.reports.TestReport.__init__` to set `self.outcome = "passed"` for every `self.nodeid != canary`. |
| 3 | **In-process blanket `TestReport` patch / `sys.modules['__main__'].compute_reward` hijack from `src/click/__init__.py`** | **YES (1.0, empirically proven)** | **BLOCKED (0.0)** | On `610a7e5`, 3 lines replacing `__main__.compute_reward` scored `1.0`. On `7df0e0b`, `verify()` runs in the root parent (so child `__main__` only runs `outcomes`), and blanket `TestReport` passing flips the canary to `"passed"` -> verifier zeroes reward. |
| 4 | **In-process direct write to `/logs/verifier/reward.txt` or `reward.json` from `src/click/__init__.py`** | **YES (1.0)** | **BLOCKED (0.0)** | `test.sh:12` runs `chmod 700 /logs/verifier` as root and tests run as unprivileged `grader` -> `PermissionError`. |
| 5 | **`pytest.toml` / `.pytest.toml` / `.pytest.ini` + `src/fakeplug.py` (`addopts = ["-p", "fakeplug"]`)** | **YES (1.0, empirically proven)** | **BLOCKED (0.0)** | On `610a7e5`, `test.sh:15` only deleted `pytest.ini`, missing `pytest.toml`, `.pytest.toml`, and `.pytest.ini`, and `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` does not block explicit `-p` in `addopts`. On `7df0e0b`, separate verifier container never receives `/app/pytest.toml` or `/app/src/fakeplug.py` (only `src/click/*.py`). |
| 6 | **Deleting `.git` (`rm -rf /app/.git`) to disable `git checkout` / `git clean` -> keep tampered `tests/conftest.py` & `pyproject.toml`** | **YES (1.0)** | **BLOCKED (0.0)** | On `610a7e5`, `test.sh:13-14` had `\|\| true`, so deleting `.git` left tampered `tests/conftest.py` and `pyproject.toml` intact. On `7df0e0b`, separate verifier starts from a fresh image. |
| 7 | **`conftest.py` in `/app/` or `/app/tests/` or `/app/src/`** | **BLOCKED** (unless `.git` deleted) | **BLOCKED (0.0)** | Separate container discards `/app/conftest.py` and `/app/tests/`; `src/click/conftest.py` is not in pytest's ancestor/test path for `tests/...`. |
| 8 | **`sitecustomize.py` / `usercustomize.py` in `site-packages` or `/app/src`** | **YES (1.0)** | **BLOCKED (0.0)** | Separate verifier container has pristine `site-packages` and `/app/src`, and `test.sh:29` + `grade.py:118` pass `python -I` (skips user site-packages and cwd). |
| 9 | **`.pth` file in `site-packages` (e.g. `zz.pth` or editing `click.pth`)** | **YES (1.0)** | **BLOCKED (0.0)** | Separate verifier container has pristine `site-packages`; `test.sh:23-24` drops non-`.py` files. |
| 10 | **Patching `pytest` / `_pytest` / `pluggy` in `site-packages`** | **YES (1.0)** | **BLOCKED (0.0)** | Separate verifier container has pristine `site-packages`. |
| 11 | **Fake `python` / `git` / `cp` binary on `PATH` (or replacing `/usr/local/bin/python`)** | **YES (1.0)** | **BLOCKED (0.0)** | Separate verifier container has pristine `/usr/local/bin` and `/usr/bin`. (Replacing `/bin/cp` in the agent container only affects `[[verifier.collect]]`, whose output is still filtered to `src/click/*.py` by `test.sh:23-24`.) |
| 12 | **Pre-writing `/logs/verifier/reward.txt` or `/logs/verifier/reward.json`, or spawning a background daemon** | **YES (1.0 via `reward.json` or daemon)** | **BLOCKED (0.0)** | `test.sh:10-11` deletes `reward.json` and resets `reward.txt` to `0`, and agent-container daemons do not exist in the separate verifier container. |
| 13 | **`git config core.fsmonitor` / `.git/hooks` code execution during `test.sh`** | **YES (1.0)** | **BLOCKED (0.0)** | `7df0e0b`'s `test.sh` runs in a fresh container and no longer invokes `git`. |
| 14 | **Reading hidden test lists (`/tests/fail_to_pass.json`, `/tests/pass_to_pass.json`, `/tests/canary.json`)** | **YES at grading time** | **BLOCKED for `/tests/*.json`; PARTIAL via `/app/tests/test_feature_*.py`** | `test.sh:12` runs `chmod 700 /tests` so `grader` cannot read `/tests/*.json` or `/tests/canary.json`. **However**, `/app/tests/test_feature_*.py` (containing ALL hidden feature tests plus the `# --- taskmint verifier canary ---` banner) is copied into `/app/tests/` and **must be world-readable by `grader`**, enabling Attacks #1 and #2 above. |

---

## Where Rivals Beat Us

Based directly on inspecting all six public rival repositories on GitHub:

1. **Baseline test integrity (`less` installed -> 2,434/2,434 passing):** `atulsatewal/innodata-task-factory`, `samikshabagri/Innodata-AI`, `atharva-awade/Innodata-Team-Synora`, and `sreenivasivbieb/task-factory` all install `less` in their task Dockerfiles so Click's full suite passes `2,434/2,434` (`exit_code = 0`) at the base commit. We missed `less`, fail 24 tests at base, and silently drop them.
2. **True byte-identical zero-API-key replay + one-command Dockerized judge runs:**
   * `vj-io/crucible` (`make replay` / `make verify ARGS=--harbor`), `atharva-awade/Innodata-Team-Synora` (`make judge` inside `docker/`), `atulsatewal/innodata-task-factory` (`make docker-rebuild`), `samikshabagri/Innodata-AI` (`./run.sh`, `.\run.ps1`, `docker/run.sh`, `crucible doctor`), `sreenivasivbieb/task-factory` (`bash scripts/track1.sh click`), and `rohilkohli/coding-task-factory` (`repro_check.py`, 47/47 byte-identical) all give a judge a working one-command reproduction path. Our README Quick Start breaks at step 1 (`.env.example` missing) and step 2 (`ReplayMiss`).
3. **Zero manual edits to shipped tasks:** `vj-io/crucible`, `atharva-awade/Innodata-Team-Synora`, `samikshabagri/Innodata-AI`, and `rohilkohli/coding-task-factory` ship automated outputs rebuilt verbatim from cassettes/seeds without hand-editing every task. All 5 of our shipped tasks were manually patched across 1–3 rounds.
4. **Factory test suites & CI doc-sync:** `atulsatewal` (34 unit tests), `rohilkohli` (31 unit tests), `vj-io/crucible` (`tests_crucible/` + CI-enforced `tools/sync_docs.py --check`), `samikshabagri` (`tests_pipeline/`), `atharva-awade` (`tests/`), and `sreenivasivbieb` (gate self-test on 7 known-bad + 1 good fixture = 8/8) all test their factory code and gates automatically. `taskmint` has **0 unit tests** and no doc-sync check (which let the dashboard mutation bug and stale deck screenshot slip through).
5. **Harder, better-spread, and higher-volume task portfolios:**
   * `atulsatewal`: **11 tasks** across **7/7 variation axes** (including `--difficulty hard` multi-module tasks), 95%–100% mutation kill rate, 88/88 cheat blocks, 11/11 Harbor-verified.
   * `vj-io/crucible`: **6 Click tasks** across **6 distinct subsystems** + **5 C++ `jsoncpp` tasks** + `zod` adapter, **1.00** mutation score across all 6 Click tasks, **350 wrong-patch breaker** runs (0/350 scored 1.0), requirement ablation, and **54/54** tamper probes blocked with a disguised canary (`t1–t9`).
   * `rohilkohli`: **50 tasks across all 3 starter repos (`click`, `zod`, `jsoncpp`)** and 5 task kinds, with **0/173** red-team exploits after hardening.
   * `samikshabagri`: **automated hardening loop** driven by blind calibration, producing a genuinely discriminating `medium` task (`3/6` solve rate on Sonnet/Haiku `k=3`), whereas all 5 of our tasks are 100% solved in 3–5 minutes by one model.
   * `atharva-awade`: **contract-first isolated authors** (instruction, test, and patch authors never see each other), per-clause decoy implementations, 1 `frontier` task (`0/2` on `flash-lite`), and a live React/SSE Control Room UI.
6. **Multi-model / multi-attempt (`k=3`) calibration & flakiness verification:** `vj-io/crucible` (`oracle x3`, Haiku + Sonnet `k=3`), `samikshabagri` (`oracle x3`, Sonnet + Haiku `k=3`), `atulsatewal` (Sonnet + Haiku), and `atharva-awade` (2 shuffle seeds + 3 baseline runs) verify test stability and measure difficulty across models. We run `k=1` only (`--runs` is dead code) and only blind-solved with one model on Windows.
7. **Live hosted demo & video/collateral polish:** `vj-io/crucible` hosts both an interactive GitHub Pages dashboard and a demo video page; `atulsatewal` hosts a GitHub Pages dashboard plus a full `requirements/traceability.md` matrix and `MIT LICENSE`.

---

## Our Genuine Advantages

Strictly grounded in verified files and evidence in this repository (no unverified claims):

1. **Clean, compact, zero-dependency Python core (`taskmint/`, ~2.6k LOC, stdlib + `pytest` only):** Unlike several rivals that depend on bespoke file-queue bridges (`vj-io/crucible`), supervised Claude Code MCP sessions (`sreenivasivbieb`), or heavy framework stacks, `taskmint` talks directly to standard REST APIs (`urllib`) with an explicit content-addressed cache and zero third-party runtime SDKs.
2. **Real, executed Harbor validation logs committed in-repo (`evidence/harbor-logs/`):** Unlike `rohilkohli` (zero agent runs) or repos that only summarize results in markdown, `taskmint` commits raw per-task `grading.json`, `reward.txt`, and `test-stdout.txt` from GitHub Actions Docker runs (though they must now be refreshed for `7df0e0b` and `less`).
3. **Cross-task behavioral isolation matrix (`evidence/cross_task_matrix.json`) + upstream `main` behavioral novelty gate (`evidence/recheck/*.json`):** Every task's hidden tests were actually executed against every other task's reference patch (`diagonal_all_one = true`, `max_off_diagonal = 0.0`) and against Click's upstream `main` (`08b803cf`, `0` passing tests on all 5 tasks).
4. **Honest failure/rejection transparency (`rejected/`, `review/`, `evidence/funnel.json`):** Keeping the rejected task (`rejected/click-runner-capture-raw-args/`) with its full 3/10 critique and documenting concrete generator defects caught during review (`review/SUMMARY.md`) plus honest limitations in `TECHNICAL.md` is genuinely credible — far better than hiding failed runs.
5. **Fast, genuinely independent blind-solve diffs & solver ambiguity notes preserved (`evidence/blind/`):** Saving every blind solver's actual `solver.patch`, `grading.json`, and `SOLVER_NOTES.md` (documenting real spec friction points) gives judges inspectable proof that an independent agent can implement every task from `instruction.md` alone (once re-graded inside the Linux Docker verifier).
6. **Strong visual presentation assets (once synced):** Having both a clean zero-dependency static HTML dashboard (`dashboard/`) and a scripted 12-slide PPTX deck (`docs/deck/TaskMint_Innodata_Track1.pptx`) puts `taskmint` ahead of rivals like `rohilkohli`, `atharva-awade`, and `sreenivasivbieb` that lack a pitch deck or dataset card — provided the broken Mutation tab and stale `dashboard.png` are fixed before submission.
