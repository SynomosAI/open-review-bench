# 陌生人的一次运行

这个仓库对自己有若干说法。真正要紧的是与代码无关的人能够重算的那几条。这个目录就是那件事的全部，篇幅刻意写短。

## 你需要什么

- `git`
- python 3.9 或更新，别的都不需要（不用 pip 装任何东西）

## 怎么做

```
git clone -c core.autocrlf=false https://github.com/SynomosAI/open-review-bench.git orb
cd orb
python3 kit/stranger_check.py --repo . \
    --who "你的姓名" --where "你的单位、城市" --out receipt.json
```

在 Windows 上 `core.autocrlf=false` 不是可选项。仓库的指纹取的是 git 存储的字节，不是 Windows 检出时改写过的字节；用默认设置，一棵好树会看起来有十四个文件被改过，那是换行符，不是谎。如果已经克隆了才发现，在克隆里执行 `git config core.autocrlf false` 再跑检查。

一分钟以内，只写一个文件：`receipt.json`。它还会做一次你没要求的联网：如果你只克隆了一个
提交、而清单点名的正是它的前一个，它会向 `origin` 多要两个提交——否则那道「树是否等于提交
的树」会因为你克隆得浅而红，而那与仓库无关。它会把这件事打印出来。

## 它检查什么

它从字节重算仓库关于自己的四件事：

1. `publish/inventory.json` 写明了某个提交、某个版本、某个文件数。
2. 那个提交的树在你的克隆里，且**每一条**清单条目都等于该树在该路径上的 blob id——逐文件比，不是数个数。
3. `publish/ledger.jsonl` 最后一行与这份清单的字节（sha256）、版本、提交、文件数一致。正是这一行让版本号不至于成为装饰。
4. 那个提交里每个 `.py` 都能解析。

然后它在你克隆里跑仓库自己的四条检查，逐条打印退出码：`publish_parity.py --check`、`publish/manifest.py --check`、`claims/claims.py --check`、`stations/ledger.py --check`。

## 它不做什么

- 它不判断这些说法**对不对**，只判断这棵树与自己是否自洽。脚本能做的只有这一层，读的权利在你。
- 它不相信任何文档对自己给出的摘要；它打印的每个数字都是重算的。
- 它不改克隆里的任何东西，也不把任何东西发出去。

## 为什么这不是脚本在跟自己点头

如果它拿清单和清单比，那就会是。它不是：每条条目都与 `git ls-tree <提交>` 比，而提交号是对整棵树的哈希。一份关于某个文件说了谎的清单，只能指出另一个提交，而那个提交不是你检出的这个——`git cat-file` 会说看不见，检查就是红的。它跳过的两个 `.py` 名字也不是悄悄跳过：名字打在屏幕上，每一个都在你手里这棵克隆的 `publish_parity.py` 里带着一行理由。

## 回传什么

原样回传 `receipt.json`。里面带着 `who`、`where`、`when`、`artefact`、`sha256`，以及 `R-<sha 前 12 位>` 的编号；这正是 `claims/outside_receipts.jsonl` 要的字段，所以归档时不必改你签过的东西。

如果有一项是红的，那是对本仓库的发现，不是你的失败。把看到的样子发回来，附上失败那行，维护者修好后会再请你跑。
