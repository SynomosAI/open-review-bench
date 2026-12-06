# Complexity: who asked for each part, and what it costs

Thirty-six packages and twenty-six root scripts accumulated over twenty-five rounds, one
runnable claim per round. Nothing on any page said which requirement had asked for a part, or
what it would cost to keep. That is how a bench becomes unmaintainable without anyone deciding
to make it so.

`python complexity/complexity.py --check` reads the tree and the requirement register, and
refuses eight things:

- a package or root script that is in no register entry;
- a register entry that points at nothing on disk;
- a covered module whose purpose is shorter than six words, or that names no task as the
  reason it was written, or that has no command a reader could run;
- a part no requirement covers that is not named in the debt register;
- a core module -- three or more requirements run through it -- whose command list no longer
  matches the sha256 frozen in `complexity/core_contracts.json`;
- a debt entry with no exit condition, no review date, or a date that has passed;
- a diagnosis gap that is not in the debt register;
- and a part marked `new` that does not answer the eight questions in
  `complexity/modules.json`: need, existing, testable, maintenance, adoption, credibility,
  security, simpler -- five words each.

The register is not typed. `--scaffold` builds it from `requirements/requirements.json`: the
purpose is the requirement that called the module into being, the reason is the task that made
someone write it, the command is what the requirement binds. A description typed twice is a
description that will disagree with itself.

## What the numbers say today

Sixty-three modules; twenty-four are covered by a requirement; thirty-eight are not and appear
in `technical_debt_registry.md` with a review date; two are core (`interop` with three
requirements, `uc30` with seven). The uncovered parts are the honest part of the page: they do
work, and the requirement that should name them has not been written.

## What this does not do

It does not judge whether a module is well written or whether it should exist. It answers one
question per part -- which requirement asked for this, what command proves it runs, and if
nothing did, when will someone look again -- and a part that answers all three can still be a
bad idea. The alternative, a page of prose about architecture, would have been wrong within a
round and uncheckable from the start.

Four decisions that shaped the bench are recorded as records in
`architecture_decision_records/`, including two that a later round reversed. A decision that
is not written down is a decision that will be re-argued by whoever arrives next.