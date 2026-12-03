# Tactic: housekeeping (v0, 2026-12-02), PROPOSED STUB

> Type: work. Grade: napkin. Maturity: **proposed**. Author: Nugent. Mirrors the housekeeping phase between Gleipnir's rounds.

## Statement
Pólya keeps Hyggja's toolchain, checks and records current between rounds, in order that no round starts on a stale base.

## Types
Produces the **`EnvPin`** (Lean, Mathlib and Physlib pins, CTH schema sha, harness sha), which every tactic consumes. It is the loop around the chain, not a link in it. Its lessons feed tactic revisions (`interfaces.md` §3).

## Entry conditions
A round has closed, or the beekeeper or deming calls for it.

## Ops (outline)
1. **Toolchain:** follow the federation's Lean/Mathlib update slot order (deming, inter#325) and re-run the frozen case set at the new pin. A change in verdicts is a finding, not noise.
2. **Checks:** port the `Merge-blocking boxes` check (Hyggja#10; Tier 3, the beekeeper's HVR); later the notifier, after QBP#875.
3. **Records:** CTH schema pin refreshed byte-identical; run records and hashes verified; stale branches noted, not deleted.
4. **Lessons:** sorted into tactic revision PRs, best-practices PRs and inter issues.

Bounded: a housekeeping phase has a cap, and extending it is the beekeeper's (W4).
