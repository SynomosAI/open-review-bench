# 描述自己的那个清单，以及它现在还挡不住的三件事

每一份公开清单都有一句它写不诚实的句子：关于它自己的那句。列出仓库发布了什么的文件，也必须
列出它自己；一旦它这么做，它需要写下的那个 blob 号就变了。这一页记录本仓库怎么解决这个问题，
TUF、in-toto/SLSA、Sigstore 各是怎么解决的，以及它们挡住、而本仓库还没挡住的那两个攻击。

English: [publish-chain.md](publish-chain.md)

## 一、这里查了什么

`publish/inventory.json` 存着每个已发布文件的一个 git blob 号，外加这些号读自哪个提交。它背后有
三道检查：

- **`publish_parity.py --check`**：工作树里每个文件仍然哈希到清单写的那个 blob，静默改动在发布
  之前就被抓住。
- **`publish/tarball_check.py --check`**：把清单和 GitHub 在那个提交上**自己服务出来的东西**逐文件
  比对。这是唯一一道不信我们的检查——tarball 端点不要令牌，也不知道这个项目是什么。
- **`publish/tarball_check.py --check-chain`**：清单带一个逐次加一的 `version` 和一个指向上一次字节的
  `previous`。留了昨天那份的读者能看出眼前这份是不是更晚；检查会拒绝一个指针指向 git 在该提交上
  并不持有的字节的文件。

自指问题是**用规则**解掉的，不是靠人小心：`publish/inventory.json` 自己那一行必须是**那个提交
服务出来的** blob，也就是这次编辑之前的那一版，永远不是磁盘上这一版。`--fill-self` 会从提交里把
这一行写回去，不需要任何人手抄哈希。这条规则出现之前，一次手改 `commit` 字段恰好造出一个错路径，
检查把它的名字点了出来。

还有一条是撞出来的，写在这里因为它已经花了三次红：本仓库是走 REST API 发布的，接口会盖上它自己的
提交者时间，因此返回的提交号和本地那一份从来不一样。一个按提交号判的 `previous` 指针，也就只能在
造它的那台机器上验得过。现在检查改按**blob** 判——blob 是字节的函数，在哪台机器上都一样——提交号
对不上只打印一行提示：

```
NOTE 1f50604 names commit 01ae3a3 for bytes this copy holds at cf0bfb5; the blob matches, the id is the host's
```

回滚仍然被拒：版本不逐次加一、或指针的 blob 不是上一步那个文件，都判红。不再声称的是「发布主机的
提交号等于本项目的提交号」。

## 二、TUF 做了什么，以及为什么它是正确的对照物

TUF 是本仓库对标的那套系统，因为它是唯一把**元数据本身**当作被攻击对象的体系，而不只盯着产物。
它的规范列了自己必须活下来的攻击，其中四种都冲着清单来：回滚、无限冻结、拼装（mix-and-match）、
快进（TUF 规范 v1.0.32，「针对具体攻击的目标」一节）。

它靠角色和数字活下来。root 规定密钥；targets 列文件；snapshot 列每个 targets 文件的版本；
timestamp 指向 snapshot 并带哈希与版本，且频繁重签。客户端拒绝比自己已信任的更旧的 timestamp
——这就是回滚规则；拒绝过期元数据——这就是冻结规则
（[TUF 规范 v1.0.32](https://theupdateframework.io/specification/v1.0.32/)；
[Uptane 1.2.0 §5.4](https://uptane.org/docs/1.2.0/standard/uptane-standard)）。

按这条轴对照：

| | TUF | in-toto / SLSA | Sigstore bundle | 本仓库 |
|---|---|---|---|---|
| 清单描述文件 | 有（targets） | 有（subject 摘要） | 有 | 有（每路径一个 blob 号） |
| 清单描述自己 | 有（snapshot + timestamp） | 无 | 靠日志条目，非自指 | 有，按「服务出来的那一版」规则 |
| 拒绝回滚 | 有（版本必须增） | 无 | 无 | **部分**——version + `previous`，由 git 历史检查 |
| 指针按内容判、不按主机提交号判 | 不适用（没有主机提交号） | 有（摘要） | 有（摘要） | 有——blob 决定，提交号只做提示 |
| 拒绝冻结 | 有（过期时间 + 固定起始时刻） | 无 | 无（日志窗口很短） | **无** |
| 阈值 / 密钥分离 | 有（角色阈值） | 有签名，阈值可选 | 有（OIDC 身份） | **无**——信任根是 git 与 GitHub |

## 三、本仓库落后在哪，用我们自己的话说

- **没有过期时间。** 这里没有任何一句说「这份清单过期了」。一份被永久供着的旧副本会通过本仓库
  的每一道检查，这正是 TUF 的无限冻结。`version` 字段让陈旧对一个留了旧副本的读者**可见**，但它
  不能让工具**检出**它。
- **清单上没有我们自己的签名。** 它的完整性建立在 git blob 号，以及 GitHub 的 tree 与 tarball
  端点上。那是一个真实的第三方，但它不是本项目持有的密钥。
- **没有阈值。** 一次提交就能改清单。TUF 把这份权力拆成四个角色，理由正是这个。

这三条写在这里，而不是留给读者自己发现，因为一页只列「系统做了什么」的文档，是一页无法被对照
检查的文档。

## 四、怎么把上面全部复跑

```
python3 publish_parity.py --check
python3 publish/tarball_check.py --selftest
python3 publish/tarball_check.py --check --git
python3 publish/tarball_check.py --check-chain
```

`--check-chain` 需要历史；在浅克隆里它会打印自己看见了多少个带编号的版本，并说明更短的链不算通过。
