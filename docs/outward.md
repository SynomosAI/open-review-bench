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

It does **not** buy coverage. Only ten of the 39 URLs are machine-probed for
reachability (`cite_probe.py` in the review folder, 10/10 at 2026-12-01 22:24 +0800);
the other 29 are declared and unprobed. Reachability of a URL is also not an
endorsement: a page answering `200` says nothing about whether it agrees with us.

## Not claimed

- Not claimed: that this is the complete outward surface of the organisation —
  it is the surface of this repository only.
- Not claimed: that declared equals checked. Today 10 of 39.
- Not claimed: that a failing check means the surface is unsafe; it means the
  declaration and the repository disagree, which is a bookkeeping failure.
