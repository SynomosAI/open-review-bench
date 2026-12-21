# The outward surface, as a list

`outward/surfaces.json` is the declared set of everything this repository shows a stranger:
the pages they read, the URLs those pages point at, and the commands the front page tells them
to type. A command counts only inside a code block, where a reader can copy it; a command
quoted inside a sentence is prose about a command, and counting it moved this surface once
without anything a stranger could type changing. Neither the file nor this page is
maintained by hand - `python outward_check.py` derives both from the repository, and `--check`
fails when they differ.

A correction, named rather than absorbed: on 2026-12-08 this page declared **140 commands**
and it declares **135** today. The gap is not 5 commands that went away. It is 5 sentences
about commands that stopped being counted as commands, because a command now counts only
where a reader can copy it. Nothing a stranger could type changed that day, and every page
this repository published before that day is still there. What changed is the count, and a
count that falls between two visits with nothing said between them is exactly the silence
this page exists to break.

Today the declaration is **284 pages, 150 URLs, 135 commands**. Counts by domain:

| domain | URLs |
|---|---|
| github.com | 85 |
| github-com.translate.goog | 13 |
| raw.githubusercontent.com | 5 |
| www.legislation.gov.uk | 5 |
| datatracker.ietf.org | 3 |
| docs.sigstore.dev | 3 |
| www.w3.org | 3 |
| doc.biscuitsec.org | 2 |
| docs.rs | 2 |
| openfga.dev | 2 |
| w3c-cg.github.io | 2 |
| www.ietf.org | 2 |
| www.rfc-editor.org | 2 |
| artificialintelligenceact.eu | 1 |
| blog.sigstore.dev | 1 |
| c2pa.org | 1 |
| cacerts.digicert.com | 1 |
| codeload.github.com | 1 |
| lists.w3.org | 1 |
| microsoft.github.io | 1 |
| par.nsf.gov | 1 |
| scorecard.dev | 1 |
| slsa.dev | 1 |
| softsensor.ai | 1 |
| spiffe.io | 1 |
| theupdateframework.github.io | 1 |
| theupdateframework.io | 1 |
| theupdateframework.org | 1 |
| tida-datatracker.org | 1 |
| timestamp.digicert.com | 1 |
| uptane.org | 1 |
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

One more thing it does not buy, learned the hard way: a probe that never finishes. On
2026-12-07 a one-minute probe of the surface ran for over an hour and wrote nothing, because
`timeout=` bounds a socket and not a name lookup, so one resolver that never answered held the
whole run. The receipt left on disk was the previous day's, and the surface looked green while
being older than two citations that had just been added to it. Every URL now carries a
wall-clock budget of its own; a lookup that misses it is recorded as `unreachable_this_run`
with the reason, so the receipt is always complete about what was asked and honest about what
was not answered.

## The neighbours

`competitors/rows.json` holds **29 works** measured at the same scale as this bench: 11 peer, 11 upstream, 5 downstream, 2 adjacent.
Each row names what it specifies, where we read it, and when.

Every one of those rows carries `verified_by: us`. That is the whole of what it means:
we fetched the document and read it ourselves. It does not mean a second reader agreed,
and this page will not say it does - `competitors/check.py` refuses any other value,
because a stranger's reading is the one thing an author cannot supply.

So the honest number to put beside the neighbours is **0 of 29 read by anyone but us**.
A comparison where both sides were measured by the same person is a comparison of our
reading against our reading; it can be consistent, and it cannot be independent. Until
somebody outside does the reading, every claim that this bench does better than these works is
unsupported by construction, which is why none is made here.

This page is generated. Editing it by hand fails the check on the next run.
