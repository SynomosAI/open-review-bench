# Three fields a commit cannot say

A report names the commit its cases ran on (`commit_sha`, taken from the run) and the commit it is a census of (`census_commit`, taken from the inventory) — two fields since round 26, because one field for both of them meant the census stood in for the measured commit. A commit answers "which tree", and it leaves three questions a commit cannot answer, because two runs of the same commit can differ in all three:

    plan_hash                which stations ran, in which order
    rule_version             which rules judged them
    environment_fingerprint  which machine ran them

Each one is derived, not typed. Each one is recomputed by `binding/binding.py` from the report itself, so a reader does not have to trust the number the writer printed.

## plan_hash

The hash is over the station list, one line per station, `id<TAB>station<TAB>newline`, hashed with SHA-256, truncated to sixteen hex and prefixed `sha256:`.

```
sha256:a1b2c3d4e5f60718
```

Why not the count: dropping one station and adding another keeps `total` at 51 and changes what the run proved. Why not the commit: the plan is chosen at run time — `--ci` omits stations that need local-only inputs — so the same commit legitimately produces two different station lists.

A reader holding only `acceptance_report.json` can recompute it:

```python
import hashlib
payload = "".join("%s\t%s\n" % (s["id"], s["station"]) for s in report["stations"])
plan = "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
```

## rule_version and the rule digests

There is no hand-kept version number in this repository. Adding one would create a third thing to keep in sync: the requirements file, the governance change log and the station code are edited by different commits, and the number would be the one that falls behind.

So the version is content-addressed. The block carries a list of the files that decide pass or fail — `acceptance.py`, `requirements/requirements.json`, `governance/rule_changes.json` — each with its SHA-256, and `rule_version` is

```
rules-<first eight hex of sha256("path:sha256\n" for each row, sorted as listed)>
```

Two consequences, both intended:

- Editing a rule file changes the version, which is the audit trail a hand-written number is supposed to provide and usually does not.
- A report can be compared across commits: same `rule_version` means the judging code was byte-identical, even though the trees differ.

When the checker runs against a checkout or an archive that contains those files, it hashes them again and refuses the report if they moved: **the rules changed since this report ran**. A report judged by rules the reader cannot see is a report whose verdict cannot be re-derived.

## environment_fingerprint

Five fields — Python implementation, version, platform, machine, and the encoding of stdout — are hashed in that fixed order, truncated to eight hex, prefixed `env-`.

The stdout encoding is in there because a run that wrote its report under `cp1252` and one under `utf-8` can disagree about a station's detail text while agreeing about its verdict, and the difference is invisible in every other field.

Same fingerprint does not mean reproducible. It means the same strings. Two runs on two machines with equal fingerprints can still disagree, and the report says so where it lists what it does not prove.

## What the checker refuses

`binding/binding.py --check` now refuses, in addition to the earlier cases:

- a `plan_hash` that does not hash to the stations listed;
- an `environment` block missing one of the five keys, or a fingerprint that belongs to a machine the block does not describe;
- a `rule_version` that does not hash to the digests it carries;
- a rule file whose digest no longer matches, when the checkout still has the file;
- a rule path that is absolute or escapes the repository.

The self-test carries a broken report for each: a plan with one station swapped for another and the same total, a machine renamed under an unchanged fingerprint, a version that does not describe its digests, and a rule file rewritten after the run.

## The honest limit

These fields make three lies expensive: showing a plan you did not run, quoting rules you did not apply, and claiming a machine you did not use. They do not make the report true. Anyone who can write the report can recompute all four fields for whatever the report says — the fields are self-consistent by construction. What makes that hard is the signature over the report and the parity check between the published copy and the run, not these hashes.