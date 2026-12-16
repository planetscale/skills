---
name: planetscale-schema-recommendations-agent-loop
description: Safely triage PlanetScale schema recommendations and turn them into reviewed branches, migrations, issues, or pull requests without applying production changes.
---

# Schema recommendations agent loop

## Purpose

Use PlanetScale schema recommendations as high-quality input to agents. Convert recommendations into safe implementation plans, issues, branches, migrations, or pull requests. Do not apply recommendations directly.

## Inputs

Collect:

- Open schema recommendations.
- Source of the recommendation: MCP/API, dashboard, webhook, or
  `pscale insights recommendations`.
- Recommendation number or ID.
- Recommendation type.
- Affected table, keyspace, schema, and query pattern.
- Suggested DDL; when using the CLI, fetch one recommendation's full
  ready-to-apply DDL with
  `pscale insights recommendations show <database> <number> --org <org>`.
- Supporting Insights evidence.
- When CLI access is available, supporting evidence from `pscale insights
  queries` or related read-only diagnostics.
- Application repository and migration system.
- Engine: Vitess, Postgres, or Neki when schema recommendations are available for the target.
- Target branch.
- Trigger source: scheduled inventory, manual request, or
  `branch.schema_recommendation` webhook.
- Existing Insights Agent runs for the same recommendation, if any.

## Recommendation types to recognize

- Add index for inefficient query.
- Remove redundant index.
- Prevent primary key ID exhaustion.
- Drop unused table.
- Upgrade legacy charset or collation.
- Other DDL recommendation.

## Triage questions

For each recommendation, answer:

- Is this still open and relevant?
- Which query patterns triggered it?
- Which application code paths generate those queries?
- Does the single-recommendation detail still show the same full DDL, target
  object, and supporting telemetry as the list output suggested?
- Is the recommendation safely expressible in the application’s migration framework?
- Does the ORM/schema source of truth need to change?
- Can it be tested on a non-production branch?
- What is the expected impact on reads, writes, storage, and deploy time?
- Is there a rollback or revert path?
- Is there a competing recommendation or migration?

## Engine-specific implementation path

### Vitess

Recommended path:

1. Create or use a development branch, after checking current usage against
   the database's development branch limit.
2. Apply the schema change to that branch only after approval.
3. Open a deploy request only after approval.
4. Use deploy request review to inspect schema, shard impact, data-loss warnings, lint errors, and conflicts.
5. If the schema diff changes after approval, require fresh review. PlanetScale
   dismisses existing approvals, comments with the changes since approval, and
   removes queued deploy requests from the queue.
6. When monitoring an active deploy request, use queue, operations, and
   deployment inspection as read-only evidence before proposing any throttler
   change.
7. Use the normal safe migration path unless instant deployment or per-request
   aggressive cutover is explicitly justified and approved. If the dashboard
   **Prefer instant** setting is enabled, remember that it changes the human
   dashboard default only; CLI/API deploys still require explicit `--instant`
   or `instant_ddl`.
8. Choose serial deployment by default. Use `--strategy parallel` only when the
   approved deploy request is independent of the active deploy, touches
   different tables, and the operator accepts the extra database load risk.
9. Deploy only after approval.
10. Monitor Insights and anomaly state after deployment.

If a Vitess deploy queue is blocked after a failed deploy or revert, treat
`pscale deploy-request unblock` as an operational mutation that requires the
same explicit approval as other deploy-request state changes. Updating
auto-apply or auto-delete-branch on an existing deploy request is also a gated
mutation.

Default output before approval: issue or PR with migration proposal, not a live deploy request.

### Neki

Recommended path:

1. Convert the recommendation into the application's migration framework where
   possible.
2. Decide whether the change needs Neki managed DDL:
   - Use managed Online DDL when direct execution could block traffic, rewrite a
     large live table, or build an index aggressively on the serving table.
   - Use managed direct DDL when no shadow-table copy is needed but workflow
     coordination, readiness, explicit completion, and cleanup are still useful.
   - Use native DDL only when the operation is safe to execute immediately and
     does not need workflow tracking or an explicit completion gate.
3. Test on a non-production branch.
4. For sharded tables, verify the affected shard key, reference-table, GSI, and
   scatter-query implications before proposing the workflow.
5. Open PR with the proposed migration or workflow instructions.
6. Create, complete, cancel, clean up, or retry production managed DDL workflows
   only after approval.

Neki also needs checks for configuration-profile assignment and whether the
affected workload runs on primaries, replicas, or the `rdonly`
read-only-replica target. Do not treat read-only replicas as a failover or
durability mechanism when evaluating rollout risk.

Default output before approval: migration PR or issue with the Neki DDL path,
not production native DDL and not a live production managed DDL workflow.

### Postgres

Recommended path:

1. Convert DDL into the application’s migration framework where possible.
2. Test against a non-production branch, after checking current usage against
   the database's development branch limit.
3. Run application tests and relevant query checks.
4. Open PR.
5. Apply production migration only after approval.
6. Use backups/PITR runbook as recovery plan, not as a substitute for migration review.

Default output before approval: migration PR or issue, not production DDL.

## Codebase correlation

When a repository is available:

- Search for the table and column names.
- Search for ORM model definitions.
- Search for migrations.
- Search for query fingerprints, route tags, job names, and controller/action names from Insights.
- Identify whether the recommendation should be implemented in database DDL, ORM schema, raw migration, or application query code.

## Insights Agent triage

Reuse existing runs first. If more evidence is needed, propose an Insights
Agent run through CLI or MCP with up to five recommendations. Show the
organization, database, branch and inputs. Explain that the organization
will be billed and the run may open a PR. Wait for explicit approval of
this run (Class C). Run results provide evidence only. Applying a
recommendation still requires the safeguards below.

Do not enable, disable, or change recurring `schema_recommendation` schedules
without approval.

## Safety checks before proposing implementation

Block direct application when:

- The recommendation is stale or already addressed.
- The affected table is small enough that the benefit is unclear.
- The index would be redundant with an existing index.
- The index would hurt write-heavy workloads without enough read benefit.
- The table appears unused but repository references are ambiguous.
- Dropping a table or index lacks owner confirmation.
- The migration framework has a different schema source of truth.
- The recommendation targets production and no branch/test plan exists.
- Creating another development branch would exceed the database's configured
  development branch limit. Recommend deleting stale branches or obtaining
  explicit approval to raise the limit before opening more proposal branches.

## Postgres TIN search recommendations

When a recommendation or code review involves PlanetScale Postgres TIN
full-text search indexes:

- Capture whether the desired search semantics need stemming. TIN supports
  per-index Snowball stemming with options such as `WITH (stemmer = 'en')`.
- For ranked queries, include a stable secondary ordering key after
  `tin.score(ctid)` so equal-score rows keep deterministic order without
  forcing an unbounded scan.
- If changing stemming on a populated index, add `REINDEX` to the validation
  and maintenance plan.
- If the cluster is not on the needed TIN library version, include the
  cluster update/restart and `ALTER EXTENSION tin UPDATE;` steps as explicit
  prerequisites.

## Dismissing recommendations

`pscale insights recommendations dismiss <database> <number> --reason
"..."` changes recommendation state. Use it only after approval when the
recommendation is confirmed stale, intentionally not applicable, already
addressed by another tracked change, or not worth pursuing for a documented
reason.

Before proposing dismissal, record the recommendation number, affected table
or query pattern, evidence reviewed, and the exact reason that should be
attached. After an approved dismissal, read recommendations back and include
the state change in the post-execution report. Never dismiss simply to clear a
queue before triage.

If a hosted Insights Agent run already attempted the recommendation, include
its outcome in the triage. Before submitting feedback (Class C), show the
run, rating, reason and exact note with sensitive details removed. Wait for
explicit approval of that payload.

## Output

For each recommendation, produce:

- Recommendation ID/number.
- Type.
- Severity and expected benefit.
- Evidence from Insights.
- Affected schema.
- Suggested DDL.
- Application code owner or likely location.
- Safe implementation path.
- Validation plan.
- Rollback/revert plan.
- Approval requirement.

End with:

“No schema recommendations have been applied.”
