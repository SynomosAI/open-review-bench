# Environment matrix

Verdicts record the environment they ran in: runner, platform, commit, and versions. A result without its environment is not a receipt.

| Axis | Values we run |
|---|---|
| Python | 3.10, 3.11, 3.12, 3.13, 3.14 |
| Platform | Linux x86_64 (primary); others named when run |
| Network | off in sandbox runs; on only when the claim needs it, stated |
| Dependencies | pinned per run; bare installs named as such |

Missing environments are named as not-run, never as pass.
