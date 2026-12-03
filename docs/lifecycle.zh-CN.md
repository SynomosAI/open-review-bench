# 八个阶段与一层供应商

这是走向全生命周期的第一个增量，本页请先读这几句再读数字：命名了 8 个阶段，
每个阶段一条义务、两类证据；供应商只有一层、五项检查。19 条夹具判出 5 通过、3 不通过、
11 判不了。理由码 14 个，每一个都有夹具能触到。

## 它要记录持有什么

| 阶段 | 义务 | 该阶段要问什么 | 记录必须带的证据 | 写明的出处 |
|---|---|---|---|---|
| `design-input` | D1 | 器械是用来做什么的、必须做到什么，在造之前就写明 | `intended-use-statement`、`design-input-list` | MDR Annex II 1.1 |
| `risk-management` | R1 | 每个已识别的危害都有控制措施，并留下剩余风险的决定 | `hazard-log`、`risk-control-record` | ISO 14971 clause 4-7 |
| `verification-validation` | V1 | 需求对着输出验证过，也对着预期用途确认过 | `verification-report`、`validation-report` | IEC 62304 clause 5.5-5.7 |
| `clinical-evaluation` | C1 | 临床证据支持预期用途，或缺它的理由成立 | `clinical-evaluation-report`、`literature-review` | MDR Annex XIV Part A |
| `manufacturing-transfer` | M1 | 制造器械的工艺有规定，转到该工艺的过程有记录 | `process-specification`、`transfer-record` | ISO 13485 clause 7.5.1 |
| `labelling-udi` | U1 | 标签与唯一器械标识跟登记的一致 | `label-proof`、`udi-record` | MDR Article 27 |
| `post-market-surveillance` | P1 | 上市之后的事件被收集，收集计划当前有效 | `pms-plan`、`event-log` | MDR Article 83-86 |
| `change-control` | X1 | 对器械或工艺的变更，在生效之前评估过 | `change-request`、`impact-assessment` | ISO 13485 clause 7.3.9 |

出处一栏写的是义务来自哪份文件。写出来源不等于实现它：这里不复刻任何监管正文，被本模块判过的记录也不是任何监管提交物。

## 供应商这一层

供应商记录写明供应商、层级、带有效期的资质证据、带有效期的审核、部件是否关键、有变更时的变更通知，以及层级高于一层时的传导清单。

| 检查 | 它拒绝什么 |
|---|---|
| 层级 | 不说清供应商在第几层的记录 |
| 资质 | 没有编号、没有类别、或没有有效期的证据 |
| 审核 | 有效期早于 2026-12-03 的审核 |
| 变更通知 | 关键部件动了却没有通知 |
| 传导 | 层级高于一层却没有传导清单 |

## 它不做什么

- 不判断义务在实质上是否被满足。`pass` 只表示记录持有让主张可判的部件，不表示主张为真。
- 警戒（事件报告）不是一个阶段。夹具里故意放了一条未知阶段的记录，未建模的阶段被拒，而不是被猜。
- 夹具里只出现一个器械类别（IIa）。其他类别承担其他义务。
- 供应商只有一层。供应商的供应商、外包过程、原产国，都没有建模。
- 没有真实供应商记录、没有真实器械记录、也没有任何监管方参与。

## 怎么跑

```
python uc30/lifecycle/run_lifecycle.py            # 判夹具，打一行回执
python uc30/lifecycle/run_lifecycle.py --json     # 同样的内容，给机器读
```

回执行：`lifecycle v1 stages=8 codes=14 records=19 ... result=PASS`。
