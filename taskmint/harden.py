"""Upgrade existing task packages to the hardened verifier (same templates as package.py).

  python -m taskmint.harden tasks/*

Rewrites, per task: tests/test.sh, tests/grade.py, tests/canary.json, the Dockerfile's
grader account, and the [verifier] section of task.toml (separate verifier container +
collect hook). Instruction, tests, patch and metadata are left untouched.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from .package import DOCKERFILE, TEST_SH, make_canary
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


def harden(task: Path) -> None:
    import json

    def w(rel: str, text: str) -> None:
        (task / rel).write_text(text, encoding="utf-8", newline="\n")

    w("tests/test.sh", TEST_SH)
    w("tests/grade.py", GRADER_PATH.read_text(encoding="utf-8"))
    feature = sorted((task / "tests" / "feature").glob("test_*.py"))
    assert len(feature) == 1, feature
    w("tests/canary.json", json.dumps(make_canary(task.name, feature[0].name), indent=1) + "\n")

    df = (task / "environment" / "Dockerfile").read_text(encoding="utf-8")
    if "useradd" not in df:
        w("environment/Dockerfile", df.rstrip("\n") + "\n" + USERADD)

    toml = (task / "task.toml").read_text(encoding="utf-8")
    toml = re.sub(r"\[verifier\]\n.*?(?=\n\[agent\])", VERIFIER_BLOCK, toml, flags=re.S)
    w("task.toml", toml)
    assert 'environment_mode = "separate"' in toml and "[[verifier.collect]]" in toml
    assert "useradd" in DOCKERFILE  # generator and shipped tasks stay in step
    print("hardened", task.name)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        harden(Path(arg))
