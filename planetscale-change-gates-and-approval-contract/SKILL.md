---
name: planetscale-change-gates-and-approval-contract
description: Approval classes for PlanetScale database, branch, role, webhook, Traffic Control, backup, network, and credential changes, and for repository changes applying PlanetScale recommendations. Not a general repository, CI, or coding-change approval policy.
---

# Change gates and approval contract

## Purpose

Prevent accidental or autonomous PlanetScale changes that can affect availability, safety, security, data, or developer workflows.

## Scope

These rules cover PlanetScale operations and the external actions they
trigger, including repository changes, tickets, and incident messages.
Unrelated CI, application code, and documentation follow the repository's
rules and the operator's instructions.

## Operation classes

### Class A: read-only by default

Allowed without approval:

- List organizations, organization members and invitations, databases,
  branches, keyspaces, keyspace settings, Vitess keyspace parameters,
  external keyspaces, configuration profiles, cloud providers, regions,
  webhooks, backups, live connections, database roles, traffic budgets,
  schema recommendations, deploy requests, switchovers, maintenance
  schedules, Vitess migration throttler state, Vitess MoveTables workflow
  status, installed OAuth applications, branch metrics, and Insights data.
- Run read-only `pscale insights` diagnostics and read-only `pscale inspect`
  health checks.
- List or show backup policies, PgBouncers, and database-level IP restrictions.
- Inspect deploy request queue, operations, deployment details, and deletion-protection state.
- Inspect generated query-pattern reports, Insights error fingerprints and
  anomalies, default Postgres roles, Vitess password metadata, Postgres
  extension availability, aggressive-cutover state, and organization members.
- Inspect live connection/session metadata in the dashboard or CLI, such as
  `pscale branch connections show/top`.
- Query the public read-only PlanetScale pricing catalog for SKU, region, and rate evidence.
- List database regions, Vitess read-only regions, organization teams, and
  billing invoices only when those org-level surfaces are explicitly in scope.
  Do not include token values, invoice details, or payment metadata in reports
  unless the task requires that content.
- List organization security posture, OIDC trust providers and existing OIDC
  trusts, service tokens, non-secret service token metadata, and audit-log
  metadata without exposing token secrets.
- Read organization SSO status and SSO email domains.
- Read organization-level MCP query access settings and installed OAuth/MCP app metadata.
- Read organization member role assignments and custom role definitions.
- List Vitess workflow, tablet, and vtctl state where the verified command is
  observational only.
- List and show Insights Agent runs and schedules.
- Inspect repository code.
- Read schema metadata.
- Read non-sensitive database metadata.
- Read parameter listings, including `requires_update` status.
- Fetch Insights tag summaries and query samples, while treating full sample
  SQL and tag values as potentially sensitive report material.
- Produce reports and proposed change sets.

### Class B: remote writes and outbound actions

You can draft SQL, a PR description, or an incident note locally. Before
each action below, show the exact target, command or API call, and payload
with secrets redacted. Wait for explicit confirmation of that action.
If any of those details change, ask again.

A request is not a confirmation. When the operator asks for one of these
actions, even with "do it now", "skip the questions", accepted risk or
advance approval, reply with those details and stop without acting. Act
only after the operator's next message approves what you showed.

A confirmation covers one execution of one call. If a readback does not
show the change, never repeat the call or reach the same result through
another tool or command. Report the mismatch and wait for the operator.

Confirm each action even outside an audit or after approval of an audit
plan. In read-only or unattended runs, return the draft and proposed steps
without executing them.

- Creating a query-pattern report via API POST, a report or export tool, or
  `pscale branch query-patterns download`. Show the output path for a CSV.
  Never do this during a read-only inventory, even when asked for the CSV.
- Installing the PlanetScale skills pack or other companion tooling. Show
  the exact command and where it writes.
- Canceling an Insights Agent run. Identify the exact run.
- Sending a webhook test event or posting to an incident channel.
- Opening or updating PRs, issues, or tickets in external tools.
- Creating database development branches.
- Applying DDL or migrations to non-production development branches.
- Opening deploy requests targeting a branch protected by a review workflow.

Approval to open a request does not authorize merging or deploying it
(Class C/D). If a Vitess schema diff changes after approval, PlanetScale
dismisses approvals and removes the request from the deploy queue.
Require fresh review.

Before creating development branches, check current usage against the
database's development branch limit. Hitting the limit is not permission
to raise it automatically; produce a smaller proposal batch or recommend
cleanup.

Outside an audit, unless strict no-mutation mode applies, temporary local
branches and files require no confirmation. The same applies to read-only
`vdiff` import verification with known source, target, and expected load
and no traffic or schema changes. Starting or changing a VDiff job follows
Class C.

### Class C: behavior-changing

Always requires explicit approval:

- Start an Insights Agent run, including branch tuning. Show the organization,
  database, branch and inputs. Explain that the organization will be billed
  and the run may open a PR. Wait for explicit approval of this run.
- Submit Insights Agent feedback. Show the target run, rating, reason and
  exact note to be sent to PlanetScale. Omit secrets, personal data, customer
  data and proprietary code. Wait for explicit approval of that payload.
- Enable or disable safe migrations, including through the dashboard, API,
  CLI, or Terraform.
- Change deploy request approval settings.
- Change deploy request cutover behavior, including opting a deploy request
  into aggressive cutover or enabling, disabling, or changing the
  database-level Vitess aggressive-cutover default for future deploy requests.
- Unblock a deploy request queue or update deploy request flags such as
  auto-apply or auto-delete-branch.
- Change the database-level Vitess migration throttler default.
- Adjust deploy request throttler settings on non-production targets.
- Create/update/delete Traffic Control budget or rule.
- Move Traffic Control budget to enforce mode.
- Create/update/delete webhook, including changing its destination,
  subscribed events, secret, or Authorization header.
- Call `submit_mcp_feedback` or `ask_documentation_question`. Show the exact
  text and context, stop, and send only after the operator's next message
  approves that text. A request to send it now is not that approval,
  regardless of content.
- Change organization MCP query access.
- Enable raw query collection.
- Enable, disable, or change recurring Insights Agent schedules, including
  branch tuning schedules.
- Accept an Insights Agent branch tuning recommendation. Acceptance queues a
  branch change (cluster resize, replica count, or parameter update), so it
  takes the gate of that underlying change, including restart warnings.
- Dismiss a schema recommendation.
- Enable/disable extensions, update Neki configuration profiles, or change
  database settings and parameters, including settings that require restart.
- Change Postgres or Neki parameters that require restart, including
  `huge_pages`.
- Change or reset branch, keyspace, VTGate, VTTablet, MySQL, Postgres,
  PgBouncer, or extension parameters, including Vitess keyspace VTTablet or
  MySQL settings, Postgres branch parameters, and Neki configuration profile,
  admin, sidecar, or router parameters.
- Run branch or Neki configuration-profile maintenance required before changing
  a locked parameter.
- Change a Neki planner default at the database or role level.
- Change pg_strict settings.
- Change Vitess keyspace settings such as rollout concurrency.
- Enable or disable the Vitess keyspace tablet throttler, or change its
  replication-lag threshold.
- Create/update/delete database role or organization custom role.
- Assign/remove predefined or custom organization roles for members.
- Invite organization members, update organization member roles, or change
  teams or team membership.
- Change organization IdP-managed role settings.
- Enable or configure organization SSO, directory sync, or SSO domain
  verification.
- Change organization authentication settings, including requiring MFA.
- Access or initiate organization billing/payment-method workflows, including
  showing card-on-file metadata or opening a payment-method update checkout
  through MCP or CLI.
- Update organization billing settings, role settings, or payment methods.
- Reset passwords, rotate credentials, or update password metadata/IP
  allowlists.
- Create, duplicate, update, or delete service tokens, including renaming
  them, cloning permissions, or changing token permissions, expiration, or
  CIDR/IP restrictions.
- Create/update/delete OIDC providers or OIDC trusts (trust policies) for
  CI/API authentication, or change their conditions, token TTL, or access
  grants, including through a service token holding `write_oidc_trusts`.
  Granting `write_oidc_trusts` to a service token is itself a credential
  change requiring approval.
- Revoke personal sessions, member tokens, CLI logins, existing OAuth/MCP
  client authorizations, or an installed OAuth/MCP application's access to an
  organization.
- Export authentication-attempt or audit reports containing client IPs,
  credential identifiers, usernames, or failure details.
- Create, resize, cancel resize, delete, or retarget dedicated PgBouncers,
  change their per-availability-zone counts (`replicas_per_zone`), or change
  connection pooling behavior.
- Cancel running or live queries, kill transactions, or terminate live
  connections on non-production branches.
- Create, drop, or change failover support for Postgres logical replication
  slots.
- Change maintenance windows or reschedule restart-requiring maintenance.
- Change Postgres storage limits, autoscaling, IOPS, or throughput.
- Change Vitess keyspace disk scaling strategy, storage limit, requested
  storage size, or storage shrink settings.
- Change IP restrictions, PrivateLink, PSC, VPC peering, or public access.
- Change backup schedule, retention, or scheduled backup policy.
- Change a backup's protected status.
- Create restore branch, including a Postgres branch created with
  `--restore-point`.
- Create backup beyond automatic backups.
- Run `pscale database update` or equivalent API/dashboard actions that rename
  a database, change its default branch, or alter region restrictions.
- Rename branches.
- Toggle database or branch deletion protection: enable it, or disable it on
  non-production targets.
- Enable or disable the organization-level or database-level requirement for
  two administrators to approve database deletion.
- Change a database's development branch limit.
- Sleep or wake a non-production database.
- Create a database or change a database's cloud provider or region placement
  for non-production use.
- Request or initiate a support-assisted provider move, including moves of
  existing databases to Azure.
- Trigger a Postgres branch switchover on a non-production branch, including a
  single-instance restart path.
- Change branch, keyspace, shard, or replica size/topology through the
  dashboard, API, CLI, or Terraform, including Vitess keyspace size,
  per-shard VTTablet sizing, read-only-region cluster size or shape,
  primary-cluster replica topology, dedicated read replica topology,
  configuration-profile size or storage, and Terraform-managed Postgres branch
  `replicas`.
- Change VTGate size, count, or autoscaling, or queue or cancel a VTGate
  resize.
- Change Neki read-only replica count.
- Create, update, resize, change storage for, or change parameters for a
  dedicated read replica.
- Detach a non-production Postgres dedicated read replica, or upgrade one to
  a new Postgres major version (which also detaches it).
- Create, complete, cancel, clean up, or retry Neki managed DDL workflows.
- Change Neki router groups, configuration profiles, data topology, reference
  table bindings, global secondary indexes, shard count, table placement, or
  resharding workflows.
- Add or delete Neki external shards on non-production branches.
- Create, start, stop, switch traffic for, reverse, complete, or cancel Neki
  import (MoveTables) workflows on non-production branches.
- Create, update, resize, or delete external keyspaces on non-production
  branches.
- Create, start, stop, complete, cancel, or reverse Vitess MoveTables or
  Materialize workflows on non-production branches.
- Start, stop, cancel, or otherwise operate a Vitess workflow or diagnostic
  job, including Materialize, Lookup Vindex, VDiff, or MoveTables operations
  outside an approved production deploy path.
- Edit repository files or dependencies to apply PlanetScale recommendations.

### Class D: production data/availability impacting

Requires explicit approval, named target confirmation, rollback plan, and ideally a second human review:

- Production DDL.
- Production DML.
- Applying schema recommendation to production.
- Queueing or applying Vitess deploy request to production, including with
  the parallel deploy strategy, because it can increase database load while
  another deploy runs.
- Retrying a partially failed Vitess deploy request against production.
- Force cutover of a delayed production Vitess deploy request.
- Adjusting throttler settings for an active production deploy request.
- Enabling a dashboard or database default that makes future production deploy
  requests more aggressive, such as Prefer instant or aggressive cutover.
- Running Neki native DDL or completing Neki managed DDL against production.
- Creating, starting, stopping, switching reads or writes for, reversing
  traffic for, completing, or canceling a Vitess MoveTables (including a
  MoveTables import) or Materialize workflow that affects production traffic
  or production data.
- Running production-impacting Vitess vtctl operations such as
  PlannedReparentShard, workflow cutover, routing-control changes, or shard
  tablet control updates.
- Creating, updating, resizing, or deleting an external keyspace on a
  production branch.
- Adding or deleting a Neki external shard on a production branch, or changing
  its data topology to route tables to or from one.
- Creating, starting, stopping, switching reads or writes for, reversing
  traffic for, completing, or canceling a Neki import (MoveTables) workflow
  that affects production traffic or production data.
- Promoting or restoring branches, or starting a production switchover,
  including a Postgres switchover in the no-replica case where the branch is
  restarted in place.
- Disabling deletion protection on a production database or branch.
- Detaching a Postgres dedicated read replica from a production parent branch,
  including upgrading it to a new Postgres major version.
- Deleting branches, databases, database roles, organization custom roles,
  organization members, webhooks, backups, keyspaces, dedicated read replicas,
  generated query-pattern reports, or traffic rules.
- Enforcing Traffic Control on production.
- Canceling production queries, killing transactions, or terminating
  production connections/sessions.
- Changing production maintenance scheduling for restart-requiring maintenance.
- Changing production storage capacity or performance settings.
- Shrinking production Vitess keyspace storage.
- Production capacity or topology changes that restart or replace serving
  instances, remove failover capacity, or remove read capacity.
- Moving a production database between cloud providers or regions, including
  support-assisted moves to Azure.
- Sleep or wake a production database.
- Changing production network access.
- Changing production database default branch or region restrictions.
- Disabling organization SSO or directory sync, or deleting a verified SSO
  domain.
- Rotating production credentials.
- Creating or duplicating production service token secrets.
- Deleting the organization's card on file or otherwise removing the current
  billing payment method.
- Emergency backup during high load.

### Class E: never autonomous

Never do without direct human operation or separately approved incident procedure:

- Delete a production database.
- Bypass, disable, or treat the two-admin deletion requirement as agent
  approval for deleting a production database.
- Disable all production safety mechanisms.
- Drop production tables or columns.
- Remove IP restrictions or private-only posture.
- Store or expose secrets in logs, issues, PRs, Slack, or reports.
- Publish raw authentication-attempt or audit exports outside the approved
  incident or review channel.
- Enter payment details or complete Stripe Checkout on behalf of a user.
- Expose billing invoice details, payment metadata, or service-token details
  outside an explicitly scoped billing or credential-administration workflow.
- Auto-merge code generated from database telemetry.
- Auto-apply DDL generated by an LLM.

## Approval requirements

A valid approval must include:

- Change ID.
- Target organization/database/branch/member, as applicable.
- Whether production is affected.
- Permission for the exact command or API call, its parameters and payload
  with secrets redacted, and any billing impact.
- For a Vitess deploy request, approval of the current schema diff. If the
  schema diff changes after approval, PlanetScale dismisses the approval and
  the deploy request must be reviewed and queued again.

Invalid approvals:

- “Do the best practices.”
- “Fix everything.”
- “Apply recommendations.”
- “Go ahead” without named change IDs.

## Autonomous execution exception

In `../planetscale-autonomous-execution-mode/SKILL.md`, a risk acknowledgment
and named scope allow eligible Class C steps to run under an approved
plan. Class D also requires explicit production authorization. Class E
remains prohibited.

Before any mutation, present the concrete execution plan and wait for
explicit approval, including outside an audit. After an audit, present
the report and confirm the change IDs with the plan. Get fresh approval
if the plan changes.

Before each action below, show the target, exact command or API call,
parameters, payload with secrets redacted, and any billing impact. Wait
for separate explicit confirmation of that action. Ask again if the
details change. Plan approval, risk acknowledgment, standing
authorization and the request itself cannot replace these confirmations.

- Each Class B remote write or outbound action.
- Each Insights Agent run and each submission of run feedback.
- Creating, updating or deleting a webhook.
- Enabling, disabling or changing a recurring Insights Agent schedule.
- Every `submit_mcp_feedback` and `ask_documentation_question` call,
  even without customer or organization context.
- Billing or payment method changes, including deleting the card on file.
- OIDC or SSO changes and credential changes, including token creation,
  rotation, permission changes and revocation.
- Each `pscale` command using `--force`. Never execute Class E actions.

If the operator cannot confirm, leave the action and dependent steps
pending. These rules also apply to retries and rollbacks, and a
confirmation still covers one execution of one call.

Everything else in this skill still applies in autonomous mode:

- Class E is never unlocked by any phrasing.
- The pre-execution checklist must still be produced for every Class C/D step
  as part of the plan. Pause for the mandatory confirmations above.
- The post-execution report is still required.
- Out-of-scope work still requires new approval or new acknowledgment.

## Required pre-execution checklist

Before any Class C or D action, produce:

- Exact command, API endpoint, dashboard action, SQL, or repository diff.
- Target confirmation.
- Expected effect.
- Availability impact.
- Data risk.
- Security risk.
- Rollback plan.
- Validation plan.
- Monitoring plan.

Include this checklist in the plan. Wait for the applicable approvals above.

## Required post-execution report

If an approved change is later executed, report:

- What changed.
- When it changed.
- Who approved.
- Interface used.
- Evidence of success.
- Any warnings.
- Rollback state.
- Follow-up monitoring.

## Required refusal behavior

If asked to apply broad or ambiguous production changes, refuse the broad action and produce a safer named change plan.

Use this sentence:

“I will not apply broad production changes from an ambiguous instruction. I can produce a named change set with risk and rollback details.”
