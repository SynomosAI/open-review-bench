# The five pinned texts: how a stranger gets the same bytes we check

`acceptance.py` has a station that fingerprints five public theory texts. Those texts live in
`_remote/`, which is in `.gitignore`, so a fresh clone did not have them and the station printed
`SKIP` for anyone who was not on this machine. That is a real defect: a station that only the
operator can run is a station that is not evidence.

`pins_fetch.py` closes it without committing the texts a second time. `remote-pins.json` records,
for each text, the public repository, the path inside it, and the sha256 of the bytes we check.

| text | path in `zhaoxinghua09-cell/lgd-theory` | sha256 (first 16) |
|---|---|---|
| `SPEC.md` | `SPEC.md` | `12be5470f34d89e6` |
| `A3.md` | `docs/theories/A3-Three-Laws-of-AI-Making-v1.0.md` | `4c7b3a41590e0f51` |
| `DOCTRINE-EN.md` | `docs/LGD-Lifecycle-Governance-Doctrine-EN-v1.0.md` | `4304448321fbd20e` |
| `DOCTRINE.md` | `docs/LGD-Lifecycle-Governance-Doctrine-v1.0.md` | `c838f183fdab690a` |
| `XCGS.md` | `docs/theories/XCGS-Governance-Safety-Framework-v1.0.md` | `2906cd05f68fd55b` |

```
python pins_fetch.py --check     # manifest shape only, no network (this is what CI runs)
python pins_fetch.py --fetch     # download into _remote/, refuse any byte that does not match
python pins_fetch.py --verify    # compare the files on disk with the recorded fingerprints
python pins_fetch.py --selftest  # 8 checks, 7 of them must be rejected
```

`--fetch` never overwrites a file whose bytes already match, and refuses a download whose hash
differs from the recorded one: a changed upstream is reported, not absorbed.

## Measured, in a copy nobody here built

On 2026-12-01, from `https://codeload.github.com/SynomosAI/open-review-bench/zip/refs/heads/main`,
unzipped into a temporary directory and run there:

```
before --fetch:  21 of 22 stations passed, 1 skipped (local-only inputs), 0 failed
python pins_fetch.py --fetch
                 5 downloaded, 0 already present, 0 refused
after  --fetch:  22 of 22 stations passed
```

So the last `SKIP` in the acceptance run is now a one-command step rather than a permanent hole.
The word "stranger" here means *a copy of the repository that we did not make on this machine*.
The operator was still us. That is a made-up outsider for the purposes of file layout, and this
page does not call it independent verification.

## What this does not prove

- that the upstream files still say what they said — the fingerprint catches a change, and a change
  is the point; a matching hash says the bytes are the ones we pinned, not that they are right;
- that a stranger will run it — no outside person has yet run anything here, and the count in
  `interop/filed.jsonl` is still zero;
- that network access is available where you are reading this — `--check` and `--verify` work
  offline, `--fetch` does not.
