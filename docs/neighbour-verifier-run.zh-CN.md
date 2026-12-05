# 装了他们的验证器，跑了一遍

2026-12-06 记录。`docs/first-neighbour-run.md` 判的是邻居写的四句话；这一页是下一步：把邻居自己的代码从 PyPI 下下来、解开、跑起来、写下来。这一页记的是"这个包需要什么、它做了什么"，不是"它验过的回执好不好"。

## 下载了什么

```
python -m pip download allowly-receipt-format==5.1.0 --no-deps -d .
```

| 项 | 值 |
| -- | -- |
| 文件 | `allowly_receipt_format-5.1.0-py3-none-any.whl` |
| 字节 | 36,346 |
| sha256 | `a8488f7c53d200ebbfa3f556f64ec84c6b5d136d520a42f4599b844db31dfd16` |
| 许可 | Apache-2.0 |
| 声明源码 | `github.com/Allowly-AI/allowly-receipt-format`（规范在 `tree/main/spec`） |
| 运行依赖 | `PyJWT[crypto]`、`cryptography>=50.0.2`、`rfc8785` |

这个摘要与 2026-11-03 记在 `docs/adjacent-works.md` 里的那个一致。今天服务器给的文件，逐字节就是当时钉指纹的那一个。

## 里面是什么

七个模块：`verifier.py`（50,344 字节，最大）、`policy.py`、`seal.py`、`evidence.py`、`__init__.py`，加元数据。两个命令行入口：

```
allowly-receipt-verify   = allowly_receipt_format.verifier:main
allowly-policy-replay    = allowly_receipt_format.policy:main
```

**包里没有签名函数。** `seal.py` 只暴露 `hash_seal_json`、`hash_seal_value`、`verify_seal_json`、`verify_seal_value`——是哈希和验证，不是签发。它自己的元数据写得很清楚："Reference Python verifier for the Allowly Receipt Format"——参考**验证器**，不是生产端的参考实现。

对想用它来核对我们这种检查方式的人，结论是直接的：**这个包不能生成一份合法回执，也不随包提供样例回执。** 没有 Allowly 给的 workspace id 和一份真回执，就没有端到端的路径。这是关于这个包的事实，不是对它的批评——一个能顺手签发回执的验证器，会是更糟的验证器。

## 验一次需要什么

从它自己的命令行用法读出来的：

```
verifier.py --workspace-id WORKSPACE_ID --trusted-key-fingerprint sha256:HEX
            [--export FILE] [--authorization-id ID] [--checkpoint-evidence FILE] [paths ...]
```

- `--workspace-id`（必填）
- 至少一个 `--trusted-key-fingerprint`，格式是 `sha256:` 加 64 位小写十六进制，算在解码后的 32 字节 Ed25519 公钥上（必填；轮换钥匙要重复给这个参数）
- 一份回执（`receipt.json`）或一个导出（`chain.jsonl`、`chain.jsonl.gz`）
- 一份 `keys.json`：一个带非空 `workspace_id` 和 `keys` 数组的对象

退出码它写明了：0 有效，1 证据/检查点/链无效，2 用法错误。

也就是说，**信任锚由调用方提供**。验证器核的是"这份回执由调用方已经信任的钥匙签的、在调用方已经指定的 workspace 里"，它不判断那把钥匙有没有权签那个决定——它做不到，也没有这样声称。翻成本仓的话就是 `GAP-07`（范围）与 `GAP-06`（谁在册），也正是他们 §7.1 用散文写下的同一限制：回执证明签名，不证明权限。

## 它在这里实际做了什么

两次运行，因为没有真回执，别的也跑不了。

不带参数：

```
$ python -m allowly_receipt_format.verifier
verifier.py: error: the following arguments are required: --workspace-id, --trusted-key-fingerprint
```

给一份回执形状的文件和一个空的钥匙文档：

```
$ python -m allowly_receipt_format.verifier --workspace-id ws_test \
    --trusted-key-fingerprint sha256:0000...0000 r.json k.json
INVALID  keys document: keys document must be an object with a non-empty 'workspace_id' and a 'keys' array
$ echo $?
1
```

两次都是正确行为：用法不足就拒绝，文档畸形就点名错在哪，而不是打一句"signature invalid"让人猜。我们自己的 probe 也是这么拒的，这一点该说清楚：在"没有凭证时两边都能被要求做"的两件事上——拒绝空调用、点名畸形文档的缺陷——邻居做得挺好。

## 这一页不成立什么

它不证明 Allowly 的回执能验过、格式是否可靠、我们的台子是否更好。它成立四件窄而可复跑的事：今天 PyPI 上的文件就是 11 月钉过指纹的那个；这个包是验证器、没有生产端；验一次要四个输入，其中一个信任锚由调用方给；畸形输入下它退 1 并给出具体原因。

复跑：

```
python -m pip download allowly-receipt-format==5.1.0 --no-deps -d .
python -m pip install allowly-receipt-format==5.1.0 --target ./site
PYTHONPATH=./site python -m allowly_receipt_format.verifier
```

不用账号、不用钥匙、不用 workspace。上面两次运行，就是没有账号时能做的全部。