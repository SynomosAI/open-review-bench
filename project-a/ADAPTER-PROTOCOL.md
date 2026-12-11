# Adapter protocol — three surfaces, do not mix them

Project A acceptance is surface 1. Surfaces 2 and 3 are named here because
earlier drafts of this pack pointed at a protocol file that describes
surface 3 only, and an implementer could reasonably have built the wrong
thing.

## 1. Package verifier (the 58 cases)

One process per package. The runner copies the case to a temporary directory
and substitutes its path for `{pkg}`:

```bash
python3 tools/run_conformance.py --verify "python3 my_verifier.py {pkg}" --name "mine 0.1" --json
```

Your command receives the package directory as an argument, reads nothing
outside it, uses no network, and prints **one JSON object to stdout and
nothing else**:

```json
{"result": "FAIL",
 "checks": [{"id": "S4", "result": "FAIL", "detail": "content_hash mismatch: files/action-log.txt"},
            {"id": "S1", "result": "PASS"}]}
```

| Field | Required | Meaning |
|---|---|---|
| `result` | yes | `PASS`, `FAIL` or `INCONCLUSIVE`, upper case (the reference also emits a non-composing `INFO` row for legacy index digests — see IMPLEMENTER-SUPPLEMENT.md; do not use INFO as an overall verdict) |
| `checks` | yes | list of objects; a check counts as named only when its `result` is `FAIL` |
| `checks[].id` | yes | `S1`…`S19` as in spec Section 5 |
| `checks[].result` | yes | `PASS`, `FAIL` or `INCONCLUSIVE` |
| `checks[].detail` | no | free text, never compared; include it, it is how we learn |

Rules that bite:

- Command splitting is plain whitespace after `{pkg}` substitution. No shell,
  no quotes, no pipes, no environment assignment. Wrap anything complex in
  one executable of your own.
- Non-JSON stdout is not an error in the runner: it falls back to `FAIL` if
  your exit code is non-zero and `PASS` if it is zero, with no checks named.
  That fallback can make a crashing verifier look like a refusing one on the
  verdict while scoring nothing. Print JSON even when you crash, and check
  your rows before filing.
- Timeout is 120 seconds per package.
- Exit code is otherwise ignored when JSON parses. We recommend 0 whenever
  you produced a verdict, non-zero only for "I could not run at all".
- Report every check you performed, including `INCONCLUSIVE` ones. A check
  you did not implement should appear as `INCONCLUSIVE` with a detail saying
  so, not be absent: absence and "not checked" must not look alike.
- Verdict composition (spec Section 5): any `FAIL` makes `FAIL`; otherwise
  any `INCONCLUSIVE` makes `INCONCLUSIVE`; only all-`PASS` yields `PASS`.
  Note the consequence: if you report S9/S16/S19 as `INCONCLUSIVE` on every
  package, case 06 can never be `PASS`. See KNOWN-AMBIGUITIES.md A9 — state
  the ruling you chose.

## 2. Decision gate (7 vectors, follow-on)

```bash
python3 tools/run_decision_vectors.py \
    --gate "python3 my_gate.py {pkg} --revocation {overlay} --pubkey {anchor}"
```

Print JSON with `decision` (`ALLOW`, `DENY`, `HOLD`) and optionally
`exit_code`; if absent, the process exit code is used (0 allow, 2 deny,
3 hold). Flags for files a case does not carry are dropped, so one command
serves all seven: `--revocation {overlay}` disappears on case 01 and
`--pubkey {anchor}` on case 03. "Cannot verify the revocation" is `HOLD`,
never `ALLOW` — three of the seven cases exist to catch that.

## 3. Transparency log (50 inclusion + 13 consistency, follow-on)

The full text is `conformance/ADAPTER-PROTOCOL.md` in uibc-core at the pinned
commit (SHA-256 `86995d31ba166a3b676045538b50990390eab39c17a11e76f747986a85178e6f`).
In short: one process per vector, one JSON line on stdin, one on stdout,
exit 0. Inclusion requests carry `leaf_input_hex`, `leaf_index`, `tree_size`,
`inclusion_path`, `root_true`; return `reconstructed_root` (the root **you**
folded, empty string if you refuse to fold) and `result` in your own
vocabulary. Consistency requests carry `kind: "consistency"`, both sizes,
both roots and the path; return both rebuilt roots. The harness compares root
agreement and verdict agreement separately, so a different verdict word is
recorded as wording, not failure. Leaf hash is `SHA-256(0x00 ‖ bytes)`,
sibling order per RFC 9162.

Negative control: `conformance/adapters/accept_all.py` must disagree. If it
ever agrees with everything, the harness is a rubber stamp.

## Filing

[RECEIPT-TEMPLATE.md](RECEIPT-TEMPLATE.md). Send the rows, not only the score.
