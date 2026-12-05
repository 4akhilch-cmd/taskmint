"""Audit stage (spec/test fairness + coverage), applied to packaged tasks.

For each task package:
  1. LLM audit (judge model, a different model from the test writer) proposes spec edits,
     clarifications and tests to drop (tests that pin down internals or unstated details).
  2. Edits are applied; requirements without tests get new tests from the test writer.
  3. Deterministic re-validation on the host: tests are re-classified on base and gold;
     the test file is pruned to exactly the FAIL_TO_PASS set; every requirement R1..Rn
     must have at least one graded `test_r<N>_*` test (coverage gate); regression suite green.
  4. Package files are rewritten; an audit record goes to evidence/audit/<task>.json.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from . import llm, stages
from .package import write_task
from .repo import CLICK, ensure_base, make_worktree, outcomes, apply_patch, reset_clean, upstream_head
from .stages import SYSTEM, Settings, TaskState, prompt

ROOT = Path(__file__).resolve().parent.parent


def requirement_ids(instruction: str) -> list[int]:
    return sorted({int(n) for n in re.findall(r"\bR(\d+)\b", instruction)})


def coverage(instruction: str, f2p: list[str]) -> tuple[list[int], dict[int, int]]:
    reqs = requirement_ids(instruction)
    counts = {r: 0 for r in reqs}
    for t in f2p:
        m = re.search(r"::test_r(\d+)_", t)
        if m and int(m.group(1)) in counts:
            counts[int(m.group(1))] += 1
    return [r for r in reqs if counts[r] == 0], counts


def audit_task(task_dir: Path, st: Settings, work: Path, rounds: int = 2) -> dict:
    from .repo import repo_for_task
    cfg = repo_for_task(task_dir)
    base = ensure_base(cfg, work)
    slug = task_dir.name.removeprefix(f"{cfg.name}-")
    state_file = next((work / "runs").glob(f"*/tasks/{slug}/state.json"), None)
    t = TaskState(**json.loads(state_file.read_text(encoding="utf-8"))) if state_file else TaskState(slug=slug, candidate={})
    t.instruction = (task_dir / "instruction.md").read_text(encoding="utf-8")
    t.patch = (task_dir / "solution" / "solution.patch").read_text(encoding="utf-8")
    t.tests = next((task_dir / "tests" / "feature").glob("*.py")).read_text(encoding="utf-8")
    record: dict = {"task": task_dir.name, "rounds": []}

    wt_base = make_worktree(base, work / "wt" / f"{slug}-abase", cfg.base_commit)
    wt_gold = make_worktree(base, work / "wt" / f"{slug}-agold", cfg.base_commit)
    apply_patch(wt_gold, t.patch)
    from .pipeline import baseline_pass
    bpass = baseline_pass(work, cfg)

    for rnd in range(rounds):
        p = prompt("audit", cfg, base_ref=cfg.base_ref, instruction=t.instruction, patch=t.patch[:40000], tests=t.tests)
        v = llm.extract_json(llm.complete(st.judge_model, SYSTEM, p, role="audit", temperature=0.1,
                                          json_mode=True, salt=f"audit:{rnd}"))
        applied = 0
        for e in v.get("spec_edits", []):
            f, r = e.get("find", ""), e.get("replace", "")
            if f and f in t.instruction:
                t.instruction = t.instruction.replace(f, r, 1)
                applied += 1
        adds = [s for s in v.get("spec_additions", []) if isinstance(s, str) and s.strip()]
        if adds:
            if "## Clarifications" not in t.instruction:
                t.instruction = t.instruction.rstrip() + "\n\n## Clarifications\n"
            t.instruction = t.instruction.rstrip() + "\n" + "\n".join(f"- {a}" for a in adds) + "\n"
        drops = [d.split("::")[-1] for d in v.get("drop_tests", []) if isinstance(d, str)]
        if drops:
            t.tests = stages._drop_tests(t.tests, drops)
        record["rounds"].append({"spec_edits_applied": applied, "spec_additions": adds, "dropped_tests": drops,
                                 "untested_requirements": v.get("untested_requirements", []), "notes": v.get("notes", "")})
        # classify + prune to exact F2P set
        o_base, o_gold = stages.classify(cfg, base, wt_base, wt_gold, t)
        bad_gold = [k for k, s in o_gold.items() if not k.startswith("<") and s != "passed"]
        pass_base = [k for k, s in o_base.items() if not k.startswith("<") and s == "passed"]
        if bad_gold or pass_base:
            t.tests = stages._drop_tests(t.tests, [k.split("::")[-1] for k in bad_gold + pass_base])
            o_base, o_gold = stages.classify(cfg, base, wt_base, wt_gold, t)
        t.f2p = sorted(k for k, s in o_gold.items() if not k.startswith("<") and s == "passed" and o_base.get(k) != "passed")
        missing, counts = coverage(t.instruction, t.f2p)
        # the critic's semantic "untested requirement" verdict is a gate too, not just the test-name check
        critic = {int(n) for r in v.get("untested_requirements", []) for n in re.findall(r"\d+", str(r))}
        missing = sorted(set(missing) | critic)
        record["rounds"][-1].update(f2p=len(t.f2p), coverage=counts, missing=missing)
        print(f"  [{task_dir.name}] audit round {rnd}: edits={applied} adds={len(adds)} drops={len(drops)} "
              f"f2p={len(t.f2p)} missing={missing}", flush=True)
        if not missing:
            break
        # ask the test writer for tests covering the missing requirements, then loop
        fb = ("These requirements currently have NO test: " + ", ".join(f"R{m}" for m in missing) +
              ". Keep every existing test unchanged and ADD tests named test_r<N>_... for them.\n\n"
              "Existing tests:\n```python\n" + t.tests + "\n```")
        stages.write_tests(cfg, t, st, feedback=fb, rnd=30 + rnd)

    missing, counts = coverage(t.instruction, t.f2p)
    full = outcomes(wt_gold, cfg, [cfg.tests_dir])
    regress = sorted(k for k in bpass if full.get(k) != "passed")
    ok = not missing and not record["rounds"][-1].get("missing") and len(t.f2p) >= 6 and not regress
    record.update(final_f2p=len(t.f2p), coverage=counts, missing=missing, regressions=len(regress), accepted=ok)
    if ok:
        up = upstream_head(cfg, base)
        okn, why = stages.upstream_gate(cfg, base, work, t)
        record["upstream"] = why
        ok = okn
        record["accepted"] = ok
    if ok:
        t.p2p_count = len(bpass)
        models = sorted({st.gen_model, st.test_model, st.judge_model})
        write_task(task_dir.parent, cfg, t, sorted(bpass), up, models)
        if state_file:
            state_file.write_text(json.dumps(t.__dict__, indent=1), encoding="utf-8")
    out = ROOT / "evidence" / "audit" / f"{task_dir.name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1), encoding="utf-8")
    reset_clean(wt_gold)
    return record


def main(argv: list[str]) -> int:
    tasks = Path(argv[0]) if argv else ROOT / "tasks"
    st = Settings(judge_model="deepseek:deepseek-v4-pro", test_model="deepseek:deepseek-flash",
                  gen_model="deepseek:deepseek-v4-pro")
    names = argv[1:]
    if (tasks / "task.toml").exists():  # a single task folder
        dirs = [tasks]
    else:
        dirs = sorted(p for p in tasks.iterdir() if (p / "task.toml").exists() and (not names or p.name in names))
    if not dirs:
        print(f"no task folders found under {tasks}")
        return 1
    results = [audit_task(d, st, ROOT / "work") for d in dirs]
    for r in results:
        print(r["task"], "ACCEPTED" if r["accepted"] else f"REJECTED missing={r.get('missing')} f2p={r.get('final_f2p')}")
    return 0 if all(r["accepted"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
