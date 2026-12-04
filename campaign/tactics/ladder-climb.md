# Tactic: ladder-climb (v0, 2026-12-02)

> Type: research. Grade: napkin. Maturity: **draft**. Author: Nugent. Tracking: Hyggja#8. Rule changes: beekeeper HVR (W2).

## Statement
Pólya and Nugent send cheap **leaders** up a ladder of known-answer rungs and certify only with kernel-checked **return strokes**, in order that we learn **where the builder stops climbing, and why**.

## Purpose
This is the first job: to *use* the builder. It follows Gleipnir's leader/return-stroke method: leaders are cheap, many and claim nothing; a return stroke fires only along a channel that touched ground.

## Entry conditions
1. Tactic B's strike 1 has landed (the harness exists) and strike 2 has a baseline.
2. At least one rung is written from classical sources and frozen with its independent label before any leader runs.
3. deming's cleared run block for the first leader batch.

## ICOM
| Role | Content |
|---|---|
| **Input** | the ladder (`Rung`s written by us from classical sources, never from OpenRSI files); the current **`BuilderVersion`**; the `GraphView`; the `EnvPin` |
| **Control** | **ground fixed before leaders go out:** the frozen pass predicate and the rung's independent label. Per rung: a **one-line kill** and a **known-answer control** written first. Raw output hashed and committed before analysis. Leaders never move E toward validated. **Dart leaders** replicate on fresh seeds the first leaders never saw. A subtly false variant of each rung is a negative control (the builder must fail to prove it) |
| **Output** | `Attempt`s, `Proof`s and `RungRecord`s: per-rung pass rate with its compute budget, the curve (which also tells B what to improve and defines D's retention set); the failed rungs, which seed the next spike (A); CTH nodes and `ATTEMPTED`, `PRODUCED` and `IMPROVES` edges (`interfaces.md` §4); CTH nodes (leaders at napkin grade, killed and parked routes kept, fizzle not refutation); an elegance shortlist for any solved rung (phase 2, proxies fixed first, no argmax) |
| **Mechanism** | the builder under `builder-harness`; `boxrun`; the Hyggja CTH (writes Hyggja-only; other instances read-only crossings, sha-pinned, no grade laundering) |

## Ops
| # | Op | Gate | Output |
|---|---|---|---|
| 0 | Open | entry conditions | meta issue, branch, close PR |
| 1 | Write and freeze the next rung | classical source cited; independent label; statement checked against the informal problem | frozen rung, sha256 |
| 2 | Leaders (repeat) | kill and control written before the run; one batch at a time | raw output, hashed |
| 3 | Return stroke | only along a channel that touched ground: a Lean proof the kernel and the predicate accept | a certified proof, E move to notary |
| 4 | Dart leaders | fresh seeds | replication record |
| 5 | Elegance (phase 2), once a rung is solved | proxies fixed first; **beauty never trades against correctness** | validated shortlist, no argmax |
| 6 | Advance or stop | the switch rule | next rung, or the stop record |

**The OpenRSI problems are the top of the ladder, evaluation-only.** An attempt at one is a read of a frozen target, not training, and anything external (a submission) is W6, the beekeeper's.

**Lower-bound caution:** a search null is never contact. Not finding a proof says nothing about whether one exists. The kill is a counterexample, not a failed search.

## Switch rule and timebox
Proposed: a **nil rule** (3 loops with no rung moved) plus **7 NY sunrises** per mission. **Two cycles with no rung moved is culmination** for the campaign.

## Close checklist
- [ ] the tactic's switch rule quoted and each clause ticked with a link
- [ ] every rung's record on the CTH; every leader at its current grade, kills kept
- [ ] the pass-rate-by-rung curve published with each point's budget
- [ ] mission record and lessons; every seat box ticked with evidence; the beekeeper's HVR and Merge authorized

## Version history
| Version | Date | Change |
|---|---|---|
| v0 | 2026-12-02 | first draft |
