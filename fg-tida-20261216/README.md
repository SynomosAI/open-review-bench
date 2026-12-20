# FG-TIDA thread scenario checks, 2026-12-16

Public, pinned copy of the scenario checkers behind ten comments posted on
2026-12-16 in FG-TIDA working-group threads, so any reader can rerun the
exact rows those comments cite. Until now these checkers existed only
locally; the comments therefore reported only the already-pinned bench
checker. This directory closes that gap.

## What this is, and what it is not

- These are **same-operator synthetic encodings**: each thread's stated
  cases, plus stacked combinations of them, encoded as rows and judged by
  a six-value receiver profile (core ALLOW / REFUSE / NOT EVALUABLE /
  STALE, plus ALLOW_CONDITIONAL and ESCALATE when evidence is complete;
  priority REFUSE > NOT EVALUABLE > STALE > ESCALATE >
  ALLOW_CONDITIONAL > ALLOW; a timeout never becomes permission).
- They are **not** a run of the thread authors' own code or fixtures.
  Where a thread had no runnable artifact, nothing here should be read as
  "we tested their implementation". Corrections to the encoding are
  welcome in the original threads.
- Adoption is zero. Nothing here is a conformance claim.

## Rerun

```bash
python3 wg2_entry_check.py
python3 wg0_hardest_check.py
python3 themes_stacked_check.py
```

Recorded run: 2026-12-16 (uc90/uc87/uc75 rows), Linux x86_64, Python 3.12.3, same-operator,
each checker run twice with byte-identical output; outputs saved as
`wg2-run.txt`, `wg0-run.txt`, `themes-run.txt` and re-verified against a
fresh double run before publication. File hashes are in `SHA256SUMS`.

Results: WG2 49/49 (always-allow control 6/49, boolean-collapse control
23/49, six named defective variants each fail their row); WG0 53/53
(always-allow 5/53, signature-only 5/53, boolean-collapse 24/53,
permissive-missing 37/53); themes 21/21 (always-allow 3/21).

2026-12-20: 13 `uc65` rows added from Venkat Chintha's email (built from the public
use case 65 text, Requirements 1-6 and the mandates table; four parts named in our
reply plus the negative control). Run 2026-12-20, Python 3.13, Windows; rc=0, 53/53.
The previous 40/40 counts were for the 2026-12-16 set of 40 rows.

## Per-thread map

| Thread | Rows | Comment |
|---|---|---|
| fg-tida-wg2/wg2-ibea-charter#22 | wg2 `issue22` 11/11 | https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/22#issuecomment-7752304436 |
| fg-tida-wg2/wg2-ibea-charter#17 | wg2 `issue17` 8/8 | https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/17#issuecomment-7752385695 |
| fg-tida-wg2/wg2-ibea-charter#18 | wg2 `issue18` 7/7 | https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/18#issuecomment-7752934818 |
| fg-tida-wg2/wg2-ibea-charter#21 | wg2 `issue21` 8/8 | https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/21#issuecomment-7753010586 |
| fg-tida-wg2/wg2-ibea-charter#20 | wg2 `issue20` 8/8 | https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/20#issuecomment-7753085955 |
| fg-tida-wg2/wg2-ibea-charter#19 | wg2 `issue19` 7/7 | https://github.com/fg-tida-wg2/wg2-ibea-charter/issues/19#issuecomment-7753160755 |
| FG-TIDA/themes#23 | themes `23_*` 11 rows | https://github.com/FG-TIDA/themes/issues/23#issuecomment-7752467872 |
| fg-tida-wg0/use-cases#90 | wg0 `uc90` 14/14 | https://github.com/fg-tida-wg0/use-cases/issues/90#issuecomment-7752549611 |
| fg-tida-wg0/use-cases#87 | wg0 `uc87` 14/14 | https://github.com/fg-tida-wg0/use-cases/issues/87#issuecomment-7753235214 |
| fg-tida-wg0/use-cases#75 | wg0 `uc75` 12/12 | https://github.com/fg-tida-wg0/use-cases/issues/75#issuecomment-7753308765 |
| fg-tida-wg0/use-cases#65 | wg0 `uc65` 13/13 | rows from Venkat Chintha (email, 2026-12-20); comment to be posted |

Note: `themes_stacked_check.py` also contains `60_*` rows for
FG-TIDA/themes#60. No comment was posted there; those rows are included
only so the published file is the file that was run, unchanged.

## Contact

Corrections belong in the original threads, where the case authors can
see them. One link line will be appended to each comment above pointing
here; no follow-up comments will be posted for this.
