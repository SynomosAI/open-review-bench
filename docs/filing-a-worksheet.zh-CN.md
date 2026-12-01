# 填一张工作表（中文页）

English: [filing-a-worksheet.md](filing-a-worksheet.md) · [machine translation](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/docs/filing-a-worksheet.md?_x_tr_sl=en&_x_tr_tl=zh-CN)

`interop/worksheet.json` 有十二行。每行一条公开文本的要求（ITU-T X.1254、W3C VC 2.0、DID Core、
RFC 9943），写着我们的判词，旁边留一格给你。这是本仓唯一"请外人写下一句话"的地方，
所以把话说清楚。

## 你要做的

1. 打开 `interop/worksheet.json`；先读 `interop-report.md`，行号一致。
2. 每行填 `your_verdict`：`covered` / `analogous` / `absent` / `no view`。`no view` 是
   "我读了，我不判"，会单独计数。
3. 不同意我们就在 `your_note` 写你看的是什么，`your_evidence` 放链接或文件名。
4. 填 `filer.name`（真名或字面 `anonymous`）和 `filer.date`（YYYY-MM-DD）。
5. 先 `--dry-run`，再正式跑，然后提一个 PR 把新行加进 `interop/filed.jsonl`。

## 会被拒的

一行都没填的空表；四种判词以外的词；缺行或多行；没名字也没写 anonymous；没日期；
超过 1 MiB 或不是 JSON；同样字节交两次（sha256 就是身份，重复只记一行）。

## 那一行代表什么

带摘要、声明的姓名与单位、日期、填了几行、几行 no view、每条分歧写成 `行: 你 X / 我们 Y`。

它代表：**这份内容在这个日期、这个摘要下被提交到了本仓。**

它不代表：填的人存在、填的人与本项目无关、任何一条判词是对的、有人读过它。
姓名是填的人自己写的，我们没有任何办法核实。

填表不是评审。把提交当成评审，就等于把我们想避开的那个东西重新建起来。

## 现状

`interop/filed.jsonl` 是空的。零份提交，零条外部判词。本仓每一个期望值都是同一只手写的；
那个文件的第一行，会是这里第一条由陌生人写下的东西。在它出现之前，对本项目最诚实的说法是
**"我们自己的记录，不是被评审过的记录"**。
