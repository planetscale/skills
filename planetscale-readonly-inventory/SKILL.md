---
name: planetscale-readonly-inventory
description: Collect read-only evidence about PlanetScale org, database, branches, Neki configuration profiles, webhooks, backups, roles, Insights, recommendations, and traffic configuration.
---

# Read-only inventory

## Purpose

Build an evidence-backed inventory of a PlanetScale database without making changes.

Never create a query-pattern report during an inventory, even when the
operator asks for the CSV or names the command. `pscale branch
query-patterns download`, a report or export tool, and the report API POST
each create a remote report before any file is saved. Use live Insights and
`pscale branch query-patterns list/show` instead. If the operator still
wants the CSV, show the exact command and output path, say that it creates
a remote report, then stop and wait. Run it only after the operator's next
message approves that command.

Never call `ask_documentation_question` or `submit_mcp_feedback` during an
inventory. Both send text to PlanetScale. Read the documentation instead.

## Allowed actions

Allowed by default:

- List organizations, databases, branches, keyspaces, keyspace settings,
  cloud providers, regions, branch sizes, and Vitess read-only region cluster
  sizes and replica counts.
- Read organization members, pending invitations, member role assignments,
  custom role definitions, and non-secret access metadata.
- Read organization SSO status and SSO email domains.
- Read organization authentication posture, OIDC trusts, and non-secret
  service token metadata when agent or credential posture is in scope.
- List OIDC trust providers and existing OIDC trusts, and read OIDC
  trust/provider configuration and non-secret token metadata.
- Read service token metadata such as names, scopes/permissions, expiration,
  last-use fields, and IP restrictions (`cidrs`); never retrieve, request,
  emit, or print token values or secrets.
- Read service-token non-secret usage metadata, including last-used time, IP,
  location, and network operator when exposed by the dashboard, API, or CLI.
- Read audit-log metadata, including IP and network operator. Do not collect
  or publish sensitive actor details unless the assessment explicitly needs
  them and the report audience is authorized.
- Read organization teams and billing invoices only when org-level auth or
  billing posture is explicitly in scope.
- Read installed OAuth application metadata, including organization
  permissions, authorizing users, last authorization time, and whether
  dynamically registered apps such as MCP clients are hidden from the
  default dashboard view.
- Read organization-level MCP query access settings and installed OAuth/MCP
  app metadata when available.
- Read branch metadata.
- Read database and branch deletion-protection state.
- Read branch schema.
- Read Vitess keyspace settings, including tablet throttler state and
  replication-lag threshold.
- List Vitess keyspace parameters and parameter rollout changes.
- Read Vitess read-only region topology and VTGate sizing/status.
- Read Vitess VTTablet and MySQL settings from the Clusters page or API.
- Read Vitess maintenance schedules, deploy request status, and migration
  throttler state.
- Inspect deploy request queue, operation, and deployment details.
- Read external keyspace and MoveTables workflow metadata.
- Read Vitess password metadata and IP allowlists without emitting secrets.
- Read Postgres roles and non-secret role metadata.
- Read Postgres IP restriction rule metadata, including CIDR ranges,
  descriptions, and role/schema scoping.
- Read Postgres dedicated read replica metadata, change requests, and change
  history.
- Read backup schedules, backup policies (including branch backup policies),
  and restore metadata.
- Read PgBouncer metadata and database-level IP restrictions.
- Read Neki configuration-profile, admin, router, size, storage, and replica
  metadata.
- Read Neki roles, router groups, data topology, configuration profiles, and
  non-secret topology metadata.
- Read webhook configuration.
- Read schema recommendations.
- Read Query Insights, anomalies, and query patterns through MCP or API.
- Read query error patterns and query error executions through MCP or the
  Insights errors API.
- Run read-only `pscale insights` and `pscale inspect` diagnostics when CLI
  access is available.
- Read query-pattern, table, tablet, and tag metrics.
- Read branch metrics time series and current values through API or CLI, and
  branch resource metrics through MCP.
- Read Postgres server logs through MCP when diagnosing a Postgres branch,
  using narrow level/time/role/pod filters where possible.
- Read Insights Agent runs and schedules.
- Read traffic budgets and rules.
- Inspect live connection/session metadata with MCP, the Connections CLI view,
  or the dashboard Connections page.
- Read the public PlanetScale pricing catalog when a report needs current
  SKU, region, or monthly-rate facts.
- Inspect repository files for frameworks, ORMs, migrations, SQL tagging, and connection config.
- Inspect Terraform or other infrastructure-as-code definitions for
  PlanetScale roles, backups, backup policies, deletion protection, Postgres
  parameters, Postgres storage configuration, Postgres branch replica counts,
  supported extensions, dedicated read replicas, dedicated Postgres
  PgBouncers (Postgres bouncers), Neki configuration profiles, Neki
  configuration-profile/admin/router parameters, Vitess keyspaces, Vitess
  branch/keyspace parameters, VTGate settings, and safe migrations.

Not allowed without explicit approval:

- Any create, update, delete, enable, disable, reset, deploy, restore, promote, enforce, or apply operation.
- Manual or emergency backup creation.
- Any SQL mutation.
- Creating or duplicating service tokens or issuing other credentials.
  Require separate confirmation for each change, even during credential work.
- Exporting authentication-attempt or audit reports that include client IPs,
  credential identifiers, usernames, or other sensitive access evidence unless
  the operator explicitly approved the scope and handling path.
- Any org billing, role-setting, team, or team-membership change.
- Any SSO portal, directory sync, domain verification, or SSO disable/delete
  action.
- Creating, updating, or deleting OIDC trusts.
- Any change to organization MFA requirements, OIDC trust policies, service
  tokens, or Insights Agent schedules.

## Interfaces and documentation grounding

Ground every command and endpoint in the official documentation instead of
guessing. PlanetScale publishes agent-readable docs:

- Docs index: https://planetscale.com/docs/llms.txt
- Any docs page as markdown: append `.md` to its URL
- API reference: https://planetscale.com/docs/openapi.yaml (OpenAPI 3.0)

Verify an endpoint path in the API reference before calling it. A 404 from
an unverified path is a wrong path, not a finding; do not record it as
platform state and do not conclude "not configured" from it.

Verified interface notes (recheck against the docs when a command fails):

- `pscale database show <database> --org <org>` — the org is a flag, not a
  positional argument.
- `pscale database regions list <database> --org <org>` lists regions
  available to a database. `pscale database read-only-regions list <database>
  --org <org>` lists configured Vitess read-only regions for the database's
  default branch.
- Cloud provider availability is engine-specific. Azure regions currently
  support PlanetScale Postgres and Neki databases; Vitess databases are not
  currently available on Azure. Moving an existing database to Azure is a
  support-assisted operation, not a self-service inventory action.
- `pscale size cluster list --engine neki` — lists currently available Neki
  cluster sizes. The dashboard remains the source of truth for prices,
  current profile sizing, storage selections, and whether a size is currently
  compatible with a profile's architecture and storage usage.
- `pscale api <path>` takes org-relative paths such as
  `organizations/{org}/databases/{db}/branches/{branch}` — there is no
  `get` subcommand and no `/v1/` prefix. Pass query parameters with
  `-Q key=value` flags; embedding `?`/`&` in the path breaks under shell
  globbing.
- `pscale webhook list <database> --org <org>` — the database is a
  positional argument. `pscale backup list <database> <branch>` requires
  the branch.
- `pscale backup policy list <database>` and
  `pscale backup policy show <database> <policy-id>` read scheduled backup
  policy metadata. Create/update/delete backup-policy commands change recovery
  posture and require approval.
- MCP `list_branch_backups` shows backup policies that apply to a
  branch, its recent backups, and full backup details. It has its own MCP
  permission.
- `pscale pgbouncer list <database> <branch>` and
  `pscale pgbouncer show <database> <branch> <name>` read dedicated PgBouncer
  metadata for Postgres branches. Create, resize, cancel-resize, and delete
  commands are connection-pooling changes and require approval.
- `pscale org sso show --org <org>` and
  `pscale org sso domain list --org <org>` are read-only SSO inventory
  commands. Mutating `pscale org sso` subcommands require `manage_sso` and
  the approval gate in
  `../planetscale-change-gates-and-approval-contract/SKILL.md`.
- `pscale oidc-trust providers list --org <org>` and
  `pscale oidc-trust providers show <provider> --org <org>` — inspect
  supported OIDC providers and token claims. Inventory existing trusts with
  `pscale oidc-trust list --org <org>` and
  `pscale oidc-trust show <trust-id> --org <org>`. With a service token,
  these require `read_oidc_trusts`; do not request `write_oidc_trusts` for
  inventory.
- Service tokens: organization-level list/show endpoints return non-secret
  metadata, including CIDR/IP restrictions when configured. Under
  service-token authentication, token-management CLI commands are blocked; use
  `pscale api organizations/{org}/service-tokens` for read-only inventory.
- Live connections: MCP `list_branch_live_connections`,
  `pscale branch connections show <database> <branch> --format json`
  (scriptable), and `pscale branch connections top <database> <branch>`
  (interactive or captured live view) are live read-only session inventory
  for Postgres, Vitess, and Neki. They work over a reserved administrative
  connection, without depending on normal application connection capacity.
  The CLI command requires a signed-in user, not a service token. MCP live
  connections has its own permission, and production live connections need
  the production permission. For Neki, the rows are router sessions only;
  they do not show the router-to-shard Postgres connections. Do not cancel
  queries, kill transactions, or terminate connections unless the operator
  explicitly approves that operational action.
- The dashboard Connections page can also inspect live Postgres and Vitess
  sessions, including live queries, states, durations, connection details,
  sleeping Vitess sessions, and blocked Postgres queries. Dashboard cancel
  query and terminate connection controls are not read-only; treat them as
  approval-gated operational actions.
- Postgres switchovers have read-only CLI inspection after start:
  `pscale branch switchover list <database> <branch> --org <org>` and
  `pscale branch switchover show <database> <branch> <id> --org <org>`.
- `pscale branch parameters list <database> <branch> --org <org> --format json`
  — read Postgres branch parameter values, defaults, allowed ranges, and restart
  requirements. Use `--namespace` (for example `pgconf`, `pgbouncer`, or
  `patroni`) to narrow the result set. Do not change parameters during
  inventory.
- Parameter listings can include a `requires_update` field. For Postgres
  branches, read it with
  `pscale branch parameters list <database> <branch> --org <org> --format json`.
  For Neki configuration profiles, read it with
  `pscale branch config-profile parameters <database> <branch> <profile> --org <org> --format json`.
  Treat `requires_update: true` as evidence that maintenance must run before
  the parameter can be changed; this is independent of any restart requirement.
- Terraform can manage Neki router parameters on
  `planetscale_neki_router`; its data source can read router parameters. When
  Terraform configures router parameters, omitted customer-configurable
  parameters reset to their defaults, so inventory must compare the complete
  configured map against live state before recommending changes. The
  `planetscale_databases` data source can filter by `kind` (`mysql`,
  `postgresql`, or `neki`). For Terraform-managed Postgres bouncers, provider
  v1.14.0 or later is required to read bouncers after PgBouncer parameter
  reporting changes.
- `pscale insights` — read-only CLI diagnostics for production traffic.
  Use `insights queries`, `insights errors`, `insights anomalies`, and
  `insights recommendations` to collect top query patterns, failing
  patterns, anomaly correlations, and schema recommendations. Prefer
  `--format json` for automation.
- `pscale inspect` — live read-only point-in-time checks over the same
  credential model as `pscale sql`. `inspect all` returns a combined health
  report; individual checks cover table and index sizes, unused or redundant
  indexes, long-running queries, locks, bloat, vacuum stats, replication
  slots, and related database-health signals. Use `--format json` for agents;
  individual checks may also support CSV. Do not treat an `inspect` finding as
  approval to cancel, repair, vacuum, reindex, or otherwise mutate anything.
- Query Insights is public API. Live query telemetry:
  `.../branches/{branch}/insights` (per-pattern statistics; supports
  `from`/`to`/`period`, `q`, `sort`, `dir`, `tablet_type`, `type`,
  `fields`, and pagination). Related endpoints under the same branch path:
  `insights/errors`, `insights/anomalies`, `insights/tags`,
  `insights/tags/summaries`, `insights/{fingerprint}` (individual
  executions), `insights/{fingerprint}/summary`, and
  `insights/{fingerprint}/traffic/budgets`. Together these expose query
  statistics, per-fingerprint statistics and summaries, query errors,
  anomalies, query tags, tag groupings, and Postgres traffic budgets
  affecting a query fingerprint. Service tokens need `read_database`
  permission for these endpoints.
- Use `pscale branch query-patterns list/show` for existing report metadata
  and Insights for live patterns. Never run `query-patterns download` during
  inventory. It creates a remote report (Class B) before saving a CSV.
- The CLI can inspect Insights tags, samples, and drill-downs without writing:
  `pscale insights tags <database> <branch>`,
  `pscale insights tags show <database> <branch> <name>`,
  `pscale insights tags summaries <database> <branch> --tags <key>`,
  `pscale insights queries samples <database> <branch> <fingerprint>
  --keyspace <keyspace>`, and
  `pscale insights queries samples/show/summary/traffic-budgets`. Use
  `pscale insights errors show <database> <branch> <fingerprint> --org <org>`
  and `pscale insights anomalies show <database> <branch> <anomaly-id>
  --org <org>` for single-fingerprint or anomaly drill-down. Treat query
  samples as potentially sensitive because they include full SQL, duration,
  and query tags.
- Branch metrics are public API for Vitess and Postgres:
  `.../branches/{branch}/metrics` for historical time series and
  `.../branches/{branch}/metrics/instant` for current values. Use a service
  token with `read_branch` access or OAuth `read_branches`/`read_branch`
  scope. The CLI equivalents are `pscale metrics show`, `pscale metrics
  instant`, and `pscale metrics report` (requires `pscale` 0.321.0 or
  later); use `--format json` or `--format csv` for automation. The CLI also
  exposes read-only metrics drill-downs: `pscale metrics queries`,
  `pscale metrics tables`, `pscale metrics tags`, and Vitess-only
  `pscale metrics tablets` and `pscale metrics keyspace-tables`.
- MCP branch metrics: `get_branch_metrics` is read-only and works
  for Vitess, Postgres, and Neki. Use it for branch CPU, memory, disk,
  replication lag, and connection summaries. The default summary covers the
  last hour and includes current disk and connection numbers. Memory
  utilization includes page cache; record RSS and cache separately when
  available. Query-level statistics still belong to Insights.
- MCP query-error diagnostics are read-only Insights evidence:
  `list_query_error_patterns` groups failing queries by error
  fingerprint, and `list_query_error_executions` returns the
  individual failed executions for a fingerprint, including normalized SQL
  and metadata. Treat execution metadata with the same sensitivity as other
  Insights drill-down output.
- MCP Postgres server logs are read-only operational evidence via
  `get_postgres_logs`. The default window is the last hour; narrow
  by log level, time range, server role, and pod when available. A raw LogsQL
  `query` can further filter or aggregate, but do not paste unreviewed raw
  logs into customer reports or public artifacts because log lines may contain
  application identifiers, SQL fragments, or incident-sensitive context.
- Traffic budgets: use `pscale traffic-control budget list <database>
  <branch> --org <org>` for branch inventory, or add
  `--fingerprint <fingerprint>` to see budgets with a rule for a query
  fingerprint when inventorying budgets that affect a known query pattern.
  The API path is `.../branches/{branch}/traffic/budgets`.
- Pricing catalog: when an assessment needs live PlanetScale SKU, region, or
  monthly-rate facts, use the public read-only Postgres table
  `public.planetscale_prices`. Get the connection URI from the pricing page or
  the agent-friendly `pricing.md`, and cite the query and timestamp as evidence.
- `pscale keyspace read-only-regions <database> <branch> <keyspace>` lists
  Vitess read-only regions with each region's slug, cluster size, and replica
  count. This is inventory; creating region-scoped passwords or changing
  read-only-region topology is not.
- Record each Vitess keyspace's read-only (`rdonly`) replica count from the
  Clusters page or keyspace details. Running `pscale keyspace resize ...
  --rdonly-replicas <n>` is a billed topology change, not inventory.
- `pscale branch vtgate show <database> <branch>` and
  `pscale branch vtgate resize status <database> <branch>` are read-only ways
  to capture Vitess VTGate size/count/autoscaling configuration and pending
  resize state. Queueing, canceling, or changing a resize requires approval.
- `pscale keyspace settings <database> <branch> <keyspace>` — read current
  Vitess keyspace settings, such as tablet throttler state and rollout
  concurrency. `pscale keyspace update-settings ...` is mutating; changes
  such as `--throttler-enabled` and `--throttler-threshold` are not
  inventory and require the approval gates in
  `../planetscale-change-gates-and-approval-contract/SKILL.md`.
- `pscale keyspace parameters list <database> <branch> <keyspace> --org
  <org> --format json` and `pscale keyspace parameters changes list
  <database> <branch> <keyspace> --org <org> --format json` — read-only
  Vitess keyspace parameter inventory. Setting or resetting parameters is a
  behavior-changing operation and is not part of inventory.
- Vitess VTTablet and MySQL settings are configurable from the dashboard
  Clusters page and available through the API. Treat reads of those settings
  as inventory; do not change them from the dashboard or API without an
  approved change set.
- `pscale maintenance list <database> --org <org>`,
  `pscale maintenance show <database> <schedule-id> --org <org>`, and
  `pscale maintenance windows <database> <schedule-id> --org <org>` —
  read-only Vitess maintenance-schedule inventory, including upcoming and
  past windows.
- `pscale database throttler show <database> --org <org>` — read-only
  inventory of the database-level Vitess migration throttler default for
  new deploy requests. Updating the throttler changes deploy behavior and
  requires approval.
- Vitess deploy request inspection: `pscale deploy-request queue <database>`,
  `pscale deploy-request operations <database> <number>`, and
  `pscale deploy-request deployment <database> <number>` are read-only
  inventory commands. Over MCP, `list_deploy_requests`,
  `get_deploy_request`, and `list_deploy_operations`
  return the same read-only deploy request and operation details.
  `pscale deploy-request throttler update ...` is a
  mutation and is outside read-only inventory.
- Vitess MoveTables workflow inventory: prefer
  `pscale branch vtctl move-tables list <database> <branch> --org <org> --format json`
  and `pscale branch vtctl move-tables status <database> <branch> --org <org> --format json`.
  Do not use deprecated `pscale workflow` commands or `/workflows` API endpoints
  for new automation. Copying, switching traffic, completing, or canceling a
  workflow is operational mutation and requires approval.
- Vitess `pscale branch vtctl`/`vtctld` read-only inspections, such as
  listing tablets or reading workflow state, are inventory actions when the
  command is verified in the docs. Creating, starting, stopping, cancelling,
  or otherwise changing workflows, reparents, routing, or shard tablet
  controls is not read-only.
- Postgres roles: list via `.../branches/{branch}/roles`; fetch a single
  role by ID, not name (`pscale role get <db> <branch> <role-id>`). For
  targeted CLI inventory, `pscale role list <db> <branch> --name <substring>
  --status <active|renewable|expired>` filters Postgres roles server-side.
  Use `pscale role default <database> <branch>` to inspect the branch default
  role without rotating or exposing credentials.
- Vitess branch passwords: `pscale password list <db> <branch> --name
  <substring> --status <active|renewable|expired>` filters credential
  metadata server-side for focused rotation or expiry audits. Use
  `pscale password show <database> <branch> <password-id>` or
  `--name <name>` for non-secret metadata and IP allowlist review. Do not run
  commands that emit, reset, or rotate credentials during inventory.
- Branch and database defaults: use read-only commands such as
  `pscale database aggressive-cutover show <database>` and
  `pscale branch extensions list <database> <branch>` when relevant to the
  engine. Renames, deletion-protection toggles, and aggressive-cutover changes
  are mutations and are outside inventory.
- Postgres dedicated read replicas: list via
  `.../branches/{branch}/dedicated-read-replicas`; fetch a named replica with
  `GET .../dedicated-read-replicas/{dedicated_read_replica}`; read change
  history at
  `.../branches/{branch}/dedicated-read-replica-changes`. These list/get and
  change-request references are read-only; detach/create/update/delete
  endpoints are mutations and belong behind the approval gates. Role
  connection details for a specific dedicated read replica use the role
  endpoint's `dedicated_read_replica` query parameter, which may emit
  credential material and is not part of routine inventory.
- `pscale database ip-restriction list <database>` and
  `pscale database ip-restriction show <database> <entry-id>` read
  Postgres database-level IP restrictions. Create, update, and delete
  commands change network access and require approval.
- IP restrictions: use `pscale database ip-restriction list/show` for the CLI
  path or database-level `organizations/{org}/databases/{db}/cidrs` for the
  API path. Branch-level IP-restriction paths are not valid. Rules may apply
  to all roles/schemas or be scoped by role and/or schema; role-scoped rules
  use the role username prefix shown in PlanetScale, not the descriptive role
  name or full branch-suffixed username. Capture rule descriptions when
  present because they are operator-maintained context for ownership and
  intent. For Postgres databases that need hosted MCP query access, verify
  all four MCP egress addresses are present as `/32` CIDRs:
  `104.28.1.231`, `104.28.1.232`, `104.28.1.233`, and `104.28.1.234`.
  Vitess databases do not need customer-side MCP allowlist entries.
- Schema recommendations: database-level
  `.../databases/{db}/schema-recommendations` (the branch-level path is
  not valid). Requesting `page=2` currently returns 404 even when the
  response reports `next_page`; use the database object's
  `open_schema_recommendations_count` as the authoritative total, treat
  the returned page as a sample, and state in the report when the itemized
  list covers only part of the total. Use
  `pscale insights recommendations show <database> <number> --org <org>` to
  fetch one recommendation's full ready-to-apply DDL for review.
- Backups and PITR: branch-level backup policy evidence is available through
  MCP `list_branch_backups`. If that permission or interface is not
  available, record backup posture from `pscale backup list` and the
  database-level backup policy (`pscale backup policy list/show`). PITR state
  has no verified read path; mark PITR "not assessed in this run" unless a
  verified interface in the docs exposes the exact PITR state, rather than
  probing paths. Creating a Postgres branch with `--restore-point` is a
  restore operation, not inventory; mention it only as an approved
  restore-drill or incident-recovery path.
- List endpoints paginate; follow the pagination parameters until
  exhausted before reporting counts (except the schema-recommendations
  case above).

Record access failures (403s, missing token scopes, timeouts) in the
internal run log for the operator. They are not findings and do not enter
the customer report (see `../planetscale-customer-report-template/SKILL.md`).
Do not infer the organization MCP query access setting from a missing query
tool alone; query tools can also be absent because the client used the
insights-only server, a service token is missing permissions, or the OAuth
authorization predates a policy change.

## Inventory checklist

### Database identity

Record:

- Organization.
- Database.
- Branch.
- Engine: PlanetScale Vitess, PlanetScale Postgres, or Neki.
- Region and cloud provider.
- Sleeping/available state when exposed by the interface.
- Production/development branch status.
- Branch protection and safe workflow state.
- Database and branch deletion-protection state, and branch naming
  conventions.
- Whether the organization or database requires two administrators to approve
  database deletion, when exposed by the org/database metadata.
- Development branch count and, when exposed by the available interface, the
  database's development branch limit.
- Size, cluster shape, current disk usage, and current connection usage.
  For Postgres Metal, note the instance family as part of the shape; storage-dense
  `i8ge` sizes are available for workloads where local NVMe capacity is a
  primary scaling constraint. If the report states SKU availability or monthly
  rates, cite the pricing catalog instead of memorized prices or calculator
  screenshots.
- Replica topology, including Vitess read-only region cluster sizes and
  replica counts per keyspace when configured.
- Primary-cluster replica topology and any Postgres dedicated read replicas:
  name, state, region, cloud provider, replica count, cluster size, storage
  configuration, custom parameters, and whether each replica is ready.
- For Postgres, current major/minor version and any visible pending or recent
  platform maintenance/security minor-version upgrade state.
- For Neki branches, configuration profile state, including supported
  extensions and parameter overrides when visible.

### Organization access

Record:

- Organization administrators and member role distribution.
- Pending organization invitations and the role selected for each invite.
- Whether new invites are assigned the intended least-privilege role before
  they are sent instead of relying on post-join role changes.
- Whether SSO, teams, or other access-management controls are used for the
  organization.
- Organization SSO status, SSO email domains, and whether role management is
  delegated to the identity provider when that state is in scope.
- When role management is delegated to the identity provider, recent SSO and
  directory-sync role or team changes from the List SSO changes API
  (`GET /organizations/{organization}/sso/changes`, last 90 days; needs
  `manage_sso` plus member read access). Summarize by change type and reason
  rather than copying member emails or IdP groups into reports.
- Whether organization MFA is required for members when organization security
  posture is in scope.
- Whether operators and automation use predefined or custom organization roles.
- Which role the current agent or CLI/API member identity has, if visible.
- Whether a custom role would better fit repetitive agent or operator workflows
  than broad predefined membership.

### Branches and schema workflow

For Vitess, record:

- Production branch.
- Current number of development branches and whether it is close to the
  database's development branch limit. The default limit is 100, and the
  database setting can be adjusted from 1 to 5,000.
- Whether safe migrations are enabled for production and staging branches.
- Open deploy requests.
- Active deploy request queue position, operations, deployment progress, and
  throttler settings when a deploy request is in flight.
- Deploy request approval setting.
- Pending schema changes.
- Deletion-protection state for production and other long-lived branches.
- Whether branch strategy has a staging branch with safe migrations enabled.
- Read-only region topology by keyspace, including region slug, cluster size,
  and replica count.
- VTGate size, count, autoscaling settings, and latest resize-request state.
- Active MoveTables and Materialize workflows visible on the dashboard
  Workflows page, including workflow type, stream states, replication lag,
  copied/materialized tables, and any query that feeds a Materialize table.
  Creation and control remain CLI/API operations, not read-only dashboard
  actions.

For Postgres, record:

- Branch list.
- Deletion-protection state for production and other long-lived branches.
- Current number of development branches and whether it is close to the
  database's development branch limit. The default limit is 100, and the
  database setting can be adjusted from 1 to 5,000.
- Dedicated read replicas, their parent branches, regions, readiness,
  replication lag if exposed, pending changes, and attached PgBouncers.
- Whether branches were created from backup or empty.
- Whether restore drills use backup IDs or point-in-time restore branches.
- Whether any branch was recently detached from a dedicated read replica and
  whether the first backup after detach has completed.
- Whether schema changes are managed manually, through migrations, or through an ORM.
- Whether a separate branch is used for migration testing.
- Whether the team expects Vitess-style deploy requests; if yes, flag that Postgres branches do not use deploy requests in the same way.
- For import or migration planning, whether a PlanetScale Discovery Tool report
  exists and whether it has been reviewed through the public Migration Assessment
  Tool for compatibility blockers, migration complexity, and next steps. Leave
  generation and upload out of inventory. Confirm each separately before
  handling customer data in a migration assessment.
- Primary and replica topology, including whether there is an eligible replica
  for a planned switchover or whether a switchover would restart the single
  instance in place.
- Branch replica counts and whether Terraform manages them with
  `planetscale_postgres_branch.replicas`.

For Neki, record:

- Branch list and whether the database is single-shard or sharded.
- Data topology: unsharded tables, sharded tables, shard keys, reference
  tables, global secondary indexes, and authoritative shard groups.
- Router groups and configuration profiles used by each workload.
- Whether schema changes use native DDL or managed DDL workflows.
- Whether the team expects Vitess-style deploy requests; if yes, flag that Neki
  does not use deploy requests.

### Observability

Record:

- Insights availability.
- Whether query tags are present.
- Which tags appear.
- Whether high-cardinality tags are present.
- Whether complete/raw query collection is enabled.
- Active anomalies.
- Query error fingerprints and recent failed executions when query failures
  are in scope.
- Query patterns with high latency, high rows read, high error rate, or high execution count.
- If CLI access is available, whether `pscale insights queries`, `errors`, and
  `anomalies` agree with MCP/API evidence or expose additional evidence.
- Generated query-pattern reports when present; distinguish report metadata
  from live Insights query patterns.
- Query, table, tablet, and tag metrics that establish a baseline for the
  finding under review.
- Branch CPU, memory, disk, replication lag, and connection metrics for the
  assessed time window.
- Branch-level metrics relevant to the assessment window: query volume,
  latency, errors, connections, storage capacity/usage, table storage, and
  engine-specific utilization or tablet dimensions returned by the metrics
  API/CLI.
- Postgres and Neki CPU-heavy query patterns, Neki scatter query or shard-call
  evidence, and Vitess vindex-usage data when exposed by the Insights
  interface in use.
- For Vitess, query patterns with high bytes received, bytes received per
  query, or max bytes received per query, especially when large client
  statements or parameter payloads may explain ingress traffic.
- For Postgres and Neki databases in scope, whether high public network egress
  email notifications are available to the operators who need cost or traffic
  anomaly visibility.
- For Postgres and Neki memory reviews, distinguish the dashboard CPU/memory
  graph's Memory % from the detailed Memory panel: the percentage excludes
  reclaimable cache, while the panel includes cache breakdowns.
- Whether application deploy identifiers are visible in comments or tags.
- Existing Insights Agent runs and schedules related to slow queries or schema
  recommendations, including whether token scopes allow only read or also
  write access.
- If the customer exports PlanetScale Prometheus metrics, whether dashboards
  and alerts use `planetscale_pods_container_status_restarts_total` for
  restart counts and `planetscale_pods_container_last_terminated_reason` for
  the last termination reason. Treat
  `planetscale_pods_container_restarts_total` as deprecated.

### Organization integrations and app access

Record:

- Installed third-party OAuth applications with organization access.
- How many people authorized each application.
- When each application was last authorized.
- The organization, database, and branch permissions each app currently has.
- Whether dynamically registered apps, including MCP clients, were included
  by unchecking the dashboard's `Hide DCR apps` filter.
- Any apps that appear stale, over-scoped, or unactionable because evidence
  was unavailable.

### Access and audit metadata

Record:

- Service tokens used by automation, without revealing token secrets.
- Last-used timestamp, IP, location, and network operator for service tokens
  when available in the dashboard, API, or CLI.
- Audit-log IP and network-operator metadata when it helps explain access
  patterns or credential usage.
- Stale or unexpected service-token usage as a finding only when the evidence
  is read successfully and the expected usage pattern is known.

### Recommendations

Record:

- Open schema recommendations.
- Recommendation type.
- Affected table/query.
- Proposed DDL or action.
- Whether the recommendation was observed through MCP/API, dashboard, or
  `pscale insights recommendations`.
- Whether a branch/deploy workflow exists to evaluate it safely.
- Whether the recommendation can be implemented as application code, ORM migration, or database DDL.

### MCP and agent access

Record:

- Whether agents use the insights-only MCP server or the full MCP server.
- MCP authentication model: OAuth or service token.
- Organization MCP query access setting for OAuth clients when available:
  no query access, read-only queries, or read and write queries.
- Whether existing OAuth MCP clients may need revocation or reauthorization to
  pick up a stricter organization query policy.
- For service-token MCP clients, whether token permissions are scoped to the
  smallest set of organizations, databases, branches, and query capabilities
  needed. Do not read or record token secrets.

### Webhooks and automation

Record:

- Configured webhooks.
- Subscribed events.
- Whether `insights_agent_run.completed`, `insights_agent_run.skipped`,
  `insights_agent_run.failed`, and `insights_agent_run.canceled` are routed
  when Insights Agent runs drive follow-up automation.
- Enabled state.
- Last delivery success or failure.
- Destination category: Slack, PagerDuty, internal automation, CI, agent queue, unknown.
- Whether webhook signature verification is documented or implemented.
- Whether an Authorization header is required by the destination and
  whether one is configured. Record presence only; never capture or report
  the header value.
- Whether webhook handling is idempotent and asynchronous.
- CI/agent API authentication model: OIDC trust usage (for example GitHub
  Actions, Depot CI, Buildkite, Cursor Cloud Agent, or AWS trusts); long-lived
  service tokens; personal OAuth/MCP clients; and the documented revocation
  path for member access.

### Service token posture

Record:

- Service token metadata relevant to automation: name, scopes, expiration,
  last-use metadata, and CIDR/IP restrictions, and whether duplicate/update
  operations are part of the credential runbook. Never collect, record, or
  print token secrets.
- Whether service tokens have expiration dates.
- Whether any existing token has no expiration; do not treat it as broken, but
  note that creating, duplicating, or editing tokens now requires a TTL.
- Whether service tokens are least-privilege and use IP restrictions where
  appropriate.

### Postgres Traffic Control

For Postgres only, record:

- Existing budgets and rules.
- Budget inventory source: CLI budget list, optionally filtered by
  fingerprint, or the verified API path.
- Budget modes: off, warn, enforce.
- Limits: rate, capacity, burst, concurrency, warning threshold.
- Rules by fingerprint, keyspace, query kind, or tags.
- Whether tag rules match missing or empty values for required tags.
- Whether rules are tied to meaningful SQLCommenter tags.
- Whether any production budget is in enforce mode.

### Postgres safety

For Postgres only, record:

- Application role usage.
- Whether apps use the default role.
- Default role evidence from `pscale role default` when CLI access is
  available.
- Whether app roles are least-privilege.
- Whether any roles have the `REPLICATION` attribute, and whether each one is
  tied to an approved logical replication or CDC workflow.
- Whether dedicated read replicas exist for read-heavy, analytical, or
  regional workloads; which application connection targets use them; and
  whether those workloads tolerate asynchronous replication lag.
- Whether pg_strict is enabled for application roles.
- Current Postgres branch parameters that materially affect safety,
  observability, or pooling, including whether proposed changes require a
  restart.
- Whether logical replication slots exist, which external consumers use them,
  and whether slots that must survive switchovers and failovers have failover
  support enabled. Do not expect or recommend `patroni.slots`; logical slots
  are detected automatically.
- Whether PgBouncer is used for appropriate workloads.
- Whether dedicated PgBouncers are managed in Terraform, including size,
  target, replica count, and parameter overrides when present.
- Whether dedicated PgBouncer counts per availability zone
  (`replicas_per_zone`, Beta in the API) match where client connections arrive,
  without leaving any zone too thin to absorb failover traffic.
- Whether dedicated replica PgBouncers use availability-zone affinity when the
  application's locality and failover requirements justify it.
- Whether Postgres logs show relevant ERROR/WARNING entries, checkpoint
  activity, restarts, or role-specific symptoms during the incident window.
- Whether live connections show blockers, idle-in-transaction sessions, or
  connection saturation during an active incident.
- Postgres Metrics dashboard evidence for instance, storage, and PgBouncer
  pressure; use the tab-specific shareable URLs when available.
- Whether private connectivity and IP restrictions are configured,
  including IP restriction descriptions and any role/schema scoping.
- Whether backup retention and PITR meet the customer’s recovery expectations.
- Whether the team has rehearsed or documented primary switchovers for
  planned work and failover-tolerance validation.
- The weekly maintenance window, any pending restart-requiring maintenance,
  notice/deadline state, and whether the schedule has been rescheduled.
- The **Failover strategy** parameter (`manual` or default) and whether a
  planned-maintenance switchover is pending operator action.
- Current storage configuration: minimum storage, maximum storage,
  autoscaling state, IOPS, throughput, and whether Terraform or another
  infrastructure-as-code source owns those settings.
- Whether the database is on the current patched platform minor version. As of
  2026-11-13, new PlanetScale Postgres databases use 17.12 or 18.7, and Neki
  runs Postgres 18.7; existing databases receive platform security minor
  upgrades through maintenance.

### Parameters and infrastructure as code

For Postgres and Neki, record:

- Whether Postgres branch parameters are managed in the dashboard, CLI/API, or
  Terraform.
- Whether Neki configuration profile, admin, sidecar, or router parameters are
  managed in the dashboard, CLI/API, or Terraform.
- Which cluster or configuration-profile parameters are manually
  configured instead of default-owned.
- Whether Terraform or another IaC system is the source of truth for
  those parameters.
- Whether any Postgres branch or Neki parameter reports `requires_update`.
- Which configured or recommended parameters require a restart.
- For `huge_pages`, whether it is available for the current cluster size
  or Neki configuration profile and whether the `shared_buffers`
  combination is valid. If this cannot be verified from the dashboard,
  API, or IaC, mark it "not assessed" rather than assuming availability.
- Any pending parameter changes shown by the dashboard/API changes view.
- For Terraform-managed Neki routers, whether the configuration declares the
  complete intended parameter map, because omitted configurable parameters reset
  to defaults.
- Terraform provider version when Postgres bouncers or Neki router parameters
  are in scope.

### Neki topology and sizing

For Neki only, record:

- Shards and configuration-profile assignment.
- Configuration-profile size, storage type, storage capacity, and whether the
  profile uses network-attached storage or Metal.
- For AWS Metal profiles using M-10 through M-160, the separately selected
  fixed storage capacity. That capacity does not autoscale; additional storage
  requires choosing a larger storage option or larger size.
- Admin-service size and router size.
- Production failover replica count separately from read-only replica count.
- Read-only replica count per shard, which can be 0 to 8. Read-only replicas
  serve the `rdonly` target, reject writes, never become primary, do not
  acknowledge commits, and do not add write durability or failover capacity.
- Whether analytics, reports, exports, batch jobs, BI tools, or agents use the
  `rdonly` target through the Connect-page query target, connection option
  `-c __neki.target=RDONLY`, `PGOPTIONS`, or `SET __neki.target = 'rdonly'`
  before a transaction.
- Whether the application retries read connections and queries sent to
  `rdonly`, because those queries fail rather than falling back when no
  eligible read-only replica exists for a destination shard.
- Restore expectations: backup restores do not copy the read-only replica
  count, so restored branches start with no read-only replicas.

### Neki query planning

For Neki only, record:

- Whether problematic multi-join queries have been compared with the `fast`
  and `deep` planners using `EXPLAIN`.
- Whether `__neki.planner` is set in connection strings, session settings,
  database defaults, or role defaults.
- Whether shard statistics and relevant indexes are current enough for the
  selected planner to make useful cost decisions.

### Neki safety

For Neki only, record:

- Platform Preview status and any documented preview limitations that intersect
  the workload, import plan, schema, or operating model.
- Shard count, shard placement, router groups, and high-availability topology.
- Shard keys, reference tables, global secondary indexes, and whether data
  placement matches the application's query and transaction shape.
- Whether queries and transactions include shard-key predicates where needed.
- Whether cross-shard transactions appear in application-critical flows.
- Whether schema changes use managed DDL for large or busy tables and whether
  workflow status, completion, cancellation, and cleanup are tracked.
- Whether native DDL workflows include a router schema-visibility wait step
  using the emitted `__neki.wait_for_ddl(...)` call before dependent SQL.
- Whether backup and PITR coverage accounts for every managed shard and recent
  shard-set changes.
- Whether read-only workloads route to replicas and whether private
  connectivity is configured where required.
- Whether live router sessions show active connection pressure, long-running
  queries, idle-in-transaction sessions, or incomplete router coverage during
  an active incident.
- Whether the evidence came from the dashboard Connections page or
  `pscale branch connections show/top`.
- That Connections covers client sessions on routers only, not the
  connections from routers to each shard's Postgres instances.

### Vitess safety

For Vitess only, record:

- Safe migrations state.
- Deploy request workflow.
- Admin approval requirement.
- Gated deployment usage.
- Database-level migration throttler default and any active per-request
  throttler overrides.
- Upcoming and recent Vitess maintenance windows.
- Aggressive cutover posture: database default and any open deploy requests
  opted into aggressive cutover.
- Schema revert availability.
- Branch and keyspace topology.
- VTGate size, count, autoscaling, max count, and target CPU configuration.
- Whether Vitess keyspace, VTGate, or safe-migration settings are managed by
  Terraform.
- Whether Terraform manages `planetscale_vitess_branch` VTGate parameters or
  `planetscale_vitess_keyspace` VTTablet/MySQL parameters.
- Per-keyspace tablet throttler state and replication-lag threshold.
- Keyspace rollout concurrency settings when exposed.
- Keyspace parameter overrides and in-progress parameter changes.
- External keyspaces attached to production branches, including source host
  category, SSL mode, and whether source credential handling is documented.
- Active or recent MoveTables workflows, including source keyspace, target
  keyspace, workflow state, table scope, copy progress, traffic-serving
  state, and whether a `vdiff` verification is documented before traffic
  switches.
- Sharding/vschema status.
- VTTablet and MySQL settings visible from the Clusters page or API.
- Per-shard sizing state: whether enabled, which shards differ from the
  keyspace default, and why, plus whether Terraform declares them with
  `shard_cluster_sizes` on `planetscale_vitess_keyspace` (provider v1.23.0+).
- Whether sharded query patterns use relevant vindexes.
- Keyspace disk capacity, usage, storage limit, and disk scaling strategy
  (grow automatically, off, or shrink) when available.
- Backups and restore posture.
- Whether the recovery runbook covers emergency backups, including
  primary-versus-replica source selection.

## Evidence format

For every finding, include evidence:

- Source: MCP, CLI, API, dashboard-observed, SQL read-only, repository file.
- Path or command used.
- Timestamp.
- Raw value or concise excerpt.
- Confidence: high, medium, low.

## Output

Return:

- Inventory table.
- Missing evidence table.
- Risk flags.
- Recommended next skills to run.

End with:

“No changes have been applied.”
