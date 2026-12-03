# -*- coding: utf-8 -*-
"""Build one zip a stranger can check without trusting this repository.

The honest limit of the suite so far is that nobody outside has re-derived a
single expectation. This does not fix that -- only a person can -- but it
removes every excuse: one file carries the judge, the fixtures, the tools and a
manifest whose Merkle root is printed, so a stranger can recompute the root and
run the checks on their own machine, then send back one line that either matches
or does not.

    python tools/outward_packet.py                 # build, print the root
    python tools/verify_packet.py dist/<name>.zip  # recompute and run everything

The manifest root is NOT a signature. It proves the packet arrived intact; it
does not say who built it. A stranger's reply is what turns L1 into L2, and the
reply is worth exactly as much as the stranger is independent.
"""
import hashlib, json, os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(os.path.dirname(ROOT), 'dist')

INCLUDE = ['check_uc30.py', 'run.py', 'requirements.txt', 'SCOPE.md',
           'uc30-record.schema.json', 'uc30_report.json',
           'uc30_receipt.json', 'README.md', 'STATUS.md', 'ci_step.yml',
           'fixtures', 'tools', 'docs']


def sha(b):
    return hashlib.sha256(b).hexdigest()


def file_leaf(path, digest):
    return sha(b'\x00' + (path + ':' + digest).encode('utf-8'))


def node(a, b):
    return sha(b'\x01' + bytes.fromhex(a) + bytes.fromhex(b))


def merkle(hs):
    if len(hs) == 1:
        return hs[0]
    if not hs:
        return sha(b'')
    k = 1
    while k * 2 < len(hs):
        k *= 2
    return node(merkle(hs[:k]), merkle(hs[k:]))


def collect():
    out = []
    for item in INCLUDE:
        p = os.path.join(ROOT, item)
        if os.path.isfile(p):
            out.append(item)
        elif os.path.isdir(p):
            for r, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ('__pycache__',) and not d.startswith('_mutant')]
                for f in files:
                    if f.endswith('.pyc') or f.startswith('_mutant'):
                        continue
                    rel = os.path.relpath(os.path.join(r, f), ROOT).replace('\\', '/')
                    out.append(rel)
    return sorted(out)


def build():
    files = collect()
    manifest = {}
    for rel in files:
        with open(os.path.join(ROOT, rel), 'rb') as f:
            manifest['uc30/' + rel] = sha(f.read())
    leaves = [file_leaf(k, manifest[k]) for k in sorted(manifest)]
    root = merkle(leaves)
    os.makedirs(DIST, exist_ok=True)
    name = 'uc30-packet-%s.zip' % root[:16]
    path = os.path.join(DIST, name)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for rel in files:
            z.write(os.path.join(ROOT, rel), 'uc30/' + rel)
        z.writestr('MANIFEST.json', json.dumps(
            {'files': manifest, 'root': root, 'root_kind': 'merkle over sha256(0x00||path:digest)',
             'signed': False}, indent=1, sort_keys=True, ensure_ascii=False))
    print('packet %s\nfiles %d\nmanifest root sha256:%s' % (path, len(files), root))
    print('this root proves the packet was not altered in transit; it does not say who built it')
    print('it covers the bytes in this zip: a git checkout on another platform may differ in '
          'line endings and will produce a different root, which is why the zip is the unit')
    return 0


if __name__ == '__main__':
    sys.exit(build())
