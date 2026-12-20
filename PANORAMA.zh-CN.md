# 全景页（中文页）

English: [PANORAMA.md](PANORAMA.md) · [machine translation](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/PANORAMA.md?_x_tr_sl=en&_x_tr_tl=zh-CN)

一页。若后面的页面与这页冲突，改后面那些页，不改这页。

## 一句话

你写一句关于某个保证案的话，一个里面没有模型的匹配器回答：这落在哪个我们已承认的缺口上，
或者——得由人来判。

这就是全部产品。仓里别的东西，要么在支撑这句话，要么是这句话为真的证据。

## 三个门

| 你想 | 就跑 | 得到 |
|---|---|---|
| 试一句 | `python probe.py --text "…" --out out/x` | 四种形状之一，以及落在哪张卡 |
| 判断这个台子是否诚实 | `python acceptance.py` | 每一站逐条通过或失败，不给会掩盖失败的总结 |
| 以外部身份反驳某一行 | 填 `interop/worksheet.json`，再跑 `python interop/file_worksheet.py --file interop/worksheet.json` | `interop/filed.jsonl` 里多一行 |

别的都不必先碰。剩下那些脚本，是留给"凭什么信你"这个问题的，不是第一天要用的。

## 计数（与 `PANORAMA.md` 同一套，2026-12-20）

| 东西 | 数量 |
| --- | --- |
| 仓库里的 Python 脚本 | 191 |
| Markdown 页面 | 287 |
| 带相似对照对的缺口卡 | 23 / 23 对 |
| 封存记录 | 7 |
| 互操作表行数 | 12（3 covered，6 analogous，3 absent） |
| 外部提交（不是我们的人） | **0** |
| 登记的验收站（全部模式） | 74 — `--ci` 跑 73；`pinned theory texts` 只在本机跑 |
| 在理论页展示某个主张的卡片 | 23 张里的 15 张（§1 phase 5、§2 no-trust 7、§3 unit-of-interop 3；无主张 8） |
| 贡献包，已分配 | 9 个，8 个已分配 |
| 计数跳过、在 `panorama/ignored.json` 里声明理由的目录 | 10 |

这里说的 74 是 `acceptance.py` 中登记的 `station(...)` 调用；`--ci` 实际要求 73 项，因为
`pinned theory texts` 需要只在本机的输入。12-20 的 CI 运行 50610311132 是 73/73；
12-13 的 73 份报告仍按字节保存在 `acceptance_history/`。后者是历史基线，不是 12-20 树的测量。
这套数字由 `python panorama.py` 从树中重新算出；`python panorama.py --check` 只机器校验英文页。

## 四层，各自为什么存在

| 层 | 内容 | 存在理由 | 可否增长 |
|---|---|---|---|
| **核心** | `probe.py`、`gap-cards/`、`records/`、`twin_check.py`、`acceptance.py` | 回答那句话，并证明答案可复现 | 只修，不增 |
| **证据** | `locks.py`、`security_check.py`、`finance_probe.py`、`uc30/`、`dossier/`、`seat_voice.py`、`human_sign.py` | 把"信我们"换成"跑这个" | 只修，不增 |
| **接口** | `interop/`、`interop/filed.jsonl`、`roles/`、`outreach/` | 唯一允许外人写入的地方 | **可以增，这是增长区** |
| **脚手架** | `schemas/`、`linkcheck.py`、`panorama.py`、`import_plan.py` | 让上面三层对自己的形状保持诚实 | 不增 |

## 你觉得乱，是设计的问题，不是你

2026-11-28 到 12-01 之间加了十件工具：两把锁、十项演练、五份 schema、金融清单、方案导入器、
十九对近似句、十二行映射表、外部工作表、职责映射、一份草稿输入文稿。每一件单看都站得住，
合起来超过了任何一个人的记忆容量，而且到刚才为止没有一页总览。这是本仓的缺陷，这一页是修它。

**在 `TRIAL.md` 记满五天之前，冻结新增**：不许再加新工具。允许做的是修已有的，以及等第一个外部人
在 `interop/filed.jsonl` 里写下第一行。

### 这不是什么

不是这条工具链里唯一的台子。项目里还有一个内部的门——Assurance Instrument Test Bench（试真台）——
它判的是相反的东西：我们自己的文稿、语料、实现与渠道，在发出去之前。它需要凭据、联网探测和
未公开材料，所以它不能放在这里：这个仓一旦有了这些，答案就不再是陌生人能重算的，而那是它唯一
具备的性质。

两个台子，两个对象。门给出的结果，永远不是这个台子的结果。这个台子是唯一给外人用的。

## 不加形容词的现状

- 外部评审：**0**。每个期望值都出自写匹配器的那只手。
- 持有人真钥：**未生成**。仓内出现的签名一律是标注过的演示钥。
- 时间锚：pending，未确认。
- 贡献包：九个，一个未指派（`C9`），没有一个持自己的 `FG-TIDA-WGx-nnn` 号。同一来源的兄弟包持有
  编号，那些是格式示例，不是本台的号。
- 阅读量：0 浏览、0 克隆。

## 只有一小时的话

1. 跑 `python acceptance.py`。有站失败，这一个小时就是修它。
2. 都过，就读 `interop-report.md` 的"这不证明什么"，逐行核对你是否同意。
3. 同意，下一个小时不在这个仓里：去找一个人，让他跑一条命令，然后在 `interop/filed.jsonl` 写一行。
