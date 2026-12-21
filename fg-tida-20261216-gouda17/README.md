# WG2 issue 17 enforcement-state check (2026-12-16)

Executable transcription of the D1 §8.6 example and D5 rows proposed in
fg-tida-wg2/wg2-ibea-charter#17 (HORA-TAI input; heatwave-dispatch
F2–F4; negative cases: release unavailable, authorisation expired or
revoked while waiting). Same-operator, synthetic records; no WG2 code
exists to execute, so this is not a conformance result.

Findings are derived from raw records (outgoing-copy text across all
fields, release issuer/scope/decision, grant revocation/expiry/carrier
at the commitment instant, snapshot age, escalation deadline), never
supplied as inputs. Defective variants (escalation-as-permission,
preview-only, field-name-only, no §8.5 re-evaluation, timeout-as-
permission, always-allow) are executed over the same 18 cases.

Run:

    python3 wg2_17_enforcement_state_check.py

Expected: `total: 18/18`, ending
`timeout-never-allows: True over 3 computed timeout cases`.

Known limit: assessment detection is normalised verbatim-overlap
(4-word shingles); a paraphrased assessment is not detected. The D5
rows still need an owner for the semantic content check.
