"""Difficulty ladder: per task, how full coding agents and single-shot API models do on the CURRENT instruction.

  python -m taskmint.ladder            # writes evidence/difficulty_ladder.json and the README block between
                                       # <!-- ladder:start --> and <!-- ladder:end -->

Two solver tiers, kept apart because they are not comparable:
  agent        an agent in an IDE (Antigravity) with a shell, the repository and its visible tests, many turns
               (gemini-4-*, claude-*); blind: it sees only instruction.md and the repository
  single-shot  taskmint.selfsolve: an API model given the instruction and the source files the reference patch
               touches, up to 4 rounds against the visible regression suite (gemini-3.5-flash, nemotron-*)
A task "separates" the tiers when agents solve it and single-shot models do not. Every attempt is graded exactly
like a Harbor run (hidden feature tests + full regression suite); attempts made against a since-fixed instruction
are excluded (claims.solve_attempts).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .claims import solve_attempts

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "evidence" / "difficulty_ladder.json"
AGENT = re.compile(r"^(gemini-4-|claude-)")


def tier(model: str) -> str:
    return "agent" if AGENT.match(model) else "single-shot"


def build() -> dict:
    att = solve_attempts()
    tasks = sorted(p.name for p in (ROOT / "tasks").iterdir() if (p / "task.toml").exists())
    rows = {}
    for t in tasks:
        row = {}
        for tr in ("agent", "single-shot"):
            rs = [r for m, r in att.get(t, []) if tier(m) == tr]
            row[tr] = {"attempts": len(rs), "solved": sum(r == 1.0 for r in rs),
                       "mean_reward": round(sum(rs) / len(rs), 3) if rs else None,
                       "models": sorted({m for m, r in att.get(t, []) if tier(m) == tr})}
        a, s = row["agent"], row["single-shot"]
        row["separates"] = bool(a["attempts"] and s["attempts"] and a["solved"] / a["attempts"] >= 0.5
                                and s["solved"] / s["attempts"] < 0.5)
        rows[t] = row
    n_s = [t for t, r in rows.items() if r["single-shot"]["attempts"]]
    return {"tiers": {"agent": "IDE agent, blind, many turns", "single-shot": "taskmint.selfsolve, <= 4 rounds"},
            "tasks": rows,
            "summary": {"tasks": len(rows), "with_single_shot_attempts": len(n_s),
                        "separating": sum(r["separates"] for r in rows.values()),
                        "single_shot_solved": sum(rows[t]["single-shot"]["solved"] for t in n_s),
                        "single_shot_attempts": sum(rows[t]["single-shot"]["attempts"] for t in n_s),
                        "agent_solved": sum(r["agent"]["solved"] for r in rows.values()),
                        "agent_attempts": sum(r["agent"]["attempts"] for r in rows.values())}}


def table(d: dict) -> str:
    def cell(x: dict) -> str:
        if not x["attempts"]:
            return "-"
        return f"{x['solved']}/{x['attempts']} (mean {x['mean_reward']:.2f})"
    lines = ["| Task | Agents: solved (mean reward) | Single-shot models: solved (mean reward) | Separates |",
             "|---|---|---|---|"]
    for t, r in d["tasks"].items():
        lines.append(f"| `{t}` | {cell(r['agent'])} | {cell(r['single-shot'])} | {'yes' if r['separates'] else ''} |")
    s = d["summary"]
    lines.append("")
    lines.append(f"Agents solved {s['agent_solved']}/{s['agent_attempts']} attempts; single-shot models solved "
                 f"{s['single_shot_solved']}/{s['single_shot_attempts']} on the {s['with_single_shot_attempts']} tasks they "
                 f"attempted; {s['separating']} tasks separate the two tiers (agents >= 50%, single-shot < 50%).")
    return "\n".join(lines)


def main() -> int:
    d = build()
    OUT.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    readme = ROOT / "README.md"
    s = readme.read_text(encoding="utf-8")
    block = f"<!-- ladder:start -->\n{table(d)}\n<!-- ladder:end -->"
    if "<!-- ladder:start -->" in s:
        s = re.sub(r"<!-- ladder:start -->.*?<!-- ladder:end -->", lambda _: block, s, flags=re.S)
        readme.write_text(s, encoding="utf-8", newline="\n")
    card = ROOT / "DATASET_CARD.md"
    c = card.read_text(encoding="utf-8")
    sm = d["summary"]
    c2 = re.sub(r"solved \d+/\d+ attempts; single-shot API models (\(`taskmint\.selfsolve`, at most 4 rounds\)) solved \d+/\d+; \d+ of (\d+) tasks",
                lambda m: (f"solved {sm['agent_solved']}/{sm['agent_attempts']} attempts; single-shot API models {m.group(1)} solved "
                           f"{sm['single_shot_solved']}/{sm['single_shot_attempts']}; {sm['separating']} of {m.group(2)} tasks"), c)
    if c2 != c:
        card.write_text(c2, encoding="utf-8", newline="\n")
    print(table(d))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
