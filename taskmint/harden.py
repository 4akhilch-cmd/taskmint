"""Upgrade existing task packages to the hardened verifier (same templates as package.py).

  python -m taskmint.harden tasks/*

Rewrites, per task: tests/test.sh, tests/grade.py, tests/canary.json (rebuilt and validated
against the reference solution), the Dockerfile (grader account, `less` for click's pager
tests), and the [verifier] section of task.toml (separate verifier container + collect hook).
Instruction, tests, patch and metadata are left untouched.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from .canary import build as build_canaries
from .package import DOCKERFILE, TEST_SH
from .repo import GRADER_PATH

VERIFIER_BLOCK = '''[verifier]
timeout_sec = 900.0
environment_mode = "separate"

# After the agent finishes: snapshot ONLY the click package for the separate verifier.
[[verifier.collect]]
command = "rm -rf /logs/artifacts/submission && mkdir -p /logs/artifacts/submission && cp -r /app/src/click /logs/artifacts/submission/click"
timeout_sec = 120.0
'''

USERADD = ("\n# Unprivileged account the verifier runs the test suite as.\n"
           "RUN useradd --system --no-create-home --shell /usr/sbin/nologin grader\n")
APT_OLD = "git ca-certificates \\\n"
APT_NEW = "git ca-certificates less \\\n"


def harden(task: Path, rebuild_canaries: bool = True) -> None:
    def w(rel: str, text: str) -> None:
        (task / rel).write_text(text, encoding="utf-8", newline="\n")

    w("tests/test.sh", TEST_SH)
    w("tests/grade.py", GRADER_PATH.read_text(encoding="utf-8"))
    if rebuild_canaries or not (task / "tests" / "canary.json").exists():
        build_canaries(task)

    df = (task / "environment" / "Dockerfile").read_text(encoding="utf-8")
    if "useradd" not in df:
        df = df.rstrip("\n") + "\n" + USERADD
    # click's own pager tests need `less`; without it 24 base tests fail.
    df = df.replace(APT_OLD, APT_NEW)
    assert "ca-certificates less" in df, "Dockerfile apt line not recognised"
    w("environment/Dockerfile", df)

    toml = (task / "task.toml").read_text(encoding="utf-8")
    toml = re.sub(r"\[verifier\]\n.*?(?=\n\[agent\])", VERIFIER_BLOCK, toml, flags=re.S)
    w("task.toml", toml)
    assert 'environment_mode = "separate"' in toml and "[[verifier.collect]]" in toml
    assert "useradd" in DOCKERFILE and APT_NEW in DOCKERFILE  # generator and shipped tasks stay in step
    print("hardened", task.name)


if __name__ == "__main__":
    keep = "--keep-canaries" in sys.argv  # pools already built and validated (python -m taskmint.canary)
    for arg in sys.argv[1:]:
        if not arg.startswith("--"):
            harden(Path(arg), rebuild_canaries=not keep)
