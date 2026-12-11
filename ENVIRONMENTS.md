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

## Windows outsider run — 2026-12-11 (one machine, three environment facts)

A stranger on Windows hit three separate walls before the round could finish. Only the first is a
repository bug; the other two are how this machine exposes its tools, and both are worth naming because
they look like repository bugs from the traceback.

| # | Wall | Symptom | What to do |
|---|---|---|---|
| 1 | `subprocess(..., text=True)` decodes a child's UTF-8 output with the locale codec (cp936 here) | `UnicodeDecodeError: 'gbk' codec can't decode byte 0x82` in the `ip` step | fixed by PR #61 (`encoding="utf-8"`); without it the round cannot pass this step on a cp936 console |
| 2 | `git` is a `.CMD` shim on PATH (`…\.local\bin\git.cmd` → `mingit\cmd\git.exe`); `subprocess` cannot exec a `.CMD` without a shell | `FileNotFoundError: [WinError 2]` from `git ls-files` inside `ip/ip.py` | put the directory holding the real `git.exe` first on `PATH` |
| 3 | `node` absent from `PATH` | the same `WinError 2`, but from a Node step | put `node` on `PATH` (20+) |

With those three conditions satisfied, on branch `fc21d531` (PR #61), commit `984af528`:

- `converge.py --run` → **19 steps, 16 with a writer**, all `ok` (audit … manifest);
- `ip/ip.py --freeze-core` → no diff at that state;
- `publish/freeze.py --freeze` → **census v264, 778 files**;
- `acceptance --ci` → **61 of 71** stations.

### The number is not one number

| Environment | Acceptance |
|---|---|
| Linux x86_64, full clone | **65 / 71** |
| Windows, full clone, round applied (PR #61 branch) | **61 / 71** |
| Windows, tarball (no `.git`) | **60 / 71** |

Three environments, three numbers. A bare "65/71" is a claim about Linux; a bare "61/71" is a claim about
this Windows box. Neither is the bench's state — say which one you mean, next to the number.
