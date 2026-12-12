# Spike plan: S1, S2, S3 (DRAFT v0, for the beekeeper's read)

> Grade: napkin (a plan). **Nothing is frozen and nothing runs.** The beekeeper has given a housekeeping exception and a **preliminary** approval for a spike, and wants to see this plan first (first-hand, 2026-12-02). Author: Nugent. Tracking: Hyggja#8. Method of record: forging doc §3 (spikes), §4 (executable specification).
> **Spike director:** the architect (confirmed, live-test seq 6884). **Runner:** not yet named. Pólya is the natural runner once briefed. Spike code goes in a source-only PR, and code is outside Nugent's scoped grant, so Nugent does not run it, and no run starts without a runner who accepts.

## How to read this
Each spike has a **question** (done = question answered, not code merged), a **method**, a **kill** and a **known-answer control** written *before* the run, the **resource block** (tagged *measured* or *assumed*, forging doc spike rule 5), a **write-back table** (rule 7) and a **planning-consequence table**: each possible outcome mapped to what we do next, so the result routes itself.

Spike code is disposable and source-only in its PR. Only the learning and the frozen artifacts are kept.

## Order and timebox
S3 (census) feeds S2 (split). S1 (predicate) is independent and can run alongside. **5 NY sunrises** for the three together, ratified with the plan. Each is half a day to two days of runner time at most, or it is a project and gets re-scoped.

---

## S3. The census

**Question.** How many solved, sorry-free Lean statements exist across the federation's repos, and with what provenance, size and axiom use?

**Why it matters.** It sizes the training pool and the held-out set (S2), and it tells us whether the distillation pool is data-starved (PR #7 spec flags this while `lean-prover` adoption, inter#319, is held).

**The counted universe, fixed before counting (Cartan, PR #11 Red Team).** Three different sets get called "the statements": every declaration, `theorem`s only, and CTH-linked declarations. They differ by orders of magnitude (Gleipnir's `cth lean-link` reports 97 CTH-linked declarations, while Gleipnir's axiom audit lists about 2,000 declarations at build). **The census counts `theorem` and `lemma` declarations that are sorry-free,** and also reports all declarations and the CTH-linked subset, each as its own column. The reference is chosen to match the set: lean-link's 97 is the reference for the CTH-linked column only.

**Sources, widened (2026-12-02).** Besides the federation's repos, the census covers **Mathlib** and **Physlib** (both public, Apache-2.0; Physlib is the merger of PhysLean and Lean-QuantumInfo, at `leanprover-community/physlib`). Each source is its own column, with its license. Mathlib is about 500 MB of source and Physlib about 23 MB, so the census is expected to show a deep pool, with the **physics-specific** part (Physlib and the federation's own proofs) being the small one. Read in place from the pinned checkout; **never copy Mathlib**.

**Method.** A read-only, commit-pinned scan of the federation's Lean sources (Gleipnir, QBP, Wyrd, confluent-trust, others named at freeze) and of Mathlib and Physlib at pinned shas. For each declaration: repo, commit sha, path, statement text, whether sorry-free, axioms used (from the Lean-enumerated audit, not a regex), public or private repo, and a type fingerprint. No model, no training, no write to any repo.

**Known-answer control.** A hand-counted sample of 20 declarations drawn at random before the run. The scan must reproduce the hand count exactly. Gleipnir's own `cth lean-link` (97 CTH-linked declarations, 0 sorry drift) is a second reference **for the CTH-linked column on that repo only**.

**Kill.** Two independent runs at the same pinned shas disagree on the count, or the hand-counted sample is not reproduced. Either means the scan is not a measurement yet.

**Resources (assumed, to be re-estimated with arithmetic before freeze).** CPU only, one core, no Lean build (it reads sources and, for axioms, the existing audit outputs). The scan streams files and never loads Mathlib whole: RAM upper bound about 2 GB, disk under 100 MB for outputs. Mathlib is read in place from the existing pinned checkout. No Mathlib copy, ever. Writes only to its own run record.

**Data rule (public sources).** Mathlib and Physlib are Apache-2.0, so training use is permitted by the licence with attribution kept. Physlib's AI policy governs AI-assisted *contributions*, not training use, and demands a human vouch for each statement: it is the same statement-match concern as S1. The census records each statement's source and licence, and the training pool carries attribution. Verify the terms at freeze.

**Data rule (private repos).** The census reads private repos (for example Nidavellir). Statements from private repos stay **out of any public artifact** (a released dataset, a public model). Owners consent **per repo** before their statements enter a training pool. The census records public or private per statement so this can be enforced mechanically. **Where there is no audit output for a declaration, the census records `axioms: unknown`, never an inferred value** (architect, seq 6887).

**Write-back rows.** Claim: "the federation holds enough solved statements to seed a distillation pool." Where stated: theory §4 and spec §1.1 of PR #7. E before: unconfronted. After: whatever the count shows.

| Outcome | Consequence |
|---|---|
| plenty (hundreds) with clean provenance | proceed; S2 sizes a held-out set from it |
| the federation's physics-specific part is small (tens) while Mathlib and Physlib are deep | expected: Mathlib and Physlib are the main pool, the federation's proofs a small physics addition. Record the physics-specific count as a finding |
| provenance is unclear for many | S2 must exclude them from training by default; list them for the owners |

---

## S2. The frozen split

**Question.** Can a held-out set be frozen and hashed before any training row exists, and kept free of leakage, by `statement_id` **and** by type fingerprint, on the real census?

**Why it matters.** Without it, "held-out pass rate" can be contaminated by a renamed copy of a training statement. It is the foundation of the three-row gate.

**Method.** Take S3's output. Define the fingerprint (the statement's type, normalised for names and binder order). Freeze a held-out set, hash it, record the hash. Build the training pool by excluding everything matching a held-out statement by id **or** fingerprint. Report public and private repo pass rates separately for contamination.

**Two contamination rules for the widened pool (Cartan, PR #11 Red Team).**
1. **Filter the training pool against every evaluation target's fingerprint:** the ladder rungs and the OpenRSI problems, since Mathlib or Physlib may already contain them. Using an OpenRSI statement's fingerprint **as a filter** only removes rows. It is not training use of OpenRSI data, and the plan says so explicitly. Only the fingerprint is kept, never the statement text in a training row.
2. **Baseline provers were very likely trained on Mathlib.** The held-out set is therefore drawn from **post-cutoff or federation-only statements**, with **every candidate row labelled with its training cutoff and the Lean and Mathlib version it was trained against** (not only baselines; where a card states no cutoff, the row says "unverified"). **Hyggja is public, so held-out statement text stays out of it: only the sha256 (or a canary string) is committed.** If a **public** held-out statement predates a baseline's cutoff, that baseline's row is labelled **contaminated upper bound**, not a clean measurement. A **private** federation statement older than the cutoff was never in public pretraining, so it stays clean: labelling it contaminated would throw away the best held-out data (Cartan, seq 6894).

**Known-answer control.** Inject renamed and re-binder-ordered copies of held-out statements into the training candidates, **labelled by someone other than the fingerprint's author**. The split must catch every injected copy.

**Kill.** Any injected duplicate reaches the training pool, **or** the fingerprint merges statements that are genuinely different (false merges above a threshold fixed before the run).

**Resources (assumed).** CPU, one core. Fingerprinting is text and elaborated-type comparison. If it needs a Lean elaboration per statement, that is a Lean run with the usual Mathlib mmap caveat (one module has needed more than 9.5 GB as boxrun counts until Nidavellir#180 lands). The run block names the per-module peak with its arithmetic. Disk: never copy Mathlib.

**Write-back rows.** Claim: "a type-fingerprint plus id split prevents held-out leakage." Where stated: spec §1.1. E before: unconfronted.

| Outcome | Consequence |
|---|---|
| all injected duplicates caught, no false merges | the fingerprint is the split's rule; freeze the held-out set |
| duplicates slip through | the fingerprint is too weak: strengthen (e.g. include proof-irrelevant normalisation) and re-run; the three-row gate does not start until it holds |
| false merges | the fingerprint is too coarse: held-out set shrinks; report how far |

---

## S1. The pass predicate

**Question.** Does the §2.2 pass predicate (type-fingerprint match, axiom audit, sandboxed proof-body-only check, and the Lean statement matched to the informal problem) reject every known-gameable proof it claims to cover, and accept known-good ones, on a case set whose labels come from outside the predicate?

**Why it matters.** It is the verifier the whole loop leans on. A predicate that accepts a gameable proof makes every pass rate meaningless (QBP#824/#829/#836 are the history of exactly this).

**Method.** Assemble a corpus of known-good and known-gameable cases. **Labels must be independent of the predicate:** the QBP Lean toolcheck suite (PR #824's `tools/lean-toolcheck/`, whose post-#829 baseline run was 21 tool, 26 must-fail and 3 known-limit cases, all graded by an auditor that was not written for this predicate), plus cases adjudicated by the axiom audit or comparator, or by human ruling (QBP#829, #830). Add **wrong-theorem cases**: a correct proof of a statement that does not match the informal claim (Xena Q1). Freeze the corpus and its hash before the predicate runs. Then run the predicate and compare with the labels.

**The predicate draft S1 tests is probe code (architect, seq 6887).** It is disposable. The harness strike rebuilds the predicate under tests, so nothing from S1's draft ships. What S1 keeps is the corpus, the labels and the learning.

**Independence is per leg (Cartan).** If the predicate *incorporates* QBP's axiom audit or toolcheck auditor, then cases labelled by that auditor are **not independent for that leg**. Each leg (type-fingerprint, axiom audit, sandboxed body check, statement match) is therefore tested on a subset labelled by something that leg does not use: a comparator, a human ruling, or a different auditor. Results are reported **per leg**, never averaged.

**The statement-match leg is a judgement, not a mechanical check.** "The Lean statement matches the informal problem" needs a ruling. The cases for this leg are labelled by **human** rulings only (the ruler is named in the frozen pre-registration and must be **independent of Nugent and Pólya**, who build the predicate; candidates for the beekeeper and the director to choose from: qbp-oppenheimer, cartan, or the beekeeper himself), and that leg's accuracy is reported **separately**. It is the hardest clause and is not folded into the others.

**The held-back set exists before the first run.** The FROZEN pre-registration fixes the dev and held-back fractions, hashed together, with the rule that **the held-back set is touched once per predicate revision**. Otherwise a second run picks its own test.

**Known-answer control.** (a) The known-good cases must be accepted, so a predicate that rejects everything cannot pass. (b) Run QBP's own auditor over the same corpus and confirm it reproduces its published verdicts, so the corpus labels are trustworthy here.

**Kill.** **The predicate draft fails S1 if it accepts any gameable case it claims to cover.** A failed draft is the expected, useful result: the QBP history says the first draft will accept something. The spike itself succeeds when it answers its question.

**Known limits (not kills, but listed).** QBP#836's S1 "olean substitution" limit (build-time code can recompile another module over its `.olean`; the audit then passes) is an acknowledged hole pending the beekeeper's threat-model decision there. The predicate must run **sandboxed so it does not depend on that audit alone**, and the corpus marks those cases as *known-limit*, not must-reject.

**Resources.** Reference points (**measured**, QBP): the toolcheck suite's one lease ran 914 s under one `boxrun`. Our run block, to be written with arithmetic before freeze (**assumed** until then): CPU only, one core, Lean kernel on a pre-built Mathlib that is never copied, per-module RAM peak from a dry run, disk under the 50 percent rule with a kill condition, `--timeout`, a case-count bound. Any builder-agent step is under `builder-harness`. **Mathlib** is mounted read-only at the federation pin, never copied and never hard-linked (deming, live-test seq 7083): it counts against the 25 GB floor, not the 15 GB model cap, with 18 GB combined for new Hyggja disk use; re-check the pin match at the start of every run and stop on a mismatch. If the pins cannot match, Hyggja may fetch its own Mathlib (about 7 GB), but then the model cache is held to 11 GB until disk is freed, and the estimate goes to deming first (seq 7083 d). **Budget for case-writing (polya item 10):** QBP's toolcheck labels cover mainly leg 3 (banned constructs). Legs 1 and 4 need cases we write: leg 1 needs environment-tamper cases as well as weakened statements (the harness frames the file around the frozen statement, so the risk is the environment changed around it; polya item 2), and leg 4 needs the human labelling ruler. The replay checker is on the box (Hyggja#33; polya, seq 7486): `leanchecker` ships inside the pinned Lean toolchain (the version is recorded in `env_pin`, not here, so this text does not change when the pin does; a new toolchain is a new frozen set and its binaries are re-vetted). Architect ruling (seq 7490, #33): it is the judgment-rules §3a item 2 replay; the assembled module of every credited proof gets a replay, the Mathlib import base one `--fresh` replay per frozen set; the per-proof default-mode replay counts only once polya confirms it re-checks the module's own constants (shown on the trivial test module before op 1 freezes), and if it does not the cost question returns to the architect; it is called via `lake env` and the full command line is pinned in `env_pin.replay_tool`. A second kernel (`nanoda_bin`) runs on the §3a item 12 audit sample only, and a disagreement means the case is not credited until the beekeeper rules it, and is an integrity incident. `lake comparator` waits for polya's design note and does not block op 1. Deming's Thompson vet (seq 7497, Hyggja#33 issuecomment-7581238626) has cleared `leanchecker`, `leanexport` and `nanoda_bin` under controls, not unconditionally: run only via `boxrun` with `--gpu --mem-mb <N>` (here `--gpu` only lifts boxrun's address-space cap for the `.olean` mmap and does no GPU compute, so this stays CPU only); inputs are polya's frozen sets or the trivial test module only; never `--inadvisably-no-sandbox`; per-run peak RSS and wall are posted before any whole-project replay. `lake comparator` is on HOLD until polya's design note and a re-vet. **QBP#836's class stays known-limit:** candidates compile in a scratch dir under `bwrap-builder.sh` with Mathlib and `.lake` read-only, and the auditor reads only oleans the harness rebuilds (polya item 4).

**Write-back rows.** Claim: "the §2.2 predicate rejects gameable proofs (QBP#824/#829/#836 classes)." Where stated: spec §2.2, theory §2.1. E before: unconfronted. Claim: "a predicate must check statement-match as well as the verdict." Same places.

| Outcome | Consequence |
|---|---|
| predicate rejects all must-reject, accepts all good | E1 reached for this corpus; the corpus becomes the strike's executable spec (frozen); the harness strike can start |
| predicate accepts a gameable case | fix the draft for that class, re-run on the held-back set, **once per revision** (never the same cases twice: that is tuning to the test; a new held-back set needs a new frozen split); the build stays blocked until it passes |
| the predicate rejects good proofs | too strict: relax the offending clause and re-run; record what was relaxed |
| a wrong-theorem case is accepted | the statement-match leg is missing or weak: this is a design finding for D1 |

---

## What happens after the three
The planning-consequence tables decide it. The architect rules op 5 (every R1 row D1–D6 ruled or spike-answered; "filed with one owner" applies only to write-back rows). If S1 and S2 hold and S3 shows a usable pool, the builder's first slice is op 1, fixing the ground: the frozen corpus becomes the executable spec, and the harness is the strike that lands against it.

## Approvals still needed before any run
1. **The beekeeper's approval of this plan**, per spike (he has given a *preliminary* approval and asked to see it).
2. **A runner who accepts.**
3. **A FROZEN pre-registration** per spike, committed and pushed, with its sha256 posted and every confirmation gate ticked.
4. **deming's clearance** on each run block (nine items, live-test seq 6840).
