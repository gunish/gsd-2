#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR=${SOURCE_DIR:?SOURCE_DIR is required}
WORKTREE_DIR=${WORKTREE_DIR:?WORKTREE_DIR is required}

link_shared() {
  local rel="$1"
  local src="$SOURCE_DIR/$rel"
  local dst="$WORKTREE_DIR/$rel"

  if [ ! -e "$src" ] && [ ! -L "$src" ]; then
    return 0
  fi

  mkdir -p "$(dirname "$dst")"

  if [ -e "$dst" ] || [ -L "$dst" ]; then
    return 0
  fi

  ln -s "$src" "$dst"
}

link_shared ".env"
link_shared "node_modules"
link_shared "web/node_modules"

PATCH_SCRIPT="$SOURCE_DIR/scripts/patch-gsd-handoff-gate.py"
if [ -f "$PATCH_SCRIPT" ]; then
  python3 "$PATCH_SCRIPT" || true
fi

HANDOFF_SCRIPT="$SOURCE_DIR/scripts/gsd_milestone_handoff.py"
if [ -f "$HANDOFF_SCRIPT" ]; then
  if python3 "$HANDOFF_SCRIPT" init --source-dir "$SOURCE_DIR" --worktree-dir "$WORKTREE_DIR"; then
    python3 "$HANDOFF_SCRIPT" prepare --worktree-dir "$WORKTREE_DIR" || true
  fi
fi

printf 'GSD worktree bootstrapped: %s\n' "$WORKTREE_DIR"
