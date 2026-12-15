# Six-value receiver profile check

Profile proposal, adoption zero, same-operator synthetic vectors. Core stays four evidence values (ALLOW / REFUSE / NOT EVALUABLE / STALE); six-value profile splits disposition: ALLOW_CONDITIONAL, ESCALATE.

Run: `python3 six_value_fullchain_check.py` (37 cases, always-allow 2/37) and `python3 six_value_redteam_check.py` (16/16, control 1/16). Also v1 18/18, v2 20/20.
Record: 2026-12-15, Linux x86_64, Python 3.12.3, same-operator, double run byte-identical.
