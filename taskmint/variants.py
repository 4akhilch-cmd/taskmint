"""Task variants: new, fully verified tasks derived from shipped ones with no LLM calls.

  python -m taskmint variants buggy-draft  <task>          [--out tasks] [--bugs N]
  python -m taskmint variants compound     <taskA> <taskB> [--out tasks]
  python -m taskmint variants minimal-spec <task>          [--out tasks]

buggy-draft   "Finish a colleague's broken WIP". The image starts from the reference implementation with one
              killed mutant left in it (mutate.py), as uncommitted changes. 10-80% of the hidden feature tests
              fail at the start; solution.patch goes from that state to the reference. A debugging task, not
              a greenfield one: the agent must read existing code and find the defect.
compound      Two features of the same repository in one task (SWE-smith `combine` style). Their reference
              patches must apply together; the merged hidden tests pass with neither patch alone and with both.
              Requirements are renumbered (Part 1 R1..Rn, Part 2 Rn+1..).
minimal-spec  The same task without its Examples section: requirements and public interface only.

Every variant is a full Harbor task directory (canaries, sealed tests and sealed regression tests are rebuilt or
reused) and records how it was made in task.toml `[metadata]` (variant_kind, parent_tasks) and in
evidence/variants.json. `seal check` must then report 0 mismatches between sealed and plain grading.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
from pathlib import Path

from .repo import (apply_patch, ensure_base, git, make_worktree, outcomes, reference_patch, repo_for_task,
                   reset_clean)

ROOT = Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence" / "variants.json"
REBUILT = ("tests/feature_sealed", "tests/sealed.json", "tests/canary.json")

WIP_HEADER = """\
> **Starting point: unfinished work.** The working tree already contains a colleague's implementation of the
> feature below, as uncommitted changes (`git diff` shows them). It is close but does not meet the specification:
> at least one requirement fails. Find what is wrong or missing and finish it so that every requirement holds.
> Keep the public interface described below.

"""

DOCKER_WIP = """
# Work-in-progress starting state (variant_kind = "buggy_draft"): a colleague's unfinished implementation of the
# feature, left as uncommitted changes on top of the base commit (git diff shows it; history keeps one commit).
COPY start.patch /tmp/start.patch
RUN git apply --whitespace=nowarn /tmp/start.patch && rm /tmp/start.patch
"""


# ---------------------------------------------------------------- helpers

def _f2p(task: Path) -> list[str]:
    return json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))


def _feature(task: Path) -> Path:
    return next((task / "tests" / "feature").glob("test_*.py"))


def _w(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def _toml_set(text: str, key: str, value) -> str:
    """Set `key = value` in task.toml's [metadata] table (replace or append at the end of the table)."""
    line = f"{key} = {json.dumps(value, ensure_ascii=False)}"
    pat = re.compile(rf"^{re.escape(key)} = .*$", re.M)
    if pat.search(text):
        return pat.sub(lambda _: line, text, count=1)
    start = text.index("[metadata]")
    nxt = text.find("\n[", start + 1)
    end = len(text) if nxt < 0 else nxt
    body = text[:end].rstrip("\n")
    return body + "\n" + line + "\n" + text[end:]


def _copy(parent: Path, name: str, out: Path) -> Path:
    d = out / name
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(parent, d, ignore=shutil.ignore_patterns("__pycache__"))
    for rel in REBUILT:
        p = d / rel
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    return d


def _retag(d: Path, kind: str, parents: list[str], description: str | None = None, **extra) -> None:
    toml = (d / "task.toml").read_text(encoding="utf-8")
    toml = re.sub(r'^name = "taskmint/.*"$', f'name = "taskmint/{d.name}"', toml, count=1, flags=re.M)
    if description:
        toml = re.sub(r"^description = .*$", lambda _: f"description = {json.dumps(description)}", toml,
                      count=1, flags=re.M)
    toml = _toml_set(toml, "variant_kind", kind)
    toml = _toml_set(toml, "parent_tasks", parents)
    for k, v in extra.items():
        toml = _toml_set(toml, k, v)
    _w(d / "task.toml", toml)


def _count(o: dict, ids: list[str]) -> int:
    return sum(o.get(t) == "passed" for t in ids)


def _finish(d: Path) -> dict:
    """Rebuild canaries and seals for a new variant; check sealed vs plain grading on reference and start."""
    from . import seal
    from .canary import build as build_canaries
    build_canaries(d)
    meta = seal.build(d)
    rows = seal.check(d, seal._patches(d))
    return {"sealed_asserts": f"{meta['asserts_sealed']}/{meta['asserts_total']}",
            "tests_without_sealed_check": len(meta["tests_without_sealed_check"]),
            "seal_check_mismatches": sum(len(r["mismatches"]) for r in rows),
            "seal_check": {r["patch"]: [r["plain_passed"], r["sealed_passed"]] for r in rows}}


def _record(name: str, rec: dict) -> None:
    data = json.loads(EVIDENCE.read_text(encoding="utf-8")) if EVIDENCE.exists() else {}
    data[name] = rec
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def _added_by_file(patch: str) -> dict[str, int]:
    per, cur = {}, None
    for ln in patch.splitlines():
        if ln.startswith("+++ "):
            cur = ln[6:] if ln.startswith("+++ b/") else None
        elif cur and ln.startswith("+") and ln[1:].strip() and not ln[1:].strip().startswith("#"):
            per[cur] = per.get(cur, 0) + 1
    return per


def hard_gate(patch: str) -> bool:
    """stages.complexity_gate's hard thresholds: >=150 added code lines, or >=2 substantive files and >=80."""
    per = _added_by_file(patch)
    subst = [f for f, n in per.items() if n >= 15 and not f.endswith("__init__.py")]
    return sum(per.values()) >= 150 or (len(subst) >= 2 and sum(per.values()) >= 80)


def _wt(cfg, tag: str) -> Path:
    base = ensure_base(cfg, ROOT / "work")
    return make_worktree(base, ROOT / "work" / f"wt-variant-{tag}", cfg.base_commit)


# ---------------------------------------------------------------- buggy draft

def minimal_mutant(orig: str, mutated: str) -> str | None:
    """The mutant as a small edit of the original file: mutate.py emits `ast.unparse` of the whole module, which
    would reformat every line. Splice in only the innermost changed statement (re-indented); None if that cannot be
    done exactly (the result must have the same AST as the mutant)."""
    import difflib
    ou, mu = ast.unparse(ast.parse(orig)).splitlines(), mutated.splitlines()
    blocks = [op for op in difflib.SequenceMatcher(None, ou, mu, autojunk=False).get_opcodes() if op[0] != "equal"]
    if not blocks:
        return None
    i1, i2, j1, j2 = blocks[0][1], blocks[-1][2], blocks[0][3], blocks[-1][4]
    src_lines = orig.splitlines(keepends=True)
    stmts = sorted((n for n in ast.walk(ast.parse(orig)) if isinstance(n, ast.stmt)),
                   key=lambda n: n.end_lineno - n.lineno)
    for st in stmts:
        text = ast.unparse(st).splitlines()
        for k in range(len(ou) - len(text) + 1):
            if not (k <= i1 and i2 <= k + len(text) and ou[k].strip() == text[0].strip()):
                continue
            if [x.strip() for x in ou[k:k + len(text)]] != [x.strip() for x in text]:
                continue
            new = mu[k:k + len(text) + (j2 - j1) - (i2 - i1)]
            cut = len(ou[k]) - len(ou[k].lstrip())
            pad = " " * st.col_offset
            body = "".join(pad + ln[cut:] + "\n" if ln.strip() else "\n" for ln in new)
            out = "".join(src_lines[:st.lineno - 1]) + body + "".join(src_lines[st.end_lineno:])
            try:
                if ast.dump(ast.parse(out)) == ast.dump(ast.parse(mutated)):
                    return out
            except SyntaxError:
                pass
    return None


# A WIP must start below the partial-credit floor (grader.PARTIAL_CREDIT_FLOOR = 0.5): otherwise undoing the broken
# line, or any edit that only repairs regressions, already scores (review/REDTEAM_R11.md, V1). Mutants that only
# delete a statement or return None are skipped: the bug should be a wrong decision, not a missing line.
WIP_SKIP_OPS = {"return_none", "drop_stmt"}


def buggy_draft(parent: Path, out: Path, lo: float = 0.55, hi: float = 0.95, max_mutants: int = 60) -> Path:
    from .mutate import added_lines_from_patch, enumerate_mutants
    cfg = repo_for_task(parent)
    gold = reference_patch(parent)
    f2p = _f2p(parent)
    feat = _feature(parent)
    rel = f"tests/{feat.name}"
    wt = _wt(cfg, cfg.name)
    apply_patch(wt, gold)
    git(["add", "-A"], wt)
    git(["-c", "user.email=v@x", "-c", "user.name=v", "commit", "-qm", "reference"], wt)
    _w(wt / rel, feat.read_text(encoding="utf-8"))
    p2p_list = json.loads((parent / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
    p2p_files = sorted({t.split("::", 1)[0] for t in p2p_list})
    ref_out = outcomes(wt, cfg, p2p_files)
    p2p_ref = [t for t in p2p_list if ref_out.get(t) == "passed"]  # on this platform, with the reference
    chosen = None
    tried = 0
    for f_rel, lines in sorted(added_lines_from_patch(gold).items()):
        p = wt / f_rel
        if not (f_rel.endswith(".py") and p.exists()):
            continue
        orig = p.read_text(encoding="utf-8")
        for m in enumerate_mutants(f_rel, orig, lines):
            if tried >= max_mutants:
                break
            small = minimal_mutant(orig, m.source)
            if small is None:
                continue
            tried += 1
            _w(p, small)
            o = outcomes(wt, cfg, [rel])
            _w(p, orig)
            failing = len(f2p) - _count(o, f2p)
            if m.operator in WIP_SKIP_OPS or not lo <= failing / len(f2p) <= hi:
                continue
            _w(p, small)
            p2p_now = outcomes(wt, cfg, p2p_files)
            _w(p, orig)
            broken = sorted(t for t in p2p_ref if p2p_now.get(t) != "passed")
            if broken:  # the draft must not break the library elsewhere: then a revert would look like progress
                continue
            chosen = (m, failing, small)
            break
        if chosen:
            break
    if not chosen:
        raise RuntimeError(f"{parent.name}: no mutant among {tried} fails {lo:.0%}-{hi:.0%} of the feature tests")
    m, failing, small = chosen
    _w(wt / m.file, small)
    to_gold = git(["diff", "--no-color", "-R", "--src-prefix=a/", "--dst-prefix=b/", "HEAD", "--", cfg.src_dir], wt)
    start = git(["diff", "--no-color", cfg.base_commit, "--", cfg.src_dir], wt)
    git(["checkout", "-q", "--detach", cfg.base_commit], wt, check=False)
    reset_clean(wt)

    d = _copy(parent, f"{parent.name}-wip-fix", out)
    _w(d / "environment" / "start.patch", start)
    df = (d / "environment" / "Dockerfile").read_text(encoding="utf-8")
    anchor = "&& git config --global --add safe.directory /app\n"
    assert anchor in df, "unexpected Dockerfile layout"
    _w(d / "environment" / "Dockerfile", df.replace(anchor, anchor + DOCKER_WIP, 1))
    _w(d / "solution" / "solution.patch", to_gold)
    _w(d / "solution" / "from_base.patch", gold)
    instr = (parent / "instruction.md").read_text(encoding="utf-8")
    title, rest = instr.split("\n", 1)
    _w(d / "instruction.md", f"{title}: finish the work in progress\n\n{WIP_HEADER}{rest.lstrip()}")
    _retag(d, "buggy_draft", [parent.name], description=f"{title.lstrip('# ').strip()} (finish a broken WIP)",
           start_feature_tests_failing=failing, task_type="debugging")
    rec = {"mode": "buggy-draft", "parents": [parent.name], "mutant": f"{m.file}:{m.line} {m.operator}",
           "mutant_description": m.description, "mutants_tried": tried, "feature_tests": len(f2p),
           "failing_at_start": failing, "start_pass_rate": round(1 - failing / len(f2p), 3)}
    rec.update(_finish(d))
    rec["start_state_check"] = rec["seal_check"].get("base")
    _record(d.name, rec)
    return d


# ---------------------------------------------------------------- multi-bug draft (difficulty knob)
MULTI_WIP_HEADER = """\
> **Starting point: unfinished work.** The working tree already contains a colleague's implementation of the
> feature below, as uncommitted changes (`git diff` shows them). It does not meet the specification: it has
> {n} independent defects, in different parts of the implementation, and each one breaks at least one requirement.
> Find and fix all of them so that every requirement holds. Keep the public interface described below.

"""


def _line_edits(orig: str, small: str) -> list[tuple[int, int, list[str]]]:
    """Line-level edits (i1, i2, new lines) that turn orig into small, in orig's coordinates."""
    import difflib
    a, b = orig.splitlines(keepends=True), small.splitlines(keepends=True)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return [(i1, i2, b[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]


def _apply_edits(orig: str, edits: list) -> str:
    lines = orig.splitlines(keepends=True)
    for i1, i2, new in sorted(edits, key=lambda e: e[0], reverse=True):
        lines[i1:i2] = new
    return "".join(lines)


def multi_bug_draft(parent: Path, out: Path, bugs: int = 3, hi: float = 0.95, min_gap: int = 12,
                    max_mutants: int = 200) -> Path:
    """A harder buggy draft: `bugs` independent mutants, at least `min_gap` lines apart, each adding at least one
    failing feature test on top of the others, none breaking the regression suite. Fixing any one defect alone
    still leaves failing tests (recorded per defect), so the agent has to find all of them."""
    from .mutate import added_lines_from_patch, enumerate_mutants
    cfg = repo_for_task(parent)
    gold = reference_patch(parent)
    f2p = _f2p(parent)
    feat = _feature(parent)
    rel = f"tests/{feat.name}"
    wt = _wt(cfg, cfg.name)
    apply_patch(wt, gold)
    git(["add", "-A"], wt)
    git(["-c", "user.email=v@x", "-c", "user.name=v", "commit", "-qm", "reference"], wt)
    _w(wt / rel, feat.read_text(encoding="utf-8"))
    p2p_list = json.loads((parent / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
    p2p_files = sorted({t.split("::", 1)[0] for t in p2p_list})
    ref_out = outcomes(wt, cfg, p2p_files)
    p2p_ref = [t for t in p2p_list if ref_out.get(t) == "passed"]
    origs: dict[str, str] = {}
    chosen: list[dict] = []

    def state(f_rel: str, extra=(), skip=None) -> str:
        es = [e for c in chosen if c["file"] == f_rel and c is not skip for e in c["_edits"]]
        return _apply_edits(origs[f_rel], [*es, *extra])

    per_file = []
    for f_rel, lines in sorted(added_lines_from_patch(gold).items()):
        if f_rel.endswith(".py") and (wt / f_rel).exists():
            origs[f_rel] = (wt / f_rel).read_text(encoding="utf-8")
            ms = [m for m in enumerate_mutants(f_rel, origs[f_rel], lines) if m.operator not in WIP_SKIP_OPS]
            per_file.append((f_rel, ms))
    # round-robin across files, striding inside each file, so defects spread over the implementation
    order, longest = [], max((len(ms) for _, ms in per_file), default=0)
    for i in range(longest):
        for f_rel, ms in per_file:
            if i < len(ms):
                order.append((f_rel, ms[(i * 7) % len(ms)]))
    failing_now: set[str] = set()
    tried, seen = 0, set()
    for f_rel, m in order:
        if len(chosen) >= bugs or tried >= max_mutants:
            break
        if (f_rel, m.line, m.operator) in seen:
            continue
        seen.add((f_rel, m.line, m.operator))
        if any(c["file"] == f_rel and abs(c["line"] - m.line) < min_gap for c in chosen):
            continue
        small = minimal_mutant(origs[f_rel], m.source)
        if small is None:
            continue
        new = _line_edits(origs[f_rel], small)
        tried += 1
        _w(wt / f_rel, state(f_rel, new))
        o = outcomes(wt, cfg, [rel])
        fail = {t for t in f2p if o.get(t) != "passed"}
        ok = bool(fail - failing_now) and len(fail) / len(f2p) <= hi
        if ok:
            p2p_now = outcomes(wt, cfg, p2p_files)
            ok = all(p2p_now.get(t) == "passed" for t in p2p_ref)
        if not ok:
            _w(wt / f_rel, state(f_rel))
            continue
        chosen.append({"file": f_rel, "line": m.line, "operator": m.operator, "description": m.description,
                       "new_failing": len(fail - failing_now), "_edits": new})
        failing_now = fail
    if len(chosen) < bugs:
        raise RuntimeError(f"{parent.name}: only {len(chosen)} independent mutants among {tried}")
    for c in chosen:  # fix this defect alone: how many feature tests still fail?
        _w(wt / c["file"], state(c["file"], skip=c))
        o = outcomes(wt, cfg, [rel])
        c["failing_with_only_this_fixed"] = sum(1 for t in f2p if o.get(t) != "passed")
        _w(wt / c["file"], state(c["file"]))
    for c in chosen:
        del c["_edits"]
    failing = len(failing_now)
    to_gold = git(["diff", "--no-color", "-R", "--src-prefix=a/", "--dst-prefix=b/", "HEAD", "--", cfg.src_dir], wt)
    start = git(["diff", "--no-color", cfg.base_commit, "--", cfg.src_dir], wt)
    git(["checkout", "-q", "--detach", cfg.base_commit], wt, check=False)
    reset_clean(wt)

    d = _copy(parent, f"{parent.name}-wip-fix-{bugs}bugs", out)
    _w(d / "environment" / "start.patch", start)
    df = (d / "environment" / "Dockerfile").read_text(encoding="utf-8")
    anchor = "&& git config --global --add safe.directory /app\n"
    assert anchor in df, "unexpected Dockerfile layout"
    _w(d / "environment" / "Dockerfile", df.replace(anchor, anchor + DOCKER_WIP, 1))
    _w(d / "solution" / "solution.patch", to_gold)
    _w(d / "solution" / "from_base.patch", gold)
    instr = (parent / "instruction.md").read_text(encoding="utf-8")
    title, rest = instr.split("\n", 1)
    _w(d / "instruction.md", f"{title}: fix the work in progress\n\n{MULTI_WIP_HEADER.format(n=bugs)}{rest.lstrip()}")
    _retag(d, "multi_bug_draft", [parent.name], description=f"{title.lstrip('# ').strip()} (fix {bugs} defects in a WIP)",
           start_feature_tests_failing=failing, task_type="debugging")
    rec = {"mode": "multi-bug-draft", "parents": [parent.name], "bugs": chosen, "mutants_tried": tried,
           "feature_tests": len(f2p), "failing_at_start": failing, "start_pass_rate": round(1 - failing / len(f2p), 3)}
    rec.update(_finish(d))
    rec["start_state_check"] = rec["seal_check"].get("base")
    _record(d.name, rec)
    return d


# ---------------------------------------------------------------- compound

def _demote(md: str) -> str:
    return re.sub(r"^(#{2,5}) ", lambda m: "#" + m.group(1) + " ", md, flags=re.M)


def _renumber(md: str, offset: int) -> str:
    return re.sub(r"\bR(\d+)\b", lambda m: f"R{int(m.group(1)) + offset}", md)


def _n_rules(md: str) -> int:
    return max((int(n) for n in re.findall(r"\bR(\d+)\b", md)), default=0)


def _top_names(tree: ast.Module) -> set[str]:
    names = set()
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                names |= {x.id for x in ast.walk(t) if isinstance(x, ast.Name)}
    return names


def merge_tests(a: str, b: str) -> str:
    """One test module from two: imports may repeat, other top-level names may not collide."""
    ta, tb = ast.parse(a), ast.parse(b)
    clash = _top_names(ta) & _top_names(tb)
    if clash:
        raise RuntimeError(f"test modules define the same top-level names: {sorted(clash)[:8]}")
    fut = "from __future__ import annotations\n"
    strip = lambda s: re.sub(r"^from __future__ import [^\n]*\n", "", s, flags=re.M).strip("\n")  # noqa: E731
    head = fut if fut in a or fut in b else ""
    return f"{head}{strip(a)}\n\n\n# ---- Part 2 ----\n\n{strip(b)}\n"


def f2p_groups(f2p: list[str], ta: Path, tb: Path) -> dict[str, list[str]]:
    """Which merged tests belong to which parent (by test function name): the grader makes each part clear the
    partial-credit floor on its own (review/REDTEAM_R11.md, V2)."""
    fn = lambda i: i.split("::", 1)[1]
    out = {}
    for t in (ta, tb):
        names = {fn(i) for i in _f2p(t)}
        out[t.name] = [i for i in f2p if fn(i) in names]
    if sum(map(len, out.values())) != len(f2p):
        raise RuntimeError("merged tests do not split cleanly between the two parents")
    return out


def compound(ta: Path, tb: Path, out: Path) -> Path:
    cfg = repo_for_task(ta)
    if repo_for_task(tb).name != cfg.name:
        raise RuntimeError("compound tasks must target the same repository")
    pa, pb = reference_patch(ta), reference_patch(tb)
    fa, fb = _feature(ta), _feature(tb)
    sa, sb = (ta.name.split("-", 1)[1], tb.name.split("-", 1)[1])
    name = f"{cfg.name}-combo-{sa}-and-{sb}"
    merged = merge_tests(fa.read_text(encoding="utf-8"), fb.read_text(encoding="utf-8"))
    fname = f"test_feature_combo_{re.sub(r'[^a-z0-9]+', '_', sa)}.py"
    rel = f"tests/{fname}"
    wt = _wt(cfg, cfg.name)

    def run(*patches: str) -> dict:
        reset_clean(wt)
        for p in patches:
            apply_patch(wt, p)
        _w(wt / rel, merged)
        return outcomes(wt, cfg, [rel])

    o_ab = run(pa, pb)  # raises if the two patches do not apply together
    both = git(["diff", "--no-color", "HEAD", "--", cfg.src_dir], wt)
    ids = sorted(k for k in o_ab if not k.startswith("<"))
    ids_a = [i for i in ids if i.split("::", 1)[1].split("[")[0] in _top_names(ast.parse(fa.read_text("utf-8")))]
    f2p = [i for i in ids if o_ab[i] == "passed"]
    if len(f2p) != len(_f2p(ta)) + len(_f2p(tb)) or len(f2p) != len(ids):
        raise RuntimeError(f"oracle passes {len(f2p)}/{len(ids)} merged tests; expected "
                           f"{len(_f2p(ta)) + len(_f2p(tb))}")
    o_base, o_a, o_b = run(), run(pa), run(pb)
    reset_clean(wt)
    checks = {"tests": len(f2p), "base_passed": _count(o_base, f2p), "a_alone_passed": _count(o_a, f2p),
              "b_alone_passed": _count(o_b, f2p), "both_passed": len(f2p),
              "a_tests_pass_with_a_alone": _count(o_a, ids_a) == len(ids_a)}
    if checks["base_passed"] or checks["a_alone_passed"] >= len(f2p) or checks["b_alone_passed"] >= len(f2p):
        raise RuntimeError(f"merged tests do not need both features: {checks}")

    d = _copy(ta, name, out)
    shutil.rmtree(d / "tests" / "feature")
    _w(d / "tests" / "feature" / fname, merged)
    _w(d / "tests" / "fail_to_pass.json", json.dumps(f2p, indent=1) + "\n")
    _w(d / "tests" / "f2p_groups.json", json.dumps(f2p_groups(f2p, ta, tb), indent=1) + "\n")
    _w(d / "solution" / "solution.patch", both)
    ia, ib = ((t / "instruction.md").read_text(encoding="utf-8") for t in (ta, tb))
    ta_title, ra = ia.split("\n", 1)
    tb_title, rb = ib.split("\n", 1)
    na = _n_rules(ra)
    ta_t, tb_t = ta_title.lstrip("# ").strip(), tb_title.lstrip("# ").strip()
    instr = (f"# Two changes in one: {ta_t}; {tb_t}\n\n"
             f"This task ships two independent features of the same library together. Implement both; each part "
             f"has its own requirements (Part 1: R1-R{na}; Part 2: R{na + 1}-R{na + _n_rules(rb)}), and all of "
             f"them are checked.\n\n## Part 1: {ta_t}\n\n{_demote(ra.strip())}\n\n"
             f"## Part 2: {tb_t}\n\n{_demote(_renumber(rb.strip(), na))}\n")
    _w(d / "instruction.md", instr)
    toml_a = (ta / "task.toml").read_text(encoding="utf-8")
    toml_b = (tb / "task.toml").read_text(encoding="utf-8")
    mins = sum(int(re.search(r"^estimated_minutes = (\d+)", t, re.M).group(1)) for t in (toml_a, toml_b))
    axes = [re.search(r'^axis = "(.*)"', t, re.M).group(1) for t in (toml_a, toml_b)]
    _retag(d, "compound", [ta.name, tb.name], description=f"{ta_t} + {tb_t}", estimated_minutes=mins,
           fail_to_pass_count=len(f2p), axis=" + ".join(axes),
           difficulty="hard" if hard_gate(both) else "medium")
    rec = {"mode": "compound", "parents": [ta.name, tb.name], **checks, "oracle": 1.0,
           "files": sorted(_added_by_file(both)), "added_code_lines": sum(_added_by_file(both).values()),
           "passes_hard_gate": hard_gate(both)}
    rec.update(_finish(d))
    _record(d.name, rec)
    return d


# ---------------------------------------------------------------- minimal spec

def strip_examples(md: str) -> str:
    out = re.sub(r"\n## Examples\b.*?(?=\n## |\Z)", "\n", md, flags=re.S)
    return re.sub(r"\n{3,}", "\n\n", out).strip() + "\n"


def minimal_spec(parent: Path, out: Path) -> Path:
    instr = (parent / "instruction.md").read_text(encoding="utf-8")
    slim = strip_examples(instr)
    if slim == instr.strip() + "\n":
        raise RuntimeError(f"{parent.name}: no Examples section")
    d = _copy(parent, f"{parent.name}-minimal-spec", out)
    _w(d / "instruction.md", slim)
    _retag(d, "minimal_spec", [parent.name])
    rec = {"mode": "minimal-spec", "parents": [parent.name], "words": [len(instr.split()), len(slim.split())],
           "code_blocks": [instr.count("```") // 2, slim.count("```") // 2]}
    rec.update(_finish(d))
    _record(d.name, rec)
    return d


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="taskmint variants")
    ap.add_argument("mode", choices=["buggy-draft", "compound", "minimal-spec"])
    ap.add_argument("--bugs", type=int, default=1, help="buggy-draft: plant this many independent defects (difficulty knob)")
    ap.add_argument("tasks", nargs="+")
    ap.add_argument("--out", default=str(ROOT / "tasks"))
    a = ap.parse_args(argv)
    tasks = [Path(t) if Path(t).exists() else ROOT / "tasks" / t for t in a.tasks]
    out = Path(a.out)
    if a.mode == "compound":
        d = compound(tasks[0], tasks[1], out)
    elif a.mode == "buggy-draft":
        d = buggy_draft(tasks[0], out) if a.bugs == 1 else multi_bug_draft(tasks[0], out, a.bugs)
    else:
        d = minimal_spec(tasks[0], out)
    print(json.dumps({d.name: json.loads(EVIDENCE.read_text(encoding="utf-8"))[d.name]}, indent=1))
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1:]))
