"""Target-repository handling: pinned clone, per-task worktrees, test runs, repo map."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import grader

GRADER_PATH = Path(grader.__file__).resolve()


@dataclass(frozen=True)
class RepoConfig:
    name: str  # short id, e.g. "click"
    url: str
    base_commit: str  # full 40-char hash
    base_ref: str  # human label, e.g. "8.5.1"
    license: str
    src_dir: str  # package source dir relative to repo root
    tests_dir: str
    upstream_branch: str = "main"
    python_image: str = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
    pytest_version: str = "9.0.2"
    slug: str = ""             # "pallets/click"
    package: str = ""          # import name, e.g. "click"
    test_deps: tuple = ()      # extra pinned test requirements installed in the image (and expected on the host)
    prepare: tuple = ()        # (relative path, content) files a source checkout needs (e.g. a generated _version.py)
    docker_env: tuple = ()     # (name, value) ENV lines for the image


CLICK = RepoConfig(
    name="click",
    url="https://github.com/pallets/click.git",
    base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
    base_ref="8.5.1",
    license="BSD-3-Clause",
    src_dir="src/click",
    tests_dir="tests",
    slug="pallets/click",
    package="click",
)

# A second, unrelated target: a formatting library (numbers, sizes, times, lists) instead of a CLI toolkit.
HUMANIZE = RepoConfig(
    name="humanize",
    url="https://github.com/python-humanize/humanize.git",
    base_commit="a95004512dde4e8f0269946bb4af754382347441",
    base_ref="4.17.0",
    license="MIT",
    src_dir="src/humanize",
    tests_dir="tests",
    slug="python-humanize/humanize",
    package="humanize",
    test_deps=("freezegun==1.5.1",),
    # hatch-vcs writes _version.py at install time; a plain source checkout needs it to import
    prepare=(("src/humanize/_version.py",
              '__version__ = version = "4.17.0"\n__version_tuple__ = version_tuple = (4, 17, 0)\n'),),
    docker_env=(("SETUPTOOLS_SCM_PRETEND_VERSION", "4.17.0"),),
)

REPOS = {"click": CLICK, "humanize": HUMANIZE}


def repo_for_task(task: Path) -> RepoConfig:
    """The target repository of a task package (task.toml [metadata] repo_url)."""
    m = re.search(r'^repo_url = "(.*)"', (Path(task) / "task.toml").read_text(encoding="utf-8"), re.M)
    url = m.group(1) if m else CLICK.url
    return next((c for c in REPOS.values() if c.url == url), CLICK)


def sh(cmd: list[str], cwd: Path | None = None, check: bool = True, timeout: int | None = None,
       env: dict | None = None, input: str | None = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                          env=env, input=input, encoding="utf-8", errors="replace")
    if check and proc.returncode != 0:
        raise RuntimeError(f"command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}")
    return proc


def git(args: list[str], cwd: Path, check: bool = True, input: str | None = None) -> str:
    return sh(["git", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", *args], cwd=cwd, check=check, input=input).stdout


def ensure_base(cfg: RepoConfig, work: Path) -> Path:
    """Clone the target repo once and check out the pinned base commit (detached)."""
    base = (work / f"{cfg.name}-base").resolve()
    if not (base / ".git").exists():
        base.parent.mkdir(parents=True, exist_ok=True)
        sh(["git", "-c", "core.autocrlf=false", "clone", "-q", cfg.url, str(base)], timeout=900)
    git(["config", "core.autocrlf", "false"], base)
    git(["fetch", "-q", "origin", cfg.upstream_branch, "--tags"], base, check=False)
    git(["checkout", "-q", "--detach", cfg.base_commit], base)
    head = git(["rev-parse", "HEAD"], base).strip()
    assert head == cfg.base_commit, (head, cfg.base_commit)
    return base


def upstream_head(cfg: RepoConfig, base: Path) -> str:
    return git(["rev-parse", f"origin/{cfg.upstream_branch}"], base).strip()


import threading
_WT_LOCK = threading.Lock()


def make_worktree(base: Path, dest: Path, commit: str) -> Path:
    with _WT_LOCK:
        return _make_worktree(base, dest, commit)


def _make_worktree(base: Path, dest: Path, commit: str) -> Path:
    """Fresh, clean working copy of `commit` at `dest` (git worktree, detached)."""
    dest, base = dest.resolve(), base.resolve()
    if dest.exists():
        git(["worktree", "remove", "--force", str(dest)], base, check=False)
        shutil.rmtree(dest, ignore_errors=True)
    git(["worktree", "prune"], base, check=False)
    dest.parent.mkdir(parents=True, exist_ok=True)
    git(["worktree", "add", "-q", "--detach", str(dest), commit], base)
    return dest


def apply_patch(repo: Path, patch: str, reverse: bool = False) -> None:
    """Apply a unified diff. Written to a temp file in binary mode: piping text through
    subprocess on Windows converts LF to CRLF and corrupts the patch."""
    import tempfile
    fd, tmp = tempfile.mkstemp(suffix=".patch")
    with os.fdopen(fd, "wb") as fh:
        fh.write(patch.replace(chr(13) + chr(10), chr(10)).encode("utf-8"))
    try:
        git(["apply", "--whitespace=nowarn", *(["-R"] if reverse else []), tmp], repo)
    finally:
        os.unlink(tmp)


def diff(repo: Path, paths: list[str] | None = None) -> str:
    git(["add", "-A", "-N"], repo)
    return git(["diff", "--no-color", "--no-ext-diff", "HEAD", "--", *(paths or ["."])], repo)


def reset_clean(repo: Path) -> None:
    git(["reset", "-q", "--hard", "HEAD"], repo)
    git(["clean", "-qfdx", "-e", ".venv"], repo)


def prepare_checkout(repo: Path, cfg: RepoConfig) -> None:
    for rel, text in cfg.prepare:
        p = repo / rel
        if not p.exists():
            p.write_text(text, encoding="utf-8", newline="\n")


def test_env(repo: Path, cfg: RepoConfig) -> dict:
    prepare_checkout(repo, cfg)  # called before every test run, so also after reset_clean
    env = dict(os.environ)
    src_root = (repo / cfg.src_dir).parent
    env["PYTHONPATH"] = str(src_root) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTEST_ADDOPTS", None)
    return env


def outcomes(repo: Path, cfg: RepoConfig, targets: list[str], timeout: int = 1200) -> dict[str, str]:
    """Run pytest on `targets` in `repo` (host python, src on PYTHONPATH); return nodeid -> outcome."""
    return _outcomes(repo, cfg, targets, timeout)


def outcomes_obs(repo: Path, cfg: RepoConfig, targets: list[str], timeout: int = 1200) -> tuple[dict, dict]:
    """Like outcomes(), for sealed tests: also return the recorded observations (nodeid -> [[site, values]])."""
    data = _outcomes(repo, cfg, targets, timeout, raw=True)
    return data.get("outcomes", {}), data.get("obs", {})


def _outcomes(repo: Path, cfg: RepoConfig, targets: list[str], timeout: int, raw: bool = False):
    import tempfile
    fd, name = tempfile.mkstemp(prefix=".outcomes-", suffix=".json", dir=repo.parent)
    os.close(fd)
    out = Path(name)
    out.unlink()  # the test process creates it; absence means the run produced nothing
    sh([sys.executable, str(GRADER_PATH), "outcomes", "--repo", str(repo), "--out", str(out),
        *(["--obs"] if raw else []), *targets],
       cwd=repo, env=test_env(repo, cfg), timeout=timeout, check=False)
    if not out.exists():
        return {}
    data = json.loads(out.read_text())
    out.unlink(missing_ok=True)
    return data if raw else data["outcomes"]


def run_tests_cmd(repo: Path, cfg: RepoConfig, targets: list[str]) -> list[str]:
    return [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "--rootdir", str(repo), *targets]


# ----------------------------------------------------------------------------- repo map

def repo_map(repo: Path, cfg: RepoConfig, max_chars: int = 18000) -> str:
    """A compact outline of the package: modules, public classes/functions and their
    signatures. Used to ground feature ideation in the real code base."""
    src = repo / cfg.src_dir
    lines: list[str] = []
    for py in sorted(src.rglob("*.py")):
        rel = py.relative_to(repo).as_posix()
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        n_lines = len(py.read_text(encoding="utf-8").splitlines())
        lines.append(f"## {rel} ({n_lines} lines)")
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                bases = ", ".join(ast.unparse(b) for b in node.bases)
                lines.append(f"class {node.name}({bases})")
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and (
                        not item.name.startswith("_") or item.name == "__init__"
                    ):
                        lines.append(f"    def {item.name}({_short_args(item)})")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                lines.append(f"def {node.name}({_short_args(node)})")
    text = "\n".join(lines)
    return text[:max_chars]


def _short_args(fn: ast.FunctionDef) -> str:
    names = [a.arg for a in fn.args.posonlyargs + fn.args.args]
    if fn.args.vararg:
        names.append("*" + fn.args.vararg.arg)
    names += [a.arg for a in fn.args.kwonlyargs]
    if fn.args.kwarg:
        names.append("**" + fn.args.kwarg.arg)
    s = ", ".join(names)
    return s if len(s) < 140 else s[:137] + "..."


def read_files(repo: Path, rels: list[str], max_chars: int = 160000, focus: str = "") -> str:
    """Source files for a prompt, within a character budget.

    Files that fit are shown whole. A file that does not fit is never dropped (an earlier version
    silently skipped it, so every feature in click's 149 KB core.py was implemented blind): it is
    shown as a skeleton, every module-level statement, class body and def line, with the bodies of
    the functions most relevant to `focus` filled in until the budget is used. Shown text is
    verbatim, so it can be copied into search/replace edits.
    """
    files = []
    for rel in rels:
        p = repo / rel
        if p.exists() and p.is_file():
            files.append((rel, p.read_text(encoding="utf-8")))
    whole = [f"===== FILE: {rel} =====\n{body}\n" for rel, body in files]
    if sum(map(len, whole)) <= max_chars:
        return "".join(whole)
    # smallest files whole first; the rest focused into what is left of the budget
    order = sorted(range(len(files)), key=lambda i: len(whole[i]))
    out: dict[int, str] = {}
    left = max_chars
    big = []
    for i in order:
        reserve = min(20000, max_chars // (2 * len(files)))  # kept for each larger file still to place
        if len(whole[i]) <= left - reserve * (len(files) - len(out) - 1):
            out[i] = whole[i]
            left -= len(whole[i])
        else:
            big.append(i)
    for n, i in enumerate(big):
        share = left // (len(big) - n)
        rel, body = files[i]
        out[i] = focused_view(rel, body, share, focus)
        left -= len(out[i])
    return "".join(out[i] for i in range(len(files)))


def _focus_terms(focus: str) -> set[str]:
    terms = set()
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", focus):
        terms.add(w.lower())
        terms.update(p.lower() for p in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", w) if len(p) > 3)
    return terms - {"self", "none", "true", "false", "return", "click", "with", "that", "this", "must", "when",
                    "from", "should", "test", "tests", "value", "values", "string"}


def focused_view(rel: str, body: str, budget: int, focus: str) -> str:
    """Skeleton of a Python file plus the most relevant function bodies, at most ~budget chars."""
    lines = body.splitlines(keepends=True)
    try:
        tree = ast.parse(body)
    except SyntaxError:
        return f"===== FILE: {rel} (first {budget} chars) =====\n{body[:budget]}\n"
    funcs = []  # (start_idx, body_start_idx, end_idx, qualname, node)

    def collect(nodes, prefix):
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
                start = min([d.lineno for d in node.decorator_list] + [node.lineno]) - 1
                first = node.body[0]
                bstart = (min([d.lineno for d in getattr(first, "decorator_list", [])] + [first.lineno]) - 1)
                funcs.append((start, bstart, node.end_lineno, prefix + node.name))
            elif isinstance(node, ast.ClassDef):
                collect(node.body, prefix + node.name + ".")

    collect(tree.body, "")
    terms = _focus_terms(focus)

    def score(f):
        start, _, end, name = f
        text = "".join(lines[start:end]).lower()
        s = sum(5 for t in terms if t in name.lower()) + sum(min(text.count(t), 3) for t in terms)
        return s / (1 + (end - start) / 400)  # prefer focused hits over huge functions

    hidden = {f[3]: f for f in funcs}
    compact = False  # True: a hidden function disappears entirely (one comment line), for very large files

    def render() -> str:
        keep = [True] * len(lines)
        stubs: dict[int, str] = {}
        for start, bstart, end, name in hidden.values():
            if bstart >= end:
                continue
            first = start if compact else bstart
            for k in range(first, end):
                keep[k] = False
            indent = re.match(r"\s*", lines[first]).group(0)
            stubs[first] = (f"{indent}# def {name.split('.')[-1]}(...) omitted (lines {start + 1}-{end})\n" if compact
                            else f"{indent}...  # body omitted (lines {bstart + 1}-{end}); not editable as shown\n")
        out = []
        for k, line in enumerate(lines):
            if k in stubs:
                out.append(stubs[k])
            if keep[k]:
                out.append(line)
        if not compact:
            return "".join(out)
        # fold runs of omitted functions (and the blank lines between them) into one summary line
        folded, run = [], []

        def flush():
            stubs_in = [l for l in run if l.strip()]
            if len(stubs_in) <= 2:
                folded.extend(run)
            else:
                indent = re.match(r"\s*", stubs_in[0]).group(0)
                names = [re.search(r"def (\w+)", l).group(1) for l in stubs_in]
                lo = re.search(r"lines (\d+)-", stubs_in[0]).group(1)
                hi = re.search(r"-(\d+)\)", stubs_in[-1]).group(1)
                shown = ", ".join(names[:12]) + (f" and {len(names) - 12} more" if len(names) > 12 else "")
                folded.append(f"{indent}# {len(names)} functions omitted (lines {lo}-{hi}): {shown}\n\n")
            run.clear()

        for l in out:
            if (" omitted (lines " in l and l.lstrip().startswith("# def ")) or (run and not l.strip()):
                run.append(l)
            else:
                flush()
                folded.append(l)
        flush()
        return "".join(folded)

    # nested functions are inside their parent's body: only top-level bodies are toggled
    nested = {f[3] for f in funcs for g in funcs if g is not f and g[1] <= f[0] and f[2] <= g[2]}
    for n in nested:
        hidden.pop(n, None)
    text = render()
    if len(text) > budget * 0.6:
        compact = True
        text = render()
    for f in sorted((hidden[n] for n in list(hidden)), key=score, reverse=True):
        if score(f) <= 0:
            break
        size = sum(len(l) for l in lines[f[1]:f[2]])
        if len(text) + size > budget:
            continue
        hidden.pop(f[3])
        text = render()
    head = (f"===== FILE: {rel} (large file: shown as a skeleton with the most relevant function bodies; "
            f"omitted bodies are marked; to change an omitted function, replace its whole def line(s) "
            f"or add new code next to shown text) =====\n")
    return head + text + "\n"


def reference_patch(task: Path) -> str:
    """The reference implementation as a diff from the clean base commit.

    Usually solution/solution.patch. A task that starts from a work-in-progress state (variant_kind =
    "buggy_draft") builds its image from base + environment/start.patch; its solution.patch then goes from that
    state to the reference, and solution/from_base.patch is the whole reference diff from base."""
    full = Path(task) / "solution" / "from_base.patch"
    return (full if full.exists() else Path(task) / "solution" / "solution.patch").read_text(encoding="utf-8")


def start_patch(task: Path) -> str:
    """What the task's image adds to the base commit before the agent starts ('' for a greenfield task)."""
    p = Path(task) / "environment" / "start.patch"
    return p.read_text(encoding="utf-8") if p.exists() else ""
