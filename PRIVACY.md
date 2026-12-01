# Privacy and permissions

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/PRIVACY.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/PRIVACY.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into your language ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/PRIVACY.md?_x_tr_sl=en&_x_tr_tl=zh-CN&_x_tr_hl=zh-CN)


> Short version: **you decide what becomes public.** Nothing you send us is published, quoted, or turned into a record until you say so on the item itself.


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
