# Project

## What This Is

Seqada is a multi-tenant, metadata-driven operating system for governed business logic, workflows, packages, security, and agent execution. Tenants define objects, relationships, actions, state machines, packages, personas, and operational capabilities without bypassing the platform’s deny-by-default authorization, evidence, and lifecycle controls.

## Core Value

A tenant can safely run auditable business and agent workflows on metadata-defined records, with every high-impact operation flowing through the canonical policy chain, producing immutable evidence, and remaining recoverable under restart and failure conditions.

## Current State

Seqada is in **Technical Preview** maturity.

### Platform snapshot

- **Backend:** 58+ route modules, 50+ schema files, 80+ service modules.
- **Frontend:** React 19 + Vite workspace with TanStack Router, TanStack Query, Zustand, shadcn/ui, and metadata-driven CRUD/admin surfaces.
- **Runtime stack:** Bun + Hono, Drizzle + PostgreSQL, Redis, Restate, Docker Compose, OpenTelemetry, Pino.
- **Authorization:** 9-step deny-first auth chain with concealed 404s, revision-coupled freshness, OLS/FLS, and evidence-backed denials.
- **Evidence:** `writeWithEvidence<T>()` remains the canonical mutation pattern for DomainEvent + EventOutbox + AuditLedger atomicity.
- **Eventing:** EventConsumer polling with retry, backoff, dead-letter handling, and correlated execution evidence.

### Latest completed milestone

**M057 is complete.**

- **S01:** Added one backend-owned hosted-language parser/formatter/hash seam for `ACTION`, `PLAY`, and `STATE_MACHINE`; added artifact-local `/source` load/save flows for all three families; and proved deterministic round-trips, structured diagnostics, canonical hashes, no-op save detection, and stale-graph/draft preservation while keeping existing runtime-authority semantics intact.
- **S02:** Moved ACTION, PLAY, and STATE_MACHINE builders onto the backend-owned canonical `/source` contract. ACTION now saves canonical source while preserving session/draft/review semantics; PLAY remains graph-first but persists through `/play-definitions/:playKey/source` with JSON-literal mappings and published-version read-only behavior; STATE_MACHINE remains object-scoped and graph-first while saving through `/state-machines/:stateMachineId/source` with identifier-shaped visibility/guard refs preserved.
- **S03:** Added a shared backend/web `legacyConvergence` posture contract plus a pure fail-closed classifier over persisted ACTION drafts and ACTIVE bindings; projected that posture into `definition.unifiedAuthoring` without changing runtime dispatch or persistence semantics; and rendered a dedicated admin action-detail migration posture panel that distinguishes canonical authoring, legacy `implementationRef` seams, deterministic direct-mutation runtime, and deterministic compiled record-event runtime.
- **S04:** Completed the canonical review/readiness layer. ACTION detail now compares current projected canonical source against the last backend canonical save and links that review back to backend `legacyConvergence` truth; PLAY and STATE_MACHINE reuse a shared `CanonicalSourceReviewPanel` for changed/unchanged/first-save/guarded review states; route shells explain that review truth comes from backend `/source` metadata; and focused web verification locks diagnostics, immutable/read-only posture, identifier-ref preservation, and generic builder-route guidance.
- **Closeout status:** Milestone-close verification confirmed non-`.gsd/` code changes, all slices complete, all slice summaries present, `bun run typecheck && bun run typecheck:web` passing, and worktree-local web/backend reruns passing for representative M057 surfaces. The main remaining caveat is proof shape, not product scope: operational proof is lighter than contract/integration/UAT proof.

### Previous completed milestone

**M056 is complete.**

- **S01:** ACTION DSL saves persist backend-owned canonical hosted-language source revisions in immutable history, deduplicate unchanged normalized saves by source hash, and project latest revision metadata back through action authoring reads.
- **S02:** Approved ACTION DSL drafts publish through a dedicated auth-chained route into immutable hosted-language runtime artifacts with independent `publishOrdinal` lineage, deterministic `artifactHash`, and compiler validation over canonical source envelopes only.
- **S03:** Direct execute and preview resolve from the latest published ACTION DSL artifact when one exists, even without an ACTIVE binding; action run and sandbox rows persist truthful artifact-vs-binding authority metadata; unified authoring and capability projection explain artifact-backed readiness explicitly; and ACTIVE binding remains an explicit fallback for legacy/deterministic-engine paths not yet covered by the published-artifact contract.
- **S04:** Canonical action detail exposes backend-owned `latestPublishedArtifact` lineage beside unchanged live `unifiedAuthoring` truth, admin action detail renders published-artifact authority/source-ref lineage without collapsing valid modes to `UNKNOWN`, and `control-room/runtime-truth-summary` exposes inspect-only runtime-authority migration health based on actual table shape rather than repair-side assumptions.

### Near-term roadmap focus

- Start **M058** to extend hosted-language convergence from authoring surfaces into the broader bulk-first language/runtime model and query/effect family closure.
- Continue **R051** by converging direct, record-triggered, scheduled, and inbound HTTP/webhook entry points onto the same hosted runtime family rather than stopping at builder authoring convergence.
- Add aggregate review/migration-health observability (review-unavailable counts, first-save/change backlog, canonical-hash churn, save-failure telemetry) instead of relying only on route-local diagnostics and logs.
- Decide explicitly whether STATE_MACHINE should keep identifier-shaped visibility/guard references or gain symbolic authoring + migration support in a later milestone.

### Recent high-value completed areas

- **Hosted-language convergence foundation:** One shared hosted-language grammar now round-trips ACTION, PLAY, and STATE_MACHINE text with deterministic formatting, canonical SHA-256 hashes, and structured line/path diagnostics.
- **Builder-over-canonical authoring:** ACTION, PLAY, and STATE_MACHINE builders now all save through backend-owned `/source` contracts while preserving their existing lifecycle semantics instead of inventing a generic client-owned editor model.
- **Canonical review/diff/readiness surfaces:** ACTION detail, PLAY composer, and STATE_MACHINE builder now all expose current projected canonical source versus last backend canonical save, truthful changed/unchanged/first-save/guarded review state, and backend-authoritative diagnostics/read-only cues without changing runtime semantics.
- **Legacy convergence posture:** Action detail now exposes backend-owned `legacyConvergence` truth spanning canonical ACTION authoring presence, legacy `implementationRef` compatibility seams, deterministic direct-mutation runtime, compiled record-event runtime, and fail-closed migration-target messaging for operators.
- **Published ACTION runtime authority:** Canonical hosted-language source revisions, immutable published runtime artifacts, published-artifact-backed direct execute/preview authority, published-artifact lineage on action detail, admin read-model parity, and inspect-only migration-truth control-room surfaces are in place for ACTION DSL authoring.
- **Operator / tenant portal separation and runtime composition:** Dedicated operator experience, persona-aware tenant runtime shaping, blueprint rollout lineage, and control-room/runtime projection surfaces are in place.
- **Tenant authorization closure:** Tenant-admin security authoring, explain/simulate flows, freshness transport, visibility publication, and shared auth-state truth are complete.
- **Compiled automation vertical:** Selector execution, event dispatch, end-to-end admin proof, in-product compiled authoring, restart-safe recovery, and fail-closed trigger-time denial proof are complete.

## Architecture / Key Patterns

- **Runtime:** Bun + Hono HTTP server, Drizzle ORM + PostgreSQL, Redis for rate limiting/pubsub, Restate for durable workflows.
- **Auth model:** 9-step auth chain covering principal, revision, route policy, delegation, features, permission resolution, operation-plane checks, explicit deny, and security level. Denials remain concealed externally and canonical internally.
- **Evidence model:** Mutations write immutable evidence atomically; event-driven flows rely on `domain_events`, `event_outbox`, `action_implementation_runs`, `action_sandbox_runs`, `execution_runs`, `execution_attempts`, and `execution_failures` for replayable lineage.
- **Frontend pattern:** Backend-owned truth drives admin/operator UI state. Runtime composition, readiness, capability posture, publish lineage, migration health, and canonical review state should be rendered from server contracts rather than inferred client heuristics.
- **Automation pattern:** Compiled automation stays inside sanctioned selector/operation/authorization seams — selector resolution over metadata relationships, operation families routed through sanctioned services, fail-closed authorization, and idempotent recovery.
- **Hosted-language pattern:** Mutable authoring workspace rows are not canonical source truth. Hosted-language authored state should flow through backend-owned typed envelopes, deterministic parser/formatter boundaries, immutable source/publish lineage where applicable, and runtime/read projections derived from persisted truth. ACTION drafts, PLAY mutable versions, and STATE_MACHINE active graphs now share one textual seam without claiming one shared persistence model.
- **Review-surface pattern:** Builder review surfaces compare the current client projection only to backend `/source.sourceText`, reuse lightweight first-party comparison, fail closed when source metadata is missing or malformed, and keep canonical hash, diagnostics, correlation cues, read-only posture, and runtime authority as separate authoritative backend surfaces.
- **Migration-truth pattern:** Convergence posture should remain backend-owned, read-only, and fail-closed. Action detail now exposes `definition.unifiedAuthoring.legacyConvergence`; future review/diff/readiness work should extend that truth rather than add client classifiers or migration-only routes.
- **Operator truth pattern:** Read surfaces must stay inspect-only. Action detail exposes published lineage and legacy-convergence posture as backend-owned truth, while `control-room/runtime-truth-summary` reports runtime-authority vocabulary and schema-health diagnostics without triggering reconciliation or other writes.
- **Verification pattern:** DB-backed integration suites must run serially. Focused milestone verifiers should stay worktree-local, prefer absolute `--root`/`--config` paths in `.gsd` worktrees, and avoid widening into unrelated repo-wide suites.

## Current Observability and Operations

- OpenTelemetry tracing, Prometheus metrics, Grafana dashboards, and structured Pino logging are in place.
- Correlation IDs remain the primary cross-surface stitching key for HTTP, auth, evidence, and event-consumer behavior.
- Hosted-language save failures now surface structured parser/validation diagnostics with stable codes and source line/path metadata while preserving the last valid persisted artifact/graph.
- ACTION, PLAY, and STATE_MACHINE builders now all expose backend-owned canonical hash, no-op/unchanged state, read-only posture, and correlation-bearing failure feedback directly in the UI.
- ACTION detail now exposes backend-owned legacy-convergence posture and canonical review state while preserving the existing readiness/runtime cards as authoritative.
- PLAY and STATE_MACHINE now expose the same canonical review matrix as ACTION where applicable: current vs persisted canonical source, changed/unchanged/first-save/guarded state, backend diagnostics, and immutable/read-only posture.
- ACTION `/source` no-op autosaves short-circuit on canonical hosted-language hashes while preserving existing `logic_drafts.draftHash` semantics.
- PLAY `/source` saves preserve graph runtime semantics by canonicalizing input mappings as JSON literals rather than introducing expression evaluation.
- STATE_MACHINE `/source` saves preserve atomic graph replacement semantics and fail closed before destructive writes when hosted-language validation fails.
- The main current observability gap for this convergence area is aggregate portfolio visibility: there is still no dedicated dashboard for canonical review-unavailable counts, first-save/change backlog, save-failure hot spots, or migration-health rollups.

## Known Stubs and Gaps

### Explicit stub surfaces

- Virus scanning is stubbed.
- Email delivery is stubbed.
- Embedding generation uses deterministic hashing rather than a real model.
- Context SUMMARIZE overflow still falls back to truncation behavior.

### Additional current gaps

- No dedicated product UI yet for compiled trigger dead-letter inspection.
- Hosted-language convergence now covers canonical source authoring, published ACTION runtime authority, builder-facing review/readiness surfaces, and action-detail migration posture, but trigger, schedule, inbound HTTP/webhook, and other non-builder entry points still need broader runtime convergence work.
- There is no aggregate metric/dashboard yet for review-unavailable counts, first-save/change backlog, canonical-hash churn, or cross-surface migration/readiness inventory.
- Some web builds still emit non-failing chunk-size warnings.
- Pagination remains incomplete across list surfaces.
- MFA validation is still shallow in break-glass flows.
- Secrets management is still K8s Secret only.
- Disaster recovery remains pg_dump-oriented rather than PITR/geo-replication.

## Capability Contract

See `.gsd/REQUIREMENTS.md` for the explicit capability contract. Current compact summary remains: **42 requirements — 30 validated, 4 active, 3 deferred, 5 out-of-scope**.

## Milestone Sequence

### Foundation and gate-setting
- **M001:** Clean-room planning foundation.
- **M002:** Governed execution substrate.
- **M003:** Single-agent reference-domain baseline assembly.
- **M004:** CRM reference-domain and phase-gate decision.
- **M005:** Enterprise and integration hardening.
- **M006:** Multi-agent expansion on the gated substrate.
- **M007:** Compliance and regulated-domain platform core.
- **M008:** Operational capability routing and SCADA governance.
- **M009:** Integrated launch-proof convergence.

### Hardening, experience, and closure milestones
- **M010:** Platform hardening and DevOps foundation.
- **M011:** Core application experience.
- **M012:** Security and authorization completion.
- **M013:** Platform services and event infrastructure.
- **M014:** Production readiness and observability.
- **M015:** Advanced experience and differentiation.
- **M016:** Conformance traceability and delivery gates.
- **M017:** Metadata kernel and relational integrity closure.
- **M018:** Governed execution, business logic, and expression conformance closure.
- **M019:** Security, auth chain, enterprise IAM, and hardening closure.
- **M020:** Agent runtime, memory, conversation, and knowledge closure.
- **M021:** UX, accessibility, operator journeys, and responsive surface closure.
- **M022:** Integration connectivity, connector governance, and platform runtime closure.
- **M023:** Compliance source, domain-pack, and regulatory contract closure.
- **M024:** Operations, migration, portability, lifecycle, and final release closure.

### Demo, operator control-plane, and convergence
- **M025:** Architecture/runtime and demo-readiness gap closure.
- **M026:** Remaining March 23 gap closure.
- **M027:** Control-room and admin journey hardening.
- **M028:** Final gap closure.
- **M029:** Demo readiness gap closure.
- **M030:** GSD baseline reconciliation.
- **M031:** Demo readiness fixes.
- **M032:** UI overhaul foundation.
- **M033:** UI visual redesign completion.
- **M034:** Operator/tenant portal separation.
- **M035:** Auth-gated tenant resolution.
- **M036:** Execution-fabric truth closure.
- **M037:** PRD 53 Wave 1 — platform control plane and blueprint lifecycle.
- **M038:** PRD 53 Wave 2 — governed builder promotion.
- **M039:** PRD 53 Wave 3 — blueprint-native tenant runtime and chat-first personas.
- **M040:** PRD 53 Wave 4 — capability projection, sub-agent execution, and control-room primitives.
- **M041:** PRD 53 Wave 5 — reference blueprint and pilot closure.
- **M042:** Operator blueprint convergence and tenant deployment detail.

### Authorization, action, and automation convergence
- **M043:** Tenant authorization closure and security-admin convergence.
- **M044:** Runtime authorization semantics and custom scope completion.
- **M045:** Tenant admin security console completion.
- **M046:** Stateflow business-logic closure.
- **M047:** Governed action runtime authorization closure.
- **M048:** State-flow effect action authoring and runtime convergence.
- **M049:** Restore stateflow business-logic surfaces.
- **M050:** Action binding lifecycle and lifecycle parity.
- **M051:** Governed action logic authoring and binding-family management.
- **M052:** Sandbox, publish, layer resolution, and PRD closure proof.
- **M053:** Convergence plan GSD conformance backfill.
- **M054:** Unified action authoring completion.
- **M055:** Compiled automation authoring/runtime truth and operational proof.
- **M056:** Hosted language foundation and runtime authority.
- **M057:** Authoring surfaces and convergence into one language.

## Current Guidance for Future Work

- Treat backend-owned readiness/runtime contracts as the source of truth for admin/operator surfaces.
- Treat hosted-language source text as a backend-owned seam with deterministic formatting and canonical hashes; do not let editors become an alternate source of truth.
- For builder review surfaces, compare current projection only to backend `/source.sourceText`, and if `/source` is missing or malformed, fail closed instead of reconstructing a persisted baseline locally.
- Preserve canonical hash, diagnostics, correlation cues, read-only posture, and runtime authority as separate backend-owned surfaces instead of collapsing them into one review summary.
- For graph-backed builders, seed the initial review comparison from mapped backend graph state until local canvas state hydrates so first render does not falsely report projection-unavailable.
- For ACTION `/source`, preserve the distinction between canonical hosted-language hashes and existing normalized draft JSON hashes.
- For PLAY `/source`, keep input mappings as canonical JSON literals until a later slice explicitly widens runtime semantics.
- For STATE_MACHINE `/source`, preserve current graph validation and atomic replacement behavior; visibility/guard references still map to persisted identifiers in the first-pass adapter.
- For action migration posture, extend `definition.unifiedAuthoring.legacyConvergence` rather than adding client-owned classifiers or migration-only routes.
- Keep generic `/logic` publish semantics, hosted-language source history, published hosted-language runtime artifacts, and artifact-local `/source` editing as distinct concepts unless a later slice explicitly converges them.
- Keep compiled automation inside sanctioned selector/operation/authorization seams; do not reintroduce object-specific trigger handlers.
- For DB-backed verification in GSD worktrees, run suites serially, use absolute worktree-local verifier roots when needed, and prefer focused milestone gates over broad repo-wide commands.
- Future milestones may be planned and researched in advance, but queued roadmap/context/research artifacts are shaping inputs only. At activation time, recreate the milestone worktree from the latest verified `gsd/integration` head, re-read the predecessor summary/validation, and refresh the newly active milestone's research before trusting queued slice/task plans.
- Treat milestone handoff as fail-closed: if merge verification, integration freshness, predecessor closeout artifacts, or PROJECT/STATE consistency are ambiguous, stop auto-mode instead of continuing from a stale worktree or stale queued research.
- Apply this activation-refresh rule to every milestone boundary. Queued milestone artifacts may persist across milestones, but no milestone may execute until its worktree and research have been refreshed from the verified predecessor closeout.
- The enforced handoff path is script-backed: `bash scripts/gsd-prepare-current-milestone.sh` prepares the current milestone worktree against predecessor closeout, `bash scripts/gsd-mark-current-milestone-ready.sh` records that fresh research/plan files now exist, and `bash scripts/gsd-verify-current-worktree.sh` is wired into verification/merge checks to fail closed on stale or unprepared worktrees.
- GSD auto-mode on `gsd/integration` is expected to activate the next milestone by recreating a stale advisory milestone worktree, running handoff prepare, allowing planning-phase refresh work while the milestone is still `refresh-required`, and re-attempting `mark-ready` automatically before execution continues.
- `python3 scripts/patch-gsd-handoff-gate.py` re-applies the project-required pre-dispatch handoff gate to the installed GSD package, and `scripts/gsd-worktree-bootstrap.sh` runs it automatically so the protection survives local GSD upgrades or reinstalls.
- If future work needs aggregate migration or review visibility, project existing action-detail/builder truth into control-room or admin summary surfaces rather than inventing a second evidence path.
