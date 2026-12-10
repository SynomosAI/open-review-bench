# Check one answer without the repository

You have been given two files: an answer, and a public key. This directory holds everything you need
to decide whether that answer was really signed, in about one second, on a machine with nothing
installed but `python3`.

```
python3 offline_verifier/check-answer.py --answer answer.json \
        --key trust/keys/report-signing-2026.pub.pem --receipt
```

No `pip install`. No network. No clone, no git, no page. The signature is checked by an ed25519
verifier written inside `check-answer.py` out of RFC 8032, so you do not have to install a library
to check a claim — trusting a second party to check the first party's honesty is the problem, not
the solution.

## What it prints

Ten facts, one per line, `ok` or `REFUSED`, each with the reason:

1. the answer file is readable json;
2. it quotes the row it answered;
3. the quoted bytes hash to the digest the answer carries;
4. the quoted line has the shape of a refusing row — a commit cell and `not placed`;
5. the row quoted is about the commit the answer answers;
6. the message this program rebuilds covers seven fields;
7. the answer names the key you were given;
8. it names the seven fields it is signed over;
9. the signature holds over that message;
10. the key was not revoked on the day it signed, from `revocations.json` beside the key.

Exit code is `0` when nothing is refused, `1` when something is, so a script can use it.

`--receipt` adds one machine-readable line you can paste back to whoever sent you the answer:

```
orb-answer-check v1 facts=10 refused=0 verdict=PASS key=ed25519:... answer_sha256=... history=not-checked
```

`--json` prints the same facts as one object. `--selftest` checks this program against RFC 8032
test vector 1 and against twenty-three answers it builds and then breaks, one file at a time.

## What it cannot tell you

That the quoted row was ever on the page. That is a claim about committed history and needs the
repository; this program says `history=not-checked` in its receipt rather than letting a green line
imply otherwise. If you want that checked too, you want `offline_verifier/verify.py --answer`, which
also rebuilds the same message with the `cryptography` library, or the repository's own
`release/dispute.py --check`, which reads every committed version of the page.

Three implementations, three different dependencies, one rule. They are meant to be able to
disagree: a second opinion that borrows the first one's reasoning is not a second opinion.