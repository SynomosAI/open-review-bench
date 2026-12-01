# Reading the ITU Testing Laboratories Database, 2026-12-01

**Status: DRAFT — Not submitted.**
Submission record: No TIDA document number (this is a reading of a public page, not a contribution).

## Proposed source

Open Review Bench (`SynomosAI/open-review-bench`), maintained by Steven Zhao. Internal reading;
it is not an ITU document and speaks for no organisation.

## Contact

Reply on the repository issue tracker. No other channel is monitored.

## Why this page exists
The cover note in this folder is addressed to a testing laboratory. The obvious place to find one
is the ITU Testing Laboratories Database, where the C&I programme lists laboratories it recognises
for ITU-T Recommendations. This page records what that database actually contains, because the
reading changes who the letter can sensibly be sent to.

## What the database lists

Sixteen entries on the page read on 2026-12-01. Two of them are worth separating out at once:
`AA Electro Magnetic Testing Laboratory` (India) carries a note that its accreditation validity
expired on 30 July 2026, so it is listed but not currently valid; the other fifteen carry a
validity date in the future.

| lab | country | accreditation body | what the scope covers |
|---|---|---|---|
| Hermon Laboratories Ltd | Israel | A2LA | K.20/21/41/44/45, G.703–G.993.2, P.313–P.863, T.30, T.38, Q.552 |
| Bharat Test House Pvt. Ltd. | India | NABL | G.664–G.9964, Q.23–Q.1912.5, K.20/21, O.41, P.360, T.4, V.34, H.248 |
| Sunren Telecom Laboratory | India | NABL | G.691–G.9807.1, Q.440–Q.931, K.20/21/44/45, O.172, P.57/76/79, T.4/T.22, V.34/V.90 |
| CETECOM GmbH | Germany | DAkkS | P.1140 only |
| Compliance International Telecom Laboratories | India | NABL | G.691–G.9807.1, Q.23–Q.931 |
| Telecommunication Technology Labs, CAICT | China | CNAS | G.650–G.9964, Q.521–Q.1912.5, H.245/H.248.1/H.264/H.265/H.323, K.20–K.45, L.10–L.87, P.310–P.1203, Y.1564–Y.1731 |
| Ke Mei Ou Lab Co., Ltd. | China | ANAB | G.703–G.993.2, Q.552, I.430, K.20–K.45, P.313–P.370 |
| Potin (Beijing) Technology Co., Ltd | China | CNAS | G.691–G.9807.2, Q.521–Q.1912.5, H.223–H.324, K.21, M.2100/2101/3010, P.310/342/863 |
| China Electronics Standardization Institute CESI Laboratory | China | CNAS | P.800, P.805, P.830 |
| Chengdu Tairui Telecommunication Equipment Test co., Ltd. | China | CNAS | G.650.1–G.7714, H.264, Y.1305 |
| Sterlite Technologies Ltd — OFC Quality Assurance Laboratory | India | NABL | G.650.1, G.652, G.655, G.657 (optical fibre) |
| STL OF Quality Testing Laboratory | India | NABL | G.650.1–G.657 (optical fibre) |
| Indonesia Digital Test House (IDTH) | Indonesia | KAN | K.116 only |
| Guangdong LNP Electrical Testing Technology Co.,Ltd. | China | CNAS | K.20, K.21, K.44 |
| Testing Center of "The Ukrainian State Centre of Radio Frequencies" | Ukraine | NAAU | K.20–K.21, G.168–G.1990, Q.490–Q.2610, Y.1540–Y.2617 |

## The finding that changes the plan

**Not one of the sixteen has a digital-identity or credential Recommendation in its scope.** Every
listed scope is physical layer, transmission, speech or signalling quality, EMC/safety, or optical
fibre: the G, K, L, P, Q, T, V and Y families. Nothing from the X-series identity work — X.1254,
X.509, or the credential and delegation material our own cards are built on — appears anywhere on
the page.

So the letter cannot be sent "to an ITU-recognised laboratory" as a class. A laboratory recognised
for P.1140 speech quality has no accreditation that touches a delegation record, and sending it a
delegation suite would be asking it to work outside its scope. That is a defect in the plan, not a
formality.

## What follows

1. **The database is the wrong list for this ask.** It answers "who may test telecommunication
   equipment", not "who may assess a delegation record". Using it to choose a recipient would
   dress a mismatch as due diligence.
2. **The FG-TIDA route is the one that stays inside a mandate.** WG1 does gap analysis; the
   nineteen cards and the twelve-row interoperability table are exactly that genre of input. It
   requires a filed contribution and a document number, which we do not have.
3. **A non-ITU reviewer is the realistic first reader.** An academic group or an independent
   auditor can read four invariants without an accreditation scope. That is a weaker reader than a
   laboratory, and it should be described as weaker rather than upgraded in the telling.
4. **The asymmetry is now concrete.** Earlier we said no laboratory had seen the suite. This page
   adds the reason: on the public list of laboratories ITU recognises, none is accredited for the
   subject matter. That is a fact about the list, dated 2026-12-01, and it can be rechecked.

## What this page does not claim

- Not that the database is exhaustive: it lists laboratories recognised *by ITU* for *ITU-T
  Recommendations*; a laboratory accredited for identity work elsewhere would not appear here.
- Not that no laboratory anywhere could read the suite. It says the ITU list does not contain one.
- Not that our suite is what WG1 wants. No working-group participant has said anything about it.
- The scope strings above are transcribed from the page; the page is the authority, not this table.
- Nothing here is an endorsement by ITU or by any listed laboratory: naming a laboratory in a table
  is a citation of a public list, and citations are not endorsements. Also not claimed: that a
  laboratory listed here has been approached about this suite.
