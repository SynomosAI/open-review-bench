#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""auto_record.py — turn one run directory into the run-data block of a report.

Why this exists: every number in a report is supposed to be traceable to a
command and a set of bytes. Hand-copied hashes are how that stops being true.

Usage
  python tools/auto_record.py --dir <run_dir> --command "python uc30/run.py" --exit 0 \
      --out reports/<claim>-<date>.record.json
  python tools/auto_record.py --check --out reports/<claim>-<date>.record.json
  python tools/auto_record.py --render <record.json>      # emit the §2 block for a report

Rules the script enforces rather than documents
  * every file under --dir is hashed; there is no "skip list" option on purpose;
  * `--check` refuses a record whose file set or hash no longer matches the disk,
    whose exit code is not an integer, or whose command is empty;
  * a missing directory is an error, not an empty record — an empty record reads
    like a clean run, and that is the one mistake this tool must not make.

No dependencies beyond the standard library. Python 3.8+.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

VERSION = "1.0.0"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def walk(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            out.append({"path": rel, "bytes": os.path.getsize(full), "sha256": sha256_file(full)})
    return out


def env_note():
    return {"os": sys.platform, "python": sys.version.split()[0]}


def cmd_record(args):
    if not os.path.isdir(args.dir):
        sys.exit("REFUSE: --dir %r 不是目录；空记录会被读成一次干净跑" % args.dir)
    if not str(args.command).strip():
        sys.exit("REFUSE: --command 为空")
    try:
        code = int(args.exit)
    except (TypeError, ValueError):
        sys.exit("REFUSE: --exit 必须是整数（退出码就是判定，不能写 PASS/FAIL）")

    files = walk(args.dir)
    record = {
        "schema": "bench/run-record@1",
        "tool": "auto_record.py %s" % VERSION,
        "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claim": args.claim or "",
        "subject_commit": args.commit or "",
        "runner": args.runner or "",
        "runner_relation": args.relation,
        "command": args.command,
        "exit": code,
        "duration_s": args.duration,
        "environment": env_note(),
        "file_count": len(files),
        "total_bytes": sum(f["bytes"] for f in files),
        "files": files,
    }
    text = json.dumps(record, ensure_ascii=False, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print("wrote %s  files=%d bytes=%d" % (args.out, len(files), record["total_bytes"]))
    else:
        print(text)


def cmd_check(args):
    if not os.path.isfile(args.out):
        sys.exit("REFUSE: 找不到记录 %r" % args.out)
    rec = json.load(open(args.out, encoding="utf-8"))
    errs = []
    if not rec.get("command", "").strip():
        errs.append("command 为空")
    if not isinstance(rec.get("exit"), int):
        errs.append("exit 不是整数")
    if rec.get("runner_relation") not in ("author", "same-organisation", "unrelated"):
        errs.append("runner_relation 必须是 author / same-organisation / unrelated")
    if not os.path.isdir(args.dir):
        errs.append("重新核对需要 --dir 指向原始跑目录，当前不可用：%r" % args.dir)
    else:
        now = {f["path"]: f["sha256"] for f in walk(args.dir)}
        old = {f["path"]: f["sha256"] for f in rec.get("files", [])}
        gone = sorted(set(old) - set(now))
        new = sorted(set(now) - set(old))
        changed = sorted(p for p in set(old) & set(now) if old[p] != now[p])
        if gone:
            errs.append("记录里有、盘上没有：%s" % ", ".join(gone[:5]))
        if new:
            errs.append("盘上有、记录里没有：%s" % ", ".join(new[:5]))
        if changed:
            errs.append("哈希变了：%s" % ", ".join(changed[:5]))
    if errs:
        print("FAIL")
        for e in errs:
            print("  - " + e)
        sys.exit(1)
    print("PASS  files=%d exit=%s" % (len(rec.get("files", [])), rec.get("exit")))


def cmd_render(args):
    rec = json.load(open(args.render, encoding="utf-8"))
    print("```")
    print("command:        %s" % rec.get("command"))
    print("exit code:      %s" % rec.get("exit"))
    print("duration:       %s" % ("%ss" % rec["duration_s"] if rec.get("duration_s") is not None else "not recorded"))
    print("environment:    %s / python %s" % (rec["environment"]["os"], rec["environment"]["python"]))
    print("inputs+outputs: %d files, %d bytes" % (rec["file_count"], rec["total_bytes"]))
    for f in rec.get("files", []):
        print("  %s  %s" % (f["sha256"], f["path"]))
    print("```")


def main():
    p = argparse.ArgumentParser(description="run-data block for a bench report")
    p.add_argument("--dir", default=".", help="跑目录：记录里每个文件都会被哈希")
    p.add_argument("--out", help="记录 JSON 的路径（--check 时是输入）")
    p.add_argument("--command", default="", help="复跑用的原命令")
    p.add_argument("--exit", default="0", help="真实退出码，整数")
    p.add_argument("--duration", default=None, help="耗时秒")
    p.add_argument("--claim", default="", help="被测主张，一句话")
    p.add_argument("--commit", default="", help="被测树的 commit sha")
    p.add_argument("--runner", default="", help="跑的人")
    p.add_argument("--relation", default="author", choices=["author", "same-organisation", "unrelated"])
    p.add_argument("--check", action="store_true", help="重算哈希并核对记录")
    p.add_argument("--render", help="把记录渲染成报告里的 §2 代码块")
    a = p.parse_args()
    if a.check:
        cmd_check(a)
    elif a.render:
        cmd_render(a)
    else:
        cmd_record(a)


if __name__ == "__main__":
    main()