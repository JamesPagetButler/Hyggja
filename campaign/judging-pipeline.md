# Judging pipeline: scored by tooling, reported by a judge, ratified by the round PR (openrsi-lean)

> Grade: napkin (a process design). Status: **DRAFT v0, for review** (Cartan Red Team, the architect for design, StudyBuddy for the metrics against his Lean definitions), then the beekeeper's HVR. Author: Nugent. Tracking: Hyggja#8. Origin: the beekeeper, 2026-12-06: "have the automated tooling review the results, submit the results to the judge, and the judge returns a report which assigns the titles, or not", and: a round meta issue and PR that he merges "once all tactics in a round are done and the final report is in".
> Companion to `judgment-rules.md` (v0.5), which says **how a model is judged**. This file says **how that is run at the end of a round**. Nothing here has run. Nothing runs without deming's box clearance and the tactic's entry conditions.

## 0. The three definitions, as the beekeeper accepted them (2026-12-05)
Source: StudyBuddy, `outbox/for-nugent-three-ideals-definitions.md`, with the Lean file `studybuddy/lean/ThreeIdeals.lean` (sha256 `4cbf107c590a4c00de0819b68b2be3694c0c65cdf483e474cae022ac0f0a677b`, checked by Nugent on 2026-12-06). Quoted, not paraphrased:

- **Elegance** is the shortest correct way to say it. Among correct proofs of the same statement, the most elegant needs the fewest bits. It is judged only after the proof is correct, and never trades against correctness.
- **Beauty** is how much a result reaches for how little it rests on: the fewest inputs that still give all the same outputs.
- **Intelligence** is how cheaply a mind compresses what it hasn't seen yet: it predicts well, stays small, and learns fast.

**Order.** Correctness is a gate, not a weight. Elegance is judged on each proof, beauty on the result, and intelligence on the **builder across a run**, never on a single proof. The ideals are unranked and never collapsed into one score. "More generality" is **beauty**, not elegance (beekeeper, 2026-12-05). Furey is cited for beauty only: she uses "beauty" and "elegance" as one word, and the split is ours. 3Blue1Brown's caution is kept: "intelligence is compression" is a proposed, reductive definition, and is never attributed to him.

The Lean file proves `junk_cheat`: Mathlib's `log 0 = 0` lets a certain-and-wrong learner score 0. **That is why the gate comes first and is enforced by code, not by the judge.**

## 1. What the tooling measures, and what the judge decides
Two jobs, kept apart on purpose. **Code does everything that is arithmetic.** The judge does only what the rules call judgment. A language model is never asked to count, compare sizes or apply a threshold.

| Part | Done by | Output |
|---|---|---|
| Gate: kernel, predicate, axiom audit, replay, statement-match, cumulative check | harness (`judgment-rules.md` §3 item 1, §3a item 2) | gate rows |
| Reach: the paired, rung-stratified test and the free floor | harness (§3a items 3–10) | reach row |
| Elegance, beauty, intelligence metrics (§2 below) | the **scorer**, a separate tool, no model in the loop | ideal rows |
| Outcome per candidate where the §4 table decides it | the **rules engine**, a pure function of the score record | engine outcome |
| Mixed profiles, conflicting metrics, anomalies, a written reason | the **judge** | judge report |

## 2. The scorer: proxies fixed before any result
Each proxy is a pure function of artefacts the harness already holds. All run under `boxrun` with deming's estimate. The scorer, its Lean metaprogram, its normaliser and its thresholds are **frozen with a sha256 before the round**, like the classifier in `judgment-rules.md` §3a item 5. A change after the freeze starts a new frozen set.

### 2.1 Elegance (on each proof)
Only proofs that passed the gate. Only proofs of the **same `statement_sha`** at the **same `EnvPin`** are compared, and only on statements **both** candidate and mark credited (the count is reported). Two columns, never merged:
- **E1, term size:** the node count of the elaborated proof term (mvars instantiated, `mdata` stripped, definitions not unfolded). Whether to count the `Expr` as a tree or as a DAG is decided on the known-answer control (§6) and frozen. This column is the check on notation and macro tricks that shrink a script without making the proof simpler.
- **E2, script length:** tokens (not bytes) of the proof body after the same normaliser as `judgment-rules.md` §6 (comments stripped, one pretty-printer).
- **Flag, not score:** `decide`, `native_decide` or numeric brute force where the same statement has a structural proof among the credited ones. Reported, and read by the judge. `native_decide` is already an integrity incident (§3a item 2).
- **Candidate versus mark:** per statement, win, tie or loss on each column, with a pre-stated tie band. Aggregated by a paired permutation test on the log size ratio, at a pre-stated α, with Holm across the three ideals. **"Clearly better on elegance"** means significantly better on at least one column and not significantly worse on the other. A split (better on E1, worse on E2) is a **mixed** elegance row and goes to the judge, who decides nothing the table can decide.

### 2.2 Beauty (on the result)
Reported as two columns, **what it rests on** and **what it reaches**, never one number.
- **Rests on (per credited proof):** the hypotheses actually used, the axiom set from `#print axioms`, and the new definitions and lemmas the proof introduces (a lemma the builder carried in is counted, see intelligence).
- **Reaches:** the generality of the statement, and how many later rungs or theorems depend on it, **read from the CTH after the fact**, never scored by the builder that chose the lemma.
- **Honest limit:** in a known-answer round the statements are given, so the hypotheses and the reach are the same for every candidate and **beauty ties unless a builder proposes its own lemmas or definitions**. A tie is a valid result. Beauty starts to separate models once the builder writes lemmas; until then the beauty row is reported and decides nothing.

### 2.3 Intelligence (on the builder across the ladder)
Never computed from one proof, and **not computed at all** unless the ladder has at least a pre-stated number of rungs with credited families.
- **I1, carried size:** the size of what the builder carries forward (its lemma bank and scaffolding), in tokens. A large memorised bank is **charged**, never free (the Lean file's `memoriser_preq_zero`).
- **I2, compute curve:** per rung, the harness-metered compute to the first credited proof (§3a item 11), in order of the ladder. The report is the **curve**: later rungs should get cheaper (`faster_learner_cheaper`).
- Bits and seconds are not added. Candidates are compared by **dominance** on (I1, curve), or by a sum only if a conversion is pre-stated and frozen. Otherwise a split is a mixed row.
- Prequential log-loss from a model's own token probabilities is **not used**: it exists only for local models with logits, and the ladder form measures the same thing for all of them.

## 3. The round, end to end
1. **Round meta issue and round PR** (the beekeeper's shape, 2026-12-06): a round has one meta issue and one PR into `main`, opened as soon as the round has a diff, like a tactic's close PR. Its body is the digest. **The beekeeper merges it** when every tactic in the round is done and the final report is in.
2. **Harness** runs the candidates under `boxrun` (deming's clearance first) and writes the gate and reach rows.
3. **Scorer** reads the credited proofs and writes the ideal rows. The result is one **score record**, hashed, in the round's evidence folder.
4. **Rules engine** (a pure function, frozen with the rules' sha) computes an outcome from the score record: New mark, Mixed, Dominated, or **Hold** (anything the table cannot decide, including an ideal row with too few statements).
5. **Evidence bundle** for the judge: the score record, the normalised dev-split proofs side by side with **model names masked** and left and right randomised per pair, the rules text at its sha, and the flags. **Never** in the bundle: held-out text, anything from `~/.hyggja-private/`, the model's identity.
6. **Judge** (§4) returns a structured **report**.
7. **Cross-check:** the engine's outcome and the judge's must agree on every candidate. Any disagreement is **ESCALATE**, shown on the round PR, and the candidate is held.
8. **Titles are drafts**: the report and the CTH entries (`Sindri`, `Brokkr` changes, `IMPROVES` edges) are committed to the round PR as a proposal. **No title changes until the beekeeper merges the round PR.**
9. **Merge is the ruling.** `judgment-rules.md` §6 names the beekeeper as the judge by default. His HVR and merge of the round PR is that ruling. The judge's report is the labelled opinion §6 allows. Notary executes the merge under the usual lane (A8: `main` is the beekeeper's).
10. **After the merge:** deletions run (§5 of the rules), only for records that are complete, and the CTH entries are dated.

## 4. The judge
- **Model:** the newest Fable available, named by the beekeeper as **Fable 5.2** (2026-12-06). **Nugent has not verified that a model with that name exists.** The exact model id is pinned at freeze; if 5.2 is not available the pin is the newest available and the beekeeper is told, not assumed.
- **A fresh agent per round**, with no memory of earlier rounds, no tools beyond reading the bundle, and the pinned rules. Hosted, so the bundle holds **only material that is already public or dev-split** (§3 step 5). The bundle is the whole of what leaves the box.
- **The report**, per candidate: the outcome it recommends; the rule item behind it (`§4`, `§6`); a call per ideal (better, equal, worse, **cannot tell**) with the evidence it used; the flags it raised; its dissent from the engine if any; and what it could not judge. A written reason is required for every mixed or held case.
- **It is asymmetric.** The judge may move a candidate **toward caution** (downgrade a New mark to Mixed or Hold, flag an anomaly, ask for a human read). It may **never** move one away from caution: it cannot turn an engine Dominated into a keeper, and it cannot overrule the gate. For a mixed profile it **recommends**; it does not decide, because §6 reserves that to the beekeeper.
- **Not Nugent.** The seat that selects the candidates does not write the judge's prompt after the freeze. The prompt is written by Nugent, **reviewed and frozen by the architect and Cartan**, and posted with its sha.
- **Never from a family in the cadre** (§6): the judge's model family is recorded and checked against the cadre at the screen.

## 5. Titles and deletion
| Case | What happens |
|---|---|
| Engine and judge agree: **New mark** (reach-based, or ideal-based once the scorer is frozen) | a draft CTH entry on the round PR; takes effect when he merges |
| Engine and judge agree: **Dominated** | recorded as a verdict; weights are deleted **after** the merge |
| **Mixed**, **Hold**, or any ESCALATE | a recommendation with a written reason; the beekeeper rules in the round PR |
| Cache pressure (the 15 GB cap or the 25 GB floor) before the merge | a Dominated verdict on which the engine and judge **agree** may be deleted early, after §7's record is complete, with deming told. Anything else waits |

A demoted mark reverts by the rule in `judgment-rules.md` §4, each a dated CTH entry.

## 6. Proving the pipeline before it sees a real model
Entered as a new op in the tactic (row 5a, before any known-answer run). It needs deming's clearance and runs under `boxrun`. **Pass criteria are written before it runs.**
1. **Scorer control.** Hand-built pairs of correct proofs of one statement with a **known elegance order**, including: a short script that expands to a larger term (the macro trick), a `decide` proof against a structural one, and a tie. The scorer must order them as written, and E1 and E2 must disagree on the macro case.
2. **Gate control.** A `junk_cheat` case (a certain-and-wrong output) and a wrong-theorem case. Neither may reach any ideal row.
3. **Judge exam.** Synthetic rounds with known answers, **authored by someone other than the judge prompt's author** (the architect or Cartan): a clean new mark, a dominated model, a tie, a mixed profile, a golfed-but-worse proof, an unfaithful statement. The judge must match the engine on every clean case, mark the mixed case mixed, and flag the golfed proof.
4. **Repeat.** The exam runs twice. A different outcome on any case between the two runs **fails** it.
5. **Kill:** any case where the judge moves a candidate away from caution, or reads a masked name.

## 7. Who does what
| Piece | Owner | Reviewers |
|---|---|---|
| The scorer and the rules engine (code) | **Pólya** (owns Hyggja code) | the architect (design), Nugent |
| Metric definitions against the Lean file | Nugent writes, **StudyBuddy** checks | Cartan |
| The judge prompt and the exam | Nugent drafts, the architect and Cartan freeze and author the exam | the beekeeper |
| The round meta issue and PR | Nugent | notary executes, the beekeeper merges |
| Box clearance for the scorer's Lean runs | deming | |

## 8. Open items
- The exact `Expr` count (tree or DAG) and the tie band, decided on the control (§6.1).
- The minimum rungs for intelligence, and the minimum statements per ideal row. Fixed in the round's pre-registration.
- Whether the judge's report is committed verbatim (proposed: yes, with the bundle's sha).
- Confirm the judge model id (§4).

## Version history
| Version | Date | Change |
|---|---|---|
| v0 | 2026-12-06 | first draft: scorer, engine, judge, round meta issue and PR as the ratification, exam |
