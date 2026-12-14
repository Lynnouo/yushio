#!/usr/bin/env python3
"""Build a deterministic evidence index from one explicit manifest. Python 3.9+."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

FORMAT = "2.0"
MAX_INPUT = 2 * 1024 * 1024
MAX_REPORT = 8 * 1024 * 1024
KINDS = ("data", "doc", "module")
STATES = ("active", "deprecated", "removed")
LEVELS = ("static", "build", "simulation", "runtime", "manual", "user")
RESULTS = ("pass", "partial", "fail")
KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}")
LOCATOR = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._/#-]{0,159}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_fields(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 对象含重复字段")
    return obj


def fields(obj, required, optional, at):
    require(isinstance(obj, dict), at + " 需要对象")
    require(set(required) <= obj.keys(), at + " 缺少必填字段")
    require(obj.keys() <= set(required) | set(optional), at + " 含未声明字段")


def short_text(value, limit, at):
    require(isinstance(value, str) and value.strip() == value and
            0 < len(value) <= limit and value.isprintable(), at + " 需要单行短文本")


def token(value, at):
    require(isinstance(value, str) and KEY.fullmatch(value), at + " 标识无效")


def locator(value, at):
    require(isinstance(value, str) and LOCATOR.fullmatch(value) and
            all(part and not part.startswith(".") for part in value.split("/")),
            at + " 需要脱敏的相对位置或证据编号")


def validate(item, at):
    fields(item, ("id", "kind", "label", "lifecycle", "summary", "refs"),
           ("source", "entrypoint", "decision", "evidence"), at)
    token(item["id"], at + ".id")
    require(item["kind"] in KINDS, at + ".kind 无效")
    require(item["lifecycle"] in STATES, at + ".lifecycle 无效")
    short_text(item["label"], 80, at + ".label")
    short_text(item["summary"], 240, at + ".summary")
    if "source" in item:
        locator(item["source"], at + ".source")
    if "entrypoint" in item:
        require(item["kind"] == "module" and type(item["entrypoint"]) is bool,
                at + ".entrypoint 仅适用于模块，需布尔值")
    if item["lifecycle"] != "active" or "decision" in item:
        short_text(item.get("decision"), 160, at + ".decision")
    refs = item["refs"]
    require(isinstance(refs, list) and len(refs) <= 200, at + ".refs 需要数组，最多 200 项")
    for ref in refs:
        token(ref, at + ".refs")
    require(len(set(refs)) == len(refs), at + ".refs 重复")
    require(item["lifecycle"] != "removed" or not refs, at + " 已移除条目不能声明当前引用")
    evidence = item.get("evidence", [])
    require(isinstance(evidence, list) and len(evidence) <= 40, at + ".evidence 需要数组，最多 40 项")
    for i, record in enumerate(evidence):
        where = f"{at}.evidence[{i}]"
        fields(record, ("type", "result", "revision", "artifact"), (), where)
        require(record["type"] in LEVELS and record["result"] in RESULTS, where + " 类型或结果无效")
        token(record["revision"], where + ".revision")
        locator(record["artifact"], where + ".artifact")


def assess(item, index, revision):
    issues = []
    current = item["lifecycle"] != "removed"
    callers = [ref for ref in item["used_by"] if ref != item["id"] and index[ref]["kind"] != "doc"]
    if current:
        if "source" not in item:
            issues.append("no_source")
        if item["kind"] == "data" and not callers:
            issues.append("no_sink")
        if item["kind"] == "module" and not callers and not item.get("entrypoint"):
            issues.append("no_caller")
        if item["unresolved"]:
            issues.append("unresolved")
        records = item.get("evidence", [])
        results = {e["result"] for e in records if e["revision"] == revision}
        if not results:
            issues.append("old_evidence" if records else "no_evidence")
        if "fail" in results:
            issues.append("failed")
        if "partial" in results:
            issues.append("partial")
    if item["used_by"] and item["lifecycle"] != "active":
        issues.append(item["lifecycle"] + "_with_refs")
    return issues


def build(raw):
    require(0 < len(raw) <= MAX_INPUT, "清单为空或超过 2 MiB")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    fields(doc, ("schema_version", "scope", "mode", "revision", "entries"), (), "清单")
    require(doc["schema_version"] == FORMAT, "清单格式版本不匹配")
    require(doc["mode"] in ("example", "project"), "mode 必须为 example 或 project")
    token(doc["revision"], "revision")
    short_text(doc["scope"], 100, "scope")
    entries = doc["entries"]
    require(isinstance(entries, list) and 1 <= len(entries) <= 1500,
            "清单需有 1 至 1500 项，空清单不能用于检查")
    index = {}
    for i, item in enumerate(entries):
        validate(item, f"entries[{i}]")
        require(item["id"] not in index, f"entries[{i}].id 重复")
        index[item["id"]] = item
        item["used_by"] = []
        item["unresolved"] = []
    for item in entries:
        for ref in item["refs"]:
            if ref in index:
                index[ref]["used_by"].append(item["id"])
            else:
                item["unresolved"].append(ref)

    counts = Counter()
    for item in entries:
        item["findings"] = assess(item, index, doc["revision"])
        counts.update(item["findings"])
    doc["manifest_sha256"] = hashlib.sha256(raw).hexdigest()
    doc["stats"] = {
        "total": len(entries),
        "flagged": sum(bool(e["findings"]) for e in entries),
        "by_kind": {k: sum(e["kind"] == k for e in entries) for k in KINDS},
        "by_finding": dict(sorted(counts.items())),
    }
    return doc


def render(report, html):
    if html:
        payload = json.dumps(report, ensure_ascii=False, separators=(",", ":"))
        payload = payload.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
        template = Path(__file__).with_name("report.html").read_text(encoding="utf-8")
        marker = "<!--DATA-->"
        require(template.count(marker) == 1, "HTML 模板缺少唯一数据位置")
        data = template.replace(marker, payload).encode("utf-8")
    else:
        data = (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    require(len(data) <= MAX_REPORT, "生成结果超过 8 MiB，请按范围拆分清单")
    return data


def read_local(path, limit):
    require(path.is_file(), "需要现有普通文件")
    with path.open("rb") as stream:
        return stream.read(limit + 1)


def git(*args):
    command = ["git", "--no-optional-locks", "--literal-pathspecs", *args]
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=env, check=True, timeout=30).stdout


def read_staged(manifest, report):
    """Read both object IDs together. Never resolve project files from the working tree."""
    require(git("rev-parse", "--show-prefix") == b"\n", "请从 Git 工作区根目录运行暂存检查")
    paths = (manifest, report)
    for path in paths:
        require(path and not path.startswith(("/", "-")) and
                all(p not in ("", ".", "..") for p in path.split("/")),
                "暂存检查需要仓库根目录下的相对文件名")
    require(manifest != report, "清单与报告不能是同一路径")
    listing = git("ls-files", "--stage", "-z", "--", *paths)
    ids = {}
    for row in listing.rstrip(b"\0").split(b"\0"):
        if not row:
            continue
        metadata, filename = row.split(b"\t", 1)
        mode, oid, stage = metadata.split()
        name = os.fsdecode(filename)
        require(name in paths and stage == b"0" and mode in (b"100644", b"100755"),
                "暂存路径须为无冲突的普通文件")
        ids[name] = oid.decode("ascii")
    require(len(ids) == 2, "暂存区缺少清单或报告，未使用工作区文件代替")
    blobs = []
    for path, limit in zip(paths, (MAX_INPUT, MAX_REPORT)):
        require(int(git("cat-file", "-s", ids[path])) <= limit, "暂存文件超出大小限制")
        blobs.append(git("cat-file", "blob", ids[path]))
    return blobs


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("manifest", help="单份显式 JSON 清单")
    cli.add_argument("--html", action="store_true", help="生成或比对单文件离线页面")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--output", type=Path, help="仅创建新文件，默认写到标准输出")
    mode.add_argument("--check", type=Path, help="只读比较本地报告的确切字节")
    mode.add_argument("--staged", metavar="REPORT", help="只读比较 Git 暂存区内两份文件")
    args = cli.parse_args()

    expected = None
    if args.staged is not None:
        require(not args.html, "暂存检查仅比对 JSON，不读取工作区的页面模板")
        raw, expected = read_staged(args.manifest, args.staged)
    else:
        raw = read_local(Path(args.manifest), MAX_INPUT)
        if args.check:
            expected = read_local(args.check, MAX_REPORT)
    report = build(raw)
    data = render(report, args.html)
    if expected is not None:
        require(expected == data, "报告与指定清单重新生成的结果不一致")
        action = "暂存内容一致" if args.staged is not None else "本地内容一致"
    elif args.output:
        with args.output.open("xb") as stream:
            stream.write(data)
        action = "已新建报告"
    else:
        sys.stdout.buffer.write(data)
        action = "已生成报告"
    stats = report["stats"]
    scope = "示例" if report["mode"] == "example" else "指定清单"
    print(f"{action} · {scope} · {stats['total']} 项 · {stats['flagged']} 项待核"
          " · 未检查清单外内容或实际运行结果", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except FileExistsError:
        sys.exit("输出已存在，请改用新路径或只读比对")
    except (OSError, subprocess.SubprocessError, UnicodeError, RecursionError) as exc:
        sys.exit(f"无法完成检查，请核实文件、编码与版本库环境 ({type(exc).__name__})")
    except ValueError as exc:
        sys.exit(f"检查未完成 · {exc}")
