#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

MARKER = "Project-local milestone handoff verifier"

TS_IMPORT_OLD = 'import { existsSync, readFileSync } from "node:fs";\nimport { join } from "node:path";\n'
TS_IMPORT_NEW = 'import { existsSync, readFileSync } from "node:fs";\nimport { spawnSync } from "node:child_process";\nimport { join, sep } from "node:path";\n'
JS_IMPORT_OLD = 'import { existsSync } from "node:fs";\nimport { join } from "node:path";\n'
JS_IMPORT_NEW = 'import { existsSync } from "node:fs";\nimport { spawnSync } from "node:child_process";\nimport { join, sep } from "node:path";\n'

TS_HEADER_OLD = 'export async function preDispatchHealthGate(basePath: string): Promise<PreDispatchHealthResult> {\n  const issues: string[] = [];\n  const fixesApplied: string[] = [];\n'
TS_HEADER_NEW = 'export async function preDispatchHealthGate(basePath: string): Promise<PreDispatchHealthResult> {\n  const issues: string[] = [];\n  const fixesApplied: string[] = [];\n  const worktreeMarker = `${sep}.gsd${sep}worktrees${sep}`;\n  const verifierCandidates = [join(basePath, "scripts", "gsd-verify-current-worktree.sh")];\n  const markerIndex = basePath.indexOf(worktreeMarker);\n  if (markerIndex >= 0) {\n    verifierCandidates.push(join(basePath.slice(0, markerIndex), "scripts", "gsd-verify-current-worktree.sh"));\n  }\n'

JS_HEADER_OLD = 'export async function preDispatchHealthGate(basePath) {\n    const issues = [];\n    const fixesApplied = [];\n'
JS_HEADER_NEW = 'export async function preDispatchHealthGate(basePath) {\n    const issues = [];\n    const fixesApplied = [];\n    const worktreeMarker = `${sep}.gsd${sep}worktrees${sep}`;\n    const verifierCandidates = [join(basePath, "scripts", "gsd-verify-current-worktree.sh")];\n    const markerIndex = basePath.indexOf(worktreeMarker);\n    if (markerIndex >= 0) {\n        verifierCandidates.push(join(basePath.slice(0, markerIndex), "scripts", "gsd-verify-current-worktree.sh"));\n    }\n'

TS_BLOCK_ANCHOR = '  // ── Stale uncommitted changes — auto-snapshot before dispatch ──\n'
TS_BLOCK_INSERT = '  // ── Project-local milestone handoff verifier ──\n  // If the project provides a repo-local worktree freshness verifier, run it\n  // before every dispatch. This blocks auto-mode from continuing on stale\n  // milestone worktrees or queued advisory research that has not been refreshed.\n  try {\n    const verifier = verifierCandidates.find(candidate => existsSync(candidate));\n    if (verifier) {\n      const result = spawnSync("bash", [verifier], {\n        cwd: basePath,\n        encoding: "utf-8",\n      });\n      if (result.status === 0) {\n        fixesApplied.push("verified milestone handoff freshness before dispatch");\n      } else {\n        const detail = [result.stdout?.trim(), result.stderr?.trim()]\n          .filter(Boolean)\n          .join("\\n")\n          .trim();\n        issues.push(\n          detail\n            ? `Milestone handoff verification failed. ${detail}`\n            : "Milestone handoff verification failed. Refresh the active milestone worktree/research before dispatching.",\n        );\n      }\n    }\n  } catch {\n    // Non-fatal — if the verifier itself crashes unexpectedly, the other\n    // health checks still run. Projects that want fail-closed semantics should\n    // make their verifier script return non-zero with diagnostics.\n  }\n\n'

JS_BLOCK_ANCHOR = '    // ── Stale uncommitted changes — auto-snapshot before dispatch ──\n'
JS_BLOCK_INSERT = '    // ── Project-local milestone handoff verifier ──\n    // If the project provides a repo-local worktree freshness verifier, run it\n    // before every dispatch. This blocks auto-mode from continuing on stale\n    // milestone worktrees or queued advisory research that has not been refreshed.\n    try {\n        const verifier = verifierCandidates.find(candidate => existsSync(candidate));\n        if (verifier) {\n            const result = spawnSync("bash", [verifier], {\n                cwd: basePath,\n                encoding: "utf-8",\n            });\n            if (result.status === 0) {\n                fixesApplied.push("verified milestone handoff freshness before dispatch");\n            }\n            else {\n                const detail = [result.stdout?.trim(), result.stderr?.trim()]\n                    .filter(Boolean)\n                    .join("\\n")\n                    .trim();\n                issues.push(detail\n                    ? `Milestone handoff verification failed. ${detail}`\n                    : "Milestone handoff verification failed. Refresh the active milestone worktree/research before dispatching.");\n            }\n        }\n    }\n    catch {\n        // Non-fatal — if the verifier itself crashes unexpectedly, the other\n        // health checks still run. Projects that want fail-closed semantics should\n        // make their verifier script return non-zero with diagnostics.\n    }\n'


def find_gsd_root() -> Path:
    env = os.environ.get("GSD_PI_ROOT")
    if env:
        path = Path(env)
        if path.exists():
            return path

    candidates = []
    try:
        npm_root = subprocess.check_output(["npm", "root", "-g"], text=True).strip()
        if npm_root:
            candidates.append(Path(npm_root) / "gsd-pi")
    except Exception:
        pass

    candidates.extend([
        Path("/opt/homebrew/lib/node_modules/gsd-pi"),
        Path("/usr/local/lib/node_modules/gsd-pi"),
    ])

    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise SystemExit("Could not locate installed gsd-pi. Set GSD_PI_ROOT to the install path.")


def patch_file(path: Path, import_old: str, import_new: str, header_old: str, header_new: str, block_anchor: str, block_insert: str) -> bool:
    text = path.read_text()
    original = text

    if MARKER in text:
        return False

    if import_old in text:
        text = text.replace(import_old, import_new, 1)
    elif import_new not in text:
        raise RuntimeError(f"Import pattern not found in {path}")

    if header_old in text:
        text = text.replace(header_old, header_new, 1)
    elif header_new not in text:
        raise RuntimeError(f"Function header pattern not found in {path}")

    if block_anchor in text:
        text = text.replace(block_anchor, block_insert + block_anchor, 1)
    else:
        raise RuntimeError(f"Insertion anchor not found in {path}")

    if text != original:
        path.write_text(text)
        return True
    return False


def main() -> int:
    root = find_gsd_root()
    targets = [
        (
            root / "src/resources/extensions/gsd/doctor-proactive.ts",
            TS_IMPORT_OLD,
            TS_IMPORT_NEW,
            TS_HEADER_OLD,
            TS_HEADER_NEW,
            TS_BLOCK_ANCHOR,
            TS_BLOCK_INSERT,
        ),
        (
            root / "dist/resources/extensions/gsd/doctor-proactive.js",
            JS_IMPORT_OLD,
            JS_IMPORT_NEW,
            JS_HEADER_OLD,
            JS_HEADER_NEW,
            JS_BLOCK_ANCHOR,
            JS_BLOCK_INSERT,
        ),
    ]

    changed = []
    for args in targets:
        path = args[0]
        if not path.exists():
            raise SystemExit(f"Expected GSD file missing: {path}")
        if patch_file(*args):
            changed.append(str(path))

    if changed:
        print("Patched GSD handoff gate in:")
        for path in changed:
            print(f"- {path}")
    else:
        print("GSD handoff gate patch already present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
