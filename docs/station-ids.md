# Station ids

Every station in this bench has two names: the sentence it is called by, and a six-character handle derived from that sentence.

    st-935533   the bench finds its own contradictions
    st-512acf   a report must name the commit it ran on

## Why a handle at all

A report that says "station 37 failed" is useless to a reader comparing two runs. The number is the position in `acceptance.py`, and that position moves whenever a station is inserted above it. The sentence is stable, but quoting a sentence to refer to a failure is awkward in a ticket, in a CI annotation and in a diff.

The handle is `st-` followed by the first six hex characters of the SHA-1 of the station's own title, UTF-8 encoded. Both `acceptance.py` and `binding/binding.py` compute it the same way, and the checker recomputes it from the title rather than trusting the report. A reader with only a report can therefore confirm that every id belongs to the name beside it.

## What the rename rule means

Renaming a station produces a new id. That is deliberate. An id that survived a rename would let a different test inherit the old test's history: a station that used to check one thing and now checks another would keep the same handle in every report, and the record would read as continuous when the meaning had changed.

Reordering `acceptance.py` changes nothing. The id does not depend on position, only on the sentence.

## What the checker refuses

`binding/binding.py --check` refuses a report in three cases:

- a station with no id at all;
- a station whose id does not match the hash of its own title;
- two stations sharing one id, which would make a failed line point at the wrong test.

The same checker's self-test carries a fixture for each refusal, and the acceptance station that runs it feeds a report with a borrowed id through the checker and requires that it be refused.

## The honest limit

An id is a naming convention, not a signature. Anyone who can write the report can change a title and its id together, and the two will still agree. What catches that is not the id but the pair of records that quote the station by name — the audit, the diagnosis and the requirement that names the station — all of which would then describe a station that no longer exists.

The id also says nothing about whether a station is a good check. It makes failures addressable; it does not make them meaningful.