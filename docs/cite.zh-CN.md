# 引用什么，以及这条引用能被什么校验

`GLOBAL.md` 研究表第 4 行原本是 `not yet`，旁边四个词：*没有 DOI，也没有外部锚点*。这两句都是真的，而这里只能修其中一半。

DOI 需要一个这个台架没有账号的注册。写一个 `doi: 10.5281/zenodo.0000000` 很容易，让读者点一下才发现是假的也很容易。这个仓库里没有那个字符串。

外部锚点不需要别的，只需要一个第三方愿意说一句*这些字节在某个时刻存在过*——而时间戳机构对一串哈希就能说这句话，它既不知道也不关心这串哈希是什么。所以这一轮取了一个。

## 锚点

`cite/anchor/ORB-REPORT-0001.tsr` 是 **DigiCert 时间戳机构** 对 `reports/ORB-REPORT-0001.json` 的 sha256 签发的 RFC 3161 时间戳令牌：

- 摘要 `78d84c424e3f6698…`，报告 22,913 字节
- 机构应答时间 **2026-12-08T19:05:25Z**
- 令牌 5,996 字节，按字节保存，sha256 `622d21626761…`
- 请求是在本机手写的——版本 1、报告的 sha256 messageImprint、`certReq` 为真——POST 到 `http://timestamp.digicert.com`

校验了什么、没校验什么，写在 `cite/anchor/ORB-REPORT-0001.anchor.json` 里，而不是靠暗示：

- **已校验**：摘要出现在令牌字节里，所述时间出现在令牌字节里，磁盘上的令牌哈希等于记录里的哈希。也就是说：令牌针对的是*这些*字节，带的是*那个*时间。
- **已校验，且是 0.20.0 新增**：机构自己的签名。`cite/chain.py` 把一个 `TimeStampResp` 打开，取出 `TSTInfo`，核对 `messageImprint` 是否等于报告摘要，核对签名属性里的 `contentType` 是 `TSTInfo`、`messageDigest` 是对被封装 `TSTInfo` 的摘要，然后把签名属性按 `SET` 重新打标签（保留原长度字节）后用令牌里的证书验签，再沿令牌内的中间证书走到 `cite/anchor/ca/` 里固定的根，逐级核签名与有效期（以令牌的 `genTime` 为准），并要求叶子证书的扩展密钥用途**只有** `timeStamping`。记录现在是 `signature_verified: true`，旁边写着校验人、校验命令、签名者指纹、EKU 和根指纹。
- 取时间戳的机器没有 `openssl`，所以这条链是本树自己的 DER 与 RSA 计算，不是调库。`python cite/chain.py --verify` 可以重走；`--write` 在走不通时拒绝写任何东西；`--check` 拒绝：记录里点名了链没走到的根、点名了令牌不是用它签的签名者、声称校验却没给命令、或与它自己声称的那次走链相矛盾。

仍然没有建立的：这个根是不是全世界都认的那一个（它是本树固定的那个，指纹写在这里，读者可以拿着指纹不同意），以及机构的钟准不准。

没人走过签名的令牌，是"外部某方作过答"的记录；走过签名、并且对着一个你能看见的根走完的令牌，才是证据——关于一个时间的证据，不是关于一个真相的证据。

## 引用

`cite/cite.json` 是唯一来源。`CITATION.cff` 由它渲染，格式为 Citation File Format 1.2.0：格式要求的键（`cff-version`、`message`、`title`、`authors` 里的 `family-names`/`given-names`）都在，再加上让它在这里可被校验的几个：`version`、`date-released`、`license`、`repository-code`、`doi`。

读者真正会复制的那一行：

> Zhao, Steven (2026). Open Review Bench: a bench that checks its own claims (version 0.19.0), commit 87ff4f4, report digest sha256:18e002d8b4e2bbb4, timestamped by the DigiCert Timestamp Authority at 2026-12-08T19:05:25Z. https://github.com/SynomosAI/open-review-bench

里面有一样东西，拿到归档的人都能核：commit 是报告被测试的那个 commit，摘要就是报告自己的摘要，时间就在令牌里。

## 检查器拒绝什么

- 没有标题、作者、版本、日期、许可证、仓库地址的引用。
- 只有姓没有名、或只有名没有姓的作者。
- 许可证与 `LICENSE` 首行不一致。
- 没有 commit，或 commit 不是树里报告所写的那个。
- 报告在取锚点之后变过——那锚点就是对另一批字节的时间戳了。
- 令牌缺失、字节哈希与记录不符、长度与记录不符。
- 记录的摘要没有出现在令牌里，或记录的时间没有出现在令牌里。
- 时间落在未来。
- 写了 `signature_verified: true` 却没写校验人和命令。
- 带 DOI 却没有注册信息。
- "如何引用"那一行没带版本或摘要前缀，复制出去就无法核对。
- 磁盘上的 `CITATION.cff` 与 `cite.json` 渲染出来的不一致。

`--selftest` 15/15：每条拒收一个用例，另加树里现在这一份，以及一个报告并不认的 commit。

## 做不到什么

它不能让任何人引用这个台架。它不能证明时间戳机构可信——它证明的是*有*机构作过答，并写明是哪一家。它不能替代会场要求的 DOI：要求 DOI 的会场不会接受 RFC 3161 令牌，那种场合诚实的回答是"这个台架没有 DOI"，而不是造一个字符串。它也拦不住报告下一轮变化：一旦变了，锚点就过期，`--check` 会说出来，然后对新字节重新取一次时间戳。

## 复现

```
python cite/cite.py --status
python cite/cite.py --anchor      # 唯一需要联网的一步
python cite/cite.py --render
python cite/cite.py --check
python cite/cite.py --selftest
openssl ts -verify -in cite/anchor/ORB-REPORT-0001.tsr -data reports/ORB-REPORT-0001.json -CAfile <digicert-tsa-chain.pem>
```

英文页：[cite.md](cite.md)。