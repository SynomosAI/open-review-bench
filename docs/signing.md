# Signing: what a signature here can and cannot mean

The chain records what happened. It does not record who agreed. Those are different objects, and this page keeps them apart.

## Three facts about the current signature layer

| Item | State |
|---|---|
| Scheme | Ed25519, via `cryptography` — a standard primitive, not an invention of ours |
| What is signed | the dossier digest, which covers the file sha256 of every record in it |
| Where the private key lives | in the holder's hands; a demo key is used for the public walk-through and its fingerprint is printed |

## Rules the code enforces

1. A seat may not sign. `human_sign.py` refuses `--role ai-seat` unless a human declares presence in the same invocation.
2. Editing one byte after signing invalidates the signature — the digest is inside the signed body, not beside it.
3. The demo key is labelled `DEMO-TEST-KEY (non-holder)` in every artefact that carries it, and the documents say in plain words that it constitutes no approval.
4. A signature proves *who signed this exact digest*. It does not prove the content is true, complete, or independently checked.

## What is honestly missing

- The holder's real key has not been generated, so **no real approval exists yet**.
- Independent witnesses: **zero**. A machine cannot supply one, and we do not count a model reading a file as a witness.
- Timestamping: three `.ots` stamps exist, all **pending** — see [external-anchor.md](external-anchor.md).

Reproduce: `python human_sign.py selftest` (4 checks, including the refusal path).
