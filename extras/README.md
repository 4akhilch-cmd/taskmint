# extras: tasks outside the graded Track-1 set

These packages are not part of the submission's graded tasks (those are the 15 pallets/click tasks in `../tasks/`).
They are kept because they show what the same factory does beyond the track's scope, and they passed the same
gates and the same Harbor validation in Docker (per-task results in `../evidence/validation_matrix.json`).

| Folder | Why it is not graded |
|---|---|
| `humanize-*` (12, one of them a `-wip-fix`) | python-humanize/humanize 4.17.0: a second target repository. Track 1 allows one of click, zod or jsoncpp. Adding the repository was a `RepoConfig` entry plus a repo map for the prompts. |
| `*-wip-fix` (4: 3 click, 1 humanize) | "Finish a colleague's broken draft": the agent starts from the base commit plus a partial, buggy implementation. Track 1 requires tasks to start from an unmodified commit. |

## Hard tier (factory difficulty knobs, measured)

| Folder | How it was made | Harbor (Docker CI) | Blind agent solves |
|---|---|---|---|
| `click-combo-inherited-group-options-and-union-param-type` | `variants compound` of two hard-mode tasks: 52 hidden tests, 416 added lines over 5 modules | nop 0.0, oracle 1.0, 22/22 cheat probes 0.0 | 3/4 at 1.0: Gemini 4 Neon 1.0 twice, Gemini 4 Hydrogen 1.0 once and 0.98 once (missed R7 for an option inherited from a parent of a chained group: a solver bug, spec explicit) |
| `click-union-param-type-wip-fix-3bugs` | `variants buggy-draft --bugs 3`: three independent defects planted in the reference; fixing any one alone still leaves 9+ hidden tests failing | nop 0.0, oracle 1.0, 22/22 cheat probes 0.0 | Gemini 4 Carbon 1.0 |

The compound is clean-base and Track-1-shaped but was built after the graded set was frozen; the 3-bug draft starts
from a modified checkout. Solve records: `../evidence/calibration/{hydrogen-7,hydrogen-10,neon-5,neon-7,carbon-4}.json`; validation:
`../evidence/validation/<task>.json`.

To validate one: `python -m taskmint validate extras/<task>` (needs Docker and Harbor 0.25).
