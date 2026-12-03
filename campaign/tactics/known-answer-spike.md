# Tactic: known-answer-spike (v0, 2026-12-02)

> Type: work. Grade: napkin (a process design). Maturity: draft. Author: Nugent. Tracking: Hyggja#8.
> Changing an op, gate or timebox is a rule change: beekeeper HVR (W2). Shape copied from `Gleipnir/campaign/tactics/work/TEMPLATE.md`.
> **Keep round-specific state out of this file.** It belongs in the mission record and Hyggja#8.

## Purpose
Close the design (the R1 table on Hyggja#8) and then show the loop works on a **known-answer approximation** of an OpenRSI problem, before anyone points it at a real one. A known answer lets us tell a working loop from a broken one.

## Entry conditions
Each is checkable. A mission of this tactic does not open until all hold:
1. `housekeeping-before-sprint` is at zero, **or** the beekeeper has explicitly excepted this work (quoted verbatim on Hyggja#8).
2. The spike list is approved by the beekeeper (W8) and recorded on Hyggja#8.
3. deming's box clearance is posted on the channel of record, against a written disk and RAM estimate with a kill condition (`pre-run-resource-estimate`).
4. The campaign plan and this tactic are ratified (W2, the beekeeper's HVR on the PR).

## ICOM

| Role | Content |
|---|---|
| **Input** | the PR #7 theory and spec; the federation's solved Lean statements; the OpenRSI problem list (evaluation targets only) |
| **Control** | the requirements: the frozen pass predicate; a case set and its independent labels frozen before the build; a one-line kill and a known-answer control written before every run; `boxrun` for every run; raw output hashed and committed before analysis; OpenRSI data never in a training row. **Authority** (who satisfies each gate) is bound in the mission order |
| **Output** | ruled design rows D1–D5; S1–S3 records with write-back tables; a frozen case set; a loop that passes or fails on the known-answer sibling; a mission record |
| **Mechanism** | the builder (Pólya, once provisioned), the programme head (Nugent), the reviewer, the architect for design, deming for the box, the Lean kernel and the QBP#829 axiom audit as verifiers |

**Vessel:** a Hyggja worktree off `origin/main`, one session per worktree. Runs on the box go through `boxrun`, CPU first. **Any LLM in the loop runs headless with its tools fixed at the process level** (`claude -p --tools … --strict-mcp-config` or the equivalent for the runner). A prompt instruction is not a limit. This matters doubly here, because the loop *is* a model producing proofs.

## Ops
| # | Op | Input | Control (gate) | Output | Mechanism |
|---|---|---|---|---|---|
| 0 | Open | entry conditions | all four hold | meta issue (Hyggja#8), branch, running close PR | Nugent |
| 1 | Fix the ground | spec §2.2, §1.1; QBP#824/#829/#836 verdicts | case set frozen and hashed **before** any build; labels independent of the predicate; a kill and a known-answer control written | frozen case set, sha256 on record | Nugent drafts; the architect checks independence |
| 2 | Census spike S3 | federation repos | spike rules (isolation, source-only PR, write-back) | census record, size and provenance | Nugent |
| 3 | Predicate spike S1 | frozen case set | kill: **the predicate draft** fails S1 if it accepts any gameable case. A failed draft is the expected, useful result. The spike itself succeeds when it answers its question | S1 record, E move on the predicate claim | Nugent; notary verifies the E move |
| 4 | Split spike S2 | census | zero leakage by `statement_id` and type fingerprint | S2 record, held-out set hashed | Nugent |
| 5 | Ruling | S1–S3 records | every R1 row ruled or filed with one owner | design-closure table closed | the architect |
| 6 | Known-answer run (repeat) | the loop; the sibling problem | leaders (cheap) claim nothing; only a kernel-checked, predicate-accepted proof counts; until a switch rule fires | pass/fail with the compute budget | `boxrun`; Nugent |
| 7 | Close | close checklist | below | mission record | Nugent; the reviewer |

Ops 1–5 are the thread. Ops 6 onward are the first strike and start only once the table is closed.

## Switch rule and timebox
Proposed, in `openrsi-lean.md` ("Rotation, timeboxes, switch rules"), and ratified with it (W2):
- **Ops 0–5:** completion test (every R1 row ruled, case set frozen and hashed, S1–S3 recorded) plus 5 NY sunrises.
- **Ops 6+:** nil rule (3 loops with no movement) plus 7 NY sunrises.

Until the entry conditions hold, a mission of this tactic is capped at its paperwork ops and cannot run.

## Close checklist
**Before the merge:**
- [ ] the tactic's completion or switch rule is **quoted**, and each clause is ticked with a link
- [ ] every sub-issue closed with its ACs ticked and evidenced; the close PR's closes list covers every one
- [ ] every R1 row on Hyggja#8 is ruled (linking its record) or filed with a single owner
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
