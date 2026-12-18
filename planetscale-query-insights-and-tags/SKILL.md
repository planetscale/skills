---
name: planetscale-query-insights-and-tags
description: Use PlanetScale Insights, branch metrics, and SQLCommenter-style query tags to attribute database load, identify risky queries, and prepare safe Traffic Control or schema recommendations.
---

# Query Insights, branch metrics, and tags

## Purpose

Use PlanetScale Insights and branch metrics to understand query behavior and
database-level resource trends, then recommend SQLCommenter-compatible tags
that make future diagnosis and Traffic Control possible. Do not change
database settings or repository code without approval.

## What to inspect

### Query behavior

For the selected database and branch, inspect:

- Top queries by total time.
- Top queries by time per execution.
- Top queries by rows read.
- Top queries by execution count.
- For Postgres, top queries by CPU usage (`sort=cpuTime` or
  `sort=percentCpuTime` on the Insights API).
- Metric trends for the query patterns under review. In the dashboard, use the
  query detail graph tab to plot the relevant metric over the selected time
  range — total, CPU, and I/O time, rows read or returned, block cache hit
  ratio, bytes returned, and other available metrics. Click query-table
  sparklines to drill into the corresponding pattern with that metric already
  selected.
- Queries with errors.
- Query error patterns and individual failed executions when available
  through MCP or CLI.
- Notable queries and active anomalies.
- For Postgres, captured `EXPLAIN (FORMAT JSON)` plans for notable executions
  (completed queries over 1 second or reading more than 10,000 rows). Compare
  a slow execution's plan with a fast one for the same pattern to spot a
  changed index or join strategy. Errored queries, uncollected notable
  executions, and executions from before capture was enabled have no plan.
  Prefer these captured plans over running `EXPLAIN ANALYZE` on production.
- Query patterns affected by recent deploys.
- Query patterns attached to schema recommendations.
- If CLI access is available, compare MCP/API evidence with read-only
  `pscale insights queries`, `pscale insights errors`,
  `pscale insights anomalies`, and `pscale insights recommendations` output.
- Generated query-pattern reports when they exist; keep those separate from
  live Insights patterns because reports are report artifacts, not the live
  pattern list.
- Weekly report query filters, when the database sends weekly report emails,
  to confirm internal or maintenance query noise is excluded with the same
  search syntax used in Query Insights.
- For Neki databases, shard-call counts, scatter query evidence, and whether
  query predicates include the routing keys expected by the data topology.
- For sharded Vitess databases, vindex usage for each query pattern: the
  percentage of traffic using relevant vindexes and the vindex-usage trend
  over time. The API exposes per-pattern `index_usages` and
  `routing_index_usages`; get the trend from the dashboard Vindexes tab or
  by comparing API windows. Treat missing or declining relevant-vindex
  usage as an indexing or routing investigation input, not as proof that a
  new index is required.
- For Vitess databases, request and response size metrics: bytes returned,
  bytes returned per query, max bytes returned per query, bytes received,
  bytes received per query, and max bytes received per query. Use high
  inbound/request bytes to identify clients sending unusually large
  statements or parameter payloads; use high outbound/response bytes to
  identify result sets or query patterns driving network egress.

### Branch metrics

Use branch metrics when the assessment needs database-level context beyond a
single query pattern:

- Time-series workload, latency, error, connection, storage, network, and
  engine utilization metrics.
- Current capacity or usage values, such as storage usage percentage or
  connection capacity.
- SQL query and tag-level metrics when a trend needs to be compared with
  Query Insights or SQLCommenter tags.
- Vitess tablet, keyspace, shard, fan-out, VTGate, and table-storage
  dimensions when available.
- Postgres CPU, memory, IOPS, WAL, replication, connection-pooling, and
  backup-activity metrics when available.

Start with branch metrics to establish the resource trend, then use Query
Insights to attribute that trend to query fingerprints, tags, routes, jobs,
or deploys.

### Insights API surface

Query Insights is public API: read-only GET endpoints under
`organizations/{org}/databases/{db}/branches/{branch}`, authorized by a
service token or OAuth token with `read_databases`/`read_database`; service
tokens need `read_database` permission for these endpoints. Use them for the
dashboard-backed telemetry surfaces: query statistics, per-fingerprint
statistics and summaries, query errors, anomalies, query tags and tag
groupings, and Postgres traffic budgets affecting a query fingerprint. Verify
exact paths in the OpenAPI reference before calling.

Service tokens are unchanged by DPoP. Custom OAuth API clients that opt in to
DPoP-bound tokens must send a DPoP proof on the token request and a fresh proof
on each API request.

The dashboard Insights view is no longer limited to the last 7 days: navigate
back through previous weeks to establish baselines and spot weekly or monthly
periodicity before drawing conclusions from a single window.

- `/insights` — aggregated statistics per query pattern over the requested
  window. Set the window with `from`/`to` (ISO 8601) or `period` (for
  example `1h`, `24h`); search SQL patterns with `q`; sort server-side with
  `sort` and `dir` — sort keys include `count`, `errorCount`, `rowsRead`,
  `totalTime`, `cpuTime`, `ioTime`, `percentTime`, `percentCpuTime`,
  `p50Latency`, `p99Latency`, `maxLatency`, `egressBytes`, and the
  `trafficControlWarnings`/`trafficControlThrottled` family. Filter with
  `tablet_type` (`primary`, `replica`, `rdonly`) and `type` (`SELECT`,
  `INSERT`, `UPDATE`, `DELETE`); trim responses with `fields`; paginate
  with `page`/`per_page`.
- `/insights/{fingerprint}` — individual collected executions for a
  pattern (timestamps, duration, rows, username, client address, error
  message). Available regardless of raw query collection; raw collection
  adds literal parameter values to these records.
  `/insights/{fingerprint}/summary` returns the single-pattern aggregate;
  `/insights/queries/{id}` fetches one execution.
- `/insights/errors` — error fingerprints with counts and messages (`q`
  searches the error message; sort by `count`, `lastRun`, `totalTime`, or
  `timePerQuery`). `/insights/errors/{fingerprint}` lists the failing
  executions behind one error fingerprint. From the CLI, use
  `pscale insights errors show <database> <branch> <fingerprint> --org <org>`
  for that drill-down.
- `/insights/anomalies` and `/insights/anomalies/{id}` — anomaly windows
  with per-query correlation coefficients identifying which patterns moved
  with the anomaly. From the CLI, use
  `pscale insights anomalies show <database> <branch> <anomaly-id> --org <org>`.
- `/insights/tags` — tag keys with observed values (`values_limit`,
  `literal_values_only`, and `fingerprint`/`keyspace` filters);
  `/insights/tags/{tag}` for a single key. `/insights/tags/summaries`
  groups the full statistics schema by one or more tag keys via the `tags`
  parameter — use it to attribute load to routes, jobs, or features
  without client-side aggregation.
- `/insights/{fingerprint}/traffic/budgets` — the Traffic Control budgets
  and rules that affect a fingerprint (Postgres).

Aggregates cover the requested window. Duration fields use names like
`sum_total_duration_millis` — not `total_time_millis` — with explicit
share-of-window percent fields (`sum_total_duration_percent`); both totals and
percentages are reliable for the window requested.

The response schema is shared across supported engines, but some fields are
engine-specific: CPU/IO durations and block-cache statistics
(`sum_cpu_duration_millis`, `blocks_read`, `block_cache_hit_ratio`, …) are
populated for Postgres and Postgres-derived engines such as Neki where
exposed; shard queries, keyspaces, and `tablet_type` appear for
sharded/routed engines; routing-index (vindex) usage is populated for Vitess.
Neki exposes sharded Postgres routing and scatter-query evidence where
available, and `tablet_type=rdonly` identifies traffic routed to read-only
replicas when the client explicitly uses the `rdonly` target. Vitess Insights
also surfaces request-size columns for bytes received from clients, including
average and max bytes received per query; these pair with bytes returned
columns to show both directions of query network traffic.

### Insights CLI surface

The `pscale insights` command group provides a read-only CLI surface for the
same diagnosis loop. When using `pscale`, prefer the native Insights commands
over ad hoc API paths, and use `--format json` for automation:

- `insights queries` — top queries ranked by total time, count, p99 latency,
  rows read, and related metrics.
- `insights errors` — failing query patterns with error messages.
- `insights anomalies` — resource anomalies and correlated query patterns.
- `insights recommendations` — schema recommendations with ready-to-apply DDL.
- `pscale insights tags <database> <branch>` lists tag keys.
- `pscale insights tags show <database> <branch> <name>` inspects one tag.
- `pscale insights tags summaries <database> <branch> --tags <key>` groups
  query statistics by one or more tag keys.
- `pscale insights queries samples <database> <branch> <fingerprint>
  --keyspace <keyspace>` fetches recent samples (collected executions) for a
  query pattern. Use the fingerprint and keyspace returned by
  `pscale insights queries`.
- `pscale insights queries show <database> <branch> <query-id>` for one
  execution; the ID is a sample ID, not a fingerprint.
- `pscale insights queries summary <database> <branch> <fingerprint>` for
  the aggregate for one fingerprint.
- `pscale insights queries traffic-budgets <database> <branch> <fingerprint>`
  for Postgres Traffic Control budgets affecting a fingerprint.

Treat CLI output as evidence for the same tables and recommendations this
skill produces; do not apply schema changes or change Traffic Control from
`pscale insights` output without explicit approval.

Query samples include full SQL, duration, and query tags. Treat them as
sensitive observability evidence: summarize patterns and measurements in
reports, and avoid copying literal SQL or tag values that may contain secrets,
PII, tenant identifiers, access tokens, or other customer data unless the
operator explicitly approved that disclosure path.

Use live Insights for current telemetry. Inspect existing report metadata
with `pscale branch query-patterns list/show`. Deleting a report requires
approval.

On Postgres and Vitess, `pscale branch query-patterns download` creates a
remote report before saving the CSV. Never run it during read-only work,
even when asked for the CSV. Before each download, show the organization,
database, branch, exact command and output path, then stop. A request for
the download is not the confirmation. Wait for separate Class B confirmation under
`../planetscale-change-gates-and-approval-contract/SKILL.md`.

### MCP Insights surface

When PlanetScale MCP is available, prefer the read-only Insights tools for
agent analysis. Query-error investigation and query-tag attribution can start
without hand-building API paths:

- `list_query_error_patterns` — failing queries on a branch,
  grouped by error fingerprint.
- `list_query_error_executions` — the individual failed
  executions behind a fingerprint, including normalized SQL and metadata.
- `list_query_tags` — tag keys on a branch's queries, observed
  values, and query counts.
- `get_query_tag` — one tag key and its values.
- `list_query_tag_summaries` — query statistics grouped by tag
  value, including total time, latency, rows read, and errors.
- `get_branch_insights` — query-pattern Insights for a branch. For
  Postgres, it marks executions with a captured `EXPLAIN` plan and returns the
  plans for the three most recent. When raw query collection is off, literals
  are removed from plans the same as from query text.

Use these tools to answer "which queries are failing?" and "which executions
sit behind this error fingerprint?" Treat their output as read-only Insights
evidence and apply the same sensitivity rules as execution-level API data.

### Branch metrics API and CLI surface

Branch metrics are read-only public API endpoints under
`organizations/{org}/databases/{db}/branches/{branch}`, authorized by a
service token with `read_branch` access or OAuth `read_branches`/`read_branch`
scope:

- `/metrics` — historical time series. Request one or more metric names and a
  named `period` or explicit `from`/`to` range.
- `/metrics/instant` — current metric values for capacity and utilization
  checks.

From the CLI, use `pscale metrics` with `pscale` 0.321.0 or later:

```bash
pscale metrics show <database> <branch> --org <org> --metric queries --metric latency_p99 --period 1h --format json
pscale metrics instant <database> <branch> --org <org> --metric planetscale_volume_usage_percentage --format json
pscale metrics report <database> <branch> --org <org> --period 1d --format json
```

Use `show` for targeted historical series, `instant` for current values, and
`report` for an engine-aware branch performance report. The report differs by
engine, so preserve the `engine`, `period`, and section names in evidence.

Other read-only metrics commands:

- `pscale metrics queries`, `pscale metrics tables`, and
  `pscale metrics tags` for query-pattern series, table storage, and tag-set
  metrics on Postgres or Vitess.
- Vitess-only `pscale metrics tablets` and `pscale metrics keyspace-tables`
  for tablet series and keyspace-grouped table storage.

### Tag coverage

For each expensive or anomalous query, determine:

- Is it tagged?
- Which service produced it?
- Which route, job, controller, or action produced it?
- Which deployment SHA produced it?
- Are required tags missing or present with empty values?
- Is the tag cardinality safe?
- Are tags consistent across frameworks and languages?
- Use the tags API to answer these questions: `/insights/tags` shows which
  keys and values are present, and `/insights/tags/summaries?tags=...`
  attributes load per tag value. With the CLI, use `pscale insights tags`
  and `pscale insights tags summaries` for the same read-only tag
  inventory. The MCP query-tag tools expose the same investigation path in
  agent clients. In the Vitess dashboard, filter the query table with
  `tag:key:value` and drill into query details to see tags on individual
  executions. Built-in query metadata and SQLCommenter tags are both valid
  attribution sources.

### Raw query collection

Check whether raw query / complete query collection is enabled. On
Postgres the effective state is the `pginsights.raw_queries` cluster
parameter (per branch, default `false`); inspect branch parameters with
`pscale branch parameters list <database> <branch> --org <org> --format json`
or in the dashboard Extensions tab. The database API object's
`insights_raw_queries` field is a separate surface. When the two differ, report
the cluster parameter as the effective state and do not describe the difference
as an inconsistency. On Vitess there is no cluster parameter; the database API's
`insights_raw_queries` field is the effective state.

Report it as a capability state, not a risk posture. Raw query collection
records literal parameter values per execution, which pattern-level Insights
data does not provide. It is the mechanism for isolating which specific
invocation of a pattern is pathological. Execution-level records are
retrievable from `/insights/{fingerprint}` with or without raw collection;
raw collection adds the literal parameter values to those records.

When it is disabled, the finding is a capability gap: identify the query
patterns in this assessment where pattern-level data is insufficient
(unexplained latency variance within a fingerprint, tenant- or
parameter-dependent behavior) and state that raw collection would resolve
them. State the operational property once, as fact: literal values become
visible to the observability pipeline. Where the customer's data-handling
requirements constrain this, scoped enablement (incident windows, defined
retention) and leaving collection disabled are both valid outcomes —
record the rationale rather than a default judgment in either direction.

Tags and raw collection are complementary instruments: tags attribute a
pattern to a code path; raw collection identifies the specific invocation.
Assessments should evaluate both.

### Insights Agent

Reuse existing runs first. Before starting any Insights Agent run, including
branch tuning, show the organization, database, branch and inputs. Explain
that the organization will be billed and the run may open a PR. Wait for
explicit approval of this run (Class C).

After approval, start a run from the CLI with `pscale insights agent runs create` or from MCP
with `start_insights_agent_run`, passing at most five slow query
fingerprints or schema recommendations.

Service tokens need `read_insights_agent` to list and show runs, and
`write_insights_agent` to start or cancel runs. Before canceling a run,
show the target run and exact request and wait for separate Class B
confirmation. Updating recurring
`slow_query` or `schema_recommendation` schedules with
`pscale insights agent schedules update` or
`update_insights_agent_schedule` is an automation change and needs
approval under `../planetscale-change-gates-and-approval-contract/SKILL.md`.

Branch tuning runs (Vitess and PlanetScale Postgres; not yet Neki) analyze the
last 7 days of Insights data, CPU and memory metrics, and current parameters,
then recommend cluster size, replica count, or parameter changes. Each
recommendation carries evidence, a risk level, cost implications, and a
restart warning when applicable. Nothing is applied automatically: accepting a
recommendation queues a normal branch change rather than opening a PR, so gate
acceptance by the underlying resize, replica, or parameter change class. Runs
can start on demand (dashboard **Clusters** page, CLI, or MCP) or on a
per-branch schedule. The 7-day window misses periodic peaks such as monthly
batch jobs; check older Insights weeks before accepting a downsize.

When Insights Agent is part of the workflow, review completed runs alongside
the underlying query patterns or schema recommendations:

- Confirm whether a run opened a PR, explained that no change was justified, or
  failed/skipped.
- Before sending feedback (Class C), show the target run, rating, reason
  and exact note. Wait for explicit approval to submit that payload.
- Completed runs can be rated from the dashboard, CLI
  (`pscale insights agent runs feedback`), API, or MCP
  (`submit_insights_agent_feedback`). Use feedback to record
  why a run was not useful (`wrong_diagnosis`, `fix_wont_work`, `too_risky`,
  `already_known`, `doesnt_fit`, or `other`).
- Keep feedback notes free of secrets, personal data, customer data, and
  proprietary code excerpts; the note is sent to PlanetScale.

## SQLCommenter tag schema

Recommend this baseline tag set:

- `application`: stable app name.
- `service`: service or process name.
- `environment`: production, staging, development.
- `route`: normalized route template, for example `/accounts/:id/orders`, not `/accounts/123/orders`.
- `controller`: framework controller name where applicable.
- `action`: framework action name where applicable.
- `job`: background job class or worker name.
- `queue`: background queue.
- `feature`: bounded feature name for traffic classes like export, report, search, billing, checkout.
- `release_sha`: short git SHA or deploy identifier.
- `source`: app, worker, script, agent, mcp, bi, integration.
- `tenant_tier`: free, pro, enterprise, internal, only if bounded.

Do not recommend these tags by default:

- `user_id`
- `request_id`
- `tenant_id`
- `email`
- `session_id`
- raw URL
- unbounded GraphQL operation text
- access token
- secret

If the customer needs tenant-level isolation, recommend a bounded abstraction first, such as tenant tier, cell, shard, or customer class. Tenant ID is only acceptable with explicit approval after cardinality and privacy review.

## Cardinality rules

Flag a tag as unsafe when:

- Values are unbounded.
- Values include IDs, UUIDs, emails, slugs, or raw paths.
- The same query pattern emits many unique tag combinations.
- The tag would make Insights or Traffic Control aggregation noisy.

Recommend normalizing at the application boundary.

## Analysis output

For each top query pattern, produce:

- Fingerprint or normalized query.
- Current Insights and branch metrics that explain the finding.
- Current tags.
- Missing tags.
- Likely source in application code.
- Whether it is a schema recommendation candidate.
- Whether it is a Traffic Control candidate.
- Whether it is an application optimization candidate.
- Evidence source: live Insights pattern, single error/anomaly drill-down, or
  generated query-pattern report.

## Recommendation classes

### Add tags

Recommend SQLCommenter instrumentation when query attribution is weak.

### Improve tag normalization

Recommend replacing high-cardinality tags with bounded values.

### Add Traffic Control warning budget

For Postgres only, recommend `warn` mode budgets for expensive but important
routes, jobs, analytics, exports, third-party integrations, or traffic missing
required tags. Missing-value tag rules are useful during instrumentation
rollouts because they match queries where a tag is absent or empty.

### Add schema recommendation workflow

For Vitess, recommend turning open schema recommendations into
branch/deploy-request work. For Neki, recommend a reviewed migration or issue
that names the native DDL or managed DDL path and verifies shard-key,
reference-table, GSI, and scatter-query implications. For Postgres, recommend
turning recommendations into reviewed migrations against a non-production
branch.

### Fix code path

Recommend a repository PR when the expensive query is caused by N+1, missing pagination, accidental eager load, unbounded export, broad search, or polling.

## Safety rules

Do not:

- Enable raw query collection.
- Paste full query samples containing sensitive literals or tag values into
  public/shared reports.
- Add tags to code.
- Change weekly report query filters.
- Change Traffic Control budgets.
- Apply schema recommendations.
- Run production EXPLAIN ANALYZE on expensive queries.

Without explicit approval.

## Output

Return:

- Query risk table.
- Tag coverage table.
- Bad/high-cardinality tag table.
- Recommended tag schema for this application.
- Candidate Traffic Control slices.
- Candidate schema and code changes.
- Candidate Insights Agent runs for unresolved slow query fingerprints or
  schema recommendations.
- Proposed changes requiring approval.

End with:

“No Insights, tag, repository, or Traffic Control changes have been applied.”
