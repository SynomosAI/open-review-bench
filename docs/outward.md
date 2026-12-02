# The outward surface, as a list

`outward/surfaces.json` is the declared set of everything this repository shows a stranger:
the pages they read, the URLs those pages point at, and the commands the front page tells them
to type. Neither the file nor this page is maintained by hand - `python outward_check.py`
derives both from the repository, and `--check` fails when they differ.

Today the declaration is **63 pages, 51 URLs, 53 commands**. Counts by domain:

| domain | URLs |
|---|---|
| github.com | 19 |
| github-com.translate.goog | 13 |
| datatracker.ietf.org | 3 |
| raw.githubusercontent.com | 2 |
| aicodereview.cc | 1 |
| awesomeagents.ai | 1 |
| codeload.github.com | 1 |
| doc.biscuitsec.org | 1 |
| github.blog | 1 |
| github.github.io | 1 |
| openfga.dev | 1 |
| partnerinai.com | 1 |
| research.google | 1 |
| w3c-cg.github.io | 1 |
| www.ietf.org | 1 |
| www.itu.int | 1 |
| www.rfc-editor.org | 1 |
| www.w3.org | 1 |

The `translate.goog` entries are the machine-translation entry points listed on each
`.zh-CN` page; they are links we publish, not claims we make.

## What this buys, and what it does not

It buys a way to be wrong out loud: `python outward_check.py --check` is a CI step, so
"we cover all of it" can be checked instead of asserted.

It does **not** buy coverage. A probe receipt records what was fetched and when; it expires,
and an expired receipt is not a live link. It also does not say the pages are worth reading.

This page is generated. Editing it by hand fails the check on the next run.
