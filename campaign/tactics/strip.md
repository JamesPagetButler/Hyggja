# Tactic: strip (v0, 2026-12-02), PROPOSED STUB

> Type: research. Grade: napkin. Maturity: **proposed**, not written in full until tactic B has a baseline. Author: Nugent.

## Statement
Pólya removes capability from the model piece by piece and measures what survives, in order that we learn the **smallest subset** that still does the work. This is the beekeeper's expectation (2026-12-02): Lean on physics-maths needs a much smaller subset of a model than the whole.

## Open ternary starting points (2026-12-02)
**BitNet b1.58 2B4T** (Microsoft; weights as a packed 1.58-bit inference build, a **bf16 master for training**, and a GGUF for `bitnet.cpp`), **Falcon-E** (TII; 1B and 3B ternary, described as fine-tunable) and the **TriLM / Spectra** suite (download availability to be verified). All are general models, not Lean specialists, so they test the ternary hypothesis and the bit-economics question, not proof-writing. Compressing an existing model to ternary loses a lot, and native ternary models are trained that way from the start.

## Types
Consumes a `BuilderVersion`, the pass-rate curve (it defines the retention set) and the `EnvPin`. Produces a `StripRecord` and a smaller **`BuilderVersion`**, which is the next spike's `SeedModel`, together with the rungs that now fail. This is the edge that closes the cycle (`interfaces.md` §3).

## Entry conditions
Tactic B has a baseline (op 2) and tactic C has at least one rung whose pass rate is known.

## Ops (outline)
1. Fix the retention row: what the unstripped model solves.
2. Strip one thing at a time, in this order of cost: quantisation; the ternary and LittleBit route (bit economics untested); shrinking to a smaller model; moving knowledge out of the weights into retrieval over proven premises (the hypergraph, later); subsetting layers or vocabulary.
3. After each cut: the three-row gate, and a record of **what was cut and what it cost**.
4. Stop when a cut breaks a row; the last good point is the result.

Gate: no cut lands unless retention and the pass rate **on the development split** hold. The frozen held-out set is touched only at the stage gates (E1 to E4), with the number of looks counted and reported (`interfaces.md` §5). Everything needs deming's cleared run block, and weight work is Walk-gated.
