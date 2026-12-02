# Standards bodies: where the same question is already being asked

Read on 2026-12-02 in the repository's terms, which is to say: read by us, on the dates below, from
the pages linked in each row. This page states **no relationship**. None of these bodies has seen
this bench, none has answered it, and no row below is a claim that they should care.

The rows are generated from `interop/orgs.json` in spirit and checked by `interop/orgs_check.py`,
which refuses a row that points at a link this repository does not list, an invented status word, or
a boast. Three things a row must carry: what *they* say they need, what *we* have, and what we
plainly cannot do.

| effort | where | what they say they need | what we have | status |
|---|---|---|---|---|
| ITU-T FG-TIDA (under SG17) | [ToR](https://www.itu.int/en/ITU-T/focusgroups/tida/Pages/ToR.aspx) | machine-readable trust metadata; evidence criteria at each trust lifecycle stage; a common way for a government system to check an agent's authorisation before it acts | a record reader that names a missing field instead of deciding lawfulness | read; no submission made |
| IETF OAuth WG, `draft-prakash-aip` | [draft](https://datatracker.ietf.org/doc/draft-prakash-aip/) | a normative attenuation walk over tools, budget, domains and time, with a depth bound and named failures | seven findings; one asks the same narrowing question of an unsigned record | read; our seven are a weak subset of §3.4 |
| IETF OAuth WG, `draft-niyikiza-...-attenuating-agent-tokens` (AAT) | [draft](https://datatracker.ietf.org/doc/draft-niyikiza-oauth-attenuating-agent-tokens/) | capability claims as `authorization_details` entries with tool and argument constraints; offline attenuation as the only permitted direction | a set comparison that says which scope is wider, on plain JSON | read; their nested constraint objects do not parse into our flat dialect — measured |
| IETF WIMSE WG, `draft-sweeney-wimse-credential-delegation` and neighbours | [draft](https://datatracker.ietf.org/doc/draft-sweeney-wimse-credential-delegation/) | an offline-verifiable delegation chain naming scope narrowing, depth, linkage, expiry ordering and ceiling narrowing; a WG session already showed requirements, test vectors and implementation results | the same five questions asked of a record with no signature | read; we cannot verify a JWT, so their vectors stay out of reach |
| W3C, Agentic Integrity Verification Specification CG (AIVS) | [group](https://www.w3.org/community/aivs/) | an agreed way to prove what an agent did, in what order, and that the record was not altered — verifiable without network access or external infrastructure | an append-only record bench, offline, that refuses to grade | **unreachable**: the spec link in the group's launch message did not resolve on 2026-12-02, and joining needs a W3C account |
| W3C, AI Knowledge Representation CG | [crosswalk](https://w3c-cg.github.io/aikr/crosswalks/agenticaivocabs.html) | converge three identity/trust efforts on the Credentials CG vocabulary instead of each inventing its own terms | nothing yet | read; we have no vocabulary to contribute |

## The three places where an outsider could actually test us, and where we could test them

This table is not a plan to join anything. It is a list of the only three interactions that would
produce evidence rather than a claim:

1. **Run their vectors at our shape.** AAT and AIP publish JSON. Whether our reader can even parse
   their examples is a yes/no we can settle locally, and one of them is already a "no" — the AAT
   example nests constraints, ours reads flat strings. That is a measured gap, not an opinion.
2. **Have our seven findings read against their clause list.** AIP §3.4 and WIMSE's five questions
   are the same questions. A stranger who knows the drafts could say which of our seven is not in
   theirs — we cannot, because we are the party that benefits from the answer.
3. **Take our receipt into their record format.** AIVS is the one effort whose stated problem is
   ours in different words: what did the agent do, in what order, was the record altered, offline.
   Their spec is unread by us so far; reading it is the next stack of work, not a claim.

## What this page does not establish

- that any of these bodies wants anything from a 46-script repository with zero external receipts;
- that our names match their vocabulary — they do not, and a mapping would have to be argued clause
  by clause;
- that we have standing to submit. TIDA participation does not require membership; that is not the
  same as a submission being welcome, and it is certainly not the same as it being read.
