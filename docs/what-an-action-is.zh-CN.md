# 在这里，“一次动作”是什么

竞品表里那句“我们的记录和他们的审计行——接近，但不相等”，一直盖着一个洞：本仓从未定义过“一次动作”是什么，所以既不相等，也无从比较。这一页给出定义，并且给的是**一个实例**，不是一句定义。

## 定义

一次动作 = **一条命令、它的退出码、它读了哪些文件的摘要、写了哪些文件的摘要，以及一行“它看到了什么”**。动作之间成链：每一条带着前一条的摘要，自己的摘要覆盖除自己以外的全部字段。

`records/actions_one_run.jsonl` 里放着三条，来自 2026-12-07 的一次真实运行：

| n | 命令 | 退出 | 读 | 写 | 看到 |
|---|---|---|---|---|---|
| 1 | `python uc30/check_uc30.py uc30/fixtures/fx_md_class3_pacemaker_vigilance.json` | 1 | 该 fixture | stdout、stderr | FAIL STATE_VERSION_MISSING |
| 2 | 同一条命令再跑一次 | 1 | 该 fixture | stdout、stderr | stdout 与第 1 行逐字节相同 |
| 3 | `python competitors/check.py --check` | 0 | `competitors/rows.json` | — | 表与自己的行一致 |

日志收在 `sha256:00c3bae56ec06fdfd…`。里面没有一条是“声称”的：`competitors/check.py --check` 会从每行自身字段重算摘要、把两侧点名的文件重新哈希、核 `prev` 链接，并把第 1、2 行的 stdout 逐字节比较。改掉日志点名的任一文件，检查失败；删掉日志，检查失败。

最后这一条才是要点。写在散文里的“动作”定义会漂，我们这个一定会漂；而这一份每次检查都从树里读回来。

## 对照他们的审计行

他们 §4 列了十一个字段，我们七个。逐条：

| 他们的字段 | 我们的 | 是否同等 |
|---|---|---|
| `id` | `n` | 是 |
| `session_id` | 无 | 否——我们没有会话对象；`records/all.jsonl` 按 subject 归类，那是人写的 |
| `action_type` | 无 | 部分——最接近的是 `records/all.jsonl` 的 `kind`，长在另一个对象上 |
| `tool_name` | `command` | 接近——他们指一次调用，我们指一条命令行 |
| `inputs_json` | `reads` | 否——我们绑摘要不绑内容，而他们的输入不进自己的哈希 |
| `outputs_json` | `writes` | 否——同一个差别，方向相反 |
| `cost_cents` | 无 | 否——我们从未记过成本 |
| `error` | `exit_code` 加 `saw` | 接近 |
| `timestamp` | `at` | 是 |
| `prev_hash` | `prev` | 是 |
| `row_hash` | `digest` | 是，但覆盖的内容不同 |

十一个里有四个没有对应物，其中两个——会话和成本——是我们干脆没有的东西。

## 这一页没有解决的问题

**我们的一行可以盖住一整次评估。** 他们的格式会一次调用写一行；我们一条命令一行，而 `uc30/check_uc30.py` 跑一个 fixture 就在一行里判了 82 个 artefact。所以对照页说的粒度缺口现在被写准了，但没关上：我们是命令，他们是操作，这一页没有任何一处数一次运行之内的操作。

**看起来一模一样的那两行，是日志里最弱的一环。** 第 1、2 行是同一个人把同一条命令跑两次，它证明的是确定性，不是正确性。带判决的那一行——FAIL、STATE_VERSION_MISSING——是仪器的说法，而仪器没有外部读者。
