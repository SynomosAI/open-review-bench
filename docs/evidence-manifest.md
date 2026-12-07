# The files a run stands on

A report names its commit, its plan, its rules and its machine. None of that says which bytes had to be present for the sentence to be true: the checker that decided, the requirement table it was measured against, the rule-change log, the report it read, the two engine files it merged, and every artefact the run then wrote.

Without a list, one output can be edited afterwards and the report keeps its old wording. Nothing in the repository notices, because every check compares the report against itself.

## One list, hashed as a list

`publish/manifest.py --render` writes `publish/evidence-manifest.json`: one row per file, with its role, its path relative to the repository root, its SHA-256 and its size.

    input    8   what the run read
    output  14   what the run wrote or says it wrote
    log      1   how the report came to say what it says

The manifest then hashes its own rows:

```
manifest_digest = "sha256:" + sha256("role<TAB>path<TAB>sha256<NL>" for each row, sorted)[:16]
```

Sorting is what makes the format safe to reorder and unsafe to edit: moving a row changes nothing, adding one, dropping one or changing one digest changes the line.

## Recomputing it

From a copy of the repository, one command:

```
python publish/manifest.py --check
```

or, by hand, for any single row:

```
sha256sum acceptance.py              # 32 bytes of hex, compare with the row
python -c "import json,hashlib;d=json.load(open('publish/evidence-manifest.json'));\
p=''.join('%s\t%s\t%s\n'%(f['role'],f['path'],f['sha256']) for f in sorted(d['files'],\
key=lambda x:(x['role'],x['path'])));print('sha256:'+hashlib.sha256(p.encode()).hexdigest()[:16])"
```

That last number must equal `manifest_digest`. If it does, the list is the list; if a row's digest matches its file, the tree is the tree the run described.

## What the checker refuses

Six shapes, each with a case in `--selftest` and two of them also handed over as broken files on disk by station 53:

- a row whose digest no longer matches the file — *it changed since the manifest was written*;
- a listed file that is absent — *the run's own record no longer describes this tree*;
- a declared file missing from the list — *a list that quietly loses a row still hashes itself*, so membership is checked against the declared set, not only the other way round;
- a path that is absolute or leaves the repository;
- a `manifest_digest` that does not hash its own rows;
- a `subject` block that disagrees with the report on disk about commit, plan, rules or machine — *the manifest belongs to another run*.

## The honest limit

A manifest is a list of what was claimed, never of what was needed. It cannot prove a run happened, it cannot tell an edit from an honest regeneration, and it says nothing about files the run did not read. What it does is make the cheap version of the lie expensive: to change one artefact and keep the report, the writer now has to produce a new list, a new digest and a new signature, in public, under the same commit the report names.