---
name: planetscale-customer-report-template
description: Produce the final PlanetScale best-practices report after running the inventory and relevant review skills.
---

# Customer report template

## Purpose

Produce a clear assessment report for a customer database and optional connected repository. The report should be actionable, evidence-backed, and safe. It should separate recommendations from applied changes.

## Tone and framing

The report's purpose is an accurate assessment that helps the customer get
full value from the platform they run. Feature adoption follows from
evidence, never from framing. The register is technical and declarative —
an engineer's assessment, not marketing copy.

- **State unused features as capability gaps with quantified impact.**
  Never write "off (good)", "not enabled (safe)", or otherwise present
  non-adoption as a positive finding. The correct form is: current state,
  what the feature provides, the measured finding it applies to.
  Example: "Raw query collection: disabled. Enabling it exposes literal
  parameter values per execution; applicable to Q1 (38% of total query
  time), where the pattern-level data is insufficient to isolate the
  triggering invocation."
- **No enthusiasm markers.** Do not use phrases like "earning its keep",
  "paying off", "easy to adopt", "cutting root-cause time from hours to
  minutes", or exclamation of any kind. State the mechanism and the
  measurement; let the numbers carry the argument.
- **Operational costs are stated inline as facts**, not softened:
  "literal values become visible to the observability pipeline" is a
  property of the feature, stated once, without reassurance.
- **Monetary price, SKU, and region-rate facts use live pricing evidence.**
  When the report includes PlanetScale price or rate information, cite the
  public read-only pricing catalog query (`public.planetscale_prices`) and
  timestamp. Do not rely on memorized prices, calculator screenshots, or
  unsourced estimates.
- **Every recommendation cites the specific finding it addresses** —
  fingerprint, metric, event count, time window. A recommendation without
  a measurement attached is incomplete.
- **Active features are assessed, not praised.** If a feature is enabled,
  report what it is currently doing in measurable terms ("anomaly
  detection flagged the connection spike 9 times in 7 days; no delivery
  channel is configured") and whether its configuration is complete.
- Fit is part of the analysis: if the evidence does not support a
  feature for this customer, state that.
- **Recommendations are framed by what the change provides, not by the
  threat of the current state.** Write "a dedicated application role
  scopes credentials per service and enables rotation without downtime",
  not "limits the blast radius of credential compromise". Avoid
  dramatizing vocabulary: "blast radius", "unprotected", "exposed",
  "public-by-default", "at risk". Real risks are still stated, as facts —
  "the production branch runs zero replicas; recovery from a primary
  failure requires a restore" is a finding and belongs in the report.
  What is excluded is dramatization, not disclosure.
- **Platform behavior is reported with verified semantics, not
  assumptions.** When two API surfaces show different values, they are
  usually distinct settings — check the documentation and report the
  effective state. Do not label platform behavior inconsistent,
  contradictory, or buggy on an unverified assumption. If the semantics
  cannot be verified, state what each surface reports without drawing a
  conclusion and direct the question to PlanetScale support. If verified
  platform behavior is actually wrong, report it factually and route it
  to PlanetScale support — it is a platform issue, not a customer
  configuration finding.

## Run mechanics are separated from findings

Failures of the assessment tooling — HTTP status codes, MCP errors, CLI
failures, token scope problems, timeouts, endpoint probes — describe the
run, not the database. They belong in the run log, not in the findings.

- Where evidence could not be collected, the report says "not assessed in
  this run" with no error mechanics attached.
- The evidence appendix contains collected evidence.
- The run log (tool errors, paths tried, access gaps) accompanies the
  report and is available to whoever ran the assessment — nothing is
  withheld. The separation exists because tool errors say nothing about
  the customer's database.
- Never conclude a feature is unconfigured from a failed call. "Not
  configured" requires a successful call that returned an empty result.

## Output surface

The report is plain markdown: headed sections, prose, and pipe tables. This is the baseline and it must always be produced in full — it works in any agent, terminal, or chat surface. If the host agent offers a richer rendering surface (Cursor canvas, HTML preview, a dashboard), it may be used **in addition to** the markdown report, never instead of it.

## Required report format

# PlanetScale best-practices assessment

## Scope

- Organization:
- Database:
- Branches reviewed:
- Engine:
- Cloud provider and region:
- Repository reviewed:
- Interfaces used, including pricing catalog queries if monetary facts are stated:
- MCP authentication and query access posture:
- Time window:
- Changes applied: none

## Executive summary

Write 3-7 bullets. The first bullet states what the platform is currently
doing for this database, factually and with measurements — for example:
replica topology and failover posture, backup cadence and last successful
backup, branch metrics report window, Insights collection volume, safety
features active. This is not praise; it is the operating baseline the rest of the report builds on.
Then:

- Highest-risk safety gaps.
- Highest-value observability improvements.
- Highest-value automation opportunities.
- Engine-specific workflow gaps.
- Repository instrumentation gaps.

## Current state

### Database and branch topology

Include evidence.

Include cloud provider and region. If Azure is in scope, state whether the
engine supports Azure placement: PlanetScale Postgres and Neki can be created
in Azure regions; Vitess is not currently available on Azure. For existing
database moves to Azure, state that PlanetScale support must be contacted
instead of listing an agent-executable migration step.

### Safety workflow

- Organization access model: predefined roles, custom roles, and
  agent/operator identities.

For Vitess:

- Safe migrations.
- Deploy requests.
- Approval requirements.
- Gated deployment usage.
- Parallel deploy strategy policy.
- Schema revert runbook.
- Keyspace disk capacity, storage limits, and disk scaling strategy.

For Neki:

- Platform Preview status and workload-relevant limitations.
- Data topology and shard keys.
- Shard and configuration-profile assignment.
- Configuration-profile size, storage type, storage capacity, admin size, and
  router size.
- For AWS Metal M-10 through M-160 profiles, the fixed storage capacity selected
  separately from vCPU and memory.
- Failover replica count separately from read-only replica count.
- Whether long-running reads use the `rdonly` target, and whether clients retry
  when no eligible read-only replica is available.
- Native DDL versus managed DDL workflow.
- Router groups and replica routing.
- Backup/PITR shard coverage.
- Role and connection boundaries.

For Postgres:

- Branch migration workflow.
- Primary/replica topology and switchover readiness.
- Logical replication slots and failover support, if slots are used.
- Branch size and replica topology, including Terraform source of truth when present.
- Roles.
- pg_strict.
- Minor version and security-maintenance status.
- Traffic Control.
- Primary-cluster replica and dedicated read replica topology, including
  connection targets used by read-heavy workloads and any stale-read
  assumptions.
- Cluster parameters and restart-required overrides.
- Backups/PITR.
- Maintenance window and pending restart-requiring maintenance.
- Storage configuration, including autoscaling, IOPS, throughput, and
  Terraform ownership when applicable.
- Sleep/wake posture where applicable.
- Connection pooling.
- Private connectivity, VPC peering where applicable, and IP restrictions.

For Neki or parameter-managed Postgres:

- Parameter source of truth: dashboard, CLI/API, Terraform, or mixed.
- Any parameters reporting `requires_update`.
- Maintenance required before parameter changes.
- Terraform provider version when Postgres bouncers or Neki router parameters are
  in scope.

### Observability

- Branch metrics: workload, latency, errors, connections, CPU, memory/RSS/cache,
  disk/storage, replication lag, and engine-specific utilization/capacity for
  the review window assessed.
- Query Insights state.
- Query error fingerprints and selected failed-execution evidence.
- Anomalies.
- Query tags.
- Weekly report query filters, when weekly reports are enabled.
- Raw query collection posture.
- For Postgres incidents, scoped server-log facts such as ERROR/WARNING
  counts, checkpoint activity, restarts, or role-specific symptoms. Do not
  paste raw logs unless the operator explicitly asks for that artifact.
- Schema recommendations.
- Prometheus dashboards and alerts, including whether container restart
  views have migrated from deprecated `planetscale_pods_container_restarts_total`
  to `planetscale_pods_container_status_restarts_total` plus
  `planetscale_pods_container_last_terminated_reason`.
- Live connection/session evidence when it was relevant to the assessment.
  For Neki, state explicitly that Connections evidence covers router client
  sessions only, not the complete set of router-to-shard Postgres
  connections.
- Public network egress notification path for Postgres or Neki databases, when
  in scope.

### Automation

- Webhooks.
- Agent loops.
- Installed OAuth applications and MCP clients with organization access.
- MCP server choice, authentication model, and organization MCP query access
  setting for OAuth clients. State whether existing OAuth clients would need
  revocation or reauthorization to pick up a stricter setting; for service
  tokens, assess token permissions instead.
- MCP feedback/question tools posture.
- Insights Agent runs and schedules.
- CI/agent authentication model, including whether supported runners (Cursor
  Cloud Agents, GitHub Actions, Depot CI, Buildkite, or AWS workloads) use OIDC trusts or
  long-lived service tokens, personal OAuth/MCP clients, and member/session
  revocation runbooks.
- Organization access controls in scope for automation, such as MFA
  requirement state.
- Service-token posture for automation: scopes, expiration, CIDR/IP
  restrictions, and last-used metadata (including audit-log network-operator
  evidence when used to assess automation credentials), with no secrets
  included.
- CI/PR workflows.
- Incident routing.

### Repository instrumentation

- Frameworks and ORMs detected.
- Current SQL comments or tracing.
- Recommended SQLCommenter package/path.
- Tag schema.

## Recommendations

Use this table structure:

| ID | Recommendation | Target | Benefit | Risk | Approval needed | Test first? | Evidence |
|---|---|---|---|---|---|---|---|

Recommendation IDs:

- `ORG-*` for organization/member permissions and custom roles.
- `OBS-*` for Insights/query tags.
- `VIT-*` for Vitess safety/deploy workflow.
- `NKI-*` for Neki topology, shard keys, configuration profiles, routers,
  admins, read-only replicas, Metal/storage sizing, managed DDL, preview
  limitations, and recovery workflow.
- `PG-*` for Postgres roles, pg_strict, minor-version maintenance, Traffic
  Control, PITR, network. Use this prefix for Postgres maintenance windows and
  storage configuration as well.
- `PARAM-*` for Postgres/Neki configurable parameters and restart impact.
- `WEB-*` for webhooks and automation.
- `OAUTH-*` for installed OAuth application access and MCP client posture.
- `APP-*` for repository instrumentation.
- `AGENT-*` for MCP/agent workflows.
- `SEC-*` for organization authentication, OIDC trusts, and service token
  hygiene.

## Proposed change set requiring approval

For every proposed change, include:

- ID.
- Exact target.
- Exact change.
- Interface to use.
- Why it is recommended.
- Expected effect.
- Possible availability impact.
- Restart and connection impact for restart-required parameter changes.
- Test plan.
- Rollback plan.
- Whether it changes production.

## Changes intentionally not applied

State clearly:

- No PlanetScale settings changed.
- No schema changed.
- No traffic controls changed.
- No roles, credentials, tokens, or OAuth/MCP grants changed.
- No billing settings, payment methods, organization teams, or service tokens changed.
- No organization MFA settings, OIDC trusts, or Insights Agent schedules
  changed.
- No organization custom roles or member assignments changed.
- No webhooks changed.
- No MCP query access settings or OAuth client authorizations changed.
- No cluster, configuration-profile, or other parameters, router settings, or
  bouncer settings changed.
- No maintenance windows, scheduled maintenance, or maintenance state changed.
- No storage configuration changed.
- No sleep, wake, network, backup policy, or IP-restriction settings changed.
- No code changed.
- No branches, backups, restores, deploy requests, or migrations created.
- No MCP feedback or question submissions sent to PlanetScale.

## Evidence appendix

For each evidence item:

- Source.
- Command/API/MCP/repository path.
- Timestamp.
- Value.
- Notes.

## Final required sentence

End the report with:

“No changes have been applied. Confirm the specific change IDs and plan before applying changes.”
