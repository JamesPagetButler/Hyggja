# Tactic: known-answer-spike (v0, 2026-12-02)

> Type: work. Grade: napkin (a process design). Maturity: ratified (the beekeeper's merge of #9, confirmed 2026-12-06 on Hyggja#8). Author: Nugent. Tracking: Hyggja#8.
> Changing an op, gate or timebox is a rule change: beekeeper HVR (W2). Shape copied from `Gleipnir/campaign/tactics/work/TEMPLATE.md`.
> **Keep round-specific state out of this file.** It belongs in the mission record and Hyggja#8.

## Statement
Nugent and the spike director close the design (rows **D1–D6** on Hyggja#8, each **ruled or spike-answered**) with small spikes, S1 the pass predicate, S2 the frozen split, S3 the census, S5 the statement-variant generator (D5; proposed, owner Nugent), and the architect's ruling on D6, in order that a strike starts against a frozen, independent ground. The spike plan is `campaign/spikes/S1-S3-plan.md`.

## Purpose
Close the design (the R1 table on Hyggja#8) and then show the loop works on a **known-answer approximation** of an OpenRSI problem, before anyone points it at a real one. A known answer lets us tell a working loop from a broken one.

## Entry conditions
Each is checkable. **Conditions 1–4 gate the open** of a mission of this tactic. **Condition 5 gates the first spike run, not the open** (the beekeeper's words, below):
1. `housekeeping-before-sprint` is at zero, **or** the beekeeper has explicitly excepted this work (quoted verbatim on Hyggja#8).
2. The spike list is approved by the beekeeper (W8) and recorded on Hyggja#8.
3. deming's box clearance is posted on the channel of record, against a written disk and RAM estimate with a kill condition (`pre-run-resource-estimate`).
4. The campaign plan and this tactic are ratified (W2, the beekeeper's HVR on the PR).
5. **Gates the first spike run, which is op 2 (the census), not S1, and not the open:** basic CI is in place (Hyggja#22) before the first spike is run, not before setup (beekeeper, first-hand in Nugent's session, 2026-12-06: "Basic ci is reasonable,  but not required during setup, it should be in place before the first spike is run"). **Carve-out, bounded (accepted in writing by notary-implementor on Hyggja#25, 2026-12-06, as how he applies A8b; it does not amend inter#269):** on a **doc-only setup PR into `tactic/known-answer-spike`** only, the reviewer states `ci_green` N/A on the PR, citing this line and #22; notary never nils it, and his record reads "N/A, reviewer-nil'd" with outcome VERIFIED-WITH-CAVEAT. It **ends when basic CI (Hyggja#26, for #22) merges into the tactic branch**, and it **never applies to a PR that touches code or `.github/`**.

## ICOM

| Role | Content |
|---|---|
| **Input** | the PR #7 theory and spec; **seeds** (`interfaces.md`): `SeedProblem` (federation's solved Lean statements; the OpenRSI problem list as `eval-only`), `SeedModel` (first cycle: `BuilderVersion v0`; later cycles: strip's output), the previous cycle's failed rungs, and the `EnvPin` |
| **Control** | the requirements: the frozen pass predicate; a case set and its independent labels frozen before the build; a one-line kill and a known-answer control written before every run; `boxrun` for every run; raw output hashed and committed before analysis; OpenRSI data never in a training row. **Authority** (who satisfies each gate) is bound in the mission order |
| **Output** | design rows D1–D6, each ruled or spike-answered; S1–S3 records with write-back tables; a `FrozenCaseSet`; a loop that passes or fails on the known-answer sibling; a mission record |
| **Mechanism** | the builder (Pólya, once provisioned), the programme head (Nugent), the reviewer, the architect for design, deming for the box, the Lean kernel and the QBP#829 axiom audit as verifiers |

**Vessel:** a Hyggja worktree off `origin/main`, one session per worktree. Runs on the box go through `boxrun`, CPU first. **Any LLM in the loop runs headless with its tools fixed at the process level** (`claude -p --tools … --strict-mcp-config` or the equivalent for the runner). A prompt instruction is not a limit. This matters doubly here, because the loop *is* a model producing proofs.

## Ops
| # | Op | Input | Control (gate) | Output | Mechanism |
|---|---|---|---|---|---|
| 0 | Open | entry conditions | all four hold | meta issue (Hyggja#8), branch, running close PR | Nugent |
| 1 | Fix the ground | spec §2.2, §1.1; QBP#824/#829/#836 verdicts | case set frozen and hashed **before** any build; labels independent of the predicate; **the case set checks the Lean statement against the informal problem as well as the verdict** (a predicate must not accept a correct proof of the wrong theorem; the Xena Q1 check, as in QBP#830's trusted-statements comparator); a kill and a known-answer control written | frozen case set, sha256 on record | Pólya builds, Nugent reviews, the architect checks independence |
| 2 | Census spike S3 | federation repos | spike rules (isolation, source-only PR, write-back) | census record, size and provenance | Nugent |
| 3 | Predicate spike S1 (runs after op 4) | frozen case set, with a passing `disjointness` record (`harness/cases/SCHEMA.md` §1) | kill: **the predicate draft** fails S1 if it accepts any gameable case. A failed draft is the expected, useful result. The spike itself succeeds when it answers its question | S1 record, E move on the predicate claim | Nugent; notary verifies the E move |
| 4 | Split spike S2 | census | zero leakage by `statement_id` and type fingerprint | S2 record, held-out set hashed | Nugent |
| 4a | Variant spike S5 (D5) | census | every generated variant kernel-proved equivalent; no model in the loop (`campaign/spikes/S5-variants.md`) | S5 record | Nugent |
| 5 | Ruling | S1–S3 and S5 records; the D6 ruling | **every R1 row D1–D6 ruled or spike-answered** (forging §2; "filed with one owner" applies only to spike write-back rows, never to an R1 row) | design-closure table closed | the architect |
| 5a | Judging pipeline (`campaign/judging-pipeline.md` §6) | the beekeeper's three definitions; the scorer and rules engine (Pólya); the frozen judge prompt (architect, Cartan) | scorer control, gate control (`junk_cheat`), judge exam run twice with the same outcomes; kill: the judge moves a candidate away from caution or reads a masked name | scorer, engine and judge prompt frozen with shas; exam record | Pólya builds, Nugent specifies, the architect and Cartan review; deming clears the box. **Must be frozen before op 6** |
| 6 | Known-answer run (repeat) | the loop; the sibling problem | leaders (cheap) claim nothing; only a kernel-checked, predicate-accepted proof counts; until a switch rule fires | pass/fail with the compute budget | `boxrun`; Nugent |
| 7 | Close | close checklist | below | mission record | Nugent; the reviewer |

**Order (architect, design read A1):** op 4 (S2) runs **before** op 3 (S1), because `SCHEMA.md` §1 makes a predicate set unusable for S1 until `disjointness` passes against the evaluation split that S2 cuts. So, after op 1, the order is 2, 4, 4a, 3. Ops 1–5 are the thread. Ops 6 onward are the first strike and start only once the table is closed. **The builder's first slice is op 1, fixing the ground** (architect, live-test seq 6843, and Cartan, seq 6837): the frozen, independently labelled case set *is* the executable spec, so it comes before the harness, and the harness is the strike that lands against it.

## Lock-scope AC (§4 of the forging doc), as ruled
At least one assertion crosses the external interface against an independent reference: known-good and known-gameable proofs through the predicate, labelled from outside it (QBP#824/#829/#836 verdicts, the axiom audit or comparator, or human ruling), frozen before the build. **The interface locked is the statement as well as the verdict** (architect, seq 6843). Each test family's reference is written from classical sources (Thomson small-N published minima, the two-state and unicyclic thermodynamic uncertainty relation after Barato–Seifert, the textbook finite-dimensional adiabatic theorem) and frozen before the build.

## Branches, merges and HVR (Cartan, seq 6837; open decisions for the beekeeper)
- **Tactic branches with one batched HVR,** and Gleipnir's §1.7 / A10c rebase rule, from the start, so per-merge HVR does not become the bottleneck once a builder exists.
- **Merge lane settled before the first build PR:** a reviewer approves and notary executes, with the beekeeper keeping HVR on theory, spec, predicate and close PRs. Until it is ruled, every merge waits on the beekeeper.
- **Citations:** reuse Gleipnir's citation validator for Hyggja's map, and cite the statement that carries the claim.

## Run block (one per run; deming's nine items, live-test seq 6840)
Goes in the mission order or the spike pre-registration. deming clears a complete block in one reply; anything missing is a fix round.
1. **Command** exactly as it runs: `boxrun [--gpu] --wait --priority P2 --mem-mb N --timeout S --label <name> -- bwrap-builder.sh …` (`builder-harness` for any builder-agent step).
2. **RAM upper bound** with the arithmetic. For Lean, per-module peak. Until Nidavellir#180 lands, boxrun's `--mem-mb` counts mmap'd Mathlib `.olean` pages.
3. **Disk upper bound:** outputs, logs, caches, any `.lake`. Never byte-copy Mathlib. Over 50% of free disk needs an explicit kill condition.
4. **Kill conditions:** `--timeout`, the `--mem-mb` cap, an iteration or seed bound, a stop rule.
5. **Threads:** 1 by default, `--threads 2` at most. GPU leaders: batch size, fp32.
6. **IO:** expected write volume; start only when IO PSI `full avg60` is below 15, with `--wait`.
7. **Concurrency:** one run at a time through the lease.
8. **Data rule:** name the paths read and written; OpenRSI is evaluation-only.
9. **Record:** where the run record and burst log go, and the sha256 of the frozen plan.

## Switch rule and timebox
Proposed, in `openrsi-lean.md` ("Rotation, timeboxes, switch rules"), and ratified with it (W2):
- **Ops 0–5:** completion test (every R1 row ruled, case set frozen and hashed, S1–S3 recorded) plus 5 NY sunrises.
- **Ops 6+:** nil rule (3 loops with no movement) plus 7 NY sunrises.

Until the entry conditions hold, a mission of this tactic is capped at its paperwork ops and cannot run.

## Close checklist
**Before the merge:**
- [ ] the tactic's completion or switch rule is **quoted**, and each clause is ticked with a link
- [ ] every sub-issue closed with its ACs ticked and evidenced; the close PR's closes list covers every one
- [ ] every R1 row D1–D6 on Hyggja#8 is ruled or spike-answered, linking its record (a write-back row may instead be filed with a single owner, an R1 row may not)
- [ ] every spike write-back row is merged, or filed with a single owner
- [ ] mission record written in `campaign/missions/<folder>/README.md`, with its lessons
- [ ] lessons sorted: tactic revision PR / best-practices PR / inter issue
- [ ] every seat box on the close PR ticked **with a link to the evidence**, then the beekeeper's HVR and Merge authorized (first-hand). Hyggja is not on the AC9 list, so merge stays with the beekeeper

**After the merge:**
- [ ] `main` CI green at the merge commit
- [ ] campaign log updated

## Lessons (dated, cited)
- 2026-12-02: Cartan's round-1 lessons apply from the start. Quote the close rule and tick every clause with a link. Rebase rather than merge to sync a branch. Enforce agent limits at the process level. Cite the statement that carries a claim. Source: live-test seq 6827.

## Version history
| Version | Date | Change |
|---|---|---|
| v0 | 2026-12-02 | first draft |
| v0.1 | 2026-12-06 | maturity ratified; entry condition 5 (basic CI before the first spike run, gating op 2) |
| v0.3 | 2026-12-06 | op 5a (judging pipeline) added, frozen before op 6; run end-to-end by a round meta issue and PR the beekeeper merges |
| v0.2 | 2026-12-06 | op order 2, 4, 4a, 3 (S2 before S1: the disjointness dependency); op 4a (S5) added; op 1 owner is the builder (architect design read A1, A3, A5) |
