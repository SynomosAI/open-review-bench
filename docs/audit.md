# The audit, and what it is worth

Stage one of the evolution plan asks for a read-only audit a stranger can repeat. The numbers already existed --
`acceptance.py --ci` writes `acceptance_report.json` -- but nobody had turned them into the six files the plan
names, so the answer to "can an outside developer run this and see what happened" was a folder of markdown.

`audit.py --write` reads the report that was actually written and produces:

```
audit/environment.json           interpreter, platform, commit, station count
audit/test-results.json          one row per station, verdict and detail
audit/test-results.md            the same table a person reads
audit/reproducibility-report.md  what to repeat, and what the commit field can and cannot prove
audit/dependency-report.md       each declared dependency and the version it resolved to
audit/security-findings.md       five checks that run, with what each one does not cover
```

`audit.py --check` refuses an audit that has drifted from the run: a missing file, a station present in one and
not the other, a verdict that disagrees, or a passing station with an empty detail.

## Two things it deliberately does not do

It does not re-run the battery. Running it again would give a second result that could differ from the first,
and then two documents would claim to describe the same run. It describes the report on disk; the report comes
from one execution.

It does not call itself evidence of independence. The files say `E2` in as many words: an automated run by the
maintainer, repeatable by anyone. `E3` needs somebody else to repeat it; `E4` needs somebody else to review it.
The count of outside records on this bench is still 0, and an audit folder does not move it.
