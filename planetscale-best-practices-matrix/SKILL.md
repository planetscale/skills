---
name: planetscale-best-practices-matrix
description: A concise feature matrix for deciding which PlanetScale safety, observability, and automation recommendations apply by engine.
---

# Best-practices matrix

## Purpose

Map database findings to recommended PlanetScale features. Recommend changes only.
Wait for the operator to confirm the change IDs and plan after the audit
before applying changes.

## Cross-engine recommendations

### Query Insights and branch metrics

Recommend for every production database:

- Use branch metrics (`pscale metrics report`, `show`, `instant`, or the
  `/metrics` API) to establish workload, latency, error, connection, storage,
  and engine-utilization trends for the review window.
- Review slow, expensive, high-frequency, and erroring query patterns.
- Use MCP query-error tools or the Insights errors API to group failing
  queries by error fingerprint and inspect selected failed executions.
- For Postgres, sort Insights by CPU (`sort=cpuTime` on the Insights API)
  when diagnosing CPU pressure.
- Use public Query Insights API endpoints when automation needs dashboard-backed
  query statistics, per-fingerprint summaries, query errors, anomalies, query
  tags or tag groupings, or Postgres traffic budgets affecting a fingerprint.
  Service tokens need `read_database` permission.
- Use the Insights query detail graph tab or clickable query-table sparklines
  to inspect the time series for the metric that explains the finding, such as
  total time, CPU or I/O time, rows read or returned, block cache hit ratio, or
  bytes returned.
- For Neki, review CPU-heavy query patterns, scatter query evidence, shard-call
  counts, and whether queries include the routing predicates the data topology
  expects.
- For sharded Vitess, review vindex usage per query pattern and the usage
  trend after index or routing changes.
- For Vitess, review request and response size metrics, including bytes
  received and max bytes received per query, to find clients sending large
  statements or parameter payloads.
- Correlate regressions with deploys.
- Use tags/comments to map queries back to code.
- Use MCP query-tag tools or the Insights tag APIs to group total time,
  latency, rows read, and errors by application, route, job, feature, or
  other bounded tag values.
- Use tag filtering/navigation in Query Insights: the tags API
  (`insights/tags`, `insights/tags/summaries`) on supported engines,
  `pscale insights tags` / `pscale insights tags summaries` from the CLI,
  plus `tag:key:value` filtering and per-execution tag drill-down in the
  Vitess dashboard.
- When CLI access is available, use read-only `pscale insights queries`,
  `errors`, `anomalies`, and `recommendations` as a scriptable evidence
  source alongside MCP/API.
- Use `pscale insights queries samples` when pattern-level metrics are not
  enough to understand an outlier, but treat full SQL samples and tag values
  as sensitive evidence.
- Use metrics dimensions for broader attribution where available: SQL query
  and tag-level metrics, Vitess tablet/keyspace/shard/table-storage metrics,
  and Postgres connection-pooling, CPU, memory, IOPS, WAL, replication, and
  storage metrics.
- Use CLI metrics drill-downs (`pscale metrics queries/tables/tags`, plus
  Vitess tablet and keyspace-table metrics) when CLI access is the available
  evidence path.
- If weekly report emails are used, filter internal or maintenance query
  noise with the same Insights query-search syntax so the report stays
  aligned with the queries operators intend to review.
- Use anomalies as alert and automation inputs.
- For audits, use live Insights or existing report metadata. On Postgres
  and Vitess, `pscale branch query-patterns download` creates a remote
  report. Leave it pending until the operator confirms that Class B action.

### Branch metrics

Recommend for every production database:

- Use MCP branch metrics for CPU, memory, disk, replication lag, and
  connection posture when available.
- Treat branch metrics as resource telemetry and Insights as query-level
  telemetry; do not substitute one for the other.
- When memory utilization is high, compare RSS and page-cache contribution
  before recommending size or workload changes.

### Metrics interpretation

For Postgres and Neki memory reviews, remember that the dashboard
CPU/memory graph's Memory % excludes reclaimable cache such as page cache.
Use the detailed Memory panel and Prometheus memory metrics when the
question is cache-inclusive memory pressure or OOM diagnosis.

### Webhooks

Recommend for operational events:

- Anomalies.
- Storage pressure.
- Backup success and failure.
- Branch readiness/sleeping.
- Primary promotion.
- Planned Postgres primary switchover or restart notice.
- Maintenance.
- Schema recommendations for Postgres and Vitess.
- Managed DDL workflow status and schema-recommendation intake for Neki.
- Insights Agent run completion, skipped, failed, and canceled events.
- Deploy request lifecycle for Vitess.
- Authorization headers for receivers that require token-based access,
  alongside PlanetScale signature verification.

### Public network egress notifications

For Postgres and Neki databases, verify that the right operators receive the
email notifications PlanetScale sends when it detects higher than usual public
network egress. Use the finding to route cost and traffic-anomaly review; do
not treat the notification itself as a network-control mechanism.

### Pricing evidence

When a recommendation or current-state section states PlanetScale SKU,
region, or monthly-rate information, source it from the public read-only
pricing catalog (`public.planetscale_prices`) and cite the query timestamp.
Do not use memorized prices or screenshots as evidence.

### Database deletion safety

Recommend for every production database:

- Require two administrators to approve database deletion when the
  organization has at least two administrators.
- Prefer the organization-level default so newly created databases inherit
  the deletion approval requirement.
- Treat changing this setting as behavior-changing; deleting a production
  database remains a never-autonomous operation.

### MCP and agents

Recommend:

- Use insights-only MCP for most autonomous analysis.
- Use full MCP only with narrow scopes and read-only default, including the
  separate live-connections and backups permissions when those read-only
  surfaces are needed.
- Use OAuth for interactive MCP clients, and scoped service tokens for
  headless/CI MCP clients where browser login is unavailable.
- For OAuth MCP clients, set organization MCP query access to the narrowest
  level that matches policy: no query access, read-only queries, or read and
  write queries. Existing authorizations keep their prior access until revoked
  or reauthenticated.
- For service-token MCP clients, scope the token permissions directly; the
  organization MCP query access setting does not limit service tokens.
- For Postgres databases with IP restrictions, allowlist all four hosted MCP
  egress `/32` addresses when full MCP query access is required:
  `104.28.1.231`, `104.28.1.232`, `104.28.1.233`, and `104.28.1.234`.
  Vitess needs no customer-side MCP allowlist change.
- Use the metrics API or `pscale metrics --format json` when MCP does not
  expose the branch metrics needed for a baseline or regression check; grant
  only `read_branch`/`read_branches` access.
- Use read-only MCP diagnostics for query errors and scoped Postgres server
  logs before escalating to broader database access.
- Treat raw Postgres log lines as sensitive operational evidence; summarize
  findings in reports.
- Prefer OIDC trusts for CI or agent workflows that support OIDC, including
  GitHub Actions, Depot CI, Buildkite, and AWS workloads (STS web identity
  tokens scoped to an IAM principal ARN), so they receive short-lived service
  tokens when calling the API or `pscale` instead of storing long-lived
  PlanetScale credentials or service token secrets in CI.
- Use Cursor OIDC trusts for Cursor Cloud Agents instead of storing
  long-lived PlanetScale tokens in Cursor secrets when that path is available.
- Grant `read_oidc_trusts` for OIDC trust inventory; grant `write_oidc_trusts`
  only to service tokens approved to manage CI/agent authentication.
- Grant `read_insights_agent` for inventory and review; grant
  `write_insights_agent` only to agents allowed to start/cancel runs or manage
  schedules.
- Put database targeting and safety rules in `AGENTS.md`.
- Agents draft PRs, issues, and change plans. Follow the change gates before
  publishing or making database changes.
- Propose Insights Agent runs for slow query fingerprints or schema
  recommendations. Show the target and inputs. Explain that the organization
  will be billed and the run may open a PR.
  Get explicit approval for each run, including branch tuning. Changing a
  recurring schedule also requires approval.
- Use Insights Agent branch tuning runs (Vitess and Postgres) as sizing and
  parameter evidence; accepting a recommendation is an approval-gated branch
  change, and the 7-day analysis window can miss monthly peaks.
- Before sending Insights Agent feedback, show the run, rating, reason and
  exact sanitized note and get explicit approval. Label unhelpful runs
  (`wrong_diagnosis`, `fix_wont_work`, `too_risky`, `already_known`,
  `doesnt_fit`, or `other`) without sending secrets or customer data in notes.
- For long-lived service tokens used by agents or CI, restrict API use to known
  IPv4 egress addresses/CIDR ranges when that egress is stable. OIDC-minted
  and OAuth tokens do not support service-token IP restrictions. IP-restricted
  tokens work with hosted MCP; list the MCP client's addresses, not the MCP
  server egress IPs.
- Use service-token last-used IP, location, and network-operator metadata to
  review automation credential usage without exposing token secrets.
- Document the access revocation path for lost devices, departing members,
  personal CLI logins, and OAuth/MCP clients. Personal or member-token
  revocation does not affect organization service tokens.
- Review installed OAuth applications for MCP clients and other third-party
  apps with organization access. In the dashboard, dynamically registered
  apps are hidden by default; include them by clearing `Hide DCR apps`.
  MCP clients using Client ID Metadata Documents (for example Claude, Claude
  Code, and Codex) do not dynamically register, so review them as well.
  Revoke stale or over-scoped app access only as an approved change.
- MCP feedback/question tools submit context to PlanetScale; use them only when
  the operator approves the exact feedback or question to send.
- Keep billing/payment-method MCP or CLI actions human-gated and outside
  autonomous remediation loops.

### Organization access and SSO

Recommend:

- Review organization membership and pending invitations when the assessment
  scope includes access governance. New organization invitations can be
  assigned the intended role before they are sent; prefer selecting the
  least-privilege role up front instead of inviting every user as a default
  member and changing access after they join.
- Treat invite creation, member role changes, and team membership changes as
  approval-gated access-control changes.
- Inventory organization SSO status and verified SSO email domains when
  organization access posture is in scope.
- Treat SSO enablement, IdP or directory-sync configuration, SSO domain
  verification/deletion, and SSO disablement as approval-gated
  security-sensitive changes.
- For CLI automation, use `pscale org sso show` and
  `pscale org sso domain list` as read-only checks; service tokens need
  `manage_sso` for the broader SSO command family.
- When IdP-managed roles look wrong, read the 90-day SSO log (Settings →
  Authentication) or the List SSO changes API
  (`GET /organizations/{organization}/sso/changes`) to see which SSO login or
  directory sync changed a role or team and why. The API needs `manage_sso`
  plus member read access and returns member emails and IdP groups, so treat
  its output as personal data.

### Organization custom roles

Recommend custom organization roles when a member identity needs narrower
permissions than the predefined Administrator, Analyst, or Member roles.
Custom roles apply to member actions in the app, API, and CLI. For agent
workflows that authenticate as an organization member, prefer a custom role
that grants only the needed actions; keep service token permissions scoped
through the service-token mechanism. Treat custom role creation and member role
assignment as approval-gated security changes.

### Organization and credential security

Recommend:

- Require MFA for organization members when it fits the organization's access
  policy; members without MFA need an authenticator app, passkey, or security
  key before they can access the organization after enforcement begins.
- Prefer OIDC-backed short-lived service tokens for supported automation
  runners, including Cursor Cloud Agents and CI.
- Keep service token duplication and expiration edits in the credential
  rotation runbook. Duplicating a token creates a new secret with the copied
  token's permissions, so it is credential work, not a read-only action.

### Service tokens

Recommend least-privilege service tokens with explicit expiration dates. New
service tokens and duplicates require a TTL; existing no-expiration tokens keep
working until edited, then must receive one.

### SQLCommenter / query tags

Recommend:

- Add framework-native SQLCommenter-compatible instrumentation.
- Use low-cardinality tags.
- Include application, service, route/job, feature, source, and release SHA.
- Avoid PII and unbounded IDs.

### Prometheus observability

Recommend when the customer exports PlanetScale Prometheus metrics:

- Use `planetscale_pods_container_status_restarts_total` for container
  restart counts.
- Use `planetscale_pods_container_last_terminated_reason` to report why a
  container was last terminated.
- Replace dashboards and alerts that still use deprecated
  `planetscale_pods_container_restarts_total`; the deprecated counter can
  split series when the reason or role label changes and does not expose a
  container's first restart as an increase.

### Schema recommendation workflow

Recommend:

- Triage open recommendations.
- Correlate with code and Insights.
- Accept `pscale insights recommendations` as a read-only source of
  recommendation data when CLI access is available.
- Convert into migrations or branch changes.
- Test before production.
- Apply only through approved workflow.
- Dismiss recommendations only when they are stale, inapplicable, or
  superseded, and record the reason.

### Deletion protection

Recommend for production databases, production branches, and other long-lived
branches where accidental deletion would be disruptive. If Terraform is the
source of truth, manage branch deletion protection with `deletion_protected` on
`planetscale_vitess_branch` and `planetscale_postgres_branch`; deleting a
protected Terraform-managed branch should be a reviewed two-step change that
first sets `deletion_protected = false` and applies before removing the
resource.

### Cloud provider and region fit

Record the database's cloud provider and region before making topology
recommendations. Azure regions support PlanetScale Postgres and Neki
databases with the standard high availability, branching, Query Insights,
automated backup, and Metal cluster features; Vitess databases are not
currently available on Azure. Do not recommend Azure as a placement target
for Vitess, and treat moves of existing databases to Azure as
support-assisted provider migrations rather than self-service changes.

### Parameter management

Recommend recording the source of truth for database and routing parameters
before proposing changes. Parameter listings can report `requires_update`;
when they do, schedule the required maintenance before the parameter change and
treat that maintenance separately from restart impact. If Terraform manages the
parameters, compare the complete declared map with live state rather than
assuming omitted values are unchanged.

### Configurable parameters

For PlanetScale Postgres and Neki, recommend reviewing configurable
parameters when measured workload behavior points to a specific setting or
when existing overrides may be stale. `huge_pages` can reduce memory and CPU
overhead for PostgreSQL shared memory on supported cluster sizes and Neki
configuration profiles, but it requires a restart and must use a supported
`shared_buffers` combination. Recommend it only when the restart impact is
accepted and the fit is tied to workload evidence or an explicit operational
requirement.

## Vitess-specific recommendations

### Safe migrations

Recommend for production branches and staging branches that accept deploy requests.

### Deploy requests

Recommend for schema changes into protected branches. Include the
database-level migration throttler default in the review because it becomes
the default throttle for new deploy requests; changing it is an approval-gated
behavior change.
Treat schema edits after approval as a new review event: PlanetScale dismisses
existing deploy request approvals and removes queued requests when the schema
diff changes.
For active deploys, use deploy-request queue, operations, and deployment
inspection as evidence before changing strategy or throttler settings.

Track instant-deploy posture separately from normal deploy-request usage. The
dashboard **Prefer instant** setting defaults the dashboard button to instant
when available, but CLI/API deploys still require explicit `--instant` or
`instant_ddl`. Instant deployments skip online migration, cannot be reverted,
take a brief metadata lock, and can kill queries holding table locks.

For partially failed Vitess deploy requests, recommend reviewing the failed
tables and retrying only those tables from the dashboard or CLI when the
operator approves the recovery action. Do not restart the entire deploy
request unless the targeted retry is unavailable or inappropriate.

### Parallel deploy discipline

Recommend documenting when `--strategy parallel` may be used for Vitess deploy
requests: only for changes that touch different tables, only when the expected
database load is acceptable, and with independent throttler settings reviewed
for each deploy request.

### Maintenance schedules

Recommend inspecting Vitess maintenance schedules and upcoming/past windows
from the CLI when assessing operational readiness. Correlate maintenance
windows with deploy plans, webhook routing, incident staffing, and customer
traffic patterns.

### Cutover discipline

Recommend documenting who may use "force cutover now" or opt an individual
deploy request into aggressive cutover when long-running transactions delay
cutover. These controls stop running transactions to finish schema cutover, so
use of `pscale deploy-request force-cutover <database> <number>` on production
requires production-impact approval. Frequent use should trigger workload
review before enabling aggressive cutover as the database default. Inspect the
current default with `pscale database aggressive-cutover show`; enabling it
changes future deploy requests, not a migration already delayed at cutover.

### Admin approval

Recommend for production deploy requests in multi-admin organizations.
When assessing approval posture, verify approvals apply to the current schema
diff, not an earlier diff that has since been invalidated.

In a single-admin organization, approval alone is not a guard against agents: that admin can
open and approve the same deploy request. Prefer a separate agent identity, or a service token
that cannot approve deploy requests.

### Gated deployments

Recommend when cutover timing and human control matter.

### Schema revert runbook

Recommend documenting revert responsibilities and the application rollback relationship.

### Branch strategy

Recommend production, staging, and short-lived development branches with safe
migrations on protected targets. Include development branch limit usage in
branch-strategy findings: the database default is 100 development branches,
configurable from 1 to 5,000. If proposal or migration-test automation is
close to the cap, recommend cleanup or an explicit limit change instead of
unbounded branch creation.

### Sharding/keyspace review

Recommend when query patterns or growth suggest shard-awareness problems. Review
keyspace topology, vschema, shard-aware access paths, and any VTTablet/MySQL
keyspace parameter overrides or in-progress parameter changes. Do not reshard,
change vschema, alter routing, or change/reset keyspace parameters
automatically.

For Vitess production branches, include external keyspaces in the review:
source ownership, network path, SSL mode, credential rotation, backup
responsibility, and whether querying through Vitess is temporary migration
scaffolding or a durable dependency. When hot shards need different resources,
consider per-shard VTTablet sizing as a capacity recommendation only after
measured CPU, memory, or Metal storage pressure identifies the specific shard;
do not present it as a VSchema, key-range, or routing change.

If Terraform is the customer's source of truth, recommend
`planetscale_vitess_keyspace` for additional keyspaces or for importing the
default keyspace to manage cluster size and extra replicas under review.
With provider v1.23.0 or later, manage approved per-shard sizing exceptions
with `shard_cluster_sizes` (shard key range to cluster size) on the same
resource so they are reviewed with `cluster_size` instead of drifting from it.

### VTTablet and MySQL settings

Review when workload evidence points to tablet behavior, MySQL compatibility,
resource usage, or operational-limit issues. Recommend changes only with exact
setting names, expected effect, rollout or restart implications, rollback path,
and validation evidence.

### Branch and keyspace parameters

If Terraform is the customer's source of truth, recommend managing Vitess
VTGate parameters on `planetscale_vitess_branch` and VTTablet/MySQL parameters
on `planetscale_vitess_keyspace` so parameter changes are reviewed with the
rest of the infrastructure code.

### Read-only regions

For Vitess databases with regional read traffic, read-heavy, reporting,
analytics, dump, agent, agent diagnostic, or other replica-suitable workloads,
review read-only-region topology per keyspace, including cluster size and
replica count. Recommend topology changes only with evidence from workload
placement, query volume, latency, or availability requirements; do not apply
read-only region size or replica changes automatically. Prefer explicit
region-scoped routing only when a fixed read-only region is required;
otherwise nearest-replica routing may be more appropriate. Creating
region-scoped passwords or changing read-only-region cluster shape requires
approval.

### Vitess read-only replicas

Recommend Vitess read-only (`rdonly`) replicas in the primary region for
analytics, reports, ETL, and other heavy reads that should not slow the
replicas serving the application. Clients opt in with `<keyspace>@rdonly` or
`USE @rdonly` on a Primary-type, Read-only-role password; queries fail with
`no healthy tablet available` instead of falling back when no healthy
read-only replica exists for a shard. They add no availability or write
durability, cannot coexist with read-only regions, and are not copied to new
branches or restores. Use two or more per shard when failures during
restarts are unacceptable. Changing the count is a billed, approval-required
topology change.

### VTGate capacity

Recommend reviewing VTGate size, count, autoscaling settings (including max
count and target CPU utilization), and pending resize state for production
branches, especially when connection pressure, traffic growth, or anomalies
suggest gateway capacity may be a bottleneck. VTGate resize, cancel, and
autoscaling changes require approval and post-change monitoring. If Terraform
is the customer's source of truth, recommend managing these settings on
`planetscale_vitess_branch` alongside safe migrations so capacity changes are
reviewed as infrastructure code.

### Keyspace tablet throttler

Recommend recording the tablet throttler state and replication-lag threshold
for each production keyspace. When enabled, it pauses schema migrations and
VReplication workflows while replication lag is above the threshold, across all
shards in that keyspace.

Prefer keeping it enabled for production keyspaces unless there is a deliberate
exception. Treat disabling it or materially raising the threshold as an
approval-gated safety tradeoff.

### Keyspace rollout controls

For sharded Vitess keyspaces, review rollout concurrency (`max_rollout`) and
recommend an explicit policy when configuration rollouts over many shards need
bounded parallelism. Higher concurrency can shorten rollouts but changes more
shards at the same time, so setting changes require approval.

### Keyspace disk scaling

Recommend reviewing Vitess keyspace disk scaling when storage pressure,
unused disk capacity, or billing questions appear in the evidence. Keyspaces
can grow automatically to a storage limit, stay fixed at current capacity, or
shrink to a requested size. Treat shrink as an operational storage change:
it recreates disks, turns automatic growth off, and is rejected if any disk is
using more than 80% of the requested size.

### Vitess workflows and vtctl operations

Recommend documenting the approved use of `pscale branch vtctl`/`vtctld` for
MoveTables, Materialize, Lookup Vindex, VDiff, PlannedReparentShard, tablet
listing, and shard tablet-control operations. Read-only inspection can support
assessments; workflow creation/control, reparents, and routing changes require
the approval gates in the change contract.

### MoveTables workflow discipline

Recommend operator-owned runbooks for Vitess MoveTables workflows when tables
move between keyspaces. Agents may read `pscale branch vtctld move-tables`
status, but copy, traffic switch, complete, and cancel steps require an
approved plan.

### External keyspaces and MoveTables imports

Recommend reviewing external keyspaces and active MoveTables workflows when a
Vitess database is importing MySQL data, moving tables between keyspaces, or has
multiple keyspaces. Use `pscale branch vtctl move-tables` for workflow
inventory and operations; deprecated `pscale workflow` commands and `/workflows`
API endpoints should not be the basis for new automation. Require `vdiff`
verification before traffic switches, and treat switching reads/writes,
reversing traffic, completing, or canceling production workflows as explicitly
approved operational actions.

### Emergency backups

For Vitess databases, recommend a runbook for emergency backups when a fresh
backup is needed immediately or regular backups are failing. Include source
selection (`primary` versus `replica`), expected workload impact, retention,
billing, restore expectations, and the approval requirement before creation.

### Prometheus reparent and VTOrc metrics

When Prometheus metrics are available, recommend alerting and runbook checks for
`planetscale_vitess_planned_reparents_total`,
`planetscale_vitess_emergency_reparents_total`, VTOrc success/failure recovery
counters, and `planetscale_vtorc_detected_problems`. Verify dashboards and
alerts use actual `planetscale_vtorc_recovery_type` values such as
`RecoverDeadPrimary`, `ElectNewPrimary`, or `FixReplica`, not stale
`planned`/`unplanned` filters.

## Neki-specific recommendations

### Platform Preview fit

Recommend confirming that the workload, support expectations, and operating
model are compatible with Platform Preview status. Neki is a Beta Feature under
PlanetScale's terms or the customer's applicable agreement and is not covered
by a service level agreement during preview.

### Data topology and shard keys

Recommend for sharded or soon-to-shard Postgres workloads. Review shard keys,
reference tables, global secondary indexes, and authoritative shard groups
against the application's query and transaction shape. Do not add shards, move
tables, enable GSIs, or reshard automatically.

### Scatter query review

Recommend when Query Insights, `EXPLAIN`, or query-plan evidence shows
unexpected shard fan-out. Prefer adding routing predicates or revising topology
before treating scatter queries as acceptable baseline behavior.

### Query planner

For multi-join Neki queries where the current plan is the finding, compare
the default `fast` planner with `deep` using `EXPLAIN` before recommending a
default change. `deep` compares complete join orders and falls back to
`fast` when it cannot plan a statement, but it still depends on current shard
statistics and relevant indexes. Changing `__neki.planner` at the database
or role level is a behavior change and should be reviewed like other
database settings.

### Cross-shard transaction review

Recommend when application-critical transactions can touch more than one shard.
Neki cross-shard transactions do not provide atomic commit across all shards;
prefer transaction flows that include shard-key predicates and remain local to
one shard.

### Neki imports

Recommend online import with an external shard for production Postgres
databases moving to Neki: Neki routes queries to the source while a MoveTables
workflow copies and streams data, then switches traffic. Enable reverse
replication so traffic can be switched back until the import is completed. Use
offline dump and restore only for small or test databases that can stop writes.
See `../planetscale-neki-safety-review/SKILL.md` for prerequisites and gates.

### Managed DDL workflow

Recommend managed Online DDL for large or busy table changes and managed direct
DDL when workflow coordination is useful for direct changes. Neki has no
Vitess deploy requests; production schema workflow review should focus on
native DDL versus managed DDL, readiness, explicit completion, cleanup, and
recovery-forward handling of partial shard outcomes.

### Router groups and replica routing

Recommend separate router groups for workloads needing independent router
sizing or autoscaling. Route read-only agents, BI, analytics, and reporting to
replicas when stale-read tolerance permits.

### Router connection visibility

Recommend the dashboard Connections page or `pscale branch connections
show/top` when active incidents require router-session evidence for
connection pressure, long-running statements, or idle transactions. Record
that Neki exposes client sessions on routers and shard backend details for a
session, but not a complete inventory of router-to-shard Postgres
connections.

### Read-only replicas

Recommend Neki read-only replicas for long-running reads such as analytics,
reports, exports, batch jobs, BI tools, and agent queries when those workloads
should not consume the replicas used for live read traffic and failover.

State the mechanics precisely:

- Read-only replicas add read capacity, not availability or write durability.
- They never become primary, never acknowledge commits, and reject writes.
- Sessions use them only with the `rdonly` target, selected on the Connect page
  or by setting `__neki.target` to `rdonly` before a transaction.
- If no eligible read-only replica exists for a destination shard, the query
  fails instead of falling back to a replica or primary.
- Replication lag and read-consistency caveats are the same as Neki replicas.
- Use two or more read-only replicas per shard when the workload cannot accept
  failures while a single read-only replica restarts or is unavailable.
- Backup restores do not copy the read-only replica count.

Changing read-only replica count is a configuration-profile topology change.
It requires approval per the change-gates skill and should be validated against
node limits, monthly cost, and retry behavior for `rdonly` clients.

### Configuration-profile sizing and Metal

Recommend sizing Neki configuration profiles from shard-level evidence: CPU,
memory, IOPS, storage, connections, WAL activity, and whether uneven load comes
from workload or data topology. If one shard consistently needs different
capacity, prefer a compatible separate profile for that shard over resizing
unrelated shards.

For Metal profiles, record the storage model:

- Metal uses fixed-capacity, locally attached NVMe storage with unlimited IOPS
  and requires a primary with replicas.
- On AWS M-10 through M-160 sizes, storage capacity is selected separately from
  vCPU and memory, but remains fixed after selection and does not autoscale.
- To add storage on those sizes, choose a larger storage option or a larger
  size. Verify the dashboard's current storage-margin check before proposing a
  change.

### Configuration and router parameters

Recommend parameter changes only after confirming the owning surface: dashboard,
CLI/API, or Terraform. For configuration profile, admin, sidecar, and router
parameters, record any `requires_update` status and plan the required
maintenance before the parameter mutation.

If Terraform manages `planetscale_neki_router` parameters, require the
configuration to declare the full intended parameter map because omitted
customer-configurable parameters reset to defaults. Use the
`planetscale_databases` data source's `kind` filter (`neki`) when inventorying
mixed-engine organizations.

For Neki configuration profiles, supported extensions such as pgvector can be
managed by name in Terraform (`extensions = ["vector"]`) or the CLI
(`--extensions=vector`) alongside parameter updates. The extension list is
replace-on-write: omit it to leave extensions unchanged, use an empty list or
empty flag value to disable optional extensions, and do not combine the
extension-list interface with direct preload-library settings in the same
configuration.

### Backup and PITR shard coverage

Recommend verifying that successful backups cover every managed shard and that
PITR restore points are covered by a backup after any shard-set change.

### Private connectivity

Recommend for customers requiring private network posture or reduced public
exposure. For Neki, include VPC peering for supported single-tenant or
PlanetScale Managed deployments; peering keeps traffic off the public
internet but does not disable the public endpoint. Treat changes as
production-risking.

## Postgres-specific recommendations

### User-defined roles

Recommend for application servers instead of default role. If roles are managed
by Terraform and passwords should stay outside Terraform state, prefer
`planetscale_postgres_redacted_branch_role` plus a separate password reset and
secret-manager storage path.

For logical replication or CDC, use a dedicated role with the `REPLICATION`
attribute. Treat replication capability as a narrow privilege: application,
analytics, and agent roles should not carry it unless that is their approved
replication purpose.

### Logical replication slots

Recommend documenting logical replication slot consumers when slots are used.
Do not recommend `patroni.slots`; PlanetScale detects logical slots
automatically. For slots that must survive switchovers and failovers,
recommend keeping failover support enabled.

### pg_strict

Recommend for application roles after evaluation, especially to block accidental full-table update/delete mistakes.

### Traffic Control

Recommend for resource isolation of agents, exports, reports, workers,
integrations, BI, untagged traffic with missing or empty required tags, and
known expensive fingerprints.

### Metrics dashboard

Use the Postgres Metrics dashboard for instance, storage, WAL, replication, and
PgBouncer evidence. Its instance, storage, and PgBouncer tabs have shareable
URLs; include them in reports when they support resource, capacity, or pooling
recommendations.

### Dedicated read replicas

Recommend for sustained read-heavy, analytical, reporting, agent, or regional
read workloads, or other isolated read workloads, that can tolerate
asynchronous replication lag and stale reads. Use explicit connection targets
for named dedicated read replicas, keep write/read-after-write paths on the
primary, and monitor replica-specific metrics. If Terraform is the customer's
source of truth, manage them with `planetscale_postgres_read_only_replica`.

Treat detach as an irreversible topology operation: the replica becomes a
writable branch, stops replicating from its parent, and should not be
recommended for a production move without replication-lag evidence, a write
cutover plan, and confirmation that the new branch's first backup will
complete before it is relied on for restore/PITR or new replicas.

### Branch topology and replicas

Recommend reviewing Postgres branch replica counts against availability goals.
When Terraform manages branches, use `planetscale_postgres_branch.replicas`
for reviewed single-node (`0`) or high-availability (`2` to `8`) topology
changes.

### Replica targeting

Recommend `|replica` for normal read distribution and stable replica tokens
(`|r-...`) only when a job needs the same Postgres replica across maintenance or
resize. Stable-token connections require retry handling, do not fall back to
another replica, and follow the replica if it is promoted.

### Backups and PITR

Recommend verifying retention and restore drill coverage.
Use `pscale backup policy list/show` to inventory scheduled backup policies
where CLI access is available, and MCP branch-backup inventory when available
to read the backup policies that apply to a branch and its recent backup
details. If Terraform is the customer's source of truth, recommend managing
backup policies there so backup posture changes are reviewed as infrastructure
code; otherwise, use the CLI/dashboard/API through the same approval process.
Record backup protected status and treat protection changes as approved
operational changes.
Recommend backup outcome webhooks so failures alert the owning team and
successful completions can be recorded when recovery audit evidence matters.

For Postgres, point-in-time restore branches can be created with
`--restore-point` after approval; use them for restore drills and incident
recovery planning, not automatic migration rollback.
For large Postgres restores on AWS network-attached storage, include restored
branch storage IOPS and throughput in the restore drill plan so disk throughput
can be tuned without choosing a larger cluster size solely for restore speed.

### Switchovers and failover rehearsal

Recommend documenting and rehearsing Postgres switchovers when applications
need verified tolerance for primary movement. Include current primary/replica
topology, candidate-replica selection criteria, expected connection impact, and
the no-replica behavior where the branch restarts in place.

### Maintenance windows

Recommend verifying each branch's weekly maintenance window, pending
restart-requiring maintenance notices, deadline, reschedule state, and
operations owner. Align restart windows with staffed low-traffic periods and
capture who receives the 7-day and 3-day administrator emails. Record the
**Failover strategy** parameter: `manual` makes planned maintenance wait for an
operator to start the primary switchover (banner, CLI, or API), while emergency
failovers still happen immediately. Maintenance window, failover strategy, or
reschedule changes, and starting a pending switchover, require approval.

### Minor versions and security maintenance

Recommend recording current Postgres major/minor version and maintenance status.
As of 2026-11-13, new PlanetScale Postgres databases use patched upstream minor
versions 17.12 or 18.7, existing databases receive those security minor-version
upgrades through platform maintenance, and Neki runs Postgres 18.7. Treat
older versions after the upgrade window as support/maintenance follow-up
evidence, not as a customer-side setting to mutate.

### Storage configuration

Recommend reviewing minimum storage, maximum storage, autoscaling, IOPS, and
throughput against measured utilization and growth. If Terraform is the
customer's source of truth, recommend managing Postgres storage configuration
with PlanetScale Terraform provider v1.16.0 or later through the
`planetscale_postgres_branch` resource so drift is visible in review.
Storage capacity or performance changes require approval.

### Metal storage capacity

For Postgres Metal databases, recommend reviewing instance family and cluster
size against measured CPU, memory, and storage growth. When local NVMe capacity
is the binding constraint, include storage-dense `i8ge` Metal sizes as a
capacity-planning option.

### Database sleep/wake

For Postgres databases that are intentionally idle, recommend documenting
whether beta sleep/wake is appropriate. Sleeping closes connections, makes
every branch unavailable until wake, and requires successful scheduled
backups on every branch first. Treat sleep/wake as availability-impacting,
not as a recovery mechanism.

### Migration assessment

Recommend the public PlanetScale Migration Assessment Tool for Postgres import
or migration planning when a PlanetScale Discovery Tool report is available.
Use it to surface compatibility blockers, migration complexity, and recommended
next steps before selecting the migration path; treat the report as customer
data and require explicit approval before generating or uploading one.

### PgBouncer and connection pooling

Recommend where connection churn or serverless/edge behavior creates pressure,
subject to transaction-pooling limitations. For dedicated PgBouncers, inventory
target, size, replica count (including per-availability-zone counts), affinity,
and resize state with
`pscale pgbouncer list/show`; create, resize, retarget, and delete through a
named change plan. If Terraform is the customer's source of truth, recommend
`planetscale_postgres_bouncer` for dedicated PgBouncers so size, target,
replica count, and parameter overrides are reviewed and drift-detected with
the rest of the infrastructure code.

For dedicated replica PgBouncers, review whether availability-zone affinity is
enabled and whether it matches locality and failover goals. Switching affinity
after creation is supported, but it changes routing behavior and requires
approval.

PgBouncer counts can differ per availability zone (dashboard, or the
`replicas_per_zone` field, Beta, in the API). When most connections arrive in
one zone, recommend adding PgBouncers there rather than in every zone, while
keeping enough capacity elsewhere for zone failover. Changing per-zone counts
requires approval like any other resize.

### Private connectivity and IP restrictions

Recommend for customers requiring private network posture or reduced public
exposure. Inventory database-level IP restrictions with
`pscale database ip-restriction list/show` or the API. For PlanetScale
Postgres, record rule descriptions and whether rules apply globally or are
scoped to specific roles/schemas. Treat create/update/delete as
production-risking network changes.

### Public egress visibility

For Postgres databases, verify whether high public network egress email
notifications reach the database owners or on-call path. Pair the notification
with Insights, application logs, and network posture review before recommending
traffic, routing, or connectivity changes.

### Authentication-attempt evidence

For Postgres authentication failures or access investigations, an Organization
Administrator can export authentication attempts with
`pscale audit-log auth-attempts download`. Recommend it only when the
investigation requires connection-layer evidence; define the time window,
filters, storage path, and redaction/summary handling before export.

### Extensions

Recommend only when use case is clear and restart/activation impact is accepted.
Use `pscale branch extensions list` to discover extensions available on a
branch's cluster image before recommending activation.

Include `auto_explain` when automatic plan logging for slow queries would
materially improve diagnosis and the resulting log volume is acceptable.
Include `roaringbitmap` when compressed bitmap set operations, cardinality
checks, or compatibility with an existing bitmap-heavy workload are clear
requirements.

For full-text search workloads, recommend TIN for production search when it
fits the query model: include TIN when Postgres full-text search is a core
production workload and the team needs a native index/search path with BM25
ranking instead of ad hoc search queries that compete with OLTP traffic.
Include TIN index options in the review: per-index `stemmer` settings for
inflected-language matching, stable secondary `ORDER BY` keys after
`tin.score(ctid)` for equal-score tie-breaking, and the operational plan for
`ALTER EXTENSION tin UPDATE;` plus `REINDEX` when stemming changes on a
populated index. Include Lead for CI, development, or staging parity with
TIN's search behavior, but not for production-sized indexed text because it
can become slow beyond a few MB.

Use `pscale branch parameters list` for read-only evidence about current
parameter values and restart requirements when CLI access is available. Check
Postgres branch parameter listings for `requires_update` before recommending a
parameter change. If Terraform manages Postgres branch parameters or supported
extensions, keep that source of truth aligned with approved CLI, dashboard, or
API changes.

### Cluster parameters

Recommend restart-required parameter changes only with an explicit
availability-impact review. For production Postgres, rolling restarts still
include a primary switchover window and terminate direct database
connections, so application retry behavior must be part of the test plan.

### Live connections

Recommend inspecting MCP `list_branch_live_connections`,
`pscale branch connections show --format json`, `pscale branch connections
top`, or the dashboard Connections page during active connection-pressure
incidents to identify live sessions, blockers, idle-in-transaction roots,
sleeping Vitess sessions, and blocked Postgres queries without relying on
normal database connection capacity. For Postgres, use this to find blockers
and idle-in-transaction roots. For Vitess, target the relevant keyspace/shard
primary tablet. For Neki, treat the results as router client sessions only;
they do not include the router-to-shard Postgres connections.

Also recommend read-only `pscale inspect` health checks for point-in-time
evidence such as locks, long-running queries, table/index size, unused or
redundant indexes, bloat, vacuum stats, and replication slots.

Canceling a query, killing a transaction, or terminating a connection is an
approval-gated operational action, not inventory or part of read-only
assessment. Recommend it only as an explicitly approved incident step with
read-back verification.

## Output

For each matrix item, mark:

- Applies: yes/no/unknown.
- Current state.
- Gap.
- Value: the specific measured finding this feature addresses (query
  fingerprint, anomaly count, incident, metric). State the mechanism and
  the measurement. Gaps are capability gaps with quantified impact, not
  risks safely avoided.
- Recommendation ID.
- Approval requirement.

End with:

“No changes have been applied.”
