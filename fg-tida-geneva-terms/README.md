# FG-TIDA Geneva terminology import pack — candidate records and a consistency check

Contributor input by Xinghua Zhao, independent researcher, FG-TIDA contributor.
Nothing here is adopted text. Every record enters at agreement level
`proposed`, for FG-TIDA WG0 to decide.

## What is in this directory

- `terms.json` — 47 candidate terminology records in the WG0-083 (TERMS)
  import shape: id, term, definition, source, instance, instance type,
  relation to existing FG-TIDA terminology, agreement level, contributor,
  contribution, history, references.
- `terms-import.csv` — the same records as CSV, for editors who import that way.
- `term_check.py` — a small standard-library consistency check. It fails on
  duplicate or colliding names (including known unqualified homonyms such as
  bare "Verifier"), empty definition, source or instance, an instance marked
  absent, dangling or self references, self-defining definitions, vacuous
  circular definitions, and an empty pack. Normal cross-references between
  substantive definitions are not flagged; glossaries need them.

Every record carries an instance, and the type is stated honestly:
runnable-or-filed and runnable-catalog instances are kept distinct from
worked examples, thread anchors, a statute, and self-attested design-stage
records. A worked example is never presented as a runnable receipt.

## Run it

Download `term_check.py` and `terms.json` from the same pinned commit into an
empty directory. No login, no dependencies beyond Python 3. Then:

    python3 term_check.py terms.json --selftest

Expected output (measured 2026-12-11, Linux, Python 3.12.3, same-operator,
our own pack and our own mutations):

    terms: 47; defects: 0
    negative controls: 12/12 mutations caught; always-pass control would catch 0/12
    PASS

with one line per mutation in between, and exit code 0. The self-test mutates
the pack twelve ways (duplicate name, case/punctuation collision, unqualified
homonym, empty instance, absent instance, empty definition, dangling
reference, self reference, circular pair, self-defining definition, empty
pack, missing contributor) and requires every mutation to be caught, against
an always-pass control that catches none.

To check a different pack in the same shape:

    python3 term_check.py your-terms.json

The check is offered as a standing import gate for any contributor's pack,
not only this one.

## Limits

This is one contributor's candidate vocabulary, not a consensus. The check
catches the structural defects it names; it does not prove the definitions
are right, and a same-operator run on our own pack is not an external re-run.
Some instances are worked examples or self-attested design-stage records and
are labelled as such. Instance notes record what was observed on the dates
they state; repositories they cite have moved since. If the adopted TERMS
schema names fields differently, the mapping is a rename, not a rewrite, and
we will re-export in the adopted schema on request. Corrections are welcome
in public, especially collisions we missed and harder mutations the check
should catch.

## Where the terms come from

The LGD terminology registry (CC BY 4.0), FG-TIDA themes #39 and #40 (our own
open contributions, still awaiting group disposition), and component terms
already proposed on themes #51. The shape follows the three laws of LGD
section 1 — Registry, Evidence, Gates:
https://github.com/zhaoxinghua09-cell/lgd-theory/blob/3288f40fbc29413ee2904e383a29c8bf0f85d85e/docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md#L21-L27
