# 这套台架，作为一份数据集

本页说得是 `dataset/`：三张逗号分隔的表，加一份清单，全部从本仓库已有的记录导出。它之所以在这里，是因为 `GLOBAL.md` 第 1 行写着“没有公开研究数据集”，而一个评判别人数据、自己却不出数据的台架，没有资格提这个要求。

下面没有任何东西是从别处采集来的。这些表里的数字如果有错，是它来源的那条记录错了，`dataset/build.py --check` 会把这件事说出来。

## 里面有什么

| 文件 | 每行一个 | 列 |
|---|---|---|
| `stations.csv` | 最近一次运行里的站 | `id`、`station`、`status`、`detail` |
| `requirements.csv` | 需求 | `id`、`deliverable`、`sha256`、`verdict`、`command` |
| `limits.csv` | 已承认的局限 | `id`、`owner`、`statement` |

`DATASET.json` 带着这些表是从哪个提交建的、站来自哪次运行、每张文件的行数，以及每张文件的 sha256。行数会和实际行核对；`requirements.csv` 会和它绑定的文件核对：一条已经公布的哈希，若与磁盘上的文件不再相符，会被拒收，而不是被加个注解放过去。

状态只有台架用的那五个词——`PASS`、`FAIL`、`NOT_APPLICABLE`、`UNKNOWN`、`BLOCKED`。没有第六个词，也没有“部分通过”；跑不起来的站写 `BLOCKED`，并在 `detail` 里说明原因。

## 这份数据集支撑不了什么

- 支撑不了关于别人台架的任何说法。每一行描述的都是本仓库；这里没有对任何外部工具的测量，也没有一行是从外部来源采集的。
- 支撑不了“独立验证”这个说法。一名操作者、一台机器、两个平台跑的这些站。正因如此，`verdict` 一列写的是 `UNVERIFIED`，读者应把它读成“这个文件是交付物，还没有别人核过”。
- 支撑不了趋势，也支撑不了基准分数。这些表是一次运行、锚在一个提交上；另一个提交上的第二次运行是另一份数据集，不是更长的时间序列。
- 支撑不了法律或审计结论。`limits.csv` 是台架已经承认自己没有的东西的清单，那里的一行是承认，不是可以拿来交换掉的免责声明。
- 支撑不了任何暗示同行评审的引用。这里没有 DOI，也没有外部锚点（`LIM-17`）；引用本页，引用的是工作记录。

目前没有任何外部方使用过这份数据集。等到有人用了，`DATASET.json` 里的 `reuse.outside_receipts` 就不再是零，本页也必须写明回执在哪；在那之前，上面这句话留在这个文件里，而删掉它的卡片会被检查器拒收。

## 怎么读一行而不被误导

`requirements.csv` 公布每条需求所绑定文件的 sha256。那个哈希是“**核的是哪一串字节**”的凭据，不是“**核得对不对**”的凭据。除非本仓库之外有具名的人签过一份复核，`verdict` 一列就是 `UNVERIFIED`；而本仓库至今没有任何一行是 `VERIFIED`——检查器会拒收一条背后没有签名却写着 `VERIFIED` 的行。

## 怎么复现

```
python dataset/build.py --render
python dataset/build.py --check
python dataset/build.py --selftest
```

`--render` 从 `acceptance_report.json`、`requirements/requirements.json` 和 `trust/registry.json` 重新生成这些表。`--check` 重读磁盘上的文件，拒收与记录不再一致的表。`--selftest` 故意把这份数据集弄坏十二种方式，并要求每一种都被按名字抓住。

英文页：[CARD.md](CARD.md)。本页由机器翻译入口可从英文页到达。