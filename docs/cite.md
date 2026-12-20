# What to cite, and what the citation can be checked against

`GLOBAL.md` row 4 of the research table once said `not yet`, with four words beside it: *no DOI and no external anchor*. Both halves were true at first. The 2026-12-20 snapshot now has a Zenodo-issued DOI.

The DOI was registered on 2026-12-20: version DOI `10.5281/zenodo.25455278` for the main-branch snapshot at commit `6af541b0` (census v329), concept DOI `10.5281/zenodo.25455277`. `cite/cite.json` carries the registration, and `CITATION.cff` is rendered from it. This is an artifact-snapshot DOI, not a peer-reviewed publication and not proof of adoption; the RFC 3161 timestamp below remains separate evidence that the report digest existed at a time.

An external anchor needs nothing but a third party willing to say *these bytes existed at this time* — and a timestamp authority will say exactly that about a hash without knowing or caring what the hash is of. So this round took one.

## The anchor

`cite/anchor/ORB-REPORT-0001.tsr` is an RFC 3161 timestamp token from the **DigiCert Timestamp Authority** over the sha256 of `reports/ORB-REPORT-0001.json`:

- digest `b55bbc88b7da…`, 24,383 bytes of report
- the authority answered at **2026-12-13T07:43:10Z**
- 5,996 bytes of token, kept as bytes, sha256 `ce19a28c1edd…`
- the request was built here by hand — version 1, a sha256 messageImprint of the report, `certReq` true — and posted to `http://timestamp.digicert.com`

What was checked, and what was not, is written in `cite/anchor/ORB-REPORT-0001.anchor.json` rather than implied:

- **checked:** the digest appears inside the token, the stated timestamp appears inside the token, and the token on disk hashes to the digest the record claims. So the token is over *these* bytes and carries *that* time.
- **checked, and this is new in 0.20.0:** the authority's signature itself. `cite/chain.py` reads the token as a `TimeStampResp`, extracts the `TSTInfo`, checks the `messageImprint` against the report, checks that the signed attributes carry a `contentType` of `TSTInfo` and a `messageDigest` over the encapsulated `TSTInfo`, verifies the signature over those attributes re-tagged as a `SET` with their original length octets, and walks the certificate chain through the intermediate inside the token to a root pinned in `cite/anchor/ca/`, checking every link's signature and validity at the token's `genTime` and requiring the leaf's extended key usage to be `timeStamping` and nothing else. The record now says `signature_verified: true`, with the verifier, the command, the signer fingerprint, the EKU and the root fingerprint written beside it.

The machine that took the timestamp has no `openssl`, so the walk is this tree's own DER and RSA work rather than a call to a library. `python cite/chain.py --verify` re-does it; `--write` refuses to record anything unless it passes; `--check` refuses a record that names a root the walk did not end at, a signer the token did not sign with, a verification with no command, or a contradiction with the walk it claims.

What is still not established: that this root is the one the world trusts (it is the one pinned here, and its fingerprint is written down, so a reader can disagree with a full stop), and that the authority's clock is right.

A timestamp whose signature nobody walked is a record that an outside party answered. One whose signature is walked, against a root you can see, is evidence — of a time, not of a truth.

## The citation

`cite/cite.json` is the single source. `CITATION.cff` is rendered from it, in Citation File Format 1.2.0, with the keys the format requires (`cff-version`, `message`, `title`, `authors` with `family-names`/`given-names`) plus the ones that make it checkable here: `version`, `date-released`, `license`, `repository-code`, `doi`.

The line a reader actually copies:

> Zhao, Steven (2026). Open Review Bench: a bench that checks its own claims (version 0.19.0), commit 3aeca12, report digest sha256:b55bbc88b7da45a2, timestamped by the DigiCert Timestamp Authority at 2026-12-13T07:43:10Z. https://github.com/SynomosAI/open-review-bench

Three things in it can be checked by anyone with the archive: the commit is the commit the report was tested at, the digest is the report's own digest, and the timestamp is in the token.

## The numbers are written, not retyped

This page, its Chinese twin and row 4 of the research table in `GLOBAL.md` all quote the same five numbers: the digest prefix, the report's size in bytes, the time the authority answered, the token's size and its sha256, and the commit. Until this round they were retyped by hand each time the report was rebuilt. They were also wrong: all three pages still named `5aca79e8ece4` and 23,255 bytes and the time of the previous round's token, while the report on disk hashed to `6bb55c160b47` and the token taken over it said something else — and `--check` passed, because the checker compared the citation with the record and never looked at the pages that quote it.

So the record is now the only place those numbers are written. `python cite/cite.py --sync` rewrites the three pages from it, anchored on the words around each number rather than on the number itself, so a second run changes nothing. `--anchor` runs it after the walk, which means a fresh timestamp cannot leave three pages saying yesterday's digest. And `--check` compares the pages with what `--sync` would write: a page carrying a number the record does not have is refused, a page that has lost one of the sentences it promised to quote is refused (a reader of it would check less than the record says was checked), and a page that says the signature was walked while the record says it was not is refused — which is the same contradiction with the digits taken out.

`--anchor` also walks the token itself now, through `cite/chain.py`, before it returns. It used to stop one command short: the record it wrote said `signature_verified: false`, and the page said "the signature walked", and the only thing that noticed was `cite/chain.py --check` in the next shell.

## What the checker refuses

- A citation with no title, no author, no version, no date, no licence, no repository.
- An author with a family name and no given name, or the reverse.
- A licence that is not the one `LICENSE` starts with.
- No commit, or a commit the report in the tree does not name.
- A report that has moved since the anchor was taken — the anchor would then be a timestamp over different bytes.
- A token that is missing, whose bytes do not hash to the recorded digest, or whose length disagrees with the record.
- A recorded digest that does not appear inside the token, or a recorded timestamp that does not.
- A timestamp in the future.
- `signature_verified: true` with no verifier and no command named.
- A DOI with no registration behind it.
- A how-to-cite line that omits the version or the digest prefix, so a copy of it cannot be checked.
- A `CITATION.cff` on disk that differs from the one `cite.json` renders.
- A page that quotes the anchor with numbers the record does not have, or that dropped one of the numbers it used to quote.
- A page that says the signature was walked when the record says it was not.

`--selftest` is 22/22: one case per refusal, plus the citation as it stands, a commit the report does not name, the three pages as they stand, a page with a retyped digest, a page that lost its timestamp, a page that lost the token's sha256, and an abstract that counts the stations, and the walked-claim contradiction proved in both directions — refused against a record set back to unverified, accepted against the record in the tree.

## What this cannot do

It cannot make anyone cite the bench. It cannot prove the timestamp authority is trustworthy — it proves that *an* authority answered, and names which one. A DOI and this timestamp answer different questions: the DOI names the snapshot; the token says the report digest existed at a time. Neither is peer review. And it cannot stop the report from changing next round: when it does, the anchor goes stale, `--check` says so, and `--anchor` takes a new timestamp over the new bytes — which is what this round did, after the report was rebuilt with the sixty-eighth station in it.

## Reproducing it

```
python cite/cite.py --status
python cite/cite.py --anchor      # the one step that needs the network
python cite/cite.py --render
python cite/cite.py --sync        # the pages that quote the anchor, written from the record
python cite/cite.py --check
python cite/cite.py --selftest
openssl ts -verify -in cite/anchor/ORB-REPORT-0001.tsr -data reports/ORB-REPORT-0001.json -CAfile <digicert-tsa-chain.pem>
```

Chinese page: [cite.zh-CN.md](cite.zh-CN.md).