Status: SUBMITTED 2026-12-02

Submission record: GitHub issue #12 - https://github.com/SynomosAI/open-review-bench/issues/12

No TIDA document number

# 一次复核、两条命令、一份回执

这是本仓目前对外提出的唯一请求，刻意做得很小：两条命令、一个文件、不开会。

## 请求什么

在你第一次看到的那个 commit 上，跑这两条命令：

```
python linkcheck.py
python outward_check.py --check
```

你需要什么：`python3` 与联网。第一条命令要抓链接，第二条只读树里的文件。其余什么都不用：不要账号、不要密钥、不要额外的仓库之外的东西。

然后往 `claims/outside_receipts.jsonl` 写一行，格式如下：

```json
{"claim": "R7", "reviewer": "<你的名字>", "affiliation": "<你的机构，或 'independent'>",
 "coi": "none declared", "scope": "ran linkcheck.py and outward_check.py --check on <commit>",
 "evidence_source": "own run", "review_status": "reviewed", "independence": "independent",
 "identity": {"basis": "<见下>", "pointer": "<第三方可核验的那样东西>"}}
```

`identity` 这一块是我们发现自己有个洞之后补的：只写一个 `reviewer` 名字，那是你给自己起的名字，谁也拦不住有人把别人的名字填进去。请点名一样别人能查的东西，四选一——`public-key` 配密钥指纹、`organization-domain` 配你所属机构的域名、`persistent-id` 配 ORCID 或 DOI、`signed-artifact` 配一个你签过的 `https://` 页面。`username-only` 这一种会被点名退回。我们也不会替你去核，回执里会把这一点写清楚。

如果任一命令失败，照样写这份回执，把 `"review_status"` 写成 `"failed"` 并附上输出。
**一份失败的回执对本站与一份通过的回执同样有用**，因为两者都是证据，都不是猜测。

这一行走的是 `receive/ingest.py --add`，它调用的是本站判定证据等级用的同一个校验器。它会退回：字段留空的、独立性用了我们不认的词、以及复核人账号正是本站维护者的——包括我们自己。它没法判断你是不是你说的那个人，并且它打印结果时会把这句话一起打出来。

## 这意味着什么，不意味着什么

- 它把 `requirements/requirements.json` 里的 R7 从 `UNVERIFIED` 变成 `VERIFIED`，这是本站任何要求第一次到达那个状态。
- 它**不是**对这个台子、它的理论、它的作者或任何机构的背书。回执只记录：你跑了两条命令，你看到你看到的。
- 我们**不会**把你写成合作方、整个项目的评审人或背书人。若我们哪天这么写了，上面这句就是你可以引用的矛盾。
- 你随时可以撤回这份回执，我们会记录撤回，而不是改历史。

## 不请求你做什么

不请求你读理论文章。不请求你同意“本站的不变量是别人方案的弱子集”这个说法。不请求你测试这个台子有没有用——没有人测过，`outcomes/outcomes.json` 是公开这么写的。

## not claimed（不主张什么）

四件事在这里不主张，前两条是读者最容易默认的：

- 这个台子有用、已部署、或与任何东西互操作；
- 它的不变量是任何其他方案的超集——已公开的读法相反，是弱子集；
- 回执 **not an endorsement**：它只是“两条命令被跑过”的记录，不构成复核者对我们的背书、我们对其的背书，也不构成双方之间任何关系。

## 利益冲突

若无关联，`coi` 就写 `none declared`；有关联就写明。`coi` 留空视为**遗漏**，回执会被拒收。拿我们的钱、与我们合著、受雇于同一机构，都必须写下来：**申报过的冲突不是不合格，未申报的才是。**

## 如果命令在你那里失败

那是最有价值的结果。带着输出开一个 issue，或直接发过来，这次失败会带着你的名字记进 `TRIAL.md` 作为 carried defect，而不是在一条提交信息里被抹平。


## 建议来源

`SynomosAI/open-review-bench`，以你第一次看到的那条提交为准。上面两条命令就是全部所请求的事；那条提交以外的东西不在范围内。

## 联系方式

通过公开仓上的一个 issue，或仓主页上的维护者地址。这封草稿的收件人尚未写名字；若有一份发给了具体某人，那一份会在这里、在别的一切之前写明。
