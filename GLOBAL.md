# Global posture and cross-organisation trust

v2.7 asks for thirty commitments in five groups, seven acceptance targets and one closing
principle. This page answers each of the thirty with one of three words, and the word is the
whole answer:

- **have** — a mechanism exists in this tree, and a reader can open the file that carries it.
- **part** — something exists, but it does not reach the claim being made.
- **not yet** — nothing exists. Saying so costs less than the appearance of progress.

Nothing below is a promise about a future release. It is a reading of the tree at the commit
that holds this page. A row that reads **not yet** is not a gap in the plan; it is a fact about
today, and `known_limitations.md` is where the ones that matter are argued at length.

## 1. A global base

| # | commitment | standing | where it lives, or why it does not |
|---|---|---|---|
| 1 | language-independent core data structures | have | `schemas/` — every record is JSON with a named schema and a version |
| 2 | Chinese, English and international characters | have | every root page has a `.zh-CN.md` sibling; all files are UTF-8 |
| 3 | dates, times and numbers in machine-readable form | have | ISO 8601 with an explicit UTC offset; numbers are bare in JSON, formatted only in prose |
| 4 | one time-zone rule, uniformly applied | part | the offset is recorded per run, but every run so far came from one machine in one zone (`LIM-04`) |
| 5 | reports shown in more than one language | part | `reports/ORB-REPORT-0001.zh-CN.md` is the same JSON rendered in Chinese and checked against it station by station; the prose is rendered, not translated, and no second reader has compared either language to the run |
| 6 | core rules that do not depend on the meaning of one language | part | stations are code and fixtures, not prose, but the sentence a station prints is English |
| 7 | regional extensions of the rule set | part | `local/` carries a jurisdiction layer of two effects, tighten and add, over a core of seven rules; the rule set itself is not partitioned by region |
| 8 | local rules marked with source and scope | have | every local rule must carry `source`, `scope` and `basis`; one that does not is refused, and a scope matching no file in the tree is refused too |
| 9 | original-language evidence kept | have | a Chinese page is a file of its own, not a translation layer over the English one |
| 10 | translation never overwrites the record | have | each `.zh-CN.md` names the page it translates and links to the machine-translation entry |

## 2. Evidence recognised across organisations

| # | commitment | standing | where it lives, or why it does not |
|---|---|---|---|
| 1 | other organisations may use their own engine | part | `interop/` accepts a foreign engine report in format 1.2.0; no outside engine has filed one (`LIM-14`) |
| 2 | one metadata shape for evidence | have | the binding block: tested commit, run id, plan hash, rule and engine versions, environment, start and end |
| 3 | the organisation that produced the report is named | part | `issuer/issuer.json` names SynomosAI as an individual maintainer account and the signed report carries the block; the block says it is a self-declaration, and nothing has checked the entity against a register |
| 4 | the source of the rules is named | part | `rule_version` plus the signed entries in `requirements/` |
| 5 | the verifying organisation is named | part | `verify/` takes a verification only as a named person's own Ed25519 signature over the report digest, their verdict and a scope saying what they checked; the fingerprint must be published in `verify/keys.json`, and the key that signs reports is refused by fingerprint. The register and the key list are both empty: no outside person holds a key here, so nothing has been verified (`LIM-20`) |
| 6 | technical verification kept apart from institutional recognition | have | every verdict is capped at E2, and `known_limitations.md` says what that cap means |
| 7 | format compatibility kept apart from agreed results | have | `FORMATS.md` states the difference and `interop-report.md` prints both sides without merging them |
| 8 | an institution can re-check on its own | part | `offline_verifier/` re-checks a report without this repository; no outsider has used it (`LIM-20`) |
| 9 | disagreement is kept on record | part | `claims/` and `outward/` hold dissent; the outside receipt log is empty |
| 10 | no participant is forced to accept the verdict | have | a foreign verdict is stored as given, and `interop/merged.json` does not average the two |

## 3. Privacy and data sovereignty

| # | commitment | standing | where it lives, or why it does not |
|---|---|---|---|
| 1 | collect the minimum | have | the bench reads what a reader hands it; it has no account, no telemetry and no upload |
| 2 | local deployment | have | the whole battery runs from a checkout with no server |
| 3 | private data stays where it is | part | a station that needs private texts is skipped rather than fed (`LIM-03`), and the skip is printed |
| 4 | redacted evidence | part | a redaction is a record, not an absence: the redacted file and a record naming its new hash, each removed span, the literals that must be gone and the signature now over the new bytes; a record wrong in any of seven ways is refused, and dropping the verdict, counts, commit or reason is refused as a withdrawal. Nothing has been redacted yet, so the register is empty |
| 5 | a stated retention period | part | sixteen classes, each with a period and a reason, checked against the tree; enforcement is still a person's decision, not a job |
| 6 | stated access rights | part | `PRIVACY.md` says who may read what; it is a statement, not an enforcement |
| 7 | export | have | an archive carries the report, the binding and the pages with no `.git` (`LIM-21`) |
| 8 | deletion, and where deletion stops | part | the boundary is written and checked (`deletion/deletion.py`, station 56): four files are the floor and never go, every other deletion leaves a tombstone naming the hash, the day, the person, the reason and the decision, and a published path that is simply gone is refused. What is still open is the other direction — nothing yet proves a tombstone true beyond the inventory and the history it can be compared to |
| 9 | commercial secrets are not a default input | have | nothing commercial is in the tree; the public surface is enumerated in `outward/surfaces.json` |
| 10 | configured and audited cross-border flow | part | `crossborder/flows.json` holds seven rows over the eleven sites a scan of the tree finds: five cross a border, one goes to a country nobody here can name and says so, one is loopback; `--check` refuses an undeclared site, an unknown country with no reason, and a border typed instead of computed |

## 4. Different legal environments

| # | commitment | standing | where it lives, or why it does not |
|---|---|---|---|
| 1 | where the test ran, and under what environment | part | platform and interpreter are recorded; the jurisdiction is not a field |
| 2 | technical conclusions kept apart from legal ones | have | the E2 ceiling is the mechanism: a green run is a claim about a checker, never about a law |
| 3 | no automatic claim of meeting a country's law | have | nothing in this tree maps a station to a statute |
| 4 | a test result is not a regulatory approval | have | stated in `REPORTS.md` and enforced by the ceiling |
| 5 | rules managed per jurisdiction | part | one file per jurisdiction, resolved with `local.py --resolve <name>`; nothing in the tree imports a country's law |
| 6 | local compliance mappings citing basis and version | part | `compliance/` maps a clause to one of our rules, quoting it and pinning the digest of the quote; the words comply, conform, certify, satisfy and meet are refused. One row so far, answered partly, and no second reader has checked the quote against the consolidated text |
| 7 | rule changes leave a history | part | every rule version is signed and old digests stay in `requirements/`; earlier than 1.1.0 was not kept (`LIM-11`) |
| 8 | an institution may add local controls | part | the `add` effect is the extension point; two worked files exercise it, and neither has been adopted by anyone |
| 9 | one region's rules are not imposed on all | have | this tree asserts no jurisdiction's requirement |
| 10 | on dispute, original evidence and applicable rules are kept | have | `dispute/` keeps both: every file the disputant names with the sha256 of its bytes, recomputed on every check, and every rule with the digest in force — a digest that is no longer in force must say the day it moved. An answer may be open, answered or cannot be answered, and may not say the evidence was deleted or withdrawn. The register is empty: nobody outside has disagreed in writing |

## 5. International research collaboration

| # | commitment | standing | where it lives, or why it does not |
|---|---|---|---|
| 1 | a public research dataset | part | `dataset/` exports the bench's own records as three tables plus a manifest and a card; the card says what the tables cannot support and that no outside party has loaded them (`LIM-10` still stands for reuse, not for existence) |
| 2 | a reproducible experiment configuration | part | `examples/` and `TRIAL.md` describe a run; no one outside has followed them |
| 3 | one report format for research use | have | the report schema, versioned, with a signed instance |
| 4 | citation details | have | `cite/cite.json` + rendered `CITATION.cff` (CFF 1.2.0) carry version, date, licence, the commit the report names and its digest; `cite/anchor/` holds an RFC 3161 token from the DigiCert Timestamp Authority over that digest at 2026-12-13T07:43:10Z, with the imprint checked and the signature walked by `cite/chain.py` to the root pinned in `cite/anchor/ca/` (EKU timeStamping only, root and signer fingerprints written into the record); the two pages and this row are rewritten from that record by `cite/cite.py --sync` rather than retyped, and `--check` refuses a page whose numbers differ from it; Zenodo version DOI `10.5281/zenodo.25455278` (concept `10.5281/zenodo.25455277`) was registered 2026-12-20 for the main snapshot at `6af541b0` / census v329 and is recorded as an artifact snapshot, not a peer-reviewed publication |
| 5 | open problems and counterexamples registered | part | `gap-cards/` and `claims/` register open problems; no outside counterexample has arrived |
| 6 | universities and independent researchers can contribute | part | `CONTRIBUTING.md` is open and the licence is permissive; there are no contributors (`LIM-17`) |
| 7 | multi-institution testing | part | `institutions/institutions.json` is the register and `institutions/institutions.py --status` prints the count in one line: 0 seats, so the single-operator sentence stays true; the register refuses the maintainer key, one key filed twice, a seat that ran nothing, and VERIFIED without a receipt |
| 8 | research that disagrees may be published | have | nothing here can prevent it, and `claims/` is where it would land |
| 9 | limitations and conflicts of interest made public | part | `known_limitations.md` is the conflict-of-interest page; the founder's roles are in `roles-report.md` |
| 10 | research participation, proposals and adopted standards kept apart | have | `CONTRIBUTING.md` separates the three, and adoption is an empty ledger, not a claim |

## 6. The seven acceptance targets

| target | standing | reading |
|---|---|---|
| different language environments can read one report | part | the pages are bilingual and the report is UTF-8 JSON; the human-readable report body is English |
| different organisations can verify a signature independently | have | `offline_verifier/` plus `trust_root_spec.md`; the key fingerprint is published, and no outsider has run it |
| a private deployment can complete the whole battery | part | it can, minus the station that needs pinned texts it does not have (`LIM-03`) |
| evidence can be exported and re-checked elsewhere | have | an archive without `.git` re-checks against the binding beside it; the commit needs a checkout (`LIM-21`) |
| local rules never override the global core | have | `local/local.py` refuses `loosen`, `waive`, `override`, `replace` and `exempt` by name, and no rule may move a floor downwards or change a field the floor did not open |
| cross-organisation reports keep provenance and responsibility | part | the binding names a commit and a run, not an institution |
| compliance conclusions from different jurisdictions are not conflated | have | no compliance conclusion is produced at all |

## The closing principle, read against the tree

Global openness does not mean one rule set: this repository publishes one rule set and does not
claim it for anyone else. Cross-organisation work does not mean agreed conclusions:
`interop/merged.json` prints two verdicts side by side and refuses to average them. Evidence
travels: the binding, the signature and the archive are built to leave this machine. The power to
judge stays spread: nothing here asks a reader to accept a verdict, and the two facts that cap
every claim at E2 — no outside reproduction, no second reviewer — are printed on the same page as
the claims they cap.

A translation of this page is at [GLOBAL.zh-CN.md](GLOBAL.zh-CN.md). It is a translation, not a
second source; where the two differ, this page is the one the commit holds.