# How to take part

**[English](https://github.com/SynomosAI/open-review-bench/blob/main/CONTRIBUTING.md)** · **[中文](https://github.com/SynomosAI/open-review-bench/blob/main/CONTRIBUTING.zh-CN.md)** &nbsp;|&nbsp; [Open this page machine-translated into your language ↗](https://github-com.translate.goog/SynomosAI/open-review-bench/blob/main/CONTRIBUTING.md?_x_tr_sl=en&_x_tr_tl=zh-CN&_x_tr_hl=zh-CN)


Three routes, ordered by the effort you are willing to spend. **None requires credentials first, and none requires believing us first.**


---

## English

### 1. Say one line (cheapest)

A GitHub account is required, and nothing else is: an anonymous visit to that link is redirected to `github.com/login` (measured 2026-12-01).

Open a [review-request issue](https://github.com/SynomosAI/open-review-bench/issues/new?template=review-request.yml) stating which scenario or clause you think is not covered, or which check you think is wrong.

We do exactly two things: decide whether the existing chain (verifier / fixtures / gap cards) already covers it, and — if it does not — open a [gap card](gap-cards/gap_cards.md) naming who can close it.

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
