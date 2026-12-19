# Weekly plugin releases

[Sync plugins](workflows/sync-plugins.yml) is the only scheduled job. Every Monday at 09:00 UTC it uses this repository's event commit and resolves [database-skills](https://github.com/planetscale/database-skills) once. The five matrix jobs run the [same builder](../script/plugin_sync.py) in parallel, validate skills and links, set the hosted MCP URL and prepare a patch version plus release notes. The source repositories stay independent.

A failed build stops all PR writes. A current plugin produces only a base marker. With writes enabled, the publisher checks for a superseded weekly PR even on unchanged runs. If the verified App owns the PR and signed head, it cancels any queued auto-merge, closes the obsolete PR and removes the bot branch. Each changed plugin gets one signed release PR. The publisher rechecks the base, paths, content tree, author, signature and release metadata. The default is review by a person. Fix conflicting or stale release PRs first and rerun the workflow on current main. No downstream code executes in the job that uses the App.

## Enable once

1. Land the central workflow first. With the repository variable `PLUGIN_SYNC_ENABLED` unset, scheduled runs and manual runs can only preview. Inspect all five diffs from a manual run on main.
2. Have Platform configure a protected `plugin-sync` environment in this repository, limited to main. Provide `PR_OPENER_APP_ID` and `PR_OPENER_PRIVATE_KEY` for an approved App restricted to the five targets with Contents and Pull requests write permissions. The existing per-plugin environments do not grant central access. Each matrix job requests a token for one repository. Reserve `release-v*` for that App in every target with a branch ruleset restricting creation, updates and deletion to the App. Signed updates replace the previous bot commit, so keep human edits off these branches. If a weekly PR was closed with its branch intact, inspect the branch and reopen that PR before retrying. Do not expose a broadly installed App key to this environment.
3. Finish or close competing sync and release PRs. Land the five plugin migrations together between weekly runs. They retire the old schedulers and leave each plugin's delivery mechanism in place. Keep the existing plugin `pr-opener` environments for Release Please.
4. Set the repository variable `PLUGIN_SYNC_ENABLED=true` and dispatch on main with **Build only** cleared. Confirm each signed PR and its diff. Preserve the generated branch, title, notes and `autorelease: pending` label. Merge under the existing review rules. Confirm the resulting tag and download the release archive. Run preview again with the same sources and expect no patches.
5. Only enable `PLUGIN_SYNC_AUTO_MERGE=true` after each target supports auto-merge and Platform has approved the rules. GitHub still enforces required reviews and checks. This flag never grants a bypass. To pause PR writes, clear `PLUGIN_SYNC_ENABLED` and cancel outstanding runs. Separately disable any already queued merges in the target repos.

## Delivery

Claude exposes the merged version through its repository marketplace. Codex, Antigravity, Cursor and VS Code use their existing Release Please publishers. Each generated PR is itself the release PR. A normal feature release still follows the existing process. If an archive upload fails after tagging, check the release assets and rebuild from the exact tag before retrying the upload. External store submissions and hosted MCP server deployments are separate.

The plugin names, file locations, submodules and index templates follow the client formats. Codex and Antigravity include two generated navigation indexes in addition to the source guides. Antigravity keeps the original skill paths, core workflow steps, approval gates and output sections inline. Detailed conditions, including the limits on scheduled work, live in required companion files. Only named sections in `ANTIGRAVITY_REFERENCES` move to adjacent files so their relative links still work. The builder stops for review on unrecognized oversized guides, missing or reordered section groups, or a generated file exceeding its read limit.

## Local preview

Use a clean, full-history clone of each source and a disposable clone of the target without initialized submodules. The builder stages changes in the target checkout. It never pushes. From the directory containing your clones, run the following for any matrix repository.

```sh
python3 -I skills/script/plugin_sync.py vscode-agent-plugin vscode-agent-plugin database-skills output
git -C vscode-agent-plugin diff --cached
```

Use a new output directory for every run. The builder retains existing pins when the files shipped by that plugin are identical. For example, only Claude and Cursor ship the operating README, and only Claude ships the database README. Workflow and builder edits alone only produce a release if they change generated output. Each updated pin links to its upstream comparison. A diverged source history stops the sync for review.
