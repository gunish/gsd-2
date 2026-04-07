# Seqada GSD handoff hardening portable repo

Portable backup of the handoff hardening work done in `cloudsandbox/seqada-2`.

GitHub tracking issue:
- https://github.com/cloudsandbox/seqada-2/issues/75

## What this contains

This repo mirrors the exact seqada-side files changed for the milestone handoff hardening work:

- `.gsd/PROJECT.md`
- `.gsd/KNOWLEDGE.md`
- `scripts/gsd-worktree-bootstrap.sh`
- `scripts/gsd-pre-merge-check.sh`
- `scripts/gsd_milestone_handoff.py`
- `scripts/gsd-verify-current-worktree.sh`
- `scripts/gsd-prepare-current-milestone.sh`
- `scripts/gsd-mark-current-milestone-ready.sh`
- `scripts/patch-gsd-handoff-gate.py`

These files are stored under `seqada-snapshot/` with the same relative paths they should have in the target repo.

## Purpose

Use this backup if the seqada project loses the tracked handoff changes or if you want to re-apply them after a bad reset/rebase.

This repo does **not** include the installed-package patch itself. Instead it includes the repeatable patcher:

- `seqada-snapshot/scripts/patch-gsd-handoff-gate.py`

That patcher modifies the installed `gsd-pi` package locally to add the project-required handoff and activation-recovery behavior:

- pre-dispatch milestone handoff verification
- stale advisory milestone worktree recreation
- activation prepare on freshly recreated milestone worktrees
- planning-phase refresh allowance while `refreshRequired` is still true
- repeated `mark-ready` attempts before execution continues

## Restore into seqada

From this portable repo:

```bash
./restore-into-seqada.sh /path/to/seqada-2/.gsd-integration
```

Example:

```bash
./restore-into-seqada.sh /Users/gunish/Documents/projects/claude/seqada-2/.gsd-integration
```

The restore script copies the mirrored files into the target repo and marks the shell/python scripts executable.

After restore, from the target repo run:

```bash
python3 scripts/patch-gsd-handoff-gate.py
bash scripts/gsd-pre-merge-check.sh
```

## Notes

- This is a local backup repo under `~/Documents/projects/claude/gsd-2/`.
- It is intentionally separate from the seqada project worktree.
- The patcher relies on the current `doctor-proactive` structure inside the installed `gsd-pi`; if upstream changes that file substantially, the patcher may need a small refresh.
