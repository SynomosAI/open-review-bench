# 一半的规则从没被跑到过

`uc30/check_uc30.py` 定义了三十七个原因码。夹具集六十六行，每一站都绿。数一下"有多少码真有夹具走到过"，答案是十九个。

十八个码——接近规则集的一半——没有任何夹具。一条没人走进去的规则，可以被改名、被反转、被删掉，而所有检查照样绿，因为套件里没有任何东西靠近它。夹具站看不见这件事：它把检查器和 `EXPECTED.json` 比一遍，而一个在两边都不出现的码，在两边都是隐形的。

## 三站，三个问题

| 站 | 问的是 | 没问的是 |
|---|---|---|
| uc30 fixtures | 检查器还和那些行一致吗？ | 每个规则有没有一行 |
| expectation basis | 每行是否绑在产生它的那一行代码上？ | 那一行到底有没有被走到 |
| reason reach | 有没有夹具真的走进每个码？ | 那一行的判断对不对 |

每一站的盲区正好是下一站的问题。这个次序本身就是这一轮的发现，比任何单个数字都重要。

## 数字，与十五个夹具

`uc30/tools/code_reach.py` 从检查器抽出码集合、从 `EXPECTED.json` 抽出已触达集合，把差集写进 `uc30/fixtures/reason-coverage.json`。`--check` 在"曾有夹具的码丢了夹具"时失败；`--strict` 只要还有码未触达就退出 3——目标说清楚，但不假装达到。

随后派生出十五个夹具，每个都只离一份已有记录一处编辑：

| 夹具 | 编辑 | 码 |
|---|---|---|
| fx_batch_root_absent | 删 `batch.root` | BATCH_ROOT_ABSENT |
| fx_batch_root_mismatch | root 换成 64 个 0 | BATCH_ROOT_MISMATCH |
| fx_order_unstated | 全部删掉 `produced_at` | ORDER_UNSTATED |
| fx_lifecycle_absent | 删 `lifecycle` | LIFECYCLE_ABSENT |
| fx_kind_not_in_taxonomy | 一个 `kind` 改成 `not-a-kind` | KIND_NOT_IN_TAXONOMY |
| fx_inclusion_proof_invalid | 首个 proof 元素归零 | INCLUSION_PROOF_INVALID |
| fx_claim_too_thin | 一条 claim 改成 `x` | CLAIM_TOO_THIN |
| fx_lifecycle_na_unreasoned | `lifecycle.why` 清空 | LIFECYCLE_NOT_APPLICABLE_UNREASONED |
| fx_consistency_unstated | `batch.prev` 设为 `{}` | CONSISTENCY_UNSTATED |
| fx_consistency_invalid | prev root 设为 `abc` | CONSISTENCY_INVALID |
| fx_structure_invalid | 删 `batch` | STRUCTURE_INVALID |
| fx_sth_unverifiable | prev 里放空 `sth` | STH_UNVERIFIABLE |
| fx_sth_mismatch | 头部声称多一个叶子 | STH_MISMATCH |
| fx_predecessor_digest_missing | 删 digest | PREDECESSOR_DIGEST_MISSING |
| fx_predecessor_digest_malformed | digest 设为 `abc` | PREDECESSOR_DIGEST_MALFORMED |

触达从 37 个里的 19 个变成 **37 个里的 34 个**，`EXPECTED.json` 从 66 行变成 81 行。每个新行都带 `basis`，所以更早那一站也覆盖它们。

## 剩下三个，各有各的原因

- **STH_INVALID** 与 **STH_KEY_ID_MISMATCH** 需要一个用 `--sth-key` 提供的信任密钥。没有密钥时，判定按设计走 `STH_UNVERIFIABLE` 分支——这不是缺了一个测试，而是这次运行没有那个输入就到不了。要给它们造夹具，就得随包发一把我们生成、然后我们又信任的钥匙，而那恰好是外人无法检验的东西。
- **EVIDENCE_TYPE_UNBOUND** 可达但未构造：需要一份记录，其 stage 要求指向一个"声明了无类型"的条目，现有 lifecycle 记录还没有这个形状。补它不是改一处，而是写一份新的 lifecycle 记录——比上面十五个都费事，且确实没做。

## 新夹具弄坏了什么，以及这说明了什么

第一次推送在 `uc30/tools/metamorphic.py` 里红了——一个绿了几周的检查。它遍历 `fixtures/` 里每个 `.json`，施加六种"不该改变判定"的变换。它假定每条记录都有 `batch`，于是 `fx_structure_invalid`（一条专门因为载体坏而存在的记录）抛出 `KeyError`，把整次运行带下去。

由此暴露两个缺陷，都比这一轮旧：

- 元测试里没有"载体无效的记录"这个概念。现在先查 `structure()`，跳过并打印跳过了几条，于是畸形夹具变多也一直可见。
- "重命名 item id 不改变判定"这条关系会重建整棵树，因为 id 是叶子哈希的一部分。这个重建恰好修好了四个"缺陷就是那棵树"的夹具——缺 root、错 root、坏 proof、不承接前一批。对它们这条关系不可能成立，现在列为例外，并把这句话打在计数旁边。叫它"豁免"是诚实的说法：变换把被测的东西拿掉了。

它还发现基线文件被当成了夹具：`fx()` 取的是除 `EXPECTED.json` 外的所有 `.json`，于是 `reason-coverage.json` 被当作畸形记录变换。现在只取 `fx_*.json`。

在一条"载体故意坏"的夹具出现之前，这些一个都看不见。这是同一个教训高一层：规则的覆盖，不是检查规则的那些工具的覆盖。

## 这不证明什么

"触达"只是一个分支被跑过，仅此而已。十五个一处编辑的夹具证明守卫会在它们被造出来的那个输入上触发；它们不证明边界放对了地方，而放错的边界和放对的边界一样容易被触达。这个数字衡量的是暴露面，不是正确性——适用于回执的那句话，在这里低一层同样适用。

## 在哪里跑

`acceptance.py` 的第二十七站，位于 "expectation basis" 之后。由要求 R24 约束；因为电池变了，R21 重新签。单独跑：`python uc30/tools/code_reach.py --check`；`--strict` 显示还差什么。

## 钥匙后面那两个，是被专门走到的

上一轮的数字停在 34，留给剩下三个码的说明是：其中两个需要 `--sth-key`，无钥匙时不可达。这话是真的，也是借口——没有钥匙时判定器走 `STH_UNVERIFIABLE` 这一支，那两个真正要命的守卫一次都没被执行过。未执行的守卫，是有名字的猜测。

障碍确实存在。夹具要自带一把钥匙，而这把钥匙是本仓生成又自己信任的，读者无法检验——正是本仓在别处反对的那件事。

`uc30/tools/sth_cases.py` 绕开这个矛盾而不假装解决它：在临时目录生成一次性 Ed25519 密钥，对一份真实夹具签出树头，然后向同一个判定器问四个问题。

| 输入 | 判定 | 原因码 |
|---|---|---|
| 对正确树的正确签名 | PASS | — |
| 改掉一个签名字符 | FAIL | `STH_INVALID` |
| 签名有效但 `key_id` 指向别的钥 | FAIL | `STH_KEY_ID_MISMATCH` |
| 不给任何受信密钥 | NOT EVALUABLE | `STH_UNVERIFIABLE` |

密钥从不落进仓库。提交的是工具本身，以及"这四个答案出自它"这个主张，任何人可以重新生成一把钥再看同样的四行。第一行和另外三行同样重要：一个把什么都拒掉的守卫，和一个把什么都放过的守卫一样错。

`code_reach.py` 现在把它们与夹具分开计数——`34 有夹具`、`2 仅凭钥匙`、`1 两者皆无`——基线不允许某个仅凭钥匙可达的码悄悄掉出去。分开计是故意的：夹具每次检查都跑，凭钥匙的工具只在造钥时才跑，合成一个数就把这个差别藏起来了。

剩下的是 `EVIDENCE_TYPE_UNBOUND`。它靠记录可达，不靠钥匙：lifecycle 得声明一个证据项的类型，而没有任何必需动作去绑它。这要新写一份记录，不是改一行，没有写。

## 最后那个，原来只差一个字段

上一节写的是 `EVIDENCE_TYPE_UNBOUND`"要新写一份记录，不是改一行"。它只差一行：`declared_type` 是独立字段。从某个证据项里删掉它，`kind` 原样保留，于是分类法检查过、范围检查过，到阶段检查时发现有个要求指向一个不声明类型的项。`fx_lc_type_unbound` 就是这一处编辑。

我读的时候把 `kind` 当成了判定对象：分类法检查看 `kind`，阶段检查看 `declared_type`。两个字段、两个码，这个猜测花掉了一轮。这正是本仓要抓的那种错，只是高了一层——关于代码做什么的主张，没有跑就下了。

现在的数是 **35 有夹具、2 凭钥匙、0 皆无**，`code_reach.py --strict` 退出 0：每个原因码都有一条会执行它的路。这条线到此为止，不是问题到此为止——见上文"这个不证明什么"。

## 每个码要求你做什么

走到一个码只是前半程；后半程是读者知道该改什么。`docs/remedies.md` 每个码一句话，中英各一，由 `uc30/tools/remedies.py --render` 从 `uc30/remedies.json` 生成；某个码缺这句话时，第二十八站会红。
