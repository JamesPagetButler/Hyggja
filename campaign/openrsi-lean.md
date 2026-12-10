# Campaign: openrsi-lean

> Grade: napkin (a process design). Status: **ratified (W2)** by the beekeeper's merge of #9, confirmed first-hand in Nugent's session on 2026-12-06 (his "Yes", recorded on Hyggja#8; he can still ask for an explicit re-ratify). Author: Nugent. Tracking: Hyggja#8.
> Formats reuse Gleipnir's campaign pilot (`Gleipnir/campaign/`: README, `node0.md`, `orders.md`, `authority.md`, `tactics/work/TEMPLATE.md`), on purpose: reuse the formats, not the campaign. The shared pieces are tracked on edda#116.

> **Mission and tactics:** the one-sentence mission and the tactic statements are in `mission.md`. The spike plan is `spikes/S1-S3-plan.md`.

## Source of this campaign
Beekeeper, first-hand in Nugent's session, 2026-12-02: "I agree with Garton [Cartan], I think this should be its own campaign. Your concept of reusing the format is what I was trying to encourage. You are approved on this pilot." Recorded verbatim, per `authority.md` §4.

## Goal
Can we build a **Lean builder**, a small local model plus a verifier-gated loop, that solves one of the OpenRSI-Physics problems that has a Lean or proof-assistant checker (https://openrsi.foundation/openrsi-physics/)?

The beekeeper's framing (2026-12-02): a local box or a rented server is tiny next to what frontier models throw at these problems, so the test is **how elegantly it is done**, by Gleipnir's definitions. He also expects a lot can be **stripped out** of a model, because Lean work on physics-maths problems needs a much smaller subset of it.

The design of the loop is the map in Hyggja PR #7 (theory + spec). This campaign is how the design is built and tested.

## End states
**Outcome A, solved.** The loop produces a Lean proof of one OpenRSI problem that the problem's official checker accepts, and the pass predicate (spec §2.2) accepts, at a budget we report with the result. Then elegance (phase 2) shortlists the simplest validated variants. Anything external (a Physics Commons submission, a paper, a public repo) is W6, the beekeeper's go.

**Outcome B, culmination.** The ladder stalls for two full cycles with no movement. The campaign closes with a record: where each rung got to, the dead branches kept as dead, and watch items (events that would reopen it).

**The honest bound.** An open OpenRSI problem is open. No plan can schedule it, and nothing here predicts it falls. So there are reachable **intermediate end states**, each worth having on its own:
- **E1, a sound verifier.** The pass predicate rejects every known-gameable proof and accepts known-good ones, on a case set whose labels come from outside the predicate (S1).
- **E2, a clean split.** A frozen held-out set, hashed before any training row exists, with no leakage (S2), built on a census of solved statements (S3).
- **E3, a working loop.** The loop solves a **known-answer approximation** of an OpenRSI problem under a small budget. A known answer lets us tell a working loop from a broken one.
- **E4, a stripped model.** The smallest model subset that still holds E3's pass rate and the retention row, with what was cut recorded.
- **E5, the ladder climbed.** E3 repeated on a "solved by AI" Lean problem, then toward an open one.

## Ladder (the known-answer spike first)
1. A small sibling of a Lean-checked problem where the answer is classical (for example, small-N Thomson configurations in place of the open N=9 and N=10 optimality cases). **The sibling is written from classical sources, never derived from OpenRSI data files**, which carry canary strings. A sibling copied from their files would breach the evaluation-only request through the back door.
2. A "solved by AI" Lean problem from the same list. The proof exists, so the answer is known.
3. An open problem.

## Hard rules for this campaign
- **OpenRSI data is evaluation-only, and so is anything derived from it.** The foundation asks that its data not be used to train AI models (the README's training-data notice, canary strings in every data file). Nothing from it enters a training row, a distillation pool or a curriculum. The problems are targets. Treat the request as a hard rule.
- **Beauty never trades against correctness** (Gleipnir programme v0.2 §3c). Elegance proxies are fixed before a result exists, and the output is a shortlist with no argmax.
- **Every result reports its compute budget** next to its score. The comparison with frontier runs is on elegance, so the budget is part of the claim.
- **Return strokes only move E toward validated.** A leader (cheap sampling) claims nothing. A Lean proof checked by the kernel and the predicate is the only thing that touches ground.
- **The ground is fixed before leaders go out:** the frozen pass predicate, the known-answer case set (frozen before the build), and the independent labels.
- **Nothing runs** until the `housekeeping-before-sprint` gate reaches zero or the beekeeper explicitly excepts this work, the spike list is approved (W8), and deming has cleared the box with a written estimate. Setup is paperwork only.

## Seats (mirrors Gleipnir's Cartan and Harlequin)
- **Nugent: programme head.** Writes the plan, tactic and mission orders; sets the order of work. Pushes only `campaign/`, `theory/`, `spec/` and `docs/` in Hyggja, never code (a scoped grant, as Cartan's on Gleipnir).
- **Pólya: builder and Hyggja owner.** Named after George Pólya (*How to Solve It*: when you cannot solve the problem, solve a related easier one, which is this campaign's ladder). Owns Hyggja code and runs the builder agent under `builder-harness`, with tools fixed at the process level. The seat is **not yet provisioned**: deming sets it up, and the roster line in `~/Documents/CLAUDE.md` (beekeeper-approved 2026-12-02) already names it. A seat brief is drafted in `seats/polya.md`.
- **Cartan: Red Team of process documents,** and the pilot's perspective, since this campaign mirrors Gleipnir's.
- **Build-PR reviewer:** qbp-architecture or a named seat. Never the author.

## The CTH (proposed; Hyggja-only writes)
Hyggja keeps its own CTH instance, as Gleipnir does: each open OpenRSI problem with a proof-assistant checker is a declared root, each test rung a node that `pursues` the one above it, each model attempt a leader at napkin grade. Killed and parked routes stay on the map (fizzle is not refutation). **Writes go only to Hyggja's instance.** Gleipnir's and QBP's instances are read-only crossings, each with a pinned source sha and a handle. Rung-to-problem edges are ungrounded until grounded: a lit rung is not progress on the open problem. **Pin every read crossing to a sha,** so a Hyggja record cites exactly what it read. **No grade laundering:** a Hyggja record derived from a QBP or Gleipnir instance cannot grade above its source record, and the Edda check runs on the grants a write *presents*, never on the register (architect, seq 6843; edda-implementor's point on edda#116). The schema is vendored byte-identical from confluent-trust. Later, a line of effort for putting this on the hypergraph (Wyrd), once the local builder works.

## Test problems (proposed; siblings to verify against the real statements)
Every test node is **written by us from classical sources**, never from OpenRSI files. Principles: one difficulty dial per family; labels independent of the predicate; a subtly false variant of each rung as a negative control; statement fidelity checked against its source before any run. Candidate families: Thomson optimality (small N), the thermodynamic uncertainty relation (two-state and unicyclic jump processes), the adiabatic theorem (finite-dimensional gapped case), and rung 0 from the federation's own solved statements. A new design-closure row on Hyggja#8 once the statements are read.

## Lines of effort
| Line | What | Carried by |
|---|---|---|
| L-verify | the pass predicate and the case set (D1, S1) | tactic `known-answer-spike` |
| L-data | census, frozen split (D2, D3; S2, S3) | tactic `known-answer-spike` |
| L-loop | the loop on the known-answer sibling (E3) | tactic `known-answer-spike` (later strikes) |
| L-strip | model subsetting against the retention row (E4) | a later tactic, not yet written |

## Rotation, timeboxes, switch rules (proposed; the beekeeper ratifies or amends one line, W2)
Setting the initial timebox belongs in the plan he ratifies. W4 is only his power to *extend* one past its cap. Proposed, after Gleipnir tactic (d) (Cartan, Hyggja#9 Red Team):
- **Ops 0–5, design closure:** a completion test (every R1 row on Hyggja#8 ruled, the case set frozen and hashed, S1–S3 recorded) plus **5 NY sunrises**.
- **Ops 6+, the known-answer strike:** a nil rule (3 loops with no movement) plus **7 NY sunrises**.
- **One cycle** = one mission per open line of effort (L-verify, L-data, L-loop; L-strip once its tactic exists). **Two cycles with no rung moved is culmination** (Outcome B).
- **Clocks start at the open**, which needs the entry conditions in the tactic. Until they hold, the first mission is **paperwork-only** and ends at its close checklist.

## Open decisions
- Whether to ratify or amend the proposed timeboxes above.
- **Programme head: Nugent** (A1 in `authority.md`, under the beekeeper's grant): the order of work, mission orders, the plan. **Builder and Hyggja owner: Pólya**, a new seat (see Seats). Until Pólya is provisioned, Nugent does the paperwork ops only, and no build starts. Reviewers are named separately, for author ≠ reviewer: **Cartan** for process documents (offered, live-test seq 6827), and **qbp-architecture or a named seat** for build PRs.
- **Hyggja's merge lane, to settle before the first build PR (Cartan, seq 6837).** Hyggja is not on the AC9 list, so every merge waits on the beekeeper. Until it is ruled, every merge waits on the beekeeper. **Settle before the first build PR:** a scoped lane in which a reviewer approves and notary executes, with the beekeeper keeping HVR on theory, spec, predicate and close PRs.
- ~~How the elegance proxies are defined for a Lean proof.~~ Defined (`judgment-rules.md` §3b, `judging-pipeline.md` §2): proof-term size and script length on the same statement; generality moved to beauty (beekeeper, 2026-12-05). The scorer is frozen before E3 is graded.

## Version history
| Version | Date | Change |
|---|---|---|
| v0 | 2026-12-02 | first draft, for the beekeeper's HVR |
