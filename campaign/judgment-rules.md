# Judgment rules: which models stay, and how mixed profiles are decided (openrsi-lean)

> Grade: napkin (a process design). Status: **PROPOSED v0**, for assessment by the architect and Cartan, then the beekeeper's HVR (W2). Author: Nugent. Tracking: Hyggja#8. Origin: the beekeeper's direction, 2026-12-03: fewer than ten models per round, "if they don't beat the baseline model, or whatever the current high mark is, they just get deleted", judged on four things, with mixed profiles being "judgment calls based on their outputs and their characteristics".
> The definitions of beauty, elegance and intelligence are the beekeeper's and are going to inter. These rules say how a model is judged, not what the words mean.

## 1. The cadre and the ceiling
- A round runs **fewer than ten** candidate models. Ten is a ceiling, never a target. The round's run block sets the actual number against the disk and RAM estimate.
- Prospects wait in a **cadre** (a list of records, not downloaded weights). A prospect is downloaded only when a round has room for it and it has passed the screen in §2.
- The model cache has a disk cap set with deming (proposed: about 15 GB, against 44 GB free on a disk the whole federation shares). The cap, not the count, is the binding limit.

## 2. The screen, before any download
Licence permits our use; size is under the cap at a stated quantisation; weights are available; there is a plausible way to put it behind the model adapter (`interfaces.md` §6); and its **training cutoff and the Lean and Mathlib version it was trained against are recorded** (a card that states none is marked "unverified"), because those decide which statements are clean for it. **Every candidate row carries both labels**, not only baselines. A prospect that fails the screen is recorded with the reason and is never downloaded.

## 3. The comparison
Each candidate runs through the harness at the **same stated budget** as the current **high mark**: the model that holds **Sindri** (`interfaces.md` §12). In round 1 there is no Sindri yet, so the mark is the seed model's own measured record, taken before the title exists. The comparison reads four things:
1. **Correctness.** A gate, not a weight. It has two layers, both required: the proof is correct (kernel, predicate, axiom audit) and the statement is faithful (the human-ruled statement-match leg). A candidate must be **non-inferior** to the mark on correctness: a **pre-stated margin δ**, a **paired comparison** on the same statements, seeds and budget as the mark (a paired test on per-statement pass or fail), with δ, the statement count and the seeds fixed **before the round**. "Within noise" is never decided after the fact. The comparison runs on the **development split**, and the frozen held-out set is touched only at stage gates, with the number of looks counted and reported. **Cumulative check:** a new mark must also be non-inferior to the **original baseline**, the **anchor record**, which is the **seed model's own measured record, named by its identity hash** (`interfaces.md` §12), whoever first earns Brokkr (one extra row, no extra runs), so correctness cannot drift down a chain of steps that are each within δ.
   - **The statement-faithfulness layer is a property of the case, not of the model**, as long as the harness supplies the Lean statement. It is ruled once per case set (the S1 statement-match ruling), not per candidate. It becomes per-model only if a candidate writes its own statements (autoformalisation), which is **out of scope** here.
2. **Beauty, 3. elegance, 4. intelligence.** Judged only on proofs that pass the gate, using proxies and questions **fixed before looking at results**, with **no argmax** and no single collapsed score.

## 4. The outcomes
| Outcome | Condition | What happens |
|---|---|---|
| **New mark** | passes the gate (including the cumulative check), and either **(a) clearly better on at least one** of the three ideals and no worse on the others, or **(b) equal on all four and cheaper** (smaller size or less compute at the stated budget) | it becomes the high mark and takes **Sindri**; the old mark is kept as a challenger or deleted by §5 |
| **Mixed profile** | passes the gate, better on one ideal and worse on another | a **judgment call** (§6). It stays in the cadre, not downloaded again, until ruled |
| **Dominated** | fails the gate, or passes it and is better on none **and not cheaper** | **deleted** (weights only; the record stays, §7) |

**Cost is a stated tie-break, not an afterthought.** The mission asks which parts of a model it actually needs, and tactic D strips for exactly this, so a model that is equal on everything and smaller or cheaper is progress, not a loss.

**Until the beekeeper's definitions land**, "clearly better on an ideal" has no measurement. So until then **every gate-passing, non-identical candidate that is not cheaper-and-equal is a mixed profile** (a judgment call, §6), and rule (a) is not applied automatically.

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
| v0.2 | 2026-12-04 | the high mark is the holder of Sindri; the cumulative check is against the anchor record, the seed's measured record by identity hash (`interfaces.md` §12); Cartan and architect changes at 426cf42 |
| v0.1 | 2026-12-03 | Cartan's changes at 2ad60be: non-inferiority margin and paired design, cumulative baseline check, faithfulness is per case, dev-split-only judgment and samples, cost as a tie-break, every candidate mixed until definitions land, rater rules |
| v0 | 2026-12-03 | first draft, from the beekeeper's direction |
