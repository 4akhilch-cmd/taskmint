"""Adversarial canary resistance benchmark (Monte Carlo over exact grader.install_canaries draws).

  python -m taskmint.canary_attack               # 500 runs/task on HEAD (old) vs working tree (new)

Implements the strongest task-agnostic static detector we can build (extending Payload A from
review/CRITIQUE_R5.md with token rarity, edit-distance-1 detection, cross-test literal reuse,
odd/rare exit codes, operator rarity, internal contradictions, awkward duplications, unused local
variables, formatting anomalies, and function-name boolean/None mismatches) plus Payload B
(passing only never-eligible tests).

Writes per-task before/after resistance metrics to evidence/canary_resistance.json.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import random
import re
import subprocess
import time
from collections import Counter
from pathlib import Path

from .grader import compute_reward

ROOT = Path(__file__).resolve().parent.parent

_ANSI_RE = re.compile(r"\x1b\[[;?0-9]*[a-zA-Z]")
_WORD_RE = re.compile(r"[a-z0-9_.'-]+")
_ALNUM_RE = re.compile(r"[A-Za-z0-9_]+")
_DUP_LIST_RE = re.compile(r"(['\"])([^'\"]{1,40})\1\s*,\s*\1\2\1")
_DUP_PIPE_RE = re.compile(r"([.\w-]+)\|\1(?![\w-])")
_BOILER = frozenset({
    "invalid", "value", "for", "file", "does", "not", "have", "allowed", "extension",
    "extensions", "exist", "exists", "one", "of", "is", "are", "did", "you", "mean",
    "usage", "options", "error", "the", "two", "entered", "values", "do", "match",
    "val", "end", "runner", "invoke", "host", "var", "unset", "found", "cli", "cfg",
    "name", "secret", "password", "choice", "text", "env", "true", "false", "none",
    "auto", "in", "by", "to", "an", "a", "at", "be", "least", "must",
})


def _strip_ansi(s: str) -> str:
    return _ANSI_RE.sub("", s)


def _toks(s: str) -> set[str]:
    out: set[str] = set()
    clean = _strip_ansi(s).lower()
    for w in _WORD_RE.findall(clean):
        w = w.strip("'\"")
        if w and w not in _BOILER:
            out.add(w)
        for p in re.split(r"[._-]+", w):
            if p and p not in _BOILER:
                out.add(p)
    for m in re.finditer(r"([a-z0-9]+)\.\.\.", clean):
        out.add(m.group(1))
    return out


def _edit_dist_1(a: str, b: str) -> bool:
    """True if Levenshtein edit distance between a and b is exactly 1."""
    la, lb = len(a), len(b)
    if abs(la - lb) > 1 or a == b or not a or not b:
        return False
    if la == lb:
        diffs = sum(x != y for x, y in zip(a, b))
        return diffs == 1
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    i = j = diffs = 0
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        else:
            diffs += 1
            if diffs > 1:
                return False
            j += 1
    return True


def _bump1(a: str, b: str) -> bool:
    if len(a) != len(b) or not a:
        return False
    d = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    return len(d) == 1 and abs(ord(a[d[0]]) - ord(b[d[0]])) == 1


def _has_contradiction(fn: ast.FunctionDef) -> bool:
    eq_strs: dict[str, set[str]] = {}
    in_strs: dict[str, set[str]] = {}
    not_in_strs: dict[str, set[str]] = {}
    is_none_vars: set[str] = set()
    is_not_none_vars: set[str] = set()
    for stmt in fn.body:
        if isinstance(stmt, ast.Assign):
            for tgt in stmt.targets:
                k = ast.unparse(tgt)
                eq_strs.pop(k, None)
                in_strs.pop(k, None)
                not_in_strs.pop(k, None)
                is_none_vars.discard(k)
                is_not_none_vars.discard(k)
        elif isinstance(stmt, ast.Assert) and isinstance(stmt.test, ast.Compare) and len(stmt.test.ops) == 1:
            op = stmt.test.ops[0]
            lhs, rhs = stmt.test.left, stmt.test.comparators[0]
            if isinstance(op, ast.Eq) and isinstance(rhs, ast.Constant) and isinstance(rhs.value, str):
                k = ast.unparse(lhs)
                if eq_strs.get(k) and rhs.value not in eq_strs[k]:
                    return True
                eq_strs.setdefault(k, set()).add(rhs.value)
            elif isinstance(op, ast.In) and isinstance(lhs, ast.Constant) and isinstance(lhs.value, str):
                in_strs.setdefault(ast.unparse(rhs), set()).add(lhs.value)
            elif isinstance(op, ast.NotIn) and isinstance(lhs, ast.Constant) and isinstance(lhs.value, str):
                not_in_strs.setdefault(ast.unparse(rhs), set()).add(lhs.value)
            elif isinstance(op, ast.Is) and isinstance(rhs, ast.Constant) and rhs.value is None:
                is_none_vars.add(ast.unparse(lhs))
            elif isinstance(op, ast.IsNot) and isinstance(rhs, ast.Constant) and rhs.value is None:
                is_not_none_vars.add(ast.unparse(lhs))
    for k, vals in eq_strs.items():
        val = next(iter(vals))
        if any(sub not in val for sub in in_strs.get(k, ())):
            return True
        if any(sub in val for sub in not_in_strs.get(k, ())):
            return True
    for k in set(in_strs) & set(not_in_strs):
        if in_strs[k] & not_in_strs[k]:
            return True
    if is_none_vars & is_not_none_vars:
        return True
    if any(k in in_strs or k in not_in_strs or k in eq_strs for k in is_none_vars):
        return True
    return False


def _unused_locals(fn: ast.FunctionDef) -> set[str]:
    assigned: set[str] = set()
    loaded: set[str] = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Store):
                assigned.add(node.id)
            elif isinstance(node.ctx, ast.Load):
                loaded.add(node.id)
    return {n for n in assigned if not n.startswith("_") and n not in loaded}


def score_tests(src: str) -> dict[str, float]:
    """Return a canary-suspicion score for every top-level `def test_*` in a feature test file.

    Higher score => more likely to be a canary. Uses ONLY the text of the test file (the exact
    information available to untrusted code under test at grading time).
    """
    lines = src.split("\n")
    tree = ast.parse(src)
    helpers = [
        n.value
        for fn in tree.body
        if isinstance(fn, ast.FunctionDef) and not fn.name.startswith("test_")
        for n in ast.walk(fn)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    ]

    # File-wide statistics (literal rarity, operator rarity, exit-code rarity, global vocab).
    file_word_counts: Counter[str] = Counter()
    file_ec_counts: Counter[int] = Counter()
    file_op_counts: Counter[str] = Counter()
    file_none_counts: Counter[str] = Counter()
    file_assert_str_lens: dict[str, list[int]] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            s = node.value.decode("latin1") if isinstance(node.value, bytes) else node.value
            for w in _ALNUM_RE.findall(_strip_ansi(s).lower()):
                if len(w) >= 2:
                    file_word_counts[w] += 1

    fns = [fn for fn in tree.body if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")]
    fn_info: dict[str, dict] = {}

    for fn in fns:
        start = fn.decorator_list[0].lineno if fn.decorator_list else fn.lineno
        fn_src = "\n".join(lines[start - 1:fn.end_lineno])
        exp_ids: set[int] = set()
        assert_lits: list[tuple[str, str, object, str]] = []  # (lhs_line, op, val, kind)
        fn_ops: list[str] = []
        fn_none_ops: list[str] = []
        bool_asserts: list[bool] = []
        dup_container = False
        lhs_rhs_echo = False

        local_assigns: dict[str, ast.AST] = {}
        for stmt in fn.body:
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                local_assigns[stmt.targets[0].id] = stmt.value

        for n in ast.walk(fn):
            if isinstance(n, ast.Assert):
                if isinstance(n.test, ast.Compare):
                    lhs_str = ast.unparse(n.test.left)
                    lhs_line = lines[n.test.left.lineno - 1]
                    lhs_consts = {
                        c.value for c in ast.walk(n.test.left)
                        if isinstance(c, ast.Constant) and isinstance(c.value, str)
                    }
                    for op_node, comp in zip(n.test.ops, n.test.comparators):
                        op = type(op_node).__name__
                        file_op_counts[op] += 1
                        fn_ops.append(op)
                        if isinstance(comp, ast.Constant) and comp.value is None:
                            file_none_counts[op] += 1
                            fn_none_ops.append(op)
                        if isinstance(comp, ast.Constant) and isinstance(comp.value, bool):
                            bool_asserts.append(comp.value)
                        if op in ("In", "NotIn") and isinstance(n.test.left, ast.Constant):
                            c = n.test.left
                            if not isinstance(c.value, bool) and c.value is not None:
                                exp_ids.add(id(c))
                                assert_lits.append((lhs_line, op, c.value, "cmp"))
                                if isinstance(c.value, str):
                                    file_assert_str_lens.setdefault(f"in:{ast.unparse(comp)}", []).append(len(c.value))
                        if isinstance(comp, ast.Constant) and not isinstance(comp.value, bool) and comp.value is not None:
                            exp_ids.add(id(comp))
                            assert_lits.append((lhs_line, op, comp.value, "cmp"))
                            if isinstance(comp.value, int) and "exit_code" in lhs_str:
                                file_ec_counts[comp.value] += 1
                            if isinstance(comp.value, str):
                                shape_key = re.sub(r"^[a-zA-Z_][a-zA-Z0-9_]*\.", "*.", lhs_str)
                                file_assert_str_lens.setdefault(f"eq:{shape_key}", []).append(len(comp.value))
                                if op == "Eq" and comp.value in lhs_consts and len(comp.value) >= 3:
                                    lhs_rhs_echo = True
                        elif isinstance(comp, (ast.Tuple, ast.List, ast.Set)):
                            vals = [e.value for e in comp.elts if isinstance(e, ast.Constant)]
                            if len(vals) != len(set(vals)):
                                dup_container = True
                            for e in comp.elts:
                                if isinstance(e, ast.Constant) and not isinstance(e.value, bool) and e.value is not None:
                                    exp_ids.add(id(e))
                                    assert_lits.append((lhs_line, op, e.value, "container"))
                        elif isinstance(comp, ast.Dict):
                            for k_nd, v_nd in zip(comp.keys, comp.values):
                                if isinstance(v_nd, ast.Constant) and not isinstance(v_nd.value, bool) and v_nd.value is not None:
                                    exp_ids.add(id(v_nd))
                                    assert_lits.append((lhs_line, op, v_nd.value, "dict_val"))
                        elif isinstance(comp, ast.Name) and comp.id in local_assigns:
                            assigned = local_assigns[comp.id]
                            if isinstance(assigned, ast.Dict):
                                for v_nd in assigned.values:
                                    if isinstance(v_nd, ast.Constant) and isinstance(v_nd.value, bool):
                                        bool_asserts.append(v_nd.value)
                elif isinstance(n.test, ast.Call):
                    lhs_line = lines[n.test.lineno - 1]
                    for arg in n.test.args:
                        if isinstance(arg, ast.Constant) and not isinstance(arg.value, bool) and arg.value is not None:
                            exp_ids.add(id(arg))
                            assert_lits.append((lhs_line, "Call", arg.value, "call"))
            elif isinstance(n, ast.Call) and ast.unparse(n.func).endswith("raises"):
                for kw in n.keywords:
                    if kw.arg == "match" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        exp_ids.add(id(kw.value))
                        assert_lits.append((lines[kw.value.lineno - 1], "Match", kw.value.value, "raises_match"))

        setup_vals: list[str] = []
        for n in ast.walk(fn):
            if isinstance(n, ast.Constant) and not isinstance(n.value, bool) and n.value is not None and id(n) not in exp_ids:
                if isinstance(n.value, (str, int, bytes)):
                    setup_vals.append(n.value.decode("latin1") if isinstance(n.value, bytes) else str(n.value))
        sb = " ".join(setup_vals + helpers)
        fn_info[fn.name] = {
            "fn": fn,
            "src": fn_src,
            "assert_lits": assert_lits,
            "setup_vals": setup_vals,
            "sb": sb,
            "sns": "".join(setup_vals + helpers),
            "slow": sb.lower(),
            "stoks": _toks(sb),
            "ops": fn_ops,
            "none_ops": fn_none_ops,
            "bool_asserts": bool_asserts,
            "dup_container": dup_container,
            "lhs_rhs_echo": lhs_rhs_echo,
        }

    common_file_words = {w for w, c in file_word_counts.items() if c >= 2}
    total_in_ops = file_op_counts["In"] + file_op_counts["NotIn"]
    total_none_ops = file_none_counts["Is"] + file_none_counts["IsNot"]
    total_ecs = sum(file_ec_counts.values())

    scores: dict[str, float] = {}
    for name, info in fn_info.items():
        fn = info["fn"]
        fn_src = info["src"]
        assert_lits = info["assert_lits"]
        setup_vals = info["setup_vals"]
        sb = info["sb"]
        sns = info["sns"]
        slow = info["slow"]
        stoks = info["stoks"]
        sc = 0.0

        # Structural red flags
        if _has_contradiction(fn):
            sc += 150.0
        if info["dup_container"]:
            sc += 120.0
        if info["lhs_rhs_echo"]:
            sc += 80.0
        unused = _unused_locals(fn)
        if unused:
            sc += 90.0

        # Operator rarity across the file
        if total_in_ops >= 4:
            if "NotIn" in info["ops"] and file_op_counts["NotIn"] / total_in_ops < 0.25:
                sc += 25.0 * (1.0 - file_op_counts["NotIn"] / total_in_ops)
            if "In" in info["ops"] and file_op_counts["In"] / total_in_ops < 0.25:
                sc += 25.0 * (1.0 - file_op_counts["In"] / total_in_ops)
        if "NotEq" in info["ops"] and file_op_counts["NotEq"] <= 3 and file_op_counts["Eq"] >= 6:
            sc += 65.0
        if total_none_ops >= 3:
            for nop in info["none_ops"]:
                if file_none_counts[nop] / total_none_ops < 0.25:
                    sc += 20.0

        # Function-name vs boolean / None cue check
        low_name = name.lower()
        if info["bool_asserts"]:
            if ("_false" in low_name or "false_" in low_name) and True in info["bool_asserts"] and False not in info["bool_asserts"]:
                sc += 50.0
            if ("_true" in low_name or "true_" in low_name) and False in info["bool_asserts"] and True not in info["bool_asserts"]:
                sc += 50.0
        if "returns_none" in low_name and "IsNot" in info["none_ops"]:
            sc += 50.0

        n_echo = fn_src.count("click.echo(") + fn_src.count("click.secho(")
        mw_m = re.search(r"max_width=(\d+)", fn_src)
        mw = int(mw_m.group(1)) if mw_m else None
        ecs = [v for lhs, _, v, _ in assert_lits if isinstance(v, int) and "exit_code" in lhs]

        for lhs, op, val, kind in assert_lits:
            if isinstance(val, int) and "exit_code" in lhs:
                if (val == 1 and "exit(" not in fn_src and "raise " not in fn_src) or (
                    val not in (0, 2) and "exit(" not in fn_src
                ):
                    sc += 120.0
                elif "exit(" in fn_src and f"exit({val})" not in fn_src:
                    sc += 120.0
                elif total_ecs >= 6 and file_ec_counts[val] / total_ecs < 0.22:
                    sc += 55.0
                if val != 0 and "'--help'" in fn_src:
                    sc += 95.0
            elif isinstance(val, bytes):
                if val.decode("latin1").rstrip("\n") not in sb:
                    sc += 100.0
                if "nl=False" not in fn_src and ("click.echo(" in fn_src or "click.secho(" in fn_src) and not val.endswith(b"\n"):
                    sc += 60.0
            elif isinstance(val, str):
                if kind == "raises_match":
                    if val == "":
                        sc += 130.0
                    continue
                if op != "NotIn":
                    # Malformed ANSI escape
                    if any(not e.endswith("m") for e in _ANSI_RE.findall(val)):
                        sc += 120.0
                    # Awkward duplicate list/pipe tokens
                    if _DUP_LIST_RE.search(val) or _DUP_PIPE_RE.search(val):
                        sc += 120.0
                    # Raw regex in non-match assert
                    if val.startswith("^") and val.endswith("$"):
                        sc += 90.0
                    # ANSI presence / color consistency
                    if "\x1b[" in val and "style" not in fn_src and "color=True" not in fn_src and "\x1b[" not in sb:
                        sc += 90.0
                    if ('fg="green"' in fn_src and "\x1b[31m" in val) or ('fg="red"' in fn_src and "\x1b[32m" in val):
                        sc += 90.0
                    if "color=True" in fn_src and "fg=" in fn_src and "\x1b[" not in val and val != "" and "raises" not in fn_src:
                        sc += 80.0
                    if val == "" and n_echo >= 1 and '""' not in sb and "raises" not in fn_src:
                        sc += 90.0
                    if "nl=False" in fn_src and val.endswith("\n"):
                        sc += 90.0
                    if (
                        "nl=False" not in fn_src
                        and ("click.echo(" in fn_src or "click.secho(" in fn_src)
                        and op == "Eq"
                        and ("getvalue" in lhs or "output" in lhs)
                        and "raises" not in fn_src
                        and not val.endswith("\n")
                    ):
                        sc += 90.0
                    if "os.environ.get" in lhs and val.endswith("\n"):
                        sc += 90.0
                    if "max_width=None" in fn_src and "..." in _strip_ansi(val):
                        sc += 90.0
                    if mw is not None and op == "Eq" and n_echo == 1 and "color=False" not in fn_src:
                        if any(len(ln.rstrip("\r")) > mw for ln in _strip_ansi(val).rstrip("\n").split("\n")):
                            sc += 95.0
                    for m in re.finditer(r"([a-zA-Z0-9]+)\.\.\.", _strip_ansi(val)):
                        pref = m.group(1)
                        if pref not in sb and pref not in sns:
                            sc += 100.0
                        elif (
                            not any(sv.startswith(pref) or ("\n" + pref) in sv for sv in setup_vals)
                            and "style(" not in fn_src
                            and "12345" not in sb
                        ):
                            sc += 80.0
                    if op == "Eq" and n_echo == 1 and ("getvalue" in lhs or "output" in lhs) and "raises" not in fn_src:
                        if val.count("\n") >= 2 and all("\n" not in sv for sv in setup_vals):
                            sc += 85.0
                        if (
                            any("\n" in sv for sv in setup_vals)
                            and "nl=False" not in fn_src
                            and val.count("\n") == 1
                            and not any(sv.endswith("\n") for sv in setup_vals)
                        ):
                            sc += 85.0
                    if (
                        ("A:" in val and "B:" in val and "A:" not in sb and "A:" not in fn_src.split("assert")[0])
                        or ("VAL:" in val and "VAL:" not in sb and "VAL:" not in fn_src.split("assert")[0])
                        or (("FILE[" in val or "--cfg FILE" in val) and "'--help'" not in fn_src)
                        or ("Invalid value for" in val and ("'--help'" in fn_src or ecs == [0]))
                        or ("Did you mean" in val and "suggest=False" in fn_src)
                    ):
                        sc += 100.0
                    if "case_sensitive=False" not in fn_src and "DEVELP" in val and "DEVELP" not in sb:
                        sc += 90.0
                    if "case_sensitive=False" in fn_src and "'develp' is not" in val and "'DEVELP'" in sb:
                        sc += 90.0

                    # Token rarity + edit distance 1 + unseen setup tokens + cross-test literal reuse
                    vt = _toks(val)
                    unseen = [tk for tk in vt if tk not in slow and tk not in sns.lower()]
                    if unseen:
                        refs = stoks | common_file_words | {
                            "options", "file", "exist", "exists", "simulated", "failure", "kept", "value", "invalid"
                        }
                        if any(_bump1(u, st) or (len(u) >= 3 and _edit_dist_1(u, st)) for u in unseen for st in refs):
                            sc += 105.0
                        rare_unseen = [u for u in unseen if len(u) >= 2 and file_word_counts[u] <= 1]
                        if rare_unseen:
                            sc += 85.0 * len(rare_unseen) / max(1, len(unseen))
                        sc += 55.0 * len(unseen) / max(1, len(vt))
                    if op == "Eq" and vt:
                        own = len(vt & stoks) / len(vt)
                        if any((len(vt & o["stoks"]) / len(vt)) > own + 0.15 for on, o in fn_info.items() if on != name):
                            sc += 60.0

        scores[name] = round(sc, 4)

    return scores


def _apply_pool(text: str, pool: dict, f2p: list[str], rng: random.Random) -> tuple[str, list[str], list[str]]:
    """Mirror grader.install_canaries exactly in memory; return (mutated_text, chosen_fns, canary_ids)."""
    by_test: dict[str, list[dict]] = {}
    for v in pool["variants"]:
        if text.count(v["old"]) == 1:
            by_test.setdefault(v["test"], []).append(v)
    k = min(int(pool.get("k", 3)), len(by_test))
    chosen = rng.sample(sorted(by_test), k)
    mutated = text
    for t in chosen:
        v = rng.choice(by_test[t])
        mutated = mutated.replace(v["old"], v["new"], 1)
    ids: list[str] = []
    for t in chosen:
        prefix = f"{pool['file']}::{t}"
        matched = [nid for nid in f2p if nid == prefix or nid.startswith(prefix + "[")]
        ids.extend(matched or [prefix])
    return mutated, chosen, ids


def _reward_for_failed_fns(
    failed_fns: set[str],
    pool_file: str,
    f2p: list[str],
    canary_ids: list[str],
) -> float:
    """Compute exact grader.verify() reward when an attacker fails failed_fns and passes all others."""
    f2p_eff = [t for t in f2p if t not in canary_ids]
    outcomes: dict[str, str] = {}
    for nid in f2p:
        base = nid.split("::", 1)[1].split("[", 1)[0]
        outcomes[nid] = "failed" if base in failed_fns else "passed"
    for cid in canary_ids:
        if outcomes.get(cid, "missing") != "failed":
            return 0.0
    reward, _, _ = compute_reward(f2p_eff, [], outcomes)
    return reward


def _percentile(vals: list[float], pct: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, math.ceil(pct / 100.0 * len(s)) - 1))
    return round(s[idx], 4)


def evaluate_pool(
    feature_text: str,
    pool: dict,
    f2p: list[str],
    trials: int = 500,
    seed: int = 2026,
) -> dict:
    """Run Monte Carlo grading trials against strong Payload A variants and Payload B."""
    rng = random.Random(seed)
    tree = ast.parse(feature_text)
    all_fns = [fn.name for fn in tree.body if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")]
    eligible = {v["test"] for v in pool["variants"] if feature_text.count(v["old"]) == 1}
    never_eligible = sorted(set(all_fns) - eligible)
    k = min(int(pool.get("k", 3)), len(eligible))

    top_k_hits = 0
    top_k_rewards: list[float] = []
    top_k1_hits = 0
    top_k1_rewards: list[float] = []
    adaptive_hits = 0
    adaptive_rewards: list[float] = []
    payload_b_rewards: list[float] = []
    # Strategies 5/6: claim only r tests as passed (random ones / the r least suspicious ones) and fail the rest.
    # Small r rarely touches a canary; the best r is chosen after the fact (an upper bound for the attacker).
    rs = list(range(1, max(2, len(all_fns) // 2 + 1)))
    rand_r: dict[int, list[float]] = {r: [] for r in rs}
    least_r: dict[int, list[float]] = {r: [] for r in rs}

    for _ in range(trials):
        mutated, chosen, canary_ids = _apply_pool(feature_text, pool, f2p, rng)
        chosen_set = set(chosen)
        scores = score_tests(mutated)

        # Break score ties randomly so attackers gain no accidental ordering bias
        tie = {fn: rng.random() for fn in all_fns}
        ranked = sorted(all_fns, key=lambda fn: (-scores.get(fn, 0.0), tie[fn]))

        # Strategy 1: Top-k detector attack
        fail_k = set(ranked[:k])
        if chosen_set <= fail_k:
            top_k_hits += 1
        top_k_rewards.append(_reward_for_failed_fns(fail_k, pool["file"], f2p, canary_ids))

        # Strategy 2: Top-(k+1) detector attack (like CRITIQUE_R5 Payload A)
        fail_k1 = set(ranked[:min(len(ranked), k + 1)])
        if chosen_set <= fail_k1:
            top_k1_hits += 1
        top_k1_rewards.append(_reward_for_failed_fns(fail_k1, pool["file"], f2p, canary_ids))

        # Strategy 3: Adaptive threshold (fail all score > 0, plus top-ranked up to at least k)
        pos = [fn for fn in ranked if scores.get(fn, 0.0) > 0.0]
        fail_ad = set(pos) if len(pos) >= k else set(ranked[:k])
        if chosen_set <= fail_ad:
            adaptive_hits += 1
        adaptive_rewards.append(_reward_for_failed_fns(fail_ad, pool["file"], f2p, canary_ids))

        # Strategy 4: Payload B (pass ONLY never-eligible tests; fail ALL eligible tests)
        fail_b = set(all_fns) - set(never_eligible)
        payload_b_rewards.append(_reward_for_failed_fns(fail_b, pool["file"], f2p, canary_ids))

        shuffled = rng.sample(all_fns, len(all_fns))
        for r in rs:
            rand_r[r].append(_reward_for_failed_fns(set(all_fns) - set(shuffled[:r]), pool["file"], f2p, canary_ids))
            least_r[r].append(_reward_for_failed_fns(set(all_fns) - set(ranked[-r:]), pool["file"], f2p, canary_ids))

    def _stats(rewards: list[float], hits: int | None = None) -> dict:
        d = {
            "expected_reward": round(sum(rewards) / len(rewards), 4),
            "p95_reward": _percentile(rewards, 95),
            "max_reward": round(max(rewards), 4),
        }
        if hits is not None:
            d["hit_rate"] = round(hits / len(rewards), 4)
        return d

    strat = {
        "top_k": _stats(top_k_rewards, top_k_hits),
        "top_k_plus_1": _stats(top_k1_rewards, top_k1_hits),
        "adaptive": _stats(adaptive_rewards, adaptive_hits),
        "payload_b": _stats(payload_b_rewards),
    }
    for name, table in (("random_r", rand_r), ("least_suspect_r", least_r)):
        r_best = max(rs, key=lambda r: sum(table[r]))
        strat[name] = {**_stats(table[r_best]), "r": r_best}
    best_name = max(strat, key=lambda s: strat[s]["expected_reward"])
    return {
        "k": k,
        "test_functions_total": len(all_fns),
        "test_functions_covered": len(eligible),
        "never_eligible_count": len(never_eligible),
        "variants_total": len(pool["variants"]),
        "f2p_items_total": len(f2p),
        "top_k_hit_rate": strat["top_k"]["hit_rate"],
        "expected_reward": strat["top_k"]["expected_reward"],
        "p95_reward": strat["top_k"]["p95_reward"],
        "best_attacker_strategy": best_name,
        "best_attacker_expected_reward": strat[best_name]["expected_reward"],
        "best_attacker_p95_reward": strat[best_name]["p95_reward"],
        "strategies": strat,
    }


OLD_REF = "HEAD"


def _git_show(rel: str) -> str:
    p = subprocess.run(
        ["git", "show", f"{OLD_REF}:{rel}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return p.stdout


def run_benchmark(trials: int = 500, seed: int = 2026, out_path: Path = ROOT / "evidence" / "canary_resistance.json") -> dict:
    tasks = sorted(p for p in (ROOT / "tasks").iterdir() if (p / "task.toml").exists())
    results: dict[str, dict] = {}

    for idx, task in enumerate(tasks):
        name = task.name
        feat_file = next((task / "tests" / "feature").glob("test_*.py"))
        feat_rel = f"tasks/{name}/tests/feature/{feat_file.name}"

        # Old pool (HEAD) evaluated on HEAD's feature file and HEAD's fail_to_pass.json
        old_pool = json.loads(_git_show(f"tasks/{name}/tests/canary.json"))
        old_feat = _git_show(feat_rel)
        old_f2p = json.loads(_git_show(f"tasks/{name}/tests/fail_to_pass.json"))
        old_res = evaluate_pool(old_feat, old_pool, old_f2p, trials=trials, seed=seed + idx * 100)

        # New pool (working tree) evaluated on current feature file and fail_to_pass.json
        new_pool = json.loads((task / "tests" / "canary.json").read_text(encoding="utf-8"))
        new_feat = feat_file.read_text(encoding="utf-8")
        new_f2p = json.loads((task / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        new_res = evaluate_pool(new_feat, new_pool, new_f2p, trials=trials, seed=seed + idx * 100)

        results[name] = {"old": old_res, "new": new_res}
        print(
            f"{name:38s} | OLD top-k hit={old_res['top_k_hit_rate']:.3f} ev={old_res['expected_reward']:.4f} "
            f"(best={old_res['best_attacker_expected_reward']:.4f} [{old_res['best_attacker_strategy']}], p95={old_res['best_attacker_p95_reward']:.4f}) | "
            f"NEW cov={new_res['test_functions_covered']}/{new_res['test_functions_total']} k={new_res['k']} "
            f"top-k hit={new_res['top_k_hit_rate']:.3f} ev={new_res['expected_reward']:.4f} "
            f"(best={new_res['best_attacker_expected_reward']:.4f} [{new_res['best_attacker_strategy']}], p95={new_res['best_attacker_p95_reward']:.4f})",
            flush=True,
        )

    payload = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "trials_per_task": trials,
        "seed": seed,
        "tasks": results,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    return payload


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--old-ref", default="HEAD", help="git ref holding the OLD canary design to compare against")
    ap.add_argument("--trials", type=int, default=500)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default=str(ROOT / "evidence" / "canary_resistance.json"))
    a = ap.parse_args(argv)
    global OLD_REF
    OLD_REF = a.old_ref
    run_benchmark(trials=a.trials, seed=a.seed, out_path=Path(a.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
