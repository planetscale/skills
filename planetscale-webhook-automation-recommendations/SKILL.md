---
name: planetscale-webhook-automation-recommendations
description: Recommend webhook subscriptions and safe automation patterns for PlanetScale alerts, anomalies, schema recommendations, deploy requests, and agent workflows.
---

# Webhook automation recommendations

## Purpose

Review and recommend PlanetScale webhooks. Before creating, updating or
deleting each webhook, show the target and exact request with secrets
redacted. Wait for separate explicit confirmation, even in autonomous mode.

## Webhook design principle

A webhook triggers investigation. It does not grant permission to act.
Before each remote action, follow
`../planetscale-change-gates-and-approval-contract/SKILL.md`.
Wait for approval of the concrete plan before any mutation. Leave Class B
actions and sensitive changes as drafts when no operator can confirm them.

Webhook receivers can use two complementary protections: PlanetScale
signature verification proves the event came from PlanetScale, and an
Authorization header can satisfy receiver-side token requirements. When a
receiver such as Cursor, Devin, or an internal automation endpoint requires
Authorization, recommend configuring the full header value, including the
scheme (for example, `Bearer <token>`). PlanetScale sends the configured
value unchanged with each delivery.

## Events to evaluate

### General, Neki, and Postgres

- `branch.anomaly`: new Insights anomaly.
- `branch.out_of_memory`: Postgres or Neki out-of-memory event.
- `branch.primary_promoted`: primary failover/promotion.
- `branch.primary_switchover_imminent`: planned Postgres switchover or
  restart is about to start.
- `branch.ready`: branch created and ready.
- `branch.sleeping`: branch sleeping.
- `branch.start_maintenance`: maintenance starting.
- `backup.succeeded`: backup completed successfully.
- `backup.failed`: backup failed.
- `cluster.storage`: storage threshold or growth event.
- `database.access_request`: access request.
- `branch.schema_recommendation`: schema recommendation event for Postgres
  and Vitess databases.
- `webhook.test`: test event.

### Insights Agent runs

- `insights_agent_run.completed`: run finished with results.
- `insights_agent_run.skipped`: scheduled run had no open work or no recent
  relevant Insights data.
- `insights_agent_run.failed`: run failed.
- `insights_agent_run.canceled`: run was canceled.

### Vitess deploy lifecycle

- `deploy_request.opened`
- `deploy_request.queued`
- `deploy_request.in_progress`
- `deploy_request.pending_cutover`
- `deploy_request.schema_applied`
- `deploy_request.errored`
- `deploy_request.reverted`
- `deploy_request.closed`
- `keyspace.storage`

## Recommended routing

### Human alerting

Recommend routing these events to incident or operations channels:

- `branch.anomaly`
- `branch.out_of_memory`
- `branch.primary_promoted`
- `branch.primary_switchover_imminent`
- `branch.start_maintenance`
- `backup.failed`
- `cluster.storage`
- `keyspace.storage`
- `deploy_request.errored`
- `deploy_request.reverted`
- `insights_agent_run.failed`

### Engineering notification

Recommend routing these events to Slack, Linear/Jira, or deployment channels:

- `branch.ready`
- `branch.sleeping`
- `deploy_request.opened`
- `deploy_request.queued`
- `deploy_request.in_progress`
- `deploy_request.pending_cutover`
- `deploy_request.schema_applied`
- `deploy_request.closed`
- `backup.succeeded`
- `branch.schema_recommendation`
- `insights_agent_run.completed`
- `insights_agent_run.skipped`
- `insights_agent_run.canceled`

### Agent intake queue

Send these to an agent-safe workflow:

- `branch.anomaly`
- `branch.schema_recommendation`
- `deploy_request.errored`
- `backup.failed`
- `cluster.storage`
- `keyspace.storage`
- `insights_agent_run.completed`

Agents can summarize the evidence and draft a fix, PR, ticket, or incident
note. Follow Class B before publishing anything, creating a development
branch, applying a migration there, or opening a deploy request.

Keep production deploys, PR merges, Traffic Control enforcement and
network changes behind their review gates. Credential rotation always
requires separate confirmation. Standing authorization alone cannot
approve these actions. See `../planetscale-autonomous-execution-mode/SKILL.md`.

## Webhook receiver requirements

Recommend only receivers that meet these requirements:

- HTTPS endpoint.
- Fast 2xx response; expensive work is queued asynchronously.
- No dependency on following redirects.
- Signature verification using PlanetScale webhook signature header and the webhook secret.
- Authorization header configured when the receiving service requires a
  bearer token or other Authorization scheme.
- Idempotency by event ID or timestamp/resource tuple.
- Dead-letter queue or retry-safe logging.
- Human-readable audit trail.
- Clear owner and escalation path.
- Secret rotation procedure for webhook secrets and Authorization header
  values.

## Recommended automation flows

These flows describe proposed steps. Confirm each Class B action before
executing it, including posting to incident channels and testing webhooks.

### Anomaly to PR flow

1. Receive `branch.anomaly`.
2. Verify signature.
3. Queue job.
4. Fetch anomaly details and relevant Insights query patterns. When driving
   `pscale`, use `pscale insights anomalies show <database> <branch>
   <anomaly-id> --org <org>`; use `pscale insights errors show` for
   error-fingerprint-triggered flows.
5. Locate code path by SQLCommenter tags and repository search.
6. Classify as schema, code, Traffic Control, or unknown.
7. Generate a report and optional PR draft.
8. Ask human to approve database-affecting work.

### Insights Agent run completion flow

1. Receive `insights_agent_run.completed`.
2. Verify signature.
3. Queue job.
4. Fetch or read the run details from the event payload.
5. Draft issues, PRs, or change plans from the recommendations.
6. Route `insights_agent_run.skipped` as a no-op record, not an incident.
7. Draft an alert for the workflow owner with the failure context for
   `insights_agent_run.failed`.

### Schema recommendation to branch/deploy flow

For Vitess:

1. Receive `branch.schema_recommendation`.
2. Fetch recommendation details.
3. Apply the DDL to a development branch.
4. Open a pull request with fingerprint, metrics, and expected effect.
5. Open the deploy request and link it to the PR.
6. Deploy only within the approved plan and after all required reviews.

For Postgres:

1. Receive `branch.schema_recommendation`.
2. Fetch recommendation details.
3. Convert DDL to application migration.
4. Test on a non-production branch and record the result in the PR.
5. Open PR.
6. Apply to production on merge via the deployment pipeline, or on
   explicit approval where no pipeline exists.

For Neki:

1. Receive `branch.schema_recommendation`.
2. Fetch recommendation details.
3. Decide whether the change belongs in native DDL, managed Online DDL, or
   managed direct DDL.
4. For sharded tables, verify shard-key, reference-table, GSI, and scatter-query
   implications before proposing the workflow.
5. Open a PR or issue with the migration or managed DDL runbook.
6. Create, complete, cancel, clean up, or retry production managed DDL workflows
   only within the approved plan and after all required reviews.

### Deploy request lifecycle flow for Vitess

- Notify when opened.
- Validate owner and linked application PR.
- Alert when queued or in progress.
- Alert strongly when errored or reverted.
- Notify pending cutover and require owner acknowledgement for gated deployments.
- Record schema applied and correlate with application deploy.

### Backup outcome flow

- On `backup.failed` for Postgres or Vitess, draft an operations alert
  and a retry-safe incident ticket with the database, branch, backup ID,
  and failure time.
- Record `backup.succeeded` in the recovery audit trail when the team needs
  backup completion evidence for RPO/RTO reporting.
- Do not automatically restore from or delete backups in response to either
  event; produce a human-reviewable recovery recommendation instead.

### Planned Postgres switchover/restart notice flow

1. Receive `branch.primary_switchover_imminent`.
2. Verify signature.
3. Treat delivery as best-effort early signal, not a hard deadline.
4. Notify operations and ask applications to drain connections or finish
   in-flight work where the customer's runbook supports it.

## Anti-patterns to block

Do not recommend:

- Webhook directly runs production DDL, bypassing the PR/deploy-request
  workflow. (Driving the DDL through a branch, PR, and deploy request is
  the supported pattern, not an anti-pattern.)
- Webhook applies schema recommendations straight to production with no
  reviewable artifact.
- Webhook directly enforces Traffic Control.
- Webhook directly changes IP restrictions.
- Webhook directly rotates credentials.
- Webhook posts secrets or raw SQL with literals into public Slack channels.
- Webhook receiver ignores signature verification.
- Webhook receiver relies on a static Authorization header but skips
  PlanetScale signature verification.
- Webhook Authorization header values are copied into reports, PRs, issues,
  or logs instead of being stored only in the receiving platform's secret
  path.
- Webhook receiver does long-running work before returning 2xx.
- Webhook treats `insights_agent_run.skipped` as a failure or triggers a
  recursive Insights Agent run loop.

## Output

Return:

- Existing webhook inventory.
- Missing recommended subscriptions.
- Destination quality review.
- Signature verification status.
- Authorization header requirement and configured/not-configured status;
  never include the header value.
- Automation opportunities.
- Unsafe automation risks.
- Proposed webhook changes requiring approval.

End with:

“No webhooks or automation endpoints have been created, updated, or deleted.”
