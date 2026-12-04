# 十三个阶段、四类器械、三级供应商与一条闭环流程

这是走向全生命周期的第一个增量，本页请先读这几句再读数字：命名了 13 个阶段，
每个阶段一条义务与若干证据；供应商分三级、10 项检查。113 条夹具判出 32 通过、28 不通过、
53 判不了。理由码 49 个，每一个都有夹具能触到。

本轮补掉一处漏洞：阶段证据的日期以前只查空不空，`"at": "not-a-date"` 是个字符串，于是判 pass。日历产不出的日子现在与没有日子同罪——`L06` 证据无日期——`"2026-02-31"` 同理被拒。空值在这里仍然允许：有三条夹具就是靠留空表示“没日期”，在使用点上被判、那是对记录的判断，不是对日期写法的判断。

同样的问题问证据：一条证据是“是什么、指向什么、什么时候”。其中“是什么”从来没人要求，于是一条没写种类的证据不支持任何要求、被无声丢掉。现在判 `L13`（evidence-kind-absent）——除非它正是某项必需种类唯一的证据，那时先触发 `L05`，因为那说明这份记录根本没有证据，而不是有一条坏证据。

还有引用本身。这里没有任何东西能打开 `doc/c10ii-0`——仓库里没有文档库，所以“解析不到”根本不是一个能跑的测试。仍然成立的是：过去对引用的唯一问题就是“空不空”，于是一串四十个 x 也能当引用躺在记录里。现在判 `L14`（evidence-ref-malformed）：这串字必须由本集使用的一个命名空间（`doc`、`cert`、`audit`、`capa`、`flow`、`cn`、`verify`、`process`）、一个斜杠和一段词组成。这比“能解析”弱，而且就这样写明：它只保证长得像引用，不保证引用存在。

同一条规则，补到还没查的地方：闭环的四个步骤，以及供应商的资格、审核、变更通知、工序记录、下传、上行链条、验证这些引用，过去都只被问“空不空”。现在分别判 `F14`（step-ref-malformed）与 `S23`（ref-malformed）——新开码而不是复用，因为“这一步没有引用”和“这一步的引用不是引用”是两句话。至此引用这一族关掉了：静默的引用用例从 56 个变成 0，页面就这么写，不留一个数让它自己漂。报告的 `closure_ref` 不属这一族：它指向本记录集里的一条记录，由 `R02` 判能不能解析，不靠形态。
它要记录持有什么之前，先说一处本轮补掉的：闭环的每一步是“引用、日期、执行人”三件，其中执行人以前可以不写。把核实效性那一步的执行人留空，自核校验就没有可比的对手，于是一条规则靠少说一句就被绕过去了。现在不写执行人的步骤判 `F13` step-unattributed——不是 `F05`，因为步骤在、只是匿名，这和“步骤不存在”是两件事。
同一族里还有一处：闭环拿自己的预期用途和警戒记录里的那一句相比，两个空值相比是相等的。两边都留空，检查就过了。`F11` 现在同时管“写的是两个不同的用途”和“有一边没写”，这正是报告侧 `R05` 早就这么做过的——同一件事，两边用同一个判法。
还有一个是靠“去找这个形状”而不是“等它出现”找到的：阶段判器拿 owner 和 approver 比，防的是自己批自己；一个空的 owner 与具名的 approver 不相等，于是过了。空 owner 现在判 `L12`（owner-absent）。同一个形状已经出现三次，所以不再一个一个抓：`--guards` 直接读判器源码，找出所有“两个都来自记录的值相比”的地方，凡是没有在旁边写明理由的一律拒。现在共三处，每处都有理由，这个清单不可能悄悄变长。
现在它一共十二处，两种形状：三处是两个记录值互比，九处是一个记录值与具名字面量相比——空值落在哪个分支就落在哪个分支。每一处都有理由。

还有一个该用来折算每个 `pass` 的数字：`--nested` 逐个改动列表与对象字段内部的值，5,208 次里有 40 次仍然判 pass——流转链点名了一个哪条链里都没有的供应商、某一步没有任何人执行。这些子字段只被检查了类型，之后就没人再看。这个数由工具自己打印，所以它不会无声地变，而且分三段打印：`open=none`、`declared=by=34@E6`、`by_design=supplier=6`。这 6 个不是漏洞：二级供应商的向下流转可以点名一个本记录集里没有记录的当事方——你把要求下发给你不审的供应商，夹具 `S7-tier2-flowdown` 就把这钉成 pass；向上的 `chain` 规则刻意相反。那 34 个是“名字在、但无法证明是真的”：要核它得有人员台账，而台账是本仓库之外的输入。这一条写在 `uc30/SCOPE.md` 的排除项 `E6` 里，诊断会把标记一起打印，让这句话可以追溯；`acceptance.py` 若在 `SCOPE.md` 里找不到 `E6` 就拒收回执。所以打折数字里每一项都有出处，`open=none` 说明没有东西藏在总数里。

有两族已经关掉，页面不再带着它们的数：`ref`（150→56→0，跨三个判器）与 `kind`（108→78→0）。一个名字现在只有在阶段文件里声明过才算一种证据——`L15`（evidence-kind-unknown），供应商资格是 `S24`。在此之前任何字符串都算：一条证据可以把种类写成四十个 x，对任何要求都不匹配，记录照样 pass，因为没人拿一个不认识的名字去和任何东西比较。声明的清单里保留了同一张证书的两种写法（`iso-13485-cert`、`iso-13485-certificate`），因为夹具里两种都在用；这处重复写在阶段文件里，没有抹平——一个悄悄接受同义词的词表，什么也查不了。

把这一步变成读数而不是猜测的是 `--kinds`：它一次清空一条证据的种类，把结果分成三类——guarded（有规则拒收这份记录）、shadowed（另有证据仍带着某必需种类，这条并无依赖）、unguarded（记录仍然 pass 而要求没被满足，也就是旧缺陷的形状）。第三类在本轮规则之前是 0，之后被断言仍为 0：所以这句话是读数，不是指望。

这些标签不是随手写的字。`uc30/SCOPE.md` 里每一条排除、每一条“设计内”的 pass 都带一个标记，`python uc30/lifecycle/scope_check.py --check` 把两张表双向对到一起：回执打印的标签必须在声明里存在，声明里带 claim 的标记必须真被某次运行打印，没被测量的标记必须在同一行给出理由。“有标签没出处”和“有声明没人引用”是同一处漂移的两个方向，所以一个检查同时拒两种。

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
| `vigilance` | G1 | 严重事件在监管允许的时限内上报了 | `incident-report`、`trend-report` | MDR Article 87 |
| `software-update` | O1 | 软件变更在发布之前，评估过它对器械的影响 | `change-impact-analysis`、`regression-report` | IEC 62304 clause 6.2 |
| `periodic-re-evaluation` | E1 | 临床评价对着上市后数据重新看过 | `ce-update`、`pms-feed` | MDR Article 61(11) and Annex XIV |
| `packaging-sterility` | K1 | 无菌屏障就所声称的货架期做过验证 | `sterility-validation`、`shelf-life-study` | MDR Annex I 11.5 / ISO 11607 |
| `distribution-traceability` | T1 | 每一台从放行到收货方都能追到 | `distribution-record`、`udi-carrier-proof` | MDR Article 25 and Article 27 |

出处一栏写的是义务来自哪份文件。写出来源不等于实现它：这里不复刻任何监管正文，被本模块判过的记录也不是任何监管提交物。

## 类别加什么

类别只加证据，不加阶段：阶段要求什么，类别再要求一两件，因为义务更重。

| 器械类别 | 类别额外要求的证据 |
|---|---|
| `IIa` | 无 |
| `IIb` | `classification-rationale` |
| `III` | `classification-rationale`、`notified-body-opinion` |
| `IVD` | `analytical-performance-report`、`classification-rationale` |

这张表是为夹具写的工作清单，不是任何监管分类规则的转写。本模块不认识的类别被拒（`L11`），不取默认值。

## 供应商的三层

供应商记录写明供应商、层级、带有效期的资质证据、带有效期的审核、部件是否关键、有变更时的变更通知、哪个过程外包了，以及向下一层传导了什么；三级记录还须写出上方的链条，每一环必须解析到本记录集内的供应商。不跨集取数，所以这是同一记录集内的链条解析，不是跨集逐层传导。

| 检查 | 它拒绝什么 |
|---|---|
| 层级 | 不说清供应商在第几层的记录 |
| 资质 | 没有编号、没有类别、或没有有效期的证据 |
| 审核 | 有效期早于 2026-12-03 的审核 |
| 变更通知 | 关键部件动了却没有通知 |
| 传导 | 二级供应商没有传导清单 |
| 外包过程 | 标了外包、却没有点名该过程的记录 |
| 传导条目 | 既没写下一层供应商、也没写编号的条目 |
| 链条 | 三级记录对上方的层级一字未提 |
| 链条环节 | 环节指向记录集里没有的供应商，或指向自己 |
| 三级管控 | 三级的外包过程没有写明下一层是怎么被管控的 |

## 现场安全纠正措施怎么算关闭

纠正措施按流程判、不按阶段判：四个带日期的步骤，顺序要是人能真跑出来的；关闭日期不能早于有效性验证；有效性要由动手的人以外的人来验。

| 步骤 | 记录必须显示什么 |
|---|---|
| `containment` | 受影响的货就地拦住，带日期 |
| `root-cause` | 为什么会发生，带日期 |
| `action` | 改了什么、谁改的，带日期 |
| `effectiveness` | 有人查过这个改动确实管用，带日期 |

记录还须点名打开它的那条警戒记录：没点名是 `F09`，点名但解析不到本记录集里的警戒记录是 `F10`，两边讲的是不同预期用途是 `F11`。和供应商链条一样，这是同一记录集内的解析，不是跨集连接。

## 严重事件报告

链条上第三件记录是报给主管机关的报告：须点名它所属的闭环（`R01`、`R02`）、带事件描述与严重性分类（`R04`）、器械与该闭环一致（`R05`），并在阶段文件按它的严重性分类给出的期限内到达（`R03`）。期限是文件里的数据、不是代码里的常数：严重事件 15 天、严重公共卫生威胁 2 天、致死或健康状况意外严重恶化 10 天；文件没给期限的分类被拒（`R06`），不默认成严重事件的期限。

三个数字是有锚的，不是凭记忆写的。从本轮起还双向核对：既核每个引文自己的说明里写的天数，也核引文这句原文里写没写这个天数。把严重事件改成 14 天而引文仍写 15 天会被拒（`windows=3/fail`），删掉某条引文却留着它对应的期限同样被拒。

> Manufacturers shall report any serious incident as referred to in point (a) of paragraph 1 immediately after they have established the causal relationship between that incident and their device or that such causal relationship is reasonably possible and not later than 15 days after they become aware of the incident.
>
> ——《欧盟条例 2017/745》第 87 条第 3 款

> Notwithstanding paragraph 3, in the event of a serious public health threat the report referred to in paragraph 1 shall be provided immediately, and not later than 2 days after the manufacturer becomes aware of that threat.
>
> ——《欧盟条例 2017/745》第 87 条第 4 款

> Notwithstanding paragraph 3, in the event of death or an unanticipated serious deterioration in a person's state of health the report shall be provided immediately after the manufacturer has established or as soon as it suspects a causal relationship between the device and the serious incident but not later than 10 days after the date on which the manufacturer becomes aware of the serious incident.
>
> ——《欧盟条例 2017/745》第 87 条第 5 款

于 2026-12-04 读取自 <https://www.legislation.gov.uk/eur/2017/745/chapter/VII/adopted/data.xht>。只读了采用文本的一个镜像；本次会话里 EUR-Lex 返回空正文，所以这段只有单一来源。句子逐字照录，不是转述。

## 它不做什么

- 不判断义务在实质上是否被满足。`pass` 只表示记录持有让主张可判的部件，不表示主张为真。
- 阶段表是工作清单，不是监管清单：未建模的阶段被拒，不被猜（夹具里就有一条未知阶段的记录）。
- 夹具里出现四个器械类别；这张类别映射是工作清单，不是 Annex VIII 的转写，集外的类别被拒（`L11`）。
- 供应商到三层，但只在一个记录集内解析：跨记录集的供应商的供应商、原产国、过程验证链，都没有建模。
- 闭环与报告都只按编号相连，且在同一记录集内：不追被指向记录自身的证据，不建模召回。
- 没有真实供应商记录、没有真实器械记录、也没有任何监管方参与。

## 怎么跑

```
python uc30/lifecycle/run_lifecycle.py            # 判夹具，打一行回执
python uc30/lifecycle/run_lifecycle.py --json     # 同样的内容，给机器读
python uc30/lifecycle/run_lifecycle.py --codes    # 表里每个码都确实有分支产生
```

回执行：`lifecycle v1 stages=13 codes=49 records=113 graded=113 ungraded=0 records_sha256=84634ab17efa5375 set_completeness=no-assertion ... result=PASS`。

`graded` 是带了答案（`expect`）的记录条数，`ungraded` 是其余。答案是我出的，不是世界给的：别人交来的一批记录没有答案，而本轮之前，缺答案会被读成“期望值是空字符串”，于是每条判词都和它不一致，这个检查器只可能指向自己的夹具。没有答案现在就是没有答案：这些记录照样被判定、照样计数，但不参与评分，也不会让这次运行失败。`unreached_codes` 同理——有答案时，一个没人触到的码是夹具的缺口；没有答案时，它只是“本次能查什么”的说明，照印，但不算在数据头上。

`records_sha256` 是记录文件**按字节**（解析之前）的前 16 位十六进制：对集合的主张，是对**那个文件**的主张；回执只写条数的话，两个都是 105 条的不同文件就能互相顶替。四个诊断回执（`mutation`、`reverse`、`vacuity`、`metamorphic`）也带着它：一个空位数，若不说清楚是在哪一批记录上数出来的，就是一句没有对象的话。五个模式都接受 `--records <路径>`——本轮之前四个诊断在解析该参数之前就去读随仓夹具了，于是在“数字最没法核对”的那些运行里，这个参数被静默忽略。诊断模式还拒收 `--completeness`，因为诊断不是对某个集合的判决。

`set_completeness` 说的是**记录集**，不是某一条记录，词也不是我造的：SPDX 3 里一个集合要么完整、要么已知不完整、要么两种都不主张。本次取第三种。`--completeness complete`（或 `incomplete`）必须同时给出 `--basis` 说明理由、并给出 `--basis-file` 指向那份理由本身，否则直接拒跑——文件内部没有任何东西能证明这批记录就是全集，是有人挑的，回执应当这么说。只给一句话是不够的：四十个字谁都能在一秒钟里打出来，而这恰好是读者最无法从数据内部核对的那条主张，所以它必须指向一份能打开、能算哈希的实物（少于 200 字节的文件、读不出来的路径、以及拿记录文件本身当依据，三种都当场拒绝）。被接受的主张会印出 `basis_chars`、`basis_sha256`（依据句的前 16 位指纹）、`basis_file` 与 `basis_file_sha256`（实物文件的前 16 位指纹），这样日后能拿出那份文件来对上；没有依据的主张，这四项都不出现。

## 哪些义务有引文，哪些是我写的

十三个阶段里有六个带一句引自《欧盟条例 2017/745》第 10 条的原文；另外七个没有句子支撑，在这里点名列出，而不是混进计数里。

> Devices shall achieve the performance intended by their manufacturer and shall be designed and manufactured in such a way that, during normal conditions of use, they are suitable for their intended purpose.
>
> ——第 Annex I 1 条，对应阶段 `design-input`

> Manufacturers shall establish, document, implement and maintain a system for risk management as described in Section 3 of Annex I.
>
> ——第 10(2) 条，对应阶段 `risk-management`

> Manufacturers shall conduct a clinical evaluation in accordance with the requirements set out in Article 61 and Annex XIV, including a PMCF.
>
> ——第 10(3) 条，对应阶段 `clinical-evaluation`

> Manufacturers shall ensure that procedures are in place to keep series production in conformity with the requirements of this Regulation.
>
> ——第 10(9) 条，对应阶段 `manufacturing-transfer`

> Manufacturers shall ensure that the device is accompanied by the information set out in Section 23 of Annex I in an official Union language(s) determined by the Member State in which the device is made available to the user or patient.
>
> ——第 10(11) 条，对应阶段 `labelling-udi`

> Manufacturers of devices shall implement and keep up to date the post-market surveillance system in accordance with Article 83.
>
> ——第 10(10) 条，对应阶段 `post-market-surveillance`

> Changes in device design or characteristics and changes in the harmonised standards or CS by reference to which the conformity of a device is declared shall be adequately taken into account in a timely manner.
>
> ——第 10(9) 条，对应阶段 `change-control`

> Manufacturers shall report any serious incident as referred to in point (a) of paragraph 1 immediately after they have established the causal relationship between that incident and their device or that such causal relationship is reasonably possible and not later than 15 days after they become aware of the incident.
>
> ——第 Art.87(3) 条，对应阶段 `vigilance`

> For devices that incorporate software or for software that are devices in themselves, the software shall be developed and manufactured in accordance with the state of the art taking into account the principles of development life cycle, risk management, including information security, verification and validation.
>
> ——第 Annex I 17.2 条，对应阶段 `software-update`

> Manufacturers of class IIa, class IIb and class III devices shall prepare a periodic safety update report ('PSUR') for each device and where relevant for each category or group of devices summarising the results and conclusions of the analyses of the post-market surveillance data gathered as a result of the post-market surveillance plan referred to in Article 84 together with a rationale and description of any preventive and corrective actions taken.
>
> ——第 Art.86(1) 条，对应阶段 `periodic-re-evaluation`

> Devices labelled as sterile shall be processed, manufactured, packaged and, sterilised by means of appropriate, validated methods.
>
> ——第 Annex I 11.5 条，对应阶段 `packaging-sterility`

> The Unique Device Identification system ('UDI system') described in Part C of Annex VI shall allow the identification and facilitate the traceability of devices, other than custom-made and investigational devices, and shall consist of the following:
>
> ——第 Art.27(1) 条，对应阶段 `distribution-traceability`

引文读自这些捕获文件，每个文件都写明自己的来源：
> <https://www.legislation.gov.uk/eur/2017/745/annex/I/adopted>
> <https://www.legislation.gov.uk/eur/2017/745/article/10/adopted>
> <https://www.legislation.gov.uk/eur/2017/745/article/27/adopted>
> <https://www.legislation.gov.uk/eur/2017/745/article/86/adopted>
> <https://www.legislation.gov.uk/eur/2017/745/chapter/VII/adopted/data.xht>


没有引文的阶段：`verification-validation`。这些阶段被要求，是因为审查者会想查它，而不是因为条文里点了它的名。

## 这一页不能告诉你什么

它数到 113 条记录，每一条都是我写的。它不能证明有真实器械文件经过它、真实文件有几条（零条）、这台机器之外有没有人跑过它（没有人跑过），也不能证明判定与监管者一致。阶段引文只站在文本的一个镜像上；十三个阶段里还有 1 个没有对应句子，页面点名说了是哪个。树头签了名、打了时间戳，但没有被任何公开运营的账本收录，所以陌生人没有可查的 inclusion proof。阈值规则——一步要 k 份独立佐证才成立——这里没有实现，回执里也没有字段能表达它。

