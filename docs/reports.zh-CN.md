# 报告：七种结果，和一条不允许的升级

补充任务书 v1.1 的第二项列出十四个字段和七种结果：PASS、FAIL、GAP、UNKNOWN、HUMAN_REVIEW、NOT_RUN、
NOT_APPLICABLE，并且明令禁止一件事——**GAP、UNKNOWN、NOT_RUN 不得被转成 PASS**。

这条禁令比字段清单更重要。本仓其他检查器问的都是"这条记录站不站得住"，只有这个问的是检查说完话之后
会发生什么：有人要写下"结果如何"那一行。30 站里过了 26 站、被写成"30 站全绿"，就发生在那一行。

## 一次运行一份文件

`reports/ORB-REPORT-0001.json` 由 `acceptance_report.json` 生成，从不手写：

```
python reports/report.py --make     # 每站一条用例，汇总重算
python reports/report.py --check    # 盘上每份报告都必须成立
python reports/report.py --selftest # 九种拒绝，证明真的会触发
```

共享字段描述这次运行：`report_id`、`project_id`、`commit_sha`、`census_commit`、`run_id`、`test_suite`、`test_engine_version`、
`rule_version`、`execution_environment`、`evidence_level`、`authorization_status`、`timestamp`、
`limitations`、`reviewer`、`summary`。`cases` 里每条带 `test_case_id`、`result`、`test_input_hash`、
`test_output_hash`、`limitations`。

## 两个 commit，而报告此前只写了一个

`commit_sha` 是用例被实测的那个 commit。`census_commit` 是这份报告所清点（census）的那个 commit。
它们永远不是同一个：用例出自某次 CI 运行，运行落在 A；盘存清单冻结在 B，因为冻结本身是一次提交。
连续两轮，报告只有一个字段，填的是 B——于是把 `commit_sha` 和运行记录的 `tested_commit_sha` 一起看的
读者，会得到两句都真实、却互不相符的话，而任何一页都没解释为什么。

`--make` 现在从 `acceptance_report.json` 里读实测 commit，读不到就根本不出报告：一条用例的结果是关于
「站跑在哪棵树上」的陈述，报告说不出那棵树，结果就没有可挂靠的地方。`run_id` 一并写进去，读者可以自己
去那条运行里看，而不必采信文档的说法。

## `--check` 拒绝什么

- 汇总与用例对不上——汇总是重算的，不是采信的：有 FAIL 先记 FAIL，其次 GAP、UNKNOWN、HUMAN_REVIEW，
  一条都没跑是 NOT_RUN，不是 PASS；
- PASS 用例的输入或输出哈希为空，也就是一行背后没有东西的绿；
- 证据等级 E4 却挂在 `maintainer` 名下、或没声明独立——维护者不能评审自己的台子；
- `limitations` 是空表，因为什么都不承认的报告只是披了报告外衣的主张；
- 在已授权（`GRANTED`）的报告下出现 GAP、UNKNOWN 或 NOT_RUN；
- `commit_sha` 不是盘上那份验收报告被实测的 commit；
- `run_id` 不是那份验收报告的运行号——重建一次报告，仍要指着它真正装载的那次运行；
- `census_commit` 缺失，或不是 commit 号。

## 等级为什么不能手填

`--make` 只写 `E2`，并**没有**给 `E3`/`E4` 留参数。E2 是维护者跑的、任何人可重复的自动化运行；E3 要外部
有人重复过；E4 要外部评审。本仓的外部记录数是 **0**，所以这里写出的任何文件都不能诚实地自称 E3 或 E4；
一个能这么写的生成器，就是一条"把等级打上去再叫它证据"的路。

`authorization_status` 是 `NOT_GRANTED`。测试通过不等于获得授权，这句话写在每一行里，不写在脚注。

## 第一份报告说了什么

`ORB-REPORT-0001.json` 记录当前这次运行的 32 条用例：30 条 PASS、报告站自身 PASS、1 条 NOT_RUN——即
被固定的理论文本站，它需要 `_remote/`，在没有该目录的检出里被跳过。**汇总因此是 GAP，不是 PASS。**
31 站通过、1 站跳过，报告写 GAP，因为没跑过的用例没有被证明成立。这就是那条禁令第一次作用在真实输入
上，而不是作用在夹具上：最容易写的一行是"32 站过了 31 站，全绿"，报告拒绝它。

于是两份文件是有意不一致的。`acceptance_report.md` 逐站说发生了什么，SKIP 就叫 SKIP；报告把整次运行
归成一个词，并拒绝把跳过归成通过。想要好看数字的读者可以去看站表；想看不撒谎的数字的读者，就得接受
GAP，直到有人真的跑了那一站。

## 这份东西不证明什么

- 不证明这 30 条用例是应该有的那 30 条（它们是维护者写的）；
- 不证明 E2 够别人依赖——那需要外面有人真的跑；
- 不证明哈希对读者有意义：`test_input_hash` 哈希的是站的身份，不是夹具字节，这是设计里较弱的一半。