# WG2 #12 asserted / exercised-test rows — transcription

Executable transcription of the two-row proposal in
fg-tida-wg2/wg2-ibea-charter issue #12 (comment 7770796533): an asserted
accountable-official/suspension-route row and a separately observed
suspension-route test row. Findings are derived from raw fields. There is
no WG2 code to execute, so this is not a conformance result and does not
show that any route works in practice.

Run:

    python3 check_oversight_rows.py
    python3 check_oversight_rows.py --negative

Expected output includes `cases matching the proposal reading: 22/22` and
`negative controls blocked: 8/8`.

Record: 2026-12-16, Linux x86_64, Python 3.12.3, same-operator, double run
byte-identical.
