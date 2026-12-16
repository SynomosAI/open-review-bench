# Demonstration package: checking a demo against the 11 criteria

A demonstration that merely runs has not yet been checked. This package
shows, on the hardest cases we could construct, how a demonstration record
is adjudicated against the AIKR note *What Makes a Good Software
Demonstration?* — including the criterion 10 provenance sentence proposed
in w3c-cg/aikr PR #61.

This README is itself written to the note's 11 criteria, so the package can
be checked the same way it checks others.

## 1. Terminology

- **Demonstration record**: the fields describing one demo package
  (criteria present, provenance, mocking, evidence payload and digest,
  guideline version, rerun result).
- **Verdict**: one of ALLOW, REFUSE, NOT EVALUABLE, STALE, in that priority
  order REFUSE > NOT EVALUABLE > STALE > ALLOW. Missing evidence is
  NOT EVALUABLE, never a pass.
- **Negative control**: a checker that passes anything with a demo link,
  run on the same cases to show what it would wrongly allow.

## 2. Purpose and scope

To separate "the demo runs" from "the demo has been checked": provenance of
LLM- or source-note-derived material, undisclosed mocking, tampered
evidence, a swapped source note, missing criteria, a stale guideline basis,
and a failed independent rerun each produce a named verdict with every
finding listed, not just the first failure.

## 3. Design

One dependency-free Python file. Findings are computed from record fields
and recomputed SHA-256 digests; expected verdicts are compared only after
adjudication. All findings are collected, then priority decides the verdict,
so stacked failures stay visible.

```
record fields ──► recompute digests ──► collect findings ──► priority
                                                              │
        REFUSE > NOT EVALUABLE > STALE > ESCALATE*            ▼
              > ALLOW_CONDITIONAL* > ALLOW              verdict + findings
        (* only with --six)
```

## 4. Input

Records are constructed in `cases()` in `check_demo_package_v2.py`: a
complete package, one case per missing criterion (1–11), provenance not
explicit, disclosed and undisclosed mocking, altered evidence, swapped
source note, absent evidence, superseded and unrecognised guideline
versions, a failed rerun, a complete package with no demo link, and two
stacked cases. With `--six`, five more: human decision required, escalation
without a named role, a receipted condition, a vague condition, and a
stacked escalation with missing provenance.

## 5. Process

```sh
python3 check_demo_package_v2.py          # core four values, 24 cases
python3 check_demo_package_v2.py --six    # plus ESCALATE / ALLOW_CONDITIONAL
python3 check_demo_package_v2.py --six --negative   # negative control
```

## 6. Output

Each line names the case, the computed verdict, the expected verdict, and
every finding. Measured 2026-12-17, Linux x86_64, Python 3.12.3,
same-operator, double run byte-identical:

- core: `checker: 24/24`
- six-value profile: `checker-six: 29/29`
- negative control (demo link therefore pass): `negative-control: 2/29`
- field mutations flipping one input at a time: 6/6 verdicts change as
  expected, so the output is derived from the inputs, not printed.

The stacked case shows why collecting findings matters:

```
stacked-everything-wrong: REFUSE (expected REFUSE) OK - evidence digest
mismatch (recomputed); mocked behaviour not disclosed (criterion 10);
derived material, provenance not explicit; criteria missing:
[4, 5, 6, 7, 8, 9, 10, 11]; evaluated against v1, current is v2
```

## 7. Relevance and impact

Criterion 10 asks presenters to distinguish implemented from mocked
behaviour. Material generated from a source note raises the same problem
one step earlier. This package makes that distinction executable: the
group can rerun the rows, change a field, and watch the verdict move,
instead of trusting a claim that the sentence separates cases.

## 8. Experimentation

Edit any field in `cases()` — set `provenance_explicit = False`, alter a
payload, drop a criterion — and rerun. The mutation check above does
exactly this for six fields. No sandbox account or network is needed;
Python 3 standard library only.

## 9. Reproducibility

Save `check_demo_package_v2.py` and run the three commands in §5.
Expected final lines: `checker: 24/24`, `checker-six: 29/29`,
`negative-control: 2/29`. Checker SHA-256 is recorded beside the pinned
copy; recompute it with `sha256sum check_demo_package_v2.py`.

## 10. Transparency and limitations

Provenance, stated explicitly as criterion 10 proposes: this package was
prepared with LLM assistance under Xinghua Zhao's direction, from Paola
Di Maio's note and her 2026-12-16 invitation on the public-aikr list.
Limits, plainly: the cases are a same-operator encoding of the note's
criteria as we read them. They are not a run of any other participant's
demonstration, they do not show the group has adopted the wording, and
the checker verifies records and digests — it cannot tell whether a human
presenter understood the material. The six-value outcomes are an optional
profile, not part of the note; the core four stand without them.

## 11. Diagrams

The flow diagram in §3 is the whole mechanism: fields in, digests
recomputed, findings collected, priority applied, verdict and findings
out. Text equivalent: no verdict is assigned before every check has run,
and a higher-priority finding is never hidden by a lower one.

## Two axes: evaluability is not achievement

Owen Ambur, relaying ChatGPT's assessment on 2026-12-17, drew a distinction
this package now encodes: the evaluability of a performance claim and the
achievement of a performance target are independent. ALLOW admits evidence
for evaluation; it does not say the target was met. A valid demonstration
can establish that the software fails, and such a demonstration may be the
most valuable kind.

```sh
python3 check_demo_package_v2.py --stratml
# expected final line: stratml-two-axis: 8/8
```

Rows: valid log showing B and D → ALLOW / target Yes; valid log showing B
alone → ALLOW / target No (one error); missing log → NOT EVALUABLE /
Undetermined; altered evidence → REFUSE / Undetermined; superseded
specification → STALE / Undetermined; and the stacked guards — provenance
missing, altered, or stale evidence claiming a target result still leaves
the target Undetermined, because the target is read only from admitted
evidence. In StratML Part 2 terms the verdict is a qualitative descriptor
(Evaluation Status = ALLOW / REFUSE / NOT EVALUABLE / STALE) beside, never
instead of, the performance indicator itself.
