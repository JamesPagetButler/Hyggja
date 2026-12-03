# Judgment rules: which models stay, and how mixed profiles are decided (openrsi-lean)

> Grade: napkin (a process design). Status: **PROPOSED v0**, for assessment by the architect and Cartan, then the beekeeper's HVR (W2). Author: Nugent. Tracking: Hyggja#8. Origin: the beekeeper's direction, 2026-12-03: fewer than ten models per round, "if they don't beat the baseline model, or whatever the current high mark is, they just get deleted", judged on four things, with mixed profiles being "judgment calls based on their outputs and their characteristics".
> The definitions of beauty, elegance and intelligence are the beekeeper's and are going to inter. These rules say how a model is judged, not what the words mean.

## 1. The cadre and the ceiling
- A round runs **fewer than ten** candidate models. Ten is a ceiling, never a target. The round's run block sets the actual number against the disk and RAM estimate.
- Prospects wait in a **cadre** (a list of records, not downloaded weights). A prospect is downloaded only when a round has room for it and it has passed the screen in §2.
- The model cache has a disk cap set with deming (proposed: about 15 GB, against 44 GB free on a disk the whole federation shares). The cap, not the count, is the binding limit.

## 2. The screen, before any download
Licence permits our use; size is under the cap at a stated quantisation; weights are available; there is a plausible way to put it behind the model adapter (`interfaces.md` §6). A prospect that fails the screen is recorded with the reason and is never downloaded.

## 3. The comparison
Each candidate runs through the harness at the **same stated budget** as the current **high mark** (the baseline at first, then the best model so far). The comparison reads four things:
1. **Correctness.** A gate, not a weight. It has two layers, both required: the proof is correct (kernel, predicate, axiom audit) and the statement is faithful (the human-ruled statement-match leg). A candidate must match the mark's correctness at the same budget, **no worse within noise**, with the number of looks counted and reported (the development split is used for selection, the frozen held-out set only at stage gates).
2. **Beauty, 3. elegance, 4. intelligence.** Judged only on proofs that pass the gate, using proxies and questions **fixed before looking at results**, with **no argmax** and no single collapsed score.

## 4. The outcomes
| Outcome | Condition | What happens |
|---|---|---|
| **New mark** | passes the gate, **clearly better on at least one** of the three ideals and **no worse on the others** | it becomes the high mark; the old mark is kept as a challenger or deleted by §5 |
| **Mixed profile** | passes the gate, better on one ideal and worse on another | a **judgment call** (§6). It stays in the cadre, not downloaded again, until ruled |
| **Dominated** | fails the gate, or passes it and is better on none | **deleted** (weights only; the record stays, §7) |

A model that fails the correctness gate may still be recorded as a **component candidate** (for example a good proposer with a weak critic), but that is a separate question and never a reason to keep its weights in the cache.

## 5. Deletion
Weights are deleted when a model is dominated, or when the cache is over its cap and the model is the least useful by §4. **A model is deleted only after its record is complete** (§7).

## 6. Judgment calls on mixed profiles
- **A named judge.** The beekeeper, or a person the beekeeper names (the S1 statement-match ruler is still unnamed). Nugent does not judge, because Nugent selects the candidates.
- **Blind and side by side.** The judge sees proofs of the same statements next to one another, **without model names**, with the proxies and the questions written before looking.
- **A written reason**, recorded on the CTH as an `IMPROVES` edge (same `statement_sha`, both proofs correct, `on` = beauty, elegance or intelligence, **human-ruled**).
- **Counted.** The number of judgment calls in a round is reported with the round's record. A judgment is never an argmax, and it never overrides correctness.

## 7. The record outlives the weights
Every candidate that was ever run keeps a `BuilderVersion` node on the Hyggja CTH: source URL and revision, weights sha, licence, quantisation, harness sha and `EnvPin`, the gate rows, the exact steps to re-fetch it, and **a small set of its sample proofs, kept after deletion**. With the proofs kept, any deleted model can be **re-judged under the beekeeper's definitions** once they land, without being downloaded again.

## 8. The census, refreshed by housekeeping
Tactic E re-runs the candidate census each housekeeping phase and diffs it against the last one, because new models appear. A new candidate enters the cadre only through §2. A changed licence, withdrawn weights or a newer revision of a tracked model is recorded and the re-fetch steps rechecked. A benchmark number from a model's authors is recorded as **their** number, never ours.

## Version history
| Version | Date | Change |
|---|---|---|
| v0 | 2026-12-03 | first draft, from the beekeeper's direction |
