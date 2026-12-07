# 提交说不清的三件事

报告已经写明它跑在哪个提交上。那只回答了"哪棵树"，留下三个提交回答不了的问题——同一个提交的两次运行，这三项可以完全不同：

    plan_hash                跑了哪些站、什么顺序
    rule_version             用哪套规则判的
    environment_fingerprint  在哪台机器上跑的

三项都是算出来的，不是手填的。`binding/binding.py` 从报告本身重算每一个，读者不必相信写报告的人印的那个数。

## plan_hash

对站点清单逐站一行，`id<TAB>站名<TAB>换行`，SHA-256 后取前十六位十六进制，前缀 `sha256:`。

```
sha256:a1b2c3d4e5f60718
```

为什么不用总数：去掉一个站再加一个站，`total` 还是 51，但这次运行证明了别的东西。为什么不用提交：计划是运行时选的——`--ci` 会略过需要本地专有输入的站——所以同一个提交合法地产生两种站表。

只有一份 `acceptance_report.json` 的读者可以自己重算：

```python
import hashlib
payload = "".join("%s\t%s\n" % (s["id"], s["station"]) for s in report["stations"])
plan = "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
```

## rule_version 与规则摘要

本仓库不维护一个人写的版本号。加一个，就是多加一件要对齐的东西：要求文件、治理变更记录、站代码由不同提交编辑，落后的一定是那个号。

所以版本按内容寻址。块里列出决定"过还是不过"的文件——`acceptance.py`、`requirements/requirements.json`、`governance/rule_changes.json`——各带 SHA-256，`rule_version` 是

```
rules-<sha256("路径:摘要\n" 逐行拼接) 的前八位十六进制>
```

两个后果，都是故意要的：

- 改一个规则文件，版本就变。这正是手写版本号本该提供、通常提供不了的审计线索。
- 报告可以跨提交比较：`rule_version` 相同，意味着判定代码逐字节相同，即便两棵树不同。

校验器在有 checkout 或归档里有这些文件时，会重新哈希一遍；文件挪过就拒收：**the rules changed since this report ran**。被读者看不见的规则判出来的报告，结论无法重推。

## environment_fingerprint

五个字段——Python 实现、版本、平台、机器架构、stdout 编码——按固定顺序拼哈希，取前八位，前缀 `env-`。

stdout 编码在里面，是因为用 `cp1252` 写报告的一次运行和用 `utf-8` 的另一次，对同一站的 detail 文本可能不一致，而对判定一致，这个差别在其他任何字段里都看不见。

同一指纹不等于可复现。它只意味着同样的字符串。两台机器指纹相同，跑出来的结论仍可能不同；报告在"这份报告不证明什么"那一节里把这点写明了。

## 校验器现在拒收什么

`binding/binding.py --check` 在原有各项之外新增：

- `plan_hash` 与所列站点对不上的；
- `environment` 块缺五个键之一，或指纹属于块里没描述的那台机器；
- `rule_version` 与它携带的摘要对不上的；
- checkout 里还留着规则文件、而摘要已经变了的；
- 规则路径是绝对路径或跳出仓库的。

自检里每一种都有一份坏报告：同总数但换了一个站的计划、指纹不动而机器改名的、版本描述不了自己摘要的、运行后规则文件被改写的。

## 诚实的边界

这三个字段让三种谎变贵：展示一份没跑过的计划、引用一套没用过的规则、声称一台没用过的机器。它们不使报告变真。能写报告的人，可以让报告写什么就把四项重算成什么——字段在构造上自洽。让这件事变难的是报告上的签名和发布副本与运行之间的对账，不是这几个哈希。

---

This page is a translation of [docs/report-fields.md](report-fields.md). The English page is the reviewed one; this translation is provided for readers of Chinese, and a machine translation of the English page is equally acceptable where the two differ.