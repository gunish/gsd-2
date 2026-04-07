#!/usr/bin/env bash
set -euo pipefail

# Lightweight branch-safety gate for GSD integration merges.
# Product verification remains task/slice/milestone-specific.

git diff --check
python3 -m py_compile scripts/sync-gsd-github.py scripts/gsd_milestone_handoff.py
bash -n scripts/gsd-pre-merge-check.sh
bash -n scripts/gsd-worktree-bootstrap.sh
bash -n scripts/ensure-gsd-integration-worktree.sh
bash -n scripts/gsd-verify-current-worktree.sh
bash -n scripts/gsd-prepare-current-milestone.sh
bash -n scripts/gsd-mark-current-milestone-ready.sh
bash scripts/gsd-verify-current-worktree.sh
