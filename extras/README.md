# extras: tasks outside the graded Track-1 set

These packages are not part of the submission's graded tasks (those are the 15 pallets/click tasks in `../tasks/`).
They are kept because they show what the same factory does beyond the track's scope, and they passed the same
gates and the same Harbor validation in Docker (per-task results in `../evidence/validation_matrix.json`).

| Folder | Why it is not graded |
|---|---|
| `humanize-*` (12, one of them a `-wip-fix`) | python-humanize/humanize 4.17.0: a second target repository. Track 1 allows one of click, zod or jsoncpp. Adding the repository was a `RepoConfig` entry plus a repo map for the prompts. |
| `*-wip-fix` (3: 2 click, 1 humanize) | "Finish a colleague's broken draft": the agent starts from the base commit plus a partial, buggy implementation. Track 1 requires tasks to start from an unmodified commit. |

To validate one: `python -m taskmint validate extras/<task>` (needs Docker and Harbor 0.25).
