"""End-to-end factory run: repo -> N validated Harbor task packages + evidence."""

from __future__ import annotations

import json
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from . import llm, stages
from .package import write_task
from .repo import RepoConfig, ensure_base, make_worktree, outcomes, upstream_head
from .stages import Settings, TaskState


def baseline_pass(work: Path, cfg: RepoConfig | None = None) -> set[str]:
    """Base-commit passing tests, computed on first use (fresh clones have no work/ cache)."""
    from .repo import CLICK, ensure_base
    cfg = cfg or CLICK
    return baseline(cfg, ensure_base(cfg, work), work)


def baseline(cfg: RepoConfig, base: Path, work: Path) -> set[str]:
    import pytest  # test ids of parametrized tests change between pytest versions
    cache = work / f"baseline-{cfg.base_commit[:12]}-pytest{pytest.__version__}.json"
    if cache.exists():
        return set(json.loads(cache.read_text()))
    wt = make_worktree(base, work / ("wt-baseline" if cfg.name == "click" else f"wt-baseline-{cfg.name}"), cfg.base_commit)
    res = outcomes(wt, cfg, [cfg.tests_dir])
    passed = sorted(k for k, v in res.items() if v == "passed")
    cache.write_text(json.dumps(passed, indent=0))
    return set(passed)


def run_task(cfg: RepoConfig, base: Path, work: Path, run_dir: Path, cand: dict, st: Settings,
             baseline_pass: set[str]) -> TaskState:
    t = TaskState(slug=cand["slug"], candidate=cand)
    t0 = time.time()
    try:
        wt_base = make_worktree(base, work / "wt" / f"{t.slug}-base", cfg.base_commit)
        wt_gold = make_worktree(base, work / "wt" / f"{t.slug}-gold", cfg.base_commit)
        s = time.time(); stages.write_spec(cfg, base, t, st); t.timings["spec"] = round(time.time() - s, 1)
        s = time.time()
        if not stages.implement(cfg, base, wt_gold, t, st, baseline_pass):
            t.status, t.reject_reason = "rejected", "reference implementation never passed the regression suite"
            return t
        t.timings["implement"] = round(time.time() - s, 1)
        ok, why = stages.complexity_gate(t.patch, st)
        t.log("complexity", why)
        if not ok:
            t.status, t.reject_reason = "rejected", "too small for the requested difficulty: " + why
            return t
        s = time.time(); stages.write_tests(cfg, t, st)
        if not stages.reconcile(cfg, base, wt_base, wt_gold, t, st, baseline_pass):
            t.status, t.reject_reason = "rejected", "tests and implementation could not be reconciled (or <6 F2P tests)"
            return t
        t.timings["tests"] = round(time.time() - s, 1)
        s = time.time(); stages.mutation_stage(cfg, wt_gold, t, st); t.timings["mutation"] = round(time.time() - s, 1)
        # final classification after any test strengthening
        o_base, o_gold = stages.classify(cfg, base, wt_base, wt_gold, t)
        f2p = sorted(k for k, v in o_gold.items() if v == "passed" and o_base.get(k) != "passed" and not k.startswith("<"))
        bad = sorted(k for k, v in o_gold.items() if v != "passed")
        if bad:
            t.status, t.reject_reason = "rejected", f"{len(bad)} feature tests fail on the reference after strengthening"
            return t
        t.f2p = f2p
        ok, why = stages.upstream_gate(cfg, base, work, t)
        t.log("upstream", why)
        if not ok:
            t.status, t.reject_reason = "rejected", "feature already exists upstream: " + why
            return t
        # the regression suite must still be fully green with the patch applied
        full = outcomes(wt_gold, cfg, [cfg.tests_dir])
        regress = sorted(k for k in baseline_pass if full.get(k) != "passed")
        if regress:
            t.status, t.reject_reason = "rejected", f"{len(regress)} regression failures with gold patch"
            return t
        t.p2p_count = len(baseline_pass)
        t.status = "ok"
        return t
    except Exception as e:  # noqa: BLE001
        t.status, t.reject_reason = "rejected", f"crash: {e}"
        t.history.append(traceback.format_exc()[-3000:])
        return t
    finally:
        t.timings["total"] = round(time.time() - t0, 1)
        stages.save(run_dir, t)


def run(cfg: RepoConfig, work: Path, out: Path, st: Settings, workers: int = 3, only: list[str] | None = None,
        candidates_from: str | None = None) -> dict:
    run_dir = work / "runs" / st.seed
    run_dir.mkdir(parents=True, exist_ok=True)
    print(f"== base: {cfg.url} @ {cfg.base_ref} {cfg.base_commit}")
    base = ensure_base(cfg, work)
    up = upstream_head(cfg, base)
    print(f"== upstream {cfg.upstream_branch} head (novelty reference): {up}")
    bpass = baseline(cfg, base, work)
    print(f"== baseline: {len(bpass)} existing tests pass at base commit")

    if candidates_from:  # reuse another run's ideas (A/B comparisons of later stages, resuming a crashed run)
        cands = json.loads((work / "runs" / candidates_from / "candidates.json").read_text())["candidates"]
        print(f"== candidates reused from run {candidates_from}")
    else:
        cands = stages.ideate(cfg, base, st)
    funnel = {"candidates": len(cands)}
    novel = []
    gate_log = []
    for c in cands:
        ok, why = stages.novelty_gate(cfg, base, c)
        gate_log.append({"slug": c["slug"], "novel": ok, "reason": why, "axis": c.get("axis"), "kind": c.get("kind")})
        if ok:
            novel.append(c)
    funnel["novel"] = len(novel)
    print(f"== ideation: {len(cands)} candidates, {len(novel)} pass the novelty gate")
    ordered = stages.select_diverse(novel, len(novel), st.n_behaviour_change)  # full diversity ordering
    if only:
        ordered = [c for c in ordered if c["slug"] in only]
    (run_dir / "candidates.json").write_text(json.dumps({"candidates": cands, "novelty": gate_log,
                                                         "order": [c["slug"] for c in ordered]}, indent=1))

    accepted: list[TaskState] = []
    rejected: list[TaskState] = []
    queue = list(ordered)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        running = {}
        while (queue or running) and len(accepted) < st.n_tasks:
            while queue and len(running) < workers and len(accepted) + len(running) < st.n_tasks:
                c = queue.pop(0)
                print(f"== start task {c['slug']} ({c.get('axis')}, {c.get('kind')})")
                running[ex.submit(run_task, cfg, base, work, run_dir, c, st, bpass)] = c
            done = next(iter(_as_completed(running)))
            c = running.pop(done)
            t = done.result()
            (accepted if t.status == "ok" else rejected).append(t)
            print(f"== {t.slug}: {t.status} {t.reject_reason}")
    funnel["attempted"] = len(accepted) + len(rejected)
    funnel["accepted"] = len(accepted)

    out.mkdir(parents=True, exist_ok=True)
    models = sorted({st.gen_model, st.test_model})
    p2p = sorted(bpass)
    for t in accepted:
        d = write_task(out, cfg, t, p2p, up, models)
        print(f"== packaged {d}")
    summary = {
        "repo": cfg.url, "base_ref": cfg.base_ref, "base_commit": cfg.base_commit, "upstream_head": up,
        "seed": st.seed, "settings": asdict(st), "funnel": funnel,
        "accepted": [t.slug for t in accepted],
        "rejected": [{"slug": t.slug, "reason": t.reject_reason} for t in rejected],
        "llm_usage": asdict(llm.USAGE),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    return summary


def package_run(cfg: RepoConfig, work: Path, out: Path, seed: str, models: list[str]) -> list[Path]:
    """Package every accepted task of a run from its saved state (e.g. after an interrupted run)."""
    run_dir = work / "runs" / seed
    base = ensure_base(cfg, work)
    up = upstream_head(cfg, base)
    p2p = sorted(baseline(cfg, base, work))
    done = []
    for sp in sorted(run_dir.glob("tasks/*/state.json")):
        t = stages.load(run_dir, sp.parent.name)
        if t.status == "ok":
            if (out / f"{cfg.name}-{t.slug}" / "task.toml").exists():
                print(f"== skip {cfg.name}-{t.slug}: already packaged (may contain reviewed edits)")
                continue
            done.append(write_task(out, cfg, t, p2p, up, models))
            print(f"== packaged {done[-1]}")
    return done


def _as_completed(futs):
    from concurrent.futures import as_completed
    return as_completed(list(futs))
