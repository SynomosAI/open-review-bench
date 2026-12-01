# The outward surface, as a list

`outward/surfaces.json` is the declared set of everything this repository shows a
stranger: the pages they read, the URLs those pages point at, and the commands the
front page tells them to type. It is not maintained by hand — `python outward_check.py`
derives it from the repository, and `--check` fails when the two differ, so a URL
added to a page and not declared turns CI red.

Today the declaration is **54 pages, 39 URLs, 48 commands**. Counts by domain:

| domain | URLs |
|---|---|
| github.com | 18 |
| github-com.translate.goog | 13 |
| raw.githubusercontent.com | 2 |
| aicodereview.cc, awesomeagents.ai, codeload.github.com, github.blog, github.github.io, partnerinai.com | 1 each |

The 10 `translate.goog` entries are the machine-translation entry points listed on
each `.zh-CN` page; they are links we publish, not claims we make.

## What this buys, and what it does not

It buys a way to be wrong out loud: `python outward_check.py --check` is now a CI
step, so "we cover all of it" can be checked instead of asserted.

It does **not** buy coverage. On 2026-12-01 every one of the 39 URLs was fetched
once, anonymously, at 8 at a time (`cite_probe.py --all`, 130 s): **21 answered 200 and
nothing more was checked** (a page answering 200 says nothing about whether it agrees with
us), **17 could not be reached from this network** (all 13 `translate.goog` entry points,
two `raw.githubusercontent.com` citations, and two `github.com` blob pages that returned
`503`), and **one lands on a login door**: `issues/new?template=review-request.yml`
redirects an anonymous visitor to `github.com/login`. That is not a broken link — filing
an issue needs an account — but the page now says so before the click.

The ten URLs that `cite_probe.py` verifies by content (10/10, 22:24 +0800) are a
**different set**: they are the external citations in `COMPETITORS.md` and
`interop/upstream-tests.json`. There is no overlap with these 39. An earlier version of
this page claimed "10 of 39", which counted the wrong set.

## Not claimed

- Not claimed: that this is the complete outward surface of the organisation —
  it is the surface of this repository only.
- Not claimed: that declared equals checked. Today 10 of 39.
- Not claimed: that a failing check means the surface is unsafe; it means the
  declaration and the repository disagree, which is a bookkeeping failure.

### The 13 machine-translation entry points are a convenience, not a door

All thirteen are `github-com.translate.goog` links placed on Chinese pages so a reader
can open the English version through a translator. On 2026-12-01 **all thirteen were
unreachable from this machine**, so we cannot say they work for anyone else. They are
listed, not recommended: if one does not open for you, read the Chinese page in this
repository directly — it is the thing the entry point points at, and it needs no third
party to load.

## When was each of these last reached?

`outward/last-probe.json` is a committed receipt: one anonymous GET per declared URL,
one `checked_at` per row. On 2026-12-01 23:40 +0800 it read **24 reached, 15 unreachable
from this machine, 1 login door** (the issue template). CI checks only that the receipt
is present, covers every declared URL, and is younger than 14 days — it does no network
itself, because a probe that fails inside CI is noise rather than proof. Regenerating it
takes about three minutes on this connection.
