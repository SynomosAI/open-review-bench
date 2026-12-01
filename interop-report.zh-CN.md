# 互操作对照表（中文页）

English: [interop-report.md](interop-report.md) · [machine translation](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/interop-report.md?_x_tr_sl=en&_x_tr_tl=zh-CN)

本页只是入口与要点，逐条内容以英文页为准——英文页是程序生成并逐行校验的，本页不是。

## 这张表是什么

十二行。每行取一条公开文本里的要求（ITU-T X.1254、W3C VC 2.0、W3C DID Core、IETF RFC 9943），
写明我们做到哪一步：

- `covered` 3 行：这一条我们做了，做法可以对着文件核；
- `analogous` 6 行：形状相似，不是等价，也没有跑过任何一致性测试套件；
- `absent` 3 行：我们根本不做这件事，并且在报告的"这不证明什么"一段里逐条列出。

引用是引用，不是背书。表中点名的任何一个组织都没有看过这个仓。

## 十九个字段落在哪个阶段

ITU-T X.1254 把保证分成三段：注册、凭据管理、实体认证。我们的十九张卡全部落在其中一段
（6 / 6 / 7），映射在 `interop/phase-map.json`，程序会拒绝一张没有阶段的卡。

## 理论上的差别，一句话

标准给的是一个等级数字；我们给的是一个缺失字段的名字。数字会盖住哪一段短，名字不会。

## 我们不主张什么

不对 VC 2.0、DID Core、X.1254、RFC 9943 主张"符合"。不给等级、不给分数、不给通过、不给批准。
不比 Adelard ASCE、OpenCert、NOR-STA、gsn2x、OpenEval、ReviewBench、Vals、MLPerf 更强——
逐环节的差距写在 `COMPETITORS.md`。也不是独立评审：夹具、期望值和映射行都由同一只手写成，
在第三方真跑一次之前，它只是我们自己的记录。详见 [docs/theory-advantage.md](docs/theory-advantage.md)。
