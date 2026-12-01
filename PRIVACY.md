# Privacy and permissions · 隐私与权限

> Short version: **you decide what becomes public.** Nothing you send us is published, quoted, or turned into a record until you say so on the item itself.

Languages: English first, Chinese after. 英文在前，中文在后。

---

## English

### What we store

Only what you send, where you send it:

| Channel | Who can read it | What we keep |
|---|---|---|
| Public issue / PR comment | Everyone, forever (GitHub) | Your words, your account name, the timestamp — GitHub keeps these, not us |
| Private submission (email or GitHub security advisory) | The maintainer only | The message in the mail box or advisory thread; **not** copied into any public record |
| Signed witness statement | Public, but only with your consent line | The signature, the file fingerprint, the name you chose to write in `--who` |

We do not run analytics, we do not build profiles of contributors, and we do not keep a separate database of who said what outside the repository itself.

### What stays private unless you say otherwise

- Anything sent through the private channel;
- Your real name, employer or affiliation, if you did not put it in the public text;
- The fact that you were asked to review something;
- Draft replies we prepared but you did not send.

### Private route, for people who do not want to be seen

Two ways, both fine:

1. **Email**: send to the maintainer address listed on the profile of `SynomosAI`, subject prefix `[private review]`. We answer from the same address, and we will not create a public issue from it.
2. **GitHub security advisory**: if the finding is a defect that could embarrass a third party, open a *private* security advisory on the repository instead of an issue. Only maintainers see it until it is published.

If you later want it public, tell us; we publish **your text as you approve it**, not a paraphrase.

### What we never do with your material

- Publish it under your name without your line saying so;
- Turn a private note into a "outside confirmation" claim — a private message is not a witness statement;
- Store credentials, tokens or keys you happen to paste. If you paste one by mistake, say so and we delete the message rather than keep it.

### Your controls

| You want | How |
|---|---|
| Retract before publication | Say so in the same channel; nothing gets published, and any draft is deleted |
| Correct after publication | Edit the item, or ask us to append a correction — we do not silently rewrite |
| Stay anonymous in a record | Submit privately; if a record is needed, it says "private reviewer, identity held by the maintainer" and is marked as **unverifiable by third parties** |
| Have your name removed from a signed record | Not possible once signed and anchored — that is the point of signing. Decide before signing |

### Permission model, stated plainly

- **Read**: everything in the repository, no account needed.
- **Comment**: any GitHub account; no vetting. Comments do not create records.
- **Sign**: only a person holding their own key. Seats cannot sign. (Enforced in `human_sign.py`.)
- **Merge / publish a record**: maintainer only, and only after the record's own chain verifies.
- **Change the method itself** (verifier, fixtures, gap-card rules): open a PR; the change is visible in the diff, and the core seat records the hash before and after.

### One honest caveat

A public repository is public. Anything you write in an issue is indexed, mirrored and archived by third parties within minutes; deleting it here does not delete their copies. If that matters, use the private channel first.

---

## 中文

### 我们存什么

只存你发过来的东西，存在你发的地方：

| 渠道 | 谁能看 | 我们留下什么 |
|---|---|---|
| 公开 issue / PR 评论 | 所有人，永久（GitHub 保管） | 你的原话、账号名、时间——这些在 GitHub 上，不在我们手里 |
| 私密提交（邮件或 GitHub 安全公告） | 只有维护者 | 邮件或公告线程里的原文；**不**抄进任何公开记录 |
| 具名见证声明 | 公开，但只在你同意的范围内 | 签名、文件指纹、你自己写进 `--who` 的名字 |

我们不做统计、不给贡献者画像、也不在仓外另建"谁说过什么"的数据库。

### 默认不公开的东西

- 走私密渠道的一切；
- 你没写进公开文本的真名、单位、隶属关系；
- "某人被邀请评审过"这件事本身；
- 我们替你写好、但你还没发的草稿。

### 不想被人看见的人，走这两条

1. **邮件**：发到 `SynomosAI` 主页上的维护者地址，标题前缀 `[private review]`。我们从同一地址回，**不会**把它变成公开 issue。
2. **GitHub 安全公告**：如果发现的是会让第三方难堪的缺陷，用仓库的 *private* security advisory，不要开 issue，只有维护者看得到。

以后想公开，你说一声；我们公开发**你认可的那段原文**，不代写摘要。

### 我们绝不用你的材料做这些

- 不经你一句话就署你的名公开；
- 把私信说成"外部确认"——私信不是见证声明；
- 留存你不小心贴进来的凭据、token、私钥。贴错了就说一声，我们删消息，不留档。

### 你能控的

| 你想要 | 怎么做 |
|---|---|
| 发布前撤回 | 在同一渠道说一声；不发布，草稿删除 |
| 发布后更正 | 编辑原条目，或让我们追加更正——我们不改写原文 |
| 在记录里匿名 | 走私密渠道；需要记录时写"私密评审人，身份由维护者保管"，并标注**第三方不可核验** |
| 签名后去掉名字 | 签了并打了锚就不可能——这正是签名的意义。签之前想清楚 |

### 权限模型，直说

- **读**：仓里一切，不需要账号；
- **评论**：任何 GitHub 账号，不审核；评论不产生记录；
- **签名**：只有持自己密钥的人；席位不能签（`human_sign.py` 里写死）；
- **合并 / 发布记录**：只有维护者，且记录自身的链必须先验过；
- **改方法本身**（判器、夹具、缺口卡规则）：开 PR，改动在 diff 里看得见，core 席记录改动前后的哈希。

### 一句实话

公开仓就是公开的。你在 issue 里写的东西，几分钟内就会被第三方索引、镜像、存档；在这里删掉，删不掉他们手里的副本。介意的话，先用私密渠道。
