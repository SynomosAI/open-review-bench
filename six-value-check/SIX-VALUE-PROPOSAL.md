# 四值到六值方案（提案，不改自家定稿）2026-12-15

## 一句话
核心四值不动（证据轴）；六值只作对外 profile，在证据齐全时多分两种处置：
**ALLOW / ALLOW_CONDITIONAL / ESCALATE / REFUSE / NOT EVALUABLE / STALE**
优先级：REFUSE > NOT EVALUABLE > STALE > ESCALATE > ALLOW_CONDITIONAL > ALLOW

- ALLOW_CONDITIONAL：证据齐、新鲜，但放行绑一个具名条件（补丁后复检、step-up 认证、限额内执行），条件未满足不得执行，满足后须留回执再转 ALLOW。
- ESCALATE：证据齐、新鲜，策略要求人来决定；不是证据不足（那是 NOT EVALUABLE），也不是拒绝。

## 对照
| 体系 | 值 | 缺什么 |
|---|---|---|
| LGD 四值 | ALLOW/REFUSE/NOT EVALUABLE/STALE | 处置动作不分（条件放行、升级人审都压进 ALLOW/NOT EVALUABLE） |
| WG2 D1 五值 | permit/remediate/block/escalate/indeterminate + stated absence 单列 | 无 STALE 单列；remediate 是动作不是裁决；缺席靠单列字段 |
| AMEP 三值 | 三值（竞品报告记：缺 STALE，过期与缺失同归 unresolved） | 过期/缺失不分 |
| continuity 四值 | 四值（报告记：PROVISIONAL 混装待锚定与过期） | 待锚定（未评估）与过期混装 |

## 映射（六值 → 各家）
- WG2：ALLOW→permit，ALLOW_CONDITIONAL→remediate，REFUSE→block，ESCALATE→escalate，NOT EVALUABLE→indeterminate，STALE→indeterminate+stated-absence 式单列 reason（WG2 无此值，映射表须明标 GAP，建议 WG2 补 stale reason）。
- AMEP：ALLOW/ALLOW_CONDITIONAL/ESCALATE 压回其正值侧、REFUSE 压回负值侧、NOT EVALUABLE 与 STALE 同归 unresolved——正是 AMEP 的已知缺口，映射表标出。
- continuity：NOT EVALUABLE 与 STALE 在其 PROVISIONAL 里混装，六值拆开即增值点。

## 向量验证
`six_value_check.py` 18 例（干净/伪造/撤销/越界/缺失/不可达/过期/边界等号/边界超一秒/升级/条件/修复后放行 + 6 例叠加优先级），2026-12-15 Linux x86_64 Python 3.12.3 同操作者双跑字节一致：
- six-value: 18/18
- always-allow control: 2/18
- 压回四值在 4/18 例丢处置信息（条件/升级被吞）——量化了六值的增量，也量化了代价。

## 诚实建议
1. 不改核心四值定稿：四值是证据语义，六值混入处置语义，混了会重蹈 WG2 remediate 的类（动作冒充裁决）。
2. 六值作 WG2-facing profile 递映射表：我们补他们的 STALE，他们补我们的处置分工，双方都不改自家。
3. ALLOW_CONDITIONAL 必须带 condition 字段+满足回执，否则退化成口头放行；ESCALATE 必须带升级对象与时限，超时未决转 STALE。
4. 采纳前不称六值已成立；先递 WG2 #15/#16 线程映射表，等主席态度。

## 每值后续措施（谁做 / 时限 / 证据 / 升级路径）

| 值 | 后续措施 | 谁做 | 时限 | 须留证据 | 升级路径 |
|---|---|---|---|---|---|
| ALLOW | 执行，事后抽查 | 执行点自动 | 即时 | 裁决记录+输入摘要+策略版本 | 抽查异常→REFUSE 复盘 |
| ALLOW_CONDITIONAL | 满足具名条件后执行（补丁复检/step-up/限额） | 条件责任人（具名） | 条件自带期限，过期转 STALE | condition 字段+满足回执+复检结果 | 条件未满足/逾期→STALE；条件被拒→REFUSE |
| ESCALATE | 人审决定 | 具名升级对象（角色非个人名） | 策略定时限（如 4h/24h），超时转 STALE | 升级单+人审决定+理由 | 超时→STALE；人审拒→REFUSE；人审批→ALLOW/条件 |
| REFUSE | 阻断，通知，留痕 | 执行点自动+安全岗复核 | 即时阻断，24h 内复核 | 拒绝理由码+证据摘要 | 申诉→人审；确认伪造→吊销流程 |
| NOT EVALUABLE | 补证据后重裁，不放行 | 证据责任方（登记/状态源） | 补证期限，逾期仍不放行 | 缺失清单+补证回执 | 补齐→重裁；源不可达持续→ESCALATE 运维 |
| STALE | 刷新证据后重裁，不放行 | 状态源/缓存责任方 | 新鲜度上限内刷新 | 刷新时间戳+新快照摘要 | 刷新失败→NOT EVALUABLE；反复过期→ESCALATE |

纪律：每值措施必须机器可查（责任角色、期限、证据字段齐全），缺一该裁决本身降为 NOT EVALUABLE。超时不自动放行，超时只转 STALE/NOT EVALUABLE。

## 全链六环节（2026-12-15 补）
六值不是孤立裁决，每环产出 typed finding，叠加按优先级取最高；任一环缺证据不放行。

| 环节 | 查什么 | 典型 finding→值 |
|---|---|---|
| 身份 identity | 登记唯一、密钥绑定、主体未换 | 未登记/注册表不可达→NOT EVALUABLE；密钥不符/主体被换→REFUSE；注册表过期→STALE |
| 证据 evidence | 摘要/签名可复算、完整性 | 伪造/摘要不符→REFUSE；缺失/部分/格式不可验→NOT EVALUABLE |
| 新鲜度 freshness | 真时间戳对上限，等号放行、超一秒过期 | 过期→STALE；未来时间戳→REFUSE；无时间戳/时钟不可信→NOT EVALUABLE |
| 撤销 revocation | state+checked_at+source，不可达≠未撤销 | 已撤销/封存前撤销→REFUSE；不可达/未查→NOT EVALUABLE；状态过期→STALE |
| 审计 audit | 裁决记录本身、义务完整、策略版本 | 记录缺失/义务不全/策略不明→NOT EVALUABLE；记录被篡改→REFUSE |
| 申诉 appeal | 证据环全过后才谈处置 | 人审/申诉待决→ESCALATE（须具名角色）；条件未满足→ALLOW_CONDITIONAL（须期限）；申诉逾期→STALE |

状态机：条件满足→ALLOW、超时→STALE；人审批→ALLOW/拒→REFUSE/超时→STALE；REFUSE 申诉→ESCALATE、推翻→ALLOW_CONDITIONAL（不直达 ALLOW，须复检）；STALE 刷新成→ALLOW/败→NOT EVALUABLE；ALLOW 事后审计异常或撤销通知→REFUSE。超时永不自动放行。

向量：`six_value_fullchain_check.py` 37 例（六环各例+边界等号/超一秒/未来时间戳+6 例跨环叠加）+12 状态转移，2026-12-15 Linux x86_64 Python 3.12.3 同操作者双跑字节一致：fullchain 37/37、transitions 12/12、always-allow 负对照 2/37、signature-only 4/37、boolean-collapse 12/37。

## 红队盲点轮（2026-12-15 补）
16 例新向量 `six_value_redteam_check.py`，双跑字节一致 16/16，always-allow 负对照 1/16，Linux x86_64 Python 3.12.3 同操作者：
TOCTOU 执行延迟超新鲜度须重裁→STALE；重放 nonce 已消费→REFUSE；时钟偏差超界→NOT EVALUABLE；条件满足无回执→NOT EVALUABLE、条件自证→ESCALATE 独立核；升级循环超时→STALE 不无限升级；申诉无新证据第三次→REFUSE 维持；部分证据→NOT EVALUABLE；祖先撤销叶新鲜→REFUSE；策略版本回滚→NOT EVALUABLE；审计分叉同 id 异摘要→REFUSE；条件扩 scope→REFUSE；升级给自己→NOT EVALUABLE；空 findings 永不 ALLOW。
