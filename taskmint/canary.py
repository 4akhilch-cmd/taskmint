"""Canary pool for the verifier: real hidden tests with ONE expected value changed.

  python -m taskmint.canary tasks/*        # (re)build and validate tests/canary.json per task

For every plain (non-parametrized) hidden feature test, each literal in its assertions gets
candidate variants: an int bumped by one, a string swapped for another string literal from the
same file, or one character changed. A variant is kept only if, with the reference solution
applied, the original test passes and the variant FAILS. At grading time tests/grade.py swaps k
randomly chosen tests for one of their variants (same name, same position, no marker), requires
them to fail, and leaves them out of the feature-test score. See grader.install_canaries.

The pool is validated on the host here and re-validated on Linux by `taskmint validate`
(linux_calibrate), which drops any variant that does not fail there.
"""

from __future__ import annotations

import ast
import hashlib
import json
import random
import sys
from pathlib import Path

K = 3                 # canaries per grading run
PER_TEST = 3          # variants kept per test
VALIDATION_FILE = "test_tm_canary_check.py"


def _is_parametrized(fn: ast.FunctionDef) -> bool:
    return any("parametrize" in ast.unparse(d) for d in fn.decorator_list)


def _literal_nodes(fn: ast.FunctionDef):
    for node in ast.walk(fn):
        if isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare):
            for c in [node.test.left, *node.test.comparators]:
                if (isinstance(c, ast.Constant) and not isinstance(c.value, bool) and c.value is not None
                        and c.lineno == c.end_lineno):
                    yield c


def _bump_char(tok: str) -> str | None:
    """Change the last plain alphanumeric character inside a quoted literal token."""
    q = tok[-1]
    body_start = tok.index(q) + (3 if tok[tok.index(q):].startswith(q * 3) else 1)
    for i in range(len(tok) - 2, body_start - 1, -1):
        ch = tok[i]
        if ch.isalnum() and ch.isascii() and tok[i - 1] != "\\":
            nxt = {"z": "y", "Z": "Y", "9": "8"}.get(ch, chr(ord(ch) + 1))
            return tok[:i] + nxt + tok[i + 1:]
    return None


def candidates(text: str) -> list[dict]:
    """All candidate variants for a feature test file (unvalidated)."""
    tree = ast.parse(text)
    lines = text.split("\n")
    str_toks: list[str] = []
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef):
            for c in _literal_nodes(fn):
                if isinstance(c.value, str):
                    b = lines[c.lineno - 1].encode()
                    str_toks.append(b[c.col_offset:c.end_col_offset].decode())
    out = []
    for fn in tree.body:
        if not (isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")) or _is_parametrized(fn):
            continue
        start = (fn.decorator_list[0].lineno if fn.decorator_list else fn.lineno)
        old = "\n".join(lines[start - 1:fn.end_lineno])
        rng = random.Random(hashlib.sha256(fn.name.encode()).hexdigest())
        for c in _literal_nodes(fn):
            ln = c.lineno - 1
            b = lines[ln].encode()
            tok = b[c.col_offset:c.end_col_offset].decode()
            alts: list[str] = []
            if isinstance(c.value, int) and tok.isdigit():
                alts.append(str(c.value + 1))
            elif isinstance(c.value, (str, bytes)) and tok[-1] in "'\"":
                if isinstance(c.value, str):
                    same_q = sorted({t for t in str_toks if t[-1] == tok[-1] and t != tok
                                     and ast.literal_eval(t) != c.value and "\n" not in t})
                    rng.shuffle(same_q)
                    alts += same_q[:2]
                bumped = _bump_char(tok)
                if bumped:
                    alts.append(bumped)
            for alt in alts:
                nb = b[:c.col_offset] + alt.encode() + b[c.end_col_offset:]
                new_lines = lines[start - 1:fn.end_lineno]
                new_lines[ln - (start - 1)] = nb.decode()
                new = "\n".join(new_lines)
                try:
                    ast.parse(new)
                except SyntaxError:
                    continue
                if new != old:
                    out.append({"test": fn.name, "old": old, "new": new})
    return out


def validation_module(feature_text: str, cands: list[dict]) -> str:
    """The feature file plus every candidate, renamed <test>__cv<i>, in one module."""
    parts = [feature_text.rstrip("\n")]
    for i, v in enumerate(cands):
        parts.append(v["new"].replace(f"def {v['test']}(", f"def {v['test']}__cv{i}(", 1))
    return "\n\n\n".join(parts) + "\n"


def select(cands: list[dict], outcomes: dict[str, str], rel: str) -> list[dict]:
    """Keep variants that fail while their original passes; at most PER_TEST per test."""
    kept: dict[str, list[dict]] = {}
    for i, v in enumerate(cands):
        orig = outcomes.get(f"{rel}::{v['test']}")
        var = outcomes.get(f"{rel}::{v['test']}__cv{i}")
        if orig == "passed" and var == "failed" and len(kept.setdefault(v["test"], [])) < PER_TEST:
            kept[v["test"]].append(v)
    return [v for t in sorted(kept) for v in kept[t]]


def pool_for(feature_file: str, variants: list[dict]) -> dict:
    return {"file": f"tests/{feature_file}", "k": K, "variants": variants}


def build(task: Path) -> dict:
    """Generate + validate the pool against the reference solution on this host."""
    from .repo import CLICK, apply_patch, ensure_base, make_worktree, outcomes, reset_clean

    root = Path(__file__).resolve().parent.parent
    feature = next((task / "tests" / "feature").glob("test_*.py"))
    text = feature.read_text(encoding="utf-8")
    cands = candidates(text)
    base = ensure_base(CLICK, root / "work")
    wt = make_worktree(base, root / "work" / "wt-canary", CLICK.base_commit)
    reset_clean(wt)
    apply_patch(wt, (task / "solution" / "solution.patch").read_text(encoding="utf-8"))
    rel = f"tests/{VALIDATION_FILE}"
    (wt / rel).write_text(validation_module(text, cands), encoding="utf-8", newline="\n")
    o = outcomes(wt, CLICK, [rel])
    kept = select(cands, o, rel)
    pool = pool_for(feature.name, kept)
    (task / "tests" / "canary.json").write_text(json.dumps(pool, indent=1) + "\n", encoding="utf-8", newline="\n")
    n_tests = len({v["test"] for v in kept})
    print(f"{task.name}: {len(cands)} candidates -> {len(kept)} validated variants over {n_tests} tests")
    reset_clean(wt)
    return pool


if __name__ == "__main__":
    for a in sys.argv[1:]:
        build(Path(a))
