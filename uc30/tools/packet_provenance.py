# -*- coding: utf-8 -*-
"""Who built this packet, on which machine, with which command -- in the shape SLSA asks.

The competitors table has a row (slsa) that says: "provenance for our own build: we
cannot say which machine or command produced these files". This tool answers that
question for one artifact, the outward packet, and stops exactly where we stop: the
statement is unsigned, so it records a machine and a command, not a person.

    python uc30/tools/packet_provenance.py <packet.zip>        # write <packet>.provenance.json
    python uc30/tools/packet_provenance.py --check <json> [zip]# verify it against the zip
    python uc30/tools/packet_provenance.py --selftest          # the checks catch edits

The predicate follows SLSA v1 field names. It is not a SLSA attestation: nobody signed
it, so it cannot be used to claim a level, and `--check` prints that in one line.
"""
import hashlib, json, os, platform, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
UC30 = os.path.dirname(HERE)
ROOT = os.path.dirname(UC30)
PACKET_TOOL = os.path.join(HERE, "outward_packet.py")
STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
PREDICATE_TYPE = "https://slsa.dev/provenance/v1"
BUILD_TYPE = "https://github.com/SynomosAI/open-review-bench/packet/v1"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args):
    try:
        out = subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def commit_id():
    """(commit, where it came from).

    A zip downloaded from codeload has no .git, so `git rev-parse HEAD` answers
    nothing -- and a reader who follows the invitation with a zip, rather than a
    clone, is exactly the reader this is for. The fallback is the commit frozen in
    publish/inventory.json, which ships inside the tree. That is a self-description
    carried by the copy, not a fact read out of the copy's own history, so the
    statement records which of the two it used instead of presenting them as equal.
    """
    c = git("rev-parse", "HEAD")
    if len(c) >= 7:
        return c, "git"
    try:
        inv = json.load(open(os.path.join(ROOT, "publish", "inventory.json"), encoding="utf-8"))
        c = str(inv.get("commit") or "")
        if len(c) >= 7:
            return c, "publish/inventory.json"
    except Exception:
        pass
    return "", "none"


def build(zip_path):
    if not os.path.isfile(zip_path):
        raise SystemExit("no such packet: %s" % zip_path)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    subject = {"name": os.path.basename(zip_path), "digest": {"sha256": sha256_file(zip_path)}}
    commit, commit_source = commit_id()
    statement = {
        "_type": STATEMENT_TYPE,
        "subject": [subject],
        "predicateType": PREDICATE_TYPE,
        "predicate": {
            "buildDefinition": {
                "buildType": BUILD_TYPE,
                "externalParameters": {
                    "command": "python uc30/tools/outward_packet.py",
                    "commit": commit,
                    "commit_source": commit_source,
                    "repository": "https://github.com/SynomosAI/open-review-bench",
                },
                "internalParameters": {
                    "python": platform.python_version(),
                    "platform": "%s-%s" % (platform.system().lower(), platform.machine().lower()),
                    "packet_tool_sha256": sha256_file(PACKET_TOOL),
                },
                "resolvedDependencies": [
                    {"uri": "git+https://github.com/SynomosAI/open-review-bench@%s"
                            % (commit or "unknown"),
                     "digest": {"gitCommit": commit or "unknown"}}
                ],
            },
            "runDetails": {
                "builder": {"id": "host=%s" % platform.node()},
                "metadata": {
                    "invocationId": "",
                    "startedOn": started,
                    "finishedOn": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                },
            },
        },
        "signatures": [],
        "note": ("unsigned, single operator: this names the machine and the command, "
                 "not a person and not a level"),
    }
    core = json.dumps({"subject": statement["subject"], "predicate": statement["predicate"]},
                      sort_keys=True).encode()
    statement["predicate"]["runDetails"]["metadata"]["invocationId"] = hashlib.sha256(core).hexdigest()
    return statement


def problems(statement, zip_path=None):
    out = []
    if statement.get("_type") != STATEMENT_TYPE:
        out.append("_type is not %s" % STATEMENT_TYPE)
    if statement.get("predicateType") != PREDICATE_TYPE:
        out.append("predicateType is not %s" % PREDICATE_TYPE)
    subjects = statement.get("subject") or []
    if len(subjects) != 1:
        out.append("expected exactly one subject, found %d" % len(subjects))
    else:
        s = subjects[0]
        if not str(s.get("name") or "").strip():
            out.append("the subject has no name")
        dig = (s.get("digest") or {}).get("sha256") or ""
        if len(dig) != 64:
            out.append("the subject digest is not a sha256")
        if zip_path:
            if not os.path.isfile(zip_path):
                out.append("no such packet: %s" % zip_path)
            elif sha256_file(zip_path) != dig:
                out.append("the packet's bytes do not match the recorded digest")
    p = statement.get("predicate") or {}
    bd = p.get("buildDefinition") or {}
    if bd.get("buildType") != BUILD_TYPE:
        out.append("buildType is not %s" % BUILD_TYPE)
    ext = bd.get("externalParameters") or {}
    if not str(ext.get("command") or "").strip():
        out.append("no command is recorded, so the build cannot be repeated")
    if len(str(ext.get("commit") or "")) < 7:
        out.append("no commit is recorded")
    src = ext.get("commit_source")
    if src not in ("git", "publish/inventory.json"):
        out.append("commit_source is %r: the statement does not say whether the commit came "
                   "from the checkout or from the file shipped inside it" % (src,))
    inn = bd.get("internalParameters") or {}
    if not str(inn.get("python") or "").strip() or not str(inn.get("platform") or "").strip():
        out.append("python or platform is missing, so the machine is not named")
    tool = str(inn.get("packet_tool_sha256") or "")
    if len(tool) != 64:
        out.append("the packet tool's digest is missing")
    elif os.path.isfile(PACKET_TOOL) and sha256_file(PACKET_TOOL) != tool:
        out.append("the packet tool on disk no longer matches the recorded digest")
    rd = p.get("runDetails") or {}
    if not str((rd.get("builder") or {}).get("id") or "").strip():
        out.append("no builder is named")
    md = rd.get("metadata") or {}
    for k in ("invocationId", "startedOn", "finishedOn"):
        if not str(md.get(k) or "").strip():
            out.append("run metadata is missing %s" % k)
    if statement.get("signatures"):
        out.append("this tool never signs, so a statement carrying signatures did not come from it")
    return out


def check(path, zip_path=None):
    statement = json.load(open(path, encoding="utf-8"))
    bad = problems(statement, zip_path)
    if bad:
        for b in bad:
            print("FAIL " + b)
        return 2
    print("provenance covers %s sha256:%s" % (
        statement["subject"][0]["name"], statement["subject"][0]["digest"]["sha256"][:12]))
    print("unsigned, single operator: a machine and a command, not a person and not a level")
    return 0


def selftest():
    import tempfile, shutil
    tmp = tempfile.mkdtemp()
    checks = {}
    try:
        fake = os.path.join(tmp, "packet.zip")
        with open(fake, "wb") as f:
            f.write(b"not really a packet")
        st = build(fake)
        checks["a_fresh_statement_for_a_file_passes"] = not problems(st, fake)
        edited = json.loads(json.dumps(st))
        edited["subject"][0]["digest"]["sha256"] = "0" * 64
        checks["an_edited_digest_is_caught"] = any("do not match" in b for b in problems(edited, fake))
        nohost = json.loads(json.dumps(st))
        nohost["predicate"]["runDetails"]["builder"]["id"] = ""
        checks["a_missing_builder_is_caught"] = any("no builder" in b for b in problems(nohost))
        nocmd = json.loads(json.dumps(st))
        nocmd["predicate"]["buildDefinition"]["externalParameters"]["command"] = ""
        checks["a_missing_command_is_caught"] = any("no command" in b for b in problems(nocmd))
        signed = json.loads(json.dumps(st))
        signed["signatures"] = [{"keyid": "someone"}]
        checks["a_signature_from_this_tool_is_caught"] = any("never signs" in b for b in problems(signed))
        wrongtool = json.loads(json.dumps(st))
        wrongtool["predicate"]["buildDefinition"]["internalParameters"]["packet_tool_sha256"] = "1" * 64
        checks["a_stale_tool_digest_is_caught"] = any("packet tool" in b for b in problems(wrongtool))
        nosrc = json.loads(json.dumps(st))
        nosrc["predicate"]["buildDefinition"]["externalParameters"]["commit_source"] = "somewhere"
        checks["an_unlisted_commit_source_is_caught"] = any("commit_source" in b for b in problems(nosrc))
        stated = json.loads(json.dumps(st))
        stated["predicate"]["buildDefinition"]["externalParameters"]["commit_source"] = "publish/inventory.json"
        checks["a_commit_from_the_shipped_file_passes"] = not problems(stated, fake)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps({"ok": all(checks.values()), "checks": checks}, sort_keys=True))
    return 0 if all(checks.values()) else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--check" in argv:
        i = argv.index("--check")
        path = argv[i + 1]
        rest = argv[i + 2:]
        return check(path, rest[0] if rest else None)
    if not argv:
        print(__doc__)
        return 2
    zip_path = argv[0]
    statement = build(zip_path)
    out = os.path.join(os.path.dirname(os.path.abspath(zip_path)),
                       os.path.basename(zip_path) + ".provenance.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(statement, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    print("wrote %s" % out)
    return check(out, zip_path)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
