# When a key has to stop counting

A signature answers one question: were these bytes signed by the holder of this key. It says nothing
about whether that key should still be trusted today. A key that was stolen last night produced
perfect signatures this morning.

This page is about the second question, and about the three answers that already exist.

## What others do

**The Update Framework** treats key revocation as key rotation inside the root role. If fewer than a
threshold of root keys are compromised, "the repository should revoke trust on the compromised keys.
This can be accomplished with a normal rotation of root keys" -- the new `root.json` lists the keys
that count, and the old ones simply are not in it. There is no revocation list to fetch, and no
question of a stale list: the current root is the answer. TUF also gives every metadata file an
expiry date, and a client must refuse an expired one. The cost is a client that ships with a trusted
root and can update it, plus a threshold of keys held by different people.

**Sigstore** removes the problem instead of solving it. Fulcio issues certificates that live ten
minutes, and "Fulcio was designed to avoid revocation by issuing short-lived certificates instead".
A transparency log then proves the signature was made while the certificate was valid, so a key
stolen afterwards has nothing left to sign. The cost is a public log, an identity provider, and a
verifier who can reach both -- and the model assumes the log is monitored by somebody.

**Web PKI** publishes revocation lists and runs an online status protocol. The cost is well known:
soft-fail clients ignore an unreachable list, and a list that is fetched is a list that can be
delayed.

All three assume infrastructure this project does not have. TUF assumes a threshold of keys and
holders. Sigstore assumes a log and an identity provider. Web PKI assumes always-online responders.

## What this project does

One file beside the public key, `trust/keys/revocations.json`, read by the offline verifier with no
network. Each entry names a key id, a date, a kind and a reason, and the newest entry for a key wins.

| kind | what it means | why it exists |
|---|---|---|
| `compromised` | nothing this key signed counts, whenever it was signed | a stolen key must not be able to protect its own past |
| `retired` | signatures dated on or before the revocation date still count; later ones do not | a key that simply grew old must not retract a year of reports |

The distinction is the whole design. One kind would either retract history or protect a leak: a
project that revokes softly lets a thief keep signing; a project that revokes hard turns every past
report into an unverifiable one, which is a way of withdrawing them without saying so.

Three refusals are built in, and the self-test checks each: a compromised key stops every report; a
retirement dated after the signature leaves it standing, and says so; a retirement dated before it
refuses the report. The station also marks the real key compromised in a temporary table and requires
the offline verifier -- the second implementation, which shares no code with the signer -- to refuse.

```
python reports/sign.py --revoke ed25519:658a2ae150e0cbd5 --kind retired \
    --why "replaced at the end of the year; the new key signs from January" \
    --superseded-by ed25519:<new id>

python offline_verifier/verify.py --report reports/ORB-REPORT-0001.json \
    --key trust/keys/report-signing-2026.pub.pem
```

The verifier looks for the table beside the key it was given. If it is not there, the fact fails and
says so: a reader who cannot see the table cannot tell whether the key still counts, and "probably
fine" is not a verdict. That is a deliberate choice to be inconvenient.

The signer also refuses to sign with a key that has any entry at all. A key that is retired and still
signing is a key whose retirement was not real.

## What this cannot do

- **The table is not signed.** It carries no signature of its own, because the key that would sign it
  is the key it may be revoking. Anyone who can edit the repository can delete an entry and revive a
  compromised key. The mitigations are weak and named as weak: the file is in the published
  inventory, so a change to it changes the inventory digest; git history keeps what was there; and
  the station refuses a table that is missing rather than one that is wrong. A second signer with a
  separate key is the real fix, and there is one signer today.
- **The date is ours.** `revoked_on` is the day we wrote the entry, not the day the key leaked, and
  not a trusted timestamp. A `retired` boundary therefore inherits whatever delay existed between the
  event and the entry.
- **Nothing here is an authority.** A revocation is a statement by this project about its own key. It
  does not bind anyone else, and it cannot make a third party stop trusting a copy of a report.

## Sources

- The Update Framework specification, root role and key compromise --
  https://theupdateframework.github.io/specification/latest/
- TUF FAQ, "What happens if the server and keys are compromised?" --
  https://theupdateframework.org/docs/faq/
- Sigstore security model, short-lived certificates and the transparency log --
  https://docs.sigstore.dev/about/security/
- Sigstore, trusted time and ten-minute certificates -- https://blog.sigstore.dev/trusted-time/
- "Sigstore: Software Signing for Everybody", CCS '22 -- TUF as root of trust, revocations without
  lists -- DOI 10.1145/3548606.3560596, public copy in the NSF archive:
  https://par.nsf.gov/biblio/10470793