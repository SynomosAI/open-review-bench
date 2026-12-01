# When someone answers: a short playbook

Five replies we expect, and the one correct response to each. Written down so that whoever is at the keyboard does not improvise under pressure — improvising is how a bench turns into a sales pitch.

---

## 1. "It sent me to the wrong card"

**Do:** reproduce it; if the sentence really should have hit card N, edit `gap-cards/gap_cards.json` (keywords or alias), add a self-test case asserting the new hit, and say in the issue what changed.

**Do not:** argue that the card was close enough. A mismatch is a defect in our table, not in their sentence.

## 2. "Isn't this just X?" (X = a product, a paper, a toolkit)

**Do:** name what X does and where we stop — the honest comparison lives in `COMPETITORS.md`, which states where others are ahead. Then ask what they would test.

**Do not:** claim we are better, different in kind, or the first. We have not tested against X, and a comparison without a test is an advertisement.

## 3. "Can I cite this as certified / compliant / endorsed?"

**Do:** no. Point at `STATUS.md`: two of nineteen questions covered, no holder signature, no independent witness, three external stamps pending.

**Do not:** use the words certified, compliant, accredited, endorsed, or "recognised by" — not even with a qualifier like "informally".

## 4. "I don't understand what to do"

**Do:** that is a defect in `TRY.md`. Ask which sentence confused them, rewrite that sentence, and keep their words as the example.

**Do not:** answer with a longer explanation. If a longer explanation was needed, the page was wrong.

## 5. "I'll witness it"

**Do:** this is R3, the only round that can turn a record into a verified one. Send them the digest, the exact command, and the instruction to sign with their own key and publish their own fingerprint.

**Do not:** offer to sign on their behalf, pre-fill their record, or describe their signature as our verification.

---

## Two rules that outrank the five

1. **Never answer a substantive question with a machine reply.** `Echo` sorts; it does not decide. If a human answer is needed, a human writes it, in a separate comment.
2. **Never delete a failed thread.** Issues #8 and #9 stay open in the record as closed failures, because a bench that hides its own broken runs has no basis for asking anyone to trust its green ones.
