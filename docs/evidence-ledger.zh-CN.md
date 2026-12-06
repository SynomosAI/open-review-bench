# 证据账本：字节按自己的哈希归档，删除必须留痕

补充任务书 v1.1 第三项要十二样东西——原始证据、哈希、来源、采集时间、被测对象版本、规则版本、执行记录、
评估结果、审查意见、授权记录、失效记录、撤回记录；它还定了三条规则，决定其余九样有没有意义：

- 原始字节必须与摘要分开存放；
- 证据被改必须能发现；
- 删除必须留下审计记录，缺失的证据不得被读成合格。

## 两个文件，不是一个

```
ledger/blobs/<sha256>     原始字节，按自己的哈希归档，永不编辑
ledger/evidence.jsonl     每行一个事件：taken（入库）、cited（被引用）、retracted（撤回）
```

如果索引里存着字节，改一行索引就等于改证据，而且没人会发现。字节存在自己的哈希名下，改一个字节就让
文件与自己的名字不符，`--verify` 重算盘上每个哈希就能抓到。

```
python ledger/ledger.py --take FILE --source S --subject V --rule R --by W
python ledger/ledger.py --cite EV-0001 --in ORB-REPORT-0001
python ledger/ledger.py --retract EV-0001 --why W
python ledger/ledger.py --verify     # 每个 blob、每条引用、每个孤儿
python ledger/ledger.py --report     # 写 tamper-report.{json,md}
python ledger/ledger.py --selftest   # 11 条
```

## 生命周期

1. **taken** —— 算文件 sha256，字节复制到 `blobs/<hash>`，一行记下 `source`、`subject_version`、
   `rule_version`、`at`、`by`、`bytes`、`original_name`。哈希就是文件名；字节相同的两个文件共用一个
   blob，但仍是两个事件。
2. **cited** —— 报告写明 id。引用是独立的一行，所以同一份证据可被多份报告引用；报告日后重新生成，
   引用的仍是那个 id，不是副本。
3. **retracted** —— blob 移到 `blobs/_retracted/<hash>`，一行记下 `why`、`at`、`by`。字节还在，仍然
   可哈希：撤回是一句话，不是删除。

每个事件带一个 `seq`。两个事件经常落在同一秒，所以"引用发生在撤回之前还是之后"时间戳答不了，序号能答。

## `--verify` 报什么

- 字节已不再哈希到文件名的 blob——**TAMPERED**；
- 事件点名、盘上却没有的 blob——**gone**，对报告而言等同 TAMPERED；
- 引用了从未入库的 id；
- 引用加在证据撤回之后（按 `seq` 判，不按钟）；
- 盘上有、却没有任何事件提到的 blob——没人记录的证物；
- 引用指向账本里没有的哈希。

`--report` 把这些折成一个词：**INTACT**、**INCOMPLETE**、**TAMPERED**，并列出它不证明什么——不证明
字节来自索引所称的来源，不证明规则版本选对了，不证明外面有人看过。

## 第一份证物

`EV-0001` 是 `eec98bb` 那次运行的 `acceptance_report.json`，9,324 字节，`a3b30bc26da2a3b5…`，来源
"own run, single operator"，规则版本 `uc30-record/1.1`。`ORB-REPORT-0001` 引用它。若有人事后改了那份
报告，`--verify` 报 TAMPERED，这条引用变成问题——报告不会悄悄继续通过。

## 这里不证明什么

- 不证明文件在入库时就是来源所说的东西：哈希只证明入库之后没变；
- 不证明所记的规则版本是该用来判它的那个；
- 不证明撤回有正当理由——只证明撤回被记录了；
- 不证明外面有人看过其中任何一份。证据等级仍是 E2，账本不会把它抬高。