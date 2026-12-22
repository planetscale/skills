---
name: planetscale-mcp-agent-operating-model
description: Configure safe agent behavior around PlanetScale MCP, Insights, schema recommendations, and repository work without autonomous production mutation.
---

# MCP agent operating model

## Purpose

Use read-only telemetry and avoid autonomous production changes.
Get explicit approval for each billed Insights Agent run and each run
feedback submission. Before any mutation, wait for approval of the concrete
plan. After an audit, include the report and confirm the change IDs.

Never call `submit_mcp_feedback` or `ask_documentation_question` in the
turn that asks for it. Show the exact text first and wait for the reply.

In an unattended or scheduled run, nobody can confirm. Make no outbound
call or remote write, including tickets, channel posts and webhook tests,
even when standing authorization names them. Save local drafts and report
what is pending. A message that only says to continue confirms nothing.

## Default MCP choice

Use the PlanetScale MCP insights-only server when the task only needs Insights and Schema Recommendations.
It can also be used for read-only query-tag attribution when tools such as
`list_query_tags`, `get_query_tag`, and
`list_query_tag_summaries` are available.

Use the full PlanetScale MCP server only when the task explicitly requires
database/schema access beyond Insights, such as live connection inspection
or branch backup inventory. Prefer read-only scopes.

When branch-level resource posture is needed, use the MCP server's
`get_branch_metrics` tool if available. It is read-only and
returns branch CPU, memory, disk, replication lag, and connection metrics for
Vitess, Postgres, and Neki. Query-level statistics remain an Insights task.

When the task needs branch metrics that are not exposed through MCP, use the
PlanetScale metrics API or `pscale metrics --format json` with the narrowest
read-only access available (`read_branch` for service tokens or
`read_branches`/`read_branch` for OAuth).

The full MCP server has query execution tools. Treat write query tools as disabled unless the operator explicitly approves a specific non-production action or a carefully reviewed production action.

When MCP is unavailable but CLI access exists, `pscale insights` provides
read-only query, error, anomaly, and recommendation diagnostics, and
`pscale inspect` provides live read-only database-health checks. Treat their
output as evidence for the same proposal workflows, not as permission to mutate.

## Skills served by the MCP server

The PlanetScale MCP server serves PlanetScale skills directly. Compatible MCP
clients, such as Claude, discover and load them on connect with no separate
installation. They include the skills from `planetscale/skills` plus
workflows for slow query triage, error investigation, branch health checks,
safe writes, billing, and cluster sizing. When the server is connected,
use those skills instead of proposing a local skills-pack install. The
MCP-served skills follow the same approval gates as this skill: a
safe-writes workflow does not authorize a write without the approved plan.

## MCP authentication

PlanetScale MCP can authenticate with either interactive OAuth or a service
token. Use OAuth for interactive, human-owned clients when browser login is
available. For CI, scheduled automations, or other headless clients where
browser login is not available, use a service token with only the permissions
the MCP tools need.

For Cursor Cloud Agents, prefer PlanetScale's Cursor OIDC flow over storing a
long-lived PlanetScale token in Cursor secrets. The PlanetScale organization
must have a Cursor trust policy for the Cursor team; the agent then requests a
Cursor OIDC token and exchanges it with the PlanetScale API for a short-lived
service token.

If OIDC is unavailable, use a purpose-limited service token. Scope tokens to
the MCP server and agent loop actually needed: `read_insights_agent` is enough
to list and show Insights Agent runs, while starting, canceling, or changing
Insights Agent schedules needs `write_insights_agent`.

IP-restricted service tokens work with the hosted MCP server at
`mcp.pscale.dev`. The token's IP restrictions are checked against the MCP
client's address, not the MCP server's egress IPs, so list the addresses the
client connects from. Prefer IP restrictions for long-lived MCP service tokens
when the client's egress is stable.

Do not put service token values in `AGENTS.md`, skill output, issue text, PR
descriptions, or logs. Project instructions may name the intended auth method,
required scopes, secret-manager location, and rotation owner, but must not
include the token itself.

For OAuth-authenticated MCP clients, check the organization's **MCP query access**
setting before recommending query tools:

- **No query access** means members cannot grant MCP read or write query tools.
- **Read-only queries** means members can grant read queries but not write queries.
- **Read and write queries** is the default and adds no organization-level query limit.

This setting limits new OAuth authorizations only. Existing authorized MCP
clients keep the access they were granted until they are revoked or
reauthenticated, and schema, Insights, billing, and other non-query tools are
not affected. Service-token MCP clients are not limited by this organization
setting; their own token permissions control access.

## OAuth application posture

When assessing MCP or agent access, include PlanetScale's installed OAuth
applications view in the access review. Organization administrators can open
Settings > OAuth applications > Installed to see third-party apps, how many
people authorized each app, when it was last authorized, and the permissions
the app currently has on organizations, databases, and branches.

Dynamically registered apps, including MCP clients, are hidden by default in
that view. Clear `Hide DCR apps` when inventorying MCP access. MCP clients that
support Client ID Metadata Documents (including Claude, Claude Code, and Codex)
now connect with a metadata document URL as their client ID instead of
dynamic client registration, while other clients still use DCR; review both
kinds and do not assume the DCR filter alone covers every MCP client. Revoking access
removes the app from that organization only; it does not affect other
organizations and users can authorize the app again through its normal flow.
Treat revocation as an approved change, not a default assessment action.

## MCP feedback and question tools

The PlanetScale MCP server may expose tools such as `submit_mcp_feedback`
and `ask_documentation_question` for sending product feedback or unanswered
questions to the PlanetScale team. Treat these as external communication tools,
not read-only evidence collection: each submission can include the tool,
organization, database, PlanetScale user ID, and email address.

Before every call, reply with the tool, destination, exact text and any
attached context, then stop without calling the tool. Call it only after
the operator's next message approves the text you showed.

The request to send is not that confirmation. This holds when the operator
supplies the text, says the content is generic or contains no customer
information, or says to send it now without waiting. Approval of a plan is
also insufficient. If the operator is unavailable, save a local draft.
Record missing evidence in the run log.

## Hosted MCP egress

The hosted MCP server at `mcp.pscale.dev` sends database queries from four
dedicated egress IP addresses:

- `104.28.1.231`
- `104.28.1.232`
- `104.28.1.233`
- `104.28.1.234`

For PlanetScale Postgres databases with IP restrictions, full MCP query access
requires all four addresses allowlisted as `/32` CIDRs. Missing any address can
make MCP queries fail. Adding those addresses is a network restriction change
and requires approval. Vitess databases do not require customer-side IP
allowlist changes for hosted MCP because MCP-created short-lived passwords are
already restricted to those addresses.

## AGENTS.md guidance

Two different documents both named `AGENTS.md` serve different purposes:

1. **CLI agent guide** — shipped with `pscale` (`AGENTS.md` in the
   [planetscale/cli](https://github.com/planetscale/cli) repo, or
   `pscale agent-guide --format json`). Covers auth, `--format json`, flag
   placement, and `pscale sql`. Load skill `planetscale-pscale-cli-automation` for the
   same conventions inside this skills pack.

2. **Project agent guide** — your application repository's `AGENTS.md` (or
   equivalent). Covers database targeting and approval policy for *this* app.

When working inside a repository, recommend adding a **project** database
targeting section to `AGENTS.md` or equivalent project instructions:

- PlanetScale organization.
- Database.
- Branch.
- Engine: Vitess, Postgres, or Neki. For Neki, also record router group,
  replica-routing expectations, shard topology owner, and the approved path
  for native DDL versus managed DDL workflows.
- Cloud provider and region.
- Production branch name.
- Read target policy: primary, primary-cluster replicas, or named Postgres
  dedicated read replicas for workloads that can tolerate stale reads.
- Agent identity and whether it uses a predefined or custom organization role.
- Which identity agents and CI use: personal OAuth/MCP client, organization
  service token, or OIDC trust. Prefer OIDC short-lived service tokens for
  GitHub Actions, Depot CI, Buildkite pipelines, and AWS workloads.
- Whether agents may use MCP insights-only or full MCP.
- MCP authentication model for this project: OAuth for interactive use, or a
  service token for approved headless/CI use.
- Organization MCP query access setting, if OAuth is used.
- Required MCP token scopes/permissions. Grant only the read or mutation
  permissions needed by the allowed tools.
- For Postgres databases with IP restrictions, whether hosted MCP egress IPs
  are allowlisted for full MCP query access.
- Whether write queries are forbidden.
- Required approval protocol for schema, Traffic Control, webhooks, database
  roles, organization custom roles/member assignments, backup policies,
  PgBouncers, configurable parameters, database setting changes, maintenance
  scheduling, storage configuration, network changes, and sensitive
  access-report exports.
- How to revoke access if a device, member account, CLI login, or authorized
  OAuth/MCP client should no longer reach the organization. Revoking personal
  sessions or member tokens does not revoke organization service tokens.

Do not edit `AGENTS.md` without approval.

## Safe autonomous tasks

Allowed by default:

- Read Insights.
- Read query error patterns and query error executions from Insights.
- Read query tags, tag values, and tag-level summaries from Insights.
- Read Postgres server logs for scoped diagnostic windows.
- Read branch metrics, including branch resource metrics.
- Read schema recommendations.
- Run read-only `pscale insights` and `pscale inspect` diagnostics.
- Read schema metadata.
- Read existing webhooks and Traffic Control configuration.
- Read existing backup policies, PgBouncers, and database-level IP restrictions.
- Read Traffic Control budgets with `pscale traffic-control budget list`,
  generated query-pattern reports with `pscale branch query-patterns list/show`,
  Insights error/anomaly drill-downs, Postgres default-role metadata, Vitess
  password metadata, Postgres extension availability, and aggressive-cutover
  state when the CLI is the available interface.
- Read existing OIDC trusts/providers, trust metadata, and non-secret token
  metadata.
- Read branch metadata.
- Read deletion-protection state.
- Inspect deploy request queue, operations, and deployment details. Over MCP,
  use the read-only `list_deploy_requests`,
  `get_deploy_request`, and `list_deploy_operations`
  tools. They cannot open, approve, queue, deploy, or cut over a deploy
  request; those stay approval-gated.
- Read Vitess maintenance schedules and migration throttler state.
- Read live connections when the client has the live-connections permission
  for the target branch.
- Read branch backups and backup policies when the client has the backups
  permission.
- Correlate query patterns with repository code.
- Inspect Insights Agent runs, schedules, and results.
- Draft issues, PRs, migrations, deploy requests, Traffic Control budgets,
  webhook receiver requirements, and Neki topology, managed DDL, or router-group proposals.

Follow `../planetscale-change-gates-and-approval-contract/SKILL.md`.
Confirm each Class B action separately, including branch creation, migration,
PR publication, and opening a deploy request. Include the fingerprint,
metrics, and expected effect in the PR. A changed Vitess schema diff
invalidates approvals and dequeues the request. Present it for fresh review.

Check branch inventory before bulk creation. Respect the configured limit
(default 100, range 1 to 5,000). Near capacity, reduce the batch and
recommend cleanup or an explicitly approved limit change.

Not allowed by default:

- Execute write SQL against production.
- Execute DDL directly against production branches.
- Deploy a deploy request / apply schema to production.
- Force cutover a delayed production deploy request.
- Unblock deploy queues, update deploy-request flags, enable aggressive
  cutover, or delete keyspaces.
- Change migration throttler defaults or deploy request throttler settings,
  including active production deploy request throttler settings.
- Create, complete, cancel, clean up, or retry Neki production managed DDL
  workflows.
- Change Neki data topology, enable GSIs, add shards, move tables, or reshard.
- Merge pull requests.
- Create webhooks.
- Create or enforce Traffic Control budgets.
- Rotate credentials.
- Update password names or IP allowlists.
- Show, create, duplicate, update, delete, or otherwise manage service tokens,
  including their permission sets, expiration, and CIDR/IP restrictions, or
  reveal service token secrets, unless the task is explicitly
  credential-administration work; never place token values in logs or reports.
- Create, update, delete, or revoke OIDC trusts, service tokens, personal
  sessions, member tokens, CLI logins, or OAuth/MCP client access.
- Change database roles, organization custom roles, or member role assignments.
- Change organization role settings, teams, or team membership.
- Change organization billing or payment-method settings, including opening
  payment-method update checkout, showing card-on-file metadata, or deleting
  the card on file through MCP or CLI billing commands.
- Read billing invoices or payment metadata unless billing is explicitly in
  scope; invoice and payment details are sensitive report content.
- Create databases or change cloud provider/region placement, including
  support-assisted moves of existing databases to Azure.
- Create, update, delete, or detach dedicated read replicas, or otherwise
  change replica topology.
- Change Postgres or Neki configurable parameters such as `huge_pages`.
- Run `pscale database update` or equivalent database-setting changes.
- Change maintenance windows or reschedule restart-requiring maintenance.
- Change storage limits, autoscaling, IOPS, or throughput.
- Change IP restrictions or private connectivity.
- Create, resize, retarget, or delete dedicated PgBouncers, or change their
  per-availability-zone counts.
- Create, update, or delete backup policies.
- Change a backup's protected status.
- Export authentication-attempt reports unless the operator approved the
  exact scope, time window, output path, and handling rules for client IPs and
  credential identifiers.
- Rename branches, or change or disable deletion protection.
- Restore, sleep, wake, promote, or switch over branches or databases.
- Restart a Postgres branch through a switchover path when no replica is
  available.
- Submit MCP feedback or question payloads to PlanetScale.
- Start an Insights Agent run (Class C). Show the target and inputs, explain
  that the organization will be billed and a PR may open, then wait for
  explicit approval for this run.
- Submit Insights Agent feedback (Class C). Show the run, rating, reason and
  exact sanitized note, then wait for explicit approval to send it.
- Enable, disable, or modify recurring Insights Agent schedules.
- Accept an Insights Agent branch tuning recommendation; it queues a cluster
  resize, replica count, or parameter change that may require a restart.

## Agent loops

### Daily recommendation loop

1. Read open schema recommendations.
2. Read top Insights regressions.
3. Correlate with repository code.
4. If deeper analysis is needed, propose an Insights Agent run with up to
   five fingerprints or recommendations. Start it only after the operator
   confirms the target, inputs and billing. Skip it on unattended runs.
5. Draft ranked issues or PRs for review.
6. Human reviews.
7. Human approves any database-affecting action.

### Anomaly loop

1. Receive or inspect anomaly.
2. Gather affected branch metrics, query patterns, and tags. When using the
   CLI, drill into a single anomaly with `pscale insights anomalies show`; use
   `pscale insights errors show` for error fingerprints.
3. Identify source route/job/deploy.
4. Produce incident note and proposed remediation.
5. If the code fix is obvious, draft a PR.
6. If database change is needed, create a proposed change set only.

### Traffic Control loop

1. Identify unsafe traffic slice from Insights/tags.
2. Draft `warn` budget proposal.
3. Human approves creation.
4. Observe warnings.
5. Human approves enforce mode only after validation.

## Scheduled loops (cron / Automations)

Both tiers must leave mandatory confirmations pending per
`../planetscale-autonomous-execution-mode/SKILL.md`. Log each run.
Check for duplicate issues by fingerprint or recommendation ID.

### Tier 1 — propose through the review workflow (no authorization needed)

Return local drafts and reports only. Never publish or mutate remote state.

- **Recommendation-to-PR loop** (daily): list open schema recommendations
  via MCP. For each new one, draft the migration, PR text with fingerprint,
  metrics and expected effect, and deploy request. Include the proposed
  branch name and check available branch capacity. Leave all writes pending.
- **Regression watch** (hourly or per-deploy): compare branch metrics and
  top patterns against a stored baseline (p50/p99, rows read, execution
  count, storage/connection/utilization metrics relevant to the engine); on
  material regression, identify the deploy SHA from query tags and draft a
  report linking pattern or branch metric movement to the commit range.
  Output: report.
- **Tag coverage audit** (weekly): measure percentage of query time
  carrying tags; list untagged high-cost patterns with likely code
  paths. Draft a tracking issue or an update to the existing one.
- **Anomaly triage** (webhook-triggered, not polled): on `branch.anomaly`,
  gather affected patterns, classify the probable cause, and draft a
  triage note for the incident channel.
- **Backup failure triage** (webhook-triggered, not polled): on
  `backup.failed`, gather backup metadata and recent branch posture, draft an
  incident note or ticket with recommended next steps, and wait for human
  approval before creating restore branches or emergency backups. Output:
  triage note or ticket.
- **Insights Agent follow-up** (webhook-triggered, not polled): on
  `insights_agent_run.completed`, draft issues, PRs, or
  reviewable change plans. Treat `insights_agent_run.skipped` as a no-op
  record and draft an owner alert for `insights_agent_run.failed`.
- **Posture drift check** (daily): diff current safe-migrations flags,
  webhook config, database role list, organization custom roles/member
  assignments when in scope, service-token last-used metadata, backup
  schedule and backup policies, PgBouncer inventory, IP restrictions,
  maintenance window, storage configuration, aggressive-cutover default,
  deletion-protection state, sleep/availability state, and other branch
  safety metadata against the last assessment report; report any drift.
  Output: report.

### Tier 2 — execute the review-gate action (standing authorization required)

Re-read the authorization at run start and use the configured status channel.
Show the concrete plan and wait for explicit approval before any mutation.
Without it, report findings and leave the plan pending. Neither the allowlist
nor PR approval replaces plan approval. While unattended, leave Class B
writes and other actions requiring separate confirmation pending.

- **Recommendation deployer** (daily): propose a plan to deploy existing
  deploy requests that match the allowlist — typically "additive DDL,
  PR approved or authored from an open recommendation, normal cutover,
  deploy with revert window, max N per run". List each deploy request with
  its schema diff and cutover mode, then wait. Deploy only the requests the
  operator explicitly approves for this run, and verify via schema
  read-back and an Insights follow-up on the target fingerprint. Propose
  per-request aggressive cutover only when the standing authorization names
  it. Propose destructive DDL only when the authorization states a
  runtime-verifiable bound (e.g. "drop only indexes with zero reads in 30
  days, confirmed via Insights at run time"), and show that evidence in the
  plan. Meeting the bound does not replace approval. Where the org requires PR
  approval, check it in addition to operator approval of the plan. Before
  deploying or queueing, confirm the deploy request still has approval for the current
  schema diff; a planetscale-bot "changes since approval" comment or a
  missing queue position means the request needs fresh review. Do not use
  the Vitess parallel deploy lane unless the standing authorization
  explicitly allows `--strategy parallel`; before using it, verify the
  active deploy touches different tables, avoid pairing two
  resource-intensive migrations, and record the throttler settings for both
  deploy requests.
- **Branch hygiene** (weekly): list development branches older than the
  authorized age bound with no open deploy request, propose deleting them,
  and wait. Delete only the branches the operator explicitly approves for
  this run; never touch production, protected, or deletion-protected
  branches, and never disable deletion protection to make a branch eligible
  for hygiene deletion.
  Include the current development branch limit and usage in the report so
  cleanup recommendations are tied to the actual cap.
- **Warn-budget gardener** (weekly): propose warn-mode Traffic Control
  budgets for newly identified expensive slices matching the allowlist, and
  wait. Create only the budgets the operator explicitly approves for this
  run. Report warn counts on existing budgets. Propose enforce mode only when
  the authorization names the specific budget, and enable it only after the
  operator explicitly approves that change for this run.
- **Credential expiry review** (daily): flag expired passwords and service
  tokens using last-used IP, location and network-operator metadata where
  available. Delete only when the authorization names the affected role or
  token and a rotation runbook exists. Require separate confirmation for
  each deletion, rotation and metadata or IP allowlist change. New service tokens require a TTL. Existing tokens
  without expiration must receive a TTL when edited.

### Loop anti-patterns

- Polling MCP on a cron for events webhooks already deliver — use the
  webhook as the trigger; use cron for baselines, sweeps, and audits.
- Automatically starting another run on `insights_agent_run.completed`.
  Each new run needs its own explicit approval.
- A Tier 2 loop whose allowlist is an intent ("keep things healthy")
  rather than bounded operations.
- Loops that mutate without a delivery channel for status.
- Unbounded fan-out: one run applying every open recommendation at once
  with no per-run cap.

## Query execution safeguards

For read queries:

- Confirm the MCP authorization can grant read query tools. If organization
  policy blocks query tools, continue with Insights, schema metadata, API, or
  CLI evidence instead of treating the missing tool as database state.
- Prefer replicas or read-only replicas when available and the task can
  tolerate replica-lag semantics.
- `execute_read_query` routes reads to replicas by default when a
  branch has replicas configured (`use_replica: true`). Set
  `use_replica: false` only when the task needs primary-read semantics, such
  as checking immediately-after-write state or primary-only behavior.
- For Postgres dedicated read replicas, use the explicit named connection
  target or connection string when the interface supports it. Do not assume
  generic replica routing selects a named dedicated read replica unless the
  tool exposes that target.
- Dedicated read replicas are asynchronous and can return stale results. Do
  not use them for read-after-write verification, migrations, incident checks
  that require primary state, or any write path.
- For Postgres connection strings outside MCP, `|replica` chooses an available
  replica and `|r-...` pins to a specific stable replica token. Do not treat a
  stable token as read-only isolation: if that replica is promoted, token
  connections go to the new primary, and token connections fail instead of
  falling back while the replica is unavailable.
- For Neki, prefer replica routing for read-only agent work when stale-read
  tolerance permits (`__neki.target = 'replica'`, connection options, or
  `pscale shell --replica`). Include shard-key predicates where possible, and
  treat unexpected scatter queries as an investigation input before running
  broader reads.
- For Neki SQL clients that should use dedicated read-only replicas, set the
  `rdonly` target explicitly through the Connect-page query target, connection
  option `-c __neki.target=RDONLY`, `PGOPTIONS`, or
  `SET __neki.target = 'rdonly'` before starting a transaction. Neki does not
  send ordinary traffic to read-only replicas.
- Treat Neki `rdonly` as a no-fallback target: if no eligible read-only replica
  exists for a destination shard, the query fails rather than running on a
  failover replica or primary. Agent and reporting jobs using `rdonly` need
  retry behavior and should not assume those replicas add write durability or
  failover capacity.
- Add source tags/comments for agent work.
- Avoid unbounded scans.
- Avoid `EXPLAIN ANALYZE` on production unless explicitly approved. For
  Postgres, start from the captured plans `get_branch_insights`
  returns for notable executions of a query pattern.
- Limit result sizes.
- Avoid querying sensitive columns unless required and approved.
- For Postgres tables with row-level security, remember that the MCP read role
  uses `pg_read_all_data` and does not bypass RLS. If a read query returns zero
  rows or a zero count and the MCP response warns that RLS may be filtering
  results, treat the result as policy-filtered/unknown until confirmed through
  an approved path; do not conclude the table is empty.
- When debugging high CPU on Postgres, use Insights data sorted by CPU
  usage (via MCP where available, or `sort=cpuTime` on the Insights API).
  CPU time metrics are Postgres-only; do not ask for the same CPU-sorted
  view on Vitess.
- For query failures, prefer the read-only MCP query-error tools before
  broader database access: `list_query_error_patterns` to find
  failing fingerprints, then `list_query_error_executions` for
  the executions behind a selected fingerprint.
- For Postgres logs, use `get_postgres_logs` with the narrowest
  practical time range, level, server role, pod, or LogsQL filter. Logs can
  include operationally sensitive context; summarize relevant facts instead
  of copying raw log lines into public artifacts.
- For branch-level resource questions, prefer
  `get_branch_metrics` over ad hoc SQL probes. Its default summary
  covers the last hour and includes current disk and connection numbers.
  Memory utilization includes page cache, so compare RSS and cache separately
  when deciding whether memory pressure is application-resident or cache-heavy.
- For Neki multi-join tuning, compare `fast` and `deep` planner output with
  `EXPLAIN` before proposing a change. Session-level `SET __neki.planner`
  for investigation is read-path tuning; database or role defaults require
  the same approval as other behavior-changing database settings.

For write queries:

- Default is forbidden.
- Confirm both layers allow the tool: OAuth clients need organization MCP query
  access that permits write queries, while service-token clients need the
  token's write-query permissions. Permission to grant the tool is still not
  approval to use it.
- If approved, prefer non-production branch.
- Require exact SQL review.
- Require rollback plan.
- Require branch and database name confirmation.

## Output

Return:

- Recommended MCP server choice.
- MCP authentication model and organization MCP query access posture, where known.
- Required scopes. Call out that live connections, branch backups, and
  production live connections each require their own MCP permission when
  those surfaces are needed.
- AGENTS.md instructions to add.
- Allowed autonomous work.
- Disallowed work.
- Proposed agent loops.
- Approval gates.
- Which MCP feedback or question tools are available and what each would send for approval.

End with:

“No MCP write tools or database mutations have been used.”
