# Receipt template — file the rows, not only the score

Open an issue on https://github.com/SynomosAI/open-review-bench with this
filled in. A receipt that contradicts itself is worse than no receipt, so
every number below should be derivable from the rows you attach.

```markdown
## Project A second-implementation receipt

- Implementer: <name or "independent implementer (anonymous, at their request)">
- Implementation: <name, version, repository and commit, or "not published">
- Language and toolchain: <language, version, JSON library, crypto library>
- AI assistance: <none / model, and exactly what it was given>
- Date (UTC): <...>
- Platform: <OS, architecture, Python or runtime version for the runner>

### What I had seen before freezing my verifier
- Specification draft-00 at 0f59859e: yes/no
- This pack, including KNOWN-AMBIGUITIES.md: yes/no
- Case bytes: yes/no
- manifest.json expectations / CASES.md answer table: yes/no, and when
- Reference implementation source or uibc_core.pyz: yes/no
- Label I claim: blind / non-blind / partial   (we record it as you state it)

### Pinned inputs I actually used
- Spec SHA-256: <...>
- Corpus: 58 cases, manifest SHA-256 <...>, archive SHA-256 <...> if used
- Runner commit and SHA-256: <...>
- Any hash that did not match the pack: <none / details>

### Command
<exact command line, copy-pasteable>

### Result
- Default rule: <n>/58, refused <n>/52 mutated, accepted <n>/6 correct
- Strict verdicts: cases 01-05 <...>, case 06 <...>
- Checks implemented: <S1, S4, ...>  Not implemented: <...>
- S9 / S16 / S19: <not scored, and what you reported>

### Negative controls on my setup
- Always PASS: <n>/58
- Always INCONCLUSIVE: <n>/58
- Always FAIL naming S1: <n>/58

### Ambiguity rulings
| Item (A1-A11 or new) | What I chose | Cases it changed |
|---|---|---|

### Disagreements
Every case where I differ from the manifest, with my verdict, my checks and
why I think I am right or wrong. A disagreement is a question about the
specification, not a defect in either side until someone shows the bytes.

### Rows
<attach or paste the runner --json output in full>

### Scope
Agreement on these 58 public cases, at these pins, on this date. Not an audit,
not certification, not evidence about packages outside the corpus, and not a
claim about freshness, revocation or anchoring.
```

## What we do with it

We re-derive your counts from your rows, check that the cases named exist at
the pinned hashes, and file the record on the public report wall credited as
you asked. We cannot verify what your program computed on your machine; we can
verify that what you sent is internally consistent and describes this corpus
rather than a stale copy. If your receipt finds a defect in the spec, the
corpus or the reference, the fix and your name go in the same record.

Questions before you start are welcome as public issues — an ambiguity asked
in public helps the next implementer, and asking does not cost you the blind
label unless the answer hands you the reference behaviour. We will say so if
it would.
