"""Solver-failure triage: is a hidden test that an independent solver failed actually fair?

  python -m taskmint.fairness                 # triage every failure in evidence/, write evidence/test_fairness.json
  python -m taskmint.fairness --no-llm        # list failures only (no model calls)

Audits of SWE-bench-style datasets find that many "hard" tests are really overspecified: they check
a detail the spec never states (23% of SWE-bench Verified, 35% of SWE-Bench Pro in a 2026 study).
Our independent solvers (several model families, each given only instruction.md and the base source)
are a natural probe for that: every hidden test any of them failed is collected here with the
solver's diff, the test's source and the rule it claims to check, and a judge model classifies it:

  solver_bug          the spec states the checked behaviour clearly; the solver got it wrong
  overspecified_test  the test checks something the spec does not state (the TEST must change)
  ambiguous_spec      the spec admits the solver's reading too (the SPEC must be clarified)

A manual verdict in review/fairness_overrides.json ({"<task>::<test>": {"verdict", "explanation"}})
wins over the judge. Anything other than solver_bug is a defect to fix before shipping.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import time
from pathlib import Path

from . import llm

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"
DEFAULT_JUDGE = ("gemini2:gemini-3.5-flash|gemini:gemini-3.5-flash|groq:openai/gpt-oss-120b|"
                 "openrouter:nvidia/nemotron-3-ultra-550b-a55b:free")
VERDICTS = ("solver_bug", "overspecified_test", "ambiguous_spec")

SYSTEM = "You are a meticulous reviewer of benchmark tasks for coding agents. You answer with JSON only."
PROMPT = """A coding agent was given ONLY the task specification below and the library source. Its
implementation failed one hidden test. Decide who is at fault.

## Task specification (everything the agent saw)
{instruction}

## The hidden test it failed
```python
{test_src}
```

## The agent's implementation (diff)
```diff
{patch}
```

Classify:
- "solver_bug": the specification clearly states the behaviour the test checks, and the agent's code violates it.
- "overspecified_test": the test checks something the specification does not state or imply.
- "ambiguous_spec": the specification can reasonably be read the way the agent read it.

Quote the exact rule text that decides it. Return JSON:
{{"verdict": "solver_bug" | "overspecified_test" | "ambiguous_spec", "rule": "R<n> or none",
  "quote": "exact sentence from the spec", "explanation": "2-3 sentences naming the line in the diff at fault"}}
"""


def _test_source(task: Path, nodeid: str) -> str:
    name = nodeid.split("::")[-1].split("[")[0]
    for f in (task / "tests" / "feature").glob("*.py"):
        src = f.read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
                start = min([d.lineno for d in node.decorator_list] + [node.lineno]) - 1
                return "\n".join(src.splitlines()[start:node.end_lineno])
    return f"# test {nodeid} not found in the current feature tests"


OUTRIGHT: list[dict] = []


def failures() -> list[dict]:
    """Every (task, hidden test) an independent solver failed, with who failed it and their diff."""
    runs = []
    if (EV / "blind_solves.json").exists():
        runs.append(("blind-neon", EV / "blind_solves.json", EV / "blind"))
    for f in sorted((EV / "calibration").glob("*.json")):
        runs.append((f.stem, f, EV / "calibration" / f.stem))
    found: dict[tuple[str, str], dict] = {}
    attempts = 0
    for run, f, kit_dir in runs:
        for task, r in json.loads(f.read_text(encoding="utf-8")).items():
            if not isinstance(r, dict) or r.get("reward") is None:
                continue
            attempts += 1
            if not r.get("reward"):  # failed outright (no compile, crash, floor): says nothing about one test
                OUTRIGHT.append({"run": run, "task": task, "failed_tests": len(r.get("failed_feature_tests", []))})
                continue
            for nodeid in r.get("failed_feature_tests", []):
                item = found.setdefault((task, nodeid), {"task": task, "test": nodeid, "failed_by": [], "patches": []})
                item["failed_by"].append(run)
                patch = kit_dir / task / "solver.patch"
                if patch.exists():
                    item["patches"].append(str(patch.relative_to(ROOT)).replace("\\", "/"))
    for item in found.values():
        item["solve_attempts_total"] = attempts
    return sorted(found.values(), key=lambda x: (x["task"], x["test"]))


def triage(item: dict, model: str) -> dict:
    task = ROOT / "tasks" / item["task"]
    patch = (ROOT / item["patches"][0]).read_text(encoding="utf-8") if item["patches"] else "(diff not kept)"
    p = PROMPT.format(instruction=(task / "instruction.md").read_text(encoding="utf-8"),
                      test_src=_test_source(task, item["test"]), patch=patch[:20000])
    v = llm.extract_json(llm.complete(model, SYSTEM, p, role="fairness", temperature=0.0, json_mode=True))
    if v.get("verdict") not in VERDICTS:
        raise ValueError(f"judge returned no valid verdict: {v}")
    return {k: v.get(k) for k in ("verdict", "rule", "quote", "explanation")} | {"judge": model.split("|")[0]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", default=DEFAULT_JUDGE)
    ap.add_argument("--no-llm", action="store_true")
    a = ap.parse_args(argv)
    overrides = json.loads((ROOT / "review" / "fairness_overrides.json").read_text(encoding="utf-8")) \
        if (ROOT / "review" / "fairness_overrides.json").exists() else {}
    items = failures()
    for it in items:
        key = f"{it['task']}::{it['test']}"
        if key in overrides:
            it["triage"] = overrides[key] | {"judge": "manual review"}
        elif not a.no_llm:
            try:
                it["triage"] = triage(it, a.model)
            except Exception as e:  # noqa: BLE001
                it["triage"] = {"verdict": "untriaged", "explanation": f"judge failed: {e}"[:300]}
        else:
            it["triage"] = {"verdict": "untriaged"}
        print(f"{it['task']}  {it['test'].split('::')[-1]}  failed by {len(it['failed_by'])}: "
              f"{it['triage']['verdict']}")
    attempts = items[0]["solve_attempts_total"] if items else sum(
        1 for f in [EV / "blind_solves.json", *sorted((EV / "calibration").glob("*.json"))] if f.exists()
        for r in json.loads(f.read_text(encoding="utf-8")).values() if isinstance(r, dict) and r.get("reward") is not None)
    summary = {v: sum(1 for i in items if i["triage"]["verdict"] == v) for v in (*VERDICTS, "untriaged")}
    out = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "solve_attempts": attempts,
           "failed_hidden_tests": len(items), "summary": summary, "failures": items,
           "note": "only near-misses (attempts scoring above 0) are triaged per test; attempts that failed outright "
                   "are listed in outright_failures", "outright_failures": OUTRIGHT}
    (EV / "test_fairness.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    bad = summary["overspecified_test"] + summary["ambiguous_spec"]
    print(f"== {len(items)} hidden tests failed by an independent solver over {attempts} attempts: {summary}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
