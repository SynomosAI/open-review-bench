# The key that signs reports

`report-signing-2026.pub.pem` is the public half of an Ed25519 key. Its identifier is
`ed25519:658a2ae150e0cbd5`, the first sixteen hex digits of the sha256 of its DER encoding. Every
signature file carries that identifier, and a verifier refuses a signature whose identifier does not
match the key it was handed. That refusal is the point: a signature is only meaningful next to the
key you decided to trust.

## What is published and what is not

| item | where | why |
|---|---|---|
| public key | this directory, in the repository | a reader needs it and it is meant to be copied |
| private key | the operator's machine, outside the repository, mode 0600 | a repository that holds a signing key has published it |
| signature | beside each report, `<report>.sig` | travels with the bytes it covers |

The private key path is `~/.orb_report_key.pem`. It is not in the repository, not in the archive, and
not in CI. CI can verify a signature; it cannot produce one, and that is deliberate -- a build that
can sign is a build that can sign anything.

## Rotating a key

A key is named by the year it was made. A new key is published under a new name; the old public key
stays in this directory forever, because reports signed with it must remain checkable after rotation.
Removing an old public key would silently turn old reports into unverifiable ones, which is a way of
retracting them without saying so.

## Revoking a key

A revocation is an entry in `revocations.json` naming the key id, the date and the reason. The
verifier reads it when it is present and refuses a signature from a revoked key. Revoking does not
delete history: the signatures stay, the verifier says why they no longer count.

## What a signature here means

It means one holder signed these exact bytes. It does not mean the result is true, the evidence is
complete, or any person approved the report. Those are separate objects, and the pages that carry
them are separate pages.