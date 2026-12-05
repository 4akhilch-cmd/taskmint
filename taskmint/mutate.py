"""Diff-scoped AST mutation testing.

Only the lines that the reference patch adds or changes are mutated, so the score
measures how well the *new feature tests* pin down the *new behaviour*, not how
well click's own suite covers click. Each mutant is a single, deterministic AST
edit; a mutant is "killed" when at least one feature test fails (or the run
crashes/times out) with the mutant applied.
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterator

CMP_SWAPS = {
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt,
    ast.Gt: ast.LtE, ast.LtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In,
    ast.Is: ast.IsNot, ast.IsNot: ast.Is,
}
BIN_SWAPS = {
    ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.FloorDiv: ast.Mult,
    ast.Div: ast.Mult, ast.Mod: ast.Mult,
}


@dataclasses.dataclass
class Mutant:
    file: str
    line: int
    operator: str
    description: str
    source: str  # full mutated file source


@dataclasses.dataclass
class MutantResult:
    file: str
    line: int
    operator: str
    description: str
    killed: bool
    detail: str


def added_lines_from_patch(patch_text: str) -> dict[str, set[int]]:
    """Map file path -> set of line numbers (in the *new* file) added by a unified diff."""
    result: dict[str, set[int]] = {}
    current: str | None = None
    new_line = 0
    for raw in patch_text.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:].strip()
            if path.startswith("b/"):
                path = path[2:]
            current = None if path == "/dev/null" else path
            continue
        if raw.startswith("@@"):
            m = re.search(r"\+(\d+)(?:,(\d+))?", raw)
            new_line = int(m.group(1)) if m else 0
            continue
        if current is None or raw.startswith("--- "):
            continue
        if raw.startswith("+"):
            result.setdefault(current, set()).add(new_line)
            new_line += 1
        elif raw.startswith("-"):
            continue
        else:
            new_line += 1
    return result


def _node_lines(node: ast.AST) -> set[int]:
    start = getattr(node, "lineno", None)
    end = getattr(node, "end_lineno", start)
    if start is None:
        return set()
    return set(range(start, (end or start) + 1))


class _Enumerator(ast.NodeVisitor):
    """Collect (path-to-node, operator, description) for every mutable site on target lines."""

    def __init__(self, lines: set[int]):
        self.lines = lines
        self.sites: list[tuple[ast.AST, str, str]] = []

    def _hit(self, node: ast.AST) -> bool:
        ln = getattr(node, "lineno", None)
        return ln is not None and ln in self.lines

    def generic_visit(self, node: ast.AST) -> None:
        if self._hit(node):
            if isinstance(node, ast.Compare):
                for i, op in enumerate(node.ops):
                    if type(op) in CMP_SWAPS:
                        self.sites.append((node, f"cmp:{i}", f"{type(op).__name__} -> {CMP_SWAPS[type(op)].__name__}"))
            elif isinstance(node, ast.BoolOp):
                other = "Or" if isinstance(node.op, ast.And) else "And"
                self.sites.append((node, "boolop", f"{type(node.op).__name__} -> {other}"))
            elif isinstance(node, ast.BinOp) and type(node.op) in BIN_SWAPS:
                self.sites.append((node, "binop", f"{type(node.op).__name__} -> {BIN_SWAPS[type(node.op)].__name__}"))
            elif isinstance(node, ast.Constant):
                v = node.value
                if isinstance(v, bool):
                    self.sites.append((node, "const", f"{v} -> {not v}"))
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    self.sites.append((node, "const", f"{v} -> {v + 1}"))
                elif isinstance(v, str) and v and not _looks_like_docstring(node):
                    self.sites.append((node, "const", f"{v[:20]!r} -> 'XX'"))
            elif isinstance(node, (ast.If, ast.While)):
                self.sites.append((node, "negate", "negate condition"))
            elif isinstance(node, ast.Return) and node.value is not None:
                self.sites.append((node, "return_none", "return value -> None"))
            elif isinstance(node, ast.Raise):
                self.sites.append((node, "drop_raise", "raise -> pass"))
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
                self.sites.append((node, "drop_not", "remove `not`"))
            elif isinstance(node, (ast.Assign, ast.AugAssign, ast.Expr)) and not _looks_like_docstring_stmt(node):
                self.sites.append((node, "drop_stmt", "statement -> pass"))
        super().generic_visit(node)


def _mark_docstrings(tree: ast.AST) -> None:
    """Flag real docstrings structurally (first statement of a module/class/function body)."""
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
            first = n.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                first.value._tm_docstring = True


def _looks_like_docstring(node: ast.Constant) -> bool:
    return getattr(node, "_tm_docstring", False)


def _looks_like_docstring_stmt(node: ast.AST) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


def _apply(node: ast.AST, op: str) -> ast.AST | None:
    """Return the replacement node for site `node` (already a deep copy), or None to skip."""
    if op.startswith("cmp:"):
        i = int(op.split(":")[1])
        node.ops[i] = CMP_SWAPS[type(node.ops[i])]()
        return node
    if op == "boolop":
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        return node
    if op == "binop":
        node.op = BIN_SWAPS[type(node.op)]()
        return node
    if op == "const":
        v = node.value
        if isinstance(v, bool):
            node.value = not v
        elif isinstance(v, (int, float)):
            node.value = v + 1
        else:
            node.value = "XX"
        return node
    if op == "negate":
        node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
        return node
    if op == "return_none":
        node.value = ast.Constant(value=None)
        return node
    if op in ("drop_raise", "drop_stmt"):
        return ast.Pass()
    if op == "drop_not":
        return node.operand
    return None


class _Replacer(ast.NodeTransformer):
    def __init__(self, target_index: int, op: str, order: list[ast.AST]):
        self.target = order[target_index]
        self.op = op
        self.done = False

    def visit(self, node: ast.AST) -> ast.AST:
        if node is self.target and not self.done:
            self.done = True
            return _apply(node, self.op)
        return super().visit(node)


def enumerate_mutants(file_rel: str, source: str, lines: set[int]) -> Iterator[Mutant]:
    tree = ast.parse(source)
    _mark_docstrings(tree)
    en = _Enumerator(lines)
    en.visit(tree)
    for site_node, op, desc in en.sites:
        # Locate the site in a fresh deep copy by walk order.
        fresh = copy.deepcopy(tree)
        orig_order = list(ast.walk(tree))
        fresh_order = list(ast.walk(fresh))
        idx = orig_order.index(site_node)
        rep = _Replacer(idx, op, fresh_order)
        mutated = rep.visit(fresh)
        if not rep.done:
            continue
        ast.fix_missing_locations(mutated)
        try:
            new_src = ast.unparse(mutated)
        except Exception:
            continue
        yield Mutant(file_rel, getattr(site_node, "lineno", 0), op.split(":")[0], desc, new_src)


def run_mutation(
    repo_dir: Path,
    patch_text: str,
    test_cmd: list[str],
    timeout: int = 120,
    max_mutants: int = 200,
    env: dict | None = None,
) -> list[MutantResult]:
    """Apply each mutant to `repo_dir` (which already has the reference patch applied),
    run `test_cmd` (the feature tests), and restore the file afterwards."""
    targets = added_lines_from_patch(patch_text)
    results: list[MutantResult] = []
    count = 0
    for rel, lines in sorted(targets.items()):
        if not rel.endswith(".py") or "/tests/" in f"/{rel}" or rel.startswith("tests/"):
            continue
        path = repo_dir / rel
        original = path.read_text(encoding="utf-8")
        try:
            mutants = list(enumerate_mutants(rel, original, lines))
        except SyntaxError:
            continue
        for m in mutants:
            if count >= max_mutants:
                break
            count += 1
            path.write_text(m.source, encoding="utf-8")
            try:
                proc = subprocess.run(
                    test_cmd, cwd=repo_dir, capture_output=True, text=True, timeout=timeout, env=env
                )
                killed = proc.returncode != 0
                detail = "tests failed" if killed else "SURVIVED"
            except subprocess.TimeoutExpired:
                killed, detail = True, "timeout"
            finally:
                path.write_text(original, encoding="utf-8")
            results.append(MutantResult(m.file, m.line, m.operator, m.description, killed, detail))
    return results


def summarize(results: list[MutantResult]) -> dict:
    total = len(results)
    killed = sum(r.killed for r in results)
    by_op: dict[str, list[int]] = {}
    for r in results:
        k = by_op.setdefault(r.operator, [0, 0])
        k[0] += r.killed
        k[1] += 1
    return {
        "total": total,
        "killed": killed,
        "score": round(killed / total, 4) if total else None,
        "by_operator": {op: {"killed": a, "total": b} for op, (a, b) in sorted(by_op.items())},
        "survivors": [dataclasses.asdict(r) for r in results if not r.killed],
    }


if __name__ == "__main__":  # tiny self-check
    src = "def f(x):\n    if x > 1 and x != 5:\n        return x + 1\n    raise ValueError('no')\n"
    ms = list(enumerate_mutants("m.py", src, {2, 3, 4}))
    for m in ms:
        print(m.line, m.operator, m.description)
    print(len(ms), "mutants", file=sys.stderr)
