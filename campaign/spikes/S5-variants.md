# S5: statement-variant generator (design row D5, PROPOSED, not approved, not run)

> Grade: napkin. Author and owner: **Nugent** (spike design); runner to be named. Tracking: Hyggja#8 (D5), Hyggja#3. Raised in the architect's settling-round verdict on PR #11 (issuecomment-7388543086): D5 needed an owner. **Needs the beekeeper's approval of the spike list before it runs. Not part of the S1-S3 request.**

## Question
Can we generate restated variants of a statement (axis 2 of the three-row gate: restated-statement robustness) such that **every variant is kernel-proved equivalent to its original**, so that a drop in pass rate on variants measures robustness, not a changed problem?

## Method (outline, to be written in full before approval)
Draft a small generator for a few mechanical restatements (reorder binders, rename, unfold a definition, equivalent hypothesis forms). For each generated pair, require a **kernel-checked equivalence proof**. Run on the frozen case set only; no model in the loop.

## Kill and control
- **Kill:** any generated variant whose equivalence proof the kernel rejects, or any variant a human ruler judges to change the problem, kills that generator rule. A rule that cannot be proved equivalent is dropped, not patched silently.
- **Control:** a known-equivalent pair (accepted) and a subtly non-equivalent pair (must be rejected).

## Output
A list of accepted restatement rules, each with its equivalence-proof recipe, and the rejected rules with reasons. Closes D5, or rules it a design decision.

## Resources
CPU only, Lean checking per `boxrun` with a run block. Estimate to be written with the full plan.
