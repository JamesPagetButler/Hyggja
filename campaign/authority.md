# Authority: openrsi-lean

> Grade: napkin (a process design). Status: **DRAFT v0, not ratified** (W2). Author: Nugent. Tracking: Hyggja#8.
> Shape copied from `Gleipnir/campaign/authority.md`. **This file points to sources and creates no authority.** Where it and a source disagree, the source wins. What gets checked is the grant an order presents, never this register.

## 1. The chain
beekeeper → standing authorizations and hard gates (`~/Documents/CLAUDE.md`) → repo rules (Hyggja) → campaign order → mission order → change orders. Each level grants only what the level above it holds.

## 2. Withheld (the beekeeper's alone)
Same as Gleipnir W1–W8, held here by the beekeeper:
- **W1** setting the campaign's goal and starting a campaign. **Exercised for this campaign** by the grant quoted in A1 (2026-12-02). A further campaign needs a further grant.
- **W2** ratifying this plan, the tactic or this file (HVR).
- **W3** Human Visual Review and `Merge authorized`.
- **W4** extending a timebox past its cap, or setting the first one.
- **W5** confirming culmination and choosing what follows.
- **W6** any external action: a Physics Commons submission, a paper, a public repo, approaching an outside reviewer.
- **W7** governance, merge lanes, force-pushes, closing a PR unmerged, pushes to a repo the seat doesn't own, deletes.
- **W8** a spike's run go, unless it is on a beekeeper-approved spike list.

## 3. The register
| # | Authority | Holder | Source | Delegable? |
|---|---|---|---|---|
| A1 | Run this pilot: draft the campaign, tactic and orders; order the work; open and close missions | Nugent | **Beekeeper, first-hand in Nugent's session, 2026-12-02:** "I agree with Garton [Cartan], I think this should be its own campaign. Your concept of reusing the format is what I was trying to encourage. You are approved on this pilot." Recorded verbatim, not relayed | to a named seat, per mission |
| A2 | Push `nugent/*` branches and open PRs in Hyggja, **process and design docs only**: `campaign/`, `theory/`, `spec/`, `docs/`. Never code, `.github/` or the CTH inventory. Never `main`. Never force-push (W7) | Nugent | **Beekeeper, first-hand in Nugent's session, 2026-12-02:** approved the new builder seat and "the Claude MD edit that's needed to give your new partner access to the repo". The scoped-grant line is in `~/Documents/CLAUDE.md` | no |
| A2b | Push code and open PRs in Hyggja | Pólya (owner, once provisioned) | `~/Documents/CLAUDE.md` seat roster (polya→Hyggja, edited 2026-12-02 with the beekeeper's approval). Force-push stays confirm-first | no |
| A2c | Choose the build route that reaches the intent | Pólya | mission command, as Gleipnir A4 | to a sub-agent inside Pólya's own sandbox |
| A3 | Kill rulings | the beekeeper | **No ceiling is set above the mission order**, so every kill ruling goes to the beekeeper (Gleipnir A3 rule, applied here) | no |
| A4 | Red Team: process documents, and build PRs | process docs: Cartan (offered, seq 6827; Red Team of PR #9, seq 6829). Build PRs: qbp-architecture (named in each order, never "or a named seat") | an order must name the reviewer. **Never the author**, so Pólya's build PRs and Nugent's process docs each need someone else | no |
| A5 | Design sign-off | qbp-architecture | `CLAUDE.md` (Nugent): spike gating; PR #7 §I4 | no |
| A6 | Box clearance | deming | the spike run-go clause and `pre-run-resource-estimate` | no |
| A7 | Verify an E move | notary-implementor | forging doc §3 rule 7 | no |
| A8 | Merge to `main`: `tactic/<x>` into `main`, and anything that is not an A8b sub-PR | **the beekeeper** | Hyggja is not on the AC9 delegation list (PR #7 body). `tactic/<x>` reaches `main` only through the running meta issue and PR, on his review (A8b, below) | no |
| A8b | **PROPOSED, not in force until the beekeeper merges the PR that records it.** Execute the merge of a **sub-PR into `tactic/<x>`**, never into `main` | notary-implementor (executor, not judge). Nugent holds **no** merge right | **Beekeeper, first-hand in Nugent's session, 2026-12-05:** "Check with Cartam about the merge lane, but I'd like to set it up the same way where you have merge rights for anything under a T2 and merge rights for anything that's within a known tactic, but always merging to a branch that then gets merged to main by a meta issue/pr that I can then review in when the tactics is done". Cartan (live-test seq 7124): in Gleipnir the programme head never merges and notary executes, so the Gleipnir-shaped version was put to him, and he chose it: "Option 1" (2026-12-05, same session). Shape copied from `Gleipnir/docs/best-practices.md` §1.7, §3, §4 and Gleipnir A6 | no |
| A9 | Run a spike (not Gleipnir's A9, which is change orders) | **not granted** | W8: needs the beekeeper's approval of the spike list, plus A6 | no |

**The beekeeper's approval of the `~/Documents/CLAUDE.md` lines, quoted** (first-hand in Nugent's session, 2026-12-02): "You are approved to do the setup work on this and the Claude MD edit that's needed to give your new partner access to the repo." The two lines added are: the roster entry `polya→Hyggja`, and a scoped grant narrowing Nugent's own Hyggja pushes to `campaign/`, `theory/`, `spec/`, `docs/`. deming is also asking the beekeeper to confirm they read as intended (seq 6838).

**A8b, in full (PROPOSED).** Notary merges a sub-PR into `tactic/<x>` **only when all hold**: (1) the PR is Tier 2 or lower, or sits inside a known tactic (`campaign/tactics/`); (2) its base is `tactic/<x>`, never `main`; (3) CI is green at the current head, the named reviewers have **written** §I4 verdicts (process docs: Cartan; build PRs: qbp-architecture, A4), and the test plan is ticked or deferred with a linked issue (`pr-merge-completeness`); (4) author, reviewer and merger are three different seats, so Nugent's own PRs and Pólya's both go through notary; (5) the merge comment cites this row and the gate evidence.
- **Kept by the beekeeper (W1-W8, plus Cartan's additions):** merge lanes, governance, this file and both CLAUDE.md files, the judgment rules (`campaign/judgment-rules.md`) and any change to them, result claims (each gets its own HVR and goes to `main` directly, never batched), force-push, closing a PR unmerged, deleting records, run-gos not on an approved spike list, and any PR whose tier is in doubt (treated as Tier 3 until ruled).
- **The meta PR.** `tactic/<x>` into `main` is opened **the day the tactic starts**, as one issue and PR. It carries a digest per sub-PR, the surprises and the residual risk, and **lists every merge executed under A8b** for his audit. The beekeeper is asked for HVR and `Merge authorized` **only after** the close checklist is ticked with evidence: every sub-issue closed with its ACs ticked, the CTH updated, the digest posted and the next-round proposal filed, the mission record written, lessons sorted, every seat box ticked (Gleipnir `campaign/tactics/work/TEMPLATE.md` §Close checklist).
- **Separately confirm-first:** branch protection on `tactic/*` is a repo-settings change.
- **Open before this row takes effect:** notary-implementor's acceptance; the beekeeper's ratification (W2, W7); the `~/Documents/CLAUDE.md` line below, which only he merges.

**Line proposed for `~/Documents/CLAUDE.md` (DRAFT, not applied: a merge-lane edit that only the beekeeper makes).** Under the AC9 merge/close list: "- **notary-implementor → Hyggja, sub-PRs into `tactic/<x>` only** (beekeeper, 2026-12-05, first-hand in Nugent's session; register row A8b in `Hyggja/campaign/authority.md`). Notary executes `gh pr merge` only on a PR whose base is `tactic/<x>`, that is Tier 2 or lower or inside a known tactic, with CI green, every named reviewer's written §I4, the test plan ticked, and author ≠ reviewer ≠ merger. Never `main`: `tactic/<x>` reaches `main` only by the meta issue and PR the beekeeper reviews. Result claims, the judgment rules, merge lanes, governance and force-push stay his. Nugent reviews and does not merge."

## 4. How authority is delegated
In writing, in an order, on the channel of record. A verbal grant counts only once it is written down verbatim with its date and where it was given. Scoped, time-bound (ends with the mission), no sub-delegation unless the order says so. Accountability stays with the delegator.

## 5. When a holder is dark
A named seat silent: escalate to herschel at +15 min, then deming at +1 h. deming may restart a seat, never takes its authority. If Nugent is dark, nothing runs, and no one else exercises A1.

## 6. What must reach the beekeeper at once
1. A hard-gate breach, or a merge or run against the gates.
2. A candidate solution to an OpenRSI problem (before anything external, which is W6).
3. A predicate that accepts a gameable proof (E1 falsified).
4. Any use of OpenRSI data in a training row, or evidence it was.
5. An authority conflict between two documents or seats.

Every seat blocked on a gate posts one line at once: "blocked on <gate>, waiting on <whom>".

## 7. Rules of engagement
The hard gates in `~/Documents/CLAUDE.md` bind whatever an order says. An order can add constraints, never relax them.
