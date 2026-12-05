# Environment matrix

Verdicts record the environment they ran in. A result without its environment is not a receipt. Missing environments are named as not-run, never as pass.

| Axis | Values |
|---|---|
| Runtime | Python 3.10-3.14; Node 20+; Rust stable; Go current |
| Platform | Linux x86_64 primary; Windows and macOS named when run |
| Encoding | UTF-8; non-ASCII checkout paths; BOM present/absent |
| Network | off in sandbox; on only when the claim needs it, stated |
| Dependencies | pinned per run; bare install named as such |
| Time | timezone named; clock skew cases where relevant |
| Filesystem | case-sensitive/insensitive; path separators; symlinks |
| Adversarial | tampered copies; widening hops; truncation; reordering |

This matrix grows: every run that hits a new axis adds a row here with its receipt.
