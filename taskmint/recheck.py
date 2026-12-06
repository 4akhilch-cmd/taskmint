"""Re-run every gate on an edited task package (e.g. after applying review findings).

  python -m taskmint recheck tasks/<task>

Checks, on the host: the reference patch applies to the base commit; every feature test fails
(or errors) at base and passes with the patch; the full regression suite stays green; the
feature tests do not pass on upstream main. Rewrites tests/fail_to_pass.json and the counts in
task.toml, and writes evidence/recheck/<task>.json. Linux calibration and Harbor runs then
happen in CI (`python -m taskmint validate`).
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .repo import CLICK, reference_patch, apply_patch, ensure_base, make_worktree, outcomes, upstream_head

ROOT = Path(__file__).resolve().parent.parent


def requirement_coverage(task: Path, f2p: list[str]) -> dict[str, int]:
    """R<n> -> number of graded tests for it.

    Plain tasks: rule R<n> is covered by tests named test_r<n>_*. Two-feature tasks number the second part's rules
    after the first part's (Part 2 starts at R7, say) while each part keeps its own test names (test_r1_* ...), so
    there the rules of part k map onto the tests of group k in tests/f2p_groups.json, shifted by the part's offset.
    """
    text = (task / "instruction.md").read_text(encoding="utf-8")
    groups_path = task / "tests" / "f2p_groups.json"
    parts = re.split(r"^## Part \d+\b.*$", text, flags=re.M)[1:]
    if groups_path.exists() and parts:
        groups = list(json.loads(groups_path.read_text(encoding="utf-8")).values())
        out: dict[str, int] = {}
        for body, tests in zip(parts, groups):
            nums = sorted({int(n) for n in re.findall(r"\bR(\d+)\b", body)})
            off = nums[0] - 1 if nums else 0
            done = set(tests) & set(f2p)
            for n in nums:
                out[f"R{n}"] = sum(1 for k in done if re.search(rf"::test_r{n - off}_", k))
        return out
    reqs = sorted({int(n) for n in re.findall(r"\bR(\d+)\b", text)})
    return {f"R{n}": sum(1 for k in f2p if re.search(rf"::test_r{n}_", k)) for n in reqs}


def recheck(task: Path, work: Path) -> dict:
    from .repo import repo_for_task
    cfg = repo_for_task(task)
    base = ensure_base(cfg, work)
    slug = task.name
    feat = next((task / "tests" / "feature").glob("*.py"))
    rel = f"tests/{feat.name}"
    res: dict = {"task": slug, "checked_at": time.strftime("%Y-%m-%d %H:%M:%S")}

    def run(commit: str, name: str, patch: bool) -> tuple[dict, Path]:
        wt = make_worktree(base, work / "wt" / f"{slug}-re-{name}", commit)
        if patch:
            apply_patch(wt, reference_patch(task))
        (wt / rel).write_text(feat.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        return outcomes(wt, cfg, [rel]), wt

    ob, _ = run(cfg.base_commit, "base", False)
    og, wt_gold = run(cfg.base_commit, "gold", True)
    ids = sorted(k for k in og if not k.startswith("<"))
    f2p = [k for k in ids if og[k] == "passed" and ob.get(k) != "passed"]
    res["feature_tests"] = len(ids)
    res["f2p"] = len(f2p)
    res["not_f2p"] = sorted(set(ids) - set(f2p))
    from .pipeline import baseline_pass
    baseline = baseline_pass(work)
    full = outcomes(wt_gold, cfg, [cfg.tests_dir])
    res["regressions"] = sorted(k for k in baseline if full.get(k) != "passed")
    up = upstream_head(cfg, base)
    ou, _ = run(up, "upstream", False)
    res["upstream_passing"] = sum(1 for k in f2p if ou.get(k) == "passed")
    res["upstream_commit"] = up
    # requirement coverage: every R<n> the instruction states needs at least one graded test_r<n>_* test
    per_req = requirement_coverage(task, f2p)
    res["requirements"] = per_req
    res["uncovered_requirements"] = [r for r, c in per_req.items() if c == 0]
    res["ok"] = (not res["not_f2p"] and not res["regressions"] and len(f2p) >= 6
                 and res["upstream_passing"] < len(f2p) / 2 and not res["uncovered_requirements"])
    if res["ok"]:
        (task / "tests" / "fail_to_pass.json").write_text(json.dumps(f2p, indent=1) + "\n", encoding="utf-8",
                                                          newline="\n")
        toml = (task / "task.toml").read_text(encoding="utf-8")
        toml = re.sub(r"fail_to_pass_count = \d+", f"fail_to_pass_count = {len(f2p)}", toml)
        (task / "task.toml").write_text(toml, encoding="utf-8", newline="\n")
    out = ROOT / "evidence" / "recheck" / f"{slug}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"== {slug}: {len(ids)} feature tests, {len(f2p)} F2P, not-F2P {len(res['not_f2p'])}, "
          f"regressions {len(res['regressions'])}, upstream passing {res['upstream_passing']}, "
          f"uncovered requirements {res['uncovered_requirements'] or 'none'} -> "
          f"{'OK' if res['ok'] else 'FAIL'}")
    for k in res["not_f2p"]:
        print(f"   not F2P: {k}  base={ob.get(k)} gold={og.get(k)}")
    return res
