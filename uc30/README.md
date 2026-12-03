# UC30 v1.1 — package index

The record checker, second generation. Everything here runs offline, on the fixtures in this directory, with nothing but Python 3.

```
check_uc30.py                    the checker (VERSION 1.1.0, SEMANTICS uc30-record/1.1)
uc30-record.schema.json          strict 2020-12 schema for authors and publishers
fixtures/                        66 records + EXPECTED.json (what each must produce, and why)
uc30_report.json                 per-field report over all 66 (1320 slots)
uc30_receipt.json                unsigned summary of the run; says so in plain text
docs/uc30.md                     the record format: 20 fields, three states, the rules
docs/CHANGELOG.md                v1.0 → v1.1, with before/after numbers
docs/RECEIPT.md                  what the receipt is not, and what makes it an attestation
docs/CONTRACT.md                 the 20-case battery, three buckets, two cases left open on purpose
docs/MUTATION.md                 mutation score 92.6%, scope, two equivalent mutants, argued
STATUS.md                        what is measured, what is only claimed, what is missing
ci_step.yml                      drop-in replacement for the uc30 step in .github/workflows
tools/contract_battery.py        20 records: must refuse / must keep / unverifiable
tools/mutation_score.py          relational mutants over the decision functions
tools/prep_fixtures.py           how the 52 originals got roots, declared types, N/A reasons
tools/add_boundary.py            boundary fixtures added because mutants survived
tools/add_boundary2.py           four-leaf tree and equal-instant ordering
tools/code_coverage.py           which reason codes a case can actually reach
tools/receipt_selfcheck.py       sign a receipt with an external key, then try to break it
tools/consistency_selfcheck.py   RFC 9162 consistency proofs, generated, verified, then broken
tools/sth_sign.py                sign a tree head over the RFC 6962 3.5 bytes; the judge verifies one with --sth-key
tools/metamorphic.py             look for decisions that depend on presentation: key order, id spelling, time offset
tools/outward_packet.py          build one zip a stranger can verify without trusting this repository
tools/verify_packet.py           recompute its manifest root, then run every check inside it
```

## Run it in one command

```
python uc30/run.py                 # the checks here; one receipt line comes back
python uc30/run.py <packet.zip>    # the checks, plus a packet verified as a stranger would
```

That line is the whole result: host, Python version, commit, the counts of each check, and
`defects=<n> result=<PASS|FAIL>`. A failed check is a defect, a defect is a receipt, and the line
says so rather than pretending otherwise. `SCOPE.md` states what the checks cover and what they
never claim. `requirements.txt` states what a run needs: Python 3.10+ and `cryptography` (the battery and
the tree-head selfcheck sign with Ed25519). Install once with
`python -m pip install -r uc30/requirements.txt`; without it, `run.py` stops and names the
missing module.

## Run it piece by piece

```
python check_uc30.py --self-test        # 66/66 as expected
python check_uc30.py --report           # 66 records, 1320 slots
python check_uc30.py --metric           # decided 54 | cannot determine 12
python check_uc30.py --stable-check     # digest c86a3385…d380, twice
python check_uc30.py --receipt          # unsigned, by design
python tools/contract_battery.py        # 28/28 refused, 4/4 kept, 2 open
python tools/code_coverage.py           # 38 reason codes, 38 reachable
python tools/receipt_selfcheck.py       # 11/11 sign-verify-envelope-replay checks
python tools/consistency_selfcheck.py   # 780 proofs + 5 negative controls
python tools/sth_sign.py --selfcheck    # 6/6 signed tree head checks
python tools/metamorphic.py             # 6 relations x 66 fixtures, 0 violations
python tools/outward_packet.py          # one zip + manifest root, for someone outside this repo
python tools/verify_packet.py dist/<name>.zip   # what the stranger runs; prints a receipt
python tools/mutation_score.py          # 92.6 % MSI
```

## Read this before quoting a number

The verdicts are L1 evidence: we ran them, on synthetic fixtures we also wrote. No outsider has re-derived an expected value; there is no external anchor, so a fully consistent forgery still passes two battery cases by design; the receipt is unsigned. `STATUS.md` lists exactly what that leaves open.
