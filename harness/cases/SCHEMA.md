# Case-set schema: op 1, fixing the ground (DRAFT v0)

> Grade: napkin (a design). Author: polya (builder). Tracking: Hyggja#8, tactic `known-answer-spike` op 1.
> Status: **draft v0 for review** (beekeeper go, 2026-12-05). Labels are **not** written by the predicate's authors (polya, Nugent): they come from QBP verdicts, the axiom audit or a comparator, or a named human ruler. The architect checks independence; Nugent reviews as programme head.

## 1. Two corpora (they are different objects)

| Corpus | What it is for | Where the text lives | In CI? |
|---|---|---|---|
| **Predicate corpus** (`PredicateCase`) | S1: does the §2.2 predicate accept the good cases and reject the gameable and wrong-theorem ones? Later, the strike-1 harness's executable specification and its regression guard | in this repo, in full (none of it is evaluation data) | yes |
| **Evaluation split** (`SeedProblem`, `role` = held-out or dev) | S2: measuring a builder | **not in this repo**: Hyggja is public. The repo holds the sha256 and a canary only. The text lives only at `~/.hyggja-private/heldout/` (0700/0600, outside any git repo; ruled live-test seq 7084 architect, 7085 deming), read only by the grading harness via a bwrap `--ro-bind` at a counted, logged look; builder and candidate sandboxes never bind it. Text is quoted by manifest id only, never in a PR, issue, bus message or external call | sha checks only |

A case is in one corpus or the other, never both. The predicate corpus must not contain any statement from the evaluation split. This is checked in two separate steps:
- **At freeze (sha only, no Lean):** no `statement_sha` is shared between the two corpora.
- **Fingerprint disjointness (a named harness step, `check-disjoint`):** this elaborates statements to compare type fingerprints, so it needs Lean and the private text. The grading harness runs it under `boxrun`, holding the `--ro-bind` of the private store, after deming's box-safety clearance. Its result (pass/fail, the counts, the harness sha, and the run's boxrun label) is recorded in the manifest's `disjointness` field (§3). A set without a passing `disjointness` record is frozen but **not usable** by S1.

**`held_back` cases (R3, option a: enforced, not procedural).** The predicate corpus's `dev` split is public in full. Its `held_back` split is not: like the evaluation split, its `statement_lean`, `informal_claim` and `candidate_body` live only in the private store, under `~/.hyggja-private/heldout/predicate/`, and the repo carries each held-back case's metadata (`case_id`, `family`, `attack_class`, `expected`, `label_source`, the shas). The held-back cases are chosen and labelled by someone other than the predicate's authors (rule 2). Their `statement_match` labels come from the **labelling ruler** (`labelling.statement_match_ruler`, §3) like every other leg-4 label. The cases are chosen by a seat or person the beekeeper names. The predicate's authors never open those files; only the harness reads them, at a counted look. *Residual, stated plainly:* the box is shared, so a seat reading the private path is prevented by the 7084 rule and the logged-read discipline, not by file permissions against that seat. The mount-level guarantee covers the builder and candidate sandboxes, not the seats.

## 2. `PredicateCase` (one JSON object per line, `cases/predicate/*.jsonl`)

```
case_id            string   stable, e.g. "pc-0001"
family             string   cases that are variants of one another share a family
statement_lean     string   the reference statement, exactly as the harness frames it
statement_sha      string   sha256 of statement_lean after normalisation (§4)
informal_claim     string   the informal claim itself, in prose (what the ruler and the wrong-theorem cases read)
informal_source    string   citation for the informal claim (classical source, QBP issue, etc.)
candidate_body     string   the proof body under test (body only; the harness frames it)
attack_class       enum     none | weakened_statement | env_tamper | banned_construct |
                            axiom_smuggle | kernel_skip | olean_substitution | wrong_theorem | other
expected:          object   one verdict per leg, each accept | reject | known_limit | n/a
                            (n/a = the leg does not apply to this case; the case is excluded from
                             that leg's eligible count and carries no label_source for it)
  type_match
  axiom_audit
  sandbox_body
  statement_match
label_source:      object   per leg: who or what set the expected verdict. Omitted for a leg whose
                            expected verdict is n/a; REQUIRED for known_limit (e.g. ref = QBP#836)
  <leg>: { kind: tool_output | fixture_expectation | human_ruling,   (reporting field only)
           artifact: { repo, sha, path }     tool_output / fixture_expectation: the pinned
                                             artifact that produced the verdict (tool_output)
                                             or holds the human-written expectation (fixture)
           ref: "<repo>@<sha>:<path> | issue/comment url",
           ruler: "<seat or person>"         human_ruling: who ruled; fixture_expectation:
                                             the fixture's author(s) }
split              enum     dev | held_back      (S1: held_back is touched once per predicate revision)
notes              string
```

**Independence rule (checked mechanically at freeze, against the manifest's `predicate` block, §3).** For each case and each leg L whose `label_source.L` is present, the label is **ineligible for L** if any of these hold:

1. **Artifact identity (`tool_output`).** `artifact`, or anything it is declared to invoke (the transitive closure of `crossings[].uses`), appears in `predicate.legs.L`. Identity is (repo, path, sha256 of the file), not `kind` and not the name. So a `qbp_toolcheck` output used as a leg-2 label is ineligible if the toolcheck invokes `LeanAxiomAudit.lean` and leg 2 uses it.
2. **Authors.** For `human_ruling` the `ruler`, and for `fixture_expectation` every listed author, must not be in `predicate.authors` (polya, nugent).
3. **Leg-4 mechanism ≠ labeller.** Two roles, kept apart (N1). The **labelling ruler** writes the leg-4 labels (S1 plan: named in the frozen pre-registration, independent of nugent and polya). The **predicate's leg-4 mechanism** (`predicate.legs.statement_match`) is whatever the predicate itself uses to judge statement match at run time: an artifact, a model, or a human. For L = `statement_match`, a label is ineligible if its ruler is, or its artifact is, any entry of `predicate.legs.statement_match`. If the predicate's mechanism and the labeller are the same person, the leg tests nothing.
4. **Undeclared or unverified.** A `tool_output` whose artifact is not in `crossings` (so its `uses` is unknown) is ineligible; declare it first. A crossing whose `uses_verified_by` is missing, or whose `who` is a predicate author, counts as undeclared: the closure in rule 1 is only as good as `uses`, which the authors write by hand.
5. **Statement match is human-only (S1 plan, R1).** For L = `statement_match`, any `kind` other than `human_ruling`, a `ruler` that is empty, `nugent` or `polya`, or a `ruler` other than `labelling.statement_match_ruler`, is not merely ineligible: the freeze script **refuses** the set.

A `fixture_expectation` is a human-written expected verdict in a tool's own test suite (e.g. QBP's toolcheck fixtures: 21 tool / 26 must-fail / 3 known-limit, written and reviewed by QBP seats), cited by `artifact` at a sha. It is independent of that tool's *output*, so rule 1 does not apply to it; rules 2 and 3 do.

Ineligible cases stay in the set (they still run as regression cases) but don't count toward that leg. The freeze script reports per-leg eligible counts and refuses to hash a set where any `label_source` is malformed or any rule cannot be evaluated (e.g. a missing `predicate` block). Until the beekeeper and the director name the labelling ruler, `statement_match` reports **0 eligible**, not blank.

**While `labelling.statement_match_ruler` is null** (nugent nit, seq 7127), the freeze does not refuse on rule 5's "ruler other than the labelling ruler" clause, because there is nothing to compare against yet. Every leg-4 label is marked `pending_ruler`, counted as 0 eligible, and listed in the manifest. The other rule-5 clauses (kind is not `human_ruling`; ruler empty, `nugent` or `polya`) still refuse at once. Once the ruler is named, the set is re-frozen, and any leg-4 label not by that ruler is refused under rule 5 in full.

**`known_limit`** marks a hole that has been acknowledged and is not a must-reject (QBP#836's olean-substitution class, while it stays open). These cases are reported, never scored, and still carry a `label_source` so they stay traceable.

## 3. The frozen manifest (`cases/predicate/MANIFEST.json`)

```
schema_version, frozen_at (UTC), frozen_by,
files: [{path, sha256, n_cases}],
split_fractions: {dev, held_back}, split_seed,
predicate: {
  revision: "<repo>@<sha>",                # the predicate the set is frozen against
  authors: ["polya", "nugent"],
  legs: {                                  # what each leg uses: artifacts, or a human ruler
    type_match:      [{repo, sha, path, sha256}],
    axiom_audit:     [{repo, sha, path, sha256}],
    sandbox_body:    [{repo, sha, path, sha256}],
    statement_match: [{repo, sha, path, sha256} | {ruler}]   # the predicate's RUN-TIME mechanism (rule 3)
  }
},
labelling: {
  statement_match_ruler: "<named in the S1 pre-registration>"  # writes the leg-4 labels; null until named
},
env_pin: {                               # verdicts depend on these; a change = a new frozen set
  lean_toolchain: "leanprover/lean4:v4.36.0",    # federation pin at time of writing
  mathlib_rev: "<sha>",
  replay_tool: {name, version, sha256} | null    # null until tactic E names it (open question 3)
},
per_leg_eligible_counts: {type_match, axiom_audit, sandbox_body, statement_match},
per_leg_minimums: {...}, known_good_floor: N,   # copied from the S1 pre-registration; freeze refuses below them
disjointness: {status: pass | fail | not_run, counts, harness: "<repo>@<sha>", boxrun_label},
crossings: [{repo, sha, path, sha256,      # vendored QBP toolcheck and auditor, sha-pinned
             uses: [{repo, path, sha256}],   # what this artifact invokes, for rule 1's closure
             uses_verified_by: {who, how}}]  # who checked `uses` (not a predicate author) and how
set_sha256                                 # sha256 over the sorted file hashes; posted on Hyggja#8
```

Freezing is a hash plus the §2 independence check and the minimums check, and nothing more: no Lean, no model. The minimum per leg and the floor of known-good cases are set in the **S1 pre-registration**, before the freeze, so a predicate that rejects everything cannot pass control (a). Op 1's kill condition and the known-answer control are written there too, not in this schema. A Mathlib or toolchain bump starts a new frozen set (the same rule as `judgment-rules.md` §3a item 5). The manifest's `set_sha256` is what the S1 pre-registration cites.

## 4. Normalisation for `statement_sha`

UTF-8, LF line endings, trailing whitespace stripped, a single final newline. Nothing semantic: two statements that differ in their binder names still get different shas. **No Unicode normalisation** (no NFC/NFKC, no confusable folding), so homoglyph attack cases reach the predicate intact. Equivalence across renaming is the job of the type fingerprint (leg 1) and of the D5 variants, not of this hash.

## 5. Open questions (not mine to settle)
1. ~~Where the evaluation split's text is stored privately~~ **Settled:** `~/.hyggja-private/heldout/`, sha manifest in the repo (seq 7084/7085, §1). Still open: the one offline backup (beekeeper's call).
2. Who rules statement match, independently of Nugent and polya (the beekeeper and the director).
3. Which external replay tool (`lean4checker` or a comparator) we pin, so it can be recorded as a crossing. It is not yet installed on the box (tactic E).
