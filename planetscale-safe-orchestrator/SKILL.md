---
name: planetscale-safe-orchestrator
description: Master skill that runs the full PlanetScale safe best-practices assessment — inventory, engine review, Insights, Traffic Control, webhooks, schema recommendations, codebase instrumentation, and agent operating model — then produces a unified recommendations report. Never applies changes without explicit approval. Use when the user asks to run the full assessment, all skills, or PlanetScale best-practices review.
---

# PlanetScale safe orchestrator (master skill)

## Purpose

Run the complete PlanetScale safe best-practices skill pack end to end. Load and execute each sub-skill in order, accumulate evidence, and produce one unified recommendations report. The first pass is assessment-only.

## Non-negotiable safety contract

Default to read-only.

You may inspect configuration, branches, query telemetry, branch metrics,
recommendations, webhooks, database roles, organization custom roles and member
assignments, backups and backup policies, PgBouncers, IP restrictions,
maintenance windows, storage configuration, live connections, sleep state,
traffic budgets, and repository code. You must not mutate PlanetScale, the
database, the repository, the network posture, credentials, service tokens,
schema, production traffic controls, backup protection, billing settings,
organization teams or roles, maintenance scheduling, storage configuration,
sleep/wake state, or automation endpoints without explicit approval of a named
change set.

Always finish the audit and show the report and execution plan first.
Wait for the operator to confirm the specific change IDs and plan before
any mutation, even in autonomous mode. A pre-audit request or standing
authorization cannot approve the findings. Follow
`../planetscale-change-gates-and-approval-contract/SKILL.md` for Class B/C/D
actions. Confirm each Class B remote action separately. Never execute
Class E actions. A request is not a confirmation: show the exact call,
stop, and act only after the operator's next message approves it. Never
call `ask_documentation_question` or `submit_mcp_feedback` during the
assessment. Both send text to PlanetScale.

Sub-skills are sibling folders next to this skill, referenced by relative path; if a referenced path does not exist, locate the sibling skill whose frontmatter `name` matches and use it instead.

Ground all CLI and API usage in the official documentation rather than guessing: the docs index is at https://planetscale.com/docs/llms.txt (append `.md` to any docs URL for the markdown version) and the API reference is https://planetscale.com/docs/openapi.yaml. When a command or endpoint fails, check the docs for the correct form before recording an evidence gap. Tooling and access failures belong in the internal run log, never in the customer report.

## Before you start

1. Read this file completely.
2. Copy the progress checklist below into your working notes and update it as you go.
3. Collect inputs (ask or infer from `AGENTS.md`, MCP context, environment, repository):

   - Organization slug
   - Database name
   - Branch name
   - Engine: PlanetScale Vitess, PlanetScale Postgres, or PlanetScale Neki
   - Cloud provider and region
   - Production branch or branches
   - MCP server type and authentication model, if agents use MCP
   - Organization MCP query access setting, if OAuth MCP is used
   - Maintenance windows and pending restart-requiring maintenance
   - Storage configuration and source of truth
   - Connected application repository path, if available
   - Application language, framework, ORM, query builder, connection pooling
   - Operator tolerance: report-only, PR-generation, branch-only migrations, or supervised production apply

If inputs are missing, continue with discovery. Do not block on completeness.

Provider availability is engine-specific. Azure regions currently support
PlanetScale Postgres and Neki, not Vitess. If a requested topology involves
moving an existing database to Azure, record it as a support-assisted
provider migration requiring approval rather than an agent-executable step.

## Progress checklist

Copy and track:

```
Master assessment progress:
- [ ] Phase 0: Safety contract loaded
- [ ] Phase 1: Read-only inventory
- [ ] Phase 2: Engine safety review (Vitess, Postgres, or Neki)
- [ ] Phase 3: Query Insights and tags
- [ ] Phase 4: Traffic Control (Postgres only; mark N/A for Vitess/Neki
  unless current docs confirm support)
- [ ] Phase 5: Webhook automation
- [ ] Phase 6: Schema recommendations agent loop
- [ ] Phase 7: Codebase SQLCommenter instrumentation
- [ ] Phase 8: MCP agent operating model
- [ ] Phase 9: Best-practices matrix coverage check
- [ ] Phase 10: Unified customer report
- [ ] Phase 11: Change gates verified — stop, no mutations
```

## Interface preference order

1. PlanetScale MCP insights-only server — autonomous analysis without query execution
2. Full PlanetScale MCP with read-only scope — schema or limited read queries
3. `pscale` CLI and `pscale api` — structured inventory, read-only
   `pscale insights`/`pscale inspect` diagnostics, and exact API state
4. Repository inspection — codebase analysis and instrumentation recommendations
5. Direct SQL — read-only introspection only when operator grants database read access

The operator's stated interface constraint overrides this order. If the
run is restricted to specific interfaces (for example CLI-only), use those
interfaces; this is not a conflict and needs no workaround or note in the
customer report beyond the Scope section's interfaces line.

## Execution plan

For each phase: **read the skill file**, follow its instructions, capture its required output, and carry findings forward. Do not skip phases unless the checklist says to skip.

### Phase 0 — Safety contract

Read: `../planetscale-change-gates-and-approval-contract/SKILL.md`

Internalize operation classes A–E. All later phases operate under Class A unless the operator explicitly approves a named change.

### Phase 1 — Read-only inventory

Read and execute: `../planetscale-readonly-inventory/SKILL.md`

Deliverables to carry forward:

- Inventory table with evidence (source, path/command, timestamp, confidence)
- Missing evidence table
- Risk flags
- Confirmed engine (Vitess, Postgres, or Neki)
- Confirmed cloud provider and region
- Branch topology and production branch

If engine is still unknown after inventory, determine it before Phase 2.

### Phase 2 — Engine safety review

Run the matching path:

| Engine | Review path |
|--------|-------------|
| Vitess | `../planetscale-vitess-safety-review/SKILL.md` |
| Neki | `../planetscale-neki-safety-review/SKILL.md`, plus `../planetscale-postgres-safety-review/SKILL.md` for Postgres-layer controls, and the Neki router, parameter, topology, read-only replica, and sizing checks from `../planetscale-readonly-inventory/SKILL.md` and `../planetscale-best-practices-matrix/SKILL.md` |
| Postgres | `../planetscale-postgres-safety-review/SKILL.md` |

Deliverables: engine-specific safety gaps, workflow gaps, and proposed changes requiring approval.

### Phase 3 — Query Insights and tags

Read and execute: `../planetscale-query-insights-and-tags/SKILL.md`

Deliverables: branch metrics baseline, query risk table, tag coverage table, bad/high-cardinality tags, recommended tag schema, candidate Traffic Control slices, candidate schema and code changes.

### Phase 4 — Traffic Control (Postgres only)

**Skip this phase for Vitess and Neki unless current PlanetScale docs confirm
Database Traffic Control support for the selected engine.** Mark checklist item
complete with note "N/A — Vitess" or "N/A — Neki" when skipped.

For Postgres, read and execute: `../planetscale-traffic-control-recommendations/SKILL.md`

Deliverables: proposed budgets (name, mode, traffic slice, rule type, limits rationale, test/rollback plan).

If query tags are weak, note "tagging first" per that skill and defer enforce-mode recommendations.

### Phase 5 — Webhook automation

Read and execute: `../planetscale-webhook-automation-recommendations/SKILL.md`

Deliverables: webhook inventory, missing subscriptions, destination quality review, automation opportunities, unsafe automation risks.

### Phase 6 — Schema recommendations agent loop

Read and execute: `../planetscale-schema-recommendations-agent-loop/SKILL.md`

Deliverables: per-recommendation triage (type, severity, evidence, safe implementation path, validation/rollback plan).

### Phase 7 — Codebase SQLCommenter instrumentation

Read and execute: `../planetscale-codebase-sqlcommenter-instrumentation/SKILL.md`

Skip only if no repository is available. Note "no repository reviewed" in the final report.

Deliverables: detected stack, current tagging state, recommended package/path, proposed tag schema, files likely to change.

### Phase 8 — MCP agent operating model

Read and execute: `../planetscale-mcp-agent-operating-model/SKILL.md`

Deliverables: recommended MCP server choice, AGENTS.md additions, allowed/disallowed autonomous work, proposed agent loops.
Include the MCP authentication model and organization MCP query access posture
when known. If OAuth clients are capped at no-query or read-only access, carry
that into the allowed/disallowed work; if service tokens are used, evaluate the
token permissions directly.

### Phase 9 — Best-practices matrix coverage check

Read and execute: `../planetscale-best-practices-matrix/SKILL.md`

Cross-check every matrix item against Phases 1–8 findings. For each item record:

- Applies: yes / no / unknown
- Current state
- Gap
- Recommendation ID (see ID scheme below)
- Approval requirement

Fill gaps: if a matrix item was not covered by earlier phases, gather missing evidence now (read-only only).

### Phase 10 — Unified customer report

Read and execute: `../planetscale-customer-report-template/SKILL.md`

Synthesize **all** phase deliverables into one report. Do not dump raw phase outputs — merge, deduplicate, and rank by impact.

#### Recommendation ID scheme

| Prefix | Domain |
|--------|--------|
| `OBS-*` | Insights and query tags |
| `VIT-*` | Vitess safety and deploy workflow |
| `NKI-*` | Neki topology, shard keys, configuration profiles, routers, admins, read-only replicas, Metal/storage sizing, managed DDL, preview limitations, and recovery workflow |
| `PG-*` | Postgres roles, pg_strict, Traffic Control, PITR, network |
| `PARAM-*` | Postgres/Neki configurable parameters and restart impact |
| `WEB-*` | Webhooks and automation |
| `OAUTH-*` | Installed OAuth application access and MCP client posture |
| `APP-*` | Repository instrumentation |
| `AGENT-*` | MCP and agent workflows |

Assign stable IDs across the report. Reference the same IDs in the proposed change set.

#### Ranking guidance

Order recommendations by:

1. Production safety and availability risk (highest first)
2. Observability gaps blocking diagnosis or Traffic Control
3. Automation that reduces mean time to detect/respond
4. Performance and schema improvements with clear evidence

### Phase 11 — Stop gate

Re-read: `../planetscale-change-gates-and-approval-contract/SKILL.md`

Verify:

- No Class B/C/D/E actions were taken
- Every proposed mutation has an ID, target, interface, effect, risk, rollback, and test plan
- Report ends with the required final sentence

**Stop.** Present the report and execution plan. Wait for explicit
confirmation of the change IDs and plan. Without a reply, leave all
changes as proposals.

## Required final report structure

Use the template in `../planetscale-customer-report-template/SKILL.md`. Minimum sections:

1. **Scope** — org, database, branches, engine, repository, interfaces, time window; changes applied: none
2. **Executive summary** — 3–7 bullets on highest-risk gaps and highest-value improvements
3. **Current state** — database topology, safety workflow, observability, automation, repository instrumentation (with evidence)
4. **Recommendations** — ranked table with IDs, target, benefit, risk, approval needed, test first, evidence
5. **Proposed change set requiring approval** — every Class B/C/D item with exact change, interface, rollback, production impact
6. **Changes intentionally not applied** — explicit list of what was not changed
7. **Evidence appendix** — source, command/path, timestamp, value, notes
8. **Final required sentence** (verbatim):

   > No changes have been applied. Confirm the specific change IDs and plan before applying changes.

## Handling partial runs

If MCP, CLI, API, or repository access is unavailable:

- Continue with available interfaces
- Record missing evidence in the report
- Lower confidence on affected recommendations
- Do not invent state — mark unknown

## After the report

Only proceed after the operator confirms the specific change IDs and plan.
If the plan changes, show the revision and get fresh confirmation.

**Per-change approval.** The operator approves the plan for specific change IDs:

1. Re-read `../planetscale-change-gates-and-approval-contract/SKILL.md`
2. Execute only the named IDs
3. Produce the post-execution report defined in that skill

**Autonomous mode.** The operator may approve the plan and acknowledge risk
in the same reply ("I approve the plan for VIT-1 and VIT-3 on storefront-demo
and accept the risk, production included").

1. Read `../planetscale-autonomous-execution-mode/SKILL.md` and validate the acknowledgment against its activation contract
2. Execute only the confirmed plan with continuous status, per-step verification and the halt rules from that skill
3. Produce the run summary and run log

Never interpret "apply best practices", "fix everything", or "go ahead" as either approval or risk acknowledgment.

## Quick invocation

When the user says "run the full assessment" or "run all PlanetScale best-practices skills":

1. Load this skill
2. Run Phases 0–11 in order
3. Return the unified report
4. Stop
