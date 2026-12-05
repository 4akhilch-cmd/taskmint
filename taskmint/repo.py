"""Target-repository handling: pinned clone, per-task worktrees, test runs, repo map."""

from __future__ import annotations

import ast
import json
import os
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
    python_image: str = "python:3.12-slim"
    pytest_version: str = "9.0.2"


CLICK = RepoConfig(
    name="click",
    url="https://github.com/pallets/click.git",
    base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
    base_ref="8.5.1",
    license="BSD-3-Clause",
    src_dir="src/click",
    tests_dir="tests",
)

REPOS = {"click": CLICK}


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


def test_env(repo: Path, cfg: RepoConfig) -> dict:
    env = dict(os.environ)
    src_root = (repo / cfg.src_dir).parent
    env["PYTHONPATH"] = str(src_root) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTEST_ADDOPTS", None)
    return env


def outcomes(repo: Path, cfg: RepoConfig, targets: list[str], timeout: int = 1200) -> dict[str, str]:
    """Run pytest on `targets` in `repo` (host python, src on PYTHONPATH); return nodeid -> outcome."""
    import tempfile
    fd, name = tempfile.mkstemp(prefix=".outcomes-", suffix=".json", dir=repo.parent)
    os.close(fd)
    out = Path(name)
    out.unlink()  # the test process creates it; absence means the run produced nothing
    sh([sys.executable, str(GRADER_PATH), "outcomes", "--repo", str(repo), "--out", str(out), *targets],
       cwd=repo, env=test_env(repo, cfg), timeout=timeout, check=False)
    if not out.exists():
        return {}
    data = json.loads(out.read_text())
    out.unlink(missing_ok=True)
    return data["outcomes"]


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


def read_files(repo: Path, rels: list[str], max_chars: int = 160000) -> str:
    chunks = []
    total = 0
    for rel in rels:
        p = repo / rel
        if not p.exists() or not p.is_file():
            continue
        body = p.read_text(encoding="utf-8")
        block = f"===== FILE: {rel} =====\n{body}\n"
        if total + len(block) > max_chars:
            break
        chunks.append(block)
        total += len(block)
    return "".join(chunks)
