"""Build a provider's generated files in a clean, disposable plugin checkout."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import NamedTuple

OPERATIONS = Path(__file__).resolve().parents[1]
ENDPOINT = "https://mcp.pscale.dev/mcp/planetscale"
PROVIDERS = {
    "claude-plugin": (".mcp.json", "planetscale"),
    "cursor-plugin": ("mcp.json", "PlanetScale"),
    "codex-plugin": (".mcp.json", "PlanetScale"),
    "antigravity-plugin": ("mcp_config.json", "ps"),
    "vscode-agent-plugin": (".mcp.json", "planetscale"),
}


class Source(NamedTuple):
    repo: str
    path: Path
    skills: dict[str, str]
    sha: str

    @property
    def root(self):
        return self.path.parent if self.repo == "database-skills" else self.path

    @property
    def url(self):
        return f"https://github.com/planetscale/{self.repo}"


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args], text=True).strip()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def require_regular_tree(root):
    if root.is_symlink():
        raise ValueError(f"Unexpected symlink: {root}")
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink: {path}")


def read_skill(path):
    text = (path / "SKILL.md").read_text()
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"Missing frontmatter in {path}")
    header = "\n".join(lines[1 : lines.index("---", 1)])
    names = re.findall(r"^name:\s*(.+)$", header, re.M)
    if (
        len(names) != 1
        or names[0].strip().strip("\"'") != path.name
        or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", path.name)
        or len(path.name) > 64
    ):
        raise ValueError(f"Invalid or mismatched skill name in {path}")
    description = re.search(r"^description:[ \t]*(.*(?:\n[ \t]+.*)*)", header, re.M)
    if not description or not description[1].strip():
        raise ValueError(f"Missing description in {path}")
    summary = " ".join(description[1].lstrip(">|+-").strip("\"' ").split())
    if not summary or not "\n".join(lines[lines.index("---", 1)+1:]).strip():
        raise ValueError(f"Empty skill or description in {path}")
    return summary


def discover(repo, checkout):
    if git(checkout, "status", "--porcelain", "--ignored"):
        raise ValueError(f"Source checkout must be clean: {checkout}")
    require_regular_tree(checkout)
    root = checkout / "skills" if repo == "database-skills" else checkout
    skills = {}
    for path in sorted(root.iterdir()):
        if not path.is_dir() or path.name.startswith("."):
            continue
        if repo == "skills" and not path.name.startswith("planetscale-"):
            continue
        if any(child != path / "SKILL.md" for child in path.rglob("SKILL.md")):
            raise ValueError(f"Nested skill in {path}")
        skills[path.name] = read_skill(path)
        validate_links_in(path, root)
    if not skills:
        raise ValueError(f"No skills in {root}")
    if repo == "database-skills" and not {"mysql", "neki", "postgres", "vitess"} <= skills.keys():
        raise ValueError("Missing database skill")
    return Source(repo, root, skills, git(checkout, "rev-parse", "HEAD"))


def validate_links_in(directory, root):
    markdown = re.compile(r"\]\((?![a-zA-Z][\w+.-]*:|//|#)([^)\s]+)")
    relative = re.compile(r"(?:\.\./)+[a-z0-9-]+(?:/[a-zA-Z0-9._-]+)+")
    for file in directory.rglob("*.md"):
        text = file.read_text()
        for link in set(markdown.findall(text) + relative.findall(text)):
            target = (file.parent / re.split(r"[?#]", link)[0]).resolve()
            if not target.is_relative_to(root.resolve()) or not target.is_file():
                raise ValueError(f"Broken skill reference in {file}: {link}")


def render_index(plugin, namespace, children):
    template = plugin / "skill-index" / namespace / "SKILL.md"
    text = template.read_text()
    begin, end = "<!-- BEGIN GENERATED INDEX -->", "<!-- END GENERATED INDEX -->"
    start = text.index(begin) + len(begin)
    finish = text.index(end, start)
    rows = ["| Skill | Path | Description |", "| --- | --- | --- |"]
    for name, description in sorted(children.items()):
        summary = re.split(r"(?<=[.!?])\s", description, maxsplit=1)[0].replace("|", "\\|")
        rows.append(f"| `{name}` | [`{name}/SKILL.md`](../{name}/SKILL.md) | {summary} |")
    dest = plugin / "skills" / namespace
    dest.mkdir()
    (dest / "SKILL.md").write_text(text[:start] + "\n" + "\n".join(rows) + "\n" + text[finish:])
    read_skill(dest)


ANTIGRAVITY_REFERENCES = {
    "best-practices-matrix": {
        "vitess": ["Vitess-specific recommendations"],
        "neki": ["Neki-specific recommendations"],
        "postgres": ["Postgres-specific recommendations"],
    },
    "mcp-agent-operating-model": {
        "scheduled-loops": [
            "Tier 1 — propose through the review workflow (no authorization needed)",
            "Tier 2 — execute the review-gate action (standing authorization required)",
        ],
    },
    "postgres-safety-review": {
        "insights": ["Query Insights and pginsights"],
        "connections": ["Connections, pooling, and network safety", "Dedicated read replicas"],
        "configuration": ["Cluster parameters", "Extensions"],
    },
    "pscale-cli-automation": {
        "postgres": ["Postgres branch operations", "Neki configuration-profile commands"],
        "vitess": ["Vitess operational CLI surfaces"],
    },
    "readonly-inventory": {
        "interfaces": ["Verified interface notes (recheck against the docs when a command fails):"],
        "engine-checks": [
            "Postgres Traffic Control", "Postgres safety", "Parameters and infrastructure as code",
            "Neki topology and sizing", "Neki query planning", "Neki safety", "Vitess safety",
        ],
    },
    "vitess-safety-review": {
        "observability": [
            "Query Insights", "Prometheus reparent and VTOrc metrics", "Anomalies", "Schema recommendations",
        ],
        "replicas": [
            "Read-only regions and cluster shape", "Read-only (`rdonly`) replicas",
            "VTGate capacity and configuration",
        ],
    },
}


def antigravity_headings(body):
    heading = re.compile(r"^(#{1,3} |(?=Verified interface notes \())(.+)$", re.M)
    fence = ""
    for line in re.finditer(r"^.+$", body, re.M):
        marker = re.fullmatch(r" {0,3}(`{3,}|~{3,})(.*)", line[0])
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
        elif match := heading.match(body, line.start()):
            yield match
    if fence:
        raise ValueError("Unclosed code fence in Antigravity skill")


def antigravity_guide(path):
    text = path.read_text()
    header, body = text.split("\n---\n", 1)
    if len(body.encode()) <= 24000 and len(text.splitlines()) <= 800:
        return
    groups = ANTIGRAVITY_REFERENCES.get(path.parent.name)
    if not groups:
        raise ValueError(f"Review oversized Antigravity skill: {path}")

    for name, titles in groups.items():
        headings = list(antigravity_headings(body))
        matches = [i for i, h in enumerate(headings) if h[2] in titles]
        if [headings[i][2] for i in matches] != titles:
            raise ValueError(f"Review changed Antigravity sections in {path}: {name}")
        first = headings[matches[0]]
        level = len(first[1]) or 3
        peers = [h for h in headings[matches[0]:] if len(h[1]) <= level]
        if [h[2] for h in peers[:len(titles)]] != titles:
            raise ValueError(f"Noncontiguous Antigravity sections in {path}: {name}")
        end = peers[len(titles)].start() if len(peers) > len(titles) else len(body)
        section = body[first.start():end]
        if len(section.encode()) > 46080 or len(section.splitlines()) > 800:
            raise ValueError(f"Antigravity reference exceeds one read in {path}: {name}")
        reference = path.with_name(f"{name}.md")
        with reference.open("x") as f:
            f.write(section.rstrip("\n") + "\n")
        label = ", ".join(titles) if first[1] else "Verified interface notes"
        link = f"Read [{label}]({reference.name}).\n\n"
        body = body[:first.start()] + link + body[end:]

    files = ", ".join(f"`{name}.md`" for name in groups)
    instruction = (
        f"Before applying this skill, read {files} in this directory. "
        "If any file is missing or unreadable, stop and report it. "
        "Apply only the instructions relevant to the current task."
    )
    purposes = [h.end() for h in antigravity_headings(body) if h[0] == "## Purpose"]
    if len(purposes) != 1:
        raise ValueError(f"Expected one Purpose section in {path}")
    start = purposes[0]
    body = body[:start] + "\n\n" + instruction + body[start:]
    text = header + "\n---\n" + body
    if len(body.encode()) > 24000 or len(text.splitlines()) > 800:
        raise ValueError(f"Review Antigravity skill layout and size: {path}")
    path.write_text(text)


def flat_layout(plugin, sources, antigravity):
    root = plugin / "skills"
    provenance = []
    names = {}
    for source in sources:
        database = source.repo == "database-skills"
        namespace = "database" if database else "planetscale"
        children = {}
        for name, description in source.skills.items():
            alias = "database-" + name if database else name.removeprefix("planetscale-")
            if name in names or alias in ("database", "planetscale") or (root / alias).exists():
                raise ValueError(f"Duplicate or reserved skill: {name}")
            names[name] = alias
            children[alias] = description
            shutil.copytree(source.path / name, root / alias)
        render_index(plugin, namespace, children)
        provenance.append(
            dict(
                repo=source.repo,
                url=source.url,
                sha=source.sha,
                namespace=namespace,
                skills=list(children),
            )
        )
    write_json(plugin / "skill-sources.json", {"sources": provenance})

    operating = [re.escape(name) for name in sources[0].skills]
    bare = re.compile(r"(?<![\w-])(?:" + "|".join(operating) + r")(?![\w-])")
    upstream = re.compile(
        r"https://raw\.githubusercontent\.com/planetscale/"
        r"(?:database-skills/main/skills|skills/main)/([\w-]+)/([\w./-]+)"
    )
    for name, alias in names.items():
        path = root / alias / "SKILL.md"
        path.write_text(
            re.sub(r"^name:.*$", f"name: {alias}", path.read_text(), count=1, flags=re.M)
        )
        read_skill(root / alias)
        for file in (root / alias).rglob("*.md"):

            def local_path(m):
                if m[1] not in names:
                    return m[0]
                return os.path.relpath(root / names[m[1]] / m[2], file.parent)

            text = upstream.sub(local_path, file.read_text())
            text = re.sub(r"(?:\.\./)+([\w-]+)/([\w./-]+)", local_path, text)
            if name.startswith("planetscale-"):
                text = bare.sub(lambda m: names[m[0]], text)
            file.write_text(text)
        if antigravity:
            antigravity_guide(path)
    validate_links_in(root, root)


def pin_submodule(plugin, source, directory=None):
    path = directory or source.repo
    if git(plugin, "config", "-f", ".gitmodules", "--get", f"submodule.{path}.url") != (
        f"{source.url}.git"
    ):
        raise ValueError(f"Unexpected submodule source for {path}")
    if not git(plugin, "ls-files", "--stage", path).startswith("160000 "):
        raise ValueError(f"Missing submodule: {path}")
    git(plugin, "update-index", "--cacheinfo", f"160000,{source.sha},{path}")


def copy_layout(plugin, repo, sources):
    claude = repo == "claude-plugin"
    versions = {}
    for source in sources:
        key = "planetscale-skills" if source.repo == "skills" else source.repo
        versions[key] = dict(repository=source.url, ref="main", sha=source.sha)
        if claude:
            parent = plugin / key
            if parent.exists():
                shutil.rmtree(parent)
            dest = parent / "skills" if key == "database-skills" else parent
            dest.mkdir(parents=True)
            for filename in ("LICENSE", "README.md"):
                shutil.copy2(source.root / filename, parent)
            if key == "planetscale-skills":
                shutil.copy2(source.root / "APPROVAL_POLICY.md", parent)
                (parent / "script").mkdir()
                shutil.copy2(source.root / "script/setup", parent / "script")
        else:
            dest = plugin / "skills"
        for child in source.skills:
            shutil.copytree(source.path / child, dest / child)
    if claude:
        write_json(plugin / ".skills-versions.json", dict(sorted(versions.items())))


MANIFESTS = {
    "claude-plugin": [".claude-plugin/plugin.json"],
    "cursor-plugin": [".cursor-plugin/plugin.json"],
    "codex-plugin": [".codex-plugin/plugin.json"],
    "antigravity-plugin": ["plugin.json"],
    "vscode-agent-plugin": ["plugin.json", ".github/plugin/plugin.json"],
}


def previous_pins(repo, plugin):
    if repo in ("cursor-plugin", "vscode-agent-plugin"):
        directory = "skills" if repo == "cursor-plugin" else "planetscale-skills"
        return {
            "skills": git(plugin, "rev-parse", f"HEAD:{directory}"),
            "database-skills": git(plugin, "rev-parse", "HEAD:database-skills"),
        }
    if repo == "claude-plugin":
        pins = json.loads((plugin / ".skills-versions.json").read_text())
        return {
            "skills": pins["planetscale-skills"]["sha"],
            "database-skills": pins["database-skills"]["sha"],
        }
    sources = json.loads((plugin / "skill-sources.json").read_text())["sources"]
    return {source["repo"]: source["sha"] for source in sources}


def shipped_revision(repo, source, previous):
    if not re.fullmatch(r"[0-9a-f]{40}", previous):
        raise ValueError(f"Invalid {source.repo} revision: {previous}")
    if previous == source.sha:
        return source
    git(source.root, "merge-base", "--is-ancestor", previous, source.sha)
    operating = source.repo == "skills"
    paths = [":(glob)planetscale-*/**" if operating else "skills"]
    if repo != "vscode-agent-plugin":
        paths.append("LICENSE")
    if repo == "claude-plugin":
        paths.append("README.md")
        if operating:
            paths.extend(["APPROVAL_POLICY.md", "script/setup"])
    if repo == "cursor-plugin" and operating:
        paths = [".", ":!.github", ":!script/plugin_sync.py"]
    if git(source.root, "diff", "--name-only", previous, source.sha, "--", *paths):
        return source
    return source._replace(sha=previous)


def prepare_release(repo, plugin, sources, previous):
    fields = {plugin / path: "version" for path in MANIFESTS[repo]}
    if repo != "claude-plugin":
        fields[plugin / ".release-please-manifest.json"] = "."
    files = {path: json.loads(path.read_text()) for path in fields}
    versions = {files[path][key] for path, key in fields.items()}
    if len(versions) != 1:
        raise ValueError(f"Inconsistent versions for {repo}: {versions}")
    current = versions.pop()
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", current):
        raise ValueError(f"Expected a stable version, got {current}")
    prefix, patch = current.rsplit(".", 1)
    version = f"{prefix}.{int(patch) + 1}"
    url = f"https://github.com/planetscale/{repo}"
    link = f"{url}/compare/v{current}...v{version}" if repo != "claude-plugin" else url
    notes = f"## [{version}]({link})\n\n### Skills and MCP configuration\n\n"
    changes = []
    for source in sources:
        old = previous[source.repo]
        if old != source.sha:
            compare = f"{source.url}/compare/{old}...{source.sha}"
            changes.append(f"* [{source.repo} `{old[:7]}` → `{source.sha[:7]}`]({compare})")
    notes += "\n".join(changes) or "* Refresh the generated plugin files at the existing source revisions."
    changelog = plugin / "CHANGELOG.md"
    header, history = changelog.read_text().split("\n", 1)
    if header != "# Changelog":
        raise ValueError("Unexpected changelog header")
    for path, key in fields.items():
        files[path][key] = version
        write_json(path, files[path])
    changelog.write_text(f"{header}\n\n{notes}\n\n{history.lstrip()}")
    return version, notes


def build(repo, plugin, sources):
    require_regular_tree(plugin)
    previous = previous_pins(repo, plugin)
    sources = [shipped_revision(repo, source, previous[source.repo]) for source in sources]
    operating, database = sources
    if repo in ("cursor-plugin", "vscode-agent-plugin"):
        name = "skills" if repo == "cursor-plugin" else "planetscale-skills"
        pin_submodule(plugin, operating, name)
        pin_submodule(plugin, database)
    if repo == "claude-plugin":
        copy_layout(plugin, repo, sources)
    elif repo != "cursor-plugin":
        root = plugin / "skills"
        if root.exists():
            shutil.rmtree(root)
        root.mkdir()
        if repo == "vscode-agent-plugin":
            copy_layout(plugin, repo, sources)
        else:
            for source in sources:
                parent = plugin / "third_party" / source.repo
                parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(source.root / "LICENSE", parent)
            flat_layout(plugin, sources, repo == "antigravity-plugin")
        for directory in root.iterdir():
            read_skill(directory)
        validate_links_in(root, root)

    filename, server = PROVIDERS[repo]
    config = json.loads((plugin / filename).read_text())
    if list(config["mcpServers"]) != [server]:
        raise ValueError(f"Unexpected MCP server in {filename}")
    if repo == "claude-plugin":
        config["mcpServers"][server]["type"] = "http"
    config["mcpServers"][server]["url"] = ENDPOINT
    write_json(plugin / filename, config)
    git(plugin, "add", "-A")
    if not git(plugin, "diff", "--cached", "--name-only"):
        return None
    release = prepare_release(repo, plugin, sources, previous)
    git(plugin, "add", "-A")
    return release


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", choices=PROVIDERS)
    parser.add_argument("plugin", type=Path)
    parser.add_argument("database", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plugin = args.plugin.resolve()
    if not (plugin / ".git").exists() or git(plugin, "status", "--porcelain", "--ignored"):
        raise ValueError(f"Expected a clean plugin checkout: {plugin}")
    remote = git(plugin, "remote", "get-url", "origin").removesuffix(".git")
    if remote.rsplit("/", 1)[-1] != args.repo:
        raise ValueError(f"Expected a checkout of {args.repo}")
    if any(
        (plugin / name / ".git").exists() for name in ("skills", "database-skills", "planetscale-skills")
    ):
        raise ValueError("Check out the plugin without initializing its submodules")
    sources = [discover("skills", OPERATIONS), discover("database-skills", args.database.resolve())]
    release = build(args.repo, plugin, sources)
    print(f"{args.repo}: {sum(len(s.skills) for s in sources)} skills")
    args.output.mkdir()
    (args.output / "base").write_text(git(plugin, "rev-parse", "HEAD") + "\n")
    if release is None:
        print("Up to date")
        return
    version, notes = release
    (args.output / "tree").write_text(git(plugin, "write-tree") + "\n")
    (args.output / "version").write_text(version + "\n")
    (args.output / "body.md").write_text(
        f"Weekly skills update for {args.repo}. Merging publishes this version.\n\n"
        f"---\n\n{notes}\n\n---\n\nGenerated by PlanetScale plugin sync.\n"
    )
    with (args.output / "sync.patch").open("wb") as patch:
        subprocess.run(["git", "-C", plugin, "diff", "--cached", "--binary", "--no-renames"],
                       stdout=patch, check=True)
    print(git(plugin, "diff", "--cached", "--stat"))


if __name__ == "__main__":
    main()
