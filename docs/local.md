# Local rules

The roadmap has carried `local rules never override the global core` as **not yet** since the first
round, with the reason beside it: *there is no local layer, so the question is open rather than
answered*. Three other rows sit behind it — regional extensions of the rule set, local rules marked
with source and scope, and an institution adding local controls — all waiting on the same missing
thing. This page and `local/` are that missing thing.

The order matters. The core is written first, as seven rules a program can answer about this tree
right now: a report has a signature beside it, the acceptance report names the workflow that wrote
it, the census exists, the ledger exists, the deletion floor is written down, the retention policy
is written down, and each public page with a Chinese reader has a Chinese mirror. Six of the seven
are floors. A floor is not a preference that can be outweighed; it is the thing a jurisdiction may
keep longer and may not keep shorter.

A jurisdiction then arrives as one JSON file. Every rule in it is one of two things.

- **tighten** an existing core rule — the only values it may move are the ones the core opened, and on
  a floor that means the period may go up and not down;
- **add** a rule the core never had, under its own name prefix.

There is no third effect. `loosen`, `waive`, `override`, `replace` and `exempt` are named in the
checker, refused by name, and the refusal quotes the word back — because the sentence on the roadmap
is not "local rules usually do not override", and a mechanism that can only answer "usually" is not
the mechanism that sentence is about.

## What gets refused

| What | Why it is refused |
| --- | --- |
| a rule with no `source` | a rule that cannot be traced to a statute, a standard or a written decision is a preference wearing a jurisdiction's name |
| a rule with no `scope` | "applies here" with no paths is a rule about nothing, and it keeps applying to nothing for as long as nobody looks |
| a scope that matches no file in this tree | the same failure one step later, and the step that is easy to miss because the file looks authoritative |
| a rule that moves a floor the floor did not open | the report, its signature, the census, the ledger, the deletion floor and the retention policy are not negotiable downwards |
| a rule added under another jurisdiction's name | a layer where names are shared is a layer where responsibility is not |
| a `tighten` whose target is not a core rule | tightening something that does not exist leaves the thing that does exist untouched |

## Two worked examples, and what they are not

`local/jurisdictions/eu.json` tightens the report period and re-states it at ten years, then adds an
audit-trail rule the core does not have. `local/jurisdictions/us-ca.json` only adds — deliberately,
because a layer that only ever tightens cannot show whether `add` is a real effect or a synonym for
"tighten with extra steps".

Neither file is a legal opinion. The checker verifies that a citation is present, that the scope is
real, and that the rule only tightens. Whether the citation says what the rule claims is a question
for a reader. A file that answered it would be a lawyer, and this is a checker — the page says so in
the same place it says what it does check.

## Running it

```
python local/local.py --check            every jurisdiction, against this tree
python local/local.py --resolve eu       the rules in force in one jurisdiction
python local/local.py --render           writes local/LOCAL.md from the data
python local/local.py --selftest         14 cases, each one a rule broken on purpose
```

Station 58 in the acceptance battery runs those cases, then hands the checker four jurisdiction files
that break the rules on disk — a rule that says `loosen` in so many words, a floor shortened rather
than lengthened, a rule with no citation, and a scope that covers no file — and requires a refusal
that names what broke. It also hands over one file that is correct, because a checker that refuses
everything passes the first four and is useless.

## What this does not say

It does not say the core is right. It says a local rule cannot reach past it, which is a smaller
claim and the only one the tree can support today. It does not say any jurisdiction has adopted
anything: the two files are worked examples written to exercise the mechanism, and neither was
reviewed by anyone outside this repository. And it does not enforce: a tree can carry a jurisdiction
file that nobody has read, and the checker will pass it as long as it is well-formed.