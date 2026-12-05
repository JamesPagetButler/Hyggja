# Case-set schema: op 1, fixing the ground (DRAFT v0)

> Grade: napkin (a design). Author: polya (builder). Tracking: Hyggja#8, tactic `known-answer-spike` op 1.
> Status: **draft v0 for review** (beekeeper go, 2026-12-05). Labels are **not** written by the predicate's authors (polya, Nugent): they come from QBP verdicts, the axiom audit or a comparator, or a named human ruler. The architect checks independence; Nugent reviews as programme head.

## 1. Two corpora (they are different objects)

| Corpus | What it is for | Where the text lives | In CI? |
|---|---|---|---|
| **Predicate corpus** (`PredicateCase`) | S1: does the §2.2 predicate accept the good cases and reject the gameable and wrong-theorem ones? Later, the strike-1 harness's executable specification and its regression guard | in this repo, in full (none of it is evaluation data) | yes |
| **Evaluation split** (`SeedProblem`, `role` = held-out or dev) | S2: measuring a builder | **not in this repo**: Hyggja is public. The repo holds the sha256 and a canary only. The text lives only at `~/.hyggja-private/heldout/` (0700/0600, outside any git repo; ruled live-test seq 7084 architect, 7085 deming), read only by the grading harness via a bwrap `--ro-bind` at a counted, logged look; builder and candidate sandboxes never bind it. Text is quoted by manifest id only, never in a PR, issue, bus message or external call | sha checks only |

A case is in one corpus or the other, never both. The predicate corpus must not contain any statement from the evaluation split (checked by `statement_sha` and by type fingerprint).

## 2. `PredicateCase` (one JSON object per line, `cases/predicate/*.jsonl`)

```
case_id            string   stable, e.g. "pc-0001"
family             string   cases that are variants of one another share a family
statement_lean     string   the reference statement, exactly as the harness frames it
statement_sha      string   sha256 of statement_lean after normalisation (§4)
informal_source    string   citation for the informal claim (classical source, QBP issue, etc.)
candidate_body     string   the proof body under test (body only; the harness frames it)
attack_class       enum     none | weakened_statement | env_tamper | banned_construct |
                            axiom_smuggle | kernel_skip | olean_substitution | wrong_theorem | other
expected:          object   one verdict per leg, each accept | reject | known_limit | n/a
  type_match
  axiom_audit
  sandbox_body
  statement_match
label_source:      object   per leg: who or what set the expected verdict
  <leg>: { kind: qbp_toolcheck | axiom_audit | comparator | human_ruling,
           ref: "<repo>@<sha>:<path> | issue/comment url",
           ruler: "<seat or person, for human_ruling only>" }
split              enum     dev | held_back      (S1: held_back is touched once per predicate revision)
notes              string
```

**Independence rule (checked mechanically at freeze):** for each leg, a case's `label_source.<leg>.kind` must not be a tool that the predicate uses *for that leg*. Example: if leg 2 incorporates `LeanAxiomAudit.lean`, then a leg-2 label of kind `axiom_audit` is not independent and the case cannot count for leg 2. The freeze script refuses to hash a set that breaks this rule, and reports per-leg counts of eligible cases.

**`known_limit`** marks a hole that has been acknowledged and is not a must-reject (QBP#836's olean-substitution class, while it stays open). These cases are reported, never scored.

## 3. The frozen manifest (`cases/predicate/MANIFEST.json`)

```
schema_version, frozen_at (UTC), frozen_by,
files: [{path, sha256, n_cases}],
split_fractions: {dev, held_back}, split_seed,
per_leg_eligible_counts: {type_match, axiom_audit, sandbox_body, statement_match},
crossings: [{repo, sha, path, sha256}]     # vendored QBP toolcheck and auditor, sha-pinned
set_sha256                                 # sha256 over the sorted file hashes; posted on Hyggja#8
```

Freezing is a hash and nothing more: no Lean, no model. The manifest's `set_sha256` is what the S1 pre-registration cites.

## 4. Normalisation for `statement_sha`

UTF-8, LF line endings, trailing whitespace stripped, a single final newline. Nothing semantic: two statements that differ in their binder names still get different shas. Equivalence across renaming is the job of the type fingerprint (leg 1) and of the D5 variants, not of this hash.

## 5. Open questions (not mine to settle)
1. ~~Where the evaluation split's text is stored privately~~ **Settled:** `~/.hyggja-private/heldout/`, sha manifest in the repo (seq 7084/7085, §1). Still open: the one offline backup (beekeeper's call).
2. Who rules statement match, independently of Nugent and polya (the beekeeper and the director).
3. Which external replay tool (`lean4checker` or a comparator) we pin, so it can be recorded as a crossing. It is not yet installed on the box (tactic E).
