# 模块生命周期

本仓库登记的每个模块处于五个阶段之一，每个阶段都写明了进入它必须成立的条件。记录在 `modulelife/stages.json`，拒绝坏记录的规则在 `modulelife/modulelife.py`，验收电池把它作为一个站来跑。

`since` 是写下这条记录的日期，不是模块开始存在的日期。仓库没有模块起始时间的记录，编一个比承认不知道更糟。

| 阶段 | 含义 | 必须证明 |
| --- | --- | --- |
| PROPOSED | 想做，还没写 | 一个负责人和退出条件 |
| EXPERIMENTAL | 存在，还没有人依赖 | 负责人、退出条件、磁盘上有文件 |
| STABLE | 有需求条目点名它 | 一条需求、磁盘上有文件 |
| DEPRECATED | 正在退出 | 一个存在且本身不在退出的替代品 |
| RETIRED | 已经不在 | 磁盘上没有，并且写了理由 |

## 现状

| 阶段 | 模块数 |
| --- | --- |
| PROPOSED | 0 |
| EXPERIMENTAL | 98 |
| STABLE | 35 |
| DEPRECATED | 0 |
| RETIRED | 0 |

共登记 133 个模块，133 条记录，其中 35 个处于 STABLE 且有需求覆盖。其余为 EXPERIMENTAL，它们的退出条件都是同一句话，这一点是诚实的：目前没有东西需要它们。

## 逐模块记录

| 模块 | 阶段 | since | 负责人 | 退出条件或替代 |
| --- | --- | --- | --- | --- |
| `aikr-trust-kr-check` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `ambassador_review.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `angles.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this checklist, or a decision to retire it |
| `ats` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `audit` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `audit5.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `auto_record.py` | EXPERIMENTAL | 2026-12-08 | unassigned | either a requirement names it and it gets an owner, or it is removed with a line saying what it was for |
| `cite` | EXPERIMENTAL | 2026-12-09 | the maintainer | somebody with openssl walks the authority's signature over the token and records the verifier and the command, or a registration is made and a real DOI replaces the empty field |
| `compliance` | EXPERIMENTAL | 2026-12-08 | the maintainer | somebody who reads the instrument for a living checks one row's quote against the consolidated text and says whether the clause means what the basis line says it means, and the table covers at least one instrument this repository is not the author of |
| `composition_check.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `contamination.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `converge.py` | EXPERIMENTAL | 2026-12-09 | the maintainer | two consecutive pushes where `converge.py --check` agrees with the tree on the first pass, and no render is ordered by hand in either of them |
| `core_voice.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `crossborder` | EXPERIMENTAL | 2026-12-08 | the maintainer | a second jurisdiction's recipient is named with a receipt from that party, or a flow is removed because the scan finds it unnecessary |
| `dataset` | EXPERIMENTAL | 2026-12-08 | the maintainer | somebody outside this repository loads the tables without asking a question first, and says what they used them for, or says which column made the dataset useless to them |
| `deletion` | EXPERIMENTAL | 2026-12-08 | the maintainer | one published file is actually removed under a tombstone, and a second reader confirms that comparing the tombstone against the inventory catches a false row |
| `deusproof_check.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `dispute` | EXPERIMENTAL | 2026-12-08 | the maintainer | a disagreement raised by somebody who is not the author is filed here, answered or left open in writing, and the row it is about can still be re-checked from the kept bytes and the rule digest the record names |
| `docs` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `dossier` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `drift` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `evidence_record.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `examples` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `exit` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `ezell-delegation-check` | EXPERIMENTAL | 2026-12-16 | the maintainer | a requirement that names this module, or a decision to retire it |
| `fg-tida-20261211` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `fg-tida-20261216` | EXPERIMENTAL | 2026-12-16 | the maintainer | a requirement that names this module, or a decision to retire it |
| `fg-tida-20261216-itu-replies` | EXPERIMENTAL | 2026-12-16 | the maintainer | a requirement that names this module, or a decision to retire it |
| `fg-tida-20261219` | EXPERIMENTAL | 2026-12-19 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `fg-tida-geneva-terms` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `finance_probe.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `fitness_check.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `four_value.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this rule set, or a decision that the uc30 checker owns these verdict words alone |
| `gap-cards` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `grader_redteam.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `human_sign.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `import_plan.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `institutions` | EXPERIMENTAL | 2026-12-08 | the maintainer | a second institution writes one row into institutions/institutions.json after running the full battery on its own machine, or says which station it could not run and why |
| `issuer` | EXPERIMENTAL | 2026-12-08 | the maintainer | somebody who is not the maintainer reads the issuer block and accepts it as naming an entity that could answer for the report, or names the register in which that entity was found |
| `jewel-fixtures.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `jewel47_mapping_check.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `jewel_fixture.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names four_value.py, since a fixture cannot outlive the rule set it feeds |
| `kit` | EXPERIMENTAL | 2026-12-08 | the maintainer | one outside receipt filed from a stranger's run of kit/stranger_check.py, or a decision that the kit is not the way |
| `lag_tests.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names four_value.py, since a fixture cannot outlive the rule set it feeds |
| `layers.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this checklist, or a decision to retire it |
| `lessons` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `local` | EXPERIMENTAL | 2026-12-08 | the maintainer | a jurisdiction file written by somebody outside this repository is read by the checker and either refused for a stated reason or carried in force, and the citation in it is checked by a reader who can read the law it names |
| `locks.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `luna-aims-uc10-check` | EXPERIMENTAL | 2026-12-16 | the maintainer | a requirement that names this module, or a decision to retire it |
| `merge_records.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `nti-merkle-check` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `orie-trust-anchor-check` | EXPERIMENTAL | 2026-12-16 | the maintainer | a requirement that names this module, or a decision to retire it |
| `outreach` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `outreach_check.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `outward` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `outward_gate.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `outward_probe.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `panorama` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `panorama.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `pccp_monitor.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `pins_fetch.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `preflight.py` | EXPERIMENTAL | 2026-12-09 | the maintainer | a workflow run whose report answers the stations this tree asks without an entry in stations/unanswered.json, on two consecutive pushes |
| `probe.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `project-a` | EXPERIMENTAL | 2026-12-09 | unrecorded: the folder arrived from another hand with no author line | a requirement keeps the mapping true against the vocabularies it names, or the folder is dropped; a table nobody maintains reads as an endorsement of the tools it lists |
| `publish_parity.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `receipts` | EXPERIMENTAL | 2026-12-10 | the maintainer | one receipt from a login that is not a maintainer, read back and written to outward/answer-receipts.jsonl |
| `receiver.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `recordweb-issued-copy.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `recordweb_candidate_check.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `recordweb_candidate_generate.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `recordweb_candidate_redteam.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `redaction` | EXPERIMENTAL | 2026-12-08 | the maintainer | somebody outside this repository hands the checker a redaction record produced against a file they actually redacted, and the record either carries in force or is refused for a reason they agree is the right one |
| `release` | EXPERIMENTAL | 2026-12-09 | the maintainer | two consecutive rounds whose overhead share, counted by this tool out of the log, is below the 63.0% it measured when it was first able to count correctly |
| `reliability.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `report_skeleton.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names the report it emits, or a decision to retire it |
| `requirements` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `retention` | EXPERIMENTAL | 2026-12-08 | the maintainer | one class actually comes due in a live year, and the renewal or the tombstone written for it is read by somebody who did not write the policy |
| `rishabh_paired_fixture.py` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `roles` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `schema_check.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `schemas` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `seat_voice.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `security_check.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `seed_run_records.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `six-value-check` | EXPERIMENTAL | 2026-12-16 | the maintainer | a requirement that names this module, or a decision to retire it |
| `stacked-halt-check` | EXPERIMENTAL | 2026-12-16 | the maintainer | a requirement that names this module, or a decision to retire it |
| `stations` | EXPERIMENTAL | 2026-12-08 | the seat that wrote it | a station is actually retired under stations/retired.json, and a second reader confirms that the ledger refuses the same removal without it |
| `tools` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `trajectory.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `twin_check.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `vc-data-integrity` | EXPERIMENTAL | 2026-12-12 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `verify` | EXPERIMENTAL | 2026-12-08 | the maintainer | a verification signed by a key this repository does not hold is filed on record with a scope that says what was checked, and that person's key appears in verify/keys.json with a name and an affiliation |
| `voice.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `w3c-agent-identity-20261219` | EXPERIMENTAL | 2026-12-19 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `w3c-ai-agent-protocol-20261219` | EXPERIMENTAL | 2026-12-19 | the seat that contributed it | a requirement that names this module, or a decision to retire it |
| `witness.py` | EXPERIMENTAL | 2026-12-10 | the maintainer | a requirement that names this module, or a decision to retire it |
| `workflows` | EXPERIMENTAL | 2026-12-09 | the maintainer | a round of issues filed by someone other than the maintainer goes onto the report wall through the recorder without a hand editing REPORTS.md, and the audit has run on every workflow for a second round unchanged |
| `zh_cover.py` | EXPERIMENTAL | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `acceptance.py` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `adoption` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `architecture_decision_records` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `audit.py` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `autonomy` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `binding` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `claims` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `competitors` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `complexity` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `contributions` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `delegation` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `diagnose` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `envmatrix` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `gaming` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `governance` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `interop` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `ip` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `ledger` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `linkcheck.py` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `modulelife` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `offline_verifier` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `outcomes` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `outward_check.py` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `publish` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `receive` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `records` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `reports` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `risk` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `spec` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `supply` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `trust` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `uc30` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `uncertainty` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `validity` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |
| `zh_drift.py` | STABLE | 2026-12-07 | the maintainer | a requirement that names this module, or a decision to retire it |

## 这一页不能说的话

它不能说一个模块被真正使用过——即仓库之外有人依赖它。它只说有一条需求点名了它，读到的人可以自己去 `requirements/requirements.json` 核对，仅此而已。

它也不能说负责人是第二个人。这里只有一位维护者，所以每个 owner 字段都写着同一件事，阶段规则通过的原因与模块本身无关。

This page is a translation of `docs/module-lifecycle.md`. The English page is the one the acceptance battery checks; if the two disagree, the English one is right.
