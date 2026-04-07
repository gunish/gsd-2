#!/usr/bin/env bash
set -euo pipefail

python3 "$(cd "$(dirname "$0")" && pwd)/gsd_milestone_handoff.py" verify --worktree-dir "$PWD"
