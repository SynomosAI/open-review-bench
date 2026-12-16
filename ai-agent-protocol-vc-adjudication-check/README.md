# AI Agent Protocol CG PR #52 Section 11.4 — adjudication transcription

Executable transcription of Section 11.4 (Verification and authorization
decision) in w3c-cg/ai-agent-protocol PR #52, head
42fcb599313292fb7402b8c3286d8346c3f2dd5e, read 2026-12-16.

PR #52 is specification text plus document tests; there is no verifier
implementation in it to execute. This checker transcribes the nine steps
into field-level rules and exercises stacked combinations (proof complete
with status unreachable, operation unbound to the stored transaction, and
credential expired, among others). Findings are derived from raw fields;
expected outcomes are compared only after evaluation. It is a
transcription, not a conformance result for any implementation.

Run:

    python3 check_vc_authorization_adjudication.py
    python3 check_vc_authorization_adjudication.py --negative

Expected output includes `cases matching the proposal reading: 26/26`,
`mutations moving outcome away from ALLOW: 8/8` and
`negative controls blocked: 25/25`.

Record: 2026-12-16, Linux x86_64, Python 3.12.3, same-operator, double run
byte-identical.
