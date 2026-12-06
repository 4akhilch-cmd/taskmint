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
import copy
import json
import os
import re
import sys
from pathlib import Path

from .grader import SAFE_BUILTINS, decode, encode, evaluate, judge, size, unmask  # noqa: F401  (runtime half: grade.py)


# ---------------------------------------------------------------- build: rewrite asserts

def _empty(n: ast.AST) -> bool:
    """`[]`, `()`, `{}`, `set()`: an expected empty result is an expectation too."""
    return (isinstance(n, (ast.List, ast.Tuple, ast.Set)) and not n.elts) or (isinstance(n, ast.Dict) and not n.keys)         or (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("set", "dict", "list", "tuple")
            and not n.args and not n.keywords)


def _has_const(node: ast.AST) -> bool:
    # True/False/None count: `assert x is None`, `assert flag is True` state expectations too
    return any(_empty(n) and isinstance(getattr(n, "ctx", ast.Load()), ast.Load) for n in ast.walk(node)) or any(
        isinstance(n, ast.Constant)
               and not (isinstance(n.value, int) and not isinstance(n.value, bool) and n.value in (0, 1)
                        and _is_index(n, node))
               for n in ast.walk(node))


def _is_index(c: ast.Constant, root: ast.AST) -> bool:  # `x[0]`, `x[-1]` indices are structure, not expectations
    for n in ast.walk(root):
        if isinstance(n, ast.Subscript) and (n.slice is c or (isinstance(n.slice, ast.UnaryOp) and n.slice.operand is c)):
            return True
    return False


PLAIN_METHODS = {m for t in (str, bytes, list, tuple, dict, set) for m in dir(t) if not m.startswith('_')}

# Short-circuit `and`/`or` and comprehensions are sealed too (their free values are recorded, the logic runs in
# the root); these stay open:
_UNSAFE = (ast.IfExp, ast.Lambda, ast.NamedExpr, ast.Await, ast.Yield, ast.YieldFrom, ast.Starred)


def _bound(node: ast.AST) -> set[str]:
    """Names bound by comprehensions inside `node` (`c` in `any('x' in c for c in calls)`)."""
    return {t.id for n in ast.walk(node) if isinstance(n, ast.comprehension)
            for t in ast.walk(n.target) if isinstance(t, ast.Name)}


def _uses(node: ast.AST, names: set[str]) -> bool:
    return bool(names) and any(isinstance(n, ast.Name) and n.id in names for n in ast.walk(node))


def _vref(i: int) -> ast.Subscript:
    return ast.Subscript(value=ast.Name(id="__v", ctx=ast.Load()), slice=ast.Constant(value=i), ctx=ast.Load())


def _const_slice(sl: ast.AST) -> bool:
    """`x[:2]`, `x[1:-1]`: a slice of constant bounds selects part of a recorded value (an input, not an
    expectation). Recording the slice keeps it plain when the whole value is not (a tuple holding an exception)."""
    if not isinstance(sl, ast.Slice):
        return False
    return all(b is None or isinstance(b, ast.Constant) and isinstance(b.value, int)
               or isinstance(b, ast.UnaryOp) and isinstance(b.operand, ast.Constant) for b in (sl.lower, sl.upper, sl.step))


class _Split(ast.NodeTransformer):
    """Replace maximal literal-free sub-expressions by __v[i]; collect them (deduplicated when side-effect free)."""

    def __init__(self, bound: set[str] | None = None, pnames: set[str] | None = None):
        self.parts: list[ast.expr] = []
        self.bound = bound or set()
        self.pnames = pnames or set()
        self.bad = False

    def _part(self, node: ast.expr) -> ast.Subscript:
        if not any(isinstance(n, ast.Call) for n in ast.walk(node)):  # `result.output` twice -> one value
            d = ast.dump(node)
            for i, p in enumerate(self.parts):
                if ast.dump(p) == d:
                    return _vref(i)
        self.parts.append(node)
        return _vref(len(self.parts) - 1)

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
        if _uses(node, self.bound):  # code under test called per comprehension item: cannot be recorded
            self.bad = True
            return node
        # any other call is the code under test being exercised: its literal arguments are INPUTS, not
        # expectations, so the whole call runs in the sandbox and only its result is recorded
        return self._part(node)

    def visit(self, node):
        if isinstance(getattr(node, "ctx", None), ast.Store):
            return node
        if ((isinstance(node, ast.Attribute) and not node.attr.startswith("_"))
                or (isinstance(node, ast.Subscript) and ((isinstance(node.slice, ast.Constant)
                    and isinstance(node.slice.value, str)) or _const_slice(node.slice))))                 and isinstance(node.ctx, ast.Load) and not _uses(node, self.bound) and not _uses(node, self.pnames):
            base = node.value
            while isinstance(base, (ast.Attribute, ast.Subscript)):
                if isinstance(base, ast.Subscript) and not (isinstance(base.slice, (ast.Constant, ast.UnaryOp))
                                                            or _const_slice(base.slice)):
                    break
                base = base.value
            if isinstance(base, ast.Call):
                f = base.func
                plain = (isinstance(f, ast.Name) and f.id in SAFE_BUILTINS)                     or (isinstance(f, ast.Attribute) and f.attr in PLAIN_METHODS and not _has_const(f.value))
            else:
                plain = not isinstance(base, ast.Name) or base.id in SAFE_BUILTINS
            if not plain and (base is not node.value or isinstance(base, ast.Call) or isinstance(node, ast.Subscript)):
                # `runner.invoke(app, ['--help']).output`, `errs[2].option_name`: record the attribute's value,
                # not the (opaque) object it is read from
                return self._part(node)
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp)) and not any(
                _has_const(x) for x in [getattr(node, "elt", None), getattr(node, "key", None),
                                        getattr(node, "value", None), *(i for g in node.generators for i in g.ifs)]
                if x is not None):  # literals only in what is iterated over (inputs of a call) are allowed
            own = _bound(node)
            free = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} - own
            if not free & (self.bound | self.pnames) and not any(
                    isinstance(n, ast.Attribute) and n.attr.startswith("_") for n in ast.walk(node)):
                # `[i.value for i in items]`: the list of plain values is recorded, not the items themselves
                return self._part(node)
        if isinstance(node, ast.FormattedValue):  # f"...{x}...": record x, format in the root
            node.value = self.visit(node.value)
            return node
        if isinstance(node, ast.Name) and node.id in self.pnames and isinstance(node.ctx, ast.Load):
            # a parametrize argument: its value per test id is stored with the expectations (root side)
            return ast.Subscript(value=ast.Name(id="__p", ctx=ast.Load()), slice=ast.Constant(node.id),
                                 ctx=ast.Load())
        if isinstance(node, ast.expr) and not isinstance(node, ast.Constant) and not _has_const(node) \
                and not (_uses(node, self.pnames) and not isinstance(node, ast.Call)) \
                and not (isinstance(node, ast.Name) and (node.id in SAFE_BUILTINS or node.id in self.bound)) \
                and not _uses(node, self.bound):
            return self._part(node)
        return super().visit(node)


def _root_names_ok(expr: ast.AST, bound: set[str] = frozenset()) -> bool:
    for n in ast.walk(expr):
        if isinstance(n, ast.Name) and n.id not in ("__v", "__p") and n.id not in SAFE_BUILTINS and n.id not in bound:
            return False
        if isinstance(n, ast.Attribute) and n.attr.startswith("_"):
            return False
    return True


def _literal_expectation(test: ast.AST) -> bool:
    """An assert whose comparison has a literal operand (`x == "Error: ..."`, `"a" in out`): its expected value is
    readable if the assert stays open. `f(x, strict=False) == f(x)` compares two computed values: no expected value
    is visible, even though `x` may be a literal argument."""
    def lit(n):
        return isinstance(n, ast.Constant) or (isinstance(n, (ast.Tuple, ast.List, ast.Set))
                                               and all(lit(e) for e in n.elts))
    return any(isinstance(c, ast.Compare) and any(lit(o) for o in [c.left, *c.comparators])
               for c in ast.walk(test))


def _states_expectation(expr: ast.AST) -> bool:
    """The root expression must compare against a literal of its own: `__v[0] == __v[1]` (both sides computed in
    the sandbox) checks nothing a forger cannot satisfy."""
    idx = {id(n.slice) for n in ast.walk(expr) if isinstance(n, ast.Subscript)
           and isinstance(n.value, ast.Name) and n.value.id == "__v"}
    return any((isinstance(n, ast.Constant) and id(n) not in idx) or _empty(n) for n in ast.walk(expr))


def _exc_names(node: ast.AST) -> list[str] | None:
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Attribute):
        return [node.attr]
    if isinstance(node, ast.Tuple):
        out = [_exc_names(e) for e in node.elts]
        return None if any(o is None for o in out) else [n for o in out for n in o]
    return None


def _obs_call(st: ast.stmt):
    """(site, parts) if `st` is `_tm.obs(SITE, (parts...))`."""
    if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and isinstance(st.value.func, ast.Attribute) \
            and st.value.func.attr == "obs" and isinstance(st.value.func.value, ast.Name) \
            and st.value.func.value.id == "_tm":
        return st.value.args[0].value, st.value.args[1].elts
    return None


class _Reindex(ast.NodeTransformer):
    def __init__(self, mapping: dict[int, int]):
        self.mapping = mapping

    def visit_Subscript(self, node):
        if isinstance(node.value, ast.Name) and node.value.id == "__v" and isinstance(node.slice, ast.Constant):
            return _vref(self.mapping[node.slice.value])
        return self.generic_visit(node)


def _merge_adjacent(tree: ast.AST, sites: dict[int, str], lines: dict[int, list[int]]) -> None:
    """Back-to-back sealed asserts become ONE site with one shared set of values: two checks on `result.output`
    cannot be fed two different (contradictory) outputs."""
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            body = getattr(node, field, None)
            if not isinstance(body, list) or not body or not isinstance(body[0], ast.stmt):
                continue
            out: list[ast.stmt] = []
            for st in body:
                a = _obs_call(out[-1]) if out else None
                b = _obs_call(st)
                # an end-of-test marker (empty observation) always stays its own site: merged into the last
                # check it would (a) mark which tests end on a check, a shape side channel, and (b) share that
                # check's line, so a failing check at build time dropped the marker too (review/REDTEAM_R11.md)
                if a and b and b[1] and a[1]:
                    (sa, pa), (sb, pb) = a, b
                    mapping = {}
                    for i, p in enumerate(pb):
                        d = ast.dump(p)
                        j = next((k for k, q in enumerate(pa) if ast.dump(q) == d
                                  and not any(isinstance(n, ast.Call) for n in ast.walk(p))), None)
                        if j is None:
                            pa.append(p)
                            j = len(pa) - 1
                        mapping[i] = j
                    eb = _Reindex(mapping).visit(ast.parse(sites[sb], mode="eval").body)
                    sites[sa] = f"({sites[sa]}) and ({ast.unparse(eb)})"
                    lines[sa] = lines[sa] + lines.pop(sb)
                    del sites[sb]
                    continue
                out.append(st)
            setattr(node, field, out)


def _renumber(tree: ast.AST, sites: dict[int, str], lines: dict[int, list[int]], start: int) -> None:
    """Sites numbered start, start+1, ... in source order after merging: gaps left by merged asserts would tell
    code under test how many checks a test makes (review/REDTEAM_R10.md, A3)."""
    order: list[int] = []

    class V(ast.NodeVisitor):
        def visit_Call(self, node):
            f = node.func
            if isinstance(f, ast.Attribute) and f.attr in ("obs", "raises") and isinstance(f.value, ast.Name) \
                    and f.value.id == "_tm" and node.args and isinstance(node.args[0], ast.Constant):
                order.append(node.args[0].value)
            self.generic_visit(node)

    V().visit(tree)
    new = {old: start + i for i, old in enumerate(order)}

    class R(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            f = node.func
            if isinstance(f, ast.Attribute) and f.attr in ("obs", "raises") and isinstance(f.value, ast.Name) \
                    and f.value.id == "_tm" and node.args and isinstance(node.args[0], ast.Constant):
                node.args[0] = ast.Constant(new[node.args[0].value])
            return node

    R().visit(tree)
    s, ln = dict(sites), dict(lines)
    sites.clear()
    lines.clear()
    for old, nw in new.items():
        sites[nw] = s[old]
        lines[nw] = ln[old]


_PAD_ATTRS = ("exit_code", "output", "stdout")
_PAD_CALLS = ("strip", "rstrip", "lstrip", "splitlines", "lower")


def _pad_key(part: ast.AST):
    """(root name, source) of a side-effect-free read off a test runner result (`result.output.strip()`)."""
    node = part
    while isinstance(node, ast.Call) and not node.args and not node.keywords             and isinstance(node.func, ast.Attribute) and node.func.attr in _PAD_CALLS:
        node = node.func.value
    if isinstance(node, ast.Attribute) and node.attr in _PAD_ATTRS and isinstance(node.value, ast.Name):
        if node.attr == "exit_code" and part is not node:
            return None
        return node.value.id, ast.unparse(part)
    return None


def _is_tm(node: ast.AST, attr: str) -> bool:
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == attr
            and isinstance(node.func.value, ast.Name) and node.func.value.id == "_tm")


def _disguise_raises(tree: ast.AST, sites: dict[int, str], lines: dict[int, list[int]]) -> None:
    """Make a check that must raise look like one that must not (review/REDTEAM_R11.md H1, R12).

    A sealed `with pytest.raises(E):` became `with _tm.raises(site): f(x)`, so code under test could walk the
    stack, see that its caller is inside such a block and raise on cue. Now every sealed check has the same shape,
    `with _tm.raises(a): _tm.obs(b, (value,))`:
      * a check that must not raise: its root expression for `a` is `__v[0] is None` (the block raised nothing);
      * a call that must raise: its value goes through `_tm.obs(b, ...)`, a site whose root expression is
        `False` - it is reached only if the call returned, which fails the test (as `pytest.raises` would).
    Only sealed.json says which is which. End-of-test markers (`_tm.obs(n, ())`) are left as they are."""
    nxt = [max(sites, default=0) + 1]

    def new(expr: str, ln: list[int]) -> int:
        s = nxt[0]
        nxt[0] += 1
        sites[s] = expr
        lines[s] = list(ln)
        return s

    def wrap_obs(st: ast.Expr) -> ast.With:
        site = st.value.args[0].value
        guard = new("__v[0] is None", lines.get(site, []))
        return ast.With(items=[ast.withitem(context_expr=ast.Call(
            func=ast.Attribute(value=ast.Name(id="_tm", ctx=ast.Load()), attr="raises", ctx=ast.Load()),
            args=[ast.Constant(guard)], keywords=[]))], body=[st])

    def visit(stmts: list[ast.stmt]) -> list[ast.stmt]:
        out = []
        for st in stmts:
            if isinstance(st, ast.With) and len(st.items) == 1 and _is_tm(st.items[0].context_expr, "raises"):
                b = st.body
                if len(b) == 1 and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Call) \
                        and not _is_tm(b[0].value, "obs"):
                    site = st.items[0].context_expr.args[0].value
                    probe = new("False", lines.get(site, []))
                    b[0] = ast.Expr(ast.Call(
                        func=ast.Attribute(value=ast.Name(id="_tm", ctx=ast.Load()), attr="obs", ctx=ast.Load()),
                        args=[ast.Constant(probe), ast.Tuple(elts=[b[0].value], ctx=ast.Load())], keywords=[]))
                out.append(st)
                continue
            if isinstance(st, ast.Expr) and _is_tm(st.value, "obs") and len(st.value.args) == 2 \
                    and isinstance(st.value.args[1], ast.Tuple) and st.value.args[1].elts:
                out.append(wrap_obs(st))
                continue
            for field in ("body", "orelse", "finalbody"):
                if isinstance(getattr(st, field, None), list) and field != "body" or (
                        field == "body" and isinstance(st, (ast.For, ast.AsyncFor, ast.While, ast.If, ast.With,
                                                            ast.AsyncWith, ast.Try))):
                    setattr(st, field, visit(getattr(st, field)))
            if isinstance(st, ast.Try):
                for h in st.handlers:
                    h.body = visit(h.body)
            out.append(st)
        return out

    for fn in [f for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
               and f.name.startswith("test")]:
        fn.body = visit(fn.body)


def _pad_shapes(tree: ast.AST, sites: dict[int, str]) -> None:
    """Observe the same reads at every check on a runner result: which values a sealed check observes would
    otherwise tell code under test what the check is about ((exit_code,) = must succeed; (exit_code, output) =
    an error message is checked; review/REDTEAM_R10.md, A5). Parts are put in one canonical order per name;
    the root expression's indices follow."""
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and n.func.attr == "obs" and isinstance(n.func.value, ast.Name) and n.func.value.id == "_tm"
             and len(n.args) == 2 and isinstance(n.args[0], ast.Constant) and isinstance(n.args[1], ast.Tuple)]
    union: dict[str, set[str]] = {}
    for c in calls:
        for e in c.args[1].elts:
            k = _pad_key(e)
            if k:
                union.setdefault(k[0], set()).add(k[1])
    for c in calls:
        elts = c.args[1].elts
        roots = {k[0] for k in map(_pad_key, elts) if k}
        if not roots:
            continue
        pads = {src for r in roots for src in union[r]}
        srcs = [ast.unparse(e) for e in elts]
        other = [i for i, e in enumerate(elts) if not (_pad_key(e) and _pad_key(e)[0] in roots)]
        canon = sorted(pads)
        new_elts = [elts[i] for i in other] + [ast.parse(x, mode="eval").body for x in canon]
        new_srcs = [srcs[i] for i in other] + canon
        old_to_new = {i: new_srcs.index(srcs[i]) for i in range(len(elts))}
        site = c.args[0].value
        if site in sites:
            sites[site] = re.sub(r"__v\[(\d+)\]", lambda m: f"__v[{old_to_new[int(m.group(1))]}]", sites[site])
        c.args[1] = ast.Tuple(elts=new_elts, ctx=ast.Load())


def _strip_docstrings(tree: ast.AST) -> None:
    """Docstrings of the module and of test functions (they describe the expected behaviour). Docstrings of
    commands defined inside a test are inputs (help text) and stay."""
    for n in [tree, *(f for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                      and f.name.startswith("test"))]:
        if n.body \
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) \
                and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]


def _mask_names(tree: ast.Module) -> dict[str, str]:
    """Rename test functions to test_c001, test_c002, ...: a name like `test_r3_no_suggestion_when_far` tells code
    under test which answer the test wants. Returns {masked: real}."""
    names: dict[str, str] = {}
    scopes = [tree.body] + [c.body for c in tree.body if isinstance(c, ast.ClassDef)]
    for body in scopes:
        for f in body:
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test"):
                new = f"test_c{len(names) + 1:03d}"
                names[new] = f.name
                f.name = new
    return names


def _param_names(fn: ast.FunctionDef) -> set[str]:
    """Argument names given by @pytest.mark.parametrize (not indirect ones: those go through a fixture)."""
    out: set[str] = set()
    for d in fn.decorator_list:
        if not (isinstance(d, ast.Call) and ast.unparse(d.func).endswith("mark.parametrize") and d.args):
            continue
        if any(k.arg == "indirect" for k in d.keywords):
            continue
        a = d.args[0]
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            out |= {x.strip() for x in a.value.split(",") if x.strip()}
        elif isinstance(a, (ast.Tuple, ast.List)):
            out |= {e.value for e in a.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}
    return out


def _pure_call(node: ast.AST, pkg: str) -> bool:
    """`click.style('Usage:', fg='yellow')`: a call into the package whose arguments are all literals (or such calls)."""
    if not isinstance(node, ast.Call):
        return False
    f, parts = node.func, []
    while isinstance(f, ast.Attribute):
        parts.append(f.attr)
        f = f.value
    if not (isinstance(f, ast.Name) and f.id == pkg) or any(p.startswith("_") for p in parts) or not parts:
        return False
    args = list(node.args) + [k.value for k in node.keywords if k.arg]
    if len(args) != len(node.args) + len(node.keywords):
        return False
    return all(isinstance(a, ast.Constant) or _pure_call(a, pkg) for a in args)


def pure_calls(src: str, pkg: str) -> list[str]:
    """Source of every pure call inside an assert (see _pure_call)."""
    out = []
    for a in ast.walk(ast.parse(src)):
        if isinstance(a, ast.Assert):
            out += [ast.unparse(n) for n in ast.walk(a.test) if _pure_call(n, pkg)]
    return sorted(set(out))


_BAKE_SCRIPT = r"""
import json, sys
mod = __import__(sys.argv[1])
out = {}
for e in json.loads(open(sys.argv[2], encoding="utf-8").read()):
    try:
        v = eval(e, {sys.argv[1]: mod})
    except Exception:
        continue
    if isinstance(v, (str, bytes, int, float, bool)) or v is None:
        out[e] = repr(v)
open(sys.argv[3], "w", encoding="utf-8").write(json.dumps(out))
"""


def _bake(wt: Path, src: str) -> dict[str, str]:
    """{call source: repr of its value on the reference checkout} for the pure calls in the tests' asserts.

    Such a call computes an expected value (`click.style('Usage:', fg='yellow')`), not the behaviour under
    test. Evaluated in the sandbox it would be agent-controlled, so the assert stayed open; evaluated once
    here on the reference it becomes a literal held by the root like any other expectation."""
    import subprocess
    import tempfile
    from .repo import test_env
    cfg = _cfg()
    exprs = pure_calls(src, cfg.package or cfg.name)
    if not exprs:
        return {}
    d = Path(tempfile.mkdtemp(prefix="tm-bake-"))
    (d / "bake.py").write_text(_BAKE_SCRIPT, encoding="utf-8")
    (d / "in.json").write_text(json.dumps(exprs), encoding="utf-8")
    try:  # stdin closed: a call that would prompt fails instead of waiting
        subprocess.run([sys.executable, str(d / "bake.py"), cfg.package or cfg.name, str(d / "in.json"),
                        str(d / "out.json")], cwd=wt, env=test_env(wt, cfg), capture_output=True, timeout=120,
                       stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {}
    try:
        return json.loads((d / "out.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def seal_source(src: str, start_site: int = 0, skip: set[int] | None = None,
                lines: dict[int, list[int]] | None = None, mask: bool = False, params: bool = True,
                baked: dict[str, str] | None = None, end_marks: bool = True,
                pad: bool = True, disguise: bool = False):
    """Return (sandbox source, {site: root expression}, number of asserts left open[, {masked: real name}])."""
    tree = ast.parse(src)
    baked = baked or {}

    class _Bake(ast.NodeTransformer):
        def visit_Call(self, node):
            v = baked.get(ast.unparse(node))
            if v is not None:
                return ast.copy_location(ast.parse(v, mode="eval").body, node)
            return self.generic_visit(node)
    sites: dict[int, str] = {}
    lines = {} if lines is None else lines
    open_count = 0
    counter = [start_site]
    skip = skip or set()

    def new_site(expr: str, lineno: int) -> int:
        site = counter[0]
        counter[0] += 1
        sites[site] = expr
        lines[site] = [lineno]
        return site

    class _Subst(ast.NodeTransformer):
        def __init__(self, consts):
            self.consts = consts

        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Load) and node.id in self.consts:
                return ast.copy_location(copy.deepcopy(self.consts[node.id]), node)
            return node

    class Rewrite(ast.NodeTransformer):
        consts: dict[str, ast.expr] = {}

        pnames: set[str] = set()

        def visit_FunctionDef(self, fn):
            prev_p = self.pnames
            if params and fn.name.startswith("test"):
                self.pnames = _param_names(fn)
            stores = [n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]
            stores += [a.arg for a in ast.walk(fn.args) if isinstance(a, ast.arg)]
            consts = {}
            # names read outside asserts (`order.append(...)` in a callback, passed to a call): a mutable literal
            # bound to one of them (`order = []`) is state that changes, not an expected value
            in_asserts = {id(n) for a in ast.walk(fn) if isinstance(a, ast.Assert) for n in ast.walk(a)}
            escaping = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                        and id(n) not in in_asserts}
            for st in fn.body:  # `expected = {...}` assigned once at the top level of the test: a literal
                if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) \
                        and isinstance(st.value, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp)) \
                        and st.targets[0].id in escaping:
                    continue
                if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) \
                        and stores.count(st.targets[0].id) == 1 and _has_const(st.value):
                    try:
                        ast.literal_eval(st.value)
                    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                        continue
                    consts[st.targets[0].id] = st.value
            prev, self.consts = self.consts, consts
            self.generic_visit(fn)
            self.consts = prev
            self.pnames = prev_p
            loads = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
            fn.body = [st for st in fn.body
                       if not (isinstance(st, ast.Assign) and len(st.targets) == 1
                               and isinstance(st.targets[0], ast.Name) and st.targets[0].id in consts
                               and st.targets[0].id not in loads)] or [ast.Pass()]
            return fn

        def visit_Assert(self, node: ast.Assert):
            nonlocal open_count
            test = _Subst(self.consts).visit(copy.deepcopy(node.test))
            if baked:
                b = _Bake().visit(copy.deepcopy(test))
                probe = _Split(_bound(b), set())
                probe.visit(ast.parse(ast.unparse(b), mode="eval").body)
                if probe.parts:  # bake an expected value only if the code under test is still observed
                    test = b
            pn = {n.id for n in ast.walk(test) if isinstance(n, ast.Name)} & self.pnames
            if not _has_const(test) and not pn:
                return node
            if any(isinstance(n, _UNSAFE) for n in ast.walk(test)) or node.lineno in skip:
                open_count += _literal_expectation(test)
                return node
            bound = _bound(test)
            sp = _Split(bound, pn - bound)
            root_expr = sp.visit(ast.parse(ast.unparse(test), mode="eval").body)
            if sp.bad or not sp.parts or not _root_names_ok(root_expr, bound) or not _states_expectation(root_expr):
                open_count += _literal_expectation(test)
                return node
            site = new_site(ast.unparse(root_expr), node.lineno)
            call = ast.Expr(ast.Call(
                func=ast.Attribute(value=ast.Name(id="_tm", ctx=ast.Load()), attr="obs", ctx=ast.Load()),
                args=[ast.Constant(site), ast.Tuple(elts=sp.parts, ctx=ast.Load())], keywords=[]))
            return ast.copy_location(call, node)

        def visit_With(self, node: ast.With):
            self.generic_visit(node)
            if len(node.items) != 1 or node.lineno in skip:
                return node
            c = node.items[0].context_expr
            if not (isinstance(c, ast.Call) and ast.unparse(c.func) in ("pytest.raises", "raises") and len(c.args) == 1):
                return node
            names = _exc_names(c.args[0])
            kw = {k.arg: k.value for k in c.keywords}
            if not names or set(kw) - {"match"} or ("match" in kw and not (
                    isinstance(kw["match"], ast.Constant) and isinstance(kw["match"].value, str))):
                return node
            pattern = kw["match"].value if "match" in kw else None
            site = new_site(f"__raised(__v[0], {tuple(names)!r}, {pattern!r})", node.lineno)
            node.items[0].context_expr = ast.Call(
                func=ast.Attribute(value=ast.Name(id="_tm", ctx=ast.Load()), attr="raises", ctx=ast.Load()),
                args=[ast.Constant(site)], keywords=[])
            return node

    tree = Rewrite().visit(tree)
    if end_marks:
        for fn in [f for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and f.name.startswith("test") and f.lineno not in skip]:
            # reached only if the whole test body ran: a test with no literal check still cannot pass on a
            # rewritten report alone, and a test that stops early hits a different sequence
            site = new_site("True", fn.lineno)
            lines[site] = []  # never a line build_p2p can skip: every passing test must reach its marker
            fn.body.append(ast.Expr(ast.Call(
                func=ast.Attribute(value=ast.Name(id="_tm", ctx=ast.Load()), attr="obs", ctx=ast.Load()),
                args=[ast.Constant(site), ast.Tuple(elts=[], ctx=ast.Load())], keywords=[])))
    _merge_adjacent(tree, sites, lines)
    _renumber(tree, sites, lines, start_site)
    if pad:
        _pad_shapes(tree, sites)
    if disguise:
        _disguise_raises(tree, sites, lines)
        _renumber(tree, sites, lines, start_site)
    _strip_docstrings(tree)
    names = _mask_names(tree) if mask else {}
    at = next((i for i, st in enumerate(tree.body)
               if not (isinstance(st, ast.ImportFrom) and st.module == "__future__")), len(tree.body))
    tree.body.insert(at, ast.Import(names=[ast.alias(name="_taskmint_obs", asname="_tm")]))
    ast.fix_missing_locations(tree)
    out = ast.unparse(tree) + "\n"
    return (out, sites, open_count, names) if mask else (out, sites, open_count)


# ---------------------------------------------------------------- root-only parametrize arguments

def _is_parametrize(d: ast.AST) -> bool:
    return (isinstance(d, ast.Call) and ast.unparse(d.func).endswith("mark.parametrize") and len(d.args) >= 2
            and not any(k.arg == "indirect" for k in d.keywords))


def _argnames(node: ast.AST) -> list[str] | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [x.strip() for x in node.value.split(",") if x.strip()]
    if isinstance(node, (ast.Tuple, ast.List)) and all(isinstance(e, ast.Constant) and isinstance(e.value, str)
                                                       for e in node.elts):
        return [e.value for e in node.elts]
    return None


def strip_root_params(src: str, cases: dict[str, list[dict[str, str]]]) -> tuple[str, set[str], int]:
    """Drop parametrize arguments the sealed test body never reads.

    Sealing moves an expected value such as `suffix` in `f(x) == f"1.0 {suffix}"` to the root (`__p['suffix']`),
    but pytest would still bind it in the test frame, where code under test can read it (R12 ParamLeak), and the
    decorator would still spell it out in the source. For every test that has such an argument, all its parametrize
    decorators are replaced by one whose rows are the collected cases (`cases`: masked function -> per case, in
    collection order, {argument: repr(value)}) restricted to the arguments the body reads, written as literals, with
    opaque ids (`k0`, `k1`, ...: pytest's own ids are built from the values). Tests whose kept values have no
    literal form are left as they are. Returns (source, functions changed, arguments dropped); the root maps the
    opaque ids back with `case_ids`."""
    tree = ast.parse(src)
    changed: set[str] = set()
    dropped = 0
    for fn in [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
               and n.name.startswith("test")]:
        decs = [d for d in fn.decorator_list if _is_parametrize(d)]
        if not decs or fn.name not in cases or any(
                isinstance(d, ast.Call) and ast.unparse(d.func).endswith("parametrize") and d not in decs
                for d in fn.decorator_list):
            continue
        names = [n for d in decs for n in (_argnames(d.args[0]) or [None])]
        if None in names:
            continue
        loaded = {n.id for st in fn.body for n in ast.walk(st) if isinstance(n, ast.Name)}
        loaded |= {n.id for d in fn.decorator_list if d not in decs for n in ast.walk(d) if isinstance(n, ast.Name)}
        unused = [n for n in names if n not in loaded]
        if not unused:
            continue
        keep = [n for n in names if n in loaded]
        rows = []
        try:
            for case in cases[fn.name]:
                vals = [ast.parse(case[n], mode="eval").body for n in keep]
                for v, n in zip(vals, keep):
                    if ast.literal_eval(v) != ast.literal_eval(case[n]):
                        raise ValueError(n)
                rows.append(vals[0] if len(vals) == 1 else ast.Tuple(elts=vals, ctx=ast.Load()) if vals
                            else ast.Constant(len(rows)))
        except (ValueError, SyntaxError, KeyError, TypeError):
            continue  # a kept value without a literal form: leave this test unchanged
        dec = ast.Call(
            func=ast.Attribute(value=ast.Attribute(value=ast.Name(id="pytest", ctx=ast.Load()), attr="mark",
                                                   ctx=ast.Load()), attr="parametrize", ctx=ast.Load()),
            args=[ast.Constant(",".join(keep) or "_tm_case"), ast.List(elts=rows, ctx=ast.Load())],
            keywords=[ast.keyword(arg="ids", value=ast.List(elts=[ast.Constant(f"k{i}") for i in range(len(rows))],
                                                            ctx=ast.Load()))])
        fn.decorator_list = [d for d in fn.decorator_list if d not in decs] + [dec]
        fn.args.args = [a for a in fn.args.args if a.arg not in unused] + ([] if keep else [ast.arg(arg="_tm_case")])
        changed.add(fn.name)
        dropped += len(unused)
    return (ast.unparse(tree) + "\n" if changed else src), changed, dropped


_COLLECT_SCRIPT = r"""
import json, sys
import pytest
out = []
class P:
    def pytest_collection_modifyitems(self, items):
        for it in items:
            cs = getattr(it, "callspec", None)
            out.append([it.nodeid, {k: repr(v) for k, v in cs.params.items()} if cs is not None else {}])
pytest.main(["--collect-only", "-q", "-p", "no:cacheprovider", *sys.argv[2:]], plugins=[P()])
open(sys.argv[1], "w", encoding="utf-8").write(json.dumps(out))
"""


def _collect_ids(wt: Path, rel: str, text: str) -> list[list]:
    """[[node id, {argument: repr(value)}], ...] in collection order."""
    import shutil
    import subprocess
    import tempfile
    from .repo import test_env
    (wt / rel).write_text(text, encoding="utf-8", newline="\n")
    d = Path(tempfile.mkdtemp(prefix="tm-ids-"))
    (d / "c.py").write_text(_COLLECT_SCRIPT, encoding="utf-8")
    (d / "_taskmint_obs.py").write_text("", encoding="utf-8")  # sealed files import it; collection needs no body
    env = test_env(wt, _cfg())
    env["PYTHONPATH"] = str(d) + os.pathsep + env.get("PYTHONPATH", "")
    subprocess.run([sys.executable, str(d / "c.py"), str(d / "out.json"), rel], cwd=wt, env=env,
                   capture_output=True, timeout=600)
    out = json.loads((d / "out.json").read_text(encoding="utf-8"))
    shutil.rmtree(d, ignore_errors=True)
    return out


def _fn_of(nodeid: str) -> str:
    return nodeid.split("::", 1)[1].split("[", 1)[0]


def plain_cases(wt: Path, rel: str, src: str, names: dict[str, str]) -> dict[str, list[dict[str, str]]]:
    """Masked function -> collected cases of the plain (real) test file, in order."""
    real_to_masked = {v: k for k, v in names.items() if "[" not in k}
    out: dict[str, list[dict[str, str]]] = {}
    for nid, params in _collect_ids(wt, rel, src):
        if params:
            out.setdefault(real_to_masked.get(_fn_of(nid), _fn_of(nid)), []).append(params)
    return out


def case_ids(wt: Path, rel: str, plain_src: str, sealed_src: str, names: dict[str, str],
             changed: set[str]) -> dict[str, str]:
    """{masked opaque case `test_c002[k3]`: `test_c002[<real pytest id>]`} for the functions strip_root_params changed,
    matched by collection order (the cases keep their order)."""
    real = [n for n, _ in _collect_ids(wt, rel, plain_src)]
    masked = [n for n, _ in _collect_ids(wt, rel, sealed_src)]
    out: dict[str, str] = {}
    for fn in changed:
        r = [n for n in real if _fn_of(n) == names.get(fn, fn)]
        m = [n for n in masked if _fn_of(n) == fn]
        if len(r) != len(m) or not r:
            raise RuntimeError(f"{fn}: {len(m)} sealed cases vs {len(r)} real ones")
        for a, b in zip(m, r):
            out[a.split("::", 1)[1]] = fn + "[" + b.split("[", 1)[1]
    return out


# ---------------------------------------------------------------- build + equivalence check

_PARAMS_SCRIPT = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
import grade as g
import pytest
out = {}
class P:
    def pytest_collection_modifyitems(self, items):
        for it in items:
            cs = getattr(it, "callspec", None)
            if cs is not None:
                out[it.nodeid] = {k: g.encode_obs(v) for k, v in cs.params.items()}
pytest.main(["--collect-only", "-q", "-p", "no:cacheprovider", *sys.argv[3:]], plugins=[P()])
open(sys.argv[2], "w", encoding="utf-8").write(json.dumps(out))
"""


def _collect_params(wt: Path, files: list[str]) -> dict:
    """{node id: {parametrize argument: encoded value}} of the reference checkout."""
    import shutil
    import subprocess
    import tempfile
    from .repo import test_env
    d = Path(tempfile.mkdtemp(prefix="tm-params-"))
    shutil.copy(Path(__file__).with_name("grader.py"), d / "grade.py")
    (d / "collect.py").write_text(_PARAMS_SCRIPT, encoding="utf-8")
    subprocess.run([sys.executable, str(d / "collect.py"), str(d), str(d / "out.json"), *files], cwd=wt,
                   env=test_env(wt, _cfg()), capture_output=True, timeout=600)
    out = json.loads((d / "out.json").read_text(encoding="utf-8"))
    shutil.rmtree(d, ignore_errors=True)
    return out


def _params_for(seqs: dict, sites: dict, allp: dict) -> dict:
    """Keep the parametrize values each sealed test's checks refer to."""
    out = {}
    for nid, seq in seqs.items():
        used = {m for s in seq for m in re.findall(r"__p\['(\w+)'\]", sites.get(s, ""))}
        if used:
            out[nid] = {k: v for k, v in allp.get(nid, {}).items() if k in used}
    return out


_CFG = None  # the target repository of the task being sealed (set by build/check/build_p2p)


def _cfg():
    from .repo import CLICK
    return _CFG or CLICK


def _use(cfg) -> None:
    global _CFG
    _CFG = cfg


def _feature(task: Path) -> Path:
    return next((task / "tests" / "feature").glob("test_*.py"))


def _run(wt: Path, rel: str, text: str, sealed: bool):
    from .repo import outcomes, outcomes_obs
    (wt / rel).write_text(text, encoding="utf-8", newline="\n")
    return outcomes_obs(wt, _cfg(), [rel]) if sealed else (outcomes(wt, _cfg(), [rel]), {})


def _worktree(name: str, patch: str) -> Path:
    from .repo import apply_patch, ensure_base, make_worktree
    root = Path(__file__).resolve().parent.parent
    base = ensure_base(_cfg(), root / "work")
    wt = make_worktree(base, root / "work" / "wt-seal" / (name if _cfg().name == "click" else f"{_cfg().name}-{name}"),
                       _cfg().base_commit)
    if patch.strip():
        apply_patch(wt, patch)
    return wt


def _substring_site(expr: str) -> bool:
    """`'x' in __v[0]`: the only kind of check a bigger value (a spray of candidate outputs) can satisfy."""
    return any(isinstance(n, ast.Compare) and any(isinstance(o, ast.In) for o in n.ops)
               for n in ast.walk(ast.parse(expr, mode="eval")))


def _sizes(obs: list, sites: dict) -> list:
    """Reference size of every value observed at a substring check (None elsewhere: exact checks need no cap,
    and paths in values differ in length between machines)."""
    return [[size(v) for v in vals] if site in sites and _substring_site(sites[site]) else None
            for site, vals in obs]


def build(task: Path) -> dict:
    """Seal the task's feature tests; drop (re-open) any site the reference cannot pass when sealed."""
    from .repo import repo_for_task
    _use(repo_for_task(task))
    feat = _feature(task)
    src = feat.read_text(encoding="utf-8")
    rel = f"tests/{feat.name}"
    f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    from .repo import reference_patch
    wt = _worktree(f"{task.name}-ref", reference_patch(task))
    skip: set[int] = set()
    (wt / rel).write_text(src, encoding="utf-8", newline="\n")
    allp = _collect_params(wt, [rel])  # parametrize values per (real) test id
    baked = _bake(wt, src)  # expected values computed by literal-only calls into the package
    for _ in range(6):
        lines: dict[int, list[int]] = {}
        sealed_src, sites, n_open, names = seal_source(src, skip=skip, lines=lines, mask=True, baked=baked,
                                                       disguise=True)
        sealed_src, changed, n_dropped = strip_root_params(sealed_src, plain_cases(wt, rel, src, names))
        if changed:
            names = {**names, **case_ids(wt, rel, src, sealed_src, names, changed)}
        outs, obs = _run(wt, rel, sealed_src, sealed=True)
        outs, obs = unmask(outs, names), unmask(obs, names)
        bad = set()
        for nid in f2p:
            for site, vals in obs.get(nid, []):
                if site not in sites or any(isinstance(v, dict) and "__err" in v for v in vals) \
                        or not evaluate(sites[site], vals, allp.get(nid)):
                    bad |= set(lines.get(site, [-1]))
        not_passed = [t for t in f2p if outs.get(t) != "passed"]
        if not bad and not not_passed:
            break
        if not bad:  # pytest failed a sealed test on the reference: re-open the raises blocks of those tests
            fns = {t.split("::", 1)[1].split("[", 1)[0] for t in not_passed}
            tree = ast.parse(src)
            more = {w.lineno for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name in fns
                    for w in ast.walk(f) if isinstance(w, ast.With)}
            if not more - skip:
                # then its asserts: a sealed check evaluates every observed part up front, which an assert that
                # relies on `and` short-circuiting (`len(x) == 1 and x[0].type == ...`) cannot afford
                more = {a.lineno for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name in fns
                        for a in ast.walk(f) if isinstance(a, ast.Assert)}
            if not more - skip:
                raise RuntimeError(f"reference fails sealed tests {not_passed[:5]}")
            bad = more
        skip |= bad
    else:
        raise RuntimeError("could not seal: reference keeps failing sealed sites")
    seqs = {nid: [s for s, _ in obs.get(nid, [])] for nid in f2p}
    sizes = {nid: _sizes(obs.get(nid, []), sites) for nid in f2p}
    tree = ast.parse(src)
    asserts = sum(isinstance(n, ast.Assert) for n in ast.walk(tree))
    raises = sum(isinstance(n, ast.With) and any("raises" in ast.unparse(i.context_expr) for i in n.items)
                 for n in ast.walk(tree))
    assert_lines = {n.lineno for n in ast.walk(tree) if isinstance(n, ast.Assert)}
    sealed_asserts = len({ln for k, v in lines.items() if not sites[k].startswith("__raised(") for ln in v}
                         & assert_lines)
    meta = {"file": rel, "sites": {str(k): v for k, v in sites.items()}, "sequences": seqs, "sizes": sizes,
            "params": _params_for(seqs, sites, allp),
            "names": names, "asserts_total": asserts, "asserts_sealed": sealed_asserts,
            "raises_total": raises, "raises_sealed": len(sites) - len([k for k in sites if not sites[k].startswith("__raised(")]),
            "asserts_open_with_literals": n_open, "parametrize_columns_moved_to_root": n_dropped,
            "tests_without_sealed_check": sorted(t for t, q in seqs.items() if not q)}
    out_dir = task / "tests" / "feature_sealed"
    out_dir.mkdir(exist_ok=True)
    (out_dir / feat.name).write_text(sealed_src, encoding="utf-8", newline="\n")
    (task / "tests" / "sealed.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{task.name}: {sealed_asserts}/{asserts} asserts sealed ({len(sites)} sites), "
          f"{meta['raises_sealed']}/{raises} pytest.raises sealed, {n_open} literal expectations left open, "
          f"{n_dropped} parametrize columns moved to the root, {len(meta['tests_without_sealed_check'])}/{len(f2p)} tests have no sealed check")
    return meta


def build_p2p(out: Path, p2p: list[str], cfg=None) -> dict:
    """Seal the repository's own regression tests (PASS_TO_PASS) the same way.

    Without this, a regression test's outcome is whatever the test process reports, and code under test can
    rewrite failing regression outcomes to "passed" (review/REDTEAM_R9.md, P5b). Sealed, a regression test
    passes only if its observed values satisfy the root-held checks. Their expected values are public (upstream
    tests), so this raises the cost of forging rather than hiding the answer: a forger must rebuild the
    sealing and produce, per check, a value that satisfies it. Built on the verifier's platform (Linux, CI).
    """
    from .repo import outcomes, outcomes_obs
    if cfg is not None:
        _use(cfg)
    wt = _worktree("p2p-base", "")
    files = sorted({t.split("::", 1)[0] for t in p2p})
    plain = {rel: (wt / rel).read_text(encoding="utf-8") for rel in files}
    ok = outcomes(wt, _cfg(), files)
    allp = _collect_params(wt, files)
    all_p2p = list(p2p)
    p2p = [t for t in p2p if ok.get(t) == "passed"]  # on this platform
    skip: dict[str, set[int]] = {rel: set() for rel in files}
    give_up: set[str] = set()
    for rnd in range(8):
        sites: dict[int, str] = {}
        lines: dict[int, list[int]] = {}
        site_file: dict[int, str] = {}
        for i, rel in enumerate(files):
            if rel in give_up:
                (wt / rel).write_text(plain[rel], encoding="utf-8", newline="\n")
                continue
            ln: dict[int, list[int]] = {}
            src, st, _ = seal_source(plain[rel], start_site=100_000 + 10_000 * i, skip=skip[rel], lines=ln)
            (wt / rel).write_text(src, encoding="utf-8", newline="\n")
            sites.update(st)
            lines.update(ln)
            site_file.update({k: rel for k in st})
        outs, obs = outcomes_obs(wt, _cfg(), files)
        bad = 0
        for nid in p2p:
            for site, vals in obs.get(nid, []):
                if site not in sites or any(isinstance(v, dict) and "__err" in v for v in vals) \
                        or not evaluate(sites[site], vals, allp.get(nid)):
                    rel = site_file.get(site)
                    if rel:
                        skip[rel] |= set(lines.get(site, []))
                    if rnd and bad < 5:
                        print(f"    still bad: {nid} site {site} {sites.get(site)!r} lines {lines.get(site)} "
                              f"values {str(vals)[:160]}", flush=True)
                    bad += 1
        failing = [t for t in p2p if outs.get(t) != "passed"]
        print(f"  round {rnd}: {len(sites)} sites, {bad} bad observations, {len(failing)} regression tests "
              f"not passing", flush=True)
        if not bad and not failing:
            break
        if not bad:
            give_up |= {t.split("::", 1)[0] for t in failing}  # a file that fails for another reason ships plain
    seqs = {nid: [s for s, _ in obs.get(nid, [])] for nid in p2p
            if outs.get(nid) == "passed" and nid.split("::", 1)[0] not in give_up}
    # a file any of whose regression tests has no reference sequence ships unsealed: its sealed copy would turn
    # that test's checks into observations nobody judges (review/REDTEAM_R10.md, P5a)
    give_up |= {t.split("::", 1)[0] for t in all_p2p if t not in seqs}
    seqs = {nid: q for nid, q in seqs.items() if nid.split("::", 1)[0] not in give_up}
    empty = sorted(nid for nid, q in seqs.items() if not q)
    if empty:  # a passing test with end marks always records at least its marker
        raise RuntimeError(f"{len(empty)} sealed regression tests have an empty sequence, e.g. {empty[:3]}")
    sealed_files = {rel: (wt / rel).read_text(encoding="utf-8") for rel in files if rel not in give_up}
    sites = {k: v for k, v in sites.items() if site_file.get(k) in sealed_files}
    still = [t for t in p2p if outs.get(t) != "passed"]
    sizes = {nid: _sizes(obs.get(nid, []), sites) for nid in seqs}
    meta = {"sites": {str(k): v for k, v in sites.items()}, "sequences": seqs, "sizes": sizes,
            "params": _params_for(seqs, sites, allp),
            "files_sealed": sorted(sealed_files), "files_unsealed": sorted(give_up),
            "tests_not_passing_at_build": still,
            "tests_with_sealed_check": sum(1 for q in seqs.values() if q)}
    out.mkdir(parents=True, exist_ok=True)
    for rel, text in sealed_files.items():
        dst = out / "files" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text, encoding="utf-8", newline="\n")
    (out / "sealed_p2p.json").write_text(json.dumps(meta, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"regression tests: {len(sealed_files)}/{len(files)} files sealed, {len(sites)} sites, "
          f"{meta['tests_with_sealed_check']}/{len(p2p)} tests with a sealed check, {len(still)} not passing")
    return meta


def check(task: Path, patches: list[tuple[str, str]]) -> list[dict]:
    """Plain pytest vs sealed+judge, per hidden test, for each (name, patch). Must be identical."""
    from .repo import repo_for_task
    _use(repo_for_task(task))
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
        names = meta.get("names", {})
        b = judge(unmask(o, names), unmask(obs, names), meta)
        diff = [t for t in f2p if (a.get(t) == "passed") != (b.get(t) == "passed")]
        rows.append({"patch": name, "plain_passed": sum(a.get(t) == "passed" for t in f2p),
                     "sealed_passed": sum(b.get(t) == "passed" for t in f2p), "mismatches": diff})
        print(f"  {task.name} {name}: plain {rows[-1]['plain_passed']} sealed {rows[-1]['sealed_passed']}"
              f"{'  MISMATCH ' + str(diff[:4]) if diff else ''}", flush=True)
    return rows


def _patches(task: Path) -> list[tuple[str, str]]:
    root = Path(__file__).resolve().parent.parent
    from .repo import reference_patch, start_patch
    out = [("reference", reference_patch(task)), ("base", start_patch(task))]
    for p in sorted((root / "evidence").glob(f"**/{task.name}/solver.patch")):
        t = p.read_text(encoding="utf-8")
        if t.strip():
            out.append((str(p.parent.parent.relative_to(root / "evidence")), t))
    return out


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parent.parent
    cmd, names = argv[0], argv[1:]
    # a bare slug or a tasks/<slug> path
    tasks = [root / "tasks" / Path(n).name for n in names] or sorted(p for p in (root / "tasks").iterdir()
                                                           if (p / "task.toml").exists())
    report = {}
    if cmd == "build-p2p":  # python -m taskmint.seal build-p2p <out_dir> [repo]
        from .repo import REPOS, repo_for_task
        cfg = REPOS[names[1] if len(names) > 1 else "click"]
        task = next(t for t in sorted((root / "tasks").iterdir())
                    if (t / "task.toml").exists() and repo_for_task(t).name == cfg.name)
        p2p = json.loads((task / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
        build_p2p(Path(names[0]), p2p, cfg)
        return 0
    for t in tasks:
        if cmd == "build":
            build(t)
        elif cmd == "check":
            report[t.name] = check(t, _patches(t))
    if cmd == "check":
        ev = root / "evidence" / "sealed_equivalence.json"
        if names and ev.exists():  # a subset was checked: merge into the full report instead of replacing it
            report = {**json.loads(ev.read_text(encoding="utf-8")), **report}
        ev.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8", newline="\n")
        bad = sum(len(r["mismatches"]) for rows in report.values() for r in rows)
        print(f"== {sum(len(v) for v in report.values())} (task, patch) pairs, {bad} per-test mismatches")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
