"""Build deck_data.json from the taskmint repository's evidence (so the deck never drifts from it)."""
import json
import re
import sys
import tomllib
from pathlib import Path

R = Path(r"C:\dev\innodata\taskmint")
team, leader, cost = sys.argv[1], sys.argv[2], sys.argv[3]

val = {r["task"]: r for r in json.loads((R / "evidence/validation_matrix.json").read_text())["results"]}
div = json.loads((R / "evidence/diversity.json").read_text())["max"]
ctm = json.loads((R / "evidence/cross_task_matrix.json").read_text())
blind = json.loads((R / "evidence/blind_solves.json").read_text())
tasks = []
for t in sorted((R / "tasks").iterdir()):
    meta = tomllib.loads((t / "task.toml").read_text(encoding="utf-8"))
    m = meta["metadata"]
    patch = (t / "solution/solution.patch").read_text(encoding="utf-8")
    files = sorted({f.split("/")[-1] for f in re.findall(r"^\+\+\+ b/(\S+)", patch, re.M)})
    v = val[t.name]
    g = lambda k: "-" if v.get(k) is None else f"{v[k]['reward']:.1f}"
    f2p = len(json.loads((t / "tests/fail_to_pass.json").read_text()))
    tasks.append({
        "name": t.name.removeprefix("click-"), "title": meta["task"]["description"], "axis": m["axis"],
        "kind": m["task_type"].replace("_", " "), "difficulty": m["difficulty"], "files": ", ".join(files),
        "f2p": f2p, "mutation": f"{float(m['mutation_score']):.2f}",
        "nop": g("nop"), "oracle": g("oracle"), "tamper": g("tamper"), "sabotage": g("sabotage"),
        "pass": v["pass"], "p2p": v["calibration"]["p2p"],
        "blind": f"{blind[t.name]['reward']:.1f}" if t.name in blind else "-",
    })

states = [json.loads(p.read_text(encoding="utf-8")) for p in (R / "work/runs").glob("*/tasks/*/state.json")]
ideas = sum(len(json.loads((p).read_text())["candidates"]) for p in (R / "work/runs").glob("*/candidates.json"))
real = [s for s in states if not (s.get("reject_reason") or "").startswith("crash:")]
passed_gates = sum(s["status"] == "ok" for s in states)
data = {
    "team": team, "leader": leader, "cost": cost,
    "repo": "github.com/4akhilch-cmd/taskmint",
    "harbor_version": "0.25.0",
    "n_tasks": len(tasks), "f2p_total": sum(t["f2p"] for t in tasks), "p2p": tasks[0]["p2p"],
    "harbor_pass": sum(t["pass"] for t in tasks),
    "mutation_avg": f"{sum(float(t['mutation']) for t in tasks) / len(tasks):.2f}",
    "max_off_diag": ctm["max_off_diagonal"],
    "div": div,
    "funnel": [["Feature ideas", ideas], ["Built end-to-end", len(real)], ["Passed all gates", passed_gates],
               ["Passed review", len(tasks)]],
    "tasks": tasks,
}
Path(__file__).with_name("deck_data.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
print(json.dumps({k: data[k] for k in ("n_tasks", "f2p_total", "p2p", "harbor_pass", "mutation_avg", "max_off_diag", "funnel")}, indent=1))
