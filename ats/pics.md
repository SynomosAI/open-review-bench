# Implementation statement proforma — about *our* record, not a product

**English** · [中文](pics.zh-CN.md)

X.296 asks an implementation to declare what it supports, so that a laboratory knows what it may
test. This page is that table filled in for the one record we publish, in the same spirit: what we
put forward, what we hold back, and what a laboratory may not assume from us.

A party bringing its own record should fill the same table about its own record. Blank is `-`.

## 1. Record under declaration

| item | declared | note |
|---|---|---|
| record | `delegation/chains.json`, seven chains | invented subjects; no deployment observed |
| purpose of the record | illustrate seven invariants, two clean and five with one named defect each | not a sample of field data |
| readable by a stranger offline | yes | one JSON file, one script, no key, no network |
| decides "is the delegation lawful" | **no** | seven fields only |

## 2. Capabilities declared (Y = we support, N = we do not, - = not applicable)

| capability | Y/N/- | note |
|---|---|---|
| declare a delegator per hop | Y | TP-DEL-01 covers it |
| narrow scope monotonically along the chain | Y | by string subset only; see TP-DEL-02 limitation |
| resolve each hop's authority inside the record | Y | external reference required on the first hop |
| declare hop order | Y | TP-DEL-04 |
| authenticate the parties named in the record | N | labels, not authenticated identities |
| verify a signature over the record | N | signing layer is a refusal test only |
| judge whether a scope is semantically appropriate | N | no semantic subset rule exists here |
| judge whether the delegation is lawful | N | out of scope by design |
| resolve a DID or fetch a registry entry | N | no resolver, no network |
| issue a conformance verdict | N | we name a missing field, not a pass |

## 3. Limitations the laboratory should carry into its own report

- A `pass` here means four fields held on one record. It does not mean the chain is sound.
- TP-DEL-02 cannot see a widening expressed with different strings for the same permission
  (`["rd"]` against `["read"]` passes, wrongly).
- The first hop's authority is accepted on a prefix test alone (`urn:`, `did:`, `org:`, `ext:`);
  nothing is fetched to check it exists.
- All four records are ours. A laboratory that reports our fixtures as evidence of field
  behaviour would be reporting an artefact of this repository.

## 4. What this proforma is not

- Not an X.296 PICS for a product: we have no product, and the table is about a published record.
- Not an input a laboratory has asked for. No laboratory has seen this page.
- Not a claim that the capabilities marked N are unimportant; they are the reason the suite stops
  where it stops.
