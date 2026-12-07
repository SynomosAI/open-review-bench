# The claim ledger

Rendered by `python claims/claims.py --render` from `claims/claims.json` and `claims/outside_receipts.jsonl`. Nothing on this page is counted by hand.

**6 claim(s) made, 2 refused, 0 outside receipt(s) on file.**

Checked on 2026-12-08. The ladder is in [docs/evidence-levels.md](../docs/evidence-levels.md); E3 is the first level that means somebody outside this repository looked.

| level | claims |
| --- | --- |
| E1 | 1 |
| E2 | 5 |

## Claims

| id | level | claim | decided by |
| --- | --- | --- | --- |
| c1 | E2 | Seven invariants are decided over seven recorded chains, and the expectations stored with them are recomputed rather than trusted. | `python delegation/chain_check.py --check` |
| c2 | E2 | A chain written in AIP field names is accepted, its tools and domains become scope entries, and its expiry, depth and budget are compared. | `python delegation/chain_check.py --aip delegation/aip-example.json --check` |
| c3 | E2 | The two-page attachment a laboratory would read is byte-identical to what the generator writes. | `python ats/build_pdf.py --check` |
| c4 | E2 | The outward surface equals the declared list, and the receipt saying each URL was reached is not stale. | `python outward_check.py --check` |
| c5 | E2 | The programmatic answer is byte-stable and reports what it did not compare. | `python delegation/chain_check.py --selftest` |
| c6 | E1 | There is a filing channel an outsider can use. | `python interop/filed.py --selftest` |

## Not claimed

| id | level it would need | why not |
| --- | --- | --- |
| c7 | E3 | claims/outside_receipts.jsonl has no entries, so there is no independent receipt to point at |
| c8 | E2 | no second implementation exists; one implementation cannot be its own comparison |

## Outside receipts on file

None. Every claim above is at E2 or below, which is what one operator with two instruments can honestly reach.

---

A count written by hand into prose is how this ledger drifted the first time: the note said two receipts existed while the file was empty. The checker now reads every such count and refuses one that disagrees with the file. It can only catch that shape. The rest is what the file says.
