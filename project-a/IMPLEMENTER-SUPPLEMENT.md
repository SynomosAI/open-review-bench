# Implementer supplement — the byte recipes draft-00 does not contain

**What this changes about blindness.** This file was written by the authors,
from the reference implementation, and is disclosed to implementers on
purpose. A run that uses it is therefore **not** "blind from the spec alone";
the honest label, and the one to put in your receipt, is:

> **spec + supplement, no source**

That is a weaker claim than spec-only and a much stronger one than "read the
code". We chose it because draft-00 as written does not decide S6, S7, S8,
S10, S13, S15 or S17 at all (see [KNOWN-AMBIGUITIES.md](KNOWN-AMBIGUITIES.md)
A5/A6), and an exercise whose central checks can only be guessed measures
guessing. If you would rather attempt spec-only first, stop reading here,
freeze that verifier, and file both results — the difference between the two
scores is a direct measurement of how much of this format lived only in our
code, and we would like that number.

## Provenance, and how to read the rest

Derived 2026-12-11 by plain reading (nothing was executed) of the reference
tree at `c3d9a4bcbeeef1e2e3274a1fa914bb625d2c933a` — the same uibc-core commit
the 58-case corpus is pinned to in [README.md](README.md); `uibc_core/__init__.py:19`
says version `0.5.8`. Files read, with the line ranges each section below
rests on:

| Source | Lines | Used for |
|---|---|---|
| `uibc_core/verify.py` | 26–98, 101–344 | required files, enums, S11, S12 primitives |
| `uibc_core/verify.py` | 347–604 | order of checks, S11 fatal path, S1 |
| `uibc_core/verify.py` | 606–807 | S2, S3 wiring, S4, S12 |
| `uibc_core/verify.py` | 809–1046 | S13, S14, S15, S16, S17, S18 wiring |
| `uibc_core/verify.py` | 1048–1246 | S7, S10, S8, S9, S19 wiring |
| `uibc_core/verify.py` | 1248–1386, 1475–1525 | S5, S6, composition, S0 wrapper |
| `uibc_core/canonical.py` | 33–162, 165–303 | JCS as implemented; root, S7, S8 recipes |
| `uibc_core/signing.py` | 44–172 | seal payload, HMAC, Ed25519, key_id |
| `uibc_core/ed25519.py` | 149–171 | Ed25519 acceptance rules |
| `uibc_core/lifecycle.py` | 30–171 | S3 state machine and semantics |
| `uibc_core/merkle.py` | 41–81, 84–238 | leaf/node/root/proof |
| `uibc_core/anchor.py` | 34–151 | S15 |
| `uibc_core/chain.py` | 36–112 | S17 |
| `uibc_core/policy.py` | 28–130 | S18 |
| `uibc_core/encoding.py` | 22–82 | S14 |
| `uibc_core/freshness.py` | 26–103 | S19 state and evaluation |
| `uibc_core/tsa.py` | 38–158 | S16 token checks |
| `uibc_core/cli.py` | 279–339, 771–783 | key/pubkey file encodings |
| `conformance/cases/` (58) | file inventory + JSON key sets | which shapes actually occur |

Conventions. **"Reference"** means what that code does, defects included.
**"Ruling"** means what to do in this exercise where copying the reference
exactly would be unscorable or dishonest; rulings are few and marked.
**UNDETERMINED** means reading did not settle it. Section 9 lists every place
code and draft-00 disagree; nothing there is smoothed over. Worked examples
were computed from the recipes stated here with a stock SHA-256/JSON library,
not with reference code.

One warning before the details: several checks are **narrower than their
names**. S8 commits only the *last* lifecycle event. S17 has no sequence
number and no closing entry, whatever the spec table says. S15 "anchors"
resolve only against the package's own tree. Implement what is written here,
not what the check name promises, and say in your receipt where you think the
name overclaims.

---

## 1. The maximal package tree

```
<package>/
  manifest.json                  REQUIRED
  identity.json                  REQUIRED
  lifecycle.json                 REQUIRED
  evidence/
    index.json                   REQUIRED
    files/…                      evidence bytes (any subpath the index names)
    merkle.json                  optional  -> S13
    chain.json                   optional  -> S17 (+ policy digests for S18)
    anchors.json                 optional  -> S15
    policies.json                optional  -> S18
    policies/…                   policy artefacts (JSON), named by policies.json
    external_anchor.json         optional  -> S16 (pointer to an RFC 3161 token)
    .lock                        tolerated, never evidence
  signatures/
    seal.json                    optional  -> S6 (absent = unsigned, see §7)
  <embedded verifier path>       optional, only if manifest.embedded_verifier names it
```

Exact structural rules (`verify.py:26, 463–604`):

- Required means exactly the four JSON files. `evidence/files/` as a
  directory is **not** required; an index entry may name any path under
  `evidence/` (the corpus always uses `files/…`). Empty directories are
  invisible to every check.
- Declared files = the four required + `signatures/seal.json` + `"evidence/" +
  entry.path` for each index entry (backslashes replaced by `/` for this
  comparison) + the embedded-verifier path if declared.
- OS junk is ignored anywhere, by lower-cased basename: `thumbs.db`,
  `.ds_store`, `desktop.ini`.
- An undeclared file **at the root** fails S1. An undeclared file in a
  subdirectory outside `evidence/` (including extra files under
  `signatures/`) is a note only, never a failure.
- Under `evidence/`, five structural names are exempt (`merkle.json`,
  `chain.json`, `anchors.json`, `policies.json`, `external_anchor.json`), as
  are `evidence/.lock` and anything under `evidence/policies/`. Anything else
  undeclared under `evidence/` is "uncommitted": in a **format v1** package
  (no `format_version`, or `1`) in default mode it is a note plus a warning,
  **not** a failure; in a **format v2** package, or under the caller's strict
  flag, it fails S1. None of the 58 cases declares `format_version`, so in
  this corpus an unreferenced evidence file does not fail S1 by itself.
- `manifest.allow_extra_files` truthy disables the undeclared-file scan
  entirely, root included. It occurs in no case; we record it because it is a
  hole a second implementer should know exists, not because you must honour
  it. **Ruling:** you may ignore `allow_extra_files`; say so if you do.
- `format_version` is coerced with the host language's integer conversion
  (`"2"` → 2, `2.9` → 2, `true` → 1 in the reference). Known values are 1 and
  2. An unknown or uncoercible version makes S1 `INCONCLUSIVE` — and, as a
  defect, that branch also swallows a missing-file or root-extra failure that
  would otherwise have made S1 `FAIL` (`verify.py:594–604`). Same for
  `min_verifier_version`: if it is a non-empty string above your version
  (dotted-numeric comparison, non-digits stripped per component), S1 is
  `INCONCLUSIVE`, again masking any structural failure. The corpus carries
  `min_verifier_version: "0.5.0"` in the Ed25519 cases; treat your verifier as
  meeting a `0.5.0` floor if you implement this supplement.
- `manifest.embedded_verifier` = `{"path": …, "sha256": …}`: if `path` is
  truthy the file must exist, and if `sha256` is present it must equal the
  file's SHA-256 (compared stripped and lower-cased), else S1 fails. The path
  is not containment-checked. Not in the corpus.
- S16's token and CA bundle live wherever `external_anchor.json` points;
  if that is under `evidence/` they are *not* on the exempt list, so a
  format-v2 package carrying its own token under `evidence/` fails S1. That
  is a reference inconsistency, recorded, not a rule to admire.

## 2. Schemas, as enforced

"Required" below means *required by the code to reach PASS*, which is often
less than what producers write. "Corpus" means present in the 58 but unchecked.
Unknown fields are **never** a failure anywhere. But unknown does not mean
invisible: unknown fields inside `identity.json`, `manifest.json` and
`lifecycle.json` are inside the S6 signed bytes (§5.5); unknown fields in the
last lifecycle event are inside S8; unknown fields in a chain envelope or a
policy artefact are inside those digests; and in the four core documents any
field *named* like a timestamp, identifier or base64 field is judged by
S12/S14 wherever it nests (§8). Unknown fields in `evidence/index.json` are
genuinely invisible: S7 binds a fixed field list.

### 2.1 `manifest.json` — JSON object (a non-object is S1 FAIL and stops the run)

| Field | Type | Status |
|---|---|---|
| `agent_id` | string | required in effect: must equal `identity.agent_id`, which must be truthy (S2) |
| `created_at` | string | required: must be a real RFC 3339 timestamp (S12, §8) |
| `evidence_root` | string, bare 64 lower hex | required in effect when entries exist and S4 passes (S5, exact string equality; format itself never regex-checked) |
| `evidence_count` | integer (not bool) | optional; if present must equal `len(entries)` (S12) |
| `evidence_index_digest` | `"sha256:" + 64 hex` | optional; truthy value triggers S7 |
| `checkpoint_head` | `"sha256:" + 64 hex` | optional; truthy value triggers S8 comparison |
| `lifecycle_head` | string | corpus only — **never compared by any check** |
| `closure` | object | optional; non-null triggers S10 (§5.9) |
| `root_algorithm` | string | optional; dispatch in §5.2. A non-string crashes the reference to S0 |
| `format_version` | int-coercible | optional, default 1 (§1) |
| `min_verifier_version` | string | optional (§1) |
| `policy_hash` | `(sha256:)?[0-9a-f]{64}` | optional; shape only, never resolved (S2) |
| `sink_id`, `audience` | strings | optional; if either present, both must be strings and equal (S2) |
| `embedded_verifier` | object | optional (§1) |
| `freshness_head` | object `{subject, sequence, prev_head}` | optional; read only by S19 (§7) |
| `allow_extra_files` | any | optional hole (§1) |
| `schema`, `agent_version`, `status` | strings | corpus only. `status` has **no enforced vocabulary** |

### 2.2 `identity.json` — object

| Field | Type | Status |
|---|---|---|
| `agent_id` | string, truthy | required (S2) |
| `owner` | string | optional, but it is half the S3 actor allow-list |
| `principal_type` | enum | optional; if present ∈ {`HUMAN`,`SERVICE`,`POLICY`,`SANDBOX_SIM`} (S2) |
| `key_custody` | enum | optional; if present ∈ {`self_held`,`platform_held`,`household_held`,`threshold`,`kms`,`hsm`,`session_delegated`} (S2) |
| `logical_agent_id` | string | optional; `agent_id` must equal it or start with it (S2) |
| `created_at` | string | optional; judged by S12 if a string; S3 fallback boundary |
| `schema`, `agent_type`, `status`, `version` | strings | corpus only, no vocabulary enforced |
| `note_b64` (any `*_b64`) | string | triggers S14 by name (§8) |

### 2.3 `lifecycle.json` — object `{"schema": …, "events": [ … ]}`

`events` missing or empty **passes S3** (an empty log violates no rule the
code states). Each event is an object; a non-object event crashes the
reference state machine to S0 before the strict layer can name it.

| Event field | Type | Status |
|---|---|---|
| `event_type` | enum | required in effect: ∈ {`REGISTER`,`ACTIVATE`,`UPDATE`,`TRANSFER`,`DELEGATE`,`MIGRATE`,`SUSPEND`,`RESUME`,`REVOKE`,`RETIRE`} |
| `event_id` | string | required in effect: unique across events; `null` counts as a value, so two missing ids are a duplicate |
| `previous_event` | string or null | must equal the previous event's `event_id`; `null` for the first |
| `timestamp` | string | required: ISO-8601-parsible for S3, strict RFC 3339 for S12 |
| `actor` | string | must be `identity.owner` or `identity.agent_id`, when at least one is known |
| `sequence_number` | integer (not bool) | **optional**; if present must equal the event's **0-based** index. No corpus case carries it |
| `agent_id` | string | optional; if present must equal the package agent (S2) |
| `payload_hash` | null or 64 lower hex | optional; shape only (S12), contents never checked |
| `signature` | any | corpus only, explicitly not verified |

### 2.4 `evidence/index.json` — object `{"entries": [ … ]}`

Top-level fields other than `entries` are ignored. Draft-00 §3's field names
(`recorded_at`, `action_type`) are stale; these are the real ones:

| Entry field | Type | Status |
|---|---|---|
| `evidence_id` | non-empty string | required, unique (S12). Not UUID-checked |
| `path` | string, relative to `evidence/` | required in effect (S4 containment, §7) |
| `content_hash` | string | must string-equal the file's SHA-256 lower hex (S4). Upper-case or truncated therefore fails S4, not a format check |
| `type` | enum | ∈ {`IDENTITY`,`LIFECYCLE`,`INPUT`,`ACTION`,`TOOL`,`MEMORY`,`OUTPUT`,`EVALUATION`,`HUMAN_DECISION`,`VERIFICATION`,`INCIDENT`,`RETIREMENT`}; unknown **or missing** makes S4 `INCONCLUSIVE`, not FAIL |
| `created_at`, `media_type`, `note`, `action_digest` | any JSON | optional; bound by S7 as-is (`null` when absent); `created_at` also S12-judged if a string |

### 2.5 `signatures/seal.json` — object

| Field | Type | Status |
|---|---|---|
| `algorithm` | `"Ed25519"` or `"HMAC-SHA256"` exactly | required; anything else S6 FAIL |
| `key_id` | 64 lower hex | must equal SHA-256 of the public key (Ed25519) or of the owner key (HMAC, only when a key is supplied) |
| `signature` | base64 string | 64 bytes Ed25519 / 32 bytes HMAC after decoding |
| `public_key` | base64, 32 bytes | required for Ed25519; a truthy one on an HMAC seal is S6 FAIL (algorithm confusion) |
| `schema`, `signed`, `created_at` | strings | **ignored**. `signed` does not select the payload (§5.5); one corpus seal says `"created_at": "fixture"` and that is fine |

### 2.6 The optional evidence documents

`evidence/merkle.json`: `{"algorithm": "rfc6962-sha256", "size": int,
"root": hex, "proofs": [{"index": int?, "path": entry path, "proof": [hex…]}]}`.
`root` is compared lower-cased, so upper-case hex is accepted here (and only
here). `index` may be absent; if present it must be right. Every indexed path
must carry a proof.

`evidence/anchors.json`: `{"resolver": "evidence-merkle", "anchors": [ … ]}`,
each anchor `{id: non-empty string, version: int ≥ 1, leaf_hash: 64 lower hex,
anchored_at: RFC 3339, root: 64 lower hex, size: positive int, index: int,
proof: non-empty list of hex}`. The list must be non-empty. (`version: true`
passes the reference's integer test; you need not copy that.)

`evidence/chain.json`: `{"schema": …, "receipts": [{"envelope": {…any object…},
"previous_receipt_hash": 64 lower hex}]}`. Non-empty. `schema` is ignored.
The envelope shape is deliberately unchecked — corpus envelopes are
`{"at": …, "receipt": …}`; an envelope string field `policy_digest` is what
S18 resolves. There is no `seq`, no closing entry, no per-receipt signature
check.

`evidence/policies.json`: `{"policies": [{"digest": "(sha256:)?64hex",
"path": "evidence/policies/retention.json"}]}`. Non-empty. `path` is relative
to the **package root**, not to `evidence/`, and is not containment-checked
in the reference (a `../` policy path reads outside the package — **ruling:**
refuse escapes and say so; no case needs the hole). The artefact must be JSON
(any JSON value; corpus: `{"days":90,"policy":"retention"}`).

`evidence/external_anchor.json`: `{"digest_of": relpath = "manifest.json",
"tsr": relpath, "cabundle": relpath, "tsr_sha256": hex?}` — S16, §5.10.

`manifest.closure`: six fields, §5.9. Freshness state (never in the package):
`{"schema": "uibc-freshness/1", "subjects": {subject: {"head": str,
"sequence": int?, "accepted_at": str?}}}`.

---

## 3. Canonical JSON, exactly as implemented

Draft-00 §4's one line ("UTF-8, keys sorted, no insignificant whitespace")
undersells and misdescribes the code: the reference implements **RFC 8785
(JCS)** (`canonical.py:33–162`), and this supplement declares it JCS, which
the spec never did. Use any conforming JCS library; the points below are
where you must check that yours and ours agree, plus our deviations.

- Object keys sorted by **UTF-16 code-unit order** (the reference sorts by
  the UTF-16-BE encoding of the key), recursively. Arrays keep order. No
  whitespace. Output is UTF-8 bytes, no trailing newline.
- Strings: only `"` , `\` and U+0000–U+001F are escaped (`\b \t \n \f \r`,
  else `\u00xx` lower-case hex); `/` and non-ASCII are literal UTF-8. No
  Unicode normalisation: NFC and NFD spellings hash differently. A lone
  surrogate (e.g. from `"\ud800"` in the source) makes the reference raise
  on UTF-8 encoding — treat uncanonicalisable state as a failure of the
  check that needed the bytes, never as a skip.
- Numbers are ECMAScript `Number::toString` **applied to the parsed value**,
  so source spelling is lost: `1.0` → `1`, `1e2` → `100`, `-0` and `-0.0` →
  `0`, `0.000001` stays fixed, `1e-7` → `1e-7` (no padded exponent),
  `1e20` → `100000000000000000000`, `1e21` → `1e+21`. NaN/Infinity are not
  JSON and are refused (S11 catches the literals earlier). Integers within
  ±(2^53−1) print as themselves; a larger integer is accepted **only if an
  IEEE-754 double equals it exactly** (so `2^60` yes, `2^53+1` is refused
  outright, where a stock JCS library in a double-only language would
  silently round it). If your parser is double-only, `2^53+1` in a signed
  document is a known divergence point: no corpus case exercises it, and we
  have no canonical-form vectors yet — that debt stands.
- Nesting deeper than **128** objects/arrays is refused by the canonicaliser
  (S11's own ceiling is 512; a 200-deep manifest passes S11 and then fails
  wherever its bytes are needed).
- Duplicate member names never reach the canonicaliser: the parser keeps the
  last, S11 names the duplicate (§7), and every digest is over the
  last-wins document.
- Booleans/null are `true`/`false`/`null`. There is no other scalar.

Below, `JCS(x)` is those bytes and `H(x)` is lower-case hex SHA-256.

## 4. Hashes of files

`content_hash` = `H(file bytes)`, bare, no prefix, no line-ending handling.

## 5. The byte recipes

### 5.1 Evidence root, legacy (the corpus algorithm)

```
evidence_root = H( JCS( sorted( recomputed content hashes ) ) )
```

Three precisions the spec misses. (1) The inputs are the hashes **recomputed
from the files on disk** for entries that passed S4's existence and
containment tests — not the declared `content_hash` strings, though S5 only
runs when S4 had no failures, so on that path they coincide. S8 reuses the
same recomputed list even when S4 failed, i.e. over the surviving files only.
(2) Sorting is plain string order of lower-hex (ASCII order), duplicates
kept: declaring the same file twice changes the root. (3) The canonical form
of a list of hex strings is just `["…","…"]`, so §3's hard cases do not arise.

Examples: root of no hashes = `H("[]")` =
`4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945`;
root of `["a"×64]` =
`5adb8c3d42601f14dc3c467830d23dcc75ffae17236d02c6bb26c6e31b1c3c8e`.

### 5.2 Evidence root, `merkle-aer1…` (not in the corpus, name is misleading)

If `manifest.root_algorithm`, stripped and lower-cased, **starts with**
`merkle-aer1`, the root is the §5.6 tree root over
`leaf_hash(bytes.fromhex(h))` for `h` in the sorted recomputed hashes, bare
hex. Despite the name this uses the **RFC 6962 profile** (0x00/0x01 prefixes,
promoted tail), not AER-1's construction — the reference's `merkle.py` has an
`aer1` profile and this call site does not select it (`canonical.py:194–211`).
Any other value, including unknown algorithm names, silently falls back to
§5.1; an unknown `root_algorithm` is never itself a failure. We flag both
facts rather than defend them.

### 5.3 S7 index-metadata digest — two scopes, and the corpus is the old one

For each index entry build a row, sort rows by `path` (host string order;
stable, so duplicate paths keep index order), then
`evidence_index_digest = "sha256:" + H( JCS(rows) )`.

- **v1.1 row:** `{"path": str(path or ""), "type": …, "note": …,
  "action_digest": …}` — absent fields are present as `null`, not omitted.
- **v1.2 row:** the v1.1 row plus `evidence_id`, `media_type`, `created_at`
  (again `null` when absent).

`content_hash` is excluded on purpose. Verdict: stored digest equals v1.2 →
S7 `PASS`; equals v1.1 only → S7 **`INFO`**, a fourth row value draft-00 and
the adapter protocol do not admit, meaning "bound, but `evidence_id`,
`media_type` and `created_at` could be rewritten unseen"; equals neither →
`FAIL`. `INFO` does **not** compose (§6). This matters immediately: every
corpus package that carries `evidence_index_digest` and was not mutated in
its metadata matches **v1.1 only** (we recomputed the case bytes against
this recipe), so a verifier that knows only v1.2 fails the clean checkpoint
and Ed25519 cases, and one that maps `INFO` to a composing `INCONCLUSIVE`
can never pass case 06. **Ruling:** emit the row as `INFO` (the runner
tolerates it; only `FAIL` rows name checks) or as `INCONCLUSIVE` explicitly
excluded from composition — state which.

Example (v1.2, one entry): rows =
`[{"action_digest":null,"created_at":"2026-01-01T00:00:00Z","evidence_id":"e1","media_type":"text/plain","note":null,"path":"files/a.txt","type":"ACTION"}]`
→ `sha256:78ce861b62c12825b0ea7a8cde4cfa8634691b23665268d81b84078c66de0c79`.

### 5.4 S8 checkpoint head (and S9's pin, and S19's head)

```
lifecycle_head = "sha256:" + H( JCS({
    "count":                len(events),
    "last_sequence_number": last event's sequence_number, or null,
    "last_event_digest":    H(JCS(last event))  [bare hex], or null }) )

checkpoint_head = "sha256:" + H( JCS({
    "lifecycle_head":        lifecycle_head,
    "evidence_root":         recomputed root (§5.1/5.2, bare hex),
    "evidence_index_digest": §5.3 digest in the selected scope,
    "evidence_count":        len(entries) }) )
```

Scope selection (`verify.py:1051–1072`): v1.2 by default; v1.1 if S7 matched
v1.1 only; if the manifest has a `checkpoint_head` but no
`evidence_index_digest`, try v1.2 then v1.1 — using the **declared**
`manifest.evidence_root` for that trial, unlike the real computation — and
keep the first scope that reproduces the stored head, else v1.2. If S7
failed, scope stays v1.2.

What S8 does and does not catch, plainly: truncation or extension of the log
(count and last event move), any evidence byte, count or bound metadata
change. Editing an **earlier** lifecycle event while keeping count and last
event intact is invisible to S8; only S3 semantics and a lifecycle-bound
seal stand there. `manifest.lifecycle_head`, where present, is never
compared. S9 compares the same recomputed `checkpoint_head` string, prefix
included, to the caller's pin. S19 remembers the same string.

Example: empty log → `lifecycle_head` =
`sha256:399ceceac41e16b36cbd8b0fa14e35c54982f0fd3c1ac45dfae6e10307aa7bb4`;
with no evidence (root `4f53cda1…`, index digest `sha256:4f53cda1…`, count 0)
→ `checkpoint_head` =
`sha256:1d93a90fa5e95e32dd49f6881d7776bc5f061a55c87b252f688bb4354ab7ef43`.

### 5.5 S6 signed bytes — the gap A5 named, closed

The signed payload is the JCS of a wrapper object holding the **whole parsed
documents**, unknown fields included, seal file not included:

```
lifecycle-bound:  JCS({"identity": <identity.json>, "manifest": <manifest.json>,
                       "lifecycle": <lifecycle.json>})
legacy:           JCS({"identity": <identity.json>, "manifest": <manifest.json>})
```

(JCS key order makes the bytes start `{"identity":…,"lifecycle":…,"manifest":…}`.)
The verifier tries lifecycle-bound first, then legacy, **regardless of the
seal's `signed` field**, and reports which coverage verified; a legacy pass
is still S6 `PASS`, with the limitation in the detail. One asymmetry: for
HMAC an empty lifecycle object `{}` skips the lifecycle-bound attempt; for
Ed25519 it does not. Evidence bytes, the index, the tree, the chain and the
anchors are **not** signed directly — they are covered only as far as
`manifest.evidence_root` / `evidence_index_digest` / `checkpoint_head`
commit to them, and a package sealed without the latter two leaves its
metadata and tree unsigned. Say that in your receipt if it surprises you; it
should be on the record.

- **Ed25519** (RFC 8032, pure, no pre-hash, no context): `signature` is
  standard base64 (with padding) of the 64-byte signature over the payload
  bytes above; `public_key` is standard base64 of the 32 raw public-key
  bytes, carried in the seal; `key_id = H(public key bytes)`. Acceptance is
  stricter than some libraries (`ed25519.py:149–171`): exact lengths,
  `S < L`, canonical y-coordinates for both the public key and `R`,
  small-order `A` or `R` refused, cofactorless equation `[S]B = R + [H]A`.
  A stock library that accepts small-order or non-canonical encodings will
  diverge on crafted inputs only; no corpus case is one. Base64 here is
  alphabet-validated but pad bits are **not** checked (S14 does not look at
  the seal).
- **HMAC-SHA256**: `signature` is standard base64 of
  `HMAC-SHA256(key, payload)`; `key_id = H(key bytes)`. The key is raw bytes
  supplied by the caller, never in the package; the reference CLI reads it
  from a file of bare hex (32 bytes as generated, but any hex length is
  accepted on load), and a pinned Ed25519 public key from a file of bare
  64-hex (`cli.py:279–339`). The 58-case adapter passes no key, so corpus
  HMAC seals are `INCONCLUSIVE` in open mode and their signature bytes are
  never even shape-checked — a truncated HMAC signature is indistinguishable
  from a sound one without the key. That is the A5 defect, confirmed in code.
- Example: payload `{"identity":{"agent_id":"a1"},"manifest":{"agent_id":"a1"}}`
  under a 32-byte all-zero HMAC key gives signature
  `iwP9Sl/zbXH5g8qTfXf5y8uX3sT4R/pMTJ+7g/keoXA=`; `key_id` of that key is
  `66687aadf862bd776c8fc18b8e9f8e20089714856ee233b3902a591d0d5f2925`.

Key custody stands as the spec says: the Ed25519 key read out of the package
proves internal consistency only. A caller-pinned public key that differs
from the seal's is S6 `FAIL`; supplying an HMAC key for an Ed25519 seal is
also S6 `FAIL`, not an ignored flag.

### 5.6 Merkle tree (S13, and the tree S15 resolves against)

RFC 6962 construction, same as RFC 9162's:

```
leaf = SHA-256(0x00 ‖ evidence file bytes)        # the bytes, NOT content_hash
node = SHA-256(0x01 ‖ left ‖ right)               # raw 32-byte children
root([])  = SHA-256("")  = e3b0c442…b855
root([x]) = x
root(n>1) = node( root(first k), root(rest) ),  k = largest power of 2 < n
```

Leaf order is index entries **sorted by `path`** (host string order), one
leaf per entry, duplicates included; a file that cannot be read contributes
a problem and *no leaf*, which shifts later indices in the reference — a
missing file already fails S4, so do not try to be cleverer than failing S13
too. The unbalanced tail is promoted by the recursive split, never
duplicated. Proofs are sibling hashes bottom-up, hex in the document
(upper-case and embedded spaces survive the reference's hex decoder; each
sibling must decode to exactly 32 bytes), folded with the standard
`fn`/`sn` algorithm: start `fn = index`, `sn = size−1`, `r = leaf`; for each
sibling, if `fn` is odd or `fn == sn`, `r = node(sibling, r)` and then halve
`fn`,`sn` while `fn` is even and non-zero, else `r = node(r, sibling)`;
halve both; accept iff `r` is the root **and** `sn == 0` — which enforces
exact proof length. S13 folds proofs against the **recomputed** root, and
separately requires `algorithm == "rfc6962-sha256"`, `size ==` number of
readable leaves, declared root equal (lower-cased), every proof's path known
and index (if present) correct, and **every** entry proven — a dropped proof
fails even if the root is right.

Example: `leaf("hello\n")` =
`54a6dc1bfc990ced3f5757264f357ad708a9ee54ce3d117299641b234f6d5800`,
`leaf("world\n")` =
`83f0b0caa2071ea7f6e8541e8615a624f35b3b222656b8fd040843d0c065eb25`,
two-leaf root =
`43074b43be752901bdc7f01148c84abe48f1cf68214d6650c0628c34af188685`.

### 5.7 S15 anchor proof model — offline, self-referential, and named too grandly

There is no network, no OpenTimestamps, no Nostr and no third party in S15,
whatever draft-00 §8 describes. `resolver` must be exactly
`"evidence-merkle"`; anything else — including a genuine external log — is
S15 **`FAIL`**, not "unresolved" (the reference's detail text speaks of
external anchors "unresolved by design", but the count is hard-coded 0,
`anchor.py:151`). Each anchor must then satisfy, all of it: field shapes as
in §2.6; `root` equal to the §5.6 root recomputed from this package (an
anchor to a root we cannot recompute is FAIL, which is case 29's whole
point); `index` inside the evidence set; `leaf_hash` equal to the actual
leaf at that index; and the proof folds (§5.6) from `leaf_hash` at
`index`/`size` to the declared root. `size` is never compared directly to
the leaf count — root plus proof constrain it in practice. Two edges:
`proof` must be non-empty, so a **single-leaf package can never carry a valid
anchor** (its true proof is empty); and if any evidence file is unreadable the
recomputed root and leaf list are abandoned altogether and the
root/leaf/index cross-checks are skipped, leaving only shape and
self-consistency of the anchor's own proof (S4 fails the package anyway,
but S15 itself can pass over a missing file). **Ruling:** fail that case
instead and say so, or copy it and say so — but do not do it silently.
`anchored_at` is shape-checked only; nothing relates it to the package's
times, and its offset test (`hh ≤ 14`, `mm ≤ 59`) is laxer than S12's.

### 5.8 S17 chain, S18 policy digest

```
receipt_digest(envelope) = H( JCS(envelope) )          # bare hex, envelope only
receipts[0].previous_receipt_hash = "0" × 64            # genesis
receipts[i].previous_receipt_hash = receipt_digest(receipts[i-1].envelope)
policy digest = "sha256:" + H( JCS(artefact JSON) )    # bare hex also accepted
```

That is the whole of S17: link continuity and genesis. No `seq` from 1, no
closing entry, no length commitment, no signature, no binding to the
evidence root or the seal — a chain can be truncated at the tail, or
replaced wholesale by another self-consistent chain, and S17 passes.
Draft-00's table promises `seq` and a closing entry; the code has neither
(§9). A malformed item (non-object, no envelope object, back-link not 64
lower hex, uncanonicalisable envelope) is a problem and the reference then
carries a stale or absent predecessor digest into the next comparison;
any implementation that fails S17 on the first malformation agrees on every
verdict, if not on every detail string.

S18 runs only when `policies.json` exists — a chain declaring
`policy_digest`s with no policies document is **not** checked at all. When it
runs: every listed artefact must be readable JSON hashing to its declared
digest, and every string `envelope.policy_digest` in `chain.json` (if
present) must be among the resolved digests; malformed or unresolvable is
FAIL.

Examples: `H(JCS({"at":"2026-11-18T00:00:00Z","receipt":"r1"}))` =
`154bf1c6ce09b776ad9cfb1f0769e8b8d251f9c4ea083de3396ceec5c582dbce` (this is
the corpus chain's second back-link, so you can check your JCS against the
case bytes directly). `H(JCS({"days":90,"policy":"retention"}))` =
`bd859a9292040fda48b183eb08d6b47b9c61adf0f4666c4fcebb813c51bc8fb2`.

### 5.9 S10 closure — declaration, recorded, not verified

Triggered by `manifest.closure` being non-null. It must be an object in which
all six of `model_weights`, `tokenizer`, `chat_template`, `engine_build`,
`decoding`, `numeric_env` are strings matching `^(sha256:)?[0-9a-f]{64}$`.
Extra fields ignored; identical digests for all six pass (the corpus does
exactly that); nothing is resolved against any artefact. All six → `PASS`
("declaration only"), otherwise `FAIL` naming the missing/malformed fields.
Absent closure → no row. Reference defect worth knowing: S10 reuses the
verifier's `missing` variable, so an **incomplete closure makes a present
seal invisible** and S6 then reports the package unsigned
(`verify.py:1112–1132, 1266`). Verdicts in the corpus are unaffected (the
closure cases carry open-mode HMAC seals, `INCONCLUSIVE` either way).
**Ruling:** do not copy this; judge the seal that is there.

### 5.10 S16 RFC 3161 — decidable in outline, environment-dependent in fact

Triggered by `evidence/external_anchor.json`. The token is a DER
`TimeStampResp`; status must be `granted` or `granted_with_mods`; the
message imprint must equal SHA-256 of the bytes of `digest_of` (default
`manifest.json`) — the imprint's own algorithm field is not checked;
`tsr_sha256`, if declared, must match the token file; some certificate in the
token must be **directly** issued by a certificate in the supplied PEM CA
bundle (one level, no validity-period, EKU or revocation check); and the CMS
signature over the signed attributes (the `[0]` tag rewritten to `SET OF`,
0xA0→0x31), or over the encapsulated content if there are no signed
attributes, must verify under that certificate (RSA PKCS#1 v1.5, ECDSA, or
Ed25519; SHA-256/384/512, defaulting to SHA-256 for anything else).
Environment dependence, plainly: without an ASN.1 library the reference
reports S16 `INCONCLUSIVE`; with ASN.1 but without a crypto library it
reports `FAIL`. No corpus case carries a token, and a byte-exact S16 is
**UNDETERMINED** by this supplement beyond the outline above — if you
implement it, your chain-validation choices will be stricter than ours and
that is fine, provided an unjudgeable token is never `PASS`.

---

## 6. Composition — what the code does, which is not quite §5 of the spec

Rows actually emitted compose as: any `FAIL` → `FAIL`; else any
`INCONCLUSIVE` → `INCONCLUSIVE`; else `PASS` (`verify.py:1380–1386`). The
load-bearing word is *emitted*. A check whose triggering material is absent
emits **no row at all** in the reference, so it cannot cap the verdict; that,
not a not-applicable value, is how case 06 passes without S9/S13/S15/S16/S17/
S18/S19 inputs. `INFO` (S7 v1.1 only) is emitted and ignored by composition.

**Ruling for the adapter:** the protocol asks you not to let absence and
"not checked" look alike. Either omit absent-material rows exactly as the
reference does, or emit them `INCONCLUSIVE` with a "material absent" detail
and exclude precisely those rows from composition. Both give identical
verdicts; the second is the better receipt. Material **present but
unverifiable** (unsigned package, HMAC without key, S16 without ASN.1, S5
skipped, unknown evidence type) always composes. This settles
KNOWN-AMBIGUITIES A9 in favour of the ruling already stated there, now with
the code behind it.

Two early exits and one wrapper:

- S11 finding "not valid UTF-8", "not parseable JSON" or nesting past 512 in
  any core file ends the run: verdict `FAIL`, **only the S11 row**. A
  duplicate member name or a raw control character fails S11 but is *not*
  fatal — the reference's fatal list looks for the words "repeated member
  name" while its scanner emits "duplicate member name", so duplicates were
  meant to be fatal and are not (`verify.py:197–198, 400–402`). Parsing
  continues last-wins and later checks judge that document.
- `manifest.json` parsing as a non-object ends the run after S11 + S1 `FAIL`.
  The other three documents get no such guard.
- Any unhandled exception anywhere — malformed JSON in an *optional*
  document (`merkle.json`, `anchors.json`, `chain.json`, `policies.json`,
  `external_anchor.json` are loaded unguarded), a non-object seal, a
  non-object lifecycle event, `entries` not a list, a non-string
  `root_algorithm` on the S5 path — discards every row computed so far and
  returns `FAIL` with a single **`S0`** "verifier robustness" row
  (`verify.py:1500–1525`). S0 is not in draft-00. **Ruling:** fail closed the
  same way, but attribute the failure to the check that owns the material
  (malformed `chain.json` is S17 `FAIL`, and so on) and keep the rows you
  already have; an S0-only report names no expected check and teaches
  nobody anything. No corpus case needs S0.

Order of evaluation in the reference (row order in its report, not a
requirement on yours): S11, S1, S2, S3, S4, S12, S13, S14, S15, S16, S17,
S18, S7, S10, S8, S9, S19, S5, S6. Dependencies that do matter: S5 needs
S4's failure list; S8 needs S7's scope; S19 runs **before** S5 and S6, which
is half of why its baseline defect (§7, S19) exists.

## 7. Applicability, composition and attribution, check by check

"Absent" = triggering material not in the package and not supplied by the
caller. Every emitted `FAIL`/`INCONCLUSIVE` composes except S7 `INFO`.

| ID | Trigger | Absent | Malformed / unverifiable | What it actually judges |
|---|---|---|---|---|
| S11 | always; the 4 core files only | a missing file is silently skipped here (S1 owns it) | invalid UTF-8 / unparseable / `NaN`,`Infinity` literals / >512 nesting → FAIL, run ends; duplicate member name, raw control char (<U+0020 except tab/LF/CR, anywhere in the text) → FAIL, run continues | bytes, before parse. Seal and optional docs are **not** S11-scanned; a duplicate name in `seal.json` is invisible |
| S1 | always | — | missing required file, root extra, uncommitted `evidence/` file (v2/strict), bad embedded verifier → FAIL; unknown `format_version` or unmet `min_verifier_version` → INCONCLUSIVE (masking FAIL, §1) | §1. If any required file is missing the other documents are treated as empty, so expect S2 FAIL, S3/S4 vacuous PASS, S5 INCONCLUSIVE alongside |
| S2 | always | — | any problem → FAIL | agent_id agreement (identity truthy, manifest equal, per-event if present), `principal_type`, `key_custody`, `logical_agent_id` prefix, `policy_hash` shape, `sink_id`=`audience`. **Not** `status`, `agent_type`, `version`, `schema` |
| S3 | always | no events → PASS | any violation → FAIL | first event `REGISTER`, exactly one `REGISTER`, known types, unique `event_id`, `previous_event` chain, `RESUME` only immediately after `SUSPEND`, nothing after `REVOKE`/`RETIRE`, at most one `ACTIVATE`, timestamps parsible, non-decreasing, year ≥1970, not later than (`manifest.created_at` or `identity.created_at`) + 86 400 s, actor in {owner, agent_id} when known, `sequence_number` = 0-based index when present. No other transition rules: `SUSPEND` twice, `TRANSFER` after `REGISTER`, etc. all pass |
| S4 | always | no entries → PASS (0 checked) | missing file, symlink (even pointing inside), realpath outside `evidence/`, hash mismatch → FAIL; unknown/missing `type` with no failures → INCONCLUSIVE | per-entry existence, containment, `H(bytes)` = `content_hash` exactly. Path escape (`../manifest.json`, absolute paths) lands here, because the file exists and then fails containment; a path escaping to a nonexistent file reads as "missing" |
| S5 | always emitted | no entries, or any S4 failure → INCONCLUSIVE ("skipped"), composing | root mismatch → FAIL | §5.1/5.2 vs `manifest.evidence_root`, exact string |
| S6 | always emitted | no seal: open mode → INCONCLUSIVE; caller supplied an HMAC key → FAIL. (A pinned public key with no seal is still only INCONCLUSIVE) | unreadable seal JSON, unknown algorithm, bad/short public key, `key_id` mismatch, pin mismatch, HMAC key offered for Ed25519, `public_key` on HMAC, signature invalid under both payloads → FAIL; HMAC seal without key → INCONCLUSIVE, signature unexamined | §5.5. Deleting the seal and truncating an HMAC signature therefore still fire no FAIL in open mode — confirmed defect, not behaviour to praise |
| S7 | truthy `manifest.evidence_index_digest` | no row | neither scope → FAIL; v1.1 only → INFO, non-composing | §5.3 |
| S8 | truthy `manifest.checkpoint_head` (the head is recomputed regardless, for S9/S19) | no row | mismatch → FAIL; state uncanonicalisable → FAIL (the reference can emit two S8 FAIL rows here; emit one) | §5.4 |
| S9 | caller pin | no row | mismatch → FAIL | recomputed head = pin, exact string |
| S10 | `manifest.closure` non-null | no row | incomplete/malformed → FAIL | §5.9, declaration only |
| S12 | always | — | any problem → FAIL | §8, plus: `evidence_id` present/unique, `manifest.created_at` real, `evidence_count` agreement, `payload_hash` shape. Runs over the 4 core documents only |
| S13 | `evidence/merkle.json` exists | no row | any problem → FAIL; unparseable file → reference S0 (ruling: S13 FAIL) | §5.6 |
| S14 | ≥1 string field named `*_b64`, `*_base64` or `base64` in the 4 core docs | no row | any problem → FAIL | §8. The seal's base64 is never S14-judged |
| S15 | `evidence/anchors.json` exists | no row | everything, including an external/unknown resolver and an unrecomputable root → FAIL; there is no INCONCLUSIVE path | §5.7 |
| S16 | `evidence/external_anchor.json` exists | no row | no ASN.1 library → INCONCLUSIVE; unreadable files, imprint/chain/signature problems → FAIL | §5.10 |
| S17 | `evidence/chain.json` exists | no row | empty receipts, malformed item, bad genesis, broken link → FAIL | §5.8 |
| S18 | `evidence/policies.json` exists | no row — chain policy digests then go unchecked | empty list, unreadable/non-JSON artefact, digest mismatch, unresolvable receipt digest → FAIL | §5.8 |
| S19 | caller state file | no row | see below | replay marker, plus a sequence extension the spec does not define |

**S19 in full** (`freshness.py:53–103`, `verify.py:1193–1246`). Subject is
`manifest.freshness_head.subject`, else `manifest.agent_id`, else
`identity.agent_id`; no subject → INCONCLUSIVE. An unreadable or wrong-shaped
state file → **FAIL** (not "no prior observation" — that much of draft-00
§7.5 the code honours); a nonexistent file is an empty state. No record for
the subject → INCONCLUSIVE, and the head is then **recorded**. Record
present, no sequence presented: same head → PASS, different head →
INCONCLUSIVE ("cannot be placed") and the marker is left intact. Beyond the
spec, `manifest.freshness_head.sequence` / `prev_head` are implemented:
sequence below the recorded one → FAIL (regression); equal sequence with a
different head → FAIL (fork); advanced sequence whose `prev_head`, if given,
is not the recorded head → FAIL; otherwise PASS, and a PASS re-records the
marker. A non-integer sequence, or a sequence against a record that has
none (and a different head), is INCONCLUSIVE.

The §7.6 defect is **still present at this commit**, not only at 0.5.0 as the
spec says: S19 records a first-observation baseline (and re-records on PASS)
without looking at any other check, and it runs before S5/S6 are even
computed, so a package that fails S4, S5 or S6 still sets the marker its
successor is judged against. **Ruling, unchanged from KNOWN-AMBIGUITIES A7:
implement the text, not the defect** — record only when the rest of the
package is accepted, and say in your receipt that you diverge from the
reference here on purpose. No 58-case row scores S19 either way.

### Attribution — where specific faults land, including "nowhere"

| Fault | Check(s) |
|---|---|
| index path escapes `evidence/` (`../`, absolute, symlink out) | S4 FAIL; S5 then INCONCLUSIVE |
| symlink to a file inside `evidence/` | S4 FAIL anyway |
| duplicate `evidence_id`; missing/blank `evidence_id` | S12 FAIL (deliberately not S4) |
| duplicate `event_id`; duplicate `REGISTER`/`ACTIVATE` | S3 FAIL |
| same file declared twice (distinct ids) | no direct check; S5 root moves, S12 if `evidence_count` was not updated, S7/S8 if present. A producer who updates all three has a valid package with a duplicated file |
| `evidence_count` ≠ entries, or not an integer | S12 FAIL |
| unreferenced file under `evidence/` | v1 default: **nothing** (note + warning); v2/strict: S1 FAIL. Deregistering an entry but keeping the file is caught in the corpus by S5/S12, not by the stray file |
| undeclared root file / nested file outside `evidence/` | S1 FAIL / nothing |
| lifecycle event before creation | **nothing**, if it is ≥1970, monotonic and not >created+24 h. There is no "not before `created_at`" rule. Corpus case 46 fails for a different reason — its events use `{type, at}` instead of the real field names, so S3 sees unknown types, duplicate null ids and no timestamps. Do not read case 46 as evidence of a creation-time check; we nearly did |
| event >24 h after `created_at`; event before 1970; time going backwards | S3 FAIL (and S12 if >300 s ahead of *your* clock) |
| unresolvable / external anchor; anchor proof corrupt; leaf not a digest; 30 February | S15 FAIL, all of them |
| upper-case or truncated `content_hash` | S4 FAIL (string mismatch) |
| upper-case merkle `root` | accepted |
| unknown `status` / `agent_type` / `schema` | **nothing** |
| unknown evidence `type` | S4 INCONCLUSIVE |
| seal deleted; HMAC signature truncated (open mode) | S6 INCONCLUSIVE, no FAIL |
| Ed25519 signature bit-flip; seal JSON corrupted | S6 FAIL |
| index metadata rewritten, bytes untouched | S7 FAIL if a digest is carried and the field is in scope; `evidence_id`/`media_type`/`created_at` rewrites are invisible under a v1.1 digest except through S12/S6 |
| lifecycle tail dropped | S8 FAIL if a checkpoint is carried; otherwise nothing inside the package |
| earlier lifecycle event edited, count and last event kept | S6 if lifecycle-bound, S3 if semantics break, else **nothing** |
| chain tail dropped; whole chain replaced | **nothing** (S18 only if policy digests stop resolving) |
| policy digest declared, no `policies.json` | **nothing** |
| closure field dropped / not a digest | S10 FAIL |
| duplicate JSON member name in a core file / in the seal | S11 FAIL (run continues) / **nothing** |
| impossible date, missing zone, leap second | S12 FAIL; in `anchored_at`, S15 FAIL |
| base64 padding stripped or stray character, in a `*_b64` field | S14 FAIL |
| revoked or rotated signing key | **nothing** — still not wired in, as A11 says |

## 8. Enums, timestamps, identifiers, hashes, base64 — as enforced

Enums actually enforced are exactly: lifecycle `event_type` (10, §2.3),
evidence `type` (12, unknown = INCONCLUSIVE), `principal_type` (4),
`key_custody` (7), seal `algorithm` (2), merkle `algorithm` (1), anchor
`resolver` (1). `status`, `agent_type`, `schema`, `media_type`, `signed`,
`root_algorithm` (beyond the `merkle-aer1` prefix) and `format_version`
beyond {1,2} have no vocabulary. Draft-00's "enum fields valid" (S2) means
the two identity enums and nothing else.

**Timestamps (S12).** Judged by field *name*, recursively, in the four core
documents, string values only: `timestamp`, `created_at`, `updated_at`, `at`,
`issued_at`, `effective_at`, `observed_at`. Form:
`YYYY-MM-DDTHH:MM:SS(.digits)?(Z|±HH:MM)` — uppercase `T` and `Z` only,
seconds mandatory, fractional seconds any length, offsets allowed. Real
calendar date (1900 not a leap year), seconds ≤ 59 (leap second refused),
offset `hh ≤ 14`, `mm < 60`, and `14:00` is the only legal 14. **Hours and
minutes of the time itself are not range-checked**: `2026-01-01T99:99:00Z`
passes S12 in the reference, because the only code that would notice is the
future-skew parse, whose failure is swallowed (`verify.py:231–250, 302–319`).
**Ruling:** check `HH ≤ 23`, `MM ≤ 59` and note the divergence; no case
turns on it. A timestamp more than **300 s ahead of the verifier's clock** is
S12 FAIL; the past is unbounded. That makes verdicts clock-dependent by
design — the corpus is safely in the past, but a package verified in the
minute it was sealed, on a skewed clock, can fail. Non-string timestamp
values are ignored everywhere except `manifest.created_at`, whose absence or
non-timestamp value is S12 FAIL. S3's own parse is laxer (host ISO-8601,
zone-less assumed UTC for ordering), but S12 runs on the same fields, so the
strict form is the effective one. `anchored_at` (S15) uses the same regex and
calendar, a laxer offset test, and no future-skew test.

**Identifiers (S12).** Field names `agent_id`, `event_id`, `id`, `owner`,
`logical_agent_id`, recursively, strings only. If the value is UUID-shaped
(8-4-4-4-12 hex, either case) it must be lower-case and non-nil; version and
variant nibbles are not checked. If it is not UUID-shaped it is accepted as
an opaque id unless it has surrounding whitespace or contains a control
character or DEL. Internal spaces are fine. `evidence_id` and anchor `id`
under `evidence/` are not in this net (S12 covers core documents; the anchor
id is only non-empty).

**Hashes.** 64 lower-case hex is regex-enforced for: `payload_hash`,
`policy_hash` and closure fields (optional `sha256:`), anchor
`leaf_hash`/`root`, chain back-links, policy digests (optional prefix,
surrounding whitespace stripped). It is enforced *by equality with a
recomputed lower-hex value* for `content_hash`, `evidence_root`,
`evidence_index_digest`, `checkpoint_head`, `key_id`. Merkle `root` and
proof siblings and the embedded-verifier hash accept upper-case. Prefix
discipline: `evidence_root`, `content_hash`, chain and merkle values are
bare; `evidence_index_digest`, `checkpoint_head`, `lifecycle_head` carry
`sha256:`; closure/policy/`policy_hash` accept either.

**Base64 (S14).** Standard alphabet only — the reference's URL-safe branch is
unreachable, because the trigger names (`*_b64`, `*_base64`, `base64`) never
include the `base64_url` it tests for (`verify.py:890–893`). Empty string
fails; any character outside `A–Za–z0–9+/=` fails; unpadded input fails
unless its length is already a multiple of 4; padded length must be a
multiple of 4; a core length ≡ 1 (mod 4) fails; the decoder must accept it;
and if it ends with `=`, re-encoding the decoded bytes must reproduce the
string exactly, which is the pad-bit test.
---

## 9. Where the code and draft-00 disagree

Plainly, and in the order an implementer hits them. "Spec" is
`draft-zhao-uibc-evidence-chain-00.md` at the pinned commit.

1. **Canonical form.** Spec §4: one line, no JCS. Code: RFC 8785 with a
   128-nesting ceiling and an exact-double gate on big integers (§3).
2. **Package contents.** Spec §3: "exactly" five things, unreferenced files
   are not evidence. Code: six more structural locations, `.lock`, an
   embedded verifier, OS junk, notes-not-failures for nested extras,
   uncommitted `evidence/` files tolerated in v1, and `allow_extra_files`
   disabling the scan (§1).
3. **Field names.** Spec §3's index fields (`recorded_at`, `action_type`) do
   not exist; `sequence_number` is listed as if always present and is
   optional and absent from the whole corpus; `schema`, `created_at`,
   `payload_hash`, `signature`, `evidence_id` and the manifest commitment
   fields are missing from the spec table (§2).
4. **Outcome set.** Spec §5: three values, only all-`PASS` passes. Code: a
   fourth row value `INFO` that composes as nothing, absent-material checks
   omitted rather than reported, and an `S0` check the spec never defines
   (§6). The adapter protocol's row vocabulary is likewise incomplete.
5. **S2 "enum fields valid".** Only `principal_type` and `key_custody` have
   vocabularies; `status` and `agent_type` accept anything (§8).
6. **S3 "sequence contiguous, actors authorised".** Contiguity is checked
   only when `sequence_number` is present, 0-based; the state machine has
   no transition table beyond REGISTER-first/once, RESUME-after-SUSPEND,
   terminal REVOKE/RETIRE and once-only ACTIVATE; an empty log passes; no
   event may be *before* creation is not a rule at all (§7).
7. **S6 "Ed25519 over canonical package state".** The state is
   identity+manifest, plus lifecycle when that verifies — never the evidence
   or index directly, and a legacy seal that leaves the lifecycle unsigned
   still passes. The spec's "an unsigned package must not be PASS" holds
   (INCONCLUSIVE), but a deleted seal and a truncated HMAC signature fire no
   failure in open mode (§5.5).
8. **S7/S8 strength.** Neither recipe is in the spec. In code, S7's corpus
   scope leaves three metadata fields unbound, and S8 commits count + last
   event only, so spec §10's "S8 catches truncation inside the package" is
   true for truncation and false for in-place edits to earlier events.
   `manifest.lifecycle_head` is decorative (§5.3–5.4).
9. **S13 tree.** The spec does not say the package tree is the
   transparency-log construction; it is (RFC 6962, leaves over file bytes,
   path order), and S13 additionally demands full proof coverage, which no
   text states (§5.6). The `merkle-aer1` root algorithm is RFC 6962 under an
   AER-1 name (§5.2).
10. **S15 vs §8 anchoring.** Spec §8 specifies OpenTimestamps and Nostr
    backends, pending vs anchored, proofs kept outside the package. S15
    implements none of it: it resolves anchors against the package's own
    tree, inside the package, and fails any external resolver. The backends
    exist elsewhere in the reference tree; the package verifier does not
    consult them. Nothing in a passing S15 means a third party saw anything
    (§5.7).
11. **S17 "`prev_digest` continuity, `seq` from 1, closing entry".** Only
    continuity exists, under the name `previous_receipt_hash`, over the
    envelope alone. No sequence, no closing entry, no tail protection
    (§5.8).
12. **S18 "where a policy reference is present".** It runs where a policies
    *document* is present; references without the document are unchecked
    (§5.8).
13. **S12 "real calendar dates, lowercase UUIDs".** Also: a 300-second
    future-skew refusal the spec never mentions (and which makes verdicts
    clock-dependent), evidence-id and count agreement filed under S12, and
    no hour/minute range check (§8).
14. **S11 "runs before any parse".** It runs first, but only over the four
    core files, and its duplicate-name finding was meant to stop the run and
    does not, owing to a wording mismatch in the code (§6).
15. **S19.** Spec §7.5 says this version defines no monotonic counter; the
    code implements `freshness_head.sequence` and `prev_head` with FAIL on
    regression and fork. Spec §7.6 records the baseline-on-FAIL defect at
    0.5.0; it is still there at the pinned commit, and S19 also runs before
    S5/S6 (§7). Appendix D's `E-FRESH-*` and other error codes are still not
    emitted; `detail` is free text.
16. **S16.** "Where a token is present" hides a one-level chain check with
    no validity/EKU/revocation, an unchecked imprint algorithm, and a
    verdict that depends on which libraries are installed (§5.10).
17. **Versioning.** `format_version`, `min_verifier_version`,
    `root_algorithm`, the v1.1/v1.2 digest scopes and the legacy seal are
    all real, load-bearing, and absent from draft-00. A spec-only
    implementer cannot pass the clean corpus cases without the v1.1 scope,
    through no fault of theirs.

## 10. What remains undetermined, and what this supplement does not fix

- **S16 byte-exactness: UNDETERMINED** beyond §5.10's outline. CMS and
  certificate-path choices are library-shaped, and the reference's own are
  weaker than a careful implementation's.
- **Crafted Ed25519 encodings:** the acceptance rules are stated (§5.5), but
  whether a given stock library matches them on small-order and
  non-canonical points is a property of that library, not settled here.
- **Canonical-form corners without vectors:** integers past 2^53 in a
  double-only parser, astral-plane key order in a library that sorts by code
  point, lone surrogates. The rules are stated; no test vectors pin them,
  and the corpus exercises none of them.
- **Host string order** for `path` sorting (S7 rows, S13/S15 leaves) is the
  reference language's code-point order. For ASCII paths every language
  agrees; for astral characters in paths, a UTF-16-ordered language will
  differ. UNDETERMINED as a format rule — we never chose, the host did.
- **Clock dependence:** S12's 300 s future bound and S3's created+24 h bound
  mean "the same package, the same verdict" holds only for packages not near
  those edges.
- **Detail strings, row order, warnings, trust labels** (`PASS(unanchored)`
  and friends) are not a contract and are not specified here.
- **The decision gate and transparency-log surfaces** (adapter surfaces 2
  and 3) are out of scope; §7 of the spec's gate outcomes are not made
  decidable by this file.
- Held-out cases still do not exist. This supplement plus a public corpus
  can be overfitted; your ambiguity rulings in the receipt are what make the
  result mean something.

## 11. Decidability, stated as a claim you can falsify

With this supplement, and no source: **S6** (both algorithms, both payload
coverages, open and keyed modes), **S7** (both scopes and the `INFO` row),
**S8** (head, scope selection, S9 pin), **S10**, **S13**, **S15** and **S17**
are fully decidable for every input the corpus contains and for the general
case as §5 and §7 bound it — the stated edges (crafted Ed25519 points,
astral path order, uncanonicalisable numbers) are named, not hidden. S1–S5,
S11, S12, S14 and S18 likewise. S19 is decidable, with one deliberate
divergence from the reference ordered in §7. **S16 is not** byte-exactly
decidable from this file, and no case scores it.

If you implement this and a case still cannot be decided, that is a defect in
this supplement, of exactly the kind it exists to remove. File it as one,
with the case and the sentence that failed you, and it will be fixed here
rather than explained away in a thread.
