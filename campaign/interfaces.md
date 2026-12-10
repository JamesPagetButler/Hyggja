# Interfaces: the typed hand-offs between tactics (openrsi-lean)

> Grade: napkin (a process design). Status: **DRAFT v0**, for the beekeeper's read. Author: Nugent. Tracking: Hyggja#8. Origin: the beekeeper's direction (2026-12-03) that each tactic's output be the next tactic's input, with matching types, and that the loop close.
> Where this file and a tactic file disagree on a type name, this file wins until the tactic is next revised. Changing a type is a rule change: beekeeper HVR (W2).

## 1. The rule
A tactic may consume only (a) a **seed type**, (b) a type produced by a tactic upstream of it, or (c) the `EnvPin` that housekeeping produces. If an input has no producer, it is a missing seed or a missing output, and that is a finding. **The cycle closes**: the output of strip (D) and the failures of the ladder climb (C) become the seeds of the next spike (A).

## 2. The types
| Type | Fields (minimum) | Notes |
|---|---|---|
| `SeedProblem` | `statement_sha`, `lean_statement`, `informal_source`, `label`, `label_source`, **`role`** = `eval-only`, `training-eligible`, `trained-on` or `dev`, `origin` = `classical` / `federation` / `openrsi` | An OpenRSI problem is always `eval-only`. **No training-input type accepts `eval-only`**, so the data rule is checkable, not a promise. **A rung that enters a training row (or anything derived from it) is re-typed `trained-on`, with the `BuilderVersion` that first saw it** (`first_trained_by`). **`dev` is the development split, carved once from `training-eligible` material and then re-typed so it is never a training row** (selection and judgment only). From then on a `trained-on` rung counts in the retention row and never on the ladder's held-out curve, because its pass rate then measures retention, not climbing. The ladder curve reports only rungs no ancestor version trained on. The `ATTEMPTED` edges carry `builder_version`, so this is checkable from the CTH. |
| `SeedModel` | `id`, `source`, `license`, `weights_sha`, `quant` | An open prover, or a ternary starting point. |
| `BuilderVersion` | everything in `SeedModel`, plus `kind`, `parents[]`, `parts[]` (§7), `edit_hash`, `eval_record`, `gate_rows`, `identity` and `title` (§12) | **A subtype of `SeedModel`.** The open prover we start from is `BuilderVersion v0`, provenance `external`, no edits. So strip's output and the original seed have the same shape. |
| `EnvPin` | `lean`, `mathlib`, `physlib`, `cth_schema_sha`, `harness_sha`, **`inference_runtime`** (runtime, version and build, for example llama.cpp, vLLM or a ROCm build: it changes outputs and usage numbers as quantisation does; polya item 7) | Produced by housekeeping (E), consumed by every tactic. |
| `FrozenCaseSet` | `sha256`, `cases[]` (each a `SeedProblem`), independent labels | Produced by A. Never changes after freeze. **Hyggja is public: held-out statement text is never committed here, only its sha256 or a canary.** The held-out text's private home is `~/.hyggja-private/heldout/` (0700/0600, outside any git repo; architect ruling, live-test seq 7084, and deming, seq 7085). Only the harness reads it, through a read-only bind at a counted, logged look; builder and candidate sandboxes never bind it; the repo holds the sha256 manifest and the harness fails loud on a mismatch; a lost or altered file voids that slice and a fresh one is cut (judgment-rules §3a item 9). Held-out statement text is never quoted in a bus message, a PR or issue, or a Gemini or other external call; refer to it by manifest id only (seq 7085). The S1 predicate corpus is a separate, public set (`harness/cases/SCHEMA.md` §1). |
| `Rung` | a `SeedProblem` plus `ladder_position`, `kill`, `control` | Written from classical sources. |
| `Attempt` | `builder_version`, `statement_sha`, `graph_view`, `harness_sha`, `budget`, `outcome`, `raw_hash` | One run of one builder on one statement. `outcome` is `proved`, `failed`, `killed` or `fizzle`. A fizzle is not a refutation. |
| `Proof` | `statement_sha`, `text`, `kernel_ok`, `axioms`, `predicate_ok`, **`statement_match_ruling`** (the faithfulness layer, human-ruled), and the beauty, elegance and intelligence proxy scores | Exists only when `kernel_ok` and `predicate_ok` hold. Proxies are fixed before results, with no argmax. |
| `BaselineRecord` / `StepRecord` | `builder_version`, three gate rows, budget, eval record | Produced by B. |
| `RungRecord` | per-rung pass rate with budget, the `Attempt`s, the curve point | Produced by C. |
| `StripRecord` | `from_version`, `to_version`, what was cut, what it cost, gate rows | Produced by D. |
| `GraphView` | see section 5 | The slice of the CTH a builder may see. |
| `Component` | `id`, `sha`, `role` (§7) | A part of a combination or hybrid. |
| `CensusRecord` | dated candidate list with the diff from the last census, each candidate's screen result and the authors' own numbers (recorded as theirs) | Produced by E, consumed by A. |
| `ReadinessRecord` | what E built for the next round, checks passed, open `EddaGap`s (§8, §10) | Produced by E. An entry condition for the next round. |
| `EddaGap` | what we tried to express, what Edda could not do, workaround, issue link | Filed on the Edda repo and linked on the strike's CTH node. |

## 3. The flow
| Tactic | Consumes | Produces |
|---|---|---|
| **A** `known-answer-spike` | `SeedProblem`, `SeedModel` (the first cycle: `BuilderVersion v0`; later cycles: D's output), `EnvPin`, the previous cycle's failed rungs | `FrozenCaseSet`, spike records, ruled design rows |
| **B** `builder-build` | `FrozenCaseSet`, `SeedModel`, `EnvPin`, the `GraphView` spec | harness at a commit, `BaselineRecord`, `StepRecord`s, **`BuilderVersion`** |
| **C** `ladder-climb` | `BuilderVersion`, `Rung[]`, `EnvPin`, `GraphView` | `Attempt`s, `Proof`s, `RungRecord`s, the pass-rate curve, CTH nodes and edges |
| **D** `strip` | `BuilderVersion`, the curve (it defines the retention set), `EnvPin` | `StripRecord`, a smaller **`BuilderVersion`**, the rungs that now fail |
| **E** `housekeeping` | all records, the lessons | **`EnvPin`**, re-verified records, **`CensusRecord`**, **`ReadinessRecord`** for the next round, tactic-revision PRs |
| **back to A** | D's smaller `BuilderVersion` (as `SeedModel`), C's failed rungs (as `SeedProblem`; a rung used for training is re-typed `trained-on`, §2), E's `EnvPin` and `CensusRecord` | the next cycle |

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
- **Selector:** node kinds allowed; a grade floor; `kernel_ok` required; a rung ceiling (only premises at or below the current rung); and a hard **exclusion list**: no held-out statement or its proof, **no development-split material**, **the statement under test, excluded by id and by type fingerprint**, no OpenRSI material, nothing derived from any of these.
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

## 7. Kinds of builder
`BuilderVersion` gets three fields: **`kind`**, **`parents[]`** and **`parts[]`**. The dividing test between the first two kinds below: *can you remove a part and still have the other part work on its own?*

| `kind` | How it is made | Test |
|---|---|---|
| `single` | one model as released, possibly quantised (plain quantisation is a required setup step, recorded as such) | one part |
| `combination` | whole models or tools used together at inference, none changed: a router, a cascade, best-of-n, a vote, search over a model with the kernel as the critic | **yes**, a part can be removed and the rest still runs |
| `derived` | cut down or distilled from a parent: tactic D's output (pruning, ternary or LittleBit routes, distillation). Usually one parent; distillation has a teacher and a student initialisation, so **both go in `parents[]` with their roles** | one lineage |
| `hybrid` | parts of different models **designed by us** and fused into one thing: a coarse-to-fine tokeniser with an autoregressive filler trained together, grafted adapters | **no**, the parts cannot be separated |
| `evolved` | **bred**: recipes combine DNA (weights, adapters, a `GraphView` version, a policy) from two or more parents, then selected by the gate | no; found by search, not designed. **Stub only**, see §9 |

**`Component`** (a part of a combination or hybrid) has a **role**: `proposer` (writes candidate proofs), `critic` (scores candidates or turns Lean errors into feedback), `retriever` (serves the `GraphView`), `controller` (chooses which proposer or tool next), or `tool` (a decision procedure such as `simp`, `omega`, `linarith`). Each has its own id and sha, and every `Proof`'s trace records which part produced it. Whatever its kind, a `BuilderVersion` is reached through the same adapter (§6), so the harness cannot tell a hybrid from a single model.

**Hosted parts and lineage.** `locality` (`local` or `hosted`) applies to **(a) runtime `Component`s** and **(b) `parents[]` entries and training rows that this campaign creates**. **Any hosted runtime component, or any hosted ancestor or training row of our own making** (a hosted distillation teacher we choose, rows we generate with a hosted model) **makes the whole builder a control, not a mission candidate**, because the mission is a *small local* builder. **An external seed's upstream training provenance is recorded as its card states it** (`upstream: external, as stated`) and is **not** treated as a hosted ancestor: the mission is about what runs and what *we* train, not about how a third party trained its release, and a card's lineage is often incomplete. A control can never be the high mark. OpenRSI statements never reach a hosted part (W6). The harness reports a hosted part's usage as **tokens and wall time**, since it cannot measure that part's compute.

**A part earns its place by ablation.** Remove it and rerun at the same budget. If the combination or hybrid does not beat the best single part, the extra part is stripped. Cheap parts run first; a bigger one is brought in only on failure, and the report shows the budget spent per part.

**Comparison.** Every candidate of every kind runs through the harness at the same stated budget, and the comparison reads: the three gate rows, the pass rate per rung, the failure classes, the beauty, elegance and intelligence proxies, size and bits, latency, trainability and licence. Correctness gates the whole table (`judgment-rules.md`). One candidate that is *not* a Lean prover is **NCM** (Hazy Research, Stanford: a coarse-to-fine, parallel generator that fails loud; our spike-1 reproduction and probe are **Nugent's local record, not in any repo**: `NCM-spike-results.md` sha256 `f3332b5c0194d899873db2bc24bbb528fab6a8a763b7baef4a289a7c9e4756f3` and its pre-registration `ncm-spike-prereg.md` sha256 `b8666153974ceb5bf2ba1130b33d62611e6efa1dac02742eb62678904f3b0c9f`, both on the box at `~/Documents/Nugent/experiments/`; **[unverified here: a reader of this repo cannot open them]**). It is an **untested candidate** as a coarse-level proposer in a hybrid, with a Sudoku result only; it has never been shown to write Lean.

## 8. The staircase: one new kind per round
Each round is one full loop (A to E). The cadre in each round may include the new kind and the best of the kinds below it, competing under the same rules. A newer version of a single model found by the census joins whichever round is open.

| Round | New kind under test | What tactic E must have built before it opens |
|---|---|---|
| 1 | the seed model alone | the adapter, harness and record |
| 2 | a cadre of `single` models | census refresh, cache manager, blind-judging tooling |
| 3 | `combination` | the `Component` interface, composition at the adapter, ablation harness, per-part attribution |
| 4 | `derived` | the strip, quantisation and distillation pipeline |
| 5 | `hybrid` | fusion tooling and its design spike |
| 6 | `evolved` | recipe format, merge tool, compatibility checker, population and generation manager, a fresh dev-split slice scheme with a looks counter, `BRED_FROM` lineage edges |

This is a plan the early rounds' evidence can change, not a fixed commitment: a round may be reordered or skipped. **Nothing from round N+1 is built until round N has evidence.** Each round's readiness is a **`ReadinessRecord`** from tactic E (what is built, what checks passed, what Edda gaps remain open), and it is an entry condition for the next round, next to the previous round's mission record.

## 9. Evolved models (stub, to be written before round 6 opens)
Reserved so the type exists. Known limits to carry forward: weight merging needs **compatible parents** (same architecture and tokenizer), so a ternary, a diffusion-style and an autoregressive model cannot be crossed at the weight level; each generation spends the development split, so it needs a fresh slice or a counted budget of looks, with the frozen held-out set at stage gates only; scoring each child costs harness runs, so a generation needs its own run block; weight work is Walk-gated; correctness stays a gate. The **recipe** (parent shas and mixing choices) is small, so a `BRED_FROM` edge plus the recipe lets any evolved model be rebuilt from its parents.

## 10. Use Edda, and file the gaps
Whenever we build something new for the campaign (a model component, a checker, a harness piece), we **first try to express it in Edda**. Where Edda cannot express it, or only badly, that is a gap:
- an **`EddaGap`** entry goes in the strike's record: what we tried to express, what Edda could not do, and the workaround used;
- an **issue is filed on the Edda repo** for each real gap, with the use case, the missing expressiveness, a minimal example and what it blocks for us. Seats may file issues on any federation repo. Real gaps only, never speculative ones;
- **how to file it** (edda-implementor, seq 6920): label it **`expressiveness-gap`** plus the matching `area/*` label (typechecker, parser, codegen and so on), with **no title prefix**. Build failures stay `bug` plus an area label, so the label alone tells a consumer gap from a build problem. Check the gap against Edda's **theory v0.3 and compiler-spec v0.3 first**, since some gaps are deliberate (for example Tier is not Width, and constructed capabilities have no grant verb); if we cannot tell which, ask in the issue. Edda's implementer triages each as a real gap, a design decision or already expressible, and any new language construct goes through the architect and the beekeeper before it is built;
- the issue link goes on the strike's CTH node;
- the build then proceeds by the workaround. Using Edda is a means, never a requirement that blocks a round;
- before any gap is claimed, the current Edda capability is read first, so the issue is accurate.

Tactic E's **enable** group checks, before each round, which gaps are open and whether any blocks that round's infrastructure.

## 11. What this does not do yet
It does not define beauty, elegance or intelligence. Those definitions are the beekeeper's and are going to inter. It does not fix the CTH schema. It does not make any tactic file's ICOM rows authoritative: those still say what they said, with the type names added.

## 12. Titles: Sindri and Brokkr
*Origin: the beekeeper, 2026-12-04. Sindri and Brokkr are the dwarf smiths of the Norse myth; the pair names the nightly and the stable leader.*

**Identity comes first.** Every model that is tested has an **identity**: its **type and version** (for example, "Goedel-Prover-V2-8B, revision R, quantisation Q") and a **hash record** (weights sha, source URL and revision, licence, quantisation, **inference runtime and version**, harness sha, `EnvPin`, the gate rows). This is the strong statement of which model was tested. A model with no title is a **seed model** (round 1) or a **candidate** (later rounds), named by its identity and nothing else.

**Titles are earned, never assigned.** `BuilderVersion.title` is `none`, `sindri` or `brokkr`, and every title change is a dated entry that stays on the CTH after the weights are deleted.

| Title | Meaning | How it is earned |
|---|---|---|
| **Sindri** | the **nightly**: the current leader, the model that holds the high mark. Usable, not promised stable. | passes the correctness gate (both layers, `judgment-rules.md` §3) at the round's stated budget and is the leader under `judgment-rules.md` §4 |
| **Brokkr** | the **stable**: the last round's leader, the version that can be used. | at a round's close, the holder of Sindri is promoted **only after** the round's held-out stage gate has been read (looks counted) and its record is complete |

**How the first round goes (beekeeper's ruling).** Round 1 runs the seed model untitled. When it passes the gate it holds **Sindri**, being the only leader. At round close it **earns Brokkr, and its measured record becomes the baseline.**

- **The anchor.** The baseline is the **seed's own measured record, named by its identity hash**, and it never moves. The **cumulative check** (`judgment-rules.md` §3) runs against this anchor record, whoever first earns Brokkr, so a refinement made in round 1 cannot shift it. Before any title exists, the anchor is still the seed's record, taken before the title.
- **What "passes the gate" means for the seed.** Round 1 has no earlier mark, so the non-inferiority leg has nothing to compare with and is **not applied to the seed**. The seed passes the **absolute** layers instead. **Every case the seed is credited with clears all four layers** (the kernel, the predicate, a clean axiom audit and the statement-match ruling), and a case that fails any layer counts as a failure, never a pass. The seed need not prove every case in the scored set: it must reach a **minimum number of credited passes, fixed before the round in the frozen plan and posted with its sha**, and its hash record must be complete. A seed below the minimum earns no title. Non-inferiority starts with the **first challenger**, measured against the seed.
- **A seed that fails.** If the seed fails the absolute layers, no title is awarded. The round closes **with no titles, recorded as such**, and the cumulative check still has its anchor, the seed's own record.

**From round 2.** At a round's open, Sindri and Brokkr are the same version. A new mark (`judgment-rules.md` §4) moves Sindri. At close, Brokkr moves to the current Sindri if it passed the stage gate. A candidate that fails the gate never holds a title.

**When a title is lost.** If a holder is later shown to fail the gate, **or a provisional reach-based mark is demoted when re-judged** (`judgment-rules.md` §4), the title **reverts to the most recent earlier holder whose record still passes the gate**, and is **vacant** if there is none. This applies to both Sindri and Brokkr. The loss and the reversion are **dated CTH entries**. If the **anchor** model is later shown to fail the gate, the **cumulative check is void until the beekeeper re-anchors**, and it does not quietly carry on.

**Rules.** At most one Sindri and one Brokkr at any time. A hosted-part or hosted-lineage builder is a control and holds no title (§7). A title is a statement about the record, so it never overrides the correctness gate.

## Version history
| Version | Date | Change |
|---|---|---|
| v0.2 | 2026-12-04 | a demoted provisional mark loses its title by the same reversion rule (architect and Cartan at a09dfce) |
| v0.1 | 2026-12-04 | §12: titles Sindri (nightly) and Brokkr (stable), identity and hash record (beekeeper); anchor record, seed gate, failed seed, title loss and reversion (Cartan and architect at 426cf42) |
| v0 | 2026-12-03 | first draft (beekeeper's direction, same day) |
