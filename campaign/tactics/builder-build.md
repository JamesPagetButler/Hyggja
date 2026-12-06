# Tactic: builder-build (v0, 2026-12-02)

> Type: work. Grade: napkin (a process design). Maturity: **draft** (a refined statement; not yet field-tested). Author: Nugent. Tracking: Hyggja#8.
> Changing an op, gate or timebox is a rule change: beekeeper HVR (W2). Shape: `Gleipnir/campaign/tactics/work/TEMPLATE.md`. Keep round-specific state in the mission record.

## Statement
Pólya builds and refines the builder in a chain of **strikes**, each landing only when its executable specification is green and the three-row gate holds, in order that every change to the builder is a **measured gain**, not a hope.

## Purpose
This is the second job: to *build and refine* the builder agent, not just to use it. A strike here is one retained increment of the builder: the harness, the predicate, a baseline, a refinement step.

## Entry conditions
1. Tactic A's design-closure table (Hyggja#8) is closed: every R1 row ruled or spike-answered, the executable spec written (the frozen, independently labelled case set), the lock-scope AC present.
2. The first strike's run block is cleared by deming (nine items, live-test seq 6840).
3. The merge lane is settled (Cartan: before the first build PR), **with the beekeeper's ruling linked on Hyggja#8** as the evidence. Until a link exists, this condition is unmet. Describing the lane is not enough.

## ICOM
| Role | Content |
|---|---|
| **Input** | the `FrozenCaseSet`; the PR #7 theory and spec; the federation's solved Lean statements and the ladder rungs we author (`training-eligible` `SeedProblem`s; `eval-only` never); a `SeedModel` (a known-good small open model, as `BuilderVersion v0`); the `EnvPin`; the `GraphView` spec |
| **Control** | the **three-row gate** (held-out pass rate, measured **on the development split at each step and on the frozen held-out set only at the stage gates E1 to E4, with looks counted**; retention on the base model's already-solved set; restated-statement robustness with a kernel-checked equivalence proof); the pass predicate (type fingerprint, axiom audit, sandboxed proof-body-only check, and the Lean statement matched to the informal problem); OpenRSI data never in a training row; every run through `boxrun` with its run block |
| **Output** | a harness that lands against the executable spec; a `BaselineRecord`; each refinement as a `StepRecord`: an edit plus an **eval record** (architect's weight-space ruling: a diff alone is not enough); each landed step a new **`BuilderVersion`**; the model adapter and the `GraphView` versions it lands; a mission record |
| **Mechanism** | Pólya (builder); the reviewer; the architect for design; deming for the box; the Lean kernel and the QBP#829 axiom audit as verifiers |

**Vessel:** Pólya's worktree off `origin/main`. Any model in the loop runs headless with tools fixed at the process level.

## Ops
| # | Op | Gate | Output |
|---|---|---|---|
| 0 | Open | entry conditions | meta issue, branch, close PR |
| 1 | **Land the harness (strike 1)** | the harness passes every case in the frozen set and the known-answer control, and **fails** the kill (a gameable case the predicate wrongly accepts) when one is injected | harness merged, the case set stays in CI as a regression guard |
| 2 | **Baseline (strike 2)** | an open Lean prover at the 7 to 8 billion scale (**D6 shortlist, ruled by the architect on Hyggja#8:** Goedel-Prover-V2-8B primary, Kimina-Prover-Distill-8B alternate; Leanstral 1.5, OpenProver and DeepSeek-Prover-V2-7B excluded, with reasons on Hyggja#8; the **final pick comes from the S4 screen plus a compile probe at our Lean pin**, since Goedel's card targets Lean 4.9, far behind our pin; fit check on the box's 16 GB; an 8B model at fp16 is about 16 GB, so plan to quantise, and record the quantisation in the baseline record) run through the harness at a stated budget, three rows measured; general ternary models are a separate experiment under tactic D | baseline record: per-statement pass rate, per-failure Lean error class |
| 3 | **Refine, cheapest first (strikes 3+, repeat)** | each step lands only if the pass rate on the **development split** improves **and** retention and robustness do not regress (the frozen held-out set is touched only at stage gates, with the number of looks counted and reported; `interfaces.md` §5) | a step record: what changed, the eval record, the budget, **and the number of development-split looks so far** (so a later round can tell when the dev split needs refreshing). Order of steps: verifier-guided search and reranking; retrieval of proven premises; prompt and curriculum changes; then weight changes |
| 4 | Close | close checklist | mission record |

**Weight changes are last, and hardware-gated.** Heavy training is Walk-gated (GPU/ROCm, box stability). Until then, ops 3's first steps are inference-time (search, reranking, retrieval), which is also the cheapest and most elegant route and fits a tiny budget. Any weight step needs deming's clearance and, if off-box, the beekeeper's approval of the spend. A pass-rate-filtered curriculum (train on statements solved sometimes, not always, never trivial or impossible) applies when training starts.

**A repeating op** (3) exits on a switch rule below.

**Staged build (polya item 9).** Round 1 needs only the seed's four absolute layers and the minimum credited-pass count (`interfaces.md` §12). The reach test (families, Holm correction, stratified permutation, the classifier) is **round-2 readiness under tactic E**, built when a challenger exists, not a gate on the strike-1 harness.

## Switch rule and timebox
Proposed, ratified with the plan: a **nil rule** (3 loops with no gain on any gate row) plus **7 NY sunrises** per strike mission. A mission may close early when its strike lands.

## Close checklist
**Before the merge:**
- [ ] the tactic's completion or switch rule is **quoted**, and each clause is ticked with a link
- [ ] every sub-issue closed with ACs ticked and evidenced; the close PR's closes list covers every one
- [ ] the strike's executable specification is green in CI at the merge commit (not just the build)
- [ ] a strike-retro comment is posted on the sprint's weave issue (forging doc R7) or its Hyggja equivalent
- [ ] mission record written with lessons sorted: tactic revision PR / best-practices PR / inter issue
- [ ] every seat box on the close PR ticked **with a link to the evidence**, then the beekeeper's HVR and Merge authorized

**After the merge:** `main` CI green; campaign log updated.

## Lessons (dated, cited)
- 2026-12-02: a strike is not done when its build merges. It is done when its executable spec is green (forging doc, governing principle 2).

## Version history
| Version | Date | Change |
|---|---|---|
| v0 | 2026-12-02 | first draft |
