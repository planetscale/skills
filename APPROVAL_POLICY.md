# Approval policy

Used by Cursor [PR Routing & Approval](https://cursor.com/docs/approval-agents).

## Changelog PRs (auto-approve)

PRs that update skills from the PlanetScale changelog are opened by a Cursor
Automation. They only edit skill guidance in markdown.

Treat a PR as a changelog PR only when **all** of the following match:

- Author is `cursor[bot]` / `app/cursor` (required; do not auto-approve based
  on title or body alone)
- PR body links the automation
  `https://cursor.com/automations/d0bce591-795b-11f1-ba66-0e7d0216e441`
- The diff only changes skill markdown: `.md` files inside a `planetscale-*/`
  skill directory (`SKILL.md` and reference `.md` files). Any change to
  `README.md`, `LICENSE`, `script/`, `.github/`, non-markdown files (such as
  `agents/*.yaml`), or files outside a skill directory leaves this path.

A PR that matches only some of these must not enter this auto-approve path.

For these PRs:

- **Approve** after Bugbot has finished reviewing.
- **Low-severity Bugbot findings are not a hard stop.** Wording, formatting,
  and consistency nits must not block approval.
- **Do not approve** if Bugbot reports Medium or High severity findings, or
  findings that look like real correctness or security issues. In that case,
  request review from `@planetscale/surfaces` and leave a short comment.
- Prefer approving over requesting Surfaces for clean or Low-only changelog
  PRs.

## All other PRs

Do not auto-approve. Route to `@planetscale/surfaces`.
