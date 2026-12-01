# 委托链：只判七件事

[English](delegation.md) · **中文**

一个代理把权限交给另一个代理时，人们真正想问的是“本次委托是否合法”。这个我们无法判断，本页也不假装能判断。能从记录本身判定的东西更窄，但已经够用：

| 缺口名 | 含义 |
|---|---|
| `delegator_not_declared` | 某一跳没有写明“是谁把它委托出去的” |
| `order_undeclared` | 某一跳没有写它接在哪一跳之后 |
| `scope_widens` | 某一跳的范围不是它依据的那一跳的子集（越权下放） |
| `expires_widens` | 某一跳的到期时间晚于它依据的那一跳，或根本没有写到期时间 |
| `authority_not_resolvable` | 某一跳重复使用了别的跳已经用过的 id（没有任何东西能唯一地解析到它），或某一跳的授权指向记录里不存在的东西；首跳则要求授权是绝对引用（带 URI scheme），否则记录无法证明它指向自身之外 |
| `depth_exceeded` | 整条链比它自己声明的 `max_depth` 更长 |
| `budget_widens` | 某一跳写的上限比它所依据的那一跳更高、在声明了上限的父跳下干脆不写，或换了币种 |

后两项是 2026-12-02 加的，而且故意做得窄：`expires_widens` 比的是日期字符串，不是生命周期、时钟偏差或时区；`depth_exceeded` 数的是跳数，不是每一跳的含义。这一天之前本页写的是四项，那四项没有任何改动。

## 七条链，各是干什么的

`delegation/chains.json` 记了七条链：四条是本页开始就有的，三条是新的。

| 链 | 它展示什么 | 期望的缺口 |
|---|---|---|
| `two-hop-clean` | 代理把带支付的权限收窄成只读，再交给一个工具 | 无 |
| `three-hop-widened` | 第二跳把收到的权限放大之后再往下给 | `scope_widens` |
| `missing-delegator` | 有一跳没写是谁委托的 | `delegator_not_declared` |
| `dangling-authority` | 证据指向记录里不存在的授权 | `authority_not_resolvable` |
| `ai-to-ai-to-ai` | 代理 → 代理 → 代理，范围与时间层层收窄，且在自报的三跳上限之内 | 无 |
| `expires-widened` | 每一跳范围都收窄，但第二跳的到期时间比它自己的授权更晚 | `expires_widens` |
| `depth-beyond-limit` | 自称上限两跳，却一路跑到三跳 | `depth_exceeded` |

`ai-to-ai-to-ai` 就是回答“能不能测‘委托的委托’”的那一条：它是一条三跳链，而答案是一张缺口清单，不是一张证书。`expires-widened` 是“子代理活得比自己那张授权还久”，这正是只看范围的检查器会漏掉的失效方式。

每条链都写明“记录本身迫使我们发现什么”，`--check` 会重算并与写下的对照，不一致就失败——所以记录下来的期望值不会悄悄和检查器错开。

```
python delegation/chain_check.py --check      # 记录里的期望值仍与检查器一致
python delegation/chain_check.py --selftest   # 检查器还会咬人（21 项）
python delegation/chain_check.py --file 你的链.json
```

退出码三种，不能混为一谈：`0` 七项上未发现缺口，`2` 至少一项缺口，`3` 文件读不成链（什么都没判）。

## 带自己的链来

文件是一个带 `chains` 的 JSON 对象，每条链有 `id`、可选 `expect`、可选 `max_depth`，以及 `hops`。
一跳包含 `id`、`delegator`、`delegate`、`scope`（列表）、`authority`，可选 `follows`、`expires`（ISO 日期字符串）与 `evidence`。
不要求用我们的链——你带一条自己的来，同样拿回那七个缺口名。格式参照 `delegation/chains.json`。

## 如果你的链是用 AIP 的名字写的

`draft-prakash-aip` 描述的链有 `tools`、`domains`、`budget`、`expires`、`max_depth`。你不必先翻成我们的形状：用 `--aip` 直接喂进去，检查器会把工具与域转成范围条目，并按同一套规则看时间、深度和预算。

| AIP 字段 | 检查器做什么 | 不做什么 |
|---|---|---|
| `tools` | 变成范围里的 `tool:<名字>`；子列表不是父列表的子集就是 `scope_widens` | 不检查工具名是不是真表示那个意思 |
| `domains` | 变成 `domain:<名字>`；同一条子集规则 | 不判域语义、不做后缀匹配：`pay` 不等于 `payment` |
| 通配（`*`） | 只因为 `*` 不在父集合里才被抓到 | 写成 `all` 的通配、或“默认继承父域”，没有建模 |
| `budget` | `{currency, ceiling}`：上限升高、在声明了上限的父跳下缺失、或换币种，都出 `budget_widens` | 不做按工具分配、不看百分比、不换算币种 |
| `expires` | 与自有链相同的 `expires_widens` | 续期、撤销、时钟偏差都不建模 |
| `max_depth` | `depth_exceeded`；上限写成 `2` 或 `"2"` 都接受，因为从 YAML 或表单里抄来的数字常常是文本 | 只数跳，不数别的 |

`delegation/aip-example.json` 里有三条这样的链：`aip-clean`（工具与域都收窄、到期变短、同一币种内上限从 25000 降到 0）、`aip-domain-wildcard`（工具收窄，但第二跳把具体域换成 `*`）、`aip-budget-widened`（其余都在收窄，只有钱从 25000 涨到 40000）。

```
python delegation/chain_check.py --aip delegation/aip-example.json
python delegation/chain_check.py --aip delegation/aip-example.json --check
```

## 如果你要的是 JSON

`--json` 把同样七个缺口打成对象，供别的工具消费：

| 键 | 里面是什么 |
|---|---|
| `tool` | 字符串 `delegation/chain_check.py`，让消费方知道是谁答的 |
| `digest` | 对 `[[链 id, 缺口]]` 的 sha256，与文本输出里显示的是同一个值 |
| `chains` | 每条链：`id`、`hops`、`clean`、`findings`（每项 `{hop, finding}`） |
| `notes` | 每次都有：这次**没有比较**的东西——`empty_scope_entries`、`unreadable_expires`、`duplicate_hop_ids`、`budget_pairs_compared`、`budget_pairs_not_comparable`；用 `--aip` 时另有预算说明与 `budget_checked` |

两个性质是故意的：**没有时间戳**，所以字节稳定、消费方可以 diff；`--json` 即使有缺口也退 `0`，因为退出码是给人用来卡推送的。卡门请用 `--check`（不要用 `--json`）。

```
python delegation/chain_check.py --json --file 你的链.json > findings.json
```

若你的 CI 要在“范围被放大”时拒绝，卡的是缺口清单，不是 `--json` 的退出码：

```
python delegation/chain_check.py --file 你的链.json > findings.txt; test $? -eq 0
```

第二条才是今天诚实的门：退出 `0` 无缺口，`2` 至少一个，`3` 读不成链。`--json` 是给人读的，不是给门用的。

## 它不做什么

- 不判“这次委托是否合法”、谁负责、被委托方是不是它自称的那个主体。记录里所有主体都是标签，不是通过认证的一方。
- 不判范围子集在语义上是否正确：`["read"]` 是 `["read","pay"]` 的子集，靠的是字符串相同，不是比较过含义。
- 首跳授权接受**任意** URI scheme（`urn:`、`did:`、`doc:`、`https:`、`mailto:`……）：用哪个 scheme 不是我们说了算。
  像 `policy-clause-9.2` 这样的裸标签不接受，因为它和跳 id 长得一模一样。2026-12-02 之前只认四个前缀
  （`urn:`、`did:`、`org:`、`ext:`），于是政策文档的网页链接会被误报为不可解析；这一天把规则放宽了，这句就是披露。
- 跳 id 在同一条链里必须唯一。两跳都叫 `h1`，则所有 `authority: "h1"` 都指不清，第二跳算缺口，
  计数同时出现在文字输出与 `notes`（`duplicate_hop_ids`）里。2026-12-02 之前这样的记录被判为干净。
- 空格不算差别：范围里的 `" read "`、`follows` 后的 `"h1 "` 在比较前都去掉首尾空格，手写的记录不会因为一个空格被判放大。
  大小写**不**处理，因为 `READ` 与 `read` 可能是两个不同权限。空的范围条目会被丢掉并计数，不当成权力。
- 日期只按日历日读：`2027-03-31` 对 `2027-06-30` 是收窄；写不成日期的值无法证明收窄，于是报出来，不去猜。续期、撤销、时钟偏差仍然没有建模。
- 不替代人读链。七项都通过时，答案只是“这七项上未发现缺口”，这句话比“这条链是健全的”弱得多。
- 七条链都是我们造的，没有观察过任何真实企业部署；组织、代理、条款全是虚构，本页明说，不用“现场记录”暗示。

## AIP 的四个维度里，还差一个

`draft-prakash-aip` 沿四个维度收窄委托：工具、预算、域、时间。自 2026-12-02 起：
工具与域都进了检查（用 `tool:`/`domain:` 前缀当字符串集合比，`*` 因为不在父集合里而被抓），
时间有 `expires_widens`，深度有 `depth_exceeded`，预算有 `budget_widens`。四项里预算最薄：它只比
同一币种内的一个上限数字，所以按工具分配的预算、百分比、以及两跳币种不同，都记为**无法比较**，不改变任何缺口。

还有一处必须说清：域是“字符串集合”，不是域。`pay` 与 `payment` 在这里毫无关系；
写成 `all` 的通配、或“默认继承父域的域”，都抓不到。说“我们测了 AIP”仍然是假的；
说“四个维度里我们测了三个，其中两个只按字符串”才是代码在做的事。
