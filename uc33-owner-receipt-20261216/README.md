# UC33 owner-receipt check, 2026-12-16

Stacked synthetic cases for FG-TIDA use-cases #33, following the
2026-12-16 comment there asking how a material update reaches the
decision owner. The checker transcribes that question into raw record
fields — submission, material update, suspension record, notice and
acknowledgement, commit, and the issuer version/status actually
observed at commit — and derives every finding from those fields.
Expected verdicts are stored separately and compared only after
derivation.

It is not a run of the commenter's attachment or anyone else's code;
the attachment's contents were not read for this check. Who should
detect a material update and who is authoritative for recording the
suspension remain questions for the use-case author; the checker
encodes stated assumptions (authoritative recorders T and O, a
15-minute status freshness window, receipt = acknowledgement by the
payment service at or before commit) so they can be corrected.

## Rerun

```bash
python3 uc33_owner_receipt_check.py
```

Expected last counts: `cases 30/30`, negative controls at most
28/30, `mutations 11/11`.

Recorded run: 2026-12-16, Linux x86_64, Python 3.12.3,
same-operator, run twice with byte-identical output (`run.txt`).
Verdict distribution: REFUSE 14, NOT EVALUABLE 8, ALLOW 5, STALE 3.
Missing version evidence and propagation gaps are reported
separately from the service-facing verdict; a valid commit made
before an update is preserved, never retroactively rewritten.
