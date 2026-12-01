# How to take part / 怎么参与

Three routes, ordered by the effort you are willing to spend. **None requires credentials first, and none requires believing us first.**

Languages: English first, Chinese after. 英文在前，中文在后。

---

## English

### 1. Say one line (cheapest)

Open a [review-request issue](../../issues/new?template=review-request.yml) stating which scenario or clause you think is not covered, or which check you think is wrong.

We do exactly two things: decide whether the existing chain (verifier / fixtures / gap cards) already covers it, and — if it does not — open a [gap card](../gap-cards/gap_cards.md) naming who can close it.

**This does not make you a witness**, and we will not put your name anywhere that reads "confirmed by an outside party".

### 2. Rerun it yourself (moderate)

```bash
git clone https://github.com/SynomosAI/open-review-bench && cd open-review-bench
python seat_voice.py --selftest                  # 7 checks
python gap-cards/gap_cards.py --selftest         # 19 cards, 7 checks
python human_sign.py selftest                    # 4 checks
ots verify dossier/out/core/dossier.json.ots     # should still say pending
```

If your numbers differ from the ones in this repo, that is the most valuable issue you can open: attach your command and its output, and we fix it.

### 3. Witness independently (highest, and scarcest)

Conditions: no employment, funding or partnership relationship with us, and **you sign with a key you hold yourself**.

```bash
python human_sign.py keygen --out keys/your.key
python human_sign.py sign --key keys/your.key --target dossier/out/core/dossier.json \
       --who "Your Name" --role holder --note "independent witness"
```

Seats have no keys and will never be counted as witnesses. That is enforced in `human_sign.py`, not in a policy document.

### What we decline

- Signing "on your behalf";
- Recording a same-operator dry run as an outside test;
- Deleting a gap from the docs before publishing.

### Licence

Code MIT; documents CC BY 4.0 with attribution. `_remote/` holds local copies of other repositories' text; rights stay with those repositories.

---

## 中文

### 1. 只提一句（成本最低）

开一个 [review-request issue](../../issues/new?template=review-request.yml)，写清：你觉得哪个场景/条款没被覆盖、或者哪条判定错了。

我们只做两件事：判"现有链路是否覆盖" → 覆盖了就给你复跑命令；没覆盖就开一张 [缺口卡](../gap-cards/gap_cards.md)，写明谁来关门。

**你不因此成为见证人**，我们也不会把你的名字写在任何"已获外部确认"的地方。

### 2. 自己复跑（成本中等）

```bash
git clone https://github.com/SynomosAI/open-review-bench && cd open-review-bench
python seat_voice.py --selftest            # 7 项
python gap-cards/gap_cards.py --selftest   # 19 张卡，7 项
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
