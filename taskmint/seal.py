"""Sealed assertions: keep every expected value of the hidden tests out of the process that runs the code under test.

Why: code under test runs inside the pytest process, so it can read the hidden test file (or the compiled tests'
constants) and forge outcomes. Random canaries only make that harder (review/REDTEAM_R7.md broke them with static
analysis of the test file). Sealing removes the information instead:

  * build time: every `assert` whose expression contains a literal (an expected value) is rewritten into
        _tm_obs(SITE, (v0, v1, ...))
    where v0.. are the expression's maximal literal-free sub-expressions (the observed values: `result.output`,
    `result.exit_code`, ...). The literal and the comparison go to tests/sealed.json, which only root can read:
        {"site": 7, "expr": "'--cfg FILE[.json]' in __v[0]"}
  * run time: the unprivileged test process only RECORDS observed values (plain data, JSON) and sends them over the
    pipe. The root parent evaluates every sealed expression itself. A test passes only if pytest passed it, every
    sealed check holds, and the sequence of sealed sites it hit equals the reference run's (no skipped checks).

To pass a sealed check, code must produce the observed value the hidden expectation wants, without ever seeing the
expectation: i.e. implement the behaviour. Asserts that cannot be sealed safely (non-plain values, short-circuit
logic, names the root cannot evaluate) stay as normal asserts and are counted in the report (`open_sites`).

  python -m taskmint.seal build <task_dir>            # writes tests/feature_sealed/*.py + tests/sealed.json
  python -m taskmint.seal check <task_dir>            # equivalence vs plain pytest on reference/base/solver patches
"""

from __future__ import annotations

import ast
import base64
import json
import sys
from pathlib import Path

from .grader import SAFE_BUILTINS, decode, encode, evaluate, judge  # noqa: F401  (runtime half lives in grade.py)


# ---------------------------------------------------------------- build: rewrite asserts

def _has_const(node: ast.AST) -> bool:
    return any(isinstance(n, ast.Constant) and not isinstance(n.value, bool) and n.value is not None
               and not (isinstance(n.value, int) and n.value in (0, 1) and _is_index(n, node))
               for n in ast.walk(node))


def _is_index(c: ast.Constant, root: ast.AST) -> bool:  # `x[0]`, `x[-1]` indices are structure, not expectations
    for n in ast.walk(root):
        if isinstance(n, ast.Subscript) and (n.slice is c or (isinstance(n.slice, ast.UnaryOp) and n.slice.operand is c)):
            return True
    return False


PLAIN_METHODS = {m for t in (str, bytes, list, tuple, dict, set) for m in dir(t) if not m.startswith('_')}

_UNSAFE = (ast.BoolOp, ast.IfExp, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
           ast.NamedExpr, ast.Await, ast.Yield, ast.YieldFrom, ast.Starred)


class _Split(ast.NodeTransformer):
    """Replace maximal literal-free sub-expressions by __v[i]; collect them."""

    def __init__(self):
        self.parts: list[ast.expr] = []

    def generic_visit(self, node):
        return super().generic_visit(node)

    def visit_Call(self, node: ast.Call):
        f = node.func
        if isinstance(f, ast.Attribute) and f.attr in PLAIN_METHODS and not _has_const(f.value):
            # a method of plain data with a literal argument (`out.startswith('x')`): the method runs in the root
            # process on the recorded receiver, so the literal never enters the sandbox
            f.value = self.visit(f.value)
            node.args = [self.visit(a) for a in node.args]
            node.keywords = [ast.keyword(arg=k.arg, value=self.visit(k.value)) for k in node.keywords]
            return node
        if isinstance(f, ast.Name) and f.id in SAFE_BUILTINS:
            return self.generic_visit(node)
        # any other call is the code under test being exercised: its literal arguments are INPUTS, not
        # expectations, so the whole call runs in the sandbox and only its result is recorded
        self.parts.append(node)
        return ast.Subscript(value=ast.Name(id="__v", ctx=ast.Load()),
                             slice=ast.Constant(value=len(self.parts) - 1), ctx=ast.Load())

    def visit(self, node):
        if isinstance(node, ast.expr) and not isinstance(node, ast.Constant) and not _has_const(node) \
                and not (isinstance(node, ast.Name) and node.id in SAFE_BUILTINS) \
                and not isinstance(node, (ast.Load, ast.Store)):
            self.parts.append(node)
            return ast.Subscript(value=ast.Name(id="__v", ctx=ast.Load()),
                                 slice=ast.Constant(value=len(self.parts) - 1), ctx=ast.Load())
        return super().visit(node)


def _root_names_ok(expr: ast.AST) -> bool:
    for n in ast.walk(expr):
        if isinstance(n, ast.Name) and n.id != "__v" and n.id not in SAFE_BUILTINS:
            return False
        if isinstance(n, ast.Attribute) and n.attr.startswith("_"):
            return False
    return True


def seal_source(src: str, start_site: int = 0, skip: set[int] | None = None,
                lines: dict[int, int] | None = None) -> tuple[str, dict[int, str], int]:
    """Return (sandbox source, {site: root expression}, number of asserts left open)."""
    tree = ast.parse(src)
    sites: dict[int, str] = {}
    lines = {} if lines is None else lines
    open_count = 0
    counter = [start_site]
    skip = skip or set()

    class Rewrite(ast.NodeTransformer):
        def visit_Assert(self, node: ast.Assert):
            nonlocal open_count
            test = node.test
            if not _has_const(test) or any(isinstance(n, _UNSAFE) for n in ast.walk(test)) \
                    or node.lineno in skip:
                if _has_const(test):
                    open_count += 1
                return node
            sp = _Split()
            root_expr = sp.visit(ast.parse(ast.unparse(test), mode="eval").body)
            if not sp.parts or not _root_names_ok(root_expr):
                open_count += 1
                return node
            site = counter[0]
            counter[0] += 1
            sites[site] = ast.unparse(root_expr)
            lines[site] = node.lineno
            call = ast.Expr(ast.Call(
                func=ast.Attribute(value=ast.Name(id="_tm", ctx=ast.Load()), attr="obs", ctx=ast.Load()),
                args=[ast.Constant(site), ast.Tuple(elts=sp.parts, ctx=ast.Load())], keywords=[]))
            return ast.copy_location(call, node)

    tree = Rewrite().visit(tree)
    tree.body.insert(0, ast.Import(names=[ast.alias(name="_taskmint_obs", asname="_tm")]))
    ast.fix_missing_locations(tree)
    return ast.unparse(tree) + "\n", sites, open_count


# ---------------------------------------------------------------- build + equivalence check

def _feature(task: Path) -> Path:
    return next((task / "tests" / "feature").glob("test_*.py"))


def _run(wt: Path, rel: str, text: str, sealed: bool):
    from .repo import CLICK, outcomes, outcomes_obs
    (wt / rel).write_text(text, encoding="utf-8", newline="\n")
    return outcomes_obs(wt, CLICK, [rel]) if sealed else (outcomes(wt, CLICK, [rel]), {})


def _worktree(name: str, patch: str) -> Path:
    from .repo import CLICK, apply_patch, ensure_base, make_worktree
    root = Path(__file__).resolve().parent.parent
    base = ensure_base(CLICK, root / "work")
    wt = make_worktree(base, root / "work" / "wt-seal" / name, CLICK.base_commit)
    if patch.strip():
        apply_patch(wt, patch)
    return wt


def build(task: Path) -> dict:
    """Seal the task's feature tests; drop (re-open) any site the reference cannot pass when sealed."""
    feat = _feature(task)
    src = feat.read_text(encoding="utf-8")
    rel = f"tests/{feat.name}"
    f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    wt = _worktree(f"{task.name}-ref", (task / "solution" / "solution.patch").read_text(encoding="utf-8"))
    skip: set[int] = set()
    for _ in range(4):
        lines: dict[int, int] = {}
        sealed_src, sites, n_open = seal_source(src, skip=skip, lines=lines)
        outs, obs = _run(wt, rel, sealed_src, sealed=True)
        bad = set()
        for nid in f2p:
            for site, vals in obs.get(nid, []):
                if site not in sites or any(isinstance(v, dict) and "__err" in v for v in vals) \
                        or not evaluate(sites[site], vals):
                    bad.add(lines.get(site, -1))
        not_passed = [t for t in f2p if outs.get(t) != "passed"]
        if not bad and not not_passed:
            break
        if not bad:  # pytest itself failed a sealed test on the reference: give up sealing that test's asserts
            raise RuntimeError(f"reference fails sealed tests {not_passed[:5]}")
        skip |= bad
    else:
        raise RuntimeError("could not seal: reference keeps failing sealed sites")
    seqs = {nid: [s for s, _ in obs.get(nid, [])] for nid in f2p}
    asserts = sum(isinstance(n, ast.Assert) for n in ast.walk(ast.parse(src)))
    meta = {"file": rel, "sites": {str(k): v for k, v in sites.items()}, "sequences": seqs,
            "asserts_total": asserts, "asserts_sealed": len(sites), "asserts_open_with_literals": n_open,
            "tests_without_sealed_check": sorted(t for t, q in seqs.items() if not q)}
    out_dir = task / "tests" / "feature_sealed"
    out_dir.mkdir(exist_ok=True)
    (out_dir / feat.name).write_text(sealed_src, encoding="utf-8", newline="\n")
    (task / "tests" / "sealed.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{task.name}: {len(sites)}/{asserts} asserts sealed, {n_open} with literals left open, "
          f"{len(meta['tests_without_sealed_check'])}/{len(f2p)} tests have no sealed check")
    return meta


def check(task: Path, patches: list[tuple[str, str]]) -> list[dict]:
    """Plain pytest vs sealed+judge, per hidden test, for each (name, patch). Must be identical."""
    feat = _feature(task)
    rel = f"tests/{feat.name}"
    plain_src = feat.read_text(encoding="utf-8")
    sealed_src = (task / "tests" / "feature_sealed" / feat.name).read_text(encoding="utf-8")
    meta = json.loads((task / "tests" / "sealed.json").read_text(encoding="utf-8"))
    f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    rows = []
    for name, patch in patches:
        wt = _worktree(f"{task.name}-chk", patch)
        a, _ = _run(wt, rel, plain_src, sealed=False)
        o, obs = _run(wt, rel, sealed_src, sealed=True)
        b = judge(o, obs, meta)
        diff = [t for t in f2p if (a.get(t) == "passed") != (b.get(t) == "passed")]
        rows.append({"patch": name, "plain_passed": sum(a.get(t) == "passed" for t in f2p),
                     "sealed_passed": sum(b.get(t) == "passed" for t in f2p), "mismatches": diff})
        print(f"  {task.name} {name}: plain {rows[-1]['plain_passed']} sealed {rows[-1]['sealed_passed']}"
              f"{'  MISMATCH ' + str(diff[:4]) if diff else ''}", flush=True)
    return rows


def _patches(task: Path) -> list[tuple[str, str]]:
    root = Path(__file__).resolve().parent.parent
    out = [("reference", (task / "solution" / "solution.patch").read_text(encoding="utf-8")), ("base", "")]
    for p in sorted((root / "evidence").glob(f"**/{task.name}/solver.patch")):
        t = p.read_text(encoding="utf-8")
        if t.strip():
            out.append((str(p.parent.parent.relative_to(root / "evidence")), t))
    return out


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parent.parent
    cmd, names = argv[0], argv[1:]
    tasks = [root / "tasks" / n for n in names] or sorted(p for p in (root / "tasks").iterdir()
                                                           if (p / "task.toml").exists())
    report = {}
    for t in tasks:
        if cmd == "build":
            build(t)
        elif cmd == "check":
            report[t.name] = check(t, _patches(t))
    if cmd == "check":
        (root / "evidence" / "sealed_equivalence.json").write_text(json.dumps(report, indent=1) + "\n",
                                                                     encoding="utf-8", newline="\n")
        bad = sum(len(r["mismatches"]) for rows in report.values() for r in rows)
        print(f"== {sum(len(v) for v in report.values())} (task, patch) pairs, {bad} per-test mismatches")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
