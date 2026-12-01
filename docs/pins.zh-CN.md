# 五份被 pin 的文本：外人怎么拿到我们核对的那几个字节

`acceptance.py` 有一站专门核对五份公开理论文本的指纹。这些文本放在 `_remote/`，而该目录在
`.gitignore` 里，所以新克隆下来的人手里没有它们，这一站对外人只打印 `SKIP`。这是真缺陷：
只有操作者能跑的站，不构成证据。

`pins_fetch.py` 把它补上，而且不再把文本二次提交进仓。`remote-pins.json` 为每份文本记下三项：
公开仓、仓内路径、以及我们核对的那串字节的 sha256。

| 文本 | 在 `zhaoxinghua09-cell/lgd-theory` 里的路径 | sha256（前 16 位） |
|---|---|---|
| `SPEC.md` | `SPEC.md` | `12be5470f34d89e6` |
| `A3.md` | `docs/theories/A3-Three-Laws-of-AI-Making-v1.0.md` | `4c7b3a41590e0f51` |
| `DOCTRINE-EN.md` | `docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md` | `4304448321fbd20e` |
| `DOCTRINE.md` | `docs/LGD-Lifecycle-Governance-Doctrine-v1.0.md` | `c838f183fdab690a` |
| `XCGS.md` | `docs/theories/XCGS-Governance-Safety-Framework-v1.0.md` | `2906cd05f68fd55b` |

```
python pins_fetch.py --check     # 只验清单形状，不联网（CI 跑的就是这个）
python pins_fetch.py --fetch     # 下载进 _remote/，字节对不上就拒绝
python pins_fetch.py --verify    # 把盘上的文件和记录的指纹逐一比对
python pins_fetch.py --selftest  # 8 项，其中 7 项必须被拒
```

`--fetch` 不会覆盖字节已匹配的文件，也拒绝哈希不匹配的下载：上游变了会被报出来，不会被悄悄吸收。

## 实测：在一个不是我们建的副本里

2026-12-01，从 `https://codeload.github.com/SynomosAI/open-review-bench/zip/refs/heads/main`
拉 zip，解压到临时目录，就地跑：

```
取回前：21 of 22 stations passed, 1 skipped (local-only inputs), 0 failed
python pins_fetch.py --fetch
        5 downloaded, 0 already present, 0 refused
取回后：22 of 22 stations passed
```

也就是说，验收里最后一个 `SKIP` 现在是一条命令的事，不再是永久的洞。

这里的"外人"指的是**一份不是在本机生成的仓库副本**。操作者仍然是我们。就文件布局而言这是一个
自造的"外人"，本页不把它称作独立验证。

## 这一页不证明什么

- 不证明上游文件现在说的还是原来的话——指纹抓的是"变了"，匹配只说明字节就是当初 pin 的那几个，
  不说明它们是对的；
- 不证明真有外人会去跑——至今没有任何外部的人在这里跑过任何东西，`interop/filed.jsonl` 的计数
  仍然是零；
- 不证明你读到这一页的地方有网络——`--check` 和 `--verify` 可离线，`--fetch` 不行。
