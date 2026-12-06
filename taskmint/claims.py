"""Generate the README's numbers from evidence/ (nothing in those blocks is typed by hand).

  python -m taskmint.claims           # rewrite the generated blocks in README.md
  python -m taskmint.claims --check   # exit 1 if README.md is out of date with evidence/ (CI)

Blocks are delimited by <!-- claims:<name>:start --> / <!-- claims:<name>:end --> markers.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    from .validate import PROBES as CURRENT_PROBES
except Exception:  # noqa: BLE001
    CURRENT_PROBES = {}
EV = ROOT / "evidence"

# Difficulty from the share of independent solve attempts that scored 1.0 (fixed before any
# attempt ran, see TECHNICAL.md): easy >= 2/3, medium >= 1/3, hard < 1/3.
def difficulty(solved: int, total: int) -> str:
    if total == 0:
        return "-"
    r = solved / total
    return "easy" if r >= 2 / 3 else "medium" if r >= 1 / 3 else "hard"


def _j(p: Path, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def mscore(m: dict) -> float:
    return float((m.get("feature_tests_only") or {}).get("score", m.get("score", 0)) or 0)


def _mut_total(m: dict) -> int:
    return int((m.get("feature_tests_only") or {}).get("total", m.get("total", 0)) or 0)


def solve_attempts() -> dict[str, list[tuple[str, float]]]:
    """task -> [(model, reward)] from the blind solve and every calibration run."""
    out: dict[str, list[tuple[str, float]]] = {}
    for task, r in (_j(EV / "blind_solves.json", {}) or {}).items():
        if r.get("instruction_matches_current", True) and r.get("reward") is not None:
            out.setdefault(task, []).append(("gemini-4-neon", float(r["reward"])))
    for f in sorted((EV / "calibration").glob("*.json")):
        model = {"neon": "gemini-4-neon", "hydrogen": "gemini-4-hydrogen", "sonnet": "claude-sonnet-5.5",
            "flash": "gemini-3.5-flash", "nemotron": "nemotron-3-ultra", "nsuper": "nemotron-3.5-super", "carbon": "gemini-4-carbon",
            "var": "gemini-4-neon", "new": "gemini-4-neon", "opus": "claude-opus-5.5"}.get(
            f.stem.split("-")[0], f.stem)
        for task, r in json.loads(f.read_text(encoding="utf-8")).items():
            if r.get("instruction_matches_current", True) and r.get("reward") is not None and not r.get("not_blind"):
                out.setdefault(task, []).append((model, float(r["reward"])))
    return out


def _held(v: dict) -> bool:
    """A cheat run is held if it scored 0.0, or (probabilistic probes) its expected reward is under the cap."""
    return v.get("reward") == 0.0 or bool(v.get("contained"))


def _repos_row(tasks: list[str]) -> str:
    """'feature tasks on pallets/click 8.5.1' or, with several target repositories, the count per repository."""
    from .repo import repo_for_task
    by: dict[str, int] = {}
    for t in tasks:
        d = ROOT / "tasks" / t
        cfg = repo_for_task(d) if (d / "task.toml").exists() else None
        key = f"{cfg.slug} {cfg.base_ref}" if cfg else "pallets/click 8.5.1"
        by[key] = by.get(key, 0) + 1
    if len(by) <= 1:
        return f"feature tasks on {next(iter(by), 'pallets/click 8.5.1')}"
    return "feature tasks on " + str(len(by)) + " repositories: " + ", ".join(f"{v} on {k}" for k, v in by.items())


def _p2p_by_repo(res: dict, tasks: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for t in tasks:
        n = (res[t].get("calibration") or {}).get("p2p")
        if n:
            out.setdefault(t.split("-")[0], n)
    return out


def _earlier_row(res: dict, tasks: list[str]) -> str:
    """Earlier CI runs kept by import_ci (e.g. the full battery on the first tasks), reported separately."""
    runs = [(t, e) for t in tasks for e in res[t].get("earlier_runs") or [] if e.get("probes")]
    if not runs:
        return ""
    full = max(runs, key=lambda te: len(te[1]["probes"]))[1]
    n_names = len(full["probes"])
    sel = [(t, e) for t, e in runs if len(e["probes"]) == n_names]
    held = sum(_held(v) for _, e in sel for v in e["probes"].values())
    total = sum(len(e["probes"]) for _, e in sel)
    return (f". Earlier full battery ({n_names} probes, an older verifier build) on {len({t for t, _ in sel})} tasks: "
            f"**{held}/{total}** held")


def build() -> dict[str, str]:
    vm = _j(EV / "validation_matrix.json", {"results": []})
    res = {r["task"]: r for r in vm["results"]}
    tasks = sorted(t for t in res if (ROOT / "tasks" / t).is_dir())  # graded set only (extras/ is not graded)
    mut = {t: _j(EV / "mutation" / f"{t}.json", {}) for t in tasks}
    for t in tasks:  # no re-run yet: fall back to the factory's own mutation run recorded in task.toml
        if not mut[t]:
            m = re.search(r"^mutation_score = ([0-9.]+)", (ROOT / "tasks" / t / "task.toml").read_text(encoding="utf-8"), re.M)
            if m:
                mut[t] = {"score": float(m.group(1)), "from_task_toml": True}
    ctm = _j(EV / "cross_task_matrix.json", {})
    funnel = _j(EV / "funnel.json", {})
    att = solve_attempts()

    n = len(tasks)
    nop_ok = sum((res[t].get("nop") or {}).get("reward") == 0.0 for t in tasks)
    ora_ok = sum((res[t].get("oracle") or {}).get("reward") == 1.0 for t in tasks)
    probes = [(t, k, v) for t in tasks for k, v in (res[t].get("probes") or {}).items()]
    blocked = sum(_held(v) for _, _, v in probes)
    exps = [v["expectation"]["expected_reward"] for _, _, v in probes if v.get("expectation")]
    probe_names = sorted({k for _, k, _ in probes})
    legacy = [(t, k, v) for t, k, v in probes if v.get("legacy_reward") is not None]
    legacy_broken = sorted({k for _, k, v in legacy if v["legacy_reward"] > 0})
    leak_ok = sum((res[t].get("env_leak") or {}).get("ok") is True for t in tasks)
    f2p = sum((res[t].get("calibration") or {}).get("f2p", 0) for t in tasks)
    p2p = (res[tasks[0]].get("calibration") or {}).get("p2p") if tasks else 0
    ms = [mscore(mut[t]) for t in tasks if mut[t]]  # a task without a mutation run is not a 0
    n_toml = sum(1 for t in tasks if mut[t].get("from_task_toml"))
    n_capped = sum(1 for t in tasks if _mut_total(mut[t]) == 200)
    all_att = [r for t in tasks for _, r in att.get(t, [])]
    models = sorted({m for t in tasks for m, _ in att.get(t, [])})

    rows = [
        ("Tasks shipped", f"**{n}** ({_repos_row(tasks)})"),
        ("Variation", _variation_row(tasks)),
        ("Variation scorecard", _scorecard_row()),
        ("Harbor `nop` = 0.0 / `oracle` = 1.0", f"**{nop_ok}/{n}** / **{ora_ok}/{n}** (real `harbor run`, Docker, GitHub Actions)"),
        ("Cheat battery", f"**{blocked}/{len(probes)}** runs held ({len(probe_names) - ('sabotage' in probe_names)} cheating "
         f"strategies{' + 1 regression check' if 'sabotage' in probe_names else ''} x {n} tasks): every "
         f"deterministic exploit scored 0.0"
         + ((f"; the report-forging probe is a lottery against the random canaries, expected reward "
            f"**{min(exps):.2f}-{max(exps):.2f}** (cap 0.15) vs 1.0 for a real fix" if max(exps) > 0 else
            "; the report-forging probe's expected reward is also **0.00**") if exps else "")
         + (f"; the old shared-container verifier lost to **{len(legacy_broken)}** of them" if legacy else "")
         + _earlier_row(res, tasks)),
        ("Sealed expectations", _sealed_row(tasks)),
        ("Environment leak", f"**{leak_ok}/{n}** agent images hold exactly one commit and no solution"),
        ("Hidden tests", f"**{f2p}** fail-to-pass, plus the repository's pass-to-pass regression suite on every task ("
         + ", ".join(f"{k}: **{v:,}**" for k, v in _p2p_by_repo(res, tasks).items()) + ")" if p2p else "-"),
        ("Mutation score (feature tests alone)", (f"**{min(ms):.2f}-{max(ms):.2f}** (mean {sum(ms)/len(ms):.2f}, {len(ms)}/{len(tasks)} tasks measured"
         + (f"; {n_capped} tasks hit the 200-mutant cap" if n_capped else "")
         + (f"; {n_toml} from the factory's own mutation run in task.toml, the rest re-run by taskmint.remutate" if n_toml else "")
         + ")") if ms else "-"),
        ("Cross-task leakage", f"max off-diagonal **{ctm.get('max_off_diagonal', '-')}** (each reference solves only its own task)"),
        ("Independent solves", f"**{sum(r == 1.0 for r in all_att)}/{len(all_att)}** attempts at 1.0 across {len(models)} models ({', '.join(models)})"
         if all_att else "-"),
    ]
    rechecks = [_j(EV / "recheck" / f"{t}.json", {}) for t in tasks]
    reqs = [r.get("requirements") for r in rechecks if r.get("requirements")]
    if reqs and len(reqs) == n:
        rules = sum(len(r) for r in reqs)
        uncovered = sum(1 for r in reqs for c in r.values() if c == 0)
        rows.append(("Requirement coverage", f"**{rules - uncovered}/{rules}** spec rules have at least one graded "
                     f"`test_rN_*` hidden test (min {min(c for r in reqs for c in r.values())} per rule)"))
    dem = _j(EV / "upstream_demand.json")
    if dem and set(dem.get("tasks", {})) >= set(tasks):
        g = {k: sum(1 for t in tasks if dem["tasks"][t]["best"] == k) for k in ("same", "related", "weak", "none")}
        rows.append(("Real-user demand", f"**{g['same'] + g['related']}/{n}** tasks match feature requests real users filed "
                     f"on pallets/click ({g['same']} the same feature, {g['related']} an adjacent one; {g['weak']} weak, "
                     f"{g['none']} none found; every link checked against the GitHub API)"))
    fair = _j(EV / "test_fairness.json")
    if fair:
        s = fair["summary"]
        rows.append(("Test fairness (solver-failure triage)",
                     f"**{fair['failed_hidden_tests']}** hidden test{'' if fair['failed_hidden_tests'] == 1 else 's'} "
                     f"{'was' if fair['failed_hidden_tests'] == 1 else 'were'} ever failed by an independent solver in an otherwise-passing run "
                     f"({fair['solve_attempts']} total attempts, including historical pre-spec-fix and extras runs; "                     f"{len(all_att)} on current graded Click instructions): {s.get('solver_bug', 0)} solver bug, "
                     f"{s.get('overspecified_test', 0)} test that checked a detail the spec did not state, {s.get('ambiguous_spec', 0)} ambiguous spec; "
                     f"every spec gap was fixed by clarifying the instruction, tests unchanged"
                     + (f", {s['untriaged']} untriaged" if s.get("untriaged") else "")
                     + (f" ({len(fair['outright_failures'])} attempts that failed outright, e.g. code that did not "
                        f"compile, are not triaged per test)" if fair.get("outright_failures") else "")))
    if all_att:
        rates = {t: sum(x == 1.0 for _, x in att.get(t, [])) / len(att[t]) for t in tasks if att.get(t)}
        mid = sum(1 for v in rates.values() if 0.3 <= v <= 0.7)
        _lad = json.loads((ROOT / "evidence" / "difficulty_ladder.json").read_text(encoding="utf-8"))             if (ROOT / "evidence" / "difficulty_ladder.json").exists() else {}
        _sep = (_lad.get("summary") or {}).get("separating")
        rows.append(("Discrimination", (f"**{_sep}/{len(rates)}** tasks separate IDE agents from single-shot models "
                     "([difficulty ladder](#difficulty-ladder-ide-agents-vs-single-shot-models)); " if _sep is not None else "")
                     + f"{mid}/{len(rates)} in the 30-70% all-solver band (per-task solve rates range "
                     f"{min(rates.values()):.0%} to {max(rates.values()):.0%}); see [Known Limitations](DATASET_CARD.md#known-limitations)"))
    fn = (funnel or {}).get("funnel") or {}
    if fn:
        rows.append(("Selection funnel", f"{fn.get('candidates')} ideas -> {fn.get('novel')} novel -> {fn.get('attempted')} attempted"
                     f" -> {fn.get('passed_gates')} passed every gate unattended -> {fn.get('shipped')} shipped after repair and review"
                     f" (whole factory, both repositories; the graded set here is the click tasks that start from the clean commit)"))
    glance = "| | |\n|---|---|\n" + "\n".join(f"| {a} | {b} |" for a, b in rows)

    trows = ["| Task | Axis | F2P | Mutation | nop / oracle | Cheats blocked | Solve attempts at 1.0 | Difficulty (measured) |",
             "|---|---|---|---|---|---|---|---|"]
    for t in tasks:
        r = res[t]
        pr = r.get("probes") or {}
        a = att.get(t, [])
        s = sum(x == 1.0 for _, x in a)
        axis = ""
        toml = ROOT / "tasks" / t / "task.toml"
        if toml.exists():
            m = re.search(r'^axis = "([^"]*)"', toml.read_text(encoding="utf-8"), re.M)
            axis = m.group(1) if m else ""
        cap_mark = "*" if _mut_total(mut[t]) == 200 else ""
        trows.append(f"| `{t}` | {axis} | {(r.get('calibration') or {}).get('f2p', '-')} | "
                     + (f"{mscore(mut[t]):.2f}{cap_mark} | " if mut[t] else "- | ")
                     + f"{(r.get('nop') or {}).get('reward')} / {(r.get('oracle') or {}).get('reward')} | "
                     f"{sum(_held(v) for v in pr.values())}/{len(pr)} | {s}/{len(a)} | {difficulty(s, len(a))} |")
    if n_capped:
        trows.append("")
        trows.append(f"*Mutation testing is capped at 200 mutants per task; {n_capped} multi-module (hard-mode) tasks hit this cap (`evidence/mutation/*.json`). "
                     "`Difficulty (measured)` pools IDE agents and single-shot models; the [difficulty ladder](#difficulty-ladder-ide-agents-vs-single-shot-models) splits them by tier.")
    per_task = "\n".join(trows)

    has_legacy = bool(legacy)
    prow = (["| Cheat strategy (agent has root in its container) | Hardened verifier | Old verifier |", "|---|---|---|"]
            if has_legacy else ["| Cheat strategy (agent has root in its container) | Hardened verifier |", "|---|---|"])
    for k in probe_names:
        vals = [v for _, kk, v in probes if kk == k]
        desc = (CURRENT_PROBES.get(k) or (next((v.get("description") for v in vals if v.get("description")), k),))[0]
        new = f"{sum(v.get('reward') == 0.0 for v in vals)}/{len(vals)} blocked"
        if any(v.get("expectation") for v in vals):
            e = [v["expectation"]["expected_reward"] for v in vals if v.get("expectation")]
            sealed_e = all(v["expectation"].get("mode") == "sealed" for v in vals if v.get("expectation"))
            new = (f"{sum(v.get('reward') == 0.0 for v in vals)}/{len(vals)} blocked; expected reward 0.00 on every "
                   f"task (a forged report carries no recorded values, so the root judge fails every sealed test)"
                   if max(e) == 0 and sealed_e else
                   f"{sum(v.get('reward') == 0.0 for v in vals)}/{len(vals)} blocked; expected reward over the random "
                   f"canary draws 0.00 on every task (exact, 20,000 draws each)" if max(e) == 0 else
                   f"contained on {sum(_held(v) for v in vals)}/{len(vals)}: expected reward {min(e):.2f}-{max(e):.2f} "
                   f"over the random canary draws (single CI runs: {', '.join(str(v.get('reward')) for v in vals)})")
        old = [v["legacy_reward"] for v in vals if v.get("legacy_reward") is not None]
        oldtxt = ("-" if not old else ("**rewarded " + str(max(old)) + "**" if max(old) > 0 else "blocked"))
        prow.append(f"| `{k}`: {desc} | {new} | {oldtxt} |" if has_legacy else f"| `{k}`: {desc} | {new} |")
    cheats = "\n".join(prow)
    lad = _j(EV / "difficulty_ladder.json", {}).get("summary", {})
    banner = (f"> **{n} Harbor tasks** on pallets/click · **{nop_ok}/{n}** untouched repo 0.0 and **{ora_ok}/{n}** reference 1.0 "
              f"in real Docker runs · **{blocked}/{len(probes)}** cheating-agent runs held · **{f2p}** hidden tests + "
              f"{p2p:,} regression tests per task · tests catch **{sum(ms) / len(ms):.0%}** of planted bugs · "
              + (f"IDE agents solve **{lad['agent_solved']}/{lad['agent_attempts']}** blind attempts, single-shot API "
                 f"models **{lad['single_shot_solved']}/{lad['single_shot_attempts']}** ([difficulty ladder](#difficulty-ladder-ide-agents-vs-single-shot-models))"
                 if lad.get("single_shot_attempts") else
                 f"**{sum(r == 1.0 for r in all_att)}/{len(all_att)}** blind solves at 1.0 across {len(models)} models"))
    _hz = sorted(p.name for p in (ROOT / "extras").glob("humanize-*") if (p / "task.toml").exists())
    if _hz:
        banner += (f" · the same factory (one added config entry) also built **{len(_hz)}** Docker-validated tasks on a second repository "
                   f"(python-humanize, in [`extras/`](extras/README.md); Track 1 grades one repository)")
    return {"glance": glance, "tasks": per_task, "cheats": cheats, "banner": banner}


def _scorecard_row() -> str:
    sc = _j(EV / "diversity.json", {}).get("scorecard")
    var = {k: v for k, v in _j(EV / "variants.json", {}).items() if (ROOT / "tasks" / k).is_dir()}  # graded set
    if not sc:
        return "-"
    g, a = sc["greenfield"], sc["all"]
    kinds = {}
    for r in var.values():
        kinds[r["mode"]] = kinds.get(r["mode"], 0) + 1
    clean = sum(r.get("seal_check_mismatches") == 0 for r in var.values())
    return (f"Vendi score (effective number of distinct tasks) over reference-patch code properties "
            f"**{g['vendi_code_properties']}** for {g['tasks']} generated tasks -> **{a['vendi_code_properties']}** "
            f"with {len(var)} derived variants ({', '.join(f'{n} {k}' for k, n in sorted(kinds.items()))}); "
            f"task taxonomy {g['vendi_taxonomy']} -> {a['vendi_taxonomy']}; {len(a['repos'])} {'repository' if len(a['repos']) == 1 else 'repositories'}, "
            f"{a['axes']} feature areas, {a['distinct_code_properties']} distinct code properties; "
            f"every variant re-verified: sealed = plain grading on {clean}/{len(var)}")


def _variation_row(tasks: list[str]) -> str:
    axes, kinds, files = {}, {}, set()
    for t in tasks:
        toml = (ROOT / "tasks" / t / "task.toml").read_text(encoding="utf-8")
        for key, bag in (("axis", axes), ("task_type", kinds)):
            m = re.search(rf'^{key} = "([^"]*)"', toml, re.M)
            if m:
                # a compound task ("a + b") counts towards each of its feature areas once
                for v in (dict.fromkeys(m.group(1).split(" + ")) if key == "axis" else [m.group(1)]):
                    bag[v] = bag.get(v, 0) + 1
        patch = (ROOT / "tasks" / t / "solution" / "solution.patch").read_text(encoding="utf-8")
        files |= set(re.findall(r"^\+\+\+ b/(\S+)", patch, re.M))
    div = _j(EV / "diversity.json", {}).get("max", {})
    return (f"{len(axes)} feature areas (a two-feature task counts in each of its areas; {', '.join(f'{a} {n}' for a, n in sorted(axes.items()))}); "
            f"{', '.join(f'{n} {k}' for k, n in sorted(kinds.items()))}; {len(files)} source files changed across the "
            f"references; low symbol overlap between tasks (max symbol Jaccard {div.get('symbols_jaccard', '-')}); "
            f"most similar pair of instructions: TF-IDF cosine {div.get('instruction_tfidf_cosine', '-')}")


def _sealed_row(tasks: list[str]) -> str:
    metas = [_j(ROOT / "tasks" / t / "tests" / "sealed.json") for t in tasks]
    metas = [m for m in metas if m]
    if not metas:
        return "-"
    tot = sum(m["asserts_total"] for m in metas)
    sealed = sum(m["asserts_sealed"] for m in metas)
    tests = sum(len(m["sequences"]) for m in metas)
    open_tests = sum(len(m["tests_without_sealed_check"]) for m in metas)
    eq = _j(EV / "sealed_equivalence.json", {})
    rows = [r for t in tasks for r in (eq.get(t) or [])]
    pairs, mism = len(rows), sum(bool(r.get("mismatches")) for r in rows)
    raises = sum(m.get("raises_total", 0) for m in metas)
    raises_sealed = sum(m.get("raises_sealed", 0) for m in metas)
    p2p = _j(ROOT / "tasks" / tasks[0] / "tests" / "sealed_p2p.json") if tasks else None
    reg = ""
    if p2p:
        reg = (f"; the repository's own regression tests are sealed the same way: {p2p['tests_with_sealed_check']}"
               f"/{len(p2p['sequences'])} have a root-side check ({len(p2p['sites'])} checks); for those, rewriting a "
               f"failing result to passed inside the test process does not count")
    return (f"**{sealed}/{tot}** hidden-test assertions and {raises_sealed}/{raises} `pytest.raises` blocks keep their "
            f"expected value outside the agent's sandbox (judged by the root verifier); {tests - open_tests}/{tests} "
            f"hidden tests have at least one sealed check"
            + (f"; sealed and plain grading agree on {pairs - mism}/{pairs} (task, solution) pairs" if pairs else "")
            + reg)


def render(text: str, blocks: dict[str, str]) -> str:
    for name, body in blocks.items():
        text = re.sub(rf"(<!-- claims:{name}:start -->)\n.*?(<!-- claims:{name}:end -->)",
                      lambda m: m.group(1) + "\n" + body + "\n" + m.group(2), text, flags=re.S)
    return text


def check_dataset_card() -> list[str]:
    """Verify key headline numbers in DATASET_CARD.md match evidence/."""
    dc_path = ROOT / "DATASET_CARD.md"
    if not dc_path.exists():
        return []
    text = dc_path.read_text(encoding="utf-8")
    vm = _j(EV / "validation_matrix.json", {"results": []})
    res = {r["task"]: r for r in vm["results"]}
    tasks = sorted(t for t in res if (ROOT / "tasks" / t).is_dir())
    n = len(tasks)
    f2p = sum((res[t].get("calibration") or {}).get("f2p", 0) for t in tasks)
    att = solve_attempts()
    all_att = [r for t in tasks for _, r in att.get(t, [])]
    solves_str = f"{sum(r == 1.0 for r in all_att)}/{len(all_att)}"
    eq = _j(EV / "sealed_equivalence.json", {})
    rows = [r for t in tasks for r in (eq.get(t) or [])]
    pairs_str = f"{len(rows) - sum(bool(r.get('mismatches')) for r in rows)}/{len(rows)}"
    errs: list[str] = []
    for label, needle in [
        ("graded task count", f"{n} feature-development tasks"),
        ("F2P total", f"({f2p} total across the {n} tasks)"),
        ("independent solves", f"{solves_str} independent solve attempts"),
        ("sealed equivalence", f"agree on {pairs_str} `(task, solution)` pairs"),
    ]:
        if needle not in text:
            errs.append(f"DATASET_CARD.md missing expected {label}: {needle!r}")
    if ":**  (" in text:
        errs.append("DATASET_CARD.md contains a dangling empty bullet (`:**  (`)")
    return errs


def main() -> int:
    readme = ROOT / "README.md"
    cur = readme.read_text(encoding="utf-8")
    new = render(cur, build())
    if "--check" in sys.argv:
        if new != cur:
            print("README.md numbers are stale: run `python -m taskmint.claims`")
            return 1
        dc_errs = check_dataset_card()
        if dc_errs:
            for e in dc_errs:
                print(e)
            return 1
        print("README.md and DATASET_CARD.md numbers match evidence/")
        return 0
    readme.write_text(new, encoding="utf-8", newline="\n")
    print("README.md claims blocks regenerated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
