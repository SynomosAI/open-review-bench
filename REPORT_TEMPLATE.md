# Report template — run data, findings, recommendations

A report on this bench is only a report if it carries all three: **what was run**, **what was found**, **what we suggest**. Any one missing and it is not a report, it is an opinion with numbers attached.

Copy this file to `reports/<claim>-<yyyymmdd>.md` and fill every field. Fields marked `required` are checked by `tools/auto_record.py --check`; a blank required field fails the build.

## 1. Identity (required)

| field | value |
|---|---|
| claim under test | one sentence, the claim as its author states it |
| claim source | URL to the exact place the claim is made |
| subject commit | full sha of the tree that was run |
| runner | who ran it: name or account, and whether they are the author |
| runner relation | `author` / `same-organisation` / `unrelated` — pick one, do not upgrade it later |
| date (UTC) | yyyy-mm-ddThh:mm:ssZ |
| attempt | `first run` / `re-run after <sha>` |

## 2. Run data (required)

```
command:        the exact command, copy-pasteable
exit code:      integer
duration:       seconds
environment:    os, arch, runtime version, and whether the network was reachable
inputs:         every input file with its sha256
outputs:        every produced file with its sha256
```

`tools/auto_record.py` fills this block from a run directory. Hand editing a hash is a defect, not a convenience.

## 3. Readings

One row per measured number. Every number here must be reproducible from §2 alone.

| reading | value | where it comes from | pinned by |
|---|---|---|---|
|  |  | file + line, or command | sha256 of that file |

A number without a source cell is a rumour.

## 4. Findings (required)

Numbered. Each finding carries all five fields.

```
F-01
severity:   blocker / major / minor / note
what:       what is wrong, in one sentence a stranger can act on
evidence:   file + line, or the command output line
reproduce:  one command
not:        what this finding does NOT say (scope guard)
```

## 5. Recommendations (required)

One per finding, each addressable: who could do it, what changes, and how the change would be checked. A recommendation that cannot be checked is a wish; label it `wish` if you keep it.

## 6. What this report does not prove

Mandatory. At minimum answer these three:

- what a passing run does **not** establish about the claim;
- which part of the claim was out of scope and why;
- whether anyone other than the runner has reproduced anything here.

## 7. Verdict

`PASS` / `FAIL` / `INCONCLUSIVE`, plus the sentence a reader should quote. A missing input is `INCONCLUSIVE` with the missing input named — never `PASS`.

## 8. Signature block

```
Name
Relationship to the work (author / same organisation / unrelated)
Scope checked, at least 30 characters
Ed25519 public key fingerprint, or "no key — this block is self-declared"
```

A report signed by its own author is a record, not a verification. Say which one it is.