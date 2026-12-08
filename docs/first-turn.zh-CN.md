# 五分钟，三扇门

这一页不是讲这个台子有多好，而是讲"成为第一个不是作者的人"要付多少代价。这个仓里其它东西都已经够完整了，现在唯一稀缺的是有人来表示不同意——所以这里把代价，以及之后会发生什么，写得清清楚楚。

挑一扇门。每扇都是一条命令，每扇都会挪动 [GLOBAL.md](../GLOBAL.md) 上从第一轮就停在原处的一行。

## 第一扇门——说某一行是错的（约 5 分钟）

```bash
cp dispute/TEMPLATE.txt my-note.txt
# 用纯文本填八行；不写 JSON，不算摘要，不用手工哈希任何东西
python dispute/from_note.py my-note.txt          # 先给你看它会提交的那一行
python dispute/from_note.py my-note.txt --append # 或者直接提交
```

你不用算 sha256。转换器会替你哈希每一个证据文件、查你点到的每条规则的现行摘要、把报告和它的签名配对，然后交给登记册一直在用的那个检查器。哪里不对，它就用你的话点出是哪一行。

**之后会发生什么：** `dispute/disputes.jsonl` 不再是空的。模块 80 不再是一个"没有例子的机制"。[GLOBAL.md](../GLOBAL.md) 第 4.10 行背后多了一个读者；如果你填 `answer: answered`，那就是这个项目历史上第一条**被答复**而不是被沉默关掉的分歧。

## 第二扇门——给你自己的验证签名（有 Python 的话约 5 分钟）

```bash
python verify/verify.py --sign ~/mykey.pem \
  --report reports/ORB-REPORT-0001.json \
  --verdict confirms \
  --name "你的名字" --affiliation "unaffiliated" \
  --on 2026-12-08 \
  --scope "对着 git 的树重算了清单，对着清单字节重算了账本"
```

你需要 `cryptography` 和一把 Ed25519 钥匙（`openssl genpkey -algorithm ed25519 -out mykey.pem` 就能生成）。命令只打印一行 JSON，别的什么都不离开你的机器。把那一行和你的公钥发过来。

**之后会发生什么：** `verify/keys.json` 里有了第一把钥匙，`verify/verifications.jsonl` 里有了第一行。第 2.5 行从此不再是"登记册是空的"。而且——这一点是关键——给报告签名的钥匙会被按指纹拒收，所以**你那行不可能由我产出**：这会是本仓第一件我造不出来的证据。

## 第三扇门——不靠我们，自己验一份报告（约 5 分钟，不需要任何信任）

```bash
python offline_verifier/verify.py --report reports/ORB-REPORT-0001.json \
  --signature reports/ORB-REPORT-0001.json.sig \
  --key trust/keys/report-signing-2026.pub.pem
```

它在无网络、不回连我任何东西的情况下重算签名和内部算术。如果它不同意，走第一扇门说出来。

**之后会发生什么：** 树里什么都不变——这正是重点。第 2.8 行问的是"一个机构能不能自己复检"；答案只有在**不是我**的人已经做过一次之后才会变成"能"。

## 为了"更容易"我不会做的事

- **我不会替你签。** 第二扇门之所以是这个形状，是因为作者钥匙签出的验证会被检查器按指纹拒收。没有开关能关掉它。
- **我不会预填一条争议。** 模板里是占位文字，转换器会照原样拒收——"你的名字"不是名字，占位的主张也太短。
- **我不会把干跑说成验证。** 如果是我自己的脚本跑了第一或第二扇门，记录会写明：同一操作者，不是外部方。这条界限写在 [docs/verify.md](verify.md) 和 `known_limitations.md` 里，不放在脚注。

## 为什么值得你花五分钟

因为这个仓里现在每一个数字都只有一个作者。站数、冻结、归档、签名——全是我对自己工作的主张，由我写的代码检查。这本身有价值：一个能被机械拒收的主张，胜过不能被拒收的主张。但它要变成关于世界的事实，得有外面的人确认或打破它；而现在，**两种结果都是进步**。

This page is a translation of [docs/first-turn.md](first-turn.md).