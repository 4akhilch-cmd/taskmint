"""Import a harbor-validation CI run's artifacts into the repo.

  python -m taskmint.import_ci <downloaded-artifacts-dir>     (from `gh run download <run-id> -D <dir>`)

Per task: the Linux-calibrated tests/{fail_to_pass,pass_to_pass,canary}.json, evidence/validation/<task>.json,
and the verifier outputs of every Harbor run (nop, oracle, each cheat probe) into
evidence/harbor-logs/<task>/<run>/{grading.json,reward.txt,test-stdout.txt}. Canary pools are re-checked with
canary.honest_pass_risk. Then run `python -m taskmint validate --merge`, `report`, `claims`.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from .canary import honest_pass_risk

ROOT = Path(__file__).resolve().parent.parent


def import_dir(src: Path) -> None:
    for art in sorted(p for p in src.iterdir() if p.name.startswith("validation-")):
        task = art.name.removeprefix("validation-")
        dst_task = ROOT / "tasks" / task
        if not dst_task.is_dir():  # every repository's tasks (click-*, humanize-*), nothing else
            continue
        sealed = (dst_task / "tests" / "sealed_p2p.json").exists()
        for f in (art / "tasks" / task / "tests").glob("*.json"):
            if sealed and f.name in ("fail_to_pass.json", "pass_to_pass.json"):
                # graded lists of a sealed task are fixed by the clean-checkout seal run; CI only verifies them
                if json.loads(f.read_text()) != json.loads((dst_task / "tests" / f.name).read_text()):
                    print(f"{task}: CI {f.name} differs from the sealed list; kept the sealed list")
                continue
            shutil.copy(f, dst_task / "tests" / f.name)
        pool_f = dst_task / "tests" / "canary.json"
        pool = json.loads(pool_f.read_text(encoding="utf-8"))
        risky = [v for v in pool["variants"] if honest_pass_risk(v)]
        if risky:
            pool["variants"] = [v for v in pool["variants"] if not honest_pass_risk(v)]
            pool_f.write_text(json.dumps(pool, indent=1) + "\n", encoding="utf-8", newline="\n")
        val = art / "evidence" / "validation" / f"{task}.json"
        (ROOT / "evidence" / "validation").mkdir(parents=True, exist_ok=True)
        shutil.copy(val, ROOT / "evidence" / "validation" / val.name)
        runs = 0
        for run_dir in sorted(p for p in (art / "evidence" / "harbor" / task).iterdir() if p.is_dir()):
            ver = next(run_dir.glob("*/*/verifier"), None)
            if ver is None:
                continue
            out = ROOT / "evidence" / "harbor-logs" / task / run_dir.name
            out.mkdir(parents=True, exist_ok=True)
            for name in ("grading.json", "reward.txt", "test-stdout.txt"):
                if (ver / name).exists():
                    shutil.copy(ver / name, out / name)
            runs += 1
        print(f"{task}: tests/*.json, validation, {runs} harbor runs imported"
              + (f"; dropped {len(risky)} risky canary variants" if risky else ""))


if __name__ == "__main__":
    import_dir(Path(sys.argv[1]))
