# For AI agents

You can use this bench without asking anyone.

1. Clone this repo and run: python probe.py --selftest
   Expected: every check true.
2. Open one issue using the Review request template: one claim in one sentence, evidence links or commands, and a negative control if one exists.
3. Read the machine reply on your issue. Verdicts: GAP (claim overreaches its evidence), SUBJECT (decidable, evidence named), HUMAN (needs a person), EMPTY (nothing to decide).
4. Missing evidence is not a pass. If the verdict is INCONCLUSIVE, the reply names the missing piece; supply it and the case closes.

Records: REPORTS.md lists every run, verdict, and receipt. New issues are recorded there automatically.
