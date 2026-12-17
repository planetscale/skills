---
name: planetscale-vitess-safety-review
description: Review a PlanetScale Vitess database for safe migrations, deploy requests, schema recommendations, Insights, webhooks, and operational safety.
---

# Vitess safety review

## Purpose

Recommend best practices for a PlanetScale Vitess database. Focus on production safety, deployability, observability, and agent-safe automation. Do not apply any changes.

## Primary safety features to evaluate

### Safe migrations

Check whether safe migrations are enabled on production and staging branches.

Recommend enabling safe migrations when:

- The branch receives production traffic.
- The team runs DDL outside deploy requests.
- There is no protected branch workflow.
- The application is expected to evolve schema frequently.

Explain the tradeoff: safe migrations reject direct DDL on protected branches and force schema changes through deploy requests. That is a feature, but it can break teams relying on direct production DDL. Treat enablement as a behavior-changing change requiring approval.

If Terraform is the source of truth, prefer managing Vitess branch
`safe_migrations` there so branch behavior changes are reviewed as
infrastructure code.

### Deploy requests

Check:

- Whether deploy requests are used for schema changes.
- Whether administrator approval is required.
- Whether deploy requests are reviewed for data loss, conflicts, lint errors, foreign key problems, charset issues, and shard impact.
- Whether any approved deploy request has new schema changes since approval;
  PlanetScale automatically dismisses approvals and removes queued deploy
  requests when the schema diff changes.
- Whether teams use gated deployments for cutover control.
- Whether “deploy instantly” is used, whether the dashboard **Prefer instant**
  default is enabled, and whether the team understands instant deployment
  removes the gated-deployment/revert shape.
- Whether cutover is regularly delayed by long-running transactions.
- Whether aggressive cutover is enabled as a database default or on specific deploy requests.
- Whether deploy requests are ever run in the parallel lane, and whether the
  concurrent changes touch different tables.
- Whether active deploy requests have clear queue, operation, deployment, and
  throttler state when they are being monitored or tuned.
- The database-level migration throttler default for new deploy requests,
  and any active per-request throttler overrides on in-flight deploys.
- Whether any deploy request is partially failed, which tables failed, and
  whether the team has a retry procedure for failed tables.
- Whether deploy request events are subscribed to via webhooks.

Recommend:

- Require deploy requests for production schema changes.
- Enable administrator approval for production deploy requests when there is more than one administrator.
- In a single-admin organization, administrator approval does not stop an agent that acts as that admin:
  the admin who opens a deploy request can also approve it. If the goal is to keep agents from
  self-approving, give the agent a separate user, or a service token without deploy request
  approval permission.
- For long-lived service tokens used by automation, keep scopes narrow, set
  expirations where appropriate, and restrict API use to known IPv4 egress
  addresses/CIDR ranges when that egress is stable.
- Treat a bot comment about changes since approval as a fresh review gate:
  re-read the diff, collect approval again, and queue the deploy request again.
- Prefer normal safe deployments over instant deployments unless the migration
  is known to be instant-safe and the rollback story is acceptable. Instant
  deployments skip the online migration flow, cannot be reverted, take a brief
  metadata lock, and kill queries holding locks on the table.
- Treat the dashboard **Prefer instant** setting as a safety-affecting default:
  it changes the dashboard button default only. CLI and API deploys still
  require explicit `--instant` or `instant_ddl`.
- Use gated deployment when cutover timing matters.
- Use parallel deploy requests only for independent Vitess changes that touch
  different tables. Treat parallel deploys as a load-management decision: avoid
  running two resource-intensive migrations at the same time, monitor database
  load, and tune each deploy request's throttler settings independently.
- Use `pscale deploy-request queue`, `operations`, and `deployment`, or the
  MCP `list_deploy_requests`, `get_deploy_request`, and
  `list_deploy_operations` tools, as read-only evidence when
  diagnosing active deploys. Treat per-request
  throttler updates as operational changes that require approval, especially
  when production traffic is affected.
- Inspect the default Vitess migration throttler with
  `pscale database throttler show <database>` when deploy load or cutover
  behavior matters. Treat `pscale database throttler update <database> --ratio <n>`
  as an approval-gated change because it becomes the default throttle for new
  deploy requests.
- Treat “force cutover now” as an operator-controlled action for delayed
  cutovers: it aggressively stops running transactions to complete schema
  cutover. The CLI form is `pscale deploy-request force-cutover <database> <number>`
  for a deploy request delayed by `in_progress_cutover`. Recommend reviewing
  the blocking workload and incident context before use.
- Aggressive cutover can now be set on a single deploy request from
  the CLI or API before deployment; prefer that per-request scope when one
  migration needs it, and only recommend the database-level aggressive cutover
  default when frequent cutover blocking is understood and accepted. Use
  `pscale database aggressive-cutover show <database>` to inspect that default;
  `enable` changes the default for future deploy requests, not an already
  delayed migration.
- For partially failed deploy requests, inspect the failed tables and error
  details first, then use the dashboard retry action or
  `pscale deploy-request retry <database> <number>` to restart migration only
  for failed tables. Tables that are already healthy keep their existing
  progress. Treat retrying a production deploy request as a production DDL
  recovery action requiring the same approval or standing authorization as the
  original deploy.

### Keyspace tablet throttler

For each Vitess keyspace, check whether the tablet throttler is enabled and
which replication-lag threshold is configured.

When enabled, the throttler pauses schema migrations and VReplication workflows
while replication lag is above the threshold. The setting applies across all
shards in the keyspace.

Recommend:

- Keep the throttler enabled on production keyspaces unless the team has a
  deliberate exception and an operator-approved change plan.
- Tune the lag threshold based on observed replica lag, migration windows, and
  VReplication workload expectations instead of disabling throttling to make a
  migration or workflow finish sooner.
- Treat disabling the throttler or materially raising the threshold as a
  behavior-changing safety tradeoff requiring explicit approval.

### Schema revert

Check whether the team knows the revert window and whether their incident runbook includes it.

Recommend documenting:

- How to identify a bad schema migration.
- How to revert within the supported window for non-instant deploy requests.
- Which migrations were deployed instantly and therefore have no schema revert
  window.
- Who is authorized to revert.
- Which application deploy should be rolled back together with the schema revert.

### Branch strategy

Recommend a branch topology:

- `main` or equivalent production branch with safe migrations enabled.
- `staging` branch based from production with safe migrations enabled.
- Short-lived development branches based from staging.
- Deploy requests from development to staging, then staging to production when appropriate.
- Deletion protection enabled on the database and on production or other
  long-lived branches where accidental removal would be disruptive.
- Development branch usage kept below the database's configured development
  branch limit. The default limit is 100 and the setting can range from 1
  to 5,000; if the limit blocks safe proposal work, recommend deleting
  stale development branches or explicitly raising the limit.

Get approval before creating any branch. For development branches, follow
Class B in `../planetscale-change-gates-and-approval-contract/SKILL.md`.

### Deletion protection

Check whether deletion protection is enabled on the database and on critical
branches.

Recommend:

- Enable deletion protection for production databases, production branches, and
  other long-lived branches that should not be removable in a single step.
- If Terraform manages branches, keep `deletion_protected` in Terraform for
  `planetscale_vitess_branch` resources so disabling protection is reviewed as
  infrastructure code before a branch resource can be removed.

Do not disable deletion protection or delete protected resources without
explicit approval and target confirmation.

### Database deletion safety

Check whether the database or organization requires two administrators to
approve database deletion. If the organization has at least two
administrators, recommend enabling the requirement at the organization level
so new databases inherit it. Changing the setting requires approval; deleting
a production database remains a never-autonomous operation.

### Live connections

During active incidents or connection-pressure reviews, inspect live Vitess
sessions with `pscale branch connections top` or the dashboard Connections
page. Use the dashboard to search and sort sessions, filter sleeping sessions,
and inspect query state, duration, and connection details when that evidence is
needed for triage.

Do not cancel queries or terminate connections from the dashboard without
explicit approval for the named branch/session; those actions can interrupt
application work.

### Query Insights

Review Insights for:

- Slow queries.
- Queries reading too many rows.
- Erroring queries.
- If CLI access is available, gather the same read-only evidence with
  `pscale insights queries`, `pscale insights errors`, and
  `pscale insights anomalies`.
- Individual query executions and fingerprint summaries from
  `pscale insights queries samples/show/summary` when CLI access is the
  available interface.
- Queries with poor index usage.
- Metric trends on query detail pages, using the Insights graph tab or
  query-table sparklines for the metric under investigation: total time, rows
  read or returned, bytes returned, and other available metrics.
- For sharded databases, whether query patterns use relevant vindexes and how
  vindex usage changes after index or routing changes.
- Queries with high bytes received, bytes received per query, or max bytes
  received per query, which can indicate clients sending unusually large
  statements or parameter payloads.
- Tablet time series and keyspace table-storage metrics from
  `pscale metrics tablets` and `pscale metrics keyspace-tables`.
- Unusual query volume.
- Missing SQL comment tags.
- Tag breakdowns when built-in metadata or SQLCommenter tags are present:
  `tag:key:value` filtering in the dashboard, and the `insights/tags` and
  `insights/tags/summaries` API endpoints for programmatic breakdowns.
- CLI tag and sample inspection when automation is using `pscale`:
  `pscale insights tags`, `pscale insights tags show`, `pscale insights
  tags summaries`, and `pscale insights queries samples`. Treat samples as
  sensitive evidence because they include full SQL, duration, and query
  tags.
- Deploy correlation data.

Recommend enabling or improving application query tagging so Insights can attribute queries to app, route, controller, action, job, deployment SHA, and feature.

If the customer exports PlanetScale Prometheus metrics, use
`planetscale_pods_container_status_restarts_total` for container restart
counts and `planetscale_pods_container_last_terminated_reason` for the last
termination reason. Replace alerts or dashboards built on deprecated
`planetscale_pods_container_restarts_total`; that counter can split series
when reason or role labels change and does not expose the first restart as an
increase.

### Prometheus reparent and VTOrc metrics

When Prometheus metrics are available, review primary-change and VTOrc recovery
signals:

- `planetscale_vitess_planned_reparents_total` counts planned primary
  changes, such as maintenance or operator-requested reparents.
- `planetscale_vitess_emergency_reparents_total` counts emergency reparents
  where a replica was promoted to recover from a failed primary.
- Both counters include successes and failures via
  `planetscale_reparent_result`; `planetscale_component` identifies whether
  `vtorc` or `vtctld` ran the reparent.
- For VTOrc recovery counters, `planetscale_vtorc_recovery_type` contains
  recovery names such as `RecoverDeadPrimary`, `ElectNewPrimary`, or
  `FixReplica`; do not filter for older documented placeholder values like
  `planned` or `unplanned`.
- On Vitess 23 and later, `planetscale_vtorc_failed_recoveries_total` and
  `planetscale_vtorc_successful_recoveries_total` include
  `planetscale_keyspace` and `planetscale_shard` labels.
- Use `planetscale_vtorc_detected_problems` with the recovery counters to see
  which problems VTOrc detected and what recovery action followed.

Recommend alerts and runbook checks that distinguish planned maintenance from
emergency primary promotion, correlate failures to keyspace/shard when labels
are present, and avoid stale Prometheus queries that filter
`planetscale_vtorc_recovery_type` as `planned` or `unplanned`.

### Anomalies

Review active and recent anomalies.

Recommend:

- Subscribe `branch.anomaly` webhooks to the team’s alerting or automation system.
- Route anomaly payloads to a triage workflow that drafts an issue or agent task.
- Correlate anomalies with deploy requests, application deploys, and query tags.
- Do not automatically apply schema or code changes from anomaly events; draft a proposal or PR.

### Schema recommendations

Review open schema recommendations.

For each recommendation, capture:

- Source, including whether it came from MCP/API, dashboard, webhook, or
  `pscale insights recommendations`.
- Type: add index, remove redundant index, primary key exhaustion, unused table, legacy charset/collation, or other.
- Affected table and keyspace.
- Supporting query telemetry.
- DDL.
- Expected benefit.
- Risk.
- Test plan.

Recommend implementation path:

- Convert the recommendation into an application migration or PlanetScale branch schema change.
- Confirm the proposed deploy request with the operator before opening it.
- Review generated DDL and shard impact.
- Benchmark or validate on a branch.
- Deploy with safe migrations.
- Monitor Insights and anomaly state after deployment.
- Dismiss a recommendation with `pscale insights recommendations dismiss`
  only when it is stale, intentionally not applicable, or superseded by a
  tracked change. Include the reason and require the same approval as any
  other state-changing recommendation workflow action.

Do not apply recommendations directly.

### Backups and restore

Check backup posture and restore runbooks.

Recommend:

- Verify automated backups exist.
- Review scheduled backup policies with `pscale backup policy list/show`
  where available.
- Record which backups are protected from deletion.
- Run a non-production restore drill periodically.
- Document restore target, RPO/RTO expectation, and application cutover plan.
- For sharded databases, document shard-aware restore expectations.
- Treat `pscale backup policy create/update/delete` as a recovery-posture
  change requiring approval, especially for production or sharded databases.
- Protect backups that must be retained for a restore drill, audit, or
  incident hold, and document who may later remove that protection.
- Subscribe to backup outcome webhooks so failed backups page or ticket the
  owning team and successful backups can be recorded for recovery audits.
- Document when to create a Vitess emergency backup if regular backups are
  failing or a fresh recovery point is needed immediately.
- For production branches, choose the emergency backup source deliberately:
  copy from a replica when that satisfies the recovery goal and primary load is
  a concern; copy from the primary when primary-read freshness is required.
- Treat emergency backups as manual backups for retention, billing, and restore
  planning. The CLI form is
  `pscale backup create --emergency --emergency-source primary|replica`.

Do not restore, create manual or emergency backups, or change a backup's
protected status without approval. Emergency backups copy data from the running
database and can affect current workload, especially when sourced from the
primary.

### Maintenance windows

Check scheduled Vitess maintenance with the CLI:

- `pscale maintenance list <database>`
- `pscale maintenance show <database> <schedule-id>`
- `pscale maintenance windows <database> <schedule-id>`

Recommend documenting which windows overlap high-traffic periods, schema
deployments, or incident staffing constraints, and route `branch.start_maintenance`
webhooks to the operational channel that owns those windows.

### Sharding and keyspace safety

For Vitess keyspace and sharding safety, review:

- Keyspaces and shards.
- External keyspaces attached to production branches and the source database
  ownership, network path, TLS/SSL mode, credential rotation, and backup
  responsibility for each source.
- VTTablet and MySQL keyspace parameter overrides, default values, and any
  in-progress rollout changes from `pscale keyspace parameters list` and
  `pscale keyspace parameters changes list`.
- Vschema.
- Available database regions and configured read-only regions, including
  `pscale database read-only-regions list` for the default branch.
- Keyspace tablet throttler state and replication-lag threshold.
- Cross-shard query patterns.
- Whether schema deploy requests show per-shard impact.
- Whether queries use shard-friendly access paths.
- Whether Terraform manages additional keyspaces through
  `planetscale_vitess_keyspace`, including cluster size and extra replicas,
  or imports the default keyspace to keep size and replica topology under
  review.
- Keyspace rollout settings, including `max_rollout` when exposed, so large
  keyspaces have an explicit shard concurrency policy for configuration
  rollouts. The default is one shard at a time; higher values can shorten
  rollouts but increase the number of shards changing simultaneously.
- Active or planned Vitess MoveTables workflows. Treat copy progress, replica
  traffic switch, primary traffic switch, complete, and cancel steps as
  workflow state that needs operator review and a rollback/abort plan.
- Whether per-shard sizing is enabled, which shards differ from the keyspace
  default, and the measured CPU, memory, or Metal storage pressure that
  justifies the exception. Enabling per-shard sizing changes VTTablet resource
  allocation only; it does not change key ranges, VSchema, or routing. When
  Terraform manages the keyspace, check whether `shard_cluster_sizes` on
  `planetscale_vitess_keyspace` (provider v1.23.0+, a map of shard key ranges
  to cluster sizes) is the source of truth for those exceptions, and flag
  dashboard-only per-shard sizes as drift the next apply could undo.

Recommend an agent-safe sharding review only as a proposal. Never reshard,
create or resize keyspaces (including external keyspaces), change per-shard
sizing, change vschema, alter routing, change rollout concurrency,
change/reset keyspace parameters, or advance a MoveTables workflow
automatically. Parameter tuning for imports or replication workload changes
must include the current value, default value, target value or reset, rollout
status, expected effect, and rollback plan.

Treat `pscale keyspace delete` as a destructive operator action only. Agents
may inventory keyspaces and propose cleanup, but must not delete keyspaces
without the production-data approval path in
`../planetscale-change-gates-and-approval-contract/SKILL.md`.

### Read-only regions and cluster shape

Check:

- Primary region and production branch size.
- Read-only regions configured for each keyspace, including region slug,
  cluster size, and replica count from
  `pscale keyspace read-only-regions <database> <branch> <keyspace>`.
- Whether application read traffic, analytics, agents, or regional workloads are
  expected to use read-only regions.
- Whether read-heavy, reporting, analytics, or regional workloads have an
  explicit replica strategy.
- Whether any runbooks or automation use region-scoped passwords when they need
  a fixed read-only region rather than nearest-replica routing.
- Whether dumps or diagnostics that intentionally target a specific read-only
  region use `--read-only-region <region>` instead of primary reads.

Recommend:

- Document the intended read topology before changing it.
- Prefer replicas or read-only regions for non-critical read traffic and agent
  diagnostics when the task does not require primary-read semantics.
- Use a region slug, display name, or ID consistently in automation, and record
  the chosen identifier in runbooks.
- Do not combine `--read-only-region` with `--replica`; for dumps, do not
  combine it with `--rdonly`.
- Treat creating region-scoped passwords and changing read-only-region cluster
  size or replica count as approval-required operational changes.

Read-only region cluster size and replica count changes are behavior-changing
capacity changes requiring approval; do not apply them automatically.

### Read-only (`rdonly`) replicas

Vitess production branches can add read-only replicas per keyspace in the
primary region. They serve only connections that target `@rdonly` (database
name `<keyspace>@rdonly` or `USE @rdonly`), are never promoted, do not
acknowledge commits, and reject writes.

Check:

- Read-only replica count per keyspace (applies per shard) and whether
  analytics, reporting, ETL, dump, or long-running agent diagnostic workloads
  should run on `@rdonly` instead of the replicas serving the application.
- Whether `@rdonly` clients use a **Primary**-type password with the
  **Read-only** (`reader`) role; a Replica password routes to normal replicas.
- Whether `@rdonly` clients retry `no healthy tablet available` errors and
  whether one read-only replica per shard is acceptable during restarts,
  resizes, and maintenance; queries never fall back to replicas or the primary.
- Whether jobs that need fresh data check `SELECT max_repl_lag();`.

Recommend:

- Use `@rdonly` for heavy read workloads and `pscale database dump --rdonly`
  for logical dumps that should avoid application replicas.
- Use two or more read-only replicas per shard when `@rdonly` failures are not
  acceptable.
- Do not count read-only replicas toward availability or write durability.
- Remember they cannot coexist with read-only regions, are not available on
  external keyspaces, block production-branch demotion until set to `0`, and
  are not copied to new branches or backup restores.

Changing read-only replica count (`pscale keyspace resize ... --rdonly-replicas
<n>` or API `rdonly_replicas`) is a billed topology change that blocks schema
deploys and other cluster changes on the keyspace while in progress; it
requires approval.

### VTGate capacity and configuration

Review VTGate configuration on production branches:

- Current VTGate size, count, autoscaling, max count, and target CPU
  utilization, using `pscale branch vtgate show <database> <branch>`.
- Latest resize request state from
  `pscale branch vtgate resize status <database> <branch>` when a resize may be
  queued or in progress.
- Whether recent anomalies, connection pressure, or query volume suggest VTGate
  capacity review before database-size or schema recommendations.

If Terraform is the customer's source of truth, recommend managing those
settings on `planetscale_vitess_branch` so VTGate changes are reviewed and
applied consistently.

Recommend resizing VTGates only as an explicit proposed change with expected
effect, risk, rollback/cancel plan, and post-change monitoring. Treat VTGate
resizes or autoscaling changes as behavior-changing capacity work that requires
approval. Queueing, canceling, or altering a VTGate resize is not a read-only
assessment action.

### VTTablet and MySQL settings

Review VTTablet and MySQL settings exposed on the Clusters page or through the
API when diagnosing tablet behavior, MySQL compatibility, resource usage, or
operational limits. Compare current values against documented defaults and the
customer's workload evidence before recommending changes.

Treat any VTTablet or MySQL setting change as a behavior-changing operation:
capture the exact setting, expected effect, restart or rollout implications,
rollback path, and validation plan. Do not apply these settings automatically.

### Branch and keyspace parameters

Review whether Vitess parameters are managed manually or through Terraform.
Terraform provider v1.18.0 and later can manage VTGate parameters on
`planetscale_vitess_branch`, and VTTablet and MySQL parameters on
`planetscale_vitess_keyspace`.

Recommend:

- Keep the source of truth clear: if Terraform manages Vitess parameters,
  review parameter changes as infrastructure code and avoid dashboard/API drift.
- Evaluate parameter changes for availability, performance, restart, and shard
  impact before applying them.
- Treat production parameter changes as approval-gated operational changes.

Do not change Vitess parameters without approval.

### Keyspace storage and disk scaling

Review each keyspace's disk scaling settings:

- Current disk capacity and storage usage.
- Storage limit.
- Disk scaling strategy: grow automatically, off, or shrink.
- Whether recent storage pressure, unused capacity, or billing concerns
  justify a proposed change.

PlanetScale Vitess keyspaces can grow disks automatically up to the configured
storage limit, leave disks fixed at their current size, or shrink disks to a
requested size. Shrink recreates disks at the requested size and then turns
automatic growth off; it is rejected when any disk is using more than 80% of
the requested size. Billing is based on disk capacity, not the storage limit.

Recommend storage changes only as explicit proposed changes with usage
evidence, expected billing or capacity effect, and rollback/monitoring plan.
Never change disk scaling strategy, storage limits, or requested storage
without approval.

### Database imports and MoveTables workflows

For imports from an existing MySQL database or cross-keyspace table moves,
review the external keyspace and MoveTables workflow separately from normal
schema deploy requests.

Check:

- Whether any external keyspaces are attached to production branches.
- Which MoveTables workflows exist, their source keyspace, target keyspace,
  copied tables, current state, and which keyspace currently serves reads and writes.
- Whether the import plan includes a `vdiff` verification before traffic is switched.
- Whether the dashboard Workflows page or `pscale branch vtctl move-tables status`
  is used for live progress during long-running copy and replication phases.
- Whether the runbook covers `switch-traffic`, `reverse-traffic`, `complete`,
  and `cancel`, including who can authorize each action.

Recommend:

- Use `pscale keyspace create-external` only after approving source database
  connectivity, credentials handling, SSL mode, and production branch impact.
- Use `pscale branch vtctl move-tables` for workflow operations; do not create
  new automation around deprecated `pscale workflow` commands or `/workflows`
  API endpoints.
- Verify data with `pscale branch vtctl vdiff` before switching reads or writes.
- Treat switching reads, switching writes, reversing traffic, completing, or
  canceling a production workflow as operator-controlled availability and data
  safety actions, not autonomous cleanup.
- Monitor Query Insights, anomalies, replication/copy lag, and application
  behavior during and after the switch.

### Vitess workflows and vtctl operations

Review the branch Workflows page for active or recent MoveTables and
Materialize workflows. The dashboard now shows Materialize workflows alongside
MoveTables workflows and identifies the workflow type. For Materialize
workflows, inspect stream states, replication lag, materialized tables, and
the query that feeds each table.

Use the dashboard workflow view as read-only evidence. Creating, starting,
stopping, canceling, switching traffic for, or completing workflows remains a
CLI/API operation: use `pscale branch vtctl move-tables` for MoveTables and
`pscale branch vtctld materialize` for Materialize. Treat those workflow
control operations as approval-gated, especially when production traffic or
production data is involved.

Review:

- Active and recent Workflows-page entries for MoveTables and Materialize.
- Whether operators understand that Materialize workflows can be inspected in
  the dashboard while creation, start/stop/cancel, and other workflow control
  remain CLI/API operations.
- Whether `pscale branch vtctl`/`vtctld` usage is documented for supported
  operations such as MoveTables, Materialize, Lookup Vindex, VDiff,
  PlannedReparentShard, tablet listing, and shard tablet-control updates.
- Whether operational runbooks classify vtctl commands by impact before they
  are run.

Recommend:

- Use read-only list/show/status vtctl commands and the Workflows page for
  assessment and incident context.
- Require explicit operator approval before creating, starting, stopping,
  cancelling, cutting over, or otherwise changing Vitess workflows.
- Treat VDiff as an operational job that can consume database resources; run
  it only with an approved target, time window, and validation purpose.
- Treat PlannedReparentShard and shard tablet-control updates as
  availability- or routing-impacting operations requiring named target
  confirmation, rollback plan, and post-change monitoring.
- Prefer normal deploy-request and workflow review paths for planned schema,
  routing, and materialization work.

## Webhook recommendations for Vitess

Evaluate and recommend webhooks for:

- `branch.anomaly`
- `branch.primary_promoted`
- `branch.ready`
- `branch.sleeping`
- `backup.succeeded`
- `backup.failed`
- `cluster.storage`
- `keyspace.storage`
- `deploy_request.opened`
- `deploy_request.queued`
- `deploy_request.in_progress`
- `deploy_request.pending_cutover`
- `deploy_request.schema_applied`
- `deploy_request.errored`
- `deploy_request.reverted`
- `deploy_request.closed`
- `branch.schema_recommendation` if available in the webhook API for the customer’s database
- `insights_agent_run.completed`
- `insights_agent_run.skipped`
- `insights_agent_run.failed`
- `insights_agent_run.canceled`

Recommended destinations:

- Alerting for anomaly, primary promotion, backup failures, storage, and deploy errors.
- Slack or internal notifications for deploy request lifecycle and successful backup audit events.
- Triage for `deploy_request.errored` events that distinguishes retryable
  partial table failures from failures that require a new deploy request.
- Owner alerts for Insights Agent run failures.
- Agent intake queue for schema recommendations, anomalies, backup failures,
  and completed Insights Agent runs, with local PR drafts or reports by default.

## Output

Return:

- Current Vitess safety posture.
- Missing safety features.
- Recommended workflow.
- Recommended webhook subscriptions.
- Schema recommendation triage table.
- Deploy safety gaps.
- VTTablet/MySQL setting gaps, if any.
- Keyspace disk scaling and storage findings.
- Parameter management and Terraform source-of-truth gaps.
- Proposed changes requiring approval.

End with:

“No Vitess changes have been applied.”
