# openrsi-lean-MO-01 (DRAFT, NOT ISSUED)

> **Not issued.** A mission order is issued on its meta issue (Hyggja#8) after the beekeeper ratifies the campaign plan and tactic (W2; done, his merge of #9, confirmed on Hyggja#8, 2026-12-06). **Refreshed 2026-12-06 for Red Team before issue; still not issued.** The meta-issue comment is the authoritative text. This file is a draft for Red Team review. It carries no authority and cannot be acted on. Format: `Gleipnir/campaign/orders.md` §3.

```
MISSION ORDER openrsi-lean-MO-01     date: set on issue · issued by Nugent (A1) · under: openrsi-lean v0 (ratified)
Tactic: known-answer-spike v0         Timebox: ops 0–5, 5 NY sunrises from the open (proposed, ratified with the plan)
```

**1. Situation**
- **The problem:** the design is the map in PR #7. Hyggja#8 holds the R1 table. Each row's current state lives there, not here (D4 ruled at PR #7 §I4 `bf18205`; D6's baseline prover shortlisted by the architect, 2026-12-03 ([#8 comment](https://github.com/JamesPagetButler/Hyggja/issues/8#issuecomment-7388543714)); D1–D3 and D5 are spike-assigned, S1–S3 and S5).
- **The opposition:** the verifier can be gamed (QBP#824/#829/#836 history). The frozen split can leak. Frontier compute dwarfs ours.
- **Friendly forces:** qbp-architecture (design), deming (box), notary (E moves), Cartan (offered Red Team), the `lean-prover` agent's issue history as a data source (inter#319 adoption stays held).
- **Terrain:** the `housekeeping-before-sprint` gate is excepted for this work by the beekeeper (quoted on Hyggja#8). Box-safety rules unchanged, every run through `boxrun`.
- **Assumptions:** the housekeeping exception above holds. If the beekeeper withdraws it, this mission stays paperwork.

**2. Mission:** Nugent closes the R1 design-closure table on Hyggja#8 by the timebox, in order that a strike on the known-answer sibling starts against a frozen, independent ground.

**3. Execution**
- **Intent:** every design decision ruled or spike-answered; the case set frozen and hashed before any build; the verifier shown, not claimed, to reject gameable proofs. Success = table closed and ops 1–5 of the tactic met.
- **Concept:** tactic `known-answer-spike` v0. The route is suggested, not binding.
- **Tasks, by role:** programme head = Nugent. Builder = Pólya (provisioned, A2b). Merges into `tactic/known-answer-spike` = notary-implementor (A8b); Nugent reviews and holds no merge right. Process-docs reviewer = Cartan. Build-PR reviewer = qbp-architecture, never the author. Design = qbp-architecture. Box = deming. E-move verification = notary.
- **Coordinating instructions:**
  - timebox and switch rule: the tactic's, proposed in the plan: completion test plus 5 NY sunrises for ops 0–5, ratified with it (W2);
  - decision points, the beekeeper's: the spike-list approval (W8), the housekeeping exception, **the labelling ruler for the statement-match leg (named with the director) and the offline backup of the held-out store**;
  - expected outcome, stated in advance: S1 will find at least one gameable case the first predicate draft accepts (the QBP history says it will). That is a result, not a failure;
  - limits: no run before the entry conditions hold; OpenRSI data never in a training row; every kill ruling goes to the beekeeper (no ceiling set);
  - information requirements: `authority.md` §6.

**4. Sustainment**
- **Box:** no run planned in this mission until the entry conditions hold. First runs are CPU only (Lean kernel checks, hashing). The written disk and RAM estimate, with a kill condition, goes to deming before any run, including Mathlib `.olean` memory.
- **Budgets:** no GPU, no Gemini rounds, no spend.
- **Dependencies:** the beekeeper's HVR on the campaign plan and tactic (done); PR #7 merged as the map (done); the spike-list approval, a **conditional go** (2026-12-04) whose condition, the judgment rules, merged in #14, and which is **not a run-go**; deming's box clearance; basic CI (Hyggja#22) before op 2, the first spike run (beekeeper, 2026-12-06); **the replay tool pinned** (`leanchecker` ships in the pinned Lean toolchain (version in `env_pin`), so nothing is installed; Hyggja#33, architect ruling seq 7490; Thompson vet approved under controls by deming, seq 7497); the Mathlib read-only mount at the federation pin (deming, seq 7083).

**5. Command and signal**
- **Authority:** A1, A2, A5–A7 from `authority.md` §3, with their limits, and A8b for notary's merges into the tactic branch (A8b is in force since #17 merged at `b1db245`; the register row's stale "PROPOSED" label is corrected in #23). Withheld: W1–W8 as held in §2. **This register's A9** (running a spike; not Gleipnir's A9, which is change orders) is not granted.
- **Channel of record:** live-test and Hyggja#8; meta issue Hyggja#18; tactic branch `tactic/known-answer-spike`; running close PR Hyggja#24 (draft).
- **Escalation and succession:** `authority.md` §5.
- **Acknowledgements required from:** qbp-architecture, deming, notary-implementor, Pólya, and Cartan (process-docs reviewer).
