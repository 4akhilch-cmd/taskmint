"""Canary pool for the verifier: real hidden tests with ONE natural expectation changed.

  python -m taskmint.canary tasks/*        # (re)build and validate tests/canary.json per task

Every top-level hidden feature test (including parametrized tests, call/boolean/None/multiline
assertions, and pytest.raises(match=...) checks) receives candidate variants using ONLY natural
perturbations that keep every token grounded in the test file or task instruction:
  * replacing an expected literal with another literal of the same type already in the file
    (preferring the same function or the same assertion shape) or in instruction.md;
  * replacing a setup-derived atom inside an expected string with another compatible setup atom
    from the same test function (or swapping two of them) at token boundaries;
  * replacing an integer with another integer in the file (or an exit code in {0, 1, 2});
  * flipping True <-> False or `is None` <-> `is not None` only when both forms appear in the file;
  * flipping `in` <-> `not in` only when both forms appear in assertions in the file.

A variant is kept only if, with the reference solution applied, every collected item of the
original test passes and every collected item of the variant FAILS. At grading time tests/grade.py
swaps k = max(3, ceil(0.2 * n_test_functions)) randomly chosen test functions for one of their
variants (same name, same position, no marker), requires all of their node ids to fail, and
excludes them from the feature-test score. See grader.install_canaries.

The pool is validated on the host here and re-validated on Linux by `taskmint validate`
(linux_calibrate), which drops any variant that does not fail there.
"""

from __future__ import annotations

import ast
import hashlib
import io
import json
import math
import random
import re
import sys
import tokenize
from collections import Counter
from pathlib import Path

MIN_K = 3
K = MIN_K
PER_TEST = 3
TIER_MARGIN = 15.0
VALIDATION_FILE = "test_tm_canary_check.py"

_ANSI_RE = re.compile(r"\x1b\[[;?0-9]*[a-zA-Z]")
_WORD_RE = re.compile(r"[A-Za-z0-9_]+")
_DUP_LIST_RE = re.compile(r"(['\"])([^'\"]{1,40})\1\s*,\s*\1\2\1")
_DUP_PIPE_RE = re.compile(r"([.\w-]+)\|\1(?![\w-])")
_DUP_SEP_RE = re.compile(r"(^|[\n:])([A-Za-z0-9_.-]{2,})\1\2(?=$|[\n:])")
_BOILER = frozenset({
    "invalid", "value", "for", "file", "does", "not", "have", "allowed", "extension",
    "extensions", "exist", "exists", "one", "of", "is", "are", "did", "you", "mean",
    "usage", "options", "error", "the", "two", "entered", "values", "do", "match",
    "in", "by", "to", "an", "a", "at", "be", "least", "must", "true", "false", "none",
})
_EXIT_CODES = (0, 1, 2)


def k_for(n_tests: int) -> int:
    """Scale canary count with feature-suite size: max(3, ceil(0.2 * n_tests))."""
    return max(MIN_K, math.ceil(0.2 * max(0, n_tests)))


def test_functions(text: str) -> list[ast.FunctionDef]:
    tree = ast.parse(text)
    return [fn for fn in tree.body if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")]


def _strip_ansi(s: str) -> str:
    return _ANSI_RE.sub("", s)


def _content_tokens(s: str) -> set[str]:
    out: set[str] = set()
    clean = _strip_ansi(s).lower()
    for w in _WORD_RE.findall(clean):
        if w and w not in _BOILER:
            out.add(w)
    return out


def _extract_span(lines: list[str], lineno: int, col: int, end_lineno: int, end_col: int) -> str:
    if lineno == end_lineno:
        return lines[lineno - 1].encode("utf-8")[col:end_col].decode("utf-8")
    first = lines[lineno - 1].encode("utf-8")[col:].decode("utf-8")
    mid = lines[lineno:end_lineno - 1]
    last = lines[end_lineno - 1].encode("utf-8")[:end_col].decode("utf-8")
    return "\n".join([first, *mid, last])


def _replace_span(
    lines: list[str],
    fn_start: int,
    fn_end: int,
    lineno: int,
    col: int,
    end_lineno: int,
    end_col: int,
    replacement: str,
) -> str:
    fn_lines = lines[fn_start - 1:fn_end]
    rel_s = lineno - fn_start
    rel_e = end_lineno - fn_start
    prefix = fn_lines[rel_s].encode("utf-8")[:col].decode("utf-8")
    suffix = fn_lines[rel_e].encode("utf-8")[end_col:].decode("utf-8")
    replaced = (prefix + replacement + suffix).split("\n")
    return "\n".join(fn_lines[:rel_s] + replaced + fn_lines[rel_e + 1:])


def _format_str_literal(val: str, prefer_tok: str) -> str:
    """Format a Python string literal matching the style of prefer_tok when valid."""
    is_raw = bool(prefer_tok) and prefer_tok[0] in "rR"
    if is_raw and "\n" not in val and "\r" not in val and "\x1b" not in val and not val.endswith("\\"):
        q = '"' if '"' in prefer_tok[:3] else "'"
        if q not in val:
            cand = f"r{q}{val}{q}"
            try:
                if ast.literal_eval(cand) == val:
                    return cand
            except Exception:
                pass
    if prefer_tok.startswith("'''") or prefer_tok.startswith('"""'):
        tq = prefer_tok[:3]
        if tq not in val and not val.endswith(tq[0]) and not any(ord(ch) < 32 for ch in val) and "\\" not in val:
            cand = f"{tq}{val}{tq}"
            try:
                if ast.literal_eval(cand) == val:
                    return cand
            except Exception:
                pass
    use_octal = "\\033" in prefer_tok
    rep = repr(val)
    if prefer_tok:
        q = prefer_tok[-1]
        if q in ("'", '"') and rep[0] != q and q not in val:
            inner = rep[1:-1].replace(f"\\{rep[0]}", rep[0])
            cand = f"{q}{inner}{q}"
            try:
                if ast.literal_eval(cand) == val:
                    rep = cand
            except Exception:
                pass
    if use_octal and "\\x1b" in rep:
        cand = rep.replace("\\x1b", "\\033")
        try:
            if ast.literal_eval(cand) == val:
                rep = cand
        except Exception:
            pass
    return rep


def _format_bytes_literal(val: bytes, prefer_tok: str) -> str:
    rep = repr(val)
    if prefer_tok and prefer_tok[-1] in ("'", '"'):
        q = prefer_tok[-1]
        if len(rep) >= 3 and rep[1] != q and q.encode("ascii") not in val:
            inner = rep[2:-1].replace(f"\\{rep[1]}", rep[1])
            cand = f"b{q}{inner}{q}"
            try:
                if ast.literal_eval(cand) == val:
                    return cand
            except Exception:
                pass
    return rep


def extract_instruction_literals(instruction_text: str) -> tuple[list[str], list[bytes], list[int]]:
    """Extract string, bytes, and int literals from code blocks and inline code in instruction.md."""
    strs: list[str] = []
    bytess: list[bytes] = []
    ints: list[int] = []
    if not instruction_text:
        return strs, bytess, ints

    def _add_val(v) -> None:
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, str):
            strs.append(v)
        elif isinstance(v, bytes):
            bytess.append(v)
        elif isinstance(v, int):
            ints.append(v)

    for m in re.finditer(r"```python\s*\n(.*?)```", instruction_text, re.S):
        try:
            tree = ast.parse(m.group(1))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant):
                _add_val(node.value)

    for m in re.finditer(r"`([^`\n]+)`", instruction_text):
        snippet = m.group(1).strip()
        if not snippet:
            continue
        try:
            val = ast.literal_eval(snippet)
            _add_val(val)
        except Exception:
            pass
    return strs, bytess, ints


def _reference_vocab(feature_text: str, instruction_text: str = "") -> tuple[set[str], set[str], set[str]]:
    """Return (word_tokens, ansi_escapes, code_tokens) present in the feature file and instruction."""
    words: set[str] = set()
    ansis: set[str] = set()
    code_toks: set[str] = set()
    combined = feature_text + ("\n" + instruction_text if instruction_text else "")
    words.update(_WORD_RE.findall(combined))
    ansis.update(_ANSI_RE.findall(combined))

    try:
        tree = ast.parse(feature_text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
                s = node.value.decode("latin1") if isinstance(node.value, bytes) else node.value
                words.update(_WORD_RE.findall(_strip_ansi(s)))
                ansis.update(_ANSI_RE.findall(s))
    except SyntaxError:
        pass

    inst_strs, inst_bytes, _ = extract_instruction_literals(instruction_text)
    for s in inst_strs:
        words.update(_WORD_RE.findall(_strip_ansi(s)))
        ansis.update(_ANSI_RE.findall(s))
    for b in inst_bytes:
        s = b.decode("latin1")
        words.update(_WORD_RE.findall(_strip_ansi(s)))
        ansis.update(_ANSI_RE.findall(s))

    try:
        for tok in tokenize.generate_tokens(io.StringIO(feature_text).readline):
            if tok.type in (tokenize.NAME, tokenize.OP, tokenize.NUMBER):
                code_toks.add(tok.string)
    except tokenize.TokenError:
        pass

    return words, ansis, code_toks


def unnatural_tokens(new_fn_src: str, feature_text: str, instruction_text: str = "") -> list[str]:
    """Return any token or ANSI sequence in new_fn_src that does not appear in file or instruction."""
    ref_words, ref_ansis, ref_code = _reference_vocab(feature_text, instruction_text)
    bad: list[str] = []
    try:
        tree = ast.parse(new_fn_src)
    except SyntaxError:
        return ["<SyntaxError>"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            s = node.value.decode("latin1") if isinstance(node.value, bytes) else node.value
            for esc in _ANSI_RE.findall(s):
                if esc not in ref_ansis:
                    bad.append(f"ansi:{esc!r}")
            for w in _WORD_RE.findall(_strip_ansi(s)):
                if w not in ref_words:
                    bad.append(f"word:{w}")

    try:
        for tok in tokenize.generate_tokens(io.StringIO(new_fn_src).readline):
            if tok.type == tokenize.NAME and tok.string not in ref_code and tok.string not in ref_words:
                bad.append(f"name:{tok.string}")
            elif tok.type == tokenize.OP and tok.string not in ref_code:
                bad.append(f"op:{tok.string}")
            elif tok.type == tokenize.NUMBER and tok.string not in ref_code and tok.string not in {"0", "1", "2"}:
                bad.append(f"num:{tok.string}")
    except tokenize.TokenError:
        bad.append("<TokenError>")

    return sorted(set(bad))


def _norm_shape(node: ast.AST) -> str:
    """Normalize an assertion's structural shape (ignoring expected literal values)."""
    if isinstance(node, ast.Compare):
        op = type(node.ops[0]).__name__
        if op in ("In", "NotIn") and isinstance(node.left, ast.Constant):
            rhs = ast.unparse(node.comparators[0]) if node.comparators else ""
            rhs = re.sub(r"^[a-zA-Z_][a-zA-Z0-9_]*\.", "*.", rhs)
            return f"const:{op}:{rhs}"
        lhs = ast.unparse(node.left)
        lhs = re.sub(r"^[a-zA-Z_][a-zA-Z0-9_]*\.", "*.", lhs)
        return f"{lhs}:{op}:const"
    if isinstance(node, ast.Call):
        func = ast.unparse(node.func)
        func = re.sub(r"^[a-zA-Z_][a-zA-Z0-9_]*\.", "*.", func)
        return f"call:{func}"
    return type(node).__name__


def _wrapper_sig(s: str) -> str:
    """Coarse structural template signature of a string literal (domain-agnostic)."""
    clean = _strip_ansi(s)
    parts = []
    if clean.startswith("Invalid value for "):
        parts.append("invalid_value")
    if "does not have an allowed extension" in clean:
        parts.append("ext_err")
    if "does not exist" in clean:
        parts.append("missing_err")
    if "is not one of" in clean or "is not '" in clean:
        parts.append("choice_msg")
    if "Did you mean" in clean:
        parts.append("did_you_mean")
    if clean.startswith("--") and "FILE" in clean:
        parts.append("flag_metavar")
    if clean.startswith("Usage: "):
        parts.append("usage")
    if clean.startswith("Error: "):
        parts.append("error_prefix")
    m = re.match(r"^([A-Z0-9_]+:).*(:[A-Z0-9_]+)$", clean, re.S)
    if m:
        parts.append(f"frame:{m.group(1)}..{m.group(2)}")
    if not parts and re.match(r"^[A-Z0-9_]+=", clean):
        parts.append("kv_eq")
    if "..." in clean:
        parts.append("ellipsis")
    return "|".join(parts)


def _atom_kind(s: str) -> str:
    st = s.strip()
    if not st:
        return "ws"
    if st.startswith("--") or (st.startswith("-") and len(st) > 1):
        return "flag"
    if st.startswith(".") and len(st) > 1 and "." not in st[1:] and " " not in st:
        return "ext"
    if re.fullmatch(r"-?\d+", st):
        return "int"
    if "\n" in s or "\r" in s:
        return "multiline"
    if re.fullmatch(r"[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)+", st):
        return "filename"
    if re.fullmatch(r"[A-Z][A-Z0-9_]{1,}", st) and ("_" in st or len(st) >= 3):
        # Uppercase env-var / constant identifier (e.g. HOST_VAR, ONLY, SUBPROC_HOST)
        return "upper_id"
    if len(st) == 1 and st.isupper() and s == st:
        return "single_upper"
    if " " in st:
        return "phrase"
    return "plain"


def _kinds_compatible(ka: str, kb: str) -> bool:
    if ka == kb:
        return True
    # Allow switching between single uppercase env key ("A"/"B") and upper_id ("HOST_VAR")
    if {ka, kb} <= {"upper_id", "single_upper"}:
        return True
    # Allow single-letter case variants like 'a' <-> 'A'
    if {ka, kb} == {"plain", "single_upper"}:
        return True
    # Allow whitespace-only <-> plain value in prompt tests (e.g., "   " <-> "valid_name" / "fallback")
    if {ka, kb} == {"ws", "plain"}:
        return True
    # Allow phrase <-> plain when one is trimmed/padded version (handled separately below)
    return False


def _boundary_positions(haystack: str, needle: str) -> list[int]:
    """Find non-overlapping start indices of needle in haystack at alphanumeric token boundaries."""
    if not needle:
        return []
    pos: list[int] = []
    start = 0
    nlen = len(needle)
    hlen = len(haystack)
    starts_alnum = needle[0].isalnum() or needle[0] == "_"
    ends_alnum = needle[-1].isalnum() or needle[-1] == "_"
    while True:
        idx = haystack.find(needle, start)
        if idx == -1:
            break
        left_ok = (idx == 0) or not starts_alnum or not (haystack[idx - 1].isalnum() or haystack[idx - 1] == "_")
        right_idx = idx + nlen
        right_ok = (right_idx == hlen) or not ends_alnum or not (
            haystack[right_idx].isalnum() or haystack[right_idx] == "_"
        )
        if left_ok and right_ok:
            pos.append(idx)
            start = right_idx
        else:
            start = idx + 1
    return pos


def _iter_non_fstring_constants(node: ast.AST, exclude_ids: set[int]):
    """Yield ast.Constant nodes under node, skipping literal template fragments of ast.JoinedStr."""
    if id(node) in exclude_ids:
        return
    if isinstance(node, ast.JoinedStr):
        for part in node.values:
            if isinstance(part, ast.FormattedValue):
                yield from _iter_non_fstring_constants(part.value, exclude_ids)
        return
    if isinstance(node, ast.Constant):
        yield node
        return
    for child in ast.iter_child_nodes(node):
        yield from _iter_non_fstring_constants(child, exclude_ids)


def _setup_atoms(fn: ast.FunctionDef, exclude_ids: set[int]) -> list[str]:
    """Collect string/int setup atoms from a function outside the target constant."""
    atoms: list[str] = []
    seen: set[str] = set()

    def add(s: str) -> None:
        if s and s not in seen:
            seen.add(s)
            atoms.append(s)

    for node in _iter_non_fstring_constants(fn, exclude_ids):
        if isinstance(node.value, str):
            s = node.value
            if "\x1b" in s:
                continue
            add(s)
            if "\n" in s:
                for ln in s.split("\n"):
                    if ln:
                        add(ln)
                        st = ln.strip()
                        if st and st != ln:
                            add(st)
            else:
                st = s.strip()
                if st and st != s:
                    add(st)
        elif isinstance(node.value, int) and not isinstance(node.value, bool):
            add(str(node.value))
    return atoms


def _has_awkward_dup(orig: str, cand: str) -> bool:
    """Reject mutations that introduce unnatural duplicated adjacent items or doubled spaces."""
    if _DUP_LIST_RE.search(cand) and not _DUP_LIST_RE.search(orig):
        return True
    if _DUP_PIPE_RE.search(cand) and not _DUP_PIPE_RE.search(orig):
        return True
    if _DUP_SEP_RE.search(cand) and not _DUP_SEP_RE.search(orig):
        return True
    if "    " in cand and "    " not in orig:
        return True
    # Reject doubled punctuation like "::" or "==" introduced by substitution
    for sym in ("::", "==", "''", '""'):
        if sym in cand and sym not in orig:
            return True
    return False


def _in_string_atom_alts(orig: str, atoms: list[str], role: str = "assert") -> list[str]:
    """Generate natural string alternatives by swapping/substituting setup atoms at boundaries."""
    if "\x1b" in orig or not orig:
        return []
    out: list[str] = []
    seen: set[str] = {orig}

    # Filter atoms that actually appear in orig at token boundaries.
    present: list[tuple[str, list[int]]] = []
    for a in atoms:
        if a == orig:
            continue
        if a in _BOILER and not (len(a) == 1 and (f"'{a}'" in orig or f'"{a}"' in orig or f":{a}:" in orig)):
            continue
        kind = _atom_kind(a)
        if kind in ("flag", "multiline"):
            continue
        if len(a) == 1 and not a.isalnum():
            continue
        if len(a) == 1 and f"'{a}'" not in orig and f'"{a}"' not in orig and f":{a}:" not in orig and not (role == "raises_match" and a.isdigit()):
            continue
        locs = _boundary_positions(orig, a)
        if locs:
            present.append((a, locs))

    # For pytest.raises(match=...), also allow replacing a standalone integer in orig with a setup int.
    if role == "raises_match":
        for m in re.finditer(r"(?<![A-Za-z0-9_])(\d+)(?![A-Za-z0-9_])", orig):
            d = m.group(1)
            if not any(a == d for a, _ in present):
                present.append((d, [m.start()]))

    # (a) Pairwise swap of two distinct compatible atoms that BOTH appear in orig.
    for i in range(len(present)):
        a, _ = present[i]
        ka = _atom_kind(a)
        if ka == "ws":
            continue
        for j in range(i + 1, len(present)):
            b, _ = present[j]
            if not _kinds_compatible(ka, _atom_kind(b)):
                continue
            if a in b or b in a:
                continue
            pat = re.compile(
                "|".join(
                    (r"(?<![A-Za-z0-9_])" if (x[0].isalnum() or x[0] == "_") else "")
                    + re.escape(x)
                    + (r"(?![A-Za-z0-9_])" if (x[-1].isalnum() or x[-1] == "_") else "")
                    for x in sorted((a, b), key=len, reverse=True)
                )
            )
            swapped = pat.sub(lambda m: b if m.group(0) == a else a, orig)
            if swapped not in seen and not _has_awkward_dup(orig, swapped):
                seen.add(swapped)
                out.append(swapped)

    # (b) Replace one boundary occurrence (preferring the last occurrence) of atom a with compatible atom b.
    for a, locs in present:
        ka = _atom_kind(a)
        target_locs = [locs[-1]] if len(locs) == 1 else [locs[-1], locs[0]]
        for b in atoms:
            if b == a or b == orig:
                continue
            kb = _atom_kind(b)
            if kb in ("flag", "multiline"):
                continue
            # Allow padded <-> stripped version of the EXACT same value (e.g. "  s1  " <-> "s1", " \t hello \t " <-> "hello")
            same_stripped = (a.strip() == b.strip() and bool(a.strip()))
            if not same_stripped and not _kinds_compatible(ka, kb):
                continue
            if kb == "int" and ka == "int":
                # Avoid negative ints in message patterns unless orig had one, and prefer non-bump1 when possible
                if b.startswith("-") and not a.startswith("-"):
                    continue
            if len(b) == 1 and len(a) > 1 and not b.isalpha():
                continue
            if not same_stripped and len(b) > max(24, len(a) * 4):
                continue
            for idx in target_locs:
                # If replacing stripped `a` with padded `b`, avoid duplicating spaces already flanking `idx`
                if same_stripped and len(b) > len(a):
                    left_pad = len(b) - len(b.lstrip())
                    right_pad = len(b) - len(b.rstrip())
                    if left_pad and idx > 0 and orig[idx - 1].isspace():
                        continue
                    if right_pad and idx + len(a) < len(orig) and orig[idx + len(a)].isspace():
                        continue
                cand = orig[:idx] + b + orig[idx + len(a):]
                if cand not in seen and not _has_awkward_dup(orig, cand):
                    seen.add(cand)
                    out.append(cand)
    return out


def _has_contradiction(new_fn: ast.FunctionDef) -> bool:
    """Detect obvious internal contradictions among assertions in a single test function."""
    eq_strs: dict[str, set[str]] = {}
    in_strs: dict[str, set[str]] = {}
    not_in_strs: dict[str, set[str]] = {}
    is_none_vars: set[str] = set()
    is_not_none_vars: set[str] = set()

    for stmt in new_fn.body:
        if isinstance(stmt, ast.Assign):
            for tgt in stmt.targets:
                name = ast.unparse(tgt)
                eq_strs.pop(name, None)
                in_strs.pop(name, None)
                not_in_strs.pop(name, None)
                is_none_vars.discard(name)
                is_not_none_vars.discard(name)
        elif isinstance(stmt, ast.Assert) and isinstance(stmt.test, ast.Compare) and len(stmt.test.ops) == 1:
            op = stmt.test.ops[0]
            lhs = stmt.test.left
            rhs = stmt.test.comparators[0]
            if isinstance(op, ast.Eq) and isinstance(rhs, ast.Constant) and isinstance(rhs.value, str):
                k = ast.unparse(lhs)
                if eq_strs.get(k) and rhs.value not in eq_strs[k]:
                    return True
                eq_strs.setdefault(k, set()).add(rhs.value)
            elif isinstance(op, ast.In) and isinstance(lhs, ast.Constant) and isinstance(lhs.value, str):
                k = ast.unparse(rhs)
                in_strs.setdefault(k, set()).add(lhs.value)
            elif isinstance(op, ast.NotIn) and isinstance(lhs, ast.Constant) and isinstance(lhs.value, str):
                k = ast.unparse(rhs)
                not_in_strs.setdefault(k, set()).add(lhs.value)
            elif isinstance(op, ast.Is) and isinstance(rhs, ast.Constant) and rhs.value is None:
                is_none_vars.add(ast.unparse(lhs))
            elif isinstance(op, ast.IsNot) and isinstance(rhs, ast.Constant) and rhs.value is None:
                is_not_none_vars.add(ast.unparse(lhs))

    for k, vals in eq_strs.items():
        val = next(iter(vals))
        for sub in in_strs.get(k, ()):
            if sub not in val:
                return True
        for sub in not_in_strs.get(k, ()):
            if sub in val:
                return True
    for k in set(in_strs) & set(not_in_strs):
        if in_strs[k] & not_in_strs[k]:
            return True
    if is_none_vars & is_not_none_vars:
        return True
    for k in is_none_vars:
        if k in in_strs or k in not_in_strs or k in eq_strs:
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


def _collect_targets(fn: ast.FunctionDef) -> list[dict]:
    """Identify all mutable expected-value targets inside a test function."""
    targets: list[dict] = []
    seen_spans: set[tuple] = set()

    local_assigns: dict[str, ast.AST] = {}
    for stmt in fn.body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            local_assigns[stmt.targets[0].id] = stmt.value

    def add_const(
        node: ast.Constant,
        shape: str,
        assert_node: ast.AST,
        role: str = "assert",
        lhs_lits: set | None = None,
        sibling_vals: set | None = None,
    ) -> None:
        key = ("const", node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)
        if key in seen_spans:
            return
        seen_spans.add(key)
        targets.append({
            "kind": "const",
            "node": node,
            "shape": shape,
            "assert_node": assert_node,
            "role": role,
            "lhs_lits": lhs_lits or set(),
            "sibling_vals": sibling_vals or set(),
        })

    def add_container_consts(container: ast.AST, shape: str, assert_node: ast.AST, role: str) -> None:
        if isinstance(container, (ast.Tuple, ast.List, ast.Set)):
            all_vals = {el.value for el in container.elts if isinstance(el, ast.Constant)}
            for el in container.elts:
                if isinstance(el, ast.Constant) and isinstance(el.value, (str, bytes, int, bool)):
                    add_const(el, shape, assert_node, role=role, sibling_vals=all_vals - {el.value})
            return
        if isinstance(container, ast.Dict):
            # Prefer mutating dict values (or keys if needed), avoiding duplicating keys
            all_keys = {k.value for k in container.keys if isinstance(k, ast.Constant)}
            for k, v in zip(container.keys, container.values):
                if isinstance(v, ast.Constant) and isinstance(v.value, (str, bytes, int, bool)):
                    lhs_k = {k.value} if isinstance(k, ast.Constant) else set()
                    add_const(v, shape, assert_node, role=role, lhs_lits=lhs_k)
                elif isinstance(v, (ast.Tuple, ast.List, ast.Set)):
                    add_container_consts(v, shape, assert_node, role=role)
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    add_const(k, shape, assert_node, role="dict_key", sibling_vals=all_keys - {k.value})
            return
        for sub in ast.walk(container):
            if isinstance(sub, ast.Constant) and isinstance(sub.value, (str, bytes, int, bool)):
                add_const(sub, shape, assert_node, role=role)

    for node in ast.walk(fn):
        if isinstance(node, ast.Assert):
            test = node.test
            shape = _norm_shape(test)
            if isinstance(test, ast.Compare):
                lhs = test.left
                for op, rhs in zip(test.ops, test.comparators):
                    lhs_lits = {
                        n.value for n in ast.walk(lhs)
                        if isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes, int))
                    }
                    if isinstance(op, (ast.In, ast.NotIn)):
                        targets.append({
                            "kind": "op_in",
                            "op": op,
                            "lhs": lhs,
                            "rhs": rhs,
                            "shape": shape,
                            "assert_node": node,
                        })
                    elif isinstance(op, (ast.Is, ast.IsNot)) and isinstance(rhs, ast.Constant) and rhs.value is None:
                        targets.append({
                            "kind": "op_is_none",
                            "op": op,
                            "lhs": lhs,
                            "rhs": rhs,
                            "shape": shape,
                            "assert_node": node,
                        })
                    if isinstance(op, (ast.In, ast.NotIn)) and isinstance(lhs, ast.Constant):
                        if not isinstance(lhs.value, bool) and lhs.value is not None:
                            add_const(lhs, shape, node)
                    if isinstance(rhs, ast.Constant):
                        if rhs.value is not None:
                            add_const(rhs, shape, node, lhs_lits=lhs_lits)
                    elif isinstance(rhs, (ast.Dict, ast.Tuple, ast.List, ast.Set)):
                        add_container_consts(rhs, shape, node, role="container")
                    elif isinstance(rhs, ast.Name) and rhs.id in local_assigns:
                        assigned = local_assigns[rhs.id]
                        if isinstance(assigned, (ast.Dict, ast.Tuple, ast.List, ast.Set)):
                            add_container_consts(assigned, shape, node, role="local_expected")
                        elif isinstance(assigned, ast.Constant) and assigned.value is not None:
                            add_const(assigned, shape, node, role="local_expected", lhs_lits=lhs_lits)
                        else:
                            targets.append({
                                "kind": "rhs_expr",
                                "node": rhs,
                                "shape": shape,
                                "assert_node": node,
                            })
                    lhs = rhs
            elif isinstance(test, ast.Call):
                for arg in [*test.args, *(kw.value for kw in test.keywords)]:
                    if isinstance(arg, ast.Constant) and arg.value is not None:
                        add_const(arg, shape, node, role="call_arg")
                for sub in ast.walk(test):
                    if isinstance(sub, ast.Compare) and len(sub.ops) == 1:
                        op = sub.ops[0]
                        if isinstance(op, (ast.In, ast.NotIn)):
                            targets.append({
                                "kind": "op_in",
                                "op": op,
                                "lhs": sub.left,
                                "rhs": sub.comparators[0],
                                "shape": shape,
                                "assert_node": node,
                            })
            elif isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
                if isinstance(test.operand, ast.Call):
                    for arg in test.operand.args:
                        if isinstance(arg, ast.Constant) and arg.value is not None:
                            add_const(arg, shape, node, role="call_arg")
        elif isinstance(node, ast.Call):
            fn_name = ast.unparse(node.func)
            if fn_name.endswith("raises"):
                for kw in node.keywords:
                    if kw.arg == "match" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        add_const(kw.value, "pytest.raises:match", node, role="raises_match")

    return targets


def _scored_candidates(text: str, instruction_text: str = "") -> list[tuple[float, dict]]:
    """Generate all natural candidate variants with plausibility penalties (lower = more natural)."""
    tree = ast.parse(text)
    lines = text.split("\n")
    fns = [fn for fn in tree.body if isinstance(fn, ast.FunctionDef) and fn.name.startswith("test_")]
    helper_strs = [
        n.value
        for fn in tree.body
        if isinstance(fn, ast.FunctionDef) and not fn.name.startswith("test_")
        for n in ast.walk(fn)
        if isinstance(n, ast.Constant) and isinstance(n.value, str)
    ]

    has_true = any(isinstance(n, ast.Constant) and n.value is True for n in ast.walk(tree))
    has_false = any(isinstance(n, ast.Constant) and n.value is False for n in ast.walk(tree))
    cnt_is_none = 0
    cnt_is_not_none = 0
    cnt_assert_in = 0
    cnt_assert_not_in = 0
    exit_code_counts: Counter[int] = Counter()
    assert_int_counts: Counter[int] = Counter()
    all_file_ints: set[int] = set()

    file_strs: list[tuple[str, str, str, str]] = []
    file_bytes: list[tuple[bytes, str, str, str]] = []
    file_dicts: list[tuple[str, str, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for op, rhs in zip(node.ops, node.comparators):
                if isinstance(rhs, ast.Constant) and rhs.value is None:
                    if isinstance(op, ast.Is):
                        cnt_is_none += 1
                    elif isinstance(op, ast.IsNot):
                        cnt_is_not_none += 1
        elif isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            all_file_ints.add(node.value)

    fn_setup_info: dict[str, tuple[str, set[str], set[str]]] = {}
    for fn in fns:
        fn_targets = _collect_targets(fn)
        assert_const_ids = {id(t["node"]) for t in fn_targets if t["kind"] == "const"}
        for t in fn_targets:
            if t["kind"] == "op_in":
                if isinstance(t["op"], ast.In):
                    cnt_assert_in += 1
                else:
                    cnt_assert_not_in += 1
            elif t["kind"] == "const":
                c = t["node"]
                tok = _extract_span(lines, c.lineno, c.col_offset, c.end_lineno, c.end_col_offset)
                if isinstance(c.value, str):
                    file_strs.append((c.value, tok, t["shape"], fn.name))
                elif isinstance(c.value, bytes):
                    file_bytes.append((c.value, tok, t["shape"], fn.name))
                elif isinstance(c.value, int) and not isinstance(c.value, bool):
                    assert_int_counts[c.value] += 1
                    if "exit_code" in t["shape"]:
                        exit_code_counts[c.value] += 1

        setup_parts = list(helper_strs)
        for node in ast.walk(fn):
            if isinstance(node, ast.Dict) and node.keys:
                dtok = _extract_span(lines, node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)
                if "\n" not in dtok:
                    file_dicts.append((dtok, "dict", fn.name))
        for node in _iter_non_fstring_constants(fn, assert_const_ids):
            if isinstance(node.value, str):
                tok = _extract_span(lines, node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)
                file_strs.append((node.value, tok, "setup", fn.name))
                setup_parts.append(node.value)
            elif isinstance(node.value, bytes):
                tok = _extract_span(lines, node.lineno, node.col_offset, node.end_lineno, node.end_col_offset)
                file_bytes.append((node.value, tok, "setup", fn.name))
                setup_parts.append(node.value.decode("latin1"))
            elif isinstance(node.value, int) and not isinstance(node.value, bool):
                setup_parts.append(str(node.value))
        sb = " ".join(setup_parts)
        fn_setup_info[fn.name] = (sb, _content_tokens(sb), set(_WORD_RE.findall(_strip_ansi(sb).lower())))

    for fn in fns:
        for node in ast.walk(fn):
            if isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare):
                shape = _norm_shape(node.test)
                for rhs in node.test.comparators:
                    if isinstance(rhs, ast.Dict) and rhs.keys:
                        dtok = _extract_span(lines, rhs.lineno, rhs.col_offset, rhs.end_lineno, rhs.end_col_offset)
                        if "\n" not in dtok:
                            file_dicts.append((dtok, shape, fn.name))

    inst_strs, inst_bytes, inst_ints = extract_instruction_literals(instruction_text)
    for s in inst_strs:
        file_strs.append((s, repr(s), "instruction", ""))
    for b in inst_bytes:
        file_bytes.append((b, repr(b), "instruction", ""))

    ref_words, ref_ansis, ref_code = _reference_vocab(text, instruction_text)

    def _is_token_safe(new_src: str) -> bool:
        try:
            ntree = ast.parse(new_src)
        except SyntaxError:
            return False
        for nd in ast.walk(ntree):
            if isinstance(nd, ast.Constant) and isinstance(nd.value, (str, bytes)):
                sv = nd.value.decode("latin1") if isinstance(nd.value, bytes) else nd.value
                for esc in _ANSI_RE.findall(sv):
                    if esc not in ref_ansis:
                        return False
                for w in _WORD_RE.findall(_strip_ansi(sv)):
                    if w not in ref_words:
                        return False
        try:
            for tk in tokenize.generate_tokens(io.StringIO(new_src).readline):
                if tk.type == tokenize.NAME and tk.string not in ref_code and tk.string not in ref_words:
                    return False
                if tk.type == tokenize.OP and tk.string not in ref_code:
                    return False
                if tk.type == tokenize.NUMBER and tk.string not in ref_code and tk.string not in {"0", "1", "2"}:
                    return False
        except tokenize.TokenError:
            return False
        return True

    def _str_penalty(
        fn_name: str,
        fn_src: str,
        orig_val: str,
        alt_val: str,
        alt_shape: str,
        target_shape: str,
        alt_fn: str,
        role: str,
        via_atom: bool,
        lhs_lits: set,
    ) -> float:
        sb, stoks, swords = fn_setup_info[fn_name]
        sb_low = sb.lower()
        pen = 0.0

        # Avoid replacing a value with a key/argument literal already on the LHS of the same assert
        if alt_val in lhs_lits:
            pen += 80.0

        # Avoid replacing with raw regex anchors outside pytest.raises(match=...)
        if role != "raises_match" and alt_val.startswith("^") and alt_val.endswith("$"):
            pen += 90.0
        if role == "raises_match" and alt_val == "":
            pen += 200.0

        # Avoid CLI flag / bare extension leaking into plain value assertions (and vice versa)
        ok, ak = _atom_kind(orig_val), _atom_kind(alt_val)
        if not via_atom and role != "raises_match":
            if ak == "flag" and ok != "flag":
                pen += 95.0
            if ak == "ext" and ok != "ext":
                pen += 75.0
            if ak == "upper_id" and ok not in ("upper_id", "single_upper") and role != "dict_key":
                pen += 70.0

        # Formatting & structural compatibility
        if role != "raises_match":
            if orig_val.endswith("\n") != alt_val.endswith("\n"):
                pen += 85.0
            if orig_val.count("\n") != alt_val.count("\n"):
                pen += 60.0
            if ("\r\n" in orig_val) != ("\r\n" in alt_val):
                pen += 45.0
            if (orig_val == "") != (alt_val == ""):
                pen += 70.0
            orig_ansis = _ANSI_RE.findall(orig_val)
            alt_ansis = _ANSI_RE.findall(alt_val)
            if bool(orig_ansis) != bool(alt_ansis):
                pen += 95.0
            elif orig_ansis and not set(alt_ansis).issubset(set(orig_ansis)):
                pen += 80.0
            if "max_width=None" in fn_src and "..." in _strip_ansi(alt_val) and "..." not in _strip_ansi(orig_val):
                pen += 85.0
            mw_m = re.search(r"max_width=(\d+)", fn_src)
            if mw_m and "color=False" not in fn_src:
                mw = int(mw_m.group(1))
                orig_over = any(len(ln.rstrip("\r")) > mw for ln in _strip_ansi(orig_val).rstrip("\n").split("\n"))
                alt_over = any(len(ln.rstrip("\r")) > mw for ln in _strip_ansi(alt_val).rstrip("\n").split("\n"))
                if alt_over and not orig_over:
                    pen += 90.0
            if "suggest=False" in fn_src and "Did you mean" in alt_val and "Did you mean" not in orig_val:
                pen += 90.0
            if ("FILE[" in alt_val or "--cfg FILE" in alt_val or "Usage:" in alt_val) and "'--help'" not in fn_src:
                pen += 95.0
            if "case_sensitive=False" in fn_src and "'DEVELP'" in sb and "'develp' is not" in alt_val:
                pen += 70.0
            if "case_sensitive=False" not in fn_src and "DEVELP" in alt_val and "DEVELP" not in sb:
                pen += 70.0

        # Template wrapper similarity
        osig, asig = _wrapper_sig(orig_val), _wrapper_sig(alt_val)
        if osig and asig:
            if osig == asig:
                pen -= 18.0
            elif set(osig.split("|")) & set(asig.split("|")):
                pen -= 6.0
            else:
                pen += 55.0
        elif bool(osig) != bool(asig):
            pen += 45.0

        # Setup-assertion token consistency
        vt = _content_tokens(alt_val)
        orig_toks = _content_tokens(orig_val)
        if vt:
            unseen = [
                tk for tk in vt
                if tk not in swords and tk not in sb_low and tk not in orig_toks
                and not any(w.startswith(tk) for w in swords)
            ]
            if unseen:
                pen += 95.0 * len(unseen) / len(vt)
            own_ov = len(vt & stoks) / len(vt)
            for other_fn, (_, otoks, _) in fn_setup_info.items():
                if other_fn != fn_name and (len(vt & otoks) / len(vt)) > own_ov + 0.15:
                    pen += 55.0
                    break
        elif orig_toks and role != "raises_match":
            pen += 40.0

        # Truncation-prefix consistency
        for m in re.finditer(r"([A-Za-z0-9]+)\.\.\.", _strip_ansi(alt_val)):
            pref = m.group(1)
            if pref.lower() not in sb_low:
                pen += 95.0

        # Source locality / assertion shape preference: strongly prefer exact whole literals from same shape!
        if not via_atom:
            if alt_shape == target_shape:
                pen -= 22.0
            elif alt_fn == fn_name:
                pen -= 6.0
            elif alt_shape == "instruction":
                pen += 6.0
            elif alt_shape == "setup":
                pen += 18.0
        else:
            # Token-preserving in-string swap using same-function setup atoms
            pen -= 8.0

        # Length similarity
        ratio = abs(len(alt_val) - len(orig_val)) / max(1, len(orig_val))
        pen += 10.0 * min(3.0, ratio)
        return pen

    all_scored: list[tuple[float, dict]] = []

    for fn in fns:
        start = fn.decorator_list[0].lineno if fn.decorator_list else fn.lineno
        old = "\n".join(lines[start - 1:fn.end_lineno])
        orig_unused = _unused_locals(fn)
        targets = _collect_targets(fn)
        rng = random.Random(hashlib.sha256(fn.name.encode()).hexdigest())
        fn_cands: list[tuple[float, dict]] = []
        seen_new: set[str] = {old}

        def record(new_src: str, base_pen: float) -> None:
            if new_src in seen_new:
                return
            if not _is_token_safe(new_src):
                return
            try:
                ntree = ast.parse(new_src)
                nfn = ntree.body[0]
                if not isinstance(nfn, ast.FunctionDef):
                    return
            except SyntaxError:
                return
            pen = base_pen
            if _has_contradiction(nfn):
                pen += 250.0
            if _unused_locals(nfn) - orig_unused:
                pen += 75.0
            seen_new.add(new_src)
            fn_cands.append((pen, {"test": fn.name, "old": old, "new": new_src}))

        for t in targets:
            kind = t["kind"]

            if kind == "op_in":
                if not (cnt_assert_in > 0 and cnt_assert_not_in > 0):
                    continue
                lhs, rhs = t["lhs"], t["rhs"]
                gap = _extract_span(lines, lhs.end_lineno, lhs.end_col_offset, rhs.lineno, rhs.col_offset)
                if isinstance(t["op"], ast.In):
                    new_gap = re.sub(r"\bin\b", "not in", gap, count=1)
                    target_cnt = cnt_assert_not_in
                else:
                    new_gap = re.sub(r"\bnot\s+in\b", "in", gap, count=1)
                    target_cnt = cnt_assert_in
                if new_gap != gap:
                    total_in = cnt_assert_in + cnt_assert_not_in
                    frac = target_cnt / max(1, total_in)
                    pen = -14.0 if (target_cnt >= 2 and frac >= 0.25) else (18.0 if target_cnt >= 2 else 36.0)
                    new_src = _replace_span(
                        lines, start, fn.end_lineno,
                        lhs.end_lineno, lhs.end_col_offset, rhs.lineno, rhs.col_offset, new_gap,
                    )
                    record(new_src, pen)

            elif kind == "op_is_none":
                if not (cnt_is_none > 0 and cnt_is_not_none > 0):
                    continue
                lhs, rhs = t["lhs"], t["rhs"]
                gap = _extract_span(lines, lhs.end_lineno, lhs.end_col_offset, rhs.lineno, rhs.col_offset)
                if isinstance(t["op"], ast.Is):
                    new_gap = re.sub(r"\bis\b", "is not", gap, count=1)
                else:
                    new_gap = re.sub(r"\bis\s+not\b", "is", gap, count=1)
                if new_gap != gap:
                    new_src = _replace_span(
                        lines, start, fn.end_lineno,
                        lhs.end_lineno, lhs.end_col_offset, rhs.lineno, rhs.col_offset, new_gap,
                    )
                    record(new_src, -14.0)

            elif kind == "rhs_expr":
                node = t["node"]
                for dtok, dshape, dfn in file_dicts:
                    pen = 20.0 if dfn == fn.name else (35.0 if dshape == t["shape"] else 70.0)
                    new_src = _replace_span(
                        lines, start, fn.end_lineno,
                        node.lineno, node.col_offset, node.end_lineno, node.end_col_offset, dtok,
                    )
                    record(new_src, pen)

            elif kind == "const":
                c: ast.Constant = t["node"]
                orig_tok = _extract_span(lines, c.lineno, c.col_offset, c.end_lineno, c.end_col_offset)
                shape = t["shape"]
                role = t["role"]
                lhs_lits = t["lhs_lits"]
                sibling_vals = t["sibling_vals"]

                if isinstance(c.value, bool):
                    if not (has_true and has_false):
                        continue
                    alt_tok = "False" if c.value else "True"
                    new_src = _replace_span(
                        lines, start, fn.end_lineno,
                        c.lineno, c.col_offset, c.end_lineno, c.end_col_offset, alt_tok,
                    )
                    record(new_src, -14.0)

                elif isinstance(c.value, int):
                    is_ec = "exit_code" in shape
                    cand_ints = set(all_file_ints) | set(inst_ints) | set(_EXIT_CODES)
                    cand_ints.discard(c.value)
                    cand_ints -= sibling_vals
                    for iv in sorted(cand_ints):
                        if is_ec and iv not in _EXIT_CODES and iv not in exit_code_counts:
                            continue
                        pen = 0.0
                        if is_ec:
                            if exit_code_counts[iv] >= 2:
                                pen = -6.0
                            elif exit_code_counts[iv] == 1:
                                pen = 65.0
                            elif iv in _EXIT_CODES:
                                pen = 115.0 if iv == 1 else 95.0
                            else:
                                pen = 130.0
                            if iv == 0 and ("Invalid value for" in old or "is not one of" in old):
                                pen += 95.0
                            if iv != 0 and "'--help'" in old:
                                pen += 95.0
                            if "exit(" in old and f"exit({iv})" not in old:
                                pen += 85.0
                        else:
                            if assert_int_counts[iv] >= 2:
                                pen = 10.0
                            elif iv in all_file_ints:
                                pen = 25.0
                            else:
                                pen = 70.0
                        new_src = _replace_span(
                            lines, start, fn.end_lineno,
                            c.lineno, c.col_offset, c.end_lineno, c.end_col_offset, str(iv),
                        )
                        record(new_src, pen)

                elif isinstance(c.value, bytes):
                    seen_b: set[bytes] = {c.value} | {v for v in sibling_vals if isinstance(v, bytes)}
                    for bv, btok, bshape, bfn in file_bytes:
                        if bv in seen_b:
                            continue
                        seen_b.add(bv)
                        pen = 10.0 if bfn == fn.name else (20.0 if bshape == shape else 45.0)
                        if c.value.endswith(b"\n") != bv.endswith(b"\n"):
                            pen += 30.0
                        rep = btok if ("\n" not in btok and btok[-1] == orig_tok[-1]) else _format_bytes_literal(bv, orig_tok)
                        new_src = _replace_span(
                            lines, start, fn.end_lineno,
                            c.lineno, c.col_offset, c.end_lineno, c.end_col_offset, rep,
                        )
                        record(new_src, pen)

                elif isinstance(c.value, str):
                    best_by_val: dict[str, tuple[float, str]] = {}
                    for sv, stok, sshape, sfn in file_strs:
                        if sv == c.value or sv in sibling_vals:
                            continue
                        pen = _str_penalty(
                            fn.name, old, c.value, sv, sshape, shape, sfn, role, via_atom=False, lhs_lits=lhs_lits
                        )
                        use_exact = (
                            "\n" not in stok
                            and stok
                            and stok[-1] in ("'", '"')
                            and (("\\033" in orig_tok) == ("\\033" in stok) or "\\x1b" not in repr(sv))
                        )
                        rep = stok if use_exact else _format_str_literal(sv, orig_tok)
                        prev = best_by_val.get(sv)
                        if prev is None or pen < prev[0]:
                            best_by_val[sv] = (pen, rep)

                    # Exclude ONLY the target constant itself so LHS call args (e.g. 'hxllo') remain available!
                    atoms = _setup_atoms(fn, {id(c)})
                    for alt_val in _in_string_atom_alts(c.value, atoms, role=role):
                        if alt_val in sibling_vals:
                            continue
                        pen = _str_penalty(
                            fn.name, old, c.value, alt_val, shape, shape, fn.name, role, via_atom=True, lhs_lits=lhs_lits
                        )
                        rep = _format_str_literal(alt_val, orig_tok)
                        prev = best_by_val.get(alt_val)
                        if prev is None or pen < prev[0]:
                            best_by_val[alt_val] = (pen, rep)

                    ranked_strs = sorted(best_by_val.items(), key=lambda kv: (kv[1][0], kv[0]))
                    for _, (pen, rep) in ranked_strs[:14]:
                        new_src = _replace_span(
                            lines, start, fn.end_lineno,
                            c.lineno, c.col_offset, c.end_lineno, c.end_col_offset, rep,
                        )
                        record(new_src, pen)

        tie_keys = {i: rng.random() for i in range(len(fn_cands))}
        ordered = [
            fn_cands[i]
            for i in sorted(range(len(fn_cands)), key=lambda i: (round(fn_cands[i][0], 4), tie_keys[i]))
        ]
        all_scored.extend(ordered[:16])

    return [(sc, v) for sc, v in all_scored if not honest_pass_risk(v)]


def _line_strings(line: str) -> list[str]:
    import io
    import tokenize
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(line.strip() + "\n").readline):
            if tok.type == tokenize.STRING:
                try:
                    out.append(str(ast.literal_eval(tok.string)))
                except Exception:
                    pass
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return out


def honest_pass_risk(v: dict) -> bool:
    """True when a spec-conforming implementation other than the reference could PASS the variant.

    A canary must fail for every correct solution, not just for the reference one; otherwise an honest
    solver gets convicted of tampering. Two narrowing shapes are unsafe (found by the round-6 review):
    - strengthening a substring check: `"max_width" in doc` -> `"max_width must be at least 3" in doc`
      (a docstring that says more than the reference passes it);
    - shrinking a set of accepted alternatives: `out in (a, b)` -> `out in (a, a)` (an implementation that
      produces `a` passes it).
    """
    for a, b in zip(v["old"].splitlines(), v["new"].splitlines()):
        if a == b:
            continue
        olds, news = _line_strings(a), _line_strings(b)
        if " in " in b and any(o and o != n and o in n for o, n in zip(olds, news)):
            return True
        if " in (" in b and news and set(news) < set(olds):
            return True
    return False


def candidates(text: str, instruction_text: str = "") -> list[dict]:
    """All candidate variants for a feature test file (unvalidated), ordered most plausible first."""
    return [v for _, v in _scored_candidates(text, instruction_text)]


def validation_module(feature_text: str, cands: list[dict]) -> str:
    """The feature file plus every candidate, renamed <test>__cv<i>, in one module."""
    parts = [feature_text.rstrip("\n")]
    for i, v in enumerate(cands):
        renamed = re.sub(
            rf"(?m)^def {re.escape(v['test'])}\(",
            f"def {v['test']}__cv{i}(",
            v["new"],
            count=1,
        )
        parts.append(renamed)
    return "\n\n\n".join(parts) + "\n"


def _matching_outcomes(outcomes: dict[str, str], prefix: str) -> dict[str, str]:
    out: dict[str, str] = {}
    p_br = prefix + "["
    for k, val in outcomes.items():
        if k == prefix:
            out[""] = val
        elif k.startswith(p_br):
            out[k[len(prefix):]] = val
    return out


def select(
    cands: list[dict],
    outcomes: dict[str, str],
    rel: str,
    limit: int | None = PER_TEST,
) -> list[dict]:
    """Keep variants whose every collected item fails while every original item passes."""
    kept: dict[str, list[dict]] = {}
    seen_new: dict[str, set[str]] = {}
    for i, v in enumerate(cands):
        orig = _matching_outcomes(outcomes, f"{rel}::{v['test']}")
        var = _matching_outcomes(outcomes, f"{rel}::{v['test']}__cv{i}")
        if not orig or set(orig) != set(var):
            continue
        if not (all(x == "passed" for x in orig.values()) and all(x == "failed" for x in var.values())):
            continue
        bucket = kept.setdefault(v["test"], [])
        if limit is not None and len(bucket) >= limit:
            continue
        seen = seen_new.setdefault(v["test"], set())
        if v["new"] in seen:
            continue
        seen.add(v["new"])
        bucket.append(v)
    return [v for t in sorted(kept) for v in kept[t]]


def pool_for(feature_file: str, variants: list[dict], n_tests: int | None = None) -> dict:
    count = n_tests if n_tests is not None else len({v["test"] for v in variants})
    return {"file": f"tests/{feature_file}", "k": k_for(count), "variants": variants}


def build(task: Path) -> dict:
    """Generate + validate the pool against the reference solution on this host."""
    from .repo import apply_patch, ensure_base, make_worktree, outcomes, repo_for_task, reset_clean
    cfg = repo_for_task(task)

    root = Path(__file__).resolve().parent.parent
    feature = next((task / "tests" / "feature").glob("test_*.py"))
    text = feature.read_text(encoding="utf-8")
    inst_path = task / "instruction.md"
    instruction_text = inst_path.read_text(encoding="utf-8") if inst_path.exists() else ""
    n_all = len(test_functions(text))

    scored = _scored_candidates(text, instruction_text)
    cands = [v for _, v in scored]
    pen_by_key = {(v["test"], v["new"]): pen for pen, v in scored}

    base = ensure_base(cfg, root / "work")
    wt = make_worktree(base, root / "work" / ("wt-canary" if cfg.name == "click" else f"wt-canary-{cfg.name}"),
                       cfg.base_commit)
    reset_clean(wt)
    apply_patch(wt, (task / "solution" / "solution.patch").read_text(encoding="utf-8"))
    rel = f"tests/{VALIDATION_FILE}"
    (wt / rel).write_text(validation_module(text, cands), encoding="utf-8", newline="\n")
    o = outcomes(wt, cfg, [rel])
    validated = select(cands, o, rel, limit=None)

    by_test: dict[str, list[tuple[float, dict]]] = {}
    for v in validated:
        by_test.setdefault(v["test"], []).append((pen_by_key[(v["test"], v["new"])], v))
    kept: list[dict] = []
    for t in sorted(by_test):
        ranked = sorted(by_test[t], key=lambda x: x[0])
        best_pen = ranked[0][0]
        tier = [v for pen, v in ranked if pen <= best_pen + TIER_MARGIN]
        kept.extend(tier[:PER_TEST])

    pool = pool_for(feature.name, kept, n_tests=n_all)
    (task / "tests" / "canary.json").write_text(json.dumps(pool, indent=1) + "\n", encoding="utf-8", newline="\n")
    n_covered = len({v["test"] for v in kept})
    print(f"{task.name}: {len(cands)} candidates -> {len(kept)} validated variants over {n_covered}/{n_all} tests (k={pool['k']})", flush=True)
    reset_clean(wt)
    return pool


if __name__ == "__main__":
    for a in sys.argv[1:]:
        build(Path(a))
