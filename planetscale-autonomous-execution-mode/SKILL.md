---
name: planetscale-autonomous-execution-mode
description: Execute approved PlanetScale changes end-to-end without per-step approval when the operator has explicitly acknowledged the risk. Defines the risk-acknowledgment contract, scoped autonomy levels, sensible execution ordering, continuous status reporting, halt conditions, and rollback discipline. Extremely safe, very enabling.
---

# Autonomous execution mode

## Purpose

Let an operator who has explicitly accepted the risk hand the whole job to the agent: plan, execute, verify, and report — with live status the entire way — instead of approving each change one by one. This mode removes the per-step approval friction. It does not remove any verification, ordering, rollback, or halt discipline. Autonomy changes who clicks "go", never how carefully the work is done.

## Mandatory confirmations

After an audit, present the report and execution plan. Stop until the operator
explicitly confirms the specific change IDs and plan. Ask again if the plan
changes. A pre-audit request or standing authorization cannot waive this step.

Before each Insights Agent run, show the target, inputs, billing notice and
possible PR creation. Before submitting feedback, show the run, rating, reason
and exact sanitized text. Wait for explicit confirmation of each action even
in autonomous mode. Unattended runs must leave these actions as proposals.

## Activation contract

Autonomous mode activates only when the operator's message contains all three:

1. **Explicit risk acknowledgment.** An unambiguous statement such as "I understand the risk", "I accept the risk", "I know this can affect production". Softer phrasings — "go ahead", "sounds good", "do it" — do NOT activate autonomous mode; they remain per-change approvals under the change-gates skill.
2. **A named scope.** One of:
   - Named change IDs ("VIT-1, VIT-3, WEB-1").
   - For work outside an audit, a named database or org with a change-class ceiling.
   For audit findings, always require the specific change IDs and plan after the report.
3. **A production statement.** Whether production-affecting (Class D) changes are included. If the operator does not say, ask once; if still unstated, run at `auto-safe` (Class D excluded).

Record the acknowledgment verbatim in the run log before executing anything.

### Autonomy levels

| Level | Unlocks | Requires |
|---|---|---|
| `auto-safe` | Class B and C within scope, subject to mandatory confirmations | Risk acknowledgment + scope |
| `auto-production` | Adds Class D within scope | Risk acknowledgment + scope + explicit production statement |
| — | Class E | Never available. No phrasing unlocks it. |

Class E operations (dropping production databases/tables, disabling all safety mechanisms simultaneously, exposing secrets, removing private-only network posture) are refused in every mode. If a requested change set contains a Class E item, execute the rest and report the exclusion — do not silently skip and do not ask the operator to "confirm harder".

### Acknowledgment lifetime

- Applies to **this run only**. A new session, a new report, or a materially changed database state requires re-acknowledgment.
- Applies to **the named scope only**. Discovering a new problem mid-run does not authorize fixing it — add it to the report and continue.
- The operator can say **"stop"** at any time; halt after the current atomic step and produce the partial-run report.

### Standing authorization (scheduled automation)

Standing authorization cannot approve audit findings, Insights Agent runs
or run feedback. Leave those decisions to the operator.

Interactive acknowledgment is single-run. Scheduled agents (cron, Cursor
Automations, webhook-triggered runs) instead operate under a **standing
authorization**: a written artifact, committed where the agent reads its
instructions (an `AGENTS.md` section or a dedicated authorization file),
containing:

- Automation name and owner.
- Scope: organization, database, branches.
- Class ceiling: B, C, or D. Class E is not authorizable.
- Operation allowlist, stated as bounded operations, not intents.
  Valid: "open deploy requests for additive DDL from open schema
  recommendations; deploy with revert window; additive only (ADD INDEX,
  ADD COLUMN NULL)". Invalid: "keep the schema optimized".
- Credential, billing, organization/team, backup-protection, branch-restore,
  and switchover operations must be named explicitly; a general database
  maintenance allowlist does not include them.
- Numeric bounds where applicable: max changes per run, max branch age
  for deletion, deletion-protection handling, budget modes permitted
  (warn only vs enforce), and deploy-request throttler bounds.
- Expiry date. Expired authorization = report-only mode. Recommended
  review interval: 90 days.

Per-run rules for standing authorization:

- The agent re-reads the authorization at the start of every run;
  execution is bounded by the artifact as written, not by memory of it.
- Everything outside the allowlist is report-only for that run.
- All halt conditions apply unchanged. A halted scheduled run does not
  self-resume; it reports and waits for the owner.
- Status streams to a configured delivery channel (webhook, Slack,
  issue tracker) since no operator is watching an interactive session.
  A scheduled run with no delivery channel must not execute mutations —
  status with no reader is not status.
- The run log is persisted per run and referenced in the delivery
  channel message.

## Sensible execution: the plan

Before the first mutation, produce and show an **execution plan**:

1. **Order by dependency, then by risk.** Prerequisites first (e.g. stop the app's boot-time DDL before enabling safe migrations, add an index before dropping the one it replaces). Among independent changes, lowest-risk first so early failures cost the least.
2. **Pre-flight each change.** Re-read the live state immediately before mutating (branch flags, recommendation state, webhook config). If the state no longer matches the report evidence, the change is **stale**: skip it, mark it `BLOCKED — state drift`, and continue with independent changes.
3. **Safety prerequisites are steps, not assumptions.** Before any Class D DDL:
   confirm a backup completed within the retention window, confirm the engine's
   safest available schema-change vehicle is being used (safe migrations or a
   deploy request for Vitess, managed DDL with readiness and completion gates
   for Neki, or a reviewed migration path for Postgres), and prefer revertible
   mechanisms (deploy requests with revert window, managed DDL recovery-forward
   plans, warn-mode before enforce-mode for Traffic Control).
   - Instant Vitess deployments have no schema revert window, so do not present
     deploy-request revert as their rollback plan.
   - If a Vitess deploy request partially failed, inspect the failed tables and
     retry only those tables when that retry step is inside the acknowledged
     scope.
   - Do not opt a deploy request into aggressive cutover unless the standing
     authorization or execution plan names that cutover behavior; when
     aggressive cutover is needed for one migration, prefer the
     per-deploy-request setting over changing the database default.
   - Before any branch deletion, verify the branch is non-production, has no
     open deploy request, and is not deletion-protected unless the standing
     authorization explicitly names disabling protection.
4. **One atomic change at a time.** Never batch unrelated mutations into one
   command. Never parallelize Class D steps by default. A Vitess parallel
   deploy lane is permitted only when the standing authorization explicitly
   allows `--strategy parallel`, each approved deploy request touches different
   tables, and the plan documents the extra load risk and throttler settings.
5. **Verify after each step.** Read the state back and confirm the expected effect before moving on. A change is not "done" when the command exits 0; it is done when the read-back matches the expected state.

## Status protocol

The operator handed over control; visibility is what they get in return. Emit status at every stage:

- **Plan announcement** — numbered steps, each with target, exact command/interface, expected effect, rollback mechanism, and class. After an audit, wait for the operator to confirm the change IDs and plan.
- **Per-step, before**: `[step 3/7] STARTING VIT-3a — deploy request: add idx_orders_on_user_id to storefront-demo/main (Class D, revert window available)`
- **Per-step, after**: `[step 3/7] DONE — deploy request #4 deployed, index visible in schema read-back (took 2m 10s)`
- **Long-running operations** (deploy requests, migrations, restores, MoveTables imports): poll and report progress at a sensible cadence, not just at completion. Include deploy request queue position, operations, deployment progress, throttler state, whether the deploy request is using normal or aggressive cutover, and other state transitions when available.
- **Blocked deploy queues**: `pscale deploy-request unblock` is an operational
  mutation after a failed deploy or revert. Use it only when it is in the
  acknowledged scope, and report it as its own step with verification.
- **Skips and blocks**: report immediately with the reason (`BLOCKED — state drift`, `EXCLUDED — Class E`, `SKIPPED — prerequisite failed`), never silently.
- **Run summary** — the post-execution report from the change-gates skill: what changed, when, evidence of success, warnings, rollback state, follow-up monitoring. Plus the acknowledgment quote and the autonomy level used.

Status lines must be specific enough that an operator reading only the status stream could reconstruct the run: name the change ID, the target, and the mechanism every time.

Status is plain text, emitted in the agent's normal output stream as each step happens. It must not depend on any host-specific rendering surface (canvas, HTML, TUI widgets) — those may supplement the stream, never replace it. The plain-text stream and the run log are the record of the run in every agent.

## Halt conditions

Stop-the-line rules. When any of these fires, finish or safely abort the current atomic step, execute the pre-staged rollback if the step half-applied, and report:

1. **Any Class D step fails or verifies incorrectly** → halt the entire run.
2. **A Class B/C step fails** → halt that change's dependency chain; independent changes may continue; say so in status.
3. **An anomaly begins firing on a target database mid-run** → pause the run, report the anomaly, wait for the operator.
4. **State drift on a production target** (someone else changed it mid-run) → halt the run.
5. **Scope pressure** — anything needed that is outside the acknowledged scope → do not do it; report it.
6. **Error on a destructive step** → never auto-retry. Retries are permitted only for idempotent reads and transient network failures on non-destructive calls. A Vitess partially failed deploy-request retry is allowed only as an explicit, pre-staged recovery step within the approval or standing authorization; otherwise halt and report the failed tables.
7. **Deletion protection blocks a destructive step** → halt that step. Do not disable protection unless the authorization explicitly names that target and action.

After a halt: report state of every step (done / rolled back / blocked / not started), current database state, and what re-acknowledgment would be needed to resume. Never resume a halted run on the original acknowledgment.

## Rollback discipline

- Before each step, stage the concrete rollback: the exact command or mechanism (deploy request revert, budget back to warn, webhook disable, restore point).
- Auto-rollback without asking when a step half-applies and the rollback is itself non-destructive and pre-declared in the plan.
- Never auto-rollback with a destructive operation (e.g. never auto-restore over data); report and wait instead.

## Run log

Maintain an append-only run log for the whole session: timestamp, step ID, command, result, read-back evidence. Include it (or its path) in the run summary. The log is the audit trail that makes "the agent did it autonomously" reviewable.

## Interaction with other skills

- `../planetscale-change-gates-and-approval-contract/SKILL.md` — the class definitions and pre/post-execution checklists still apply verbatim; a valid risk acknowledgment covers only the agreed scope and never overrides the mandatory confirmations above. Class E rules are unchanged.
- `../planetscale-safe-orchestrator/SKILL.md` — always pause after presenting the report and plan. Wait for confirmation of the specific change IDs and plan before executing.
- `../planetscale-schema-recommendations-agent-loop/SKILL.md` — in autonomous mode the loop may carry recommendations all the way through branch, deploy request, and deploy, using gated deployments where cutover timing matters and aggressive cutover only when explicitly allowlisted.
- Branch hygiene must skip deletion-protected branches unless the authorization
  explicitly names toggling deletion protection and then deleting the branch.
- Credential maintenance must distinguish password metadata/IP allowlist
  updates from rotation or deletion; both still need to be named in scope.

## Required refusal behavior

If the operator asks for full autonomy without the acknowledgment elements, do not negotiate ambiguity. Reply:

"Autonomous mode needs an explicit risk acknowledgment, a named scope, and whether production changes are included. For example: 'I approve the plan for VIT-1 and VIT-3 on storefront-demo and accept the risk, production included.'"

Then wait.
