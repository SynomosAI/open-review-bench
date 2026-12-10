# Value
One run gives: verdict, negative controls, fix list, rerun command, public receipt.

## Four values, not three
One run returns ALLOW, REFUSE, NOT EVALUABLE or STALE. STALE is kept
separate from NOT EVALUABLE because the next action differs: refresh
old evidence, or supply missing evidence. Full matrix with real
examples: [FOUR_VALUE.md](FOUR_VALUE.md). Rerun:
`python3 four_value.py --selftest` (expect 30/30).

## Thank you to our rerunners / 感谢复跑者

Lucas Bailey, Brennan Zambo, Konrad Gruszka, Kashish Kanojia, Yasha Khandelwal, Poke-nushi, Chung On Leung and everyone who ran our pieces in public: your reruns found real problems, forced real fixes, and made this bench better. Mutual runs are how this ecosystem improves. Run ours, we run yours, both sides publish the receipt, both sides get better. Welcome to join, welcome to exchange, any time.

感谢每一位公开复跑我们的人：你们的互跑发现了真问题、促成了真修复、让我们真正提高。互跑是这个生态进步的方式。欢迎更多人参与，随时欢迎交流。

## Our commitment / 我们的承诺

Every upgrade, we rerun what others already ran for us, and publish the before/after effect. If an upgrade breaks a previous receipt, we say so visibly and fix it. Rerunners are credited in the comparison.

以后每次升级，我们都会复跑已经跑过的，公开前后效果对比；升级打破旧回执，我们可见更正并修复，复跑者署名。
