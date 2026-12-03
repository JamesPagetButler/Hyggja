# Interfaces: the typed hand-offs between tactics (openrsi-lean)

> Grade: napkin (a process design). Status: **DRAFT v0**, for the beekeeper's read. Author: Nugent. Tracking: Hyggja#8. Origin: the beekeeper's direction (2026-12-03) that each tactic's output be the next tactic's input, with matching types, and that the loop close.
> Where this file and a tactic file disagree on a type name, this file wins until the tactic is next revised. Changing a type is a rule change: beekeeper HVR (W2).

## 1. The rule
A tactic may consume only (a) a **seed type**, (b) a type produced by a tactic upstream of it, or (c) the `EnvPin` that housekeeping produces. If an input has no producer, it is a missing seed or a missing output, and that is a finding. **The cycle closes**: the output of strip (D) and the failures of the ladder climb (C) become the seeds of the next spike (A).

## 2. The types
| Type | Fields (minimum) | Notes |
|---|---|---|
| `SeedProblem` | `statement_sha`, `lean_statement`, `informal_source`, `label`, `label_source`, **`role`** = `eval-only`, `training-eligible` or `trained-on`, `origin` = `classical` / `federation` / `openrsi` | An OpenRSI problem is always `eval-only`. **No training-input type accepts `eval-only`**, so the data rule is checkable, not a promise. **A rung that enters a training row (or anything derived from it) is re-typed `trained-on`, with the `BuilderVersion` that first saw it** (`first_trained_by`). From then on it counts in the retention row and never on the ladder's held-out curve, because its pass rate then measures retention, not climbing. The ladder curve reports only rungs no ancestor version trained on. The `ATTEMPTED` edges carry `builder_version`, so this is checkable from the CTH. |
| `SeedModel` | `id`, `source`, `license`, `weights_sha`, `quant` | An open prover, or a ternary starting point. |
| `BuilderVersion` | everything in `SeedModel`, plus `parent`, `edit_hash`, `eval_record`, `gate_rows` | **A subtype of `SeedModel`.** The open prover we start from is `BuilderVersion v0`, provenance `external`, no edits. So strip's output and the original seed have the same shape. |
| `EnvPin` | `lean`, `mathlib`, `physlib`, `cth_schema_sha`, `harness_sha` | Produced by housekeeping (E), consumed by every tactic. |
| `FrozenCaseSet` | `sha256`, `cases[]` (each a `SeedProblem`), independent labels | Produced by A. Never changes after freeze. |
| `Rung` | a `SeedProblem` plus `ladder_position`, `kill`, `control` | Written from classical sources. |
| `Attempt` | `builder_version`, `statement_sha`, `graph_view`, `harness_sha`, `budget`, `outcome`, `raw_hash` | One run of one builder on one statement. `outcome` is `proved`, `failed`, `killed` or `fizzle`. A fizzle is not a refutation. |
| `Proof` | `statement_sha`, `text`, `kernel_ok`, `axioms`, `predicate_ok`, **`statement_match_ruling`** (the faithfulness layer, human-ruled), and the beauty, elegance and intelligence proxy scores | Exists only when `kernel_ok` and `predicate_ok` hold. Proxies are fixed before results, with no argmax. |
| `BaselineRecord` / `StepRecord` | `builder_version`, three gate rows, budget, eval record | Produced by B. |
| `RungRecord` | per-rung pass rate with budget, the `Attempt`s, the curve point | Produced by C. |
| `StripRecord` | `from_version`, `to_version`, what was cut, what it cost, gate rows | Produced by D. |
| `GraphView` | see section 5 | The slice of the CTH a builder may see. |

## 3. The flow
| Tactic | Consumes | Produces |
|---|---|---|
| **A** `known-answer-spike` | `SeedProblem`, `SeedModel` (the first cycle: `BuilderVersion v0`; later cycles: D's output), `EnvPin`, the previous cycle's failed rungs | `FrozenCaseSet`, spike records, ruled design rows |
| **B** `builder-build` | `FrozenCaseSet`, `SeedModel`, `EnvPin`, the `GraphView` spec | harness at a commit, `BaselineRecord`, `StepRecord`s, **`BuilderVersion`** |
| **C** `ladder-climb` | `BuilderVersion`, `Rung[]`, `EnvPin`, `GraphView` | `Attempt`s, `Proof`s, `RungRecord`s, the pass-rate curve, CTH nodes and edges |
| **D** `strip` | `BuilderVersion`, the curve (it defines the retention set), `EnvPin` | `StripRecord`, a smaller **`BuilderVersion`**, the rungs that now fail |
| **E** `housekeeping` | all records, the lessons | **`EnvPin`**, re-verified records, tactic-revision PRs |
| **back to A** | D's smaller `BuilderVersion` (as `SeedModel`), C's failed rungs (as `SeedProblem`; a rung used for training is re-typed `trained-on`, §2), E's `EnvPin` | the next cycle |

The chain is a graph. C's curve also feeds B (what to improve), and D's output re-enters C. Housekeeping is not a link. It is the loop around the chain: it keeps `EnvPin` current, so no tactic starts on a stale base.

## 4. The CTH record: attempts and improvements
Progression lives on the **Hyggja CTH** (writes Hyggja-only; other instances are read-only crossings, sha-pinned, no grade laundering).
- **Nodes:** `Problem`, `BuilderVersion`, `Proof`, and the usual leader, route and rung nodes.
- **`ATTEMPTED` edge:** `BuilderVersion` to `Problem`, carrying `outcome`, `budget`, `graph_view` sha, `harness_sha` and `raw_hash`. **Both successes and failures are edges.** So every builder version is linked to everything it solved and everything it did not, and the failures are kept as evidence, not as refutations (a search null is never contact).
- **`PRODUCED` edge:** `BuilderVersion` to `Proof`, only when the kernel and the predicate accepted.
- **`IMPROVES` edge:** `Proof` to `Proof`, for the **same `statement_sha`**, both correct, with `on` = `beauty`, `elegance` or `intelligence`. This is how a later version's more beautiful, more elegant or smarter proof of an already-solved statement is recorded. It never overrides correctness: an incorrect proof cannot be an endpoint. Proxies are fixed before the comparison, the comparison is at a stated compute budget, and until the beekeeper's definitions land, an `IMPROVES` edge is a human-ruled claim, not a measurement.
- **Schema:** the layout and the inventory file wait for the plan to be ratified, and for cth-implementor on schema use.

## 5. `GraphView`: what a builder may see
**Definition.** A `GraphView` is a **read-only, sha-pinned projection of the CTH** (and of the federation's proofs): a selector plus a pin.
- **Selector:** node kinds allowed; a grade floor; `kernel_ok` required; a rung ceiling (only premises at or below the current rung); and a hard **exclusion list**: no held-out statement or its proof, no OpenRSI material, nothing derived from either.
- **Pin:** the CTH commit sha it was materialised from, and its own version (`GraphView v3`).
- Each node it exposes carries its **grade**, so a napkin-grade leader cannot pass as validated.

**How it is refined.** A view is a thing the builder improves, so it goes through tactic B like any other change: a **retrieval step**, cheapest-first. Each new view version lands only if the pass rate improves and retention and robustness do not regress, **measured by ablation** (the same builder, with and without the change) **on a development split carved from `training-eligible` material, never on the frozen held-out set**. Repeated accept and reject on the held-out set would turn it into a tuning set. The frozen held-out set is touched only at the stage gates (E1 to E4), and **the number of looks is counted and reported**. The same holds for every other step in tactic B. The exclusion list is part of the executable spec: a leak test (a held-out statement planted in the CTH must never appear in a view).

**How it is fed to a model.** The model never queries the CTH. The **harness** materialises the view and passes it in the `context` field of the adapter call (section 6), as retrieved premises or a retrieval index. The harness records the view's sha on every `Attempt`, so any result can be tied to the exact view that produced it. If the view later becomes **training data**, that is a weight step in tactic B: Walk-gated, deming-cleared, and `eval-only` rows excluded by type.

**The BMA question.** The BMA's starting condition is the same question at another scale: what slice of a hypergraph does an agent perceive? My proposal is that it is the same kind of object, a typed, pinned, graded, read-only view. This is a proposal to put to the BMA seat and cth-implementor, not a finding.

## 6. The harness's model adapter
One contract, so the baseline, a refined model, a stripped model and a ternary model all plug in the same way:

```
prove(statement, context, budget) -> { proof, trace, usage }
```
- `context` is the materialised `GraphView` (may be empty). `budget` is a cap on tokens, wall time and attempts.
- **The harness owns** the kernel, the predicate, the sandbox and the budget meter. `usage` is measured by the harness, never claimed by the model, so "elegance at a reported compute budget" is a number we measured.
- The model never sees held-out labels. A model in the loop runs headless with its tools fixed at the process level (`builder-harness`).
- A hosted frontier model can sit behind the same adapter as a control. **OpenRSI statements stay local**: sending one to a hosted service is an external action (W6).

## 7. What this does not do yet
It does not define beauty, elegance or intelligence. Those definitions are the beekeeper's and are going to inter. It does not fix the CTH schema. It does not make any tactic file's ICOM rows authoritative: those still say what they said, with the type names added.

## Version history
| Version | Date | Change |
|---|---|---|
| v0 | 2026-12-03 | first draft (beekeeper's direction, same day) |
