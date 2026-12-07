# 三个标记，以及谁有资格写下每一个

报告被写出，然后被完成。这两个时刻之间有一道梯子，而在此之前，这个台子对梯子上的台阶没有说法：机器一小时前写出的报告，和两位独立读者通读过的报告，在树里长得一模一样——都是一个 JSON 文件，旁边一份签名。

    draft      一次运行写出的。还没有人复算过任何东西。
    verified   一个检查器从树上把报告重算了一遍。
    reviewed   一个具名的人读过它，并说出自己读了什么。

每个标记指向不同的工作与不同的人，所以它们不能互换，其中一个也不能靠"更努力"抵达。

## 记录

`reports/stage_steps.jsonl`——每一步追加一行，永不改写：

```json
{"at": "2026-12-08T06:02:11+0800", "commit": "bad344…", "run": 47925114610,
 "from": "draft", "to": "verified", "by": "maintainer",
 "why": "检查器复算了四个字段，清单对自身取了摘要，签名可验",
 "evidence": {"report_sha256": "5784…", "manifest_digest": "sha256:…", "plan_hash": "sha256:…",
              "rule_version": "rules-…", "environment_fingerprint": "env-…",
              "manifest_names_this_report": true, "signature_present": true}}
```

证据块在上阶那一刻现算，每次读梯子时再对树核一遍。一个引用了没人能复现的证据的标记，是在说一棵已经不存在的树。

## 检查器拒收什么

- 跳级的一步——**报告不会因为被写出就成为 reviewed**；
- 倒退的一步，或 `from` 与报告实际所在位置不符的链；
- 没有证据的 `verified`，或证据里的报告、计划、规则、机器已不是磁盘上的那一份；
- 证据里的清单没有点名这份报告的提交；
- 由 agent 署名的 `reviewed`——能抓住 `agents/run_all`、`model`、`bot` 的词表在 `publish/stages.py` 里，它是词表，不是证明；
- 没说读过什么的 `reviewed`。

`--selftest` 里 8 个用例，第 54 站再把三份坏日志写到磁盘上交给同一个检查器。

## 为什么 agent 停在 verified

`verified` 指一个检查器从树上重算了报告——同一个操作者，不同的仪器。agent 可以诚实地做到这一点，而且这个仓库的报告正停在这个标记上：verified，提交 `bad3443…`，不是 reviewed。

`reviewed` 指一个名字可以被查到的人读过并说出来。agent 为自己的报告写这一行，正是这个标记存在要防的那一种失败，所以检查器按名字拒收，而不是靠约定。

## 诚实边界

一行 `reviewed` 是带着名字的说法，不是读过的证明。梯子做到的是让每一句说法都要付出可追溯的代价：一个人、一个日期、下面那一级，以及他们声称读过的清单。任何人都能在自己的分支里伪造三个标记；他们做不到的是让那条记录出现在本仓库所指的那个提交下面。

`reports/STAGES.md` 从记录渲染而来，写明报告此刻站在哪一级，以及下一级要付什么。

This page is a translation of [docs/report-stages.md](report-stages.md).