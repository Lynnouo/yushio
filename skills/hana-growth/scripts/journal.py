#!/usr/bin/env python3
"""Small, opt-in collaboration notes. No project discovery, networking or telemetry."""
import argparse
import contextlib
import datetime as dt
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import unicodedata

STAGES = ("all", "explore", "decide", "build", "deliver", "review")
BASES = ("stated", "candidate", "tested")
FIELDS = ("signal", "action", "check", "exception", "change", "result")
KEY = re.compile(r"[a-z][a-z0-9-]{0,39}")
PRIVATE = re.compile(
    r"https?://|www\.|@|(?:[A-Za-z]:[\\/]|/[\w.-]+/|~/|\\\\)|"
    r"\b(?:token|password|secret|api[_ -]?key)\b\s*[:=]|"
    r"(?:\d[ .-]?){8,}|(?:[a-f0-9]{32,})", re.I
)
LIMIT = 40
MAX_BYTES = 131072


class NoteError(ValueError):
    """A fixed diagnostic without private input."""


def require(value, message="Invalid or unsafe note. No changes made."):
    if not value:
        raise NoteError(message)


def clean(text):
    require(isinstance(text, str) and 0 < len(text) <= 140 and text == text.strip())
    value = unicodedata.normalize("NFKC", text)
    require(not PRIVATE.search(value) and all(c.isprintable() for c in value))
    return text


def validate(note):
    require(isinstance(note, dict))
    require(set(note) <= {"topic", "stage", "basis", *FIELDS})
    require(isinstance(note.get("topic"), str) and KEY.fullmatch(clean(note["topic"])))
    require(note.get("stage") in STAGES and note.get("basis") in BASES)
    for key in ("signal", "action", "check"):
        clean(note.get(key))
    for key in set(note).intersection(FIELDS):
        clean(note[key])
    if note["basis"] == "tested":
        require(note.get("result") and note.get("exception"),
                "A tested adjustment needs an observed result and a boundary.")
    return note["stage"] + "/" + note["topic"]


def parse_state(data):
    obj = json.loads(data)
    require(isinstance(obj, dict) and set(obj) == {"version", "mode", "entries"})
    require(obj["version"] == 1 and obj["mode"] in
            ("selected", "ongoing", "paused", "paused-selected", "paused-ongoing"))
    entries = obj["entries"]
    require(isinstance(entries, dict) and len(entries) <= LIMIT)
    for name, record in entries.items():
        require(isinstance(record, dict))
        require(set(record) == {"note", "rev", "updated", "review"})
        require(name == validate(record["note"]))
        require(re.fullmatch(r"[0-9a-f]{16}", record["rev"]))
        require(dt.date.fromisoformat(record["updated"]) <= dt.date.fromisoformat(record["review"]))
    return obj


def private_file(info, directory=False):
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(kind(info.st_mode) and info.st_uid == os.getuid()
            and info.st_mode & 0o077 == 0 and (directory or info.st_nlink == 1),
            "Expected a private, user-owned directory or file. Storage not used.")


def journal_name():
    # Avoid accidental sharing between managed installations on one device.
    # This is an organizational boundary, not access control between processes.
    installed = Path(__file__).absolute().parents[2]
    base = Path.home().absolute()
    return {base / ".agents/skills": "growth.json",
            base / ".claude/skills": "growth-claude.json",
            base / ".gemini/skills": "growth-gemini.json"}.get(installed, "growth-manual.json")


def read_private(path):
    private_file(path.lstat())
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as f:
        private_file(os.fstat(f.fileno()))
        data = f.read(MAX_BYTES + 1)
        require(len(data) <= MAX_BYTES)
        return data


def clear_pending(file):
    # Only this journal's dedicated staging file, never glob through a home.
    pending = file.with_name("." + file.name + ".hana-pending")
    if os.path.lexists(pending):
        try:
            parse_state(read_private(pending))
        except (ValueError, TypeError, KeyError, OSError):
            raise NoteError("Unrecognized pending file. Inspect it privately before continuing.") from None
        pending.unlink()
    return pending


@contextlib.contextmanager
def storage(create):
    require(os.name == "posix", "Local storage requires a private POSIX home. Use session mode.")
    import fcntl
    home = Path.home().resolve(strict=True)
    require(home != home.parent)
    root = home / ".hana"
    # Never create storage below a working tree, including a linked worktree.
    for folder in (root, *root.parents):
        require(not os.path.lexists(folder / ".git"), "Storage inside a repository is disabled.")
    if not os.path.lexists(root):
        if not create:
            yield None, None
            return
        root.mkdir(mode=0o700)
    private_file(root.lstat(), True)
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        private_file(os.fstat(directory), True)
        fcntl.flock(directory, fcntl.LOCK_EX)
        file = root / journal_name()
        state = parse_state(read_private(file)) if os.path.lexists(file) else None
        yield file, state
    finally:
        os.close(directory)


def write(file, state):
    data = (json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    require(len(data) <= MAX_BYTES, "Notes full. Review or forget old entries first.")
    parse_state(data)
    tmp = clear_pending(file)
    fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, file)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def current(entries, stage, today):
    # Stated preferences outrank trials. Within one basis the specific stage wins.
    selected, direct = {}, set()
    for scope in dict.fromkeys(("all", stage)):
        for record in entries.values():
            note = record["note"]
            if note["stage"] != scope or note["basis"] == "candidate":
                continue
            if not (record["updated"] <= today < record["review"]):
                continue
            if note["basis"] == "stated":
                direct.add(note["topic"])
            elif note["topic"] in direct:
                continue
            selected[note["topic"]] = {k: note[k] for k in ("topic", "stage", "action", "exception") if k in note}
    return list(selected.values())


def run(args, file, state, today):
    cmd = args.command
    mode = state["mode"] if state else "session"
    paused = mode in ("paused", "paused-selected", "paused-ongoing")
    if file and cmd in ("forget", "erase", "pause"):
        clear_pending(file)
    if cmd == "resume":
        require(args.consent and paused, "Only a paused journal can resume with consent.")
        state["mode"] = "ongoing" if mode == "paused-ongoing" else "selected"
        write(file, state)
        return {"mode": state["mode"]}
    if cmd == "enable":
        require(args.consent and not paused, "Use resume to restore the original scope first.")
        if not state:
            state = {"version": 1, "mode": args.scope, "entries": {}}
        state["mode"] = args.scope
        write(file, state)
        return {"mode": args.scope}
    if not state:
        require(cmd != "put", "Session only. No note saved.")
        return {"mode": "session", "stored": 0}
    entries = state["entries"]
    if cmd == "erase":
        require(args.confirm)
        file.unlink()
        return {"mode": "session", "erased": True}
    if cmd == "pause":
        if not paused:
            state["mode"] = "paused-" + mode
            write(file, state)
        return {"mode": "paused"}
    if cmd == "forget":
        require(KEY.fullmatch(args.topic))
        remove = [k for k, v in entries.items() if v["note"]["topic"] == args.topic
                  and (args.stage is None or v["note"]["stage"] == args.stage)]
        for key in remove:
            del entries[key]
        if remove:
            write(file, state)
        return {"mode": "paused" if paused else mode, "forgotten": len(remove)}
    if paused and cmd != "review":
        require(cmd != "put", "Paused. No note saved.")
        return {"mode": "paused"}
    scope = "ongoing" if mode in ("ongoing", "paused-ongoing") else "selected"
    allowed = {k: r for k, r in entries.items()
               if scope == "ongoing" or r["note"]["basis"] == "stated"}
    if cmd == "context":
        return {"mode": mode, "adjustments": current(allowed, args.stage, today.isoformat())}
    if cmd == "review":
        visible = entries if args.include_inactive else allowed
        # A correction only needs the previous revision, not a superseded private note.
        inactive = [r for k, r in entries.items() if k not in allowed
                    and (args.topic is None or r["note"]["topic"] == args.topic)]
        revisions = [{"stage": r["note"]["stage"], "rev": r["rev"]} for r in inactive
                     if args.topic is not None and not args.include_inactive]
        return {"mode": "paused" if paused else mode, "scope": scope,
                "inactive": len(inactive), "inactive_revisions": revisions,
                "entries": [r for r in visible.values()
                            if args.topic is None or r["note"]["topic"] == args.topic]}
    require(cmd == "put")
    raw = sys.stdin.buffer.read(8193)
    require(len(raw) <= 8192)
    note = json.loads(raw)
    key = validate(note)
    require(mode == "ongoing" or note["basis"] == "stated",
            "Selected notes require an explicit user preference.")
    previous = entries.get(key)
    require(args.expect == (previous and previous["rev"]),
            "Entry changed. Review the topic before replacing it.")
    if previous:
        require(note["basis"] == "stated" or previous["note"]["basis"] != "stated",
                "A hypothesis cannot override a stated preference.")
        require(note["basis"] != "candidate" or previous["note"]["basis"] == "candidate",
                "A candidate cannot replace an active note.")
    else:
        require(len(entries) < LIMIT, "Review existing notes before adding more.")
    # A review date stops automatic use. It never renews on a read.
    days = args.days if args.days is not None else {"stated": 90, "candidate": 14, "tested": 30}[note["basis"]]
    require(1 <= days <= 365)
    record = {"note": note, "rev": secrets.token_hex(8), "updated": today.isoformat(),
              "review": (today + dt.timedelta(days=days)).isoformat()}
    entries[key] = record
    write(file, state)
    return {"saved": True, "rev": record["rev"], "review": record["review"]}


class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)


def main():
    parser = Parser(description=__doc__)
    cmds = parser.add_subparsers(dest="command", required=True)
    context = cmds.add_parser("context", help="Minimal prompt data for a stage")
    context.add_argument("--stage", choices=STAGES, default="all")
    enable = cmds.add_parser("enable", help="Start or change scope after explicit consent")
    enable.add_argument("--scope", choices=("selected", "ongoing"), default="selected")
    enable.add_argument("--consent", action="store_true", required=True)
    cmds.add_parser("pause")
    cmds.add_parser("resume").add_argument("--consent", action="store_true", required=True)
    review = cmds.add_parser("review", help="Explicit review only")
    review.add_argument("--topic")
    review.add_argument("--include-inactive", action="store_true",
                        help="Explicit user inspection of out-of-scope notes only")
    put = cmds.add_parser("put", help="One JSON note via stdin")
    put.add_argument("--days", type=int)
    put.add_argument("--expect", help="Current revision, required for replacement")
    forget = cmds.add_parser("forget")
    forget.add_argument("topic")
    forget.add_argument("--stage", choices=STAGES)
    cmds.add_parser("erase").add_argument("--confirm", action="store_true", required=True)
    args = parser.parse_args()
    with storage(args.command == "enable") as (file, state):
        result = run(args, file, state, dt.date.today())
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except NoteError as error:
        sys.exit(str(error))
    except (OSError, TypeError, KeyError, ValueError, RecursionError, OverflowError):
        # Never echo input, file names or exception text into shell/CI logs.
        sys.exit("Hana could not complete the request. Check consent, input, revision and private storage.")
