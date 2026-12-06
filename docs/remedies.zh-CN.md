# 怎样才算修好

每个原因码一句。检查器说哪里不对，这一页说该改什么。由 `uc30/tools/remedies.py --render` 从 `uc30/remedies.json` 生成——改表，不要改这一页。

| 原因码 | 该改什么 |
|---|---|
| `AUTHORITY_NOT_CURRENT` | 把该证据项的 authority_ref 改成本次运行的 grant_id；或者重开一次引用它实际所用授权的运行。 |
| `BATCH_ROOT_ABSENT` | 写上 batch.root，用现有叶子算出来——不要手填。 |
| `BATCH_ROOT_MISMATCH` | 用当前叶子重算 root；叶子改过，root 就必须跟着改。 |
| `CLAIM_TOO_THIN` | 让主张至少有三个不同的实词：谁、做了什么、对什么、凭什么。 |
| `CLAIM_UNMAPPED` | 在主张里点名一个 item_id 或证据项，让主张指到记录里的东西上。 |
| `CONSISTENCY_INVALID` | 重算一致性证明，或者把 batch.prev 指向这棵树真正延续的某个更早的根。 |
| `CONSISTENCY_UNSTATED` | 在 batch.prev 里写 size 与 root；没有更早的树时，整个 prev 省掉，而不是留空。 |
| `DUPLICATE_ITEM` | 把共用同一个 item_id 的两项合并，或者给其中一项新 id。 |
| `EVIDENCE_TYPE_UNBOUND` | 给该项写 declared_type，值等于 lifecycle.requirements 里指向它的那个要求名。 |
| `INCLUSION_MISMATCH` | 用当前叶子重算证明路径上的兄弟哈希。 |
| `INCLUSION_PROOF_INVALID` | 重建包含证明：路径长度要对，兄弟哈希按树的顺序排。 |
| `JURISDICTION_EVIDENCE_MISSING` | 为 lifecycle.jurisdictions 里每个辖区补一个证据项，并在 jurisdiction_evidence 里各自指到。 |
| `KIND_NOT_IN_TAXONOMY` | 把 kind 改成分类型表里已有的类型，表在 SCOPE.md。 |
| `LIFECYCLE_ABSENT` | 写上 lifecycle.stage 与非空的 requirements；确实不适用时，写 stage="not-applicable" 并给出 why。 |
| `LIFECYCLE_NOT_APPLICABLE_UNREASONED` | 在 lifecycle.why 里写一句：这个阶段为什么不适用于这份工作。 |
| `ORDER` | 把 produced_at 挪到 batch.committed_at 之前，或者提交一个更晚、把该项包含进去的批。 |
| `ORDER_UNSTATED` | 给每个证据项写上 produced_at。 |
| `PASSPORT_MISMATCH` | 让 passport.subject 等于本次运行的 subject，或者删掉 passport。 |
| `PREDECESSOR_DIGEST_MALFORMED` | 把 predecessor_digest 写成 sha256:<64 位小写十六进制>。 |
| `PREDECESSOR_DIGEST_MISSING` | 补上 lifecycle.predecessor 所指那份记录的 sha256 摘要。 |
| `PRODUCER_NOT_ENROLLED` | 让 produced_by 指向 registry 里确实登记过的成员 id。 |
| `REGISTRY_ROOT_MISMATCH` | 用当前 registry 重算注册表根，再把那个值写进去。 |
| `SCOPE_NOT_COVERING` | 把该项需要的动作加进 grant.scope，或把这份工作挪到覆盖它的授权下。 |
| `STAGE_EVIDENCE_MISSING` | lifecycle.requirements 里每个名字，都要在 provided 里指到一个存在的证据项。 |
| `STAGE_EVIDENCE_TYPE_MISMATCH` | 让被指项的 declared_type 等于指向它的要求名；名字错的话，改 provided 里的键。 |
| `STAGE_TRACE_MISSING` | 写上 lifecycle.predecessor，指向上一阶段那份记录。 |
| `STAGE_UNKNOWN` | 把 lifecycle.stage 设成已声明的阶段之一，并给非空的 requirements。 |
| `STAKEHOLDER_EVIDENCE_MISSING` | 每个 stakeholder 都要在 stakeholder_evidence 里指到一个存在的证据项。 |
| `STATE_VERSION_MALFORMED` | 把 state_version 写成 v 加整数，例如 v3。 |
| `STATE_VERSION_MISSING` | 在记录上写 state_version。 |
| `STH_INVALID` | 用持有者的私钥重签树头；签名覆盖版本、类型、时间、大小、根这五段带长度前缀的字节，不是 JSON。 |
| `STH_KEY_ID_ABSENT` | 给树头写 key_id：公钥的摘要，算法同 key_id_of。 |
| `STH_KEY_ID_MISMATCH` | 让 sth.key_id 等于用 --sth-key 传入的受信公钥算出的 key_id。 |
| `STH_MISMATCH` | 让树头的 size 与 root 等于本批的 size 与 root。 |
| `STH_UNVERIFIABLE` | 用 --sth-key 传入受信公钥；没有公钥，本台不会假装验过签名。 |
| `STRUCTURE_INVALID` | 按 uc30-record.schema.json 补齐字段与类型；消息里点的是第一个不合格的。 |
| `VERIFIER_INCOMPLETE` | 写上 verifier.name、verifier.version，以及至少一个读者能核的地址。 |
