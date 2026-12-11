# Open Review Bench · 开放评审台

Interoperability rerun bench: independent rerun, public receipt, negative controls, receiver adjudication, multi-hop delegation, revocation lag. 互操作复跑台。 Keywords: agent authorization, delegation chain, conformance vectors, audit receipt, missing evidence is not a pass, registered evidenced gated, LGD, SynomosAI, UIBC, FG-TIDA, W3C, IETF WIMSE, four-value adjudication, ALLOW REFUSE NOT EVALUABLE STALE, stale authority, silent failure, SF-017, receiver next step, mutual run, rerun receipt.

Four-value receiver adjudication (ALLOW / REFUSE / NOT EVALUABLE / STALE): [FOUR_VALUE.md](FOUR_VALUE.md)

> **A bench, not a body.**
> A place where outside people review, recompute and sign. It issues no conformance verdicts,
> grants no certifications, and speaks for no organization.
> 这是一个"台子"，不是机构：不发合格证、不做认证、不代表任何组织。

Languages: English first, Chinese after. 本仓文档一律英文在前、中文在后。

**Start here / 从这里开始: [START.md](START.md)** — 入口、流程、回执字段、四种读者各走哪条。


## Try it in ten minutes / 十分钟上手

**Before anything else, check that this machine can run the round.**
先确认这台机器能跑，而不是先撞一个 traceback：

```
git clone https://github.com/SynomosAI/open-review-bench
cd open-review-bench
python tools/preflight_outsider.py --repo .
```

Five checks, each prints its own fix: `python >= 3.10`, **`git` actually executable** (a Windows `.CMD`
shim is not), `node` on PATH, a `.git` directory, console encoding. `all checks passed` means the round
can run here. This exists because three strangers-in-a-row hit the same three walls and could not tell
them apart from a broken repository.

**Then send back what you got.** 跑完请回一张回执，带环境、pin、命令、计数、命名失败与 NOT EVALUABLE：

- form: [`.github/ISSUE_TEMPLATE/rerun-receipt.yml`](.github/ISSUE_TEMPLATE/rerun-receipt.yml)
- what each field is for: [docs/RERUN-RECEIPT.md](docs/RERUN-RECEIPT.md)

The environment goes **next to the number**, not in a footnote: `65/71` is a claim about Linux+clone,
`61/71` about Windows with the round applied, `60/71` about a Windows tarball with no `.git`.
一个裸数字只描述一个环境。


**Status, 2026-12-05: the trial week is complete; still not a service.** Fifteen days are
logged in [TRIAL.md](TRIAL.md) - the five of the trial week (day 5 now filled, and the week's
exit condition met on paper) and ten that followed it, each one a defect found by using the
bench rather than by reading about it. Nothing here is offered to an outsider as a service,
and this repository takes no review requests on anyone's behalf: the single request for an
independent run ([#12](https://github.com/SynomosAI/open-review-bench/issues/12)) still has no
answer from outside. Two outsiders did arrive within two days and neither ran this bench:
[#24](https://github.com/SynomosAI/open-review-bench/issues/24) is a request to judge the
requester's own standard, and [#25](https://github.com/SynomosAI/open-review-bench/issues/25) is a
run report about a different repository of ours (`rats-verifier-outcome-fixtures` at 8140022a). The
count of outside runs of this bench is zero, and an earlier version of this paragraph said two; the
correction is written out in [REPORTS.md](REPORTS.md). 外部来过两次，都不是跑这个台子：#24 是拿他自己的标准来求评，#25 跑的是我们另一个仓；本台的外部复跑数是零（早前写成两份是错误的，更正见 REPORTS.md）。

**What it is, in one sentence:** You write one sentence about an assurance case; a matcher with no
model in it answers with the named field that cannot be closed, or says a human must look.
你写一句关于某个保障案的说法；一个里面没有任何模型的匹配器，告诉你“这里有个填不上的字段、它叫什么”，或者“得让人来看”。

**Start here / 从这里开始:** [PANORAMA.md](PANORAMA.md) — one page: what this is, the three doors, and the freeze.

**Where every reading comes from / 每个读数从哪来:** [publish/explain.md](publish/explain.md) — the
round of every commit that never wrote its number, one line each, with the two censuses it sits
between and, for the ones that stay unplaced, the ledger sentence that is missing. No clone, no
Python, nothing to install: it is the shape of the derivation in plain text, and if the rule is
wrong it is wrong in the same words. 中文页见 [docs/render-order.zh-CN.md](docs/render-order.zh-CN.md)。

### One minute, inside GitHub / 一分钟，就在 GitHub 里

No install, no account beyond the one you already have. Two ways, same answer.

**Way 1 — open an issue.** Pick the "One sentence" template, type one sentence, paste one link. The machine answers on that issue.

**Way 2 — three lines in any workflow.** This returns the machine verdict as outputs and fails closed when the outcome needs a person:

```yaml
- uses: SynomosAI/open-review-bench@main
  id: bench
  with:
    claim: "our receipt at commit 3065e07 recomputes to result=PASS on a clean machine"
    evidence: "https://github.com/SynomosAI/open-review-bench/issues/20"
```

The answer is always one of four headings, never a verdict:

| Heading | What it means |
|---|---|
| `SUBJECT` | we hold records for this subject; here is how to pull the dossier |
| `GAP` | we admit we cannot decide this here, and the row names who can |
| `HUMAN` | a person must read it; the text was too long or too ambiguous for the matcher |
| `EMPTY` | nothing readable arrived |

Outputs: `verdict` (`known-subject` / `known-gap` / `unknown` / `unknown-empty` / `unknown-human`), `heading`, `reply_path`.
不需要安装、不需要额外账号；开一条 issue，或在任何 workflow 里三行调用，都能拿到同一种机器回答——机器只告诉你是 `SUBJECT`/`GAP`/`HUMAN`/`EMPTY`，它不下结论。


---

## English

### What it is for

When a standard or a test case goes up for review, there are usually only two options: trust the platform's screenshot, or trust the author's own account. This bench offers a third one.

- **Anyone can rerun.** Verifier source, fixtures and expected values ship in the box. Your numbers must match ours.
- **Every statement is a computed fact.** A seat's statement may only quote readings it just computed. Hit a forbidden word and the draft refuses to land.
- **One dossier per subject.** `run / coverage / issue / fix / witness / vote / approval` are chained by `prev + digest` in time order. Break the chain and the dossier refuses to be written; a missing record class is named on the spot.
- **Signing is a human act.** The Ed25519 private key stays with the holder. A seat has no key, and signing on someone's behalf is refused in code.

### Three parts

| Part | What it does | Entry point |
|---|---|---|
| `seats/` (nine named AI ambassadors) | Nine named AI seats, one domain each, producing a pre-review queue and statements; merged into one page, never a wall of text | `seat_voice.py`, `ambassadors.json` |
| `dossier/` (approval dossier) | Collects every record for a subject, refuses on a broken chain, names each missing required class | `dossier/approval_dossier.py` |
| `gap-cards/` (gap cards) | For each field we cannot decide: why not, who can, and the command to rerun once they do | `gap-cards/gap_cards.py` |
| `roles/` (who may do what) | One artifact, one owning contribution; a role that drafts may not approve; the R0 voice may never sign, publish or be a source | `roles/role_map.py` |
| `interop/` (mapping table) | Twelve rows taking one requirement each from ITU-T X.1254, W3C VC 2.0, DID Core and RFC 9943, with a verdict a reader can contradict | `interop/conformance.py` |

### Where we stand against the standards we cite

`interop-report.md` is the table: three rows `covered`, six `analogous`, three `absent`.
`docs/theory-advantage.md` is the one-page argument, and it ends with what is not claimed.
`docs/report-fields.md` names the three hashes a report carries besides its commit — the plan it ran, the rule files it ran under, and the machine that ran it — with the recomputation a stranger can paste, and the four ways the checker now refuses a report that names a hash it cannot stand behind. The Chinese page is [docs/report-fields.zh-CN.md](docs/report-fields.zh-CN.md).

`docs/evidence-manifest.md` names what those hashes still do not cover: the files the run stood on, listed by role with a digest and a size each, and hashed as a list so one row cannot be swapped quietly. The Chinese page is [docs/evidence-manifest.zh-CN.md](docs/evidence-manifest.zh-CN.md).

`docs/report-stages.md` names the three marks a report carries between being written and being finished — draft, verified, reviewed — who may write each, and why an agent stops at the second. The Chinese page is [docs/report-stages.zh-CN.md](docs/report-stages.zh-CN.md).

`docs/claim-ledger.md` is the list of what this repository claims about itself and what would let a claim be stronger: a claim above E2 has to name an outside receipt, a receipt has to be from a person, and a count of receipts written into the prose has to agree with the file. The page is rendered from the data; [claims/CLAIMS.md](claims/CLAIMS.md) is the ledger as it stands. The Chinese page is [docs/claim-ledger.zh-CN.md](docs/claim-ledger.zh-CN.md).
A citation there is a reference, not an endorsement — none of those bodies has seen this repo.

`docs/deletion.md` writes the boundary the roadmap had left open: four files — the report, its signature, the evidence manifest and the claim ledger — may never be deleted, everything else may go once a tombstone names the path, the hash, the day, the person, the reason and the decision, and a file that was published once and is simply gone is refused, because vanishing is not an operation this bench recognises. [deletion/DELETION.md](deletion/DELETION.md) is the record as it stands. The Chinese page is [docs/deletion.zh-CN.md](docs/deletion.zh-CN.md).

`docs/retention.md` is the other half: sixteen classes of evidence, each with how long it is kept and why; the four floor files kept forever; a class that states a period without a reason refused, a match string that protects nothing refused, the floor on a clock refused, a file no class covers refused, and a class past its date refused until a renewal or a tombstone says what happened. `retention/RETENTION.md` is the policy as it stands — 16 classes, no renewal, the clock starting 2026-12-08, nothing due before 2027-12-08. The Chinese page is [docs/retention.zh-CN.md](docs/retention.zh-CN.md).

`docs/local.md` writes the layer the roadmap had left open: a core of seven rules, six of them floors, and one file per jurisdiction whose rules may only tighten a core rule or add one under its own name. `loosen`, `waive`, `override`, `replace` and `exempt` are refused by name, a floor may be kept longer and never shorter, and a rule with no citation or a scope that matches no file is refused before it is read. `local/LOCAL.md` is the layer as it stands — 7 core rules, 2 jurisdictions, 3 local rules, nothing refused. The Chinese page is [docs/local.zh-CN.md](docs/local.zh-CN.md).

`docs/redaction.md` answers the other half of the row that said there is no redaction tooling: a redaction is a *pair* — the redacted file and a record that names it — and the record has to survive being wrong in seven ways. A marker still present in the file, a hash that matches nothing, a signature still over the old bytes, an empty removed list, a `kept` list that drops the verdict, counts, commit or reason, a basis that resolves to nothing, and a record that redacts the report itself are each refused by name. `redaction/REDACTION.md` is the register as it stands — no record, which is the honest state: nothing in this tree has been redacted. The Chinese page is [docs/redaction.zh-CN.md](docs/redaction.zh-CN.md).

`docs/compliance.md` writes the mapping the roadmap had no file for: a row says which clause of an outside instrument one of our rules answers, quotes the clause verbatim, pins the sha256 of that quote, and answers `answers`, `partly answers` or `does not answer`. The words comply, conform, certify, satisfy and meet are refused by the checker rather than printed, because this bench is not a lawyer. `compliance/MAPPINGS.md` is the table as it stands — one row, Article 12(1) of Regulation (EU) 2024/1689, answered partly. The Chinese page is [docs/compliance.zh-CN.md](docs/compliance.zh-CN.md).

`docs/dispute.md` fixes the one thing row 4.10 of `GLOBAL.md` had been missing: a disagreement now has somewhere to go that keeps the bytes it is about and the rule that judged them. A dispute names every file with its sha256, recomputed on each check, names each rule at the digest in force — and if a rule has moved, the day it moved — keeps the report and its signature, and can only be answered `open`, `answered` or `cannot be answered`. An answer may not say the evidence was deleted or withdrawn. The register is empty; the mechanism is fourteen cases, twelve of them refusals on disk, and one station. Chinese page: [docs/dispute.zh-CN.md](docs/dispute.zh-CN.md).

`docs/verify.md` is the register row 2.5 needed: a verification is a named person's own Ed25519 signature over the report's digest, their verdict out of three, and a scope of at least thirty characters saying what they checked. The key that signs reports is refused by fingerprint — a verifier who is the author is a row pretending to be a person. Both `verify/verifications.jsonl` and `verify/keys.json` are empty, because nobody outside holds a key here. Chinese page: [docs/verify.zh-CN.md](docs/verify.zh-CN.md).

`docs/first-turn.md` is the page for the one person this repository has never had: somebody outside it. Three doors, five minutes each — file a dispute from a plain-text note that `dispute/from_note.py` hashes and converts for you, sign your own verification with `verify/verify.py --sign`, or re-check a report offline with no trust at all. The page also says what the bench will not do to make it easier: it will not sign for you, will not pre-fill a dispute, and will not call a dry run a verification. Chinese page: [docs/first-turn.zh-CN.md](docs/first-turn.zh-CN.md).

`docs/report-language.md` gives the report body a second language the only way it can be given honestly: `reports/ORB-REPORT-0001.zh-CN.md` is rendered from the same JSON, so station ids, results, counts and every digest are copied rather than translated, and the page says in itself that the JSON wins when the two disagree. `reports/report_zh.py --check` refuses a page that drops a station, invents one, flips a result, carries a digest in no field, or names the wrong winner. Chinese page: [docs/report-language.zh-CN.md](docs/report-language.zh-CN.md).

`dataset/` is the bench's own records as a loadable dataset: `stations.csv` (one row per station in the last run), `requirements.csv` (each requirement with the sha256 of the file it binds), `limits.csv` (each admitted limit), and `DATASET.json` naming the commit and the hash of every table. The card says in the same file what these tables cannot support, including that no outside party has loaded them. `python dataset/build.py --check` refuses a count that drifts, a status word outside the five, a hash that no longer matches its file, and a card that drops the sentence about outside use. Chinese page: [dataset/CARD.zh-CN.md](dataset/CARD.zh-CN.md).

`docs/issuer.md` answers the row that said the signature names a key and not an institution: `issuer/issuer.json` declares the entity a report is issued by — SynomosAI, an individual maintainer account, no registration — and the signed report carries the same block, so the two cannot drift apart unseen. The block has to say `self-declared` and say what was not checked, and `issuer/issuer.py --check` refuses certified, accredited or licensed wording with no outside receipt, and a registration number with no registry named. Chinese page: [docs/issuer.zh-CN.md](docs/issuer.zh-CN.md).

If you disagree with a row, interop/worksheet.json has a box for your verdict: fill it and file it with python interop/file_worksheet.py. See [docs/filing-a-worksheet.md](docs/filing-a-worksheet.md). Filing records that you said it; it does not record that we checked it. interop/filed.jsonl is currently empty.

### Prerequisites

Python 3.10+ (tested on 3.13, Windows 10 and Linux). Everything ships in the repository — `ambassadors.json`, `records/all.jsonl` (6 sealed records) and the fixtures are all committed, so nothing has to be generated before the self-checks run. The standard library covers all checks; only signing needs one package:

``bash
python -m pip install -r requirements.txt   # cryptography, for human_sign.py only
``

Optional, only to re-stamp the time anchor: `pip install opentimestamps-client`. Verifying an existing `.ots` needs no network.

### Five minutes

Run these from the repository root, after git clone.

``bash
python -m pip install -r requirements.txt   # once; only human_sign.py needs it
python seat_voice.py --selftest                 # 7 checks: AI witness not counted, drift named, forbidden words refused
python gap-cards/gap_cards.py --selftest        # 23 gap cards, 9 checks
python human_sign.py selftest                   # 4 checks: seats cannot sign, tamper refused
python seat_voice.py --ambassadors ambassadors.json --records records/all.jsonl \
       --core-lock remote-pins.json --base-dir _remote --out out_nine
python dossier/approval_dossier.py --records records/all.jsonl --subject '骨架:核心不变量' --out dossier/out/core
``

### Status, measured 2026-12-01 (unpolished)

- **Seats: nine, all "passport pending (awaiting holder approval)".** Every statement therefore carries two seals: `AI-AMBASSADOR` (not a human spokesperson) and `PASSPORT-PENDING`.
- **Ledger: 6 records, sealed in a `prev + digest` chain.**
- **External time anchor: three files** (two dossiers plus the ledger) submitted to OpenTimestamps calendars. They are **pending**, i.e. waiting for Bitcoin confirmation — not "anchored".
- **Independent witnesses: 0.** No machine can fill this slot.
- **Coverage: of the 19 UC30 fields, 3 covered / 11 analogous / 9 undecidable; two further cards (`independent_replay`, `receipt_size_binding`) were added on 2026-12-05 for replay claims and are analogous, and two more on 2026-12-06 for the Allowly fields (`policy_eval`, covered; `policy_ref`, out of scope), so the file holds 23.** Every undecidable one says so; see `gap-cards/gap_cards.md`.

### Limits

- Not a standards body; issues no certification; makes no compliance finding.
- Never records a same-operator dry run as an outside test, and never records an AI seat as an independent witness.
- Claims no adoption, endorsement or recognition by any organization.
- Medical material is recorded and process-checked only; not medical, legal or investment advice.

### Licence

- Code: MIT.
- Documents and text: CC BY 4.0 with attribution. Files under `_remote/` are local copies of other repositories' text; rights stay with the original repositories and are not relicensed here.

---

## 中文

### 它解决什么

一份标准、一个用例要上会评审时，通常只有两种选择：信平台的截图，或信自己的说法。这个台子给第三种：

- **任何人能复跑**：判器源码、夹具、期望值都在包里，跑出来的数字必须一样；
- **每句话都是算出的事实**：席位发声稿只允许写刚算出来的读数，禁用词命中就不许落地；
- **每个 subject 一部审批卷**：`run / coverage / issue / fix / witness / vote / approval` 按时间串成 `prev + digest` 链，断链就拒绝出卷，缺哪类当场点名；
- **签核是人做的事**：Ed25519 私钥在持有人手上，AI 席位没有钥，代签直接拒。

### 三个模块

| 模块 | 做什么 | 入口 |
|---|---|---|
| `seats/`（九声席位） | 九位具名 AI 大使，各管一域，出预审队列与发声稿；汇总成一页表，不刷屏 | `seat_voice.py`、`ambassadors.json` |
| `dossier/`（审批卷） | 按 subject 汇全部历史，链断即拒，必备记录类缺项点名 | `dossier/approval_dossier.py` |
| `gap-cards/`（缺口卡） | 判不了的字段逐张开卡：凭什么判不了、谁判得了、补上后怎么复跑 | `gap-cards/gap_cards.py` |

**状态（2026-12-05）：试用周已满，仍不是对外服务。** [TRIAL.md](TRIAL.md) 已记满十五天——试用周
五天（第 5 天已填，该周退出条件在纸面上达成），其后十天，每天都是「用」出来的缺陷而不是「读」出来的。
这里的任何东西仍不对外提供服务，本仓也不代任何人受理评审请求：唯一一次请人独立跑的请求
（[#12](https://github.com/SynomosAI/open-review-bench/issues/12)）至今没有来自外部的回答。

### 运行前提

Python 3.10 以上（在 3.13、Windows 10 与 Linux 上实测过）。所有输入都随仓提供——`ambassadors.json`、`records/all.jsonl`（6 条已封链记录）、夹具全部在仓里，跑自检不需要先生成任何东西。自检只用标准库；只有签字需要装一个包：

``bash
python -m pip install -r requirements.txt   # 仅 human_sign.py 需要 cryptography
``

可选：只有重新打时间锚才需要 `pip install opentimestamps-client`；验证已有的 `.ots` 不需要联网。

### 五分钟上手

以下命令都在仓根目录执行（git clone 之后）。

``bash
python -m pip install -r requirements.txt   # 装一次；只有 human_sign.py 需要
python seat_voice.py --selftest                 # 7 项自检：AI 见证不计、漂移必点名、禁用词拒发
python gap-cards/gap_cards.py --selftest        # 23 张缺口卡，9 项自检
python human_sign.py selftest                   # 4 项自检：席位不能签、改动即拒
``

### 现状（2026-12-01 实测，不修饰）

- 席位：九席全部"护照待签发（待持有人批准）"，因此每份稿强制两枚章：`AI-AMBASSADOR（非人类发言人）`、`PASSPORT-PENDING`；
- 台账：6 条记录已封 `prev + digest` 链；
- 外部时间锚：三份文件（两卷 + 台账）已提交 OpenTimestamps 日历，**仍在等比特币确认，状态是 pending，不是"已锚定"**；
- 第三方见证：**0 位**。这条机器永远补不上；
- 覆盖：UC30 十九字段中 **覆盖 3 / 同构 11 / 判不了 9**；另于 2026-12-05 为复跑类说法补两张（`independent_replay`、`receipt_size_binding`，均同构），2026-12-06 为 Allowly 两字段补两张（`policy_eval` 覆盖、`policy_ref` 超范围），卡共 23 张（详见缺口卡，判不了的一律写明"我们判不了"）。

### 边界

- 不是标准组织，不发认证，不做合规判定；
- 不把"同操作者干跑"记成外人实测；不把 AI 席位记成第三方见证；
- 不主张任何组织的采纳、背书或认可；
- 医疗内容只做记录与流程校验，不构成医疗、法律或投资意见。

### 许可

- 代码：MIT。
- 文档与文本：CC BY 4.0，署名引用；`_remote/` 下为他仓文本的本地副本，权利归原仓，不随本仓再授权。

---

维护者：Steven Zhao（赵兴华）· ORCID 0009-0001-0512-1237
名称状态：MedXpert / SynomosAI / LGD 等为项目标识，未申请实体注册或商标注册，出现仅作来源标识。

## An open invitation, in the repository rather than in an inbox

The one thing this bench asks of anyone outside it is written down at
[`outreach/review-request.md`](outreach/review-request.md): two commands, one receipt, no meeting.
If you would rather open the conversation yourself than wait to be asked, the issue form at
`.github/ISSUE_TEMPLATE/review-invitation.md` records the same two commands and the same receipt.

No receipt has been filed yet, so nothing here has been verified by anyone but the maintainer. That
is stated on the page itself and in `outcomes/outcomes.json`.

## Evaluate this bench

This bench is new, and the data it has accumulated so far is limited, so an outside eye is worth a great deal. If anything reads wrong — a verdict that overreaches its evidence, a scope line that is unclear, a case the machine routes badly — say so directly by opening an issue. Every finding is recorded publicly, and defects in the bench count as results, not embarrassments. Outside runs are how this bench improves.
