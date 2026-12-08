# Who issued this report

Row 3 of `GLOBAL.md` says the signature names a key, not an institution. That sentence is easy to read
as a complaint about paperwork. It is worse than that: a key id tells a reader which arithmetic signed
the document and nothing about who is answerable if the document is wrong. There is no one to write to.

## What can be written down honestly

This repository has no legal entity behind it. Inventing one would be the exact failure the rest of the
bench is built to refuse: a claim with nothing behind it. So `issuer/issuer.json` declares what is
actually true, in fields a checker can read:

| field | value |
| --- | --- |
| name | SynomosAI |
| kind | individual maintainer account |
| jurisdiction | CN |
| registration | none declared |
| basis | self-declared |
| statement | says in words that this is a self-declaration and what has not been checked |

The report carries that block as `issuer`, copied rather than derived, so a report and the register
cannot drift apart without someone noticing.

## What the checker refuses

`issuer/issuer.py --check` reads both and refuses, by name:

- a block with no name, or a name that is a single word with no kind beside it — "Steven" could be a
  person, a project or a folder, and an issuer that could be three things is not named;
- a `basis` other than `self-declared`, because nothing in this tree consults a register;
- a statement that does not say *self-declaration* inside the statement, or does not say what was not
  checked — a declaration that only sounds careful is prose;
- **certified, accredited, licensed, chartered, audited by** when `claims/outside_receipts.jsonl` holds
  no receipt — a word that implies a third party needs a third party behind it;
- a registration number with no `registry` field, because a number nobody can look up is decoration;
- a report whose block differs from the declaration on disk: two claims about who produced one document.

Thirteen self-test cases, and station 64 writes seven blocks that fail in seven ways plus the split case,
requiring each refusal to name what broke.

## Why this is `part`, not `have`

`part` because the block exists, is checked, and travels inside the signed report — and it is still a
self-declaration by the person who wrote the checker. A stranger reading it learns who to blame; they do
not learn that anyone confirmed the entity exists. The exit is written into the module record: somebody
who is not the maintainer reads the block and either accepts it as naming an entity that could answer,
or names the register where that entity was found.

That is the same wall as rows 1, 4, 5 and 7 — the bench can describe its own limits precisely, and
cannot manufacture the second person who would lift them.

Chinese page: [issuer.zh-CN.md](issuer.zh-CN.md).