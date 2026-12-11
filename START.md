# Start here · 从这里开始

**一句话**：这是一个**台子**，不是机构。外面的人在这里**复跑、重算、签发**；它不发合格证、不做认证、不代表任何组织。
One sentence: this is a **bench**, not a body. Outside people rerun, recompute and sign here; it issues no
conformance verdicts, grants no certifications, speaks for no organization.

---

## 1. 你属于哪一类？/ Which reader are you?

| 你是 | 走这条 |
|---|---|
| **外部复跑者**：想自己跑一遍，看数字对不对 | §2 → §4 |
| **提交方**：有一份声明/收据/套件，想被外人复跑 | §3 → §5 |
| **维护者**：决定登记什么、什么算已覆盖 | §5 → §6 |
| **只是路过**：想知道这东西到底主张什么 | §6「我们不主张什么」 |

## 2. 十分钟路径（外部复跑者）

```bash
git clone https://github.com/SynomosAI/open-review-bench
cd open-review-bench
python tools/preflight_outsider.py --repo .   # 五项检查，各自打印修法
```

`all checks passed` → 继续。**不要跳过这一步**：三面墙（cp936 解码、`.CMD` 版 git、node 不在 PATH）在
traceback 里长得和"仓库坏了"一模一样。

然后跑，再回执：

```bash
python acceptance.py --ci --out-dir /tmp/acc
python audit.py --check
```

回执模板：[`.github/ISSUE_TEMPLATE/rerun-receipt.yml`](.github/ISSUE_TEMPLATE/rerun-receipt.yml) ·
字段说明：[docs/RERUN-RECEIPT.md](docs/RERUN-RECEIPT.md)

## 3. 提交方路径（想让别人复跑你的东西）

```
你的材料 ──► 一个可复跑命令 ──► 一张回执 ──► 台子登记 ──► 下一个缺口
```

1. 先让它**一条命令可跑**（无账号、无安装、离线优先）；
2. 写清**它不证明什么**（这一栏比数字重要）；
3. 用 issue 表单提交，带上 pin、命令、环境、命名失败、NOT EVALUABLE；
4. 缺口进入下一轮向量集——**缺口不是丢脸，是输入**。

## 4. 回执里必须有什么 / What a receipt carries

| 字段 | 为什么 |
|---|---|
| 仓 + **完整 commit SHA** | 分支名不是版本 |
| 命令 | 能重跑，才谈得上相信 |
| 环境（OS / Python / git / node / 有无 `.git`） | 数字是**有条件的** |
| 计数与**按名失败** | 计数会藏住"哪一条" |
| **NOT EVALUABLE** | 诚实缺口 > 假通过 |
| 输出 sha256 | 两次运行可对比 |

## 5. 流程（谁在什么时候做什么）

```
外部复跑者                台子（维护者）                 登记物
    │                          │                          │
    ├─ preflight ────────────► │                          │
    ├─ 跑 ───────────────────► │                          │
    ├─ 回执（issue）─────────► ├─ 归档为 outside evidence ─► dossier
    │                          ├─ 缺口 → 向量集/卡 ───────► gap-cards
    │                          └─ 下一轮 round ◄───────────┘
```

- **外部登录**提交的回执 = outside evidence；**维护者自己**跑的 = 自家 dry run（两者不混）；
- 台子只**记录**与**复算**，不裁决你的主张是否成立；
- 每一个"通过"都必须带着环境。

## 6. 我们不主张什么 / What this does not claim

- 不发合格证、不做认证、不被任何组织背书；
- 不主张"被采纳"——采纳是 WG/机构的事，不是台子的事；
- 不把某一个环境下的数字（65/71、61/71、60/71）当成项目的绝对状态；
- 不代签：DCO、专家签署、机构表态，都必须由本人签。

## 7. 数字读法（同一天、同一仓、三种环境）

| 环境 | acceptance |
|---|---|
| Linux x86_64 + 完整 clone | **65 / 71** |
| Windows + round（两遍） | **61 / 71** |
| Windows + tarball（无 `.git`） | **60 / 71** |

**一个裸数字只描述一个环境。** 你跑出第四个数字，那是**第四个环境**，值得记录，不必道歉。

## 8. 目录索引

| 想找 | 去 |
|---|---|
| 四值判定（ALLOW/REFUSE/NOT EVALUABLE/STALE） | [FOUR_VALUE.md](FOUR_VALUE.md) |
| 环境矩阵与 Windows 三面墙 | [ENVIRONMENTS.md](ENVIRONMENTS.md) |
| 回执字段与字段用途 | [docs/RERUN-RECEIPT.md](docs/RERUN-RECEIPT.md) |
| 复跑台自检 | `python acceptance.py --ci` / `python audit.py --check` |
| 环境预检 | `python tools/preflight_outsider.py --repo .` |
| 缺口卡（我们承认的缺口） | [gap-cards/](gap-cards/) |

---

**边界**：本页只负责"从哪进、按什么顺序走、每一步产出什么"。具体主张与证据在各件本身；本页不代替它们。
