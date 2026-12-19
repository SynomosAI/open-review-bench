# Four-value receiver adjudication

English first, Chinese after. 英文在前、中文在后。

When an agent acts, the receiver decides from the record. Four outcomes,
because the receiver's next action differs for each:

- **ALLOW** — execute, and leave a receipt.
- **REFUSE** — do not execute; supplying more material cannot cure it.
- **NOT EVALUABLE** — evidence is missing; supply it and judge again.
  Missing evidence is not a pass.
- **STALE** — evidence was once valid but is too old; refresh it and
  judge again. Three-value schemes fold STALE into NOT EVALUABLE, which
  hides whether the next step is "supply" or "refresh".

| Result | Trigger | Real example | Receiver action | Curable |
|---|---|---|---|---|
| ALLOW | identity bound, scope covers the act, not revoked, status fresh, signature valid, chain complete | normal multi-hop chain, each hop only narrows scope, status checked 30s ago | execute, record receipt | n/a |
| ALLOW | multi-parent grant, intersection of scopes still covers the act | finance and business parents jointly authorise a payment inside the intersection | execute, record both parents | n/a |
| ALLOW | offline, cached status inside its freshness window | kiosk offline 2 minutes, cache TTL 5 minutes | execute, record cache age | n/a |
| REFUSE | any parent or leaf grant revoked | parent revoked at 10:00, child presents the old token at 10:01 | refuse | no, re-authorise |
| REFUSE | scope widened | parent allowed reading, child added writing or payment | refuse | no |
| REFUSE | expiry widened | parent grant ends 12:00, child wrote 18:00 | refuse | no |
| REFUSE | signature invalid or content tampered | amount or payee changed after signing | refuse | no |
| REFUSE | actor is provably not the grantee | grant issued to agent A, agent B presents it | refuse | no |
| REFUSE | replay | same receipt presented twice for payment or dispatch | refuse | no |
| REFUSE | audience or domain mismatch | grant for system A presented to system B | refuse | no |
| REFUSE | authority withdrawn before actuation | dispatch queued while valid, withdrawn before execution | re-check at actuation, refuse | no |
| NOT EVALUABLE | identity missing or unbound | "I am the assistant" with no verifiable agent identity | do not execute | yes, supply identity |
| NOT EVALUABLE | scope missing | identity present, no capability, limit or target stated | do not execute | yes, supply scope |
| NOT EVALUABLE | evidence empty | empty evidence, empty leaves, empty verifier object | do not execute | yes, supply evidence |
| NOT EVALUABLE | delegation chain broken or cyclic | A delegates to B, B delegates back to A; or a hop record is missing | do not execute | yes, complete the chain |
| NOT EVALUABLE | multi-parent conflict unresolved | one parent allows, the other's record is missing | do not execute | yes, supply the other parent |
| NOT EVALUABLE | malformed record | unparseable timestamp, malformed absence root, wrong field types | do not execute | yes, fix the format |
| NOT EVALUABLE | revocation status never checked | signature only; a signature proves issuance, not current validity | do not execute | yes, check status |
| NOT EVALUABLE | signature cannot be verified | unknown issuer or missing public key — not a bad signature | do not execute | yes, supply the key |
| STALE | grant expired | grant ended 12:00, actuation attempted 12:30 | do not execute | refresh or re-authorise |
| STALE | revocation status too old | status checked 1 hour ago, window is 5 minutes | do not execute | re-check status |
| STALE | freshness window exceeded | answer must be under 300s old, actual answer is 5400s old | do not execute | fetch again |
| STALE | offline cache past TTL | kiosk offline 2 hours, cache allowed for 5 minutes | do not execute | reconnect and refresh |
| STALE | parent heartbeat lost | parent agent silent, child credential still in date | do not execute | parent re-confirms |
| STALE | clock skew beyond bound | local clock drifted 4 minutes, expiry judgement unreliable | do not execute | resynchronise clock |
| STALE | policy or list version too old | last week's revocation list or superseded policy version | do not execute | update to current version |

Priority when several faults coincide: **REFUSE > NOT EVALUABLE > STALE
> ALLOW**. Revoked and stale is REFUSE, because refusal is final.
Missing identity and stale is NOT EVALUABLE, because freshness cannot be
judged for an unbound actor. Identity and scope present with only old
status is STALE, because one refresh settles it.

Run it: `python3 four_value.py --selftest` — expect `four_value
self-test 30/30`.

## 中文

接收方按记录裁决，四种结果对应四种下一步动作：**ALLOW** 执行并留
回执；**REFUSE** 明确拒绝，补材料救不回来（撤销、越权、签名无效、
重放、执行时授权已被撤回）；**NOT EVALUABLE** 证据不够，补齐后重判
（缺身份、缺范围、证据为空、链断裂或成环、从没查过撤销状态、签名
验不了）；**STALE** 证据曾经有效但太旧，刷新后重判（授权过期、状态
太旧、新鲜度超限、离线缓存超 TTL、心跳断了、时钟偏差超界、策略
版本太旧）。三值方案把 STALE 并进 NOT EVALUABLE，接收方不知道下一步
该补证据还是刷新状态。优先级：REFUSE > NOT EVALUABLE > STALE >
ALLOW。缺证据，不算通过。

## Mapping to prior schemes / 与既有方案映射

| Scheme | ALLOW | REFUSE | NOT EVALUABLE | STALE | Gap this profile fills |
|---|---|---|---|---|---|
| XACML | Permit | Deny | Indeterminate | — (NotApplicable = rule does not apply) | No stale outcome; no receiver next step |
| SAML authz decision | Permit | Deny | Indeterminate | — | No stale outcome |
| OCSP | good | revoked | unknown | thisUpdate/nextUpdate freshness, judged separately | Freshness separated, receiver action not specified |
| IETF evaluation-state drafts | established | negative input | could not be established | source freshness preserved | State preserved, not a runnable receiver matrix |
| This profile | ALLOW: execute + receipt | REFUSE: stop | NOT EVALUABLE: supply evidence | STALE: refresh | Four outcomes, four receiver next steps, priority REFUSE > NOT EVALUABLE > STALE > ALLOW |

中文：XACML 的第四值 NotApplicable 回答“规则不适用”，不是“证据太旧”；OCSP 分开状态与新鲜度，但没给接收方下一步；IETF 草案保留评估状态，但没落成可跑矩阵。本矩阵补接收方动作层，不称首创。

## v1.3 additions — per-gate record and a validity window (2026-12-20)

From *The Doctrine of Governance Determinability* v1.3, DOI 10.5281/zenodo.25432914; implemented in `publish/fixed-examples` v2.

- **A validity window is a field, not a footnote.** A determination record carries `evaluated_at`, `policy_time`, `valid_until`, `as_of`. If `as_of > valid_until` the outcome is **STALE** — the determination has lapsed and must be re-determined; it is not a standing ALLOW.
- **Per-gate result.** A determination reports one result per gate, in evaluation order — PASS / FAIL / NOT_EVALUATED — plus `first_blocking_gate`. Once a gate is not PASS, the later gates are NOT_EVALUATED (never reached), not a second rejection.
- **C5-stale-window** is the control case: every comparison passes, the window has lapsed, expected STALE.

中文：有效期窗口是字段（`valid_until` / `as_of`），过期即 STALE，不是永久 ALLOW；每道门单独报 PASS / FAIL / NOT_EVALUATED，第一道非 PASS 的门是 `first_blocking_gate`，后面的门是 NOT_EVALUATED（没跑到），不是第二次拒绝。
