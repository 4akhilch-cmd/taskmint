"""Per-test outcome collection + the hackathon reward rule.

This file is used in two places:
  * by the factory on the host, to classify FAIL_TO_PASS / PASS_TO_PASS tests;
  * copied verbatim into every task package as tests/grade.py, where Harbor's
    verifier runs it inside the container and it writes /logs/verifier/reward.txt.

It depends only on pytest and the standard library.

Reward rule (from the participant guide):
  * any PASS_TO_PASS (regression) test not passing -> 0.0
  * all FAIL_TO_PASS (feature) tests passing        -> 1.0
  * otherwise                                        -> share of passing feature tests
A test counts as passing only if collected and its setup, call and teardown all
passed. Missing / uncollectable tests count as failing.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


class OutcomeCollector:
    def __init__(self) -> None:
        self.outcomes: dict[str, str] = {}

    def pytest_runtest_logreport(self, report) -> None:  # pytest hook
        prev = self.outcomes.get(report.nodeid)
        if report.failed:
            self.outcomes[report.nodeid] = "failed"
        elif report.skipped:
            if prev != "failed":
                self.outcomes[report.nodeid] = "skipped"
        elif report.when == "call" and prev is None:
            self.outcomes[report.nodeid] = "passed"

    def pytest_collectreport(self, report) -> None:  # pytest hook
        if report.failed:
            self.outcomes[f"<collect>::{report.nodeid}"] = "error"


def compute_reward(f2p: list[str], p2p: list[str], outcomes: dict[str, str]):
    p2p_failed = [t for t in p2p if outcomes.get(t) != "passed"]
    f2p_passed = [t for t in f2p if outcomes.get(t) == "passed"]
    if p2p_failed:
        reward = 0.0
    elif not f2p:
        reward = 1.0
    else:
        reward = len(f2p_passed) / len(f2p)
    return round(reward, 4), f2p_passed, p2p_failed


def run_pytest(repo: str, targets: list[str], extra: list[str] | None = None) -> tuple[int, dict[str, str]]:
    import pytest

    os.chdir(repo)
    collector = OutcomeCollector()
    args = ["-q", "-p", "no:cacheprovider", "--continue-on-collection-errors", "--rootdir", repo,
            *(extra or []), *targets]
    code = pytest.main(args, plugins=[collector])
    return int(code), collector.outcomes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("grade", help="grade a task (used by tests/test.sh)")
    g.add_argument("--repo", required=True)
    g.add_argument("--f2p", required=True, help="path to fail_to_pass.json")
    g.add_argument("--p2p", required=True, help="path to pass_to_pass.json")
    g.add_argument("--out-dir", required=True)

    o = sub.add_parser("outcomes", help="run tests and dump per-test outcomes as JSON")
    o.add_argument("--repo", required=True)
    o.add_argument("--out", required=True)
    o.add_argument("targets", nargs="*")

    a = ap.parse_args(argv)
    if a.cmd == "outcomes":
        code, outcomes = run_pytest(a.repo, a.targets or ["tests"])
        Path(a.out).write_text(json.dumps({"exit_code": code, "outcomes": outcomes}, indent=1, sort_keys=True))
        return 0

    f2p = json.loads(Path(a.f2p).read_text())
    p2p = json.loads(Path(a.p2p).read_text())
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # Run feature tests and the regression suite. Regression ids are grouped by
    # file so the command line stays short; outcomes are still per test id.
    files = sorted({t.split("::", 1)[0] for t in [*f2p, *p2p]})
    code, outcomes = run_pytest(a.repo, files)
    reward, f2p_passed, p2p_failed = compute_reward(f2p, p2p, outcomes)
    # Details go to grading.json (NOT reward.json, which Harbor would prefer over reward.txt).
    (out_dir / "grading.json").write_text(json.dumps({
        "reward": reward,
        "pytest_exit_code": code,
        "fail_to_pass_total": len(f2p),
        "fail_to_pass_passed": len(f2p_passed),
        "fail_to_pass_failed": sorted(set(f2p) - set(f2p_passed)),
        "pass_to_pass_total": len(p2p),
        "pass_to_pass_failed": p2p_failed[:200],
        "pass_to_pass_failed_count": len(p2p_failed),
    }, indent=1))
    (out_dir / "reward.txt").write_text(f"{reward}\n")
    print(f"feature tests passed: {len(f2p_passed)}/{len(f2p)}  regressions failed: {len(p2p_failed)}/{len(p2p)}")
    print(f"reward: {reward}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
