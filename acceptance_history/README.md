# Acceptance-run history

This directory is append-only. The files at the repository root
(`acceptance_report.json` / `acceptance_report.md`) are the archived run that the
signed report chain is bound to; the records below do not replace them.

## 2026-12-13 — run 49083047855

Copied byte-for-byte from the root pair before any 12-20 record was added.

- measured commit: `3aeca12d50780e8c33d7b76586f484e1ea352eb7`
- run: 49083047855 · workflow `selftest` · Linux · Python 3.14.4
- 73 of 73 stations passed · rule `rules-8fb64e54` · environment `env-d4de7712`
- `acceptance_report.json` sha256 `184df2485733d910ff9beb49a6347b777bd34affa8851bca2e927ed2e493ffdd`
- `acceptance_report.md` sha256 `98271fd701688daf77ff90853f9c316774f36ca10af1ad10d2d9fd335d9536f7`

This is the report whose bytes the signed `reports/ORB-REPORT-0001.json`
names. It is a 12-13 measurement, not a measurement of the 12-20 tree.

## 2026-12-20 — run 50610311132

New, separate pair for the post-merge `main` run.

- run: <https://github.com/SynomosAI/open-review-bench/actions/runs/50610311132>
- measured commit: `3512922699ec908596ec622c3c61654188cc9601`
- workflow `selftest`, event `push`, branch `main`, conclusion `success`
- Linux · CPython 3.14.4 · environment `env-d4de7712` · rule `rules-360849be`
- 73 of 73 stations passed; 0 failed; 0 not applicable; 0 unknown; 0 blocked
- JSON sha256 `2186c1bfc857d32a1ee82b9bfa35a67dbf935e7a264b311d49450338c3c7f41a`
  (matches `ORB-REPORT sha256=...` printed by the run)
- Markdown sha256 `6144b96377abd52eeb88d5c89369fe977b7d588669474e94da8727906cf7e326`
  (matches `ORB-REPORT-MD sha256=...` printed by the run)

The two files were extracted from the public run log with the repository's
`stations/carry.py` (`--run 50610311132`, `--from-log`, `--write`), which
recomputed both hashes and checked the commit, clean-tree flag, run id, rule
version and 73-station plan before writing them. They are not a new signature,
not a new publication and not an independent review: this is a same-operator
CI run.

The four station counts answer different questions. 74 station calls are
registered in `acceptance.py`; `--ci` runs 73 because `pinned theory texts` is
the one local-only station; the signed 12-13 report answers 73; the 12-20 CI
report also answers 73. Use 74 only for "registered in all modes".

To recheck a copy:

```
sha256sum -c acceptance_history/2026-12-20_50610311132/SHA256SUMS
python binding/binding.py --structure-only --report acceptance_history/2026-12-20_50610311132/acceptance_report.json
```

## 2026-12-20 — run 50650854898

The post-PR-#120 `main` run (main `4d49c0c86bf22a9de3d9ea509695eca1dfb64bdd`). Its acceptance output
was printed by the workflow but not carried into the tree until this record; the previous record
(50610311132) was measured before the DOI citation change and therefore names older rules. This
record **supersedes it as the latest measurement** and keeps it: both stay here, and the signed
12-13 root pair stays the report the signed chain names.

- run: <https://github.com/SynomosAI/open-review-bench/actions/runs/50650854898>
- measured commit: `4d49c0c86bf22a9de3d9ea509695eca1dfb64bdd`; workflow `selftest`, event `push`,
  branch `main`, conclusion `success`
- Linux · CPython 3.14.4 · environment `env-d4de7712` · rule `rules-319da358`
- 73 of 73 stations passed; 0 failed; 0 not applicable; 0 unknown; 0 blocked
- JSON sha256 `1085473ffd82f29cddba377d0bf8f9cf39c36556a83ada36ffba65659cda6801`
- Markdown sha256 `3bf189b87539cdf9b4ac247b5658f67c095d4d33dae71edca3c67be961bb2c7d`

The bytes were carried from the public run log with `stations/carry.py --run 50650854898
--from-log … --write`, which checks the run id, the commit, the clean-tree flag, the rule
version, and the 73-station plan before writing them. This is a same-operator CI run, not a new
signature and not an independent review.

```
sha256sum -c acceptance_history/2026-12-20_50650854898/SHA256SUMS
python binding/binding.py --structure-only --report acceptance_history/2026-12-20_50650854898/acceptance_report.json
```
