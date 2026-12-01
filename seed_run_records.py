#!/usr/bin/env python3
"""Append two honest operator run records: one for the skeleton, one for the run column."""
import datetime as dt
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(ROOT, "records", "seats.jsonl")


def sha(p):
    return hashlib.sha256(open(os.path.join(ROOT, "..", p), "rb").read()).hexdigest()


def main():
    at = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    h1 = sha("大使/remote-pins.json")
    h2 = sha("大使/out_nine/汇总表.md")
    recs = [
        {"kind": "run", "subject": "骨架:核心不变量", "at": at,
         "actor": "同操作者（诺源 Arche 席）", "actor_kind": "operator", "status": "closed",
         "summary": "逐份重算 lgd-theory 五份公共理论文本 sha256，5/5 与钉住指纹一致；core-change 记录 0 份",
         "evidence": {"path": "场景/大使/remote-pins.json", "sha256": h1},
         "proves": ["五份公共理论文本的指纹可在同一提交上复算"],
         "does_not_prove": ["文本内容正确", "已获外部审阅",
                            "与 vm core-lock 的 lgd-core SPEC.md 是同一份文件", "骨架改动已被审"]},
        {"kind": "run", "subject": "运转:CI", "at": at,
         "actor": "同操作者（诺衡 Krites 席）", "actor_kind": "operator", "status": "closed",
         "summary": "本机无 CI 服务：以 seat_voice 自测 7/7 + 九席汇总表生成作为本轮运转读数；主仓 16 项 CI 未在本机复跑",
         "evidence": {"path": "场景/大使/out_nine/汇总表.md", "sha256": h2},
         "proves": ["席位脚本自测 7 项全过", "汇总表可由同一命令重生成"],
         "does_not_prove": ["主仓 16 项 CI 已绿", "生产可用", "外部可访问"]},
    ]
    os.makedirs(os.path.dirname(REC), exist_ok=True)
    with open(REC, "a", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("appended 2 records -> %s" % REC)


if __name__ == "__main__":
    sys.exit(main())
