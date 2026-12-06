"""taskmint command line.

  python -m taskmint generate --n 5 --seed s1      # full factory run -> tasks/
  python -m taskmint validate tasks/               # Harbor nop/oracle matrix in Docker
  python -m taskmint report                        # evidence + dataset card
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["variants"]:  # python -m taskmint variants <mode> ... (see taskmint/variants.py)
        from .variants import main as variants_main
        return variants_main(argv[1:])
    ap = argparse.ArgumentParser(prog="taskmint")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="run the factory")
    g.add_argument("--repo", default="click")
    g.add_argument("--n", type=int, default=5)
    g.add_argument("--candidates", type=int, default=12)
    g.add_argument("--seed", default="s1")
    g.add_argument("--workers", type=int, default=3)
    g.add_argument("--gen-model", default=None)
    g.add_argument("--test-model", default=None)
    g.add_argument("--ideate-model", default=None)
    g.add_argument("--judge-model", default=None)
    g.add_argument("--solver-model", default=None, help="model for the factory's own blind-solve gate")
    g.add_argument("--all-models", default=None,
                   help="one model or failover chain for every role, e.g. 'gemini:gemini-3.6-flash|groq:openai/gpt-oss-120b'")
    g.add_argument("--difficulty", choices=["standard", "hard"], default="standard",
                   help="hard: multi-file features, gated on patch size (see stages.complexity_gate)")
    g.add_argument("--axes", nargs="*", default=[], help="restrict ideation to these axis ids")
    g.add_argument("--avoid-shipped", action="store_true", help="tell ideation which tasks already exist in --out")
    g.add_argument("--work", default=str(ROOT / "work"))
    g.add_argument("--out", default=str(ROOT / "tasks"))
    g.add_argument("--only", nargs="*", help="restrict to these candidate slugs")
    g.add_argument("--candidates-from", default=None, help="reuse the candidate ideas of an earlier run (its seed)")

    k = sub.add_parser("package", help="package accepted tasks of a (possibly interrupted) run from saved state")
    k.add_argument("--seed", required=True)
    k.add_argument("--repo", default="click")
    k.add_argument("--models", nargs="+", default=["deepseek:deepseek-flash", "deepseek:deepseek-v4-pro"])
    k.add_argument("--work", default=str(ROOT / "work"))
    k.add_argument("--out", default=str(ROOT / "tasks"))

    rc = sub.add_parser("recheck", help="re-run all gates on edited task packages")
    rc.add_argument("tasks", nargs="+")
    rc.add_argument("--work", default=str(ROOT / "work"))

    v = sub.add_parser("validate", help="Harbor nop/oracle (+probes) for task packages, in Docker")
    v.add_argument("tasks", nargs="?", default=str(ROOT / "tasks"))
    v.add_argument("--out", default=str(ROOT / "evidence" / "harbor"))
    v.add_argument("--merge", action="store_true", help="only merge evidence/validation/*.json into the matrix")
    v.add_argument("--legacy", action="store_true", help="also run every probe against the old shared-container verifier")

    r = sub.add_parser("report", help="build evidence report + dataset card")
    r.add_argument("--tasks", default=str(ROOT / "tasks"))
    r.add_argument("--work", default=str(ROOT / "work"))
    r.add_argument("--seed", default="s1")
    r.add_argument("--no-matrix", action="store_true", help="reuse evidence/cross_task_matrix.json")

    a = ap.parse_args(argv)
    if a.cmd == "generate":
        from .pipeline import run
        from .repo import REPOS
        from .stages import Settings
        st = Settings(n_tasks=a.n, n_candidates=a.candidates, seed=a.seed)
        if a.all_models:
            st.gen_model = st.ideate_model = st.test_model = st.judge_model = st.solver_model = a.all_models
        if a.solver_model:
            st.solver_model = a.solver_model
        if a.gen_model:
            st.gen_model = a.gen_model
        if a.ideate_model:
            st.ideate_model = a.ideate_model
        if a.test_model:
            st.test_model = a.test_model
        if a.judge_model:
            st.judge_model = a.judge_model
        st.difficulty, st.axes = a.difficulty, a.axes
        if a.avoid_shipped:
            import re as _re
            for toml in sorted(Path(a.out).glob("*/task.toml")) + sorted(ROOT.glob("tasks/*/task.toml")):
                m = _re.search(r'^description = "(.*)"', toml.read_text(encoding="utf-8"), _re.M)
                if m and m.group(1) not in st.avoid:
                    st.avoid.append(m.group(1))
        summary = run(REPOS[a.repo], Path(a.work), Path(a.out), st, workers=a.workers, only=a.only,
                      candidates_from=a.candidates_from)
        print(json.dumps(summary["funnel"], indent=1))
        return 0 if len(summary["accepted"]) >= a.n else 1
    if a.cmd == "recheck":
        from .recheck import recheck
        rs = [recheck(Path(t), Path(a.work)) for t in a.tasks]
        return 0 if all(r["ok"] for r in rs) else 1
    if a.cmd == "package":
        from .pipeline import package_run
        from .repo import REPOS
        package_run(REPOS[a.repo], Path(a.work), Path(a.out), a.seed, a.models)
        return 0
    if a.cmd == "validate":
        from .validate import merge_results, validate_all
        if a.merge:
            m = merge_results()
            print(f"== {m['passed']}/{m['total']} tasks pass the full validation matrix")
            return 0 if m["passed"] == m["total"] else 1
        return validate_all(Path(a.tasks), Path(a.out), legacy=a.legacy)
    if a.cmd == "report":
        from .report import build
        return build(Path(a.tasks), Path(a.work), a.seed, matrix=not a.no_matrix)
    return 2


if __name__ == "__main__":
    sys.exit(main())
