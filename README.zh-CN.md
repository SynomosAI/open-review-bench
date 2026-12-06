# 开放评审台

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/README.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/README.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into English ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/README.zh-CN.md?_x_tr_sl=zh-CN&_x_tr_tl=en&_x_tr_hl=en)

### 它解决什么

一份标准、一个用例要上会评审时，通常只有两种选择：信平台的截图，或信自己的说法。这个台子给第三种：

- **任何人能复跑**：判器源码、夹具、期望值都在包里，跑出来的数字必须一样；
- **每句话都是算出的事实**：席位发声稿只允许写刚算出来的读数，禁用词命中就不许落地；
- **每个 subject 一部审批卷**：`run / coverage / issue / fix / witness / vote / approval` 按时间串成 `prev + digest` 链，断链就拒绝出卷，缺哪类当场点名；
- **签核是人做的事**：Ed25519 私钥在持有人手上，AI 席位没有钥，代签直接拒。

### 一句话进去，一句回答出来，不需要人盯着

开一个 review-request issue，写一件事。大约一分钟内工作流会回：不调模型、不读密钥。

- 拿你这句话去比对 19 张缺口卡与台账里的 subject；
- 命中已知缺口 → 回"我们有什么、为什么判不了、谁能关门"；
- 命中已知 subject → 回一条能把该 subject 全部历史调出来的命令；
- 什么都没命中 → 回"请补三样：对象、证据位置、你能做到哪一步"。

每条回复都带 `machine reply` 章，写明这是字符串匹配而不是评审，且**一个 issue 只回一条**；人工回复（如果有）另起一条。仓内 #1–#3 是三次实跑，其中一次可以看到第二次触发被取消，而不是回了两条。

### 三个模块

| 模块 | 做什么 | 入口 |
|---|---|---|
| `seats/`（九声席位） | 九位具名 AI 大使，各管一域，出预审队列与发声稿；汇总成一页表，不刷屏 | `seat_voice.py`、`ambassadors.json` |
| `dossier/`（审批卷） | 按 subject 汇全部历史，链断即拒，必备记录类缺项点名 | `dossier/approval_dossier.py` |
| `gap-cards/`（缺口卡） | 判不了的字段逐张开卡：凭什么判不了、谁判得了、补上后怎么复跑 | `gap-cards/gap_cards.py` |

### 我们和我们引用的标准，离多远

`interop-report.md` 是那张表：三行 `covered`、六行 `analogous`、三行 `absent`。
`docs/theory-advantage.md` 是一页的论证，结尾写的就是不主张什么。
那里的引用是引用，不是背书——那几家机构都没有看过这个仓。

如果你不同意某一行的判读，`interop/worksheet.json` 里有一个给你写判读的格子：填好，用
`python interop/file_worksheet.py` 提交，见 [docs/filing-a-worksheet.md](docs/filing-a-worksheet.md)。
提交只记录「你说过这句话」，不记录「我们核过它」。`interop/filed.jsonl` 现在是空的。
### 运行前提

Python 3.10 以上（在 3.13、Windows 10 与 Linux 上实测过）。所有输入都随仓提供——`ambassadors.json`、`records/all.jsonl`（6 条已封链记录）、夹具全部在仓里，跑自检不需要先生成任何东西。自检只用标准库；只有签字需要装一个包：

```bash
python -m pip install -r requirements.txt   # 仅 human_sign.py 需要 cryptography
```

可选：只有重新打时间锚才需要 `pip install opentimestamps-client`；验证已有的 `.ots` 不需要联网。

### 五分钟上手

以下命令都在仓根目录执行（git clone 之后）。

```bash
python -m pip install -r requirements.txt   # 装一次；只有 human_sign.py 需要
python seat_voice.py --selftest                 # 7 项自检：AI 见证不计、漂移必点名、禁用词拒发
python gap-cards/gap_cards.py --selftest        # 19 张缺口卡，7 项自检
python human_sign.py selftest                   # 4 项自检：席位不能签、改动即拒
```

### 现状（2026-12-01 实测，不修饰）

- 席位：九席全部"护照待签发（待持有人批准）"，因此每份稿强制两枚章：`AI-AMBASSADOR（非人类发言人）`、`PASSPORT-PENDING`；
- 台账：6 条记录已封 `prev + digest` 链；
- 外部时间锚：三份文件（两卷 + 台账）已提交 OpenTimestamps 日历，**仍在等比特币确认，状态是 pending，不是"已锚定"**；
- 第三方见证：**0 位**。这条机器永远补不上；
- 覆盖：UC30 十九字段中 **覆盖 3 / 同构 11 / 判不了 9**；2026-12-05 为复跑类说法补两张（均同构），2026-12-06 为 Allowly 字段再补两张（`policy_eval` 覆盖、`policy_ref` 不在范围），卡共 23 张（详见缺口卡，判不了的一律写明"我们判不了"）。

### 边界

- 不是标准组织，不发认证，不做合规判定；
- 不把"同操作者干跑"记成外人实测；不把 AI 席位记成第三方见证；
- 不主张任何组织的采纳、背书或认可；
- 医疗内容只做记录与流程校验，不构成医疗、法律或投资意见。

### 许可

- 代码：MIT。
- 文档与文本：CC BY 4.0，署名引用；`_remote/` 下为他仓文本的本地副本，权利归原仓，不随本仓再授权。

---

维护者：Steven Zhao（赵兴华）· ORCID 0009-0001-0512-1237
名称状态：MedXpert / SynomosAI / LGD 等为项目标识，未申请实体注册或商标注册，出现仅作来源标识。
