# 改一份报告，而不抹掉它

任务书 v1.3 第一项要的，是很多仓库用 force-push 处理的事：已发布的报告可以纠错，而它原来说过什么仍留在
记录里。十条要求，最锋利的一条是分离——**文档的状态不是测试的结果**。撤回一份报告不等于那个测试失败；
一个测试通过也不等于那份报告成立。

## 两个字段，永远不是一个

`reports/ORB-REPORT-0001.json` 说这次运行发现了什么（`summary`：PASS、FAIL、GAP、UNKNOWN、HUMAN_REVIEW、
NOT_RUN、NOT_APPLICABLE）。`reports/lifecycle.jsonl` 说这份文档遭遇了什么。第二个文件从不含结果，`--check`
拒绝把结果写进状态。

```
python reports/lifecycle.py --publish  --report ORB-REPORT-0001 --why "..."
python reports/lifecycle.py --republish --report ORB-REPORT-0001 --why "..."
python reports/lifecycle.py --withdraw  --report ORB-REPORT-0001 --why "..."
python reports/lifecycle.py --status
python reports/lifecycle.py --check
python reports/lifecycle.py --selftest   # 12 条
```

状态：ACTIVE、UNDER_REVIEW、CORRECTION_PENDING、SUPERSEDED、WITHDRAWN、DISPUTED。状态由最后一条事件推出，
从不单独存字段，所以它不会背离支撑它的那段历史。

## 六条规则，每条对着文件查

- **R1 不得静默修改。** `published` 记下文件的 sha256。字节变了而最后一条事件不是 `republished` 或
  `correction_published`，报告即为 **ALTERED**。改是允许的；悄悄改不是。
- **R2 证据被撤回，引用它的报告必须进入复核。** 账本已经知道哪些证据被撤回、哪些报告引用它们。若一份
  报告引用了已撤回的证据而状态仍是 ACTIVE，那是失败，不是备注。**这条是账本值得存在的理由**：没有它，
  一份证据被撤回之后，所有依赖过它的报告看起来都毫发无损。
- **R3 状态不是结果。** 写 `"status": "PASS"` 会被拒绝。
- **R4 少于八个词的理由被拒绝。** "修一下"不是理由。
- **R5 撤回是追加，不是删除。** 报告的字节留着，事件说明原因。
- **R6 纠错必须点名它取代的那份。** 否则所谓"更正版"就是另一份报告，与前者毫无关系。

## 规则写在写入之前，不是之后

这个工具第一版是给什么就写什么，等 `--check` 事后报警。这是双重倒置：事件账本本身就是历史，账本里
混进一行坏记录，只能靠人手去修；而刚跑完命令的人看到命令没吭声，只会当成成功。

凡是单凭事件本身就能判的规则，现在都在 `append` 之前由 `refuse()` 判掉——事件名、必填字段、八词理由、
被替代者必须点名、把结论伪装成状态。需要读别的文件的规则（R1 字节变动、R2 引用已撤回证物）仍在
`--check` 里跑，因为它们说的是报告和账本，不是正在写的这一行。

自检两个方向都覆盖：每一条拒绝在写入处断言一次；再把一行畸形事件直接捅进文件（当作旧版本可能留下的
痕迹），`--check` 仍必须抓住。共 12 条。

## 为什么 R2 才是关键那条

其余五条保护文档。R2 保护推理链。假设证据 EV-0003 被发现是错的并被撤回，任何引用它的报告此刻都站在
一个已被拿走的东西上，诚实的状态是 UNDER_REVIEW——不是 ACTIVE，不是 WITHDRAWN，更不是继续通过。

真实账本现在只有一份证物、没有撤回，所以 R2 从未在真实数据上开火。自检另造一本含撤回证物的账本、配一份
ACTIVE 的引用报告，要求它被拒。一条从未在真实数据上开过火的规则，正是这个仓库用了二十轮才学会警惕的那类
主张——所以它在假数据上跑，而不在散文里描述。

## 这里不做什么

- 不判断这次纠错是否正确——只记录它发生过、由谁、为什么；
- 不通知任何人。R2 改的是一项检查的判定，仍要有人去读它；
- 不给状态任何权威。ACTIVE 的意思是"暂时没人反对"，不是"这份报告被相信"。