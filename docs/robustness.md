# Garbage in, verdict out

A judge that raises on a bad record has not refused it; it has stopped. The caller that catches nothing gets a
traceback where it expected one of four answers.

The first probe was five lines wide: 23 junk carriers -- `None`, `{}`, `{'batch': None}`, a string where the
leaves belong -- plus every field path in one real record replaced by each of six wrong values. **31 of 330
substitutions escaped as `TypeError` or `ValueError`.** A proof written as a string, a null where a list
belonged. `structure()` checks the parts it knows about; it cannot anticipate every type, and nothing upstream
of it did.

The fix is a wrapper in `check()`, not a twelfth ad-hoc type check. Its message starts with "the record could
not be read", so a wrapper that hides a real bug is visible as a wrapper rather than as a wrong verdict. The
promise it makes is narrow and total: whatever the field-level checks miss, the answer is still PASS, FAIL or
NOT EVALUABLE with a code the checker itself defines.

| what | count |
|---|---|
| junk carriers | 23 |
| field substitutions (all paths × 6 wrong values) | 330 |
| escapes before | 31 |
| escapes now | 0 |

The run is deterministic -- fixed seed, fixed replacement list, same counts on every run -- so a change in the
numbers is a change in the code, not in luck.

## What this does not prove

That the verdict was the right one. A proof that is a string and a proof that is a wrong hash can both land on
`STRUCTURE_INVALID`; only the first is a type error. This tool proves the boundary does not fall over and that
every answer wears one of four faces. Whether the right face was chosen is what the 82 fixtures argue, one
boundary at a time.
