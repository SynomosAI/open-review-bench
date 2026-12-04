# What UC30 covers, and what it does not

This is the scope statement that ships inside the packet. It is written to be read before the
numbers, because the numbers are about a narrow thing.

## It covers

The seven checks a record of an agent team's medical-device compliance delivery has to survive:
who acted, on what object, under which rule version, with which evidence, at what time, under whose
approval, and what the verdict was when the evidence was missing. Each check returns one of three
values — pass, fail, cannot-determine — and `cannot-determine` never passes. The records it judges
are synthetic fixtures written for this repository; they are not patient data and not submissions
to any regulator.

## It does not cover

- **Other device classes.** The rules encoded here were written for one class of software-as-a-
  device workflow. A different class ships different obligations, and this checker says nothing
  about them.
- **Other jurisdictions.** No national regulator's guidance is implemented. The seven checks are a
  contract about record completeness, not a claim of regulatory conformity anywhere.
- **A regulatory submission.** Nothing here is, or is offered as, a submission to a regulator: no
  document produced by this checker may be filed as one, and passing says nothing about whether a
  filing would be accepted.
- **Clinical use.** Nothing here evaluates a clinical decision, a clinical outcome, or the safety of
  a device in use. A passing record says the paperwork is decidable, not that the device is safe.
- **Real deployments.** No enterprise has run this against its own delivery records. Until one does
  and says so, the only evidence is our own runs on our own fixtures.
- **Whether a named party exists.** A record names who performed a step, approved it, verified it.
  This checker reads that a name is present; it cannot read whether the name is real, because a
  personnel roster is an input from outside this repository and none was supplied. Thirty-four of
  the forty silent cases in `--nested` are exactly this: a party name that is not empty and not
  true. That is not a defect waiting to be fixed — it is declared here as out of scope, and the
  diagnostic prints it under `declared=` with this section's marker `E6` rather than under `open=`.
  Supplying a roster would move it; inventing one here would only move the fixture.

## What a verdict means

`pass` means the record satisfied the check as this checker implements it, on the bytes presented.
It does not mean the underlying claim is true: an issuer can sign a false statement, and this
checker will pass its structure. That limit is stated in `docs/RECEIPT.md` and again in `STATUS.md`,
and no page in this repository is allowed to state it less plainly.

## The receipt line

One line comes back from a run, and it carries the environment, the result and the defects found:

```
receipt v1 host=<os>-<machine> python=<version> commit=<sha|nogit> self_test=<n>/<n> \
battery=<refused>/<must-refuse>+<kept>/<must-keep>+<open>open coverage=<n>/<n> sth=<n>/<n> \
meta=<relations>/<violations> consistency=<proofs>+<controls> replay=<true|false> \
packet=<verified|skipped> defects=<n> result=<PASS|FAIL>
```

A defect is a receipt too. It goes into the public ledger marked as a defect, and fixing it is what
the next version is for. A run that finds nothing is not more valuable than a run that finds
something.

## Who built the packet

`uc30/tools/packet_provenance.py <packet.zip>` writes an in-toto statement in SLSA's field names
for that zip: the machine, the command, the commit, and the digest of the tool that built it.

It is unsigned. So it answers "which machine and which command produced these bytes", and it does
not answer "who". `--check` recomputes the zip's digest and refuses a statement whose subject no
longer matches the file, and prints that limit in its last line.
