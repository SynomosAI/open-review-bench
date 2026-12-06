# Gap cards · 23 fields: UC30's 19, plus one for replay claims

> Generated 2026-12-06T10:07:13+08:00 · 23 cards · covered 3 / analogous 11 / undecidable 9
> 生成于 2026-12-06T10:07:13+08:00 · 23 张卡 · 覆盖 3 / 同构 11 / 判不了 9

> This is us naming our own limits, not a finding against UC30. Each card states why we cannot
> decide it, who can, and how to rerun once they do.
> 这是我们的自我点名，不是对 UC30 的缺陷认定。每张卡都写明：凭什么判不了、谁判得了、补上后怎么复跑。

> `independent_replay` (GAP-23) is not a UC30 field. It was added on 2026-12-05 so that a
> sentence about an outside replay lands on a card instead of on `HUMAN`. It states that we
> cannot decide independence - not that we decided it.
> `independent_replay`（GAP-23）不是 UC30 字段，2026-12-05 补入，只为让『外部复跑』这类句子
> 落在卡上而不是落在 `HUMAN`。它说的是我们判不了独立性，不是我们判过了。

| Card | Field | Status | What we have | Why we cannot decide | Who can close it | Theory |
|---|---|---|---|---|---|---|
| GAP-01 | `registry_root` | analogous | S5 ledger root | Analogous: we keep a subject-level hash root, but the signing subject is the operator, not a registry authority | any reviewer holding registry authority | §2 nothing in the answer requires trusting us |
| GAP-02 | `duplicate_item` | out_of_scope | none | UC30 decides whether the same item was booked twice; our ledger groups by subject and does not deduplicate | ledger owner | not used by any claim on that page |
| GAP-03 | `inclusion` | analogous | S13 inclusion decision | Analogous: inclusion scope is written by a person; we do not decide whether a member ought to be included | reviewer | not used by any claim on that page |
| GAP-04 | `claim` | out_of_scope | none | UC30 decides whether the claim itself is out of scope; we only record claims, deciding overreach needs a domain expert | domain expert / compliance | not used by any claim on that page |
| GAP-05 | `state_version` | analogous | S3 state version | Analogous: versions can be compared, but we do not define the rules for advancing them | protocol owner | not used by any claim on that page |
| GAP-06 | `grantee_enrolled` | analogous | S2 subject enrolment | Analogous: subject records are queryable; whether a grantee is enrolled must be judged by the registry | registry authority | not used by any claim on that page |
| GAP-07 | `scope_present` | covered | S2 scope field | We require scope; this is not a gap | — | §3 the unit of interoperability is a gap, not a certificate |
| GAP-08 | `grant_current` | analogous | S19 validity window | Analogous: expiry is queryable, but the timezone and grace period for 'current' are set by the protocol | protocol owner | not used by any claim on that page |
| GAP-09 | `producer_enrolled` | analogous | S2 producer enrolment | As above: enrolment of the producer needs the registry | registry authority | not used by any claim on that page |
| GAP-10 | `authority_ref` | out_of_scope | none | UC30 requires a reference to the specific authorizing clause; we have no clause library | standards drafting group | §2 nothing in the answer requires trusting us |
| GAP-11 | `scope_covers_act` | out_of_scope | none | Deciding whether an act falls inside a scope is a semantic judgement; a machine can only list it as undecidable | protocol author / reviewer | §3 the unit of interoperability is a gap, not a certificate |
| GAP-12 | `order` | out_of_scope | none | UC30 judges whether the order of events is legal; we sort by arrival time and do not judge legality | process owner | not used by any claim on that page |
| GAP-13 | `stage_declared` | covered | S17 stage declaration | We have a stage field and can check that it is present | — | §1 a level hides the phase that is short; a card does not |
| GAP-14 | `stage_evidence` | out_of_scope | none | What evidence each stage must carry needs an industry stage list; we only have samples | domain expert (medical) | §1 a level hides the phase that is short; a card does not |
| GAP-15 | `stage_trace` | analogous | S17 stage trace | Analogous: stage records can be chained, but we cannot judge whether a stage was actually completed | reviewer | §1 a level hides the phase that is short; a card does not |
| GAP-16 | `stakeholder_evidence` | out_of_scope | none | Evidence from stakeholders cannot be judged without a source | independent witness | §1 a level hides the phase that is short; a card does not |
| GAP-17 | `jurisdiction_evidence` | out_of_scope | none | Jurisdiction evidence needs a legal judgement | legal counsel | §1 a level hides the phase that is short; a card does not |
| GAP-18 | `passport_subject` | analogous | S2 subject passport | Analogous: subject identity is queryable, but passport ownership rules are undefined | passport issuer | §2 nothing in the answer requires trusting us |
| GAP-19 | `verifier_declared` | analogous | S10 verifier declaration | Analogous: a verifier version can be declared, but whether an external verifier conforms needs external recognition | external reviewer / accreditation body | §2 nothing in the answer requires trusting us |
| GAP-20 | `independent_replay` | analogous | one outside replay on two environments (r12) | Analogous: we keep who ran a kit and on what, but whether a run is independent of us is not something we decide - prior contact, the same account or a shared machine all bear on it | a third party with no prior relationship to us, or an organisation able to attest to the replayer's independence | §2 nothing in the answer requires trusting us |
| GAP-21 | `receipt_size_binding` | analogous | checkpoint-bound receipt (our reader refuses a size without a signed head) | Analogous: a receipt keeps tree size and leaf index in the unprotected header, so the signature does not bind them; we bind them with a signed checkpoint, but a receipt on its own cannot be fixed by a reader | the SCITT/COSE specification authors, or a transparency service that signs size and index into the protected header | §2 nothing in the answer requires trusting us |
| GAP-22 | `policy_eval` | covered | receipt policy.inputs: the engine by its own byte hash, the inputs by one recomputable root | Covered for the half we can compute: the receipt names the engine by the sha256 of the checker that ran and the inputs by one root over the 67 fixture files, which a reader rebuilds with sha256sum and sort; it does not name a separate policy document, because here the checker is the policy | the policy owner of any table that cites a policy document separate from the code | §3 the unit of interoperability is a gap, not a certificate |
| GAP-23 | `policy_ref` | out_of_scope | none | A signed policy version needs a signer who is not the author. Every version we could sign ourselves would carry the defect this card describes, so the field is left open rather than filled with a self-signature | an issuing body that signs the policy version, or a reader willing to treat our requirement verdicts as its policy | §2 nothing in the answer requires trusting us |

## Rerun / 复跑

`python gap-cards/gap_cards.py --out .  # or, from outside, run uc30/check_uc30.py in its own directory`

---

# 缺口卡 · 23 个字段：UC30 十九个，加一个 SCITT 复跑

| 卡号 | 字段 | 状态 | 我们的对应 | 为什么判不了 | 谁来关门 | 对应理论 |
|---|---|---|---|---|---|---|
| GAP-01 | `registry_root` | analogous | S5 台账根 | 同构：我们有 subject 级哈希根，但签名主体是操作者而非注册机构 | 任何有注册机构权限的评审人 | §2 nothing in the answer requires trusting us |
| GAP-02 | `duplicate_item` | out_of_scope | 无对应 | UC30 要判同一事项被重复入账；我们的台账按 subject 分组，不做去重判定 | 台账所有者 | not used by any claim on that page |
| GAP-03 | `inclusion` | analogous | S13 纳入判定 | 同构：纳入范围由人写，我们不判该成员是否该被纳入 | 评审人 | not used by any claim on that page |
| GAP-04 | `claim` | out_of_scope | 无对应 | UC30 判声明本身是否越界；我们只记录声明，判越界需领域专家 | 领域专家 / 合规 | not used by any claim on that page |
| GAP-05 | `state_version` | analogous | S3 状态版本 | 同构：状态版本可比对，但我们不定义版本推进规则 | 协议所有者 | not used by any claim on that page |
| GAP-06 | `grantee_enrolled` | analogous | S2 主体在册 | 同构：主体在册可查，授权对象是否在册需注册机构判 | 注册机构 | not used by any claim on that page |
| GAP-07 | `scope_present` | covered | S2 scope 字段 | 我们要求 scope 必填；此处不是缺口 | — | §3 the unit of interoperability is a gap, not a certificate |
| GAP-08 | `grant_current` | analogous | S19 时效 | 同构：能查到期时间，但『当前』的判定时区/宽限由协议定 | 协议所有者 | not used by any claim on that page |
| GAP-09 | `producer_enrolled` | analogous | S2 生产者在册 | 同构同上，授权生产者是否在册需注册机构判 | 注册机构 | not used by any claim on that page |
| GAP-10 | `authority_ref` | out_of_scope | 无对应 | UC30 要求指到具体授权条款；我们没有条款库 | 标准起草组 | §2 nothing in the answer requires trusting us |
| GAP-11 | `scope_covers_act` | out_of_scope | 无对应 | 判『此行为是否落在该 scope 内』属语义判断，机器只能列判不了 | 协议作者 / 评审人 | §3 the unit of interoperability is a gap, not a certificate |
| GAP-12 | `order` | out_of_scope | 无对应 | UC30 判事件顺序是否合法；我们按到达时间排序，不判合法性 | 流程所有者 | not used by any claim on that page |
| GAP-13 | `stage_declared` | covered | S17 阶段声明 | 我们有阶段字段并可校验存在性 | — | §1 a level hides the phase that is short; a card does not |
| GAP-14 | `stage_evidence` | out_of_scope | 无对应 | 每个阶段该带什么证据，需要行业阶段清单；我们只有样例 | 行业专家（医疗域） | §1 a level hides the phase that is short; a card does not |
| GAP-15 | `stage_trace` | analogous | S17 阶段追溯 | 同构：能串起阶段记录，但不能判阶段是否真的做完 | 评审人 | §1 a level hides the phase that is short; a card does not |
| GAP-16 | `stakeholder_evidence` | out_of_scope | 无对应 | 利益相关方证据没有来源就无从判 | 第三方见证人 | §1 a level hides the phase that is short; a card does not |
| GAP-17 | `jurisdiction_evidence` | out_of_scope | 无对应 | 法域证据需法律判断 | 法律顾问 | §1 a level hides the phase that is short; a card does not |
| GAP-18 | `passport_subject` | analogous | S2 主体护照 | 同构：主体标识可查，护照归属规则未定义 | 护照签发人 | §2 nothing in the answer requires trusting us |
| GAP-19 | `verifier_declared` | analogous | S10 判器声明 | 同构：判器版本可声明，但外部判器是否符合规范需外部认定 | 外部评审 / 认可机构 | §2 nothing in the answer requires trusting us |
| GAP-20 | `independent_replay` | analogous | 一次外部复跑、两台环境（r12） | 同构：我们留有『谁在什么环境跑的』记录，但『该次跑是否独立于我们』我们不判——既往往来、同一账号、同一台机都会影响 | 与我们无往来的第三方，或能证明复跑者独立性的机构 | §2 nothing in the answer requires trusting us |
| GAP-21 | `receipt_size_binding` | analogous | 需签名的 checkpoint 才绑得住（我们的读器拒绝无签名头时的尺寸） | 同构：收据把树尺寸与叶序放在未保护头，签名不覆盖它们；我们靠签名 checkpoint 绑住，但单张收据不是读器能修的 | SCITT/COSE 规范作者，或把尺寸与叶序签进保护头的透明服务 | §2 nothing in the answer requires trusting us |
| GAP-22 | `policy_eval` | covered | 回执的 policy.inputs：引擎按自身字节哈希、输入按一个可重算的根 | 可算的那半边已覆盖：回执用跑过的检查器的 sha256 指明引擎，用 67 个夹具文件的一个根指明输入，读者可用 sha256sum 与 sort 重建；它不指独立政策文档，因为在这个台子上检查器就是政策 | 任何引用与代码分离的政策文档的表的政策所有者 | §3 the unit of interoperability is a gap, not a certificate |
| GAP-23 | `policy_ref` | out_of_scope | 无对应 | 被签发的政策版本需要一个不是作者的签发方；我们自己能签的每个版本都会带上这张卡所描述的那个缺陷，所以留空，而不是用自签填上 | 签发政策版本的机构，或愿意把我们要求行的 verdict 当作其政策的读者 | §2 nothing in the answer requires trusting us |

人类签核位：________________（留空，直到持有人亲手签）
