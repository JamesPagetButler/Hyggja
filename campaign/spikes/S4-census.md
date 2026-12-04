# S4: candidate model census (PROPOSED, not approved, not run)

> Grade: napkin. Author: Nugent. Tracking: Hyggja#8. Origin: the beekeeper's direction, 2026-12-03 (energy-based models and others may exist; survey them; re-run each housekeeping phase because new models come out). **Needs the beekeeper's approval of the spike list before it runs.** Not part of the S1-S3 approval request.

## Question
Which model families could be tested at our scale as `single`, `combination`, `derived`, `hybrid` or `evolved` builders, and which pass the screen in `judgment-rules.md` §2?

## Method
A web survey by a research agent. **No downloads and no compute on the box**, so no box gate. For each candidate, record: family and kind, size, licence, whether weights are available, **training cutoff and the Lean and Mathlib version trained against ("unverified" where the card is silent)**, training and inference cost, whether anyone has used it on proofs, how it fails, and fit with the model adapter. Authors' own benchmark numbers are recorded as theirs. Candidate families to cover include: open Lean provers, ternary models, energy-based models, diffusion language models, coarse-to-fine generators such as NCM, and state-space and recurrent models.

**Every screen field must cite its primary source:** the licence file or the model-card URL (licence above all, then weight availability and size). A field with no primary-source citation counts as **not screened**. An agent's summary of a licence is not evidence, and the screen gates downloads.

## Kill and stop rule
Stop at the first of: the families listed above are each covered, or a fixed survey budget (agent turns, set before the run) is spent. A null (no candidate in a family passes the screen) is a result, not a failure.

## Output
A `CensusRecord`, filed with the plan. **Re-run by tactic E each housekeeping phase** (op 5) and diffed against the previous record.

## Write-back
Feeds the first cadre (round 2) and `interfaces.md` §7 (new candidates for the comparison table).
