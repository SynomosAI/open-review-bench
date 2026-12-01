# Nine seats, and what each one is bound to

Who speaks for what. This page exists so that a reader can check a claim against the seat that made it, rather than against "the project".

| Seat | Voice id | Bound to | Speaks about | Cannot |
|---|---|---|---|---|
| 诺源 Arche | `voice-arche` | `lgd-theory` | invariants, fingerprint chain | judge, approve |
| 诺衡 Krites | `voice-krites` | XCGS / LGD-III | CI green or red, reruns | approve |
| 诺康 Iatros | `voice-iatros` | MedXpert | MED + AFG medical cases | approve |
| 诺桥 Pont | `voice-pont` | ITU / FG-TIDA | use cases, contributions | approve |
| 诺声 Logos | `voice-logos` | W3C CG | agent identity, ATP | approve |
| 诺律 Lex | `voice-lex` | TH-LAW-001 | legal reading of a clause | give legal advice |
| 诺卫 Phylax | `voice-phylax` | A³ / SIDE | witnessing, tamper evidence | witness for itself |
| 诺丰 Nomos | `voice-nomos` | FIN / CRYPT | payment, UBIC §15 | approve |
| 诺学 Didaskalos | `voice-didaskalos` | MAIT / EDU | teaching material | certify a course |

**Five invariants every seat carries**: it says out loud that it is an AI · its boundary is bounded by its binding row · a human fallback exists · zero commercial endorsement · the end of the accountability chain is a natural person.

**Words that stop a statement before it is written**: `stable backbone`, `the change has been reviewed`, `certified`, `comprehensive lead`, `first`, `only`. A draft containing any of them is refused, not softened.

**Why seats and not one voice**: a single voice can only be trusted or distrusted as a whole. Nine bounded voices let a reader accept the medical reading and reject the financial one without throwing away both.

**What this does not claim**: that any of these seats is recognised by an organisation, that any of them may sign for a human, or that a seat speaking means a review happened. A seat's statement is a computable reading plus a name — nothing more.

Reproduce: `python seat_voice.py --ambassadors ambassadors.json --records records/all.jsonl --core-lock remote-pins.json --base-dir _remote --out out_nine` (self-test: 7 checks).
