# Open Review Bench · 开放评审台

> **A bench, not a body.**
> This repository is a place where outside people review, recompute and sign. It issues no
> conformance verdicts, grants no certifications, and speaks for no organization.
> 这里是一个"台子"，不是机构：不发合格证、不做认证、不代表任何组织。

## 它解决什么 / What it is for

一份标准、一个用例要上会评审时，通常只有两种选择：信平台的截图，或信自己的说法。这个台子给第三种：

- **任何人能复跑**：判器源码、夹具、期望值都在包里，跑出来的数字必须一样；
- **每句话都是算出的事实**：席位发声稿只允许写刚算出来的读数，禁用词命中就不许落地；
- **每个 subject 一部审批卷**：run / coverage / issue / fix / witness / vote / approval 按时间串成 `prev + digest` 链，断链就拒绝出卷，缺哪类当场点名；
- **签核是人做的事**：Ed25519 私钥在持有人手上，AI 席位没有钥，代签直接拒。

## 三个模块 / Three parts

| 模块 | 做什么 | 入口 |
|---|---|---|
| `seats/`（九声席位） | 九位具名 AI 大使，各管一域，出预审队列与发声稿；汇总成一页表，不刷屏 | `seat_voice.py`、`ambassadors.json` |
| `dossier/`（审批卷） | 按 subject 汇全部历史，链断即拒，六项必备缺项点名 | `审批卷/approval_dossier.py` |
| `board/` + `gap-cards/` | 一页汇总表（含签核列）；判不了的字段逐张开缺口卡，写明谁判得了、补上后怎么复跑 | `座位汇总`、`场景/医疗/gap_cards.py` |

## 五分钟上手 / Five minutes

```bash
python seat_voice.py --selftest                 # 7 项自检：AI 见证不计、漂移必点名、禁用词拒发…
python gap_cards.py --selftest                  # 19 张缺口卡的自检
python seat_voice.py --ambassadors ambassadors.json --records records/all.jsonl \
       --core-lock remote-pins.json --base-dir _remote --out out
python ../../审批卷/approval_dossier.py --records records/all.jsonl --subject '骨架:核心不变量' --out d
python human_sign.py keygen --out keys/holder.key   # 私钥只在持有人手上，永不入仓
```

## 现状（2026-12-01 实测，不修饰）

- 席位：九席全部"护照待签发（待持有人批准）"，因此每份稿强制两枚章：`AI-AMBASSADOR（非人类发言人）`、`PASSPORT-PENDING`；
- 台账：6 条记录已封 `prev + digest` 链；
- 外部时间锚：三份文件（两卷 + 台账）已提交 OpenTimestamps 日历，**仍在等比特币确认，状态是 pending，不是"已锚定"**；
- 第三方见证：**0 位**。这条机器永远补不上；
- 覆盖：UC30 十九字段中 覆盖 3 / 同构 9 / 判不了 7（详见缺口卡，判不了的一律写明"我们判不了"）。

## 边界 / Limits

- 不是标准组织，不发认证，不做合规判定；
- 不把"同操作者干跑"记成外人实测；不把 AI 席位记成第三方见证；
- 不主张任何组织的采纳、背书或认可；
- 医疗内容只做记录与流程校验，不构成医疗、法律或投资意见。

## 许可 / License

- 代码：MIT。
- 文档与文本：CC BY 4.0，署名引用；`_remote/` 下为他仓文本的本地副本，权利归原仓，不随本仓再授权。

---

维护者：Steven Zhao（赵兴华）· ORCID 0009-0001-0512-1237
名称状态：MedXpert / SynomosAI / LGD 等为项目标识，未申请实体注册或商标注册，出现仅作来源标识。
