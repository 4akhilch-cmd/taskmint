"""Build deck_data.json from the taskmint repository's evidence (so the deck never drifts from it).

  python make_data.py <team> <leader>
"""
import json
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]  # repository root
sys.path.insert(0, str(R))
from taskmint import claims  # noqa: E402
from taskmint.report import variant_kind  # noqa: E402
from taskmint.repo import repo_for_task  # noqa: E402

team, leader = sys.argv[1], sys.argv[2]
EV = R / "evidence"
j = lambda p, d=None: json.loads(p.read_text(encoding="utf-8")) if p.exists() else d  # noqa: E731

val = {r["task"]: r for r in j(EV / "validation_matrix.json")["results"]}
site = (R / "dashboard/site_data.js").read_text(encoding="utf-8")
sd = json.loads(site[site.index("{"):site.rindex("}") + 1])
tasks = sorted(p for p in (R / "tasks").iterdir() if (p / "task.toml").exists())
att = {k: v for k, v in claims.solve_attempts().items() if (R / "tasks" / k).is_dir()}  # graded set

KIND = {"greenfield": "New feature from a spec", "buggy_draft": "Fix a broken WIP draft",
        "compound": "Two features in one task", "minimal_spec": "Spec without worked examples"}
rows: dict[tuple, dict] = {}
repos: dict[str, dict] = {}
f2p_total = 0
for t in tasks:
    cfg = repo_for_task(t)
    v = val[t.name]
    f2p = len(json.loads((t / "tests/fail_to_pass.json").read_text()))
    p2p = len(json.loads((t / "tests/pass_to_pass.json").read_text()))
    f2p_total += f2p
    rp = repos.setdefault(cfg.slug, {"slug": cfg.slug, "ref": cfg.base_ref, "tasks": 0, "p2p": p2p})
    rp["tasks"] += 1
    k = variant_kind(t)
    row = rows.setdefault((k, cfg.name), {"kind": KIND.get(k, k), "repo": cfg.name, "tasks": 0, "f2p": 0,
                                         "harbor": 0, "solved": 0, "attempts": 0})
    row["tasks"] += 1
    row["f2p"] += f2p
    row["harbor"] += bool(v["pass"])
    a = att.get(t.name, [])
    row["solved"] += sum(x == 1.0 for _, x in a)
    row["attempts"] += len(a)

probes = [(t, k, p) for t, r in val.items() for k, p in (r.get("probes") or {}).items()]
earlier = [p for r in val.values() for e in r.get("earlier_runs") or [] if len(e.get("probes") or {}) >= 20
           for p in e["probes"].values()]
all_att = [x for v in att.values() for _, x in v]
models = sorted({m for v in att.values() for m, _ in v})
metas = [j(t / "tests/sealed.json") for t in tasks]
import re as _re
def _mut(t):
    f = EV / "mutation" / f"{t.name}.json"
    if f.exists():
        return claims.mscore(j(f, {}))
    m = _re.search(r"^mutation_score = ([0-9.]+)", (t / "task.toml").read_text(encoding="utf-8"), _re.M)
    return float(m.group(1)) if m else None
mut = [x for x in (_mut(t) for t in tasks) if x is not None]
fn = (j(EV / "funnel.json", {}) or {}).get("funnel") or sd.get("funnel") or {}
r12 = j(R / "evidence" / "redteam_r12.json", {})
data = {
    "team": team, "leader": leader,
    "repo": "github.com/4akhilch-cmd/taskmint", "harbor_version": "0.25.0",
    "n_tasks": len(tasks), "repos": list(repos.values()), "f2p_total": f2p_total,
    "kind_rows": sorted(rows.values(), key=lambda r: (list(KIND.values()).index(r["kind"]), r["repo"])),
    "harbor_pass": sum(bool(r["pass"]) for r in val.values()),
    "nop_ok": sum((r.get("nop") or {}).get("reward") == 0.0 for r in val.values()),
    "oracle_ok": sum((r.get("oracle") or {}).get("reward") == 1.0 for r in val.values()),
    "probe_runs": len(probes), "probe_held": sum(claims._held(p) for _, _, p in probes),
    "probe_kinds": len({k for _, k, _ in probes}),
    "earlier_runs": len(earlier), "earlier_held": sum(claims._held(p) for p in earlier),
    "asserts_sealed": sum(m["asserts_sealed"] for m in metas), "asserts_total": sum(m["asserts_total"] for m in metas),
    "solves": sum(x == 1.0 for x in all_att), "attempts": len(all_att), "n_models": len(models), "models": models,
    "mutation_avg": f"{sum(mut) / len(mut):.2f}" if mut else "-",
    "max_off_diag": (j(EV / "cross_task_matrix.json", {}) or {}).get("max_off_diagonal"),
    "n_originals": sum(variant_kind(t) == "greenfield" for t in tasks),
    "div": (j(EV / "diversity.json", {}) or {}).get("max", {}),
    "funnel": [["Feature ideas", fn.get("candidates")], ["Novel (absent upstream)", fn.get("novel")],
               ["Built end-to-end", fn.get("attempted")], ["Passed every gate unattended", fn.get("passed_gates")],
               ["Shipped after repair + review", fn.get("shipped")]],
    "usage": sd.get("usage", {}),
    "redteam": r12,
}
Path(__file__).with_name("deck_data.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in data.items() if k not in ("kind_rows", "div", "redteam", "usage", "models")}, indent=1))
for r in data["kind_rows"]:
    print(r)
