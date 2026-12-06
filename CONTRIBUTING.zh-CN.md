# 怎么参与

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/CONTRIBUTING.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/CONTRIBUTING.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into English ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/CONTRIBUTING.zh-CN.md?_x_tr_sl=zh-CN&_x_tr_tl=en&_x_tr_hl=en)

### 1. 只提一句（成本最低）

开一个 [review-request issue](https://github.com/SynomosAI/open-review-bench/issues/new?template=review-request.yml)，写清：你觉得哪个场景/条款没被覆盖、或者哪条判定错了。

我们只做两件事：判"现有链路是否覆盖" → 覆盖了就给你复跑命令；没覆盖就开一张 [缺口卡](gap-cards/gap_cards.md)，写明谁来关门。

**你不因此成为见证人**，我们也不会把你的名字写在任何"已获外部确认"的地方。

### 2. 自己复跑（成本中等）

```bash
git clone https://github.com/SynomosAI/open-review-bench && cd open-review-bench
python seat_voice.py --selftest            # 7 项
python gap-cards/gap_cards.py --selftest   # 23 张卡，9 项
python human_sign.py selftest              # 4 项
ots verify dossier/out/core/dossier.json.ots   # 现在应是 pending
```

跑出来的数字跟仓里的不一致 → 这就是最该开的 issue，附上你的命令与输出，我们照单改。

### 3. 作第三方见证（成本最高，也最稀缺）

条件：你与我们没有隶属、资助、雇佣或合作关系，且**你本人用自己持有的密钥签**。

```bash
python human_sign.py keygen --out keys/your.key
python human_sign.py sign --key keys/your.key --target dossier/out/core/dossier.json \
       --who "你的名字" --role holder --note "independent witness"
```

AI 席位没有钥，也永远不会被算作见证人——这条写死在 `human_sign.py` 里，改不了。

### 我们不接受的

- 让我们"顺手帮你签一个"；
- 把同操作者的干跑说成外人实测；
- 要求把缺口从文档里删掉再发布。

### 许可

代码 MIT；文档 CC BY 4.0，署名引用。`_remote/` 是他仓文本的本地副本，权利归原仓。
