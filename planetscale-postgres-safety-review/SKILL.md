---
name: planetscale-postgres-safety-review
description: Review PlanetScale Postgres for Traffic Control, query tags, roles, pg_strict, backups/PITR, private connectivity, webhooks, branches, and safe agent operation.
---

# Postgres safety review

## Purpose

Recommend best practices for a PlanetScale Postgres database. Focus on availability protection, application isolation, recovery, safe automation, and observability. Do not apply changes.

## Branch and schema workflow

PlanetScale Postgres branches do not use Vitess-style deploy requests. Schema changes are made directly to each branch, and production schema changes should be managed through the application’s normal migration workflow with a branch validation step.

Check:

- Whether a development or test branch exists.
- Current development branch count and whether the database's configured
  development branch limit leaves room for migration-test branches. The
  default limit is 100 and the setting can range from 1 to 5,000.
- Whether branches are empty or restored from backup.
- Whether deletion protection is enabled for the database and critical
  branches.
- Whether incident drills need point-in-time restore branches created with
  `pscale branch create ... --restore-point`; the flag is Postgres-only,
  requires either `--restore` or `--from`, and cannot be combined with
  `--seed-data`.
- Whether dedicated read replicas exist, their regions, and whether any
  migration or workload-split plan depends on detaching one.
- Whether migrations are tested against a branch before production.
- Whether application migrations are reversible or have a documented rollback strategy.
- Whether production DDL is manually reviewed.
- Whether any active or recent switchovers need read-only follow-up with
  `pscale branch switchover list` and `pscale branch switchover show`.

Recommend:

- Create or use a non-production branch for migration testing.
- Keep test and proposal branches short-lived; if the development branch
  limit is close or reached, recommend cleanup before raising the cap.
- Run migration validation and application tests against that branch.
- For imports or larger Postgres migrations, use the PlanetScale Discovery Tool
  report with the public PlanetScale Migration Assessment Tool to identify
  compatibility blockers, migration complexity, and recommended next steps
  before choosing the migration path. The assessment runs client-side; still
  treat the report as customer data and do not generate or upload one without
  approval.
- Treat production migration application as an explicit human-approved deployment step.
- Use PITR/backup restore branches for incident recovery, not as an automatic rollback mechanism.
- Enable deletion protection for production databases, production branches, and
  other long-lived branches that should not be removable in a single step.
- If Terraform manages branches, keep `deletion_protected` in Terraform for
  `planetscale_postgres_branch` resources so disabling protection is reviewed
  as infrastructure code before a branch resource can be removed.
- Use switchover list/show output to monitor operator-started switchovers by
  ID; starting a switchover remains an operational action requiring approval.
- Treat detaching a dedicated read replica as an irreversible topology
  change: it becomes an independent writable branch, stops replicating from
  its parent, and needs its first backup to finish before restore/PITR and
  new replica operations are available on that branch.

Do not create branches, run migrations, disable deletion protection, delete
protected resources, or restore backups without approval. Do not detach
dedicated read replicas without explicit approval; for production moves,
confirm replication lag and the write-cutover plan first.

## Database deletion safety

Check whether the database or organization requires two administrators to
approve database deletion. If the organization has at least two
administrators, recommend enabling the requirement at the organization level
so new databases inherit it. Changing the setting requires approval; deleting
a production database remains a never-autonomous operation.

## Branch topology and replicas

Check:

- Branch size and replica count.
- Whether production is single-node (`replicas = 0`) or high availability
  (`replicas` from 2 to 8, or the cluster-size default when unset).
- Whether Terraform manages Postgres branches with the
  `planetscale_postgres_branch.replicas` attribute.

Recommend:

- Align production replica topology with the customer's availability target.
- Keep Terraform as the source of truth when it already manages branch
  topology; review replica changes like other infrastructure changes.
- Treat branch size and replica topology as availability-affecting changes.

Do not change branch size or replica topology without approval.

## Primary movement and switchovers

Postgres branches can perform an on-demand switchover to move the primary. Use
this for planned primary movement or to verify that the application tolerates a
primary change before depending on unplanned failover behavior.

Check:

- Current primary and replica topology.
- Whether an eligible replica exists; without replicas, a switchover restarts
  the single instance in place.
- Whether the application, poolers, and connection retry behavior tolerate a
  primary change or restart.
- Whether a switchover runbook names the target branch, candidate replica if
  any, expected client impact, monitoring, and rollback/escalation path.
- Whether switchovers have been tested outside production.

Recommend:

- Rehearse switchovers on a non-production branch when possible.
- Schedule production switchovers in a planned maintenance window unless they
  are part of an approved incident procedure.
- Prefer automatic candidate selection unless the operator has a specific
  replica target and has confirmed its region and health.

Do not trigger a switchover without approval. Production switchovers can move
the primary or restart the branch and should be treated as availability-impacting
operations.

## Cloud provider and region

Check:

- Cloud provider and region.
- Whether the provider/region supports the required PlanetScale Postgres
  features.
- Whether an existing database move to another provider is being requested.

PlanetScale Postgres can be created in Azure regions as well as AWS and
Google Cloud regions. Azure-hosted Postgres databases retain high
availability, branching, Query Insights, automated backups, and Metal cluster
support. Moving an existing database to Azure requires contacting
PlanetScale support; do not present it as an agent-executable migration.

Do not create databases or initiate provider/region moves without approval.

## Logical replication slots

Check whether logical replication slots are used for downstream replication,
change-data-capture, or external consumers.

Recommend:

- Do not ask operators to configure the removed `patroni.slots` cluster
  parameter; PlanetScale detects Postgres logical slots automatically.
- Keep failover support enabled on logical slots that must survive switchovers
  and failovers.
- Document which external consumers own each logical slot and how lag is
  monitored.

Do not create, drop, or change failover support for logical slots without
approval.

## Roles and least privilege

Check whether the application connects with the default role. Use
`pscale role default <database> <branch>` when CLI access is available so the
default can be inspected without rotating or exposing credentials. Flag
application use of the default role as a safety gap. For targeted role
inventory, `pscale role list <database> <branch> --name <substring> --status
<active|renewable|expired>` can narrow Postgres roles by name substring and
credential status without changing roles.

Recommend:

- Use user-defined application roles, not the default role, for application servers.
- Separate roles by service, environment, and access pattern.
- Use read-only roles for analytics, dashboards, reporting, and agents that do not need writes.
- Use short-lived or purpose-limited roles for automation.
- Grant the `REPLICATION` attribute only to roles used for approved logical
  replication or CDC workflows; do not give it to application, analytics, or
  agent roles as a convenience permission.
- For long-lived PlanetScale service tokens used by automation, scope database
  permissions narrowly, set expirations where appropriate, and restrict use to
  known IPv4 egress addresses/CIDR ranges when that egress is stable.
- When Terraform manages PlanetScale Postgres roles, prefer
  `planetscale_postgres_redacted_branch_role` for roles whose password should
  stay out of Terraform state; reset the password through the API or dashboard
  and store it in the team's secret manager.
- Document credential rotation without application downtime.

Do not create, reset, delete, rotate, or add replication capability to roles
without approval.

## pg_strict

Check whether pg_strict is enabled for application roles.

Recommend enabling pg_strict for production application roles when the workload can tolerate blocking dangerous `UPDATE` or `DELETE` without `WHERE`.

Recommended rollout:

1. Enable warning mode or evaluate in non-production where possible.
2. Fix queries that would be blocked.
3. Enable strict blocking for application roles.
4. Document approved one-off override procedure.

Do not enable pg_strict without approval because it can block application queries after new connections are established.

## Query Insights and pginsights

Review:

- Slow queries.
- High rows-read queries.
- High CPU query patterns (`sort=cpuTime` or `sort=percentCpuTime` on the
  Insights API).
- Metric trends on query detail pages, using the Insights graph tab or
  query-table sparklines for the metric under investigation: CPU or I/O time,
  rows read or returned, block cache hit ratio, bytes returned, and total time.
- Query-pattern time series, table storage, and tag-set metrics from
  `pscale metrics queries`, `pscale metrics tables`, and
  `pscale metrics tags` when CLI access is the available interface.
- High-frequency queries.
- Erroring queries.
- Individual query executions, fingerprint summaries, and Traffic Control
  budgets affecting a fingerprint via
  `pscale insights queries samples/show/summary/traffic-budgets`.
- Active anomalies.
- If CLI access is available, gather the same read-only evidence with
  `pscale insights queries`, `pscale insights errors`, and
  `pscale insights anomalies`.
- Postgres server logs for the relevant incident or assessment window.
- Query tags.
- Whether literal/raw query collection is enabled.

For infrastructure pressure, use the Postgres Metrics dashboard alongside
Query Insights. Instance, storage, and PgBouncer graphs have separate tabs with
shareable URLs; include those links as evidence when a finding depends on CPU,
memory, IOPS, storage growth, connection pool pressure, WAL archival, or
replication lag. When investigating a specific replica or PgBouncer, select it
from the topology diagram so the matching tab and graphs are highlighted before
capturing evidence.

Raw query collection is governed by the `pginsights.raw_queries` cluster
parameter, configured per branch. Inspect branch parameters with
`pscale branch parameters list <database> <branch> --org <org> --format json`
or in the dashboard Extensions tab. The database API object also carries an
`insights_raw_queries` field; when the two differ, the cluster parameter is the
effective collection state. Report the effective state only — never describe
the two surfaces as a contradiction or inconsistency.

Recommend:

- Treat raw query collection as a capability, per
  `../planetscale-query-insights-and-tags/SKILL.md`: when pattern-level data cannot
  isolate a pathological invocation, raw collection is the mechanism that
  can. Where the customer's data-handling requirements constrain it,
  scoped enablement (incident windows, defined retention) and leaving
  collection disabled are both valid outcomes; record the rationale.
- Use tags for attribution and raw collection for invocation-level
  drill-down; they are complementary instruments.
- Use deploy SHA and route/job tags to correlate regressions with application deploys.
- Interpret the dashboard CPU/memory graph's Memory % as excluding
  reclaimable cache such as page cache. Use the detailed Memory panel, OOM
  events, and Prometheus memory metrics when cache-inclusive pressure matters.
- If the customer exports PlanetScale Prometheus metrics, use
  `planetscale_pods_container_status_restarts_total` for container restart
  counts and `planetscale_pods_container_last_terminated_reason` for the
  last termination reason. Replace alerts or dashboards built on deprecated
  `planetscale_pods_container_restarts_total`; that counter can split
  series when reason or role labels change and does not expose the first
  restart as an increase.

Use `planetscale_get_postgres_logs` through MCP when Postgres behavior needs
server-log evidence. Start with the smallest useful window and filter by log
level, server role, pod, or LogsQL query before broadening. Logs are
diagnostic evidence for errors, warnings, checkpoint activity, restarts, and
role-specific symptoms; treat raw log lines as sensitive operational context
and summarize only the facts needed for the report.

## Query tags

Evaluate whether SQL comments contain structured SQLCommenter tags.

Recommend tags that support both Insights and Traffic Control:

- `application`
- `service`
- `route` using normalized route templates, not concrete URLs
- `controller` and `action` where relevant
- `job` or `queue` for background workers
- `feature` for expensive features like exports or reports
- `environment`
- `release_sha`
- `tenant_tier` only if cardinality is bounded
- `source` for agents, scripts, BI tools, integrations, and MCP

Avoid high-cardinality or sensitive tags:

- User ID
- Request ID
- Email
- Session ID
- Tenant ID unless explicitly bounded and accepted
- Raw URL paths with identifiers
- Access tokens, secrets, or API keys

## Database Traffic Control

For Postgres, recommend Traffic Control when the database has any of these patterns:

- Public or customer-triggered expensive features.
- Exports, reports, analytics, or ad hoc search sharing the OLTP database.
- Background jobs that can starve interactive traffic.
- Third-party integrations with unpredictable query volume.
- Agent-generated queries.
- Known query fingerprints that occasionally run away.
- Tenant or route classes that need bounded database resource use.

Default recommendation:

- Inventory current budgets with `pscale traffic-control budget list
  <database> <branch> --org <org>`, optionally adding
  `--fingerprint <fingerprint>` for a known offender.
- Start budgets in `warn` mode.
- Use query tags where possible.
- Use missing-value tag rules for traffic where required tags are absent or empty.
- Use fingerprint-specific rules for known offenders.
- Use enforce mode only after observing warnings and confirming no critical traffic is blocked.
- Maintain an emergency disable procedure.

Do not create budgets or enforce rules without approval.

## Backups and PITR

Check:

- Automated backup schedule.
- Scheduled backup policies via `pscale backup policy list/show`.
- Retention window.
- WAL/PITR availability.
- Manual backups that prevent deletion.
- Which backups are protected from deletion.
- Restore drill history.
- Restore branch storage settings, including IOPS and throughput where
  applicable.
- Recovery runbook.

Recommend:

- Confirm default backups meet the customer’s RPO/RTO.
- Increase retention or add backup schedules if the customer’s recovery window exceeds defaults.
- Treat `pscale backup policy create/update/delete` as a backup-posture
  change requiring named approval and review of retention, schedule, and
  target branch or production scope.
- If Terraform is the customer's source of truth, manage backup policies in
  Terraform so retention and schedule changes are reviewed with the rest of
  the infrastructure code.
- Run a restore drill to a new branch.
- For large restores on AWS network-attached storage, choose explicit restore
  IOPS and throughput when needed (`pscale backup restore --storage-iops
  <iops> --storage-throughput <MiBps>`) instead of upsizing the cluster solely
  to reduce restore time. The settings remain on the restored branch and can be
  changed later.
- Document the exact application cutover procedure after restore.
- Protect backups that must be retained for a restore drill, audit, or
  incident hold, and document who may later remove that protection.
- Subscribe to backup outcome webhooks so `backup.failed` alerts the owning
  team and `backup.succeeded` can support recovery audit evidence.

Do not restore, create emergency backups, or change a backup's protected
status without approval. Emergency backups may affect performance and should
be treated as an operational action.

## Maintenance windows and restart notices

Check:

- The branch's weekly maintenance window.
- Whether any upcoming maintenance requires a Postgres restart.
- Notice state, including the deadline and whether administrators have
  received the 7-day and 3-day emails for restart-requiring maintenance.
- Whether the scheduled maintenance has already been moved, and how many
  reschedule attempts remain when that information is available.
- Whether an operations owner will be available during the selected window.
- The branch's **Failover strategy** parameter. With `manual`, planned
  maintenance restarts replicas, then waits with a pending-switchover banner
  until someone starts the switchover from the banner, CLI, or API. Emergency
  failovers (primary failure, node going away) still happen immediately.
- Whether a `manual` branch currently has a pending switchover and who owns
  starting it.

Recommend:

- Align the weekly window with the team's lowest-traffic and staffed
  operational period.
- Treat a scheduled restart as an availability event even when PlanetScale
  sends advance notice.
- Use the dashboard or API to move restart-requiring maintenance before its
  deadline when the selected window conflicts with business or incident
  constraints; a scheduled maintenance item can be moved up to 3 times.
- Document who receives the maintenance emails and how the team confirms
  application readiness before the window.
- Do not treat every maintenance window as a restart; routine maintenance can
  run in the window without restarting Postgres.
- Consider `manual` failover strategy when the team needs to control the
  moment of the planned primary switchover; pair it with an owner and runbook
  so pending switchovers do not stall maintenance. Do not rely on it to defer
  emergency failovers.

Do not change the maintenance window, the failover strategy parameter, or
reschedule maintenance without approval. Starting a pending switchover is an
availability-impacting operation that also requires approval.

## Minor versions and security maintenance

Check:

- Current Postgres major/minor version for production branches.
- Whether any platform maintenance/security minor-version upgrade is pending,
  recently completed, or blocked by maintenance scheduling.
- For Neki, whether the database is on Postgres 18.7 or newer.

As of 2026-11-13, new PlanetScale Postgres databases use patched upstream minor
versions 17.12 or 18.7, existing PlanetScale Postgres databases are being
upgraded to those versions through platform maintenance, and Neki runs Postgres
18.7.

Recommend:

- Treat older observed minor versions after the upgrade window as follow-up
  evidence to verify with PlanetScale support or maintenance status, not as a
  customer-applied database setting.
- Coordinate any restart-requiring maintenance with the customer’s approved
  maintenance-window process.

## Major version upgrades

PlanetScale Postgres upgrades major versions (currently 17 to 18, latest minor
only) on a dedicated read replica, not on the primary cluster. The upgrade
detaches the replica into a new primary, upgrades it, and rebuilds its other
replicas; the old database stays available.

Check:

- Whether a dedicated read replica exists or must be provisioned for the
  upgrade.
- The cutover path: logical replication from the old primary (recommended for
  most production databases) or a write freeze until the replica catches up.
- For logical replication: every table has a primary key, failover-enabled
  slots are configured, no DDL runs on the primary until cutover, slot WAL
  retention on the primary is monitored, and sequence values are copied
  before cutover.
- Extension compatibility, since extensions are updated to their latest
  versions during the upgrade.

Recommend:

- Cut over only after the upgraded branch's replicas are rebuilt and its first
  backup completes. Until then it runs without HA and cannot be restored from
  backup or PITR; PITR also cannot restore across the upgrade.
- Drop the upgrade subscription, slot, publication, and replication role after
  cutover.

Do not upgrade a dedicated read replica's major version without approval. It
has the same irreversible detach effects as detaching the replica.

Do not reschedule maintenance or change version-related settings without approval.

## Storage configuration

Check:

- Minimum storage.
- Maximum storage.
- Storage autoscaling state.
- Provisioned IOPS and throughput.
- Current storage utilization and recent `cluster.storage` events.
- Whether Terraform is the source of truth through the
  `planetscale_postgres_branch` resource.

Recommend:

- Set storage limits, autoscaling, IOPS, and throughput from measured
  utilization, growth rate, and workload characteristics.
- If Terraform is the customer's source of truth, manage Postgres storage
  settings with PlanetScale Terraform provider v1.16.0 or later so drift is
  visible in review.
- Keep dashboard or API changes synchronized back to Terraform before the next
  apply when Terraform manages the branch.
- Review storage configuration alongside connection, query, and Traffic
  Control findings when diagnosing resource pressure.

Do not change storage limits, autoscaling, IOPS, or throughput without
approval. Production storage changes can affect availability, performance, and
cost.

## Metal sizing and storage capacity

For Postgres Metal databases, review whether the current instance family and
cluster size match the workload's CPU, memory, and storage growth. When local
NVMe capacity is the primary constraint, consider storage-dense `i8ge` Metal
sizes before treating storage pressure as only a cleanup or backup-retention
problem.

Do not resize a database or change replica topology without approval.

## Database sleep and wake

Sleep and wake for PlanetScale Postgres are availability-changing operations.
Sleeping shuts down every branch, closes open connections, and leaves the
database unavailable until it is woken. Before sleep, PlanetScale archives
recent writes; every branch needs a successful scheduled backup before the
database can sleep.

Check:

- Whether the database is sleeping, waking, or intentionally kept awake.
- Whether any sleep usage is limited to databases that are not serving active
  application traffic.
- Whether owners understand that sleep is not a rollback or incident recovery
  mechanism.

Recommend sleep only for intentionally idle Postgres databases where the
unavailability is acceptable. Do not sleep or wake a database without approval;
production sleep/wake needs the same confirmation, rollback, and monitoring
discipline as other availability-impacting actions.

## Connections, pooling, and network safety

Check:

- Whether app uses direct port 5432 or PgBouncer port 6432.
- Whether read-heavy, analytical, agent, or regional workloads target
  primary-cluster replicas or named dedicated read replicas instead of the
  primary when they do not require read-your-writes semantics.
- Whether read-only jobs use generic replica routing (`|replica`) or a
  specific stable replica token (`|r-...`) in the Postgres username.
- Whether connection pool size matches runtime and deployment model.
- Whether serverless or edge environments can create connection storms.
- Dedicated PgBouncer topology from `pscale pgbouncer list/show`: target
  (`primary`, `replica`, or affinity mode), size, replica count (including
  any per-availability-zone counts), and current resize state.
- Whether dedicated PgBouncers are dashboard-managed or Terraform-managed,
  and whether the configured size, target, replica count, and parameter
  overrides match the workload.
- Whether per-zone PgBouncer counts (`replicas_per_zone`, Beta in the API)
  match where client connections actually arrive: zones receiving most
  connections may need more PgBouncers, while uneven counts can leave a zone
  under-pooled if traffic shifts there during a failover or zone outage.
- Whether dedicated replica PgBouncers target primary, replica, or
  replica-with-availability-zone-affinity, and whether affinity still matches
  the application's locality and failover requirements.
- Live connection/session pressure through MCP
  `planetscale_list_live_connections` or `pscale branch connections top`,
  including blockers and idle-in-transaction sessions when diagnosing active
  incidents.
- Live sessions in the dashboard Connections page when a human or browser
  workflow is already part of the assessment, especially blocked-query details.
- Live database-health checks through read-only `pscale inspect` diagnostics:
  `inspect all` for a combined report, or individual checks for locks,
  long-running queries, table/index size, unused or redundant indexes, bloat,
  vacuum stats, and replication slots. Capture findings as evidence; do not
  cancel sessions, vacuum, reindex, or otherwise mutate without approval.
- PgBouncer connection and pool pressure in the Metrics dashboard's PgBouncer
  tabs, especially waiting client connections and server-pool saturation.
- Whether private connectivity is configured.
- Whether IP restrictions are configured, via
  `pscale database ip-restriction list/show` or the database-level API,
  including descriptions and role/schema scoping.
- Whether hosted MCP query access is expected; if so, all four MCP egress
  addresses must be allowlisted as `/32` CIDRs:
  `104.28.1.231`, `104.28.1.232`, `104.28.1.233`, and `104.28.1.234`.
- Whether public access remains available unexpectedly.
- Whether high public network egress email notifications reach the operators
  responsible for cost and traffic-anomaly review.
- Authentication-attempt patterns when investigating login failures or
  unexpected access, using `pscale audit-log auth-attempts download` only
  after the operator approves the time window, filters, storage path, and
  handling of client IPs and credential identifiers.

Recommend:

- Use PgBouncer for high-churn application connections where transaction-pooling limitations are acceptable.
- Use direct connections for session-dependent features that PgBouncer transaction mode cannot support.
- Use dedicated PgBouncers when branch-level pooling needs explicit sizing,
  primary/replica targeting, or replica availability-zone affinity. Create,
  resize, cancel resize, or delete them only through an approved change plan.
- If Terraform is the customer's source of truth, manage dedicated Postgres
  PgBouncers with `planetscale_postgres_bouncer` so size, target (`primary`,
  `replica`, or `replica_az_affinity`), replica count, and parameter overrides
  are reviewed as infrastructure code and drift is detected.
- When most connections arrive in one availability zone, consider adding
  dedicated PgBouncers only in that zone (dashboard, or `replicas_per_zone`
  (Beta) in the API) instead of scaling every zone. Keep enough PgBouncers in
  other zones to absorb traffic during zone failures, and treat per-zone count
  changes as pooling changes that need an approved change plan.
- For dedicated replica PgBouncers, enable or disable connection availability
  zone affinity deliberately: it can now be switched after creation, but it
  changes connection routing behavior and should be reviewed like other pooling
  or replica-target changes.
- Use read-only connection targets for read-heavy workloads that can tolerate
  stale reads; do not route read-after-write paths, migrations, or operational
  verification queries to replicas.
- Use stable replica tokens only when a reporting job, backfill, or diagnostic
  needs the same replica across maintenance or resize. Make callers retry:
  token connections do not fall back to another replica, and if the replica is
  promoted they connect to the new primary.
- Use provider-specific private connectivity where PlanetScale supports it
  for the database's cloud provider and deployment, such as AWS PrivateLink,
  GCP Private Service Connect, or Neki VPC peering. For Azure-hosted Postgres
  databases, verify the current PlanetScale docs or support guidance before
  recommending a private connectivity mechanism.
- For Neki VPC peering, document client DNS behavior: use the provided
  private hostnames, respect DNS TTLs, configure fallback from per-zone
  hostnames, and remember that peering does not disable the public endpoint.
- Be explicit that private connectivity does not automatically block public access; IP restrictions or equivalent controls are required for private-only posture.
- Use IP restrictions to reduce public exposure.
- Add descriptions to IP restriction rules so owners can understand the
  intended workload, source network, and review context. Use role/schema
  scoped rules when different application roles or schemas need different
  network posture; leave role/schema empty only when the CIDR policy is
  intentionally global.
- Treat IP-restriction create/update/delete commands as network access changes
  that can interrupt applications and must name the CIDRs, role scope, and
  rollback entry.
- For Postgres databases that use IP restrictions and need hosted MCP query
  access, add every hosted MCP egress address above; partial allowlisting can
  cause intermittent or complete MCP query failures.
- Use public egress notifications as an investigation trigger, then correlate
  with Insights `egressBytes`, application deploys, workload changes, and
  network posture before recommending traffic or connectivity changes.

Do not change network restrictions, PgBouncer targets, PgBouncer affinity, or
per-zone PgBouncer counts without approval. Network and pooling changes can break application
connectivity or shift traffic unexpectedly. Do not cancel running queries or
terminate connections from the dashboard without explicit approval for the
named branch/session; those actions can interrupt application work.

Do not export or share raw authentication-attempt reports without approval.
Summaries should aggregate by outcome, branch, connection path, and approved
time window unless specific client IPs or usernames are required for the
investigation.

## Dedicated read replicas

For production Postgres branches, check:

- Dedicated read replica inventory: name, state, region, cloud provider,
  replica count, cluster size, storage settings, supported Postgres
  parameters, private host/service metadata, and recent change history.
- Whether each dedicated read replica is in the same cloud provider as the
  primary branch; replicas may be in the primary region or another region from
  that provider, but not a different cloud.
- Whether clients connect through the named dedicated read replica target. The
  host and username differ from the primary cluster, and generated usernames
  end in `|replica` for that selected replica cluster.
- Whether workloads using the replica tolerate asynchronous replication lag and
  temporarily stale results. Dedicated read replicas reject `INSERT`,
  `UPDATE`, `DELETE`, and other writes.
- Whether replica-specific parameters are set at or above corresponding
  primary-cluster values, and whether restart impact is acceptable before a
  parameter change.
- Whether cross-region dedicated read replica traffic and per-instance storage
  costs are understood.
- Whether Prometheus dashboards distinguish dedicated replica metrics with
  `planetscale_database_branch_id` for the replica and
  `planetscale_upstream_database_branch_id` for the parent branch.

Recommend:

- Use dedicated read replicas when primary-cluster replicas are not enough to
  isolate sustained read-heavy, analytical, agent, reporting, or regional read
  traffic from the primary cluster.
- Prefer Terraform management with `planetscale_postgres_read_only_replica`
  when Terraform is the customer's source of truth.
- Keep connection strings and service discovery explicit about which workloads
  target the primary, primary-cluster replicas, or named dedicated read
  replicas.
- Monitor replication lag and stale-read tolerance as part of the rollout plan.

Do not create, update, resize, change storage for, change parameters for, or
delete a dedicated read replica without approval. Deleting one is irreversible
and stops its connection endpoint.

## Cluster parameters

Review configured cluster parameters when the assessment includes
operational tuning or restart-sensitive settings. `huge_pages` can be
enabled for PlanetScale Postgres on supported cluster sizes to reduce the
memory and CPU overhead of managing PostgreSQL shared memory.

Recommend parameter changes only when the use case is clear and the
availability impact is accepted. For `huge_pages`, verify the current
cluster size supports it and that the `shared_buffers` combination is
valid; if support cannot be verified from the dashboard or API, mark it
"not assessed" rather than assuming it is available.

Before proposing a parameter change, inspect the branch parameter listing for
`requires_update`; if it is true, plan the required branch maintenance before
the parameter change and state that this requirement is separate from restart
impact. Branch parameter changes can be queued through
`pscale branch resize --parameters <namespace.name=value>`; the
`--parameters` flag is repeatable and can be combined with size or replica
changes in the same request. Use
`pscale branch resize status <database> <branch> --org <org> --format json` to
inspect a queued change and
`pscale branch resize cancel <database> <branch> --org <org> --format json` only
with approval.

Restart-required parameter changes use PlanetScale's rolling restart
process on production clusters: replicas are restarted first, a replica is
promoted, and the former primary is restarted. This minimizes downtime but
still creates a brief unavailability window during switchover, and direct
database connections are terminated. Confirm application retry behavior
before recommending a production restart-required parameter change. When
Terraform is the customer's source of truth, Postgres branch parameters can be
managed there, but parameter changes still require the same approval and
restart impact review as CLI, dashboard, or API changes; keep branch parameter
state aligned with approved dashboard/API changes.

Do not change cluster parameters without approval. Treat restart-required
parameter changes, including `huge_pages`, as availability-affecting
operational changes.

## Extensions

Review enabled and available extensions relevant to safety, observability,
and workload or migration compatibility:

- `pginsights`
- `pg_strict`
- `pg_stat_statements`
- `auto_explain`
- `pg_squeeze`
- `pg_cron`
- `pg_partman_bgw`
- `pg_hint_plan`
- `roaringbitmap`, if compressed bitmap set operations are part of the
  workload or migration requirements
- `tin` (TIN) for PlanetScale Postgres full-text search, when native Postgres
  full-text search with BM25 ranking is a core production workload and search
  relevance and ranked retrieval belong in the database
- Lead, when CI, development, or staging needs the same full-text search
  behavior as TIN without depending on PlanetScale production infrastructure
- TimescaleDB, if time-series features are relevant

Use `pscale branch extensions list <database> <branch>` to list extensions
available on the branch's cluster image before recommending activation.
Recommend extensions only when use case is clear. `auto_explain` is available
for PlanetScale Postgres and can log execution plans for slow queries when
configured with parameters such as `auto_explain.log_min_duration`; recommend
it when slow-query plan capture would materially improve diagnosis and the
logging volume is acceptable. When Terraform is the customer's source of truth,
Postgres supported extensions can be managed there, but extension changes still
require the same approval and restart impact review as CLI, dashboard, or API
changes. Some extension activation paths require dashboard changes and database
restarts; do not enable them without approval.

For Neki configuration profiles, supported extensions such as pgvector can be
managed by name in Terraform or with
`pscale branch config-profile update --extensions=...` while changing related
parameters in the same update. Treat the extension list as replace-on-write:
omit it to leave extensions unchanged, use an empty list or empty flag value to
disable optional extensions, and do not combine the extension-list interface
with direct `shared_preload_libraries` or `session_preload_libraries` settings
in the same configuration.

For search-heavy applications, evaluate whether TIN indexes can replace
ad hoc full-text search patterns that produce high latency, high CPU, or high
rows-read findings. Treat activation and index creation as normal approved
schema/extension work with migration testing and rollback planning.

For TIN search indexes:

- Prefer TIN over Lead for production full-text search. Use Lead only for
  offline and pre-production (CI, development, and staging) test parity; it
  has the same search features as TIN but can become slow once indexed text
  grows beyond a few MB, so do not recommend Lead for production workloads.
- Consider `WITH (stemmer = 'en')` or another supported Snowball language
  when the application expects inflected words to match the same term. The
  setting is per index and optional.
- For ranked searches, keep bounded top-k scans by ordering first by
  `tin.score(ctid)`, then by stable tie-breakers such as a unique `id`.
- To pick up a newer TIN library on an existing cluster, the cluster must be
  updated or restarted onto the new library and each database using TIN must
  run `ALTER EXTENSION tin UPDATE;`.
- If stemming is enabled or changed on a populated index, include `REINDEX`
  in the proposed maintenance plan and state its operational impact.

## Webhook recommendations for Postgres

Evaluate and recommend webhooks for:

- `branch.anomaly`
- `branch.out_of_memory`
- `branch.primary_promoted`
- `branch.primary_switchover_imminent`
- `branch.ready`
- `branch.start_maintenance`
- `backup.succeeded`
- `backup.failed`
- `cluster.storage`
- `database.access_request`
- `branch.schema_recommendation`
- `webhook.test` for setup validation
- `insights_agent_run.completed`
- `insights_agent_run.skipped`
- `insights_agent_run.failed`
- `insights_agent_run.canceled`

Recommended automation behavior:

- Alerts: anomaly, out-of-memory, primary promotion, planned switchover or
  restart notice, backup failure, storage, maintenance.
- Owner alerts: Insights Agent run failures.
- Agent intake: anomaly, schema recommendation, backup failure. Use
  `branch.schema_recommendation` to start the Postgres migration PR flow
  when PlanetScale creates a new recommendation.
- Follow-up queue: completed Insights Agent runs that produce reviewable
  issues, PRs, or change plans.
- Audit trail: successful backup completion where RPO/RTO reporting needs evidence.
- Human approval: any generated Traffic Control, schema, role, network,
  maintenance scheduling, or storage configuration change.

## Output

Return:

- Current Postgres safety posture.
- Cloud provider and region fit.
- Highest-risk availability gaps.
- Logical replication slot posture, when slots are used.
- Recommended Traffic Control plan.
- Recommended role and pg_strict plan.
- Recommended backup/PITR plan.
- Recommended maintenance-window and storage-configuration plan.
- Recommended sleep/wake posture plan.
- Recommended network posture plan.
- Recommended query tagging plan.
- Proposed changes requiring approval.

End with:

“No Postgres changes have been applied.”
