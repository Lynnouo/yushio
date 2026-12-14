#!/usr/bin/env python3
"""Build small standalone host rules, Cursor rules and the reviewed skill inventory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
NAMES = (
    "hana", "hana-growth", "hana-product-decision", "hana-production",
    "hana-parallel", "hana-auditor", "hana-loop", "hana-art-director",
    "hana-reference-design", "hana-art-production", "hana-vi", "hana-html-codex",
)
PORTABLE = (
    "AGENTS.md", "platforms/codex/AGENTS.md", "platforms/gemini-cli/GEMINI.md",
    "platforms/aider/CONVENTIONS.md", "platforms/claude-web/project-knowledge.md",
    "platforms/chatgpt/system-prompt.md",
)
CURSOR = "platforms/cursor/.cursor/rules"
LOCK = "scripts/skills.lock.json"


def parse(name):
    text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
    match = re.fullmatch(r"---\nname: ([a-z0-9-]+)\ndescription: ([^\n]+)\n---\n([\s\S]+)", text)
    if not match or match[1] != name:
        raise ValueError(f"Unexpected skill header in {name}")
    # Standalone copies must work even when the rest of this repository is absent.
    body = re.sub(r"\[([^\]]+)\]\([^)\n]+\)", r"\1", match[3].strip())
    return match[2].strip(), body


def inventory():
    files = {}
    found = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}
    if found != set(NAMES):
        raise ValueError("Unexpected skill directories")
    for path in sorted((ROOT / "skills").rglob("*")):
        if path.is_symlink():
            raise ValueError("Linked skill content is not distributable")
        if path.is_dir() or path.name == ".DS_Store" or (path.parent.name == "__pycache__" and path.suffix == ".pyc"):
            continue
        if (path.suffix not in {".md", ".yaml", ".py", ".mjs", ".sh", ".html"}
                and path.name != "example.json"):
            raise ValueError("Review unexpected skill content before packaging")
        rel = path.relative_to(ROOT / "skills").as_posix()
        files[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def outputs():
    preamble = (ROOT / "scripts/agents-preamble.md").read_text(encoding="utf-8").strip()
    result = {}
    parts = [preamble]
    for i, name in enumerate(NAMES):
        description, body = parse(name)
        always = i < 2
        header = ("---\ndescription: " + json.dumps(description, ensure_ascii=False)
                  + "\nalwaysApply: " + str(always).lower() + "\n---\n\n")
        result[f"{CURSOR}/{name}.mdc"] = header + body + "\n"
        if always:
            parts.append(body)
            continue
        if i == 2:
            parts.append("# 按任务选用 · Task guide")
        title, first, *_ = body.split("\n\n")
        parts.append(f"### {title.lstrip('# ')} · `{name}`\n\n{first}")
    compact = "\n\n".join(parts) + "\n"
    if len(compact.encode()) > 20000 or len(compact) > 7500:
        raise ValueError("Standalone entry exceeds its context budget")
    result.update({path: compact for path in PORTABLE})
    result[LOCK] = json.dumps(inventory(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = outputs()
    stale = [p for p in (ROOT / CURSOR).glob("*.mdc")
             if p.relative_to(ROOT).as_posix() not in expected]
    if stale:
        sys.exit("Unexpected Cursor rule. Inspect it before building.")
    diffs = []
    for rel, content in expected.items():
        path = ROOT / rel
        if path.is_symlink():
            sys.exit("Refusing a linked output")
        data = content.encode()
        if path.is_file() and path.read_bytes() == data:
            continue
        diffs.append(rel)
        if not args.check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if args.check and diffs:
        sys.exit("Out of date: " + ", ".join(diffs))
    print(f"Verified {len(expected)} outputs. {len(diffs)} changed.")


if __name__ == "__main__":
    main()
