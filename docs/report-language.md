# A second language for the report body

Row 5 of `GLOBAL.md` said the pages are bilingual and the report body is English only. That is a
strange place to stop: everything explaining the bench could be read in Chinese, and the one document
that says what actually happened could not.

## What this does not do

It does not translate. Machine translation of a report that says *"a maintainer ran this; E3 needs an
outside party to repeat it"* is a machine's opinion about my sentence, and a hedge that gets softened in
translation still reads smoothly. So the limitations are quoted in English, verbatim, on the Chinese
page.

## What it does instead

`reports/ORB-REPORT-0001.zh-CN.md` is **rendered from the same JSON**: station ids, results, counts,
commit, level and every sha256 are copied; only labels and fixed sentences are Chinese. That gives a
property a translation cannot give, and it is the property `reports/report_zh.py --check` tests:

- every station in the JSON appears exactly once in the page, and no station appears that the JSON
  does not have;
- every row's result matches the JSON's result for that station;
- the station count and the pass count are the numbers in the JSON, not numbers typed into prose;
- every 64-hex digest in the page exists in some field of the JSON;
- the page says, in the page itself, that the JSON wins when the two disagree.

The last one is the whole design. A bilingual document that does not say which side is the record is
two documents, and the reader has no way to know which one lied.

```bash
python reports/report_zh.py --render
python reports/report_zh.py --check
```

`--check` exits 2 when the page and the JSON disagree, and it names the station or the field. Station
63 writes five wrong pages to disk — a dropped station, an invented one, a flipped result, a digest in
no field, and a page that names the wrong winner — and requires each refusal to name what broke.

## What is still open on this row

`part`, not `have`, for two reasons. The Chinese page is one language added to one report, not a
localisation layer; and nobody who reads only Chinese has yet used it to check a run, so the claim that
the page is usable is mine alone. The second half is the same wall as everywhere else in this bench.

English page: the report itself, `reports/ORB-REPORT-0001.json`.