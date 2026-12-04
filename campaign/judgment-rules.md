# Judgment rules: which models stay, and how mixed profiles are decided (openrsi-lean)

> Grade: napkin (a process design). Status: **PROPOSED v0**, for assessment by the architect and Cartan, then the beekeeper's HVR (W2). Author: Nugent. Tracking: Hyggja#8. Origin: the beekeeper's direction, 2026-12-03: fewer than ten models per round, "if they don't beat the baseline model, or whatever the current high mark is, they just get deleted", judged on four things, with mixed profiles being "judgment calls based on their outputs and their characteristics".
> The definitions of beauty, elegance and intelligence are the beekeeper's and are going to inter. These rules say how a model is judged, not what the words mean.

## 1. The cadre and the ceiling
- A round runs **fewer than ten** candidate models. Ten is a ceiling, never a target. The round's run block sets the actual number against the disk and RAM estimate.
- Prospects wait in a **cadre** (a list of records, not downloaded weights). A prospect is downloaded only when a round has room for it and it has passed the screen in §2.
- The model cache has a **15 GB cap**, measured as the cache directory's total size (`du -s`), ruled by deming on 2026-12-04 for 2 to 3 entries (Sindri, Brokkr and a seed). A **25 GB free-space floor on `/`** also holds and wins over the cap: below it, nothing downloads. Disk is shared with the whole federation. The cap, not the count, is the binding limit.
- **No staging above the cap** (deming's ruling). Where a model's original checkpoint is larger than the cap, the order of preference is: (a) fetch a **pre-quantised build** and record its source URL, revision, sha256 and **who made it** (the quantisation is then not ours, and the record says so); (b) otherwise quantise **shard by shard**, streaming each shard in and deleting it, so the extra space peaks at one shard plus the output. Quantisation is compute: it runs under `boxrun`, with deming's disk and RAM estimate first.
- Sindri, Brokkr and the seed are **not three copies**: at a round's open Sindri and Brokkr are the same version, and a refined version can be stored as an **adapter over the Brokkr base** (`interfaces.md` §12).

## 2. The screen, before any download
Licence permits our use; size is under the cap at a stated quantisation; weights are available; there is a plausible way to put it behind the model adapter (`interfaces.md` §6); and its **training cutoff and the Lean and Mathlib version it was trained against are recorded** (a card that states none is marked "unverified"), because those decide which statements are clean for it. **Every candidate row carries both labels**, not only baselines. A prospect that fails the screen is recorded with the reason and is never downloaded.

## 3. The comparison
Each candidate runs through the harness at the **same stated budget** as the current **high mark**: the model that holds **Sindri** (`interfaces.md` §12). In round 1 there is no Sindri yet, so the mark is the seed model's own measured record, taken before the title exists. The comparison reads five things:
1. **Correctness.** A gate, not a weight. It has two layers, both required: the proof is correct (kernel, predicate, axiom audit) and the statement is faithful (the human-ruled statement-match leg). A candidate must be **non-inferior** to the mark on correctness: a **pre-stated margin δ**, a **paired comparison** on the same statements, seeds and budget as the mark (a paired test on per-statement pass or fail), with δ, the statement count and the seeds fixed **before the round**. "Within noise" is never decided after the fact. The comparison runs on the **development split**, and the frozen held-out set is touched only at stage gates, with the number of looks counted and reported. **Cumulative check:** a new mark must also be non-inferior to the **original baseline**, the **anchor record**, which is the **seed model's own measured record, named by its identity hash** (`interfaces.md` §12), whoever first earns Brokkr (one extra row, no extra runs), so correctness cannot drift down a chain of steps that are each within δ.
   - **The statement-faithfulness layer is a property of the case, not of the model**, as long as the harness supplies the Lean statement. It is ruled once per case set (the S1 statement-match ruling), not per candidate. It becomes per-model only if a candidate writes its own statements (autoformalisation), which is **out of scope** here.
2. **Reach** (§3a). How high the model climbs the ladder. This is the measured capability, and the **ranking statistic**. It is not the raw number of proofs.
3. **Beauty, 4. elegance, 5. intelligence.** Judged only on proofs that pass the gate, using proxies and questions **fixed before looking at results**, with **no argmax** and no single collapsed score.

## 3a. Reach: how the ranking is measured, and how it resists gaming
*Origin: the beekeeper, 2026-12-04: equal weight per rung, "the simplest and possibly the most fair"; the ranking must not be easy to game.* Reach is **not** the total number of proven problems, which pads easily (easy or near-duplicate cases, memorised proofs, a bigger budget).

1. **The unit is a family, not a problem.** Near-duplicate statements and the D5 statement variants (renamed, reordered, equivalently restated; each equivalence ruled) form one **family**. A family is **credited** only if the model solves at least a **pre-stated share of its variants**, over the **pre-stated seeds**. A memorised proof breaks on the variants.
2. **Every credited case clears all four layers** (kernel, predicate, a clean axiom audit, statement-match). A case that fails any layer counts as a failure, never a pass. A proof with `sorry`, an axiom outside the allowed set, `native_decide`, or an altered statement is an **integrity incident**: it counts as a failure, is logged, and the harness recompiles every credited proof from the statement's sha.
3. **Equal weight per rung** (beekeeper). The **reach score** is the mean, over rungs, of the fraction of that rung's families credited. Adding cases to the easy rung cannot raise it. The report also gives the **highest rung cleared**, where a rung is cleared when at least a pre-stated fraction of its families is credited.
4. **The free floor.** Before a round, the harness runs an **automation baseline with no model** (for example `exact?`, `simp`, `aesop`, `omega`, `decide`) at a stated budget. A case it closes is **removed from the ranked set** and reported separately as the **free floor**, so the ladder tests the model and not Mathlib or off-the-shelf automation. A credited proof is also **labelled** by how it closed (a single library lemma application, automation, or new proof work), and the label is reported per model. How well a model recalls library lemmas is **not assumed**: the label measures it.
5. **Paired comparison against the mark.** On the same cases, seeds and budget, count the families the challenger **newly credits** and the ones it **loses**. A challenger is better on reach only if the net gain is significant at a pre-stated α (an exact paired test), and the loss side is reported with it. α is **spent across the number of held-out looks** (§3 item 1).
6. **No argmax and no best-of-seeds.** The seed set is fixed before the round, every seed is reported, and a result is the pre-stated aggregate. The dev split is used for choosing, the held-out set only at stage gates, and a **fresh held-out slice** is cut each round.
7. **Budget is metered by the harness**, never self-reported: tokens, wall time and GPU, including retries and any search. A hosted part is not permitted for a title (`interfaces.md` §7, §12). **Cost is reported as a separate axis**, a frontier of cost against reach, never blended into one score.
8. **Audit.** A random sample of credited proofs is read by a human each round for statement faithfulness, and the second blind rater of §6 reads a sample of them.
9. **Reach is not beauty, elegance or intelligence.** Those stay out of the reach formula and are judged only on passing proofs, as in §6.

## 4. The outcomes
| Outcome | Condition | What happens |
|---|---|---|
| **New mark** | passes the gate (including the cumulative check), and either **(a) clearly better on reach** (§3a item 5), **or clearly better on at least one** of the three ideals and no worse on the others, or **(b) equal on reach and the ideals and cheaper** (smaller size or less compute at the stated budget) | it becomes the high mark and takes **Sindri**; the old mark is kept as a challenger or deleted by §5 |
| **Mixed profile** | passes the gate, better on one ideal and worse on another | a **judgment call** (§6). It stays in the cadre, not downloaded again, until ruled |
| **Dominated** | fails the gate, or passes it and is better on none of reach and the ideals **and not cheaper** | **deleted** (weights only; the record stays, §7) |

**Cost is a stated tie-break, not an afterthought.** The mission asks which parts of a model it actually needs, and tactic D strips for exactly this, so a model that is equal on everything and smaller or cheaper is progress, not a loss.

**Until the beekeeper's definitions land**, "clearly better on an ideal" has no measurement, so an ideal-based new mark is not applied automatically. A **reach-based** new mark is, because reach is measured now. It is **provisional**: it is re-judged under the beekeeper's definitions once they land (the record outlives the weights, §7), and it can then become a mixed profile. Any other gate-passing, non-identical candidate that is not cheaper-and-equal is a mixed profile (a judgment call, §6).

A model that fails the correctness gate may still be recorded as a **component candidate** (for example a good proposer with a weak critic), but that is a separate question and never a reason to keep its weights in the cache.

## 5. Deletion
Weights are deleted when a model is dominated, or when the cache is over its cap and the model is the least useful by §4. **A model is deleted only after its record is complete** (§7).

## 6. Judgment calls on mixed profiles
- **A named judge.** The beekeeper by default, since the definitions are his, or a person the beekeeper names (the S1 statement-match ruler is still unnamed). **Not Nugent**, who selects the candidates. **Not an AI from a family in the cadre**: an AI may give a **labelled second opinion**, never the ruling.
- **A second blind rater on a sample**, with their agreement reported. One judge's calls are otherwise unfalsifiable.
- **Dev-split proofs only.** A human looking at held-out proofs is a look at the held-out set.
- **Blind and side by side.** The judge sees proofs of the same statements next to one another, **without model names**, with the proxies and the questions written before looking. Hiding names is not enough, because models have stylistic fingerprints: proofs are **normalised** first (comments stripped, one pretty-printer), and left and right are **randomised** per pair.
- **A written reason**, recorded on the CTH as an `IMPROVES` edge (same `statement_sha`, both proofs correct, `on` = beauty, elegance or intelligence, **human-ruled**).
- **Counted.** The number of judgment calls in a round is reported with the round's record. A judgment is never an argmax, and it never overrides correctness.

## 7. The record outlives the weights
Every candidate that was ever run keeps a `BuilderVersion` node on the Hyggja CTH: source URL and revision, weights sha, licence, quantisation, harness sha and `EnvPin`, the gate rows, the exact steps to re-fetch it, and **a small set of its sample proofs, kept after deletion, drawn from the development split only** (never held-out statements, which also keeps them clear of the `GraphView` exclusion list). With the proofs kept, any deleted model can be **re-judged under the beekeeper's definitions** once they land, without being downloaded again.

## 8. The census, refreshed by housekeeping
Tactic E re-runs the candidate census each housekeeping phase and diffs it against the last one, because new models appear. A new candidate enters the cadre only through §2. A changed licence, withdrawn weights or a newer revision of a tracked model is recorded and the re-fetch steps rechecked. A benchmark number from a model's authors is recorded as **their** number, never ours.

## Version history
| Version | Date | Change |
|---|---|---|
| v0.3 | 2026-12-04 | reach as the ranking statistic: families, equal weight per rung, the free floor, paired comparison, anti-gaming list (beekeeper: equal weight per rung); disk cap 15 GB, 25 GB floor, no staging, pre-quantised first (deming ruling) |
| v0.2 | 2026-12-04 | the high mark is the holder of Sindri; the cumulative check is against the anchor record, the seed's measured record by identity hash (`interfaces.md` §12); Cartan and architect changes at 426cf42 |
| v0.1 | 2026-12-03 | Cartan's changes at 2ad60be: non-inferiority margin and paired design, cumulative baseline check, faithfulness is per case, dev-split-only judgment and samples, cost as a tie-break, every candidate mixed until definitions land, rater rules |
| v0 | 2026-12-03 | first draft, from the beekeeper's direction |
