#!/usr/bin/env bash
set -euo pipefail

TARGET_REPO=${1:-}
if [ -z "$TARGET_REPO" ]; then
  echo "Usage: $0 /absolute/path/to/target-repo" >&2
  exit 1
fi

if [ ! -d "$TARGET_REPO" ]; then
  echo "Target repo does not exist: $TARGET_REPO" >&2
  exit 1
fi

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
SNAPSHOT_DIR="$SCRIPT_DIR/seqada-snapshot"

if [ ! -d "$SNAPSHOT_DIR" ]; then
  echo "Snapshot directory missing: $SNAPSHOT_DIR" >&2
  exit 1
fi

mkdir -p "$TARGET_REPO/.gsd" "$TARGET_REPO/scripts"

cp "$SNAPSHOT_DIR/.gsd/PROJECT.md" "$TARGET_REPO/.gsd/PROJECT.md"
cp "$SNAPSHOT_DIR/.gsd/KNOWLEDGE.md" "$TARGET_REPO/.gsd/KNOWLEDGE.md"
cp "$SNAPSHOT_DIR/scripts/gsd-worktree-bootstrap.sh" "$TARGET_REPO/scripts/gsd-worktree-bootstrap.sh"
cp "$SNAPSHOT_DIR/scripts/gsd-pre-merge-check.sh" "$TARGET_REPO/scripts/gsd-pre-merge-check.sh"
cp "$SNAPSHOT_DIR/scripts/gsd_milestone_handoff.py" "$TARGET_REPO/scripts/gsd_milestone_handoff.py"
cp "$SNAPSHOT_DIR/scripts/gsd-verify-current-worktree.sh" "$TARGET_REPO/scripts/gsd-verify-current-worktree.sh"
cp "$SNAPSHOT_DIR/scripts/gsd-prepare-current-milestone.sh" "$TARGET_REPO/scripts/gsd-prepare-current-milestone.sh"
cp "$SNAPSHOT_DIR/scripts/gsd-mark-current-milestone-ready.sh" "$TARGET_REPO/scripts/gsd-mark-current-milestone-ready.sh"
cp "$SNAPSHOT_DIR/scripts/patch-gsd-handoff-gate.py" "$TARGET_REPO/scripts/patch-gsd-handoff-gate.py"

chmod +x \
  "$TARGET_REPO/scripts/gsd-worktree-bootstrap.sh" \
  "$TARGET_REPO/scripts/gsd-pre-merge-check.sh" \
  "$TARGET_REPO/scripts/gsd_milestone_handoff.py" \
  "$TARGET_REPO/scripts/gsd-verify-current-worktree.sh" \
  "$TARGET_REPO/scripts/gsd-prepare-current-milestone.sh" \
  "$TARGET_REPO/scripts/gsd-mark-current-milestone-ready.sh" \
  "$TARGET_REPO/scripts/patch-gsd-handoff-gate.py"

echo "Restored seqada handoff hardening files into: $TARGET_REPO"
echo "Next:"
echo "  cd $TARGET_REPO"
echo "  python3 scripts/patch-gsd-handoff-gate.py"
echo "  bash scripts/gsd-pre-merge-check.sh"
