# Tactic: housekeeping (v0, 2026-12-02), PROPOSED STUB

> Type: work. Grade: napkin. Maturity: **proposed**. Author: Nugent. Mirrors the housekeeping phase between Gleipnir's rounds.

## Statement
Pólya keeps Hyggja's toolchain, checks and records current between rounds, **and builds the infrastructure the next round's kind of model needs**, in order that no round starts on a stale base or without its tools.

## Types
Produces the **`EnvPin`** (Lean, Mathlib and Physlib pins, CTH schema sha, harness sha), which every tactic consumes. It is the loop around the chain, not a link in it. Its lessons feed tactic revisions (`interfaces.md` §3).

## Entry conditions
A round has closed, or the beekeeper or deming calls for it.

## Ops (outline)
Two groups. **Maintain** (below, ops 1 to 4) is cleanup. **Enable** (ops 5 to 7) is new work with its own PRs and run blocks, and is **not** what the `housekeeping-before-sprint` gate means by housekeeping; if enable grows, it splits into its own tactic.

1. **Toolchain:** follow the federation's Lean/Mathlib update slot order (deming, inter#325) and re-run the frozen case set at the new pin. A change in verdicts is a finding, not noise.
2. **Checks:** port the `Merge-blocking boxes` check (Hyggja#10; Tier 3, the beekeeper's HVR); later the notifier, after QBP#875.
3. **Records:** CTH schema pin refreshed byte-identical; run records and hashes verified; stale branches noted, not deleted.
4. **Lessons:** sorted into tactic revision PRs, best-practices PRs and inter issues.
5. **Census (enable):** re-run the candidate census each phase and diff it against the last one (new candidates, changed licences, withdrawn weights, newer revisions). A new candidate enters the cadre only through the screen in `judgment-rules.md`. Produces a `CensusRecord`.
6. **Build the next round's infrastructure (enable):** per the staircase in `interfaces.md` §8, only when the round before has evidence. Produces a `ReadinessRecord`.
7. **Edda gaps (enable):** list the open `EddaGap` issues and flag any that block the next round (`interfaces.md` §10).

Bounded: a housekeeping phase has a cap, and extending it is the beekeeper's (W4).
