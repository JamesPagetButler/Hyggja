# Mission: openrsi-lean

> Grade: napkin (a process design). Status: **DRAFT v0**, for the beekeeper's read (he asked for "a clear statement of your mission and a refined set of statements for each of the tactics", 2026-12-02). Author: Nugent. Tracking: Hyggja#8. Supersedes nothing: it sharpens `openrsi-lean.md`.

> **Spike name: `spike-lean-builder`** (beekeeper, 2026-12-04): the name of the whole effort. Sindri (nightly) and Brokkr (stable) are titles held by models inside it (`interfaces.md` §12).

## The mission, in one sentence
**Nugent (programme head) and Pólya (builder) build a small local Lean-proof builder, starting from an open prover and shrinking and refining it with a verifier-gated loop, and show with independently labelled evidence how high it climbs a ladder of known-answer physics-maths problems toward an OpenRSI-Physics Lean problem, correct first, and then judged on beauty, elegance and intelligence at a reported compute budget; in order that the federation learns whether a small, verifier-gated model can do this work, and which parts of a model it actually needs.**

## Prior art, and what is therefore ours to claim (2026-12-02)
Others already build Lean-writing models, openly: **Leanstral 1.5** (Mistral, Apache-2.0, 119B total and about 6B active), **Goedel-Prover-V2** (8B and 32B), **DeepSeek-Prover-V2** (7B, custom license), **Kimina-Prover** (with 1.5B and 7B distilled versions) and **OpenProver** (a system). The reported numbers are the authors' own and are sensitive to evaluation setup. So we do **not** claim to invent a prover. We claim something narrower and testable: that a *small*, verifier-gated, builder that is correct first and then judged on beauty, elegance and intelligence, refined and stripped under our three-row gate on a tiny budget and wired to the federation's proofs, can climb toward physics-maths problems, and we report how far and what could be cut. The source data is deep: **Mathlib** (about 500 MB of source) and **Physlib** (the merger of PhysLean and Lean-QuantumInfo), both Apache-2.0, as well as the federation's own proofs.

## Two jobs, not one
The beekeeper's point (2026-12-02): this team has a secondary challenge. We do not only *use* the builder agent. We also have to **build and refine** it.
1. **Build and refine the builder:** the harness, the pass predicate, the data pipeline, a baseline model, and a refinement loop that keeps only measured gains. Tactic B.
2. **Use the builder:** point it at the ladder, record every attempt on the CTH, and report where it stops climbing. Tactic C.

The two feed each other. Tactic C's pass-rate curve tells tactic B what to improve. Tactic B's improvements are only believed once tactic C's rungs confirm them.

## Intent
- **Purpose:** find out, honestly and cheaply, whether a verifier-gated small model can climb toward real physics-maths problems when the box and the budget are tiny next to a frontier run. The test is **correctness first**, then how well it is done, judged on three ideals: **beauty**, **elegance** and **intelligence**. Correctness is a gate, not a weight: a proof is accepted only if the kernel and the predicate accept it, with a clean axiom audit and a Lean statement that matches the informal problem. Nothing is traded for it, and the three ideals are judged only on proofs that pass. Their definitions are the beekeeper's and are in `judgment-rules.md` §3b (accepted 2026-12-05); the mission fixes every proxy before looking at results, and beauty never trades against correctness.
- **Key tasks:** (1) close the design with spikes S1–S3 (the plan is `spikes/S1-S3-plan.md`); (2) land the harness against a frozen, independently labelled case set; (3) baseline a known-good small open model, which holds Sindri when it passes the gate and earns Brokkr at round 1's close, its own measured record being the anchor (`interfaces.md` §12); (4) refine and keep only measured gains; (5) climb the ladder, leader by leader; (6) strip what the model does not need.
- **End state that counts as success:** the intermediate end states E1–E4 in `openrsi-lean.md`. E5 (a real OpenRSI problem) is the long goal. No plan can schedule it, and nothing here predicts it falls.

## What this mission will not do
- It will not claim an OpenRSI solve. Anything external (a Physics Commons submission, a paper, a public repo) is the beekeeper's (W6).
- It will not train on OpenRSI data, or anything derived from it. The problems are evaluation targets only.
- It will not run anything before the spike plan is approved, a runner accepts, the plan is frozen with its sha256 posted, and deming has cleared the run block.
- It will not trade correctness for beauty, elegance or intelligence. Correctness has two layers, both required: the proof is correct (kernel, predicate, axioms) and the statement is faithful (the human-ruled statement-match leg).

## The tactics that carry it (statements; each has its own file or stub)
| | Tactic | One-sentence statement |
|---|---|---|
| A | `known-answer-spike` | Nugent and the spike director close the design (rows D1–D6, each ruled or spike-answered) with small spikes, in order that a strike starts against a frozen, independent ground. |
| B | `builder-build` | Pólya builds and refines the builder in a chain of strikes, each landing only when its executable specification is green and the three-row gate holds, in order that every model change is a measured gain. |
| C | `ladder-climb` | Pólya and Nugent send cheap leaders up a ladder of known-answer rungs and certify only with kernel-checked return strokes, in order that we learn where the builder stops and why. |
| D | `strip` | Pólya removes capability from the model piece by piece and measures what survives, in order that we learn the smallest subset that still does the work. |
| E | `housekeeping` | Pólya keeps Hyggja's toolchain, CI and records current between rounds and builds the infrastructure the next round's kind of model needs, in order that no round starts on a stale base or without its tools. |

**How they feed each other:** each tactic's output is the next one's input, with matching types, and the loop closes (strip's output and the ladder's failures seed the next spike; housekeeping supplies the environment pin to all). The types, the flow table, the CTH record of attempts, the `GraphView` and the model adapter are in `interfaces.md`.

Rotation, timeboxes and switch rules are in `openrsi-lean.md` (proposed) and each tactic file.

## Version history
| Version | Date | Change |
|---|---|---|
| v0.4 | 2026-12-04 | the effort is named `spike-lean-builder` (beekeeper) |
| v0.3 | 2026-12-04 | the baseline earns the title Brokkr; the leader is Sindri (beekeeper) |
| v0.2 | 2026-12-03 | correctness named first, as a gate; link to `interfaces.md` (beekeeper) |
| v0.2 | 2026-12-06 | the three definitions are in `judgment-rules.md` §3b (beekeeper, 2026-12-05) |
| v0.1 | 2026-12-03 | judgment clause widened from elegance to beauty, elegance and intelligence (beekeeper); definitions pending on inter |
| v0 | 2026-12-02 | first draft |
