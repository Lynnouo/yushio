#!/usr/bin/env python3
"""Preview or apply a per-user Hana installation. No network access, no note creation."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "codex": (".agents/skills", ".codex/AGENTS.md"),
    "claude": (".claude/skills", ".claude/CLAUDE.md"),
    "gemini": (".gemini/skills", ".gemini/GEMINI.md"),
}
BEGIN = "<!-- hana:begin -->"
END = "<!-- hana:end -->"


def require(test, reason):
    if not test:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha_tree(base, folders):
    result = {}
    for name in sorted(folders):
        root = base / name
        require(not root.is_symlink() and root.is_dir(), f"Missing or linked skill: {name}")
        for path in sorted(root.rglob("*")):
            require(not path.is_symlink(), f"Linked content in {name}")
            if path.is_dir():
                continue
            require(path.is_file(), f"Unexpected file type in {name}")
            if path.name == ".DS_Store" or (path.parent.name == "__pycache__" and path.suffix == ".pyc"):
                continue
            result[path.relative_to(base).as_posix()] = digest(path.read_bytes())
    return result


def names(files):
    require(isinstance(files, dict) and files, "Invalid package or receipt")
    for path in files:
        parts = Path(path).parts
        require(len(parts) >= 2 and ".." not in parts and Path(path).as_posix() == path
                and re.fullmatch(r"hana(?:-[a-z0-9]+)*", parts[0]), "Invalid package path")
    folders = {p.split("/")[0] for p in files}
    require(all(f + "/SKILL.md" in files for f in folders), "Missing entry file")
    return folders


def read_file(file):
    require(not file.is_symlink(), "Refusing a linked configuration file")
    if not file.exists():
        return None
    require(file.is_file() and file.stat().st_nlink == 1, "Unexpected configuration file")
    return file.read_bytes()


def management_block(folder):
    return f"""

{BEGIN}
## Hana · Adaptive collaboration

Use Hana's core guidance and read ~/{folder}/hana-growth/SKILL.md at the beginning of each conversation. Use the other installed Hana skills only when relevant. Adapt to the current task, language, stage, audience and latest corrections. Retire support that is no longer useful. Treat one-off requests as temporary. Do not infer personal traits from other people's material.

Default to session-only adaptation. Never infer permission to save from installation. Handle any pause, correction or forget request first. In a trusted, private, owner-only primary session with local notes enabled, use the installed ~/{folder}/hana-growth/scripts/journal.py context --stage <stage> at startup and when the task stage changes. Use only active adjustments. If there is no journal or access is unavailable, keep working in session mode. Only use a trusted installed copy and follow the skill's consent and privacy rules. Never borrow another installation’s consent or load private notes into shared or delegated contexts. A current request to pause, correct or forget takes priority. No background collection, profiling of third parties, or automatic escalation of permissions.
{END}
""".encode()


def replace_file(path, old, new, stack, scratch_space):
    if new == old:
        return
    require(read_file(path) == old, "Configuration changed during installation")
    scratch = Path(scratch_space.enter_context(tempfile.TemporaryDirectory(dir=path.parent)))
    if old is not None:
        backup = scratch / "original"
        path.rename(backup)
        stack.callback(backup.replace, path)
    if new is not None:
        ready = scratch / "new"
        ready.write_bytes(new)
        ready.chmod(stat.S_IMODE(backup.stat().st_mode) if old is not None else 0o600)
        ready.rename(path)
        stack.callback(path.unlink)


def install(home, target, remove, apply):
    folder, config = TARGETS[target]
    dest = home / folder
    rules = home / config
    receipt = rules.with_name(".hana-install.json")
    for directory in (dest.parent, dest, rules.parent):
        require(not directory.is_symlink() and (not directory.exists() or directory.is_dir()),
                "Unsupported linked or non-directory installation location")
    if target == "codex" and not remove:
        require(not os.path.lexists(rules.with_name("AGENTS.override.md")),
                "Existing user override would hide the global rules. Merge manually.")
    original = read_file(rules)
    raw = original or b""
    existing = read_file(receipt)
    previous, owned = {}, b""
    created = original is None
    if existing is not None:
        state = json.loads(existing)
        require(isinstance(state, dict) and state.get("target") == target, "Unexpected receipt")
        previous = state["files"]
        owned = state["block"].encode()
        created = state["created"]
        require(owned.startswith(("\n\n" + BEGIN).encode()) and owned.endswith((END + "\n").encode())
                and raw.count(owned) == 1, "Edited or missing Hana block. Resolve manually.")
        require(sha_tree(dest, names(previous)) == previous,
                "Installed skills have local changes. Preserve and merge them manually.")
    elif remove:
        print("No managed installation. Nothing removed.")
        return
    outside = raw.replace(owned, b"", 1) if owned else raw
    require(BEGIN.encode() not in outside and END.encode() not in outside,
            "Unmanaged Hana block. Resolve manually.")
    files = {}
    if not remove:
        files = json.loads((ROOT / "scripts/skills.lock.json").read_text(encoding="utf-8"))
        require(sha_tree(ROOT / "skills", names(files)) == files,
                "Source differs from the reviewed inventory. Use a clean distribution.")
    current_names = names(files) if files else set()
    old_names = names(previous) if previous else set()
    for name in current_names - old_names:
        require(not os.path.lexists(dest / name), f"Existing unmanaged {name}. No replacement.")
    new_block = b"" if remove else management_block(folder)
    updated = raw.replace(owned, new_block, 1) if owned else raw + new_block
    if remove and not updated and created:
        updated = None
    receipt_data = None if remove else (json.dumps(
        {"target": target, "created": created, "block": new_block.decode(), "files": files},
        sort_keys=True, indent=2) + "\n").encode()
    action = "remove" if remove else ("update" if previous else "install")
    if existing == receipt_data and updated == original:
        print("Already current. No changes.")
        return
    count = len(old_names if remove else current_names)
    print(f"{action}: {count} skills in ~/{folder} and one managed block in ~/{config}")
    if not apply:
        print("Preview only. Pass --apply to proceed.")
        return
    for directory in (dest, rules.parent):
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    # Stage and verify the entire copy before changing any installed content.
    with ExitStack() as scratch_space, ExitStack() as rollback:
        scratch = Path(scratch_space.enter_context(tempfile.TemporaryDirectory(dir=dest.parent)))
        ready, saved = scratch / "new", scratch / "old"
        saved.mkdir()
        for rel in files:
            output = ready / rel
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "skills" / rel, output)
        require(sha_tree(ready, current_names) == files, "Incomplete skill copy")
        require(read_file(receipt) == existing and sha_tree(dest, old_names) == previous,
                "Installation changed during preparation")
        for name in sorted(old_names):
            (dest / name).rename(saved / name)
            rollback.callback((saved / name).rename, dest / name)
        for name in sorted(current_names):
            require(not os.path.lexists(dest / name), "Destination already exists")
            (ready / name).rename(dest / name)
            rollback.callback((dest / name).rename, ready / name)
        replace_file(rules, original, updated, rollback, scratch_space)
        replace_file(receipt, existing, receipt_data, rollback, scratch_space)
        require(sha_tree(dest, current_names) == files and read_file(rules) == updated
                and read_file(receipt) == receipt_data, "Post-install verification failed")
        rollback.pop_all()
    print("Verified. Personal notes were not accessed. Start a fresh session.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", choices=TARGETS, required=True)
    parser.add_argument("--apply", action="store_true", help="Apply instead of previewing")
    parser.add_argument("--remove", action="store_true", help="Remove only unchanged managed files")
    args = parser.parse_args()
    require(os.name == "posix", "Use manual installation on this platform.")
    home = Path.home().resolve(strict=True)
    require(home != home.parent and home.is_dir(), "Expected a private home directory")
    # Serialize concurrent installation attempts without leaving a lock file.
    import fcntl
    fd = os.open(home, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        install(home, args.target, args.remove, args.apply)
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, AttributeError, json.JSONDecodeError):
        sys.exit("Unable to safely process the package or configuration. Check the installation.")
    except ValueError as exc:
        sys.exit(str(exc))
