# The outward surface, as a list

`outward/surfaces.json` is the declared set of everything this repository shows a stranger:
the pages they read, the URLs those pages point at, and the commands the front page tells them
to type. Neither the file nor this page is maintained by hand - `python outward_check.py`
derives both from the repository, and `--check` fails when they differ.

Today the declaration is **182 pages, 93 URLs, 135 commands**. Counts by domain:

| domain | URLs |
|---|---|
| github.com | 35 |
| github-com.translate.goog | 13 |
| www.legislation.gov.uk | 5 |
| raw.githubusercontent.com | 4 |
| datatracker.ietf.org | 3 |
| docs.sigstore.dev | 3 |
| doc.biscuitsec.org | 2 |
| docs.rs | 2 |
| openfga.dev | 2 |
| www.ietf.org | 2 |
| www.rfc-editor.org | 2 |
| www.w3.org | 2 |
| artificialintelligenceact.eu | 1 |
| blog.sigstore.dev | 1 |
| c2pa.org | 1 |
| codeload.github.com | 1 |
| microsoft.github.io | 1 |
| par.nsf.gov | 1 |
| scorecard.dev | 1 |
| slsa.dev | 1 |
| softsensor.ai | 1 |
| spiffe.io | 1 |
| theupdateframework.github.io | 1 |
| theupdateframework.io | 1 |
| theupdateframework.org | 1 |
| uptane.org | 1 |
| w3c-cg.github.io | 1 |
| www.itu.int | 1 |
| www.ndss-symposium.org | 1 |
| zenodo.org | 1 |

The `translate.goog` entries are the machine-translation entry points listed on each
`.zh-CN` page; they are links we publish, not claims we make.

## What this buys, and what it does not

It buys a way to be wrong out loud: `python outward_check.py --check` is a CI step, so
"we cover all of it" can be checked instead of asserted.

It does **not** buy coverage. A probe receipt records what was fetched and when; it expires,
and an expired receipt is not a live link. It also does not say the pages are worth reading.

This page is generated. Editing it by hand fails the check on the next run.
