#!/usr/bin/env python3
"""Verify a public checkout or extracted source archive using the standard library."""
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import posixpath
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".md", ".mdc", ".py", ".js", ".mjs", ".sh", ".json", ".yml", ".yaml",
        ".css", ".svg", ".html", ".gitignore"}
PRIVATE = {
    "home path": re.compile(r"(?:/(?:Users|home|Volumes)/[^\s/]+|[A-Za-z]:[\\/]Users[\\/])"),
    "email": re.compile(r"(?i)\b[a-z0-9._+-]+@[a-z0-9.-]+\.[a-z]{2,}\b"),
    "private URL": re.compile(r"(?:\b(?:[a-z0-9-]+-thread|file)://|https?://[^\s/]+/[^\s]*(?:webhook|access_token|secret=))", re.I),
    "key-like text": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:gh[pousr]_|github_pat_|sk-)[\w-]{20,}"),
    "private host": re.compile(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b"),
}
FORBIDDEN = {"settings.local.json", "growth.json", "user-profile.md", ".hana", ".env", ".git"}
PROBLEM = []


def check(condition, label):
    if not condition:
        PROBLEM.append(label)


def files():
    if (ROOT / ".git").exists():
        # A checkout may also contain ignored private settings. Never open those.
        result = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard", "-z"])
        return {p for p in result.decode().split("\0") if p and (ROOT / p).exists()}
    return {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*")
            if (p.is_file() or p.is_symlink()) and "__pycache__" not in p.parts}


def scan_file(name, source):
    path = ROOT / name
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
        PROBLEM.append("Review linked, non-file or oversize content")
        return
    if (set(Path(name).parts) & FORBIDDEN or re.fullmatch(r"growth-[a-z-]+\.json", path.name)
            or (path.suffix not in TEXT and name not in (".gitignore", "LICENSE"))):
        PROBLEM.append("Review unexpected file type or private file")
        return
    data = path.read_text(encoding="utf-8")
    source[name] = data
    for label, pattern in PRIVATE.items():
        for i, line in enumerate([name] + data.splitlines()):
            if pattern.search(line):
                PROBLEM.append(f"Review {label} in {name}, line {i}")
                break
    if name.endswith(".json"):
        json.loads(data)


def links(source):
    checked = 0
    for name, data in source.items():
        if not name.endswith((".md", ".mdc", ".html")):
            continue
        if name.endswith(".html"):
            targets = re.findall(r'\b(?:href|src)="([^"]+)"', data)
        else:
            text = re.sub(r'```.*?```', '', data, flags=re.S)
            targets = re.findall(r'\[[^\]]*\]\(([^)\s]+)\)', text)
            targets.extend(re.findall(r'<img[^>]+src="([^"]+)"', text))
        for target in targets:
            url = urlsplit(target)
            if url.scheme in ("http", "https") or target.startswith("#"):
                continue
            rel = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(url.path)))
            check(rel in source or any(p.startswith(rel + "/") for p in source),
                  f"Missing local link in {name}: {rel}")
            checked += 1
    return checked


def check_package(source):
    plugin = json.loads(source[".claude-plugin/plugin.json"])
    market = json.loads(source[".claude-plugin/marketplace.json"])
    entry, = market["plugins"]
    version = plugin["version"]
    check(version == market["metadata"]["version"] == entry["version"], "Versions differ")
    check(plugin["name"] == market["name"] == entry["name"] == "hana", "Identity drift")
    check(entry["source"] == "./", "Unexpected marketplace source")
    check("email" not in plugin["author"] and "email" not in market["owner"], "Use project attribution")
    names = {p.split("/")[1] for p in source if re.fullmatch(r"skills/[^/]+/SKILL\.md", p)}
    check(len(names) == 12 and {"hana-growth", "hana"} <= names, "Skill inventory mismatch")
    for name in names:
        body = source["skills/" + name + "/SKILL.md"]
        desc = source["skills/" + name + "/agents/openai.yaml"]
        check(body.startswith("---\nname: " + name + "\ndescription: "), f"Bad name: {name}")
        check('$' + name + '，' in desc and 'display_name: "Hana · ' in desc,
              f"Stale UI metadata: {name}")
        check("allow_implicit_invocation: false" not in desc, f"Hidden skill: {name}")
        for readme in ("README.md", "README.zh-CN.md"):
            check(f"skills/{name}/SKILL.md" in source[readme], f"Missing {name} in {readme}")
        rule = source[f"platforms/cursor/.cursor/rules/{name}.mdc"]
        expected = "true" if name in ("hana", "hana-growth") else "false"
        check(f"alwaysApply: {expected}" in rule, f"Cursor activation differs for {name}")
    public = json.loads(source["scripts/skills.lock.json"])
    actual = {p[7:]: sha256((ROOT / p).read_bytes()).hexdigest()
              for p in source if p.startswith("skills/")}
    check(actual == public, "File inventory differs from shipped skills")
    for host in ("AGENTS.md", "platforms/gemini-cli/GEMINI.md", "platforms/codex/AGENTS.md",
                 "platforms/claude-web/project-knowledge.md", "platforms/aider/CONVENTIONS.md",
                 "platforms/chatgpt/system-prompt.md"):
        check(source[host] == source["AGENTS.md"] and len(source[host].encode()) <= 20000
              and "hana-growth" in source[host], f"Wrong standalone guide: {host}")
    html = source["HanaWeb/index.html"]
    items = re.findall(r"<code>(hana[a-z-]*)</code>", html)
    check(sorted(items) == sorted(names) and version in html and version in source["CHANGELOG.md"],
          "Site catalogue or release version differs")
    check(not re.search(r'<(?:script|link|img)\b[^>]+(?:src|href)="https?://', html),
          "Site depends on a remote resource")


def main():
    subprocess.run([sys.executable, "-I", "-B", ROOT / "scripts/build_derived.py", "--check"],
                   cwd=ROOT, check=True)
    source = {}
    for name in sorted(files()):
        scan_file(name, source)
    count = links(source)
    check_package(source)
    if PROBLEM:
        sys.exit("\n".join(PROBLEM))
    print(f"Release OK. {len(source)} files, {count} local links. Review examples and identity manually too.")


if __name__ == "__main__":
    main()
