"""Can someone take this repository away from us and keep using it?

An exit claim is cheap to write and expensive to prove, so this tool only measures what a static
scan can actually settle, and marks everything else NOT VERIFIED. It answers four questions and
refuses to answer three:

  measured   data portability  - every command CI runs resolves to a file in this repository
             dependency surface - which third-party imports sit on that path, and is each declared
             credential-free    - nothing in the tree looks like a token, and no check needs one
             re-licensable      - a LICENSE exists, so a fork has terms to fork under
  refused    exit success rate - needs a party other than us to leave
             replacement time   - needs a second maintainer who does not exist
             permission revocation - nothing here issues permissions to revoke

    python exit/exit_test.py            # the four answers, and the three refusals
    python exit/exit_test.py --check    # fails if the surface grew or a secret appeared
    python exit/exit_test.py --json
    python exit/exit_test.py --selftest

Exit codes: 0 ok, 2 the surface grew or a credential-looking string is in the tree, 3 unreadable.
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORKFLOW = os.path.join(ROOT, ".github", "workflows", "selftest.yml")
REQ = os.path.join(ROOT, "requirements.txt")
SKIP_DIRS = ("_local", "_remote", ".git", ".skills", "node_modules", "__pycache__")
# What a stranger needs installed beyond the standard library, and nothing else.
# Round 60 added one: asn1crypto, to read an RFC 3161 token. The set is written down here so that growth in
# the dependency surface is a decision with a date on it rather than something a reader finds out later.
# Round 2026-12-21 added attenu_guard (WIMSE draft -02 upstream vector replay in
# interop/wimse_upstream_check.py; zero runtime dependencies, Apache-2.0).
DECLARED_THIRD_PARTY = {"cryptography", "asn1crypto", "attenu_guard"}


def py_files():
    out = []
    for p in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if any(part in rel.split(os.sep) for part in SKIP_DIRS):
            continue
        out.append(rel)
    return sorted(out)


def ci_commands():
    try:
        text = open(WORKFLOW, encoding="utf-8").read()
    except OSError:
        return []
    return sorted(set(re.findall(r"python3 ([\w./]+\.py)", text)))


def imports_of(rel):
    top = set()
    try:
        src = open(os.path.join(ROOT, rel), encoding="utf-8", errors="ignore").read()
    except OSError:
        return top
    std = set(getattr(sys, "stdlib_module_names", []))
    local = {os.path.splitext(os.path.basename(p))[0] for p in py_files()}
    # Only whole lines that are structurally import statements count. A docstring sentence that
    # begins with the word "from" is not an import, and reading it as one is how a scanner invents
    # a dependency (that mistake happened here first, on the words `from ITU-T ...` and `from the`).
    for line in src.split("\n"):
        s = line.strip()
        m = re.match(r"from\s+([A-Za-z_][\w.]*)\s+import\s+", s) or \
            re.match(r"import\s+([A-Za-z_][\w.]*)(?:\s+as\s+\w+)?(?:\s*,\s*|\s*$)", s)
        if not m:
            continue
        name = m.group(1).split(".")[0]
        if name not in std and name not in local:
            top.add(name)
    return top


def third_party_on_ci_path():
    return {p: sorted(imports_of(p)) for p in ci_commands() if imports_of(p)}


def declared():
    names = set()
    try:
        for line in open(REQ, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                # a distribution name may use '-' or '_' interchangeably (PEP 503):
                # `attenu-guard==0.23.0` is imported as `attenu_guard`.
                names.add(re.split(r"[<>=!~ \[]", line)[0].strip().replace("-", "_").lower())
    except OSError:
        pass
    return names


def secret_like():
    hits = []
    pat = re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,})")
    for p in glob.glob(os.path.join(ROOT, "**", "*"), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if any(part in rel.split(os.sep) for part in SKIP_DIRS) or os.path.isdir(p):
            continue
        if os.path.splitext(p)[1] in (".pdf", ".png", ".jpg", ".zip"):
            continue
        try:
            if pat.search(open(p, encoding="utf-8", errors="ignore").read()):
                hits.append(rel)
        except OSError:
            pass
    return hits


def report():
    cmds = ci_commands()
    missing = [c for c in cmds if not os.path.exists(os.path.join(ROOT, c))]
    tp = third_party_on_ci_path()
    undeclared = sorted({m for mods in tp.values() for m in mods} - declared())
    licence = [f for f in os.listdir(ROOT) if f.upper().startswith("LICENSE")]
    fetch = [c for c in cmds if "--fetch" in open(WORKFLOW, encoding="utf-8").read().split(c)[1][:120]]
    return {
        "checked_on": "2026-12-02",
        "measured": {
            "data_portability": {
                "commands_in_ci": len(cmds),
                "resolving_to_a_file_in_this_repo": len(cmds) - len(missing),
                "missing": missing,
            },
            "dependency_surface": {
                "third_party_files": tp,
                "declared": sorted(declared()),
                "undeclared": undeclared,
            },
            "credential_free": {"secret_like_files": secret_like(), "token_required_by_check": False},
            "re_licensable": {"licence_files": licence},
        },
        "not_verified": {
            "exit_success_rate": "no party other than the maintainer has ever left; nothing to average",
            "replacement_time": "no second maintainer exists; the time to replace one person is undefined",
            "permission_revocation": "this bench issues no permissions, so there is nothing to revoke",
        },
        "known_limits": [
            "a fork can verify a signature but cannot produce one: the signing key is a single point "
            "(risk/single-points.json s7) and the library that signs is the one third-party import",
            "the two commands that touch the network are marked --fetch and are not in CI",
            "green here means the tree is portable, not that anyone has tested leaving",
        ],
    }


def problems(rep):
    out = []
    if rep["measured"]["data_portability"]["missing"]:
        out.append("a command in CI does not resolve to a file: %s"
                   % rep["measured"]["data_portability"]["missing"])
    if rep["measured"]["dependency_surface"]["undeclared"]:
        out.append("third-party import on the CI path that requirements.txt does not declare: %s"
                   % rep["measured"]["dependency_surface"]["undeclared"])
    if rep["measured"]["credential_free"]["secret_like_files"]:
        out.append("credential-looking string in %s"
                   % rep["measured"]["credential_free"]["secret_like_files"])
    if not rep["measured"]["re_licensable"]["licence_files"]:
        out.append("no LICENSE, so a fork has no terms to fork under")
    try:
        wp = open(WORKFLOW, encoding="utf-8").read()
    except OSError:
        wp = ""
    if "git checkout --detach FETCH_HEAD" not in wp or '"$GITHUB_SHA"' not in wp:
        out.append("CI never detaches onto the commit it names, so a run labelled with a commit may have "
                   "tested another tree")
    return out


def render(rep):
    m = rep["measured"]
    lines = ["| question | measured | answer |", "|---|---|---|"]
    dp = m["data_portability"]
    lines.append("| data portability | %d of %d CI commands resolve to a file here | %s |"
                 % (dp["resolving_to_a_file_in_this_repo"], dp["commands_in_ci"],
                    "yes" if not dp["missing"] else "no"))
    ds = m["dependency_surface"]
    lines.append("| dependency surface | %d third-party import(s) on the CI path, %d declared | %s |"
                 % (len({x for v in ds["third_party_files"].values() for x in v}),
                    len(ds["declared"]), "yes" if not ds["undeclared"] else "no"))
    lines.append("| credential free | %d secret-looking files | %s |"
                 % (len(m["credential_free"]["secret_like_files"]),
                    "yes" if not m["credential_free"]["secret_like_files"] else "no"))
    lines.append("| re-licensable | %s | %s |"
                 % (", ".join(m["re_licensable"]["licence_files"]) or "nothing",
                    "yes" if m["re_licensable"]["licence_files"] else "no"))
    lines += ["", "Not verified, and why:", ""]
    for k, v in rep["not_verified"].items():
        lines.append("- `%s` - %s" % (k, v))
    lines += ["", "Known limits:", ""]
    for l in rep["known_limits"]:
        lines.append("- " + l)
    return "\n".join(lines)


def selftest():
    rep = report()
    checks = {}
    checks["ci_commands_all_exist"] = not rep["measured"]["data_portability"]["missing"]
    checks["only_declared_dependencies"] = not rep["measured"]["dependency_surface"]["undeclared"]
    checks["cryptography_is_the_known_one"] = set(
        rep["measured"]["dependency_surface"]["declared"]) == DECLARED_THIRD_PARTY
    checks["nothing_secret_in_the_tree"] = not rep["measured"]["credential_free"]["secret_like_files"]
    checks["a_licence_exists"] = bool(rep["measured"]["re_licensable"]["licence_files"])
    checks["three_things_are_refused"] = len(rep["not_verified"]) == 3
    checks["no_fetch_step_in_ci"] = not any("--fetch" in line for line in
                                            open(WORKFLOW, encoding="utf-8").read().split("\n")
                                            if line.strip().startswith("run:"))
    ghost = json.loads(json.dumps(rep))
    ghost["measured"]["data_portability"]["missing"] = ["no/such.py"]
    checks["a_missing_command_fails"] = bool(problems(ghost))
    leaked = json.loads(json.dumps(rep))
    leaked["measured"]["credential_free"]["secret_like_files"] = ["x.md"]
    checks["a_leaked_secret_fails"] = bool(problems(leaked))
    checks["ci_detaches_onto_the_commit_it_names"] = not any(
        "never detaches" in b for b in problems(rep))
    good = all(checks.values())
    print(json.dumps({"ok": good, "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    rep = report()
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0
    bad = problems(rep)
    if a.check:
        for b in bad:
            print("FAIL " + b)
        if bad:
            return 2
        print("%d of %d CI commands portable, %d third-party import(s) declared, nothing secret, "
              "LICENSE present; exit success rate and replacement time remain unverifiable"
              % (rep["measured"]["data_portability"]["resolving_to_a_file_in_this_repo"],
                 rep["measured"]["data_portability"]["commands_in_ci"],
                 len({x for v in rep["measured"]["dependency_surface"]["third_party_files"].values()
                      for x in v})))
        return 0
    print(render(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
