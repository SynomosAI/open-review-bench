# 回复格式

一句话进去，一条评论出来。这条评论只有**四种形状**，形状不许自由发挥。如果某条回复跟它那一类的模板不一样，那是 bug，不是风格。

这些由 `Echo` 写。为什么 R0 只能说这些，见 [ROUNDS.md](ROUNDS.md)。

---

## 四类

| 类型 | 什么时候 | 第一行 |
|---|---|---|
| `GAP` | 你这句话命中 19 张缺口卡之一 | ``### `GAP` — this lands on a gap we already admit`` |
| `SUBJECT` | 你这句话点了我们手上有记录的对象 | ``### `SUBJECT` — we hold records for this`` |
| `HUMAN` | 什么都没命中 | ``### `HUMAN` — nothing matched, a person has to look`` |
| `EMPTY` | 什么都没写 | ``### `EMPTY` — I read nothing`` |

类型永远是第一行里第二个词、带反引号——读者一眼就知道自己拿到了哪一种。

## 固定槽位

每条回复都由同样五个槽位按顺序拼成：

| # | 槽位 | 规则 |
|---|---|---|
| 1 | **类型行** | `### ` + 反引号类型 + ` — ` + 一句大白话 |
| 2 | **含义行** | 一句"这对你意味着什么"，绝不写成"这对你的工作意味着什么" |
| 3 | **表格** | 必有，1 行表头 + 至少 1 行正文；单元格内不换行、不含任何主张 |
| 4 | **Next** | 以 `**Next:**` 开头，只给一个动作，并给出链接 |
| 5 | **落款** | `**Echo** · machine reply · not a review, not a verdict`，后接折叠块"Echo — who this is"（职责与权限） |

别的都不要。不要问候、不要"好问题"、不要反问。

## 四张表

**`GAP`** —— 一张卡一行，最多三行。

| Gap | Field | Why we cannot decide | Who could close it | What we have |
|---|---|---|---|---|

**`SUBJECT`** —— 一个对象一行，最多三行；命令写在行里。

| Subject | Pull the whole history |
|---|---|

**`HUMAN`** —— 固定不变，就是请陌生人填写的那张单。

| What a human needs | Why | Example |
|---|---|---|

**`EMPTY`** —— 固定，一行。

| What to put in | Example |
|---|---|

## 用词规则

- 每句话说的是**我们**做不了什么，绝不是你做错了什么。
- 回复里禁用：`valid`、`invalid`、`pass`、`fail`、`certified`、`approved`、`verified`、`coverage achieved`。一旦出现，`probe.py --selftest` 判失败。
- 出现数字，必须同一回复里有命令能把它打出来。
- 正文最多 30 行（不含落款）——装不下的话题，不属于 R0。

## 为什么用表不用散文

R1–R3 是辩护，R0 不辩护，它只归类。表格让归类可见：你落在哪一行、哪一行是空的、哪一列写着谁能关门。散文则会让机器听起来像有观点——而它没有资格持有观点。

## 自己核一遍

```bash
python probe.py --selftest                              # 9 项，含"一类一个形状"
python probe.py --text "<你的一句话>" --out out/x        # 生成 out/x/reply.md
```

然后拿 `out/x/reply.md` 对这份页面。形状不对，是我们的 bug。
