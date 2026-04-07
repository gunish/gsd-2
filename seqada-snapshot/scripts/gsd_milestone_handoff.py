#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

MILESTONE_BRANCH_RE = re.compile(r"^milestone/(?P<id>M\d{3}(?:-[A-Za-z0-9]+)?)$")
MILESTONE_DIR_RE = re.compile(r"^(?P<id>M\d{3}(?:-[A-Za-z0-9]+)?)$")


class HandoffError(RuntimeError):
    pass


def now_iso() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def run_git(cwd: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
    )
    if check and result.returncode != 0:
        raise HandoffError(
            f"git {' '.join(args)} failed in {cwd}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result.stdout.strip()


def milestone_id_from_branch(branch: str) -> str | None:
    match = MILESTONE_BRANCH_RE.match(branch)
    return match.group("id") if match else None


def parse_sequence(milestone_id: str) -> int:
    return int(milestone_id[1:4])


def repo_root(cwd: Path) -> Path:
    return Path(run_git(cwd, "rev-parse", "--show-toplevel"))


def git_dir(cwd: Path) -> Path:
    return Path(run_git(cwd, "rev-parse", "--git-dir"))


def current_branch(cwd: Path) -> str:
    return run_git(cwd, "branch", "--show-current")


def branch_head(cwd: Path, ref: str) -> str:
    return run_git(cwd, "rev-parse", ref)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def iso_mtime(path: Path) -> str:
    return dt.datetime.fromtimestamp(path.stat().st_mtime, tz=dt.UTC).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


def integration_head(cwd: Path, integration_branch: str) -> str:
    try:
        return branch_head(cwd, integration_branch)
    except HandoffError:
        remote_ref = f"origin/{integration_branch}"
        return branch_head(cwd, remote_ref)


def milestone_dir(root: Path, milestone_id: str) -> Path:
    return root / ".gsd" / "milestones" / milestone_id


def predecessor_milestone(root: Path, milestone_id: str) -> str | None:
    target_seq = parse_sequence(milestone_id)
    candidates: list[tuple[int, str]] = []
    milestones_root = root / ".gsd" / "milestones"
    if not milestones_root.exists():
        return None
    for child in milestones_root.iterdir():
        if not child.is_dir():
            continue
        match = MILESTONE_DIR_RE.match(child.name)
        if not match:
            continue
        candidate = match.group("id")
        seq = parse_sequence(candidate)
        if seq < target_seq:
            candidates.append((seq, candidate))
    if not candidates:
        return None
    candidates.sort()
    return candidates[-1][1]


def tracked_execution_artifacts(root: Path, milestone_id: str) -> dict[str, dict[str, Any]]:
    base = milestone_dir(root, milestone_id)
    if not base.exists():
        return {}
    patterns = [
        f".gsd/milestones/{milestone_id}/{milestone_id}-CONTEXT.md",
        f".gsd/milestones/{milestone_id}/{milestone_id}-RESEARCH.md",
        f".gsd/milestones/{milestone_id}/slices/*/S*-RESEARCH.md",
        f".gsd/milestones/{milestone_id}/slices/*/S*-PLAN.md",
        f".gsd/milestones/{milestone_id}/slices/*/tasks/T*-PLAN.md",
    ]
    files: dict[str, dict[str, Any]] = {}
    for pattern in patterns:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            files[rel] = {
                "sha256": sha256_file(path),
                "mtime": iso_mtime(path),
            }
    return dict(sorted(files.items()))


def refresh_candidates(root: Path, milestone_id: str) -> list[Path]:
    patterns = [
        f".gsd/milestones/{milestone_id}/{milestone_id}-CONTEXT.md",
        f".gsd/milestones/{milestone_id}/{milestone_id}-RESEARCH.md",
        f".gsd/milestones/{milestone_id}/slices/*/S*-RESEARCH.md",
        f".gsd/milestones/{milestone_id}/slices/*/S*-PLAN.md",
        f".gsd/milestones/{milestone_id}/slices/*/tasks/T*-PLAN.md",
    ]
    paths: list[Path] = []
    for pattern in patterns:
        paths.extend(path for path in root.glob(pattern) if path.is_file())
    return sorted(set(paths))


def state_file_for(worktree: Path) -> Path:
    return git_dir(worktree) / "gsd-milestone-handoff.json"


def load_state(worktree: Path) -> dict[str, Any]:
    state_path = state_file_for(worktree)
    if not state_path.exists():
        raise HandoffError(
            "Milestone handoff state is missing for this worktree. Recreate the worktree or run the bootstrap/init step again."
        )
    return json.loads(state_path.read_text())


def save_state(worktree: Path, state: dict[str, Any]) -> Path:
    state_path = state_file_for(worktree)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    return state_path


def status_payload(
    *,
    ok: bool,
    status: str,
    message: str,
    branch: str,
    milestone_id: str | None,
    state_path: Path | None,
    state: dict[str, Any] | None,
    integration_branch: str,
    current_integration: str | None,
    safe_auto_recreate: bool = False,
    can_auto_refresh: bool = False,
) -> dict[str, Any]:
    refreshed_files = state.get("refreshedFiles") if state else []
    return {
        "ok": ok,
        "applicable": milestone_id is not None,
        "status": status,
        "message": message,
        "branch": branch,
        "milestoneId": milestone_id,
        "integrationBranch": integration_branch,
        "integrationHead": current_integration,
        "statePath": str(state_path) if state_path else None,
        "predecessorMilestoneId": state.get("predecessorMilestoneId") if state else None,
        "prepared": bool(state.get("activationPreparedAt")) if state else False,
        "activationPreparedAt": state.get("activationPreparedAt") if state else None,
        "refreshRequired": bool(state.get("refreshRequired")) if state else False,
        "readyMarkedAt": state.get("readyMarkedAt") if state else None,
        "refreshedFiles": refreshed_files if isinstance(refreshed_files, list) else [],
        "refreshedFilesCount": len(refreshed_files) if isinstance(refreshed_files, list) else 0,
        "safeAutoRecreate": safe_auto_recreate,
        "canAutoRefresh": can_auto_refresh,
    }


def assess_state(worktree_dir: Path, integration_branch: str) -> dict[str, Any]:
    branch = current_branch(worktree_dir)
    milestone_id = milestone_id_from_branch(branch)
    if not milestone_id:
        return status_payload(
            ok=True,
            status="not-milestone",
            message=f"Branch '{branch}' is not a milestone worktree; handoff verification skipped.",
            branch=branch,
            milestone_id=None,
            state_path=None,
            state=None,
            integration_branch=integration_branch,
            current_integration=None,
        )

    root = repo_root(worktree_dir)
    current_integration = integration_head(worktree_dir, integration_branch)
    state_path = state_file_for(worktree_dir)
    if not state_path.exists():
        return status_payload(
            ok=False,
            status="state-missing",
            message="Milestone handoff state is missing for this worktree. Recreate the worktree or run the bootstrap/init step again.",
            branch=branch,
            milestone_id=milestone_id,
            state_path=state_path,
            state=None,
            integration_branch=integration_branch,
            current_integration=current_integration,
            safe_auto_recreate=True,
        )

    state = json.loads(state_path.read_text())

    if state.get("milestoneId") != milestone_id:
        return status_payload(
            ok=False,
            status="state-mismatch",
            message=f"Milestone handoff state is for {state.get('milestoneId')} but current branch is {milestone_id}. Recreate this worktree.",
            branch=branch,
            milestone_id=milestone_id,
            state_path=state_path,
            state=state,
            integration_branch=integration_branch,
            current_integration=current_integration,
            safe_auto_recreate=True,
        )

    predecessor = state.get("predecessorMilestoneId")
    if predecessor:
        summary_rel = state.get("predecessorSummary")
        validation_rel = state.get("predecessorValidation")
        if not summary_rel or not (root / summary_rel).exists():
            return status_payload(
                ok=False,
                status="missing-predecessor-summary",
                message=f"Predecessor summary for {predecessor} is missing.",
                branch=branch,
                milestone_id=milestone_id,
                state_path=state_path,
                state=state,
                integration_branch=integration_branch,
                current_integration=current_integration,
            )
        if not validation_rel or not (root / validation_rel).exists():
            return status_payload(
                ok=False,
                status="missing-predecessor-validation",
                message=f"Predecessor validation for {predecessor} is missing.",
                branch=branch,
                milestone_id=milestone_id,
                state_path=state_path,
                state=state,
                integration_branch=integration_branch,
                current_integration=current_integration,
            )

    recorded_integration = state.get("integrationHeadAtPrepare") or state.get("integrationHeadAtCreate")
    if recorded_integration != current_integration:
        refreshed_files = state.get("refreshedFiles") or []
        safe_auto_recreate = bool(
            state.get("refreshRequired", True)
            and not state.get("readyMarkedAt")
            and len(refreshed_files) == 0
        )
        return status_payload(
            ok=False,
            status="stale-worktree",
            message="This milestone worktree is stale relative to the current gsd/integration head. Recreate the worktree and re-run milestone activation refresh before continuing.",
            branch=branch,
            milestone_id=milestone_id,
            state_path=state_path,
            state=state,
            integration_branch=integration_branch,
            current_integration=current_integration,
            safe_auto_recreate=safe_auto_recreate,
        )

    refreshed_files = state.get("refreshedFiles") or []
    if state.get("refreshRequired", True):
        can_auto_refresh = bool(state.get("activationPreparedAt"))
        return status_payload(
            ok=False,
            status="refresh-required",
            message="Milestone handoff refresh is still required. Run the prepare step, refresh milestone research/plan files against predecessor closeout + current repo truth, then mark the worktree ready before executing tasks.",
            branch=branch,
            milestone_id=milestone_id,
            state_path=state_path,
            state=state,
            integration_branch=integration_branch,
            current_integration=current_integration,
            can_auto_refresh=can_auto_refresh,
        )

    if not refreshed_files:
        return status_payload(
            ok=False,
            status="missing-refreshed-files",
            message="No refreshed milestone files were recorded for this handoff.",
            branch=branch,
            milestone_id=milestone_id,
            state_path=state_path,
            state=state,
            integration_branch=integration_branch,
            current_integration=current_integration,
        )

    missing = [rel for rel in refreshed_files if not (root / rel).exists()]
    if missing:
        return status_payload(
            ok=False,
            status="missing-refreshed-artifacts",
            message="Previously refreshed milestone files are missing: " + ", ".join(missing),
            branch=branch,
            milestone_id=milestone_id,
            state_path=state_path,
            state=state,
            integration_branch=integration_branch,
            current_integration=current_integration,
        )

    return status_payload(
        ok=True,
        status="ok",
        message=f"Milestone handoff verified for {milestone_id} on {branch}.",
        branch=branch,
        milestone_id=milestone_id,
        state_path=state_path,
        state=state,
        integration_branch=integration_branch,
        current_integration=current_integration,
    )


def init_state(source_dir: Path, worktree_dir: Path, integration_branch: str) -> int:
    branch = current_branch(worktree_dir)
    milestone_id = milestone_id_from_branch(branch)
    if not milestone_id:
        print(f"No milestone handoff state needed for branch '{branch}'.")
        return 0

    root = repo_root(worktree_dir)
    predecessor = predecessor_milestone(root, milestone_id)
    predecessor_summary = None
    predecessor_validation = None
    if predecessor:
        pred_dir = milestone_dir(root, predecessor)
        summary_path = pred_dir / f"{predecessor}-SUMMARY.md"
        validation_path = pred_dir / f"{predecessor}-VALIDATION.md"
        predecessor_summary = summary_path.relative_to(root).as_posix() if summary_path.exists() else None
        predecessor_validation = validation_path.relative_to(root).as_posix() if validation_path.exists() else None

    state = {
        "schemaVersion": 1,
        "milestoneId": milestone_id,
        "branch": branch,
        "createdAt": now_iso(),
        "sourceDir": str(source_dir),
        "worktreeDir": str(worktree_dir),
        "integrationBranch": integration_branch,
        "worktreeHeadAtCreate": branch_head(worktree_dir, "HEAD"),
        "integrationHeadAtCreate": integration_head(worktree_dir, integration_branch),
        "predecessorMilestoneId": predecessor,
        "predecessorSummary": predecessor_summary,
        "predecessorValidation": predecessor_validation,
        "activationPreparedAt": None,
        "integrationHeadAtPrepare": None,
        "refreshRequired": True,
        "readyMarkedAt": None,
        "refreshedFiles": [],
        "queuedAdvisoryArtifacts": tracked_execution_artifacts(root, milestone_id),
    }
    state_path = save_state(worktree_dir, state)
    print(f"Initialized milestone handoff state for {milestone_id}: {state_path}")
    return 0


def prepare_state(worktree_dir: Path, integration_branch: str) -> int:
    branch = current_branch(worktree_dir)
    milestone_id = milestone_id_from_branch(branch)
    if not milestone_id:
        print(f"No milestone handoff preparation needed for branch '{branch}'.")
        return 0

    state = load_state(worktree_dir)
    root = repo_root(worktree_dir)
    current_integration = integration_head(worktree_dir, integration_branch)
    current_head = branch_head(worktree_dir, "HEAD")
    if current_head != current_integration:
        raise HandoffError(
            "This milestone worktree was not created from the current verified integration head. Recreate the worktree from gsd/integration before starting the milestone."
        )

    predecessor = state.get("predecessorMilestoneId")
    if predecessor:
        summary_rel = state.get("predecessorSummary")
        validation_rel = state.get("predecessorValidation")
        if not summary_rel or not (root / summary_rel).exists():
            raise HandoffError(
                f"Predecessor summary for {predecessor} is missing. Refusing to activate {milestone_id} from stale or incomplete handoff state."
            )
        if not validation_rel or not (root / validation_rel).exists():
            raise HandoffError(
                f"Predecessor validation for {predecessor} is missing. Refusing to activate {milestone_id} from stale or incomplete handoff state."
            )

    state["activationPreparedAt"] = now_iso()
    state["integrationHeadAtPrepare"] = current_integration
    state["refreshRequired"] = True
    state["readyMarkedAt"] = None
    state["refreshedFiles"] = []
    state["queuedAdvisoryArtifacts"] = tracked_execution_artifacts(root, milestone_id)
    state_path = save_state(worktree_dir, state)
    print(f"Prepared activation handoff for {milestone_id}: {state_path}")
    print("Queued execution artifacts remain advisory until fresh milestone research/plan files are regenerated and mark-ready passes.")
    return 0


def mark_ready(worktree_dir: Path, integration_branch: str) -> int:
    branch = current_branch(worktree_dir)
    milestone_id = milestone_id_from_branch(branch)
    if not milestone_id:
        print(f"No milestone handoff readiness needed for branch '{branch}'.")
        return 0

    state = load_state(worktree_dir)
    prepared_at = state.get("activationPreparedAt")
    if not prepared_at:
        raise HandoffError("Activation has not been prepared for this milestone worktree. Run the prepare step first.")

    current_integration = integration_head(worktree_dir, integration_branch)
    if state.get("integrationHeadAtPrepare") != current_integration:
        raise HandoffError(
            "Integration moved after this worktree was prepared. Recreate the worktree from the latest verified integration head before continuing."
        )

    prepared_dt = dt.datetime.fromisoformat(prepared_at.replace("Z", "+00:00"))
    root = repo_root(worktree_dir)
    refreshed = []
    for path in refresh_candidates(root, milestone_id):
        if dt.datetime.fromtimestamp(path.stat().st_mtime, tz=dt.UTC) > prepared_dt:
            refreshed.append(path.relative_to(root).as_posix())

    if not refreshed:
        raise HandoffError(
            "No milestone context/research/plan files were refreshed after activation preparation. Re-run milestone research/plan refresh against current repo truth before marking the worktree ready."
        )

    state["refreshRequired"] = False
    state["readyMarkedAt"] = now_iso()
    state["refreshedFiles"] = sorted(refreshed)
    state_path = save_state(worktree_dir, state)
    print(f"Marked milestone handoff ready for {milestone_id}: {state_path}")
    for rel in state["refreshedFiles"]:
        print(f"  refreshed: {rel}")
    return 0


def verify_state(worktree_dir: Path, integration_branch: str) -> int:
    assessment = assess_state(worktree_dir, integration_branch)
    if assessment["ok"]:
        print(assessment["message"])
        return 0
    raise HandoffError(assessment["message"])


def print_status(worktree_dir: Path, integration_branch: str, as_json: bool) -> int:
    assessment = assess_state(worktree_dir, integration_branch)
    if as_json:
        print(json.dumps(assessment, indent=2, sort_keys=True))
    else:
        print(assessment["message"])
    return 0 if assessment["ok"] else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage and verify milestone handoff freshness for GSD worktrees.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Initialize local handoff state for a newly created milestone worktree.")
    init_parser.add_argument("--source-dir", required=True)
    init_parser.add_argument("--worktree-dir", required=True)
    init_parser.add_argument("--integration-branch", default="gsd/integration")

    prepare_parser = subparsers.add_parser("prepare", help="Prepare activation for the current milestone worktree.")
    prepare_parser.add_argument("--worktree-dir", default=".")
    prepare_parser.add_argument("--integration-branch", default="gsd/integration")

    ready_parser = subparsers.add_parser("mark-ready", help="Mark the current milestone worktree ready after fresh research/plan refresh.")
    ready_parser.add_argument("--worktree-dir", default=".")
    ready_parser.add_argument("--integration-branch", default="gsd/integration")

    verify_parser = subparsers.add_parser("verify", help="Verify the current worktree is fresh and handoff-ready.")
    verify_parser.add_argument("--worktree-dir", default=".")
    verify_parser.add_argument("--integration-branch", default="gsd/integration")

    status_parser = subparsers.add_parser("status", help="Inspect the current milestone handoff status.")
    status_parser.add_argument("--worktree-dir", default=".")
    status_parser.add_argument("--integration-branch", default="gsd/integration")
    status_parser.add_argument("--json", action="store_true")

    args = parser.parse_args()

    try:
        if args.command == "init":
            return init_state(Path(args.source_dir).resolve(), Path(args.worktree_dir).resolve(), args.integration_branch)
        if args.command == "prepare":
            return prepare_state(Path(args.worktree_dir).resolve(), args.integration_branch)
        if args.command == "mark-ready":
            return mark_ready(Path(args.worktree_dir).resolve(), args.integration_branch)
        if args.command == "verify":
            return verify_state(Path(args.worktree_dir).resolve(), args.integration_branch)
        if args.command == "status":
            return print_status(Path(args.worktree_dir).resolve(), args.integration_branch, args.json)
        raise HandoffError(f"Unknown command: {args.command}")
    except HandoffError as exc:
        print(f"HANDOFF BLOCKED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
