# 还有谁跑过这套台架

`GLOBAL.md` 里“多机构测试”一行长期是 `not yet`，理由只有一句话：一名操作者、一台机器、两个平台。这不是软件里的缺口，而是“谁跑过它”的事实，写多少代码都改不了。

`institutions/institutions.json` 就是这件事的登记册：**每家在本机构自己的机器上跑完整套测试的机构一行**，眼下是空的。`python institutions/institutions.py --status` 只输出一行，因为诚实的状态值得一行，而不是一段读起来像“差一点就成了”的话：

```
0 seats: one institution has run this bench, and it is the one that wrote it
```

## 一行是什么

一行不是谁给自己写的一句话。每行带 `institution`、`key`（指纹）、`jurisdiction`、`first_run`（提交号）、`stations_run`、`scope`（跑了什么、没跑什么），可选 `receipt`（指向 `claims/outside_receipts.jsonl` 的一行）。缺字段的行会被拒收——一行没法被人反驳的记录只是装饰。

## 检查器拒收什么

- 填了本仓库维护者密钥的行。作者替作者背书，不是第二家机构，无论这行叫什么名字。
- 同一把密钥填两次。两行一把钥匙，就是一个座位。
- 同一机构加同一密钥填两次。
- `stations_run` 是零或不是数字的行。一个没跑任何站的座位，就是没跑。
- 没有 `jurisdiction` 的行，或只写一个字符、根本无从查起的辖区。
- 带 `role: maintainer` 的行——维护者换顶帽子还是维护者。
- 写 `VERIFIED` 却没有 `receipt` 的行。独立性是世界里的事实；没有回执的结论，是受益方给自己打分。
- 指向的 `receipt` 在 `claims/outside_receipts.jsonl` 里不存在的行。
- `claims_two_institutions` 为真、但册子里的不同机构不到两家的登记册。

`--selftest` 13/13：每个拒收各一例，另加两个必须放行的对照组——两家不同的机构，以及空册子（空不是错误）。

## 它做不到什么

它没法让哪家机构真的来跑。它也没法判定一把密钥是否属于紧挨着写的那家机构——那是 `receive/identity.py`、`claims/outside_receipts.jsonl` 以及回执自身签名要回答的。它能做的是把“两家机构”从一个形容词变成一个可数的事实：第二行写下的那一刻，`--status` 就变了；在那之前，任何一页说这套台架是单人操作，说的都是真话。

## 怎么复现

```
python institutions/institutions.py --status
python institutions/institutions.py --check
python institutions/institutions.py --selftest
```

英文页：[institutions.md](institutions.md)。