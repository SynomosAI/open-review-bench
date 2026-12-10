# Value
One run gives: verdict, negative controls, fix list, rerun command, public receipt.

## Four values, not three
One run returns ALLOW, REFUSE, NOT EVALUABLE or STALE. STALE is kept
separate from NOT EVALUABLE because the next action differs: refresh
old evidence, or supply missing evidence. Full matrix with real
examples: [FOUR_VALUE.md](FOUR_VALUE.md). Rerun:
`python3 four_value.py --selftest` (expect 12/12).
