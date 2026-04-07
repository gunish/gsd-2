#!/usr/bin/env python3
from __future__ import annotations

import os
import subprocess
from pathlib import Path


def find_gsd_root() -> Path:
    env = os.environ.get("GSD_PI_ROOT")
    if env:
        path = Path(env)
        if path.exists():
            return path

    candidates: list[Path] = []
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


def apply_replacements(path: Path, replacements: list[tuple[str, str]]) -> bool:
    text = path.read_text()
    original = text
    for old, new in replacements:
        if new in text:
            continue
        if old not in text:
            raise RuntimeError(f"Expected patch anchor not found in {path}: {old[:120]!r}")
        text = text.replace(old, new, 1)
    if text != original:
        path.write_text(text)
        return True
    return False


DOCTOR_TS = [
    (
        'import { existsSync, readFileSync } from "node:fs";\nimport { join } from "node:path";\n',
        'import { existsSync, readFileSync } from "node:fs";\nimport { spawnSync } from "node:child_process";\nimport { join, sep } from "node:path";\n',
    ),
    (
        'export async function preDispatchHealthGate(basePath: string): Promise<PreDispatchHealthResult> {\n  const issues: string[] = [];\n  const fixesApplied: string[] = [];\n',
        'export async function preDispatchHealthGate(basePath: string): Promise<PreDispatchHealthResult> {\n  const issues: string[] = [];\n  const fixesApplied: string[] = [];\n  const worktreeMarker = `${sep}.gsd${sep}worktrees${sep}`;\n  const verifierCandidates = [join(basePath, "scripts", "gsd-verify-current-worktree.sh")];\n  const markerIndex = basePath.indexOf(worktreeMarker);\n  if (markerIndex >= 0) {\n    verifierCandidates.push(join(basePath.slice(0, markerIndex), "scripts", "gsd-verify-current-worktree.sh"));\n  }\n',
    ),
    (
        '  // ── Stale uncommitted changes — auto-snapshot before dispatch ──\n',
        '  // ── Project-local milestone handoff verifier ──\n  // If the project provides a repo-local worktree freshness verifier, run it\n  // before every dispatch. This blocks auto-mode from continuing on stale\n  // milestone worktrees or queued advisory research that has not been refreshed.\n  try {\n    const verifier = verifierCandidates.find(candidate => existsSync(candidate));\n    if (verifier) {\n      const result = spawnSync("bash", [verifier], {\n        cwd: basePath,\n        encoding: "utf-8",\n      });\n      if (result.status === 0) {\n        fixesApplied.push("verified milestone handoff freshness before dispatch");\n      } else {\n        const detail = [result.stdout?.trim(), result.stderr?.trim()]\n          .filter(Boolean)\n          .join("\\n")\n          .trim();\n        issues.push(\n          detail\n            ? `Milestone handoff verification failed. ${detail}`\n            : "Milestone handoff verification failed. Refresh the active milestone worktree/research before dispatching.",\n        );\n      }\n    }\n  } catch {\n    // Non-fatal — if the verifier itself crashes unexpectedly, the other\n    // health checks still run. Projects that want fail-closed semantics should\n    // make their verifier script return non-zero with diagnostics.\n  }\n\n  // ── Stale uncommitted changes — auto-snapshot before dispatch ──\n',
    ),
]

DOCTOR_JS = [
    (
        'import { existsSync } from "node:fs";\nimport { join } from "node:path";\n',
        'import { existsSync } from "node:fs";\nimport { spawnSync } from "node:child_process";\nimport { join, sep } from "node:path";\n',
    ),
    (
        'export async function preDispatchHealthGate(basePath) {\n    const issues = [];\n    const fixesApplied = [];\n',
        'export async function preDispatchHealthGate(basePath) {\n    const issues = [];\n    const fixesApplied = [];\n    const worktreeMarker = `${sep}.gsd${sep}worktrees${sep}`;\n    const verifierCandidates = [join(basePath, "scripts", "gsd-verify-current-worktree.sh")];\n    const markerIndex = basePath.indexOf(worktreeMarker);\n    if (markerIndex >= 0) {\n        verifierCandidates.push(join(basePath.slice(0, markerIndex), "scripts", "gsd-verify-current-worktree.sh"));\n    }\n',
    ),
    (
        '    // ── Stale uncommitted changes — auto-snapshot before dispatch ──\n',
        '    // ── Project-local milestone handoff verifier ──\n    // If the project provides a repo-local worktree freshness verifier, run it\n    // before every dispatch. This blocks auto-mode from continuing on stale\n    // milestone worktrees or queued advisory research that has not been refreshed.\n    try {\n        const verifier = verifierCandidates.find(candidate => existsSync(candidate));\n        if (verifier) {\n            const result = spawnSync("bash", [verifier], {\n                cwd: basePath,\n                encoding: "utf-8",\n            });\n            if (result.status === 0) {\n                fixesApplied.push("verified milestone handoff freshness before dispatch");\n            }\n            else {\n                const detail = [result.stdout?.trim(), result.stderr?.trim()]\n                    .filter(Boolean)\n                    .join("\\n")\n                    .trim();\n                issues.push(detail\n                    ? `Milestone handoff verification failed. ${detail}`\n                    : "Milestone handoff verification failed. Refresh the active milestone worktree/research before dispatching.");\n            }\n        }\n    }\n    catch {\n        // Non-fatal — if the verifier itself crashes unexpectedly, the other\n        // health checks still run. Projects that want fail-closed semantics should\n        // make their verifier script return non-zero with diagnostics.\n    }\n    // ── Stale uncommitted changes — auto-snapshot before dispatch ──\n',
    ),
]

WORKTREE_RESOLVER_TS = [
    (
        '  // ── Exit Milestone ─────────────────────────────────────────────────────\n',
        '  /**\n   * Discard an existing milestone worktree/branch and recreate it fresh from\n   * the current integration head. Used for stale queued/advisory worktrees that\n   * should never be trusted for execution.\n   *\n   * Unlike exitMilestone(), this does NOT auto-commit before teardown.\n   */\n  recreateMilestone(milestoneId: string, ctx: NotifyCtx): void {\n    this.validateMilestoneId(milestoneId);\n\n    if (!this.deps.shouldUseWorktreeIsolation()) return;\n\n    const basePath = this.s.originalBasePath || this.s.basePath;\n    debugLog("WorktreeResolver", {\n      action: "recreateMilestone",\n      milestoneId,\n      basePath,\n    });\n\n    try {\n      const existingPath = this.deps.getAutoWorktreePath(basePath, milestoneId);\n      if (existingPath) {\n        try {\n          this.deps.teardownAutoWorktree(basePath, milestoneId);\n        } catch (err) {\n          const msg = err instanceof Error ? err.message : String(err);\n          ctx.notify(\n            `Failed tearing down stale worktree for ${milestoneId}: ${msg}`,\n            "warning",\n          );\n        }\n      }\n\n      this.restoreToProjectRoot();\n      this.enterMilestone(milestoneId, ctx);\n    } catch (err) {\n      const msg = err instanceof Error ? err.message : String(err);\n      debugLog("WorktreeResolver", {\n        action: "recreateMilestone",\n        milestoneId,\n        result: "error",\n        error: msg,\n      });\n      ctx.notify(\n        `Auto-worktree recreation for ${milestoneId} failed: ${msg}`,\n        "warning",\n      );\n    }\n  }\n\n  // ── Exit Milestone ─────────────────────────────────────────────────────\n',
    ),
]

WORKTREE_RESOLVER_JS = [
    (
        '    // ── Exit Milestone ─────────────────────────────────────────────────────\n',
        '    /**\n     * Discard an existing milestone worktree/branch and recreate it fresh from\n     * the current integration head. Used for stale queued/advisory worktrees that\n     * should never be trusted for execution.\n     *\n     * Unlike exitMilestone(), this does NOT auto-commit before teardown.\n     */\n    recreateMilestone(milestoneId, ctx) {\n        this.validateMilestoneId(milestoneId);\n        if (!this.deps.shouldUseWorktreeIsolation())\n            return;\n        const basePath = this.s.originalBasePath || this.s.basePath;\n        debugLog("WorktreeResolver", {\n            action: "recreateMilestone",\n            milestoneId,\n            basePath,\n        });\n        try {\n            const existingPath = this.deps.getAutoWorktreePath(basePath, milestoneId);\n            if (existingPath) {\n                try {\n                    this.deps.teardownAutoWorktree(basePath, milestoneId);\n                }\n                catch (err) {\n                    const msg = err instanceof Error ? err.message : String(err);\n                    ctx.notify(`Failed tearing down stale worktree for ${milestoneId}: ${msg}`, "warning");\n                }\n            }\n            this.restoreToProjectRoot();\n            this.enterMilestone(milestoneId, ctx);\n        }\n        catch (err) {\n            const msg = err instanceof Error ? err.message : String(err);\n            debugLog("WorktreeResolver", {\n                action: "recreateMilestone",\n                milestoneId,\n                result: "error",\n                error: msg,\n            });\n            ctx.notify(`Auto-worktree recreation for ${milestoneId} failed: ${msg}`, "warning");\n        }\n    }\n    // ── Exit Milestone ─────────────────────────────────────────────────────\n',
    ),
]

AUTO_PHASES_TS = [
    (
        'import { join, basename, dirname, parse as parsePath } from "node:path";\nimport { existsSync, cpSync, readdirSync } from "node:fs";\n',
        'import { join, basename, dirname, parse as parsePath } from "node:path";\nimport { existsSync, cpSync, readdirSync } from "node:fs";\nimport { spawnSync } from "node:child_process";\n',
    ),
    (
        'export function _resolveDispatchGuardBasePath(\n  s: Pick<AutoSession, "originalBasePath" | "basePath">,\n): string {\n  return s.originalBasePath || s.basePath;\n}\n\n/**\n * Generate and write an HTML milestone report snapshot.\n * Extracted from the milestone-transition block in autoLoop.\n */\n',
        'export function _resolveDispatchGuardBasePath(\n  s: Pick<AutoSession, "originalBasePath" | "basePath">,\n): string {\n  return s.originalBasePath || s.basePath;\n}\n\ninterface HandoffStatus {\n  ok: boolean;\n  applicable: boolean;\n  status: string;\n  message: string;\n  milestoneId: string | null;\n  safeAutoRecreate?: boolean;\n  canAutoRefresh?: boolean;\n}\n\nconst PLANNING_REFRESH_PHASES = new Set(["needs-discussion", "pre-planning", "planning"]);\n\nfunction resolveHandoffScriptPath(s: Pick<AutoSession, "basePath" | "originalBasePath">): string | null {\n  const candidates = [\n    join(s.basePath, "scripts", "gsd_milestone_handoff.py"),\n    join(s.originalBasePath || s.basePath, "scripts", "gsd_milestone_handoff.py"),\n  ];\n  for (const candidate of candidates) {\n    if (existsSync(candidate)) return candidate;\n  }\n  return null;\n}\n\nfunction runHandoffCommand(scriptPath: string, worktreeDir: string, args: string[]): {\n  ok: boolean;\n  stdout: string;\n  stderr: string;\n  exitCode: number | null;\n} {\n  const result = spawnSync("python3", [scriptPath, ...args, "--worktree-dir", worktreeDir], {\n    cwd: worktreeDir,\n    encoding: "utf-8",\n  });\n  return {\n    ok: result.status === 0,\n    stdout: result.stdout?.trim() ?? "",\n    stderr: result.stderr?.trim() ?? "",\n    exitCode: result.status,\n  };\n}\n\nfunction readHandoffStatus(s: Pick<AutoSession, "basePath" | "originalBasePath">): HandoffStatus | null {\n  const scriptPath = resolveHandoffScriptPath(s);\n  if (!scriptPath) return null;\n  const result = runHandoffCommand(scriptPath, s.basePath, ["status", "--json"]);\n  const payload = [result.stdout, result.stderr].filter(Boolean).join("\\n").trim();\n  if (!payload) return null;\n  try {\n    return JSON.parse(payload) as HandoffStatus;\n  } catch {\n    return null;\n  }\n}\n\nasync function maybeAutoHealMilestoneHandoff(\n  ic: IterationContext,\n  state: GSDState,\n): Promise<{ state: GSDState; skipHealthGate: boolean }> {\n  const { ctx, s, deps, prefs } = ic;\n  if (!deps.isInAutoWorktree(s.basePath) || !state.activeMilestone) {\n    return { state, skipHealthGate: false };\n  }\n\n  const scriptPath = resolveHandoffScriptPath(s);\n  if (!scriptPath) return { state, skipHealthGate: false };\n\n  let handoff = readHandoffStatus(s);\n  if (!handoff || handoff.ok || !handoff.applicable) {\n    return { state, skipHealthGate: false };\n  }\n\n  const milestoneId = state.activeMilestone.id;\n  const notify = ctx.ui.notify.bind(ctx.ui);\n\n  if (handoff.safeAutoRecreate && s.originalBasePath) {\n    notify(\n      `Pre-dispatch: recreating stale advisory worktree for ${milestoneId} before activation refresh.`,\n      "warning",\n    );\n    deps.resolver.recreateMilestone(milestoneId, { notify });\n\n    let handoffAfterRecreate = readHandoffStatus(s);\n    if (handoffAfterRecreate && handoffAfterRecreate.status === "state-missing") {\n      const initResult = runHandoffCommand(scriptPath, s.basePath, [\n        "init",\n        "--source-dir",\n        s.originalBasePath || s.basePath,\n      ]);\n      if (initResult.ok && initResult.stdout) {\n        notify(initResult.stdout, "info");\n      }\n      handoffAfterRecreate = readHandoffStatus(s);\n    }\n\n    const prepareResult = runHandoffCommand(scriptPath, s.basePath, ["prepare"]);\n    if (prepareResult.ok && prepareResult.stdout) {\n      notify(prepareResult.stdout, "info");\n    }\n\n    deps.invalidateAllCaches();\n    state = await deps.deriveState(s.basePath);\n    deps.syncCmuxSidebar(prefs, state);\n    handoff = readHandoffStatus(s);\n  }\n\n  if (handoff && !handoff.ok && handoff.status === "refresh-required") {\n    const markReadyResult = runHandoffCommand(scriptPath, s.basePath, ["mark-ready"]);\n    if (markReadyResult.ok) {\n      if (markReadyResult.stdout) notify(markReadyResult.stdout, "info");\n      deps.invalidateAllCaches();\n      state = await deps.deriveState(s.basePath);\n      deps.syncCmuxSidebar(prefs, state);\n      return { state, skipHealthGate: false };\n    }\n\n    if (PLANNING_REFRESH_PHASES.has(state.phase)) {\n      notify(\n        `Pre-dispatch: ${milestoneId} still needs activation refresh. Allowing ${state.phase} work so auto-mode can regenerate milestone research and plan files before execution.`,\n        "info",\n      );\n      return { state, skipHealthGate: true };\n    }\n  }\n\n  return { state, skipHealthGate: false };\n}\n\n/**\n * Generate and write an HTML milestone report snapshot.\n * Extracted from the milestone-transition block in autoLoop.\n */\n',
    ),
    (
        '  deps.invalidateAllCaches();\n  s.lastPromptCharCount = undefined;\n  s.lastBaselineCharCount = undefined;\n\n  // Pre-dispatch health gate\n  try {\n    const healthGate = await deps.preDispatchHealthGate(s.basePath);\n    if (healthGate.fixesApplied.length > 0) {\n      ctx.ui.notify(\n        `Pre-dispatch: ${healthGate.fixesApplied.join(", ")}`,\n        "info",\n      );\n    }\n    if (!healthGate.proceed) {\n      ctx.ui.notify(\n        healthGate.reason || "Pre-dispatch health check failed — run /gsd doctor for details.",\n        "error",\n      );\n      await deps.pauseAuto(ctx, pi);\n      debugLog("autoLoop", { phase: "exit", reason: "health-gate-failed" });\n      return { action: "break", reason: "health-gate-failed" };\n    }\n  } catch (e) {\n    logWarning("engine", "Pre-dispatch health gate threw unexpectedly", { error: String(e) });\n  }\n\n  // Sync project root artifacts into worktree\n  if (\n    s.originalBasePath &&\n    s.basePath !== s.originalBasePath &&\n    s.currentMilestoneId\n  ) {\n    deps.syncProjectRootToWorktree(\n      s.originalBasePath,\n      s.basePath,\n      s.currentMilestoneId,\n    );\n  }\n\n  // Derive state\n  let state = await deps.deriveState(s.basePath);\n  deps.syncCmuxSidebar(prefs, state);\n  let mid = state.activeMilestone?.id;\n  let midTitle = state.activeMilestone?.title;\n',
        '  deps.invalidateAllCaches();\n  s.lastPromptCharCount = undefined;\n  s.lastBaselineCharCount = undefined;\n\n  // Sync project root artifacts into worktree before deriving state so any\n  // queued advisory planning files visible at the integration root are present\n  // in the active worktree before activation-refresh logic runs.\n  if (\n    s.originalBasePath &&\n    s.basePath !== s.originalBasePath &&\n    s.currentMilestoneId\n  ) {\n    deps.syncProjectRootToWorktree(\n      s.originalBasePath,\n      s.basePath,\n      s.currentMilestoneId,\n    );\n  }\n\n  // Derive state before the health gate so milestone handoff auto-recovery can\n  // decide whether a blocked worktree should be recreated or whether planning\n  // work must be allowed to complete the activation refresh.\n  let state = await deps.deriveState(s.basePath);\n  deps.syncCmuxSidebar(prefs, state);\n  let handoffRecovery = await maybeAutoHealMilestoneHandoff(ic, state);\n  state = handoffRecovery.state;\n\n  // Pre-dispatch health gate\n  if (!handoffRecovery.skipHealthGate) {\n    try {\n      const healthGate = await deps.preDispatchHealthGate(s.basePath);\n      if (healthGate.fixesApplied.length > 0) {\n        ctx.ui.notify(\n          `Pre-dispatch: ${healthGate.fixesApplied.join(", ")}`,\n          "info",\n        );\n      }\n      if (!healthGate.proceed) {\n        ctx.ui.notify(\n          healthGate.reason || "Pre-dispatch health check failed — run /gsd doctor for details.",\n          "error",\n        );\n        await deps.pauseAuto(ctx, pi);\n        debugLog("autoLoop", { phase: "exit", reason: "health-gate-failed" });\n        return { action: "break", reason: "health-gate-failed" };\n      }\n    } catch (e) {\n      logWarning("engine", "Pre-dispatch health gate threw unexpectedly", { error: String(e) });\n    }\n\n    state = await deps.deriveState(s.basePath);\n    deps.syncCmuxSidebar(prefs, state);\n  }\n\n  let mid = state.activeMilestone?.id;\n  let midTitle = state.activeMilestone?.title;\n',
    ),
]

AUTO_PHASES_JS = [
    (
        'import { join, basename, dirname, parse as parsePath } from "node:path";\nimport { existsSync, cpSync, readdirSync } from "node:fs";\n',
        'import { join, basename, dirname, parse as parsePath } from "node:path";\nimport { existsSync, cpSync, readdirSync } from "node:fs";\nimport { spawnSync } from "node:child_process";\n',
    ),
    (
        'export function _resolveDispatchGuardBasePath(s) {\n    return s.originalBasePath || s.basePath;\n}\n/**\n * Generate and write an HTML milestone report snapshot.\n * Extracted from the milestone-transition block in autoLoop.\n */\n',
        'export function _resolveDispatchGuardBasePath(s) {\n    return s.originalBasePath || s.basePath;\n}\nconst PLANNING_REFRESH_PHASES = new Set(["needs-discussion", "pre-planning", "planning"]);\nfunction resolveHandoffScriptPath(s) {\n    const candidates = [\n        join(s.basePath, "scripts", "gsd_milestone_handoff.py"),\n        join(s.originalBasePath || s.basePath, "scripts", "gsd_milestone_handoff.py"),\n    ];\n    for (const candidate of candidates) {\n        if (existsSync(candidate))\n            return candidate;\n    }\n    return null;\n}\nfunction runHandoffCommand(scriptPath, worktreeDir, args) {\n    const result = spawnSync("python3", [scriptPath, ...args, "--worktree-dir", worktreeDir], {\n        cwd: worktreeDir,\n        encoding: "utf-8",\n    });\n    return {\n        ok: result.status === 0,\n        stdout: result.stdout?.trim() ?? "",\n        stderr: result.stderr?.trim() ?? "",\n        exitCode: result.status,\n    };\n}\nfunction readHandoffStatus(s) {\n    const scriptPath = resolveHandoffScriptPath(s);\n    if (!scriptPath)\n        return null;\n    const result = runHandoffCommand(scriptPath, s.basePath, ["status", "--json"]);\n    const payload = [result.stdout, result.stderr].filter(Boolean).join("\\n").trim();\n    if (!payload)\n        return null;\n    try {\n        return JSON.parse(payload);\n    }\n    catch {\n        return null;\n    }\n}\nasync function maybeAutoHealMilestoneHandoff(ic, state) {\n    const { ctx, s, deps, prefs } = ic;\n    if (!deps.isInAutoWorktree(s.basePath) || !state.activeMilestone) {\n        return { state, skipHealthGate: false };\n    }\n    const scriptPath = resolveHandoffScriptPath(s);\n    if (!scriptPath)\n        return { state, skipHealthGate: false };\n    let handoff = readHandoffStatus(s);\n    if (!handoff || handoff.ok || !handoff.applicable) {\n        return { state, skipHealthGate: false };\n    }\n    const milestoneId = state.activeMilestone.id;\n    const notify = ctx.ui.notify.bind(ctx.ui);\n    if (handoff.safeAutoRecreate && s.originalBasePath) {\n        notify(`Pre-dispatch: recreating stale advisory worktree for ${milestoneId} before activation refresh.`, "warning");\n        deps.resolver.recreateMilestone(milestoneId, { notify });\n        let handoffAfterRecreate = readHandoffStatus(s);\n        if (handoffAfterRecreate && handoffAfterRecreate.status === "state-missing") {\n            const initResult = runHandoffCommand(scriptPath, s.basePath, [\n                "init",\n                "--source-dir",\n                s.originalBasePath || s.basePath,\n            ]);\n            if (initResult.ok && initResult.stdout) {\n                notify(initResult.stdout, "info");\n            }\n            handoffAfterRecreate = readHandoffStatus(s);\n        }\n        const prepareResult = runHandoffCommand(scriptPath, s.basePath, ["prepare"]);\n        if (prepareResult.ok && prepareResult.stdout) {\n            notify(prepareResult.stdout, "info");\n        }\n        deps.invalidateAllCaches();\n        state = await deps.deriveState(s.basePath);\n        deps.syncCmuxSidebar(prefs, state);\n        handoff = readHandoffStatus(s);\n    }\n    if (handoff && !handoff.ok && handoff.status === "refresh-required") {\n        const markReadyResult = runHandoffCommand(scriptPath, s.basePath, ["mark-ready"]);\n        if (markReadyResult.ok) {\n            if (markReadyResult.stdout)\n                notify(markReadyResult.stdout, "info");\n            deps.invalidateAllCaches();\n            state = await deps.deriveState(s.basePath);\n            deps.syncCmuxSidebar(prefs, state);\n            return { state, skipHealthGate: false };\n        }\n        if (PLANNING_REFRESH_PHASES.has(state.phase)) {\n            notify(`Pre-dispatch: ${milestoneId} still needs activation refresh. Allowing ${state.phase} work so auto-mode can regenerate milestone research and plan files before execution.`, "info");\n            return { state, skipHealthGate: true };\n        }\n    }\n    return { state, skipHealthGate: false };\n}\n/**\n * Generate and write an HTML milestone report snapshot.\n * Extracted from the milestone-transition block in autoLoop.\n */\n',
    ),
    (
        '    deps.invalidateAllCaches();\n    s.lastPromptCharCount = undefined;\n    s.lastBaselineCharCount = undefined;\n    // Pre-dispatch health gate\n    try {\n        const healthGate = await deps.preDispatchHealthGate(s.basePath);\n        if (healthGate.fixesApplied.length > 0) {\n            ctx.ui.notify(`Pre-dispatch: ${healthGate.fixesApplied.join(", ")}`, "info");\n        }\n        if (!healthGate.proceed) {\n            ctx.ui.notify(healthGate.reason || "Pre-dispatch health check failed — run /gsd doctor for details.", "error");\n            await deps.pauseAuto(ctx, pi);\n            debugLog("autoLoop", { phase: "exit", reason: "health-gate-failed" });\n            return { action: "break", reason: "health-gate-failed" };\n        }\n    }\n    catch (e) {\n        logWarning("engine", "Pre-dispatch health gate threw unexpectedly", { error: String(e) });\n    }\n    // Sync project root artifacts into worktree\n    if (s.originalBasePath &&\n        s.basePath !== s.originalBasePath &&\n        s.currentMilestoneId) {\n        deps.syncProjectRootToWorktree(s.originalBasePath, s.basePath, s.currentMilestoneId);\n    }\n    // Derive state\n    let state = await deps.deriveState(s.basePath);\n    deps.syncCmuxSidebar(prefs, state);\n    let mid = state.activeMilestone?.id;\n    let midTitle = state.activeMilestone?.title;\n',
        '    deps.invalidateAllCaches();\n    s.lastPromptCharCount = undefined;\n    s.lastBaselineCharCount = undefined;\n    // Sync project root artifacts into worktree before deriving state so any\n    // queued advisory planning files visible at the integration root are present\n    // in the active worktree before activation-refresh logic runs.\n    if (s.originalBasePath &&\n        s.basePath !== s.originalBasePath &&\n        s.currentMilestoneId) {\n        deps.syncProjectRootToWorktree(s.originalBasePath, s.basePath, s.currentMilestoneId);\n    }\n    // Derive state before the health gate so milestone handoff auto-recovery can\n    // decide whether a blocked worktree should be recreated or whether planning\n    // work must be allowed to complete the activation refresh.\n    let state = await deps.deriveState(s.basePath);\n    deps.syncCmuxSidebar(prefs, state);\n    let handoffRecovery = await maybeAutoHealMilestoneHandoff(ic, state);\n    state = handoffRecovery.state;\n    // Pre-dispatch health gate\n    if (!handoffRecovery.skipHealthGate) {\n        try {\n            const healthGate = await deps.preDispatchHealthGate(s.basePath);\n            if (healthGate.fixesApplied.length > 0) {\n                ctx.ui.notify(`Pre-dispatch: ${healthGate.fixesApplied.join(", ")}`, "info");\n            }\n            if (!healthGate.proceed) {\n                ctx.ui.notify(healthGate.reason || "Pre-dispatch health check failed — run /gsd doctor for details.", "error");\n                await deps.pauseAuto(ctx, pi);\n                debugLog("autoLoop", { phase: "exit", reason: "health-gate-failed" });\n                return { action: "break", reason: "health-gate-failed" };\n            }\n        }\n        catch (e) {\n            logWarning("engine", "Pre-dispatch health gate threw unexpectedly", { error: String(e) });\n        }\n        state = await deps.deriveState(s.basePath);\n        deps.syncCmuxSidebar(prefs, state);\n    }\n    let mid = state.activeMilestone?.id;\n    let midTitle = state.activeMilestone?.title;\n',
    ),
]

TARGETS: list[tuple[str, list[tuple[str, str]]]] = [
    ("src/resources/extensions/gsd/doctor-proactive.ts", DOCTOR_TS),
    ("dist/resources/extensions/gsd/doctor-proactive.js", DOCTOR_JS),
    ("src/resources/extensions/gsd/worktree-resolver.ts", WORKTREE_RESOLVER_TS),
    ("dist/resources/extensions/gsd/worktree-resolver.js", WORKTREE_RESOLVER_JS),
    ("src/resources/extensions/gsd/auto/phases.ts", AUTO_PHASES_TS),
    ("dist/resources/extensions/gsd/auto/phases.js", AUTO_PHASES_JS),
]


def main() -> int:
    root = find_gsd_root()
    changed: list[str] = []
    for relative_path, replacements in TARGETS:
        path = root / relative_path
        if not path.exists():
            raise SystemExit(f"Expected GSD file missing: {path}")
        if apply_replacements(path, replacements):
            changed.append(str(path))

    if changed:
        print("Patched GSD handoff/activation flow in:")
        for path in changed:
            print(f"- {path}")
    else:
        print("GSD handoff/activation patch already present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
