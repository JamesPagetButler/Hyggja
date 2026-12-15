# Census sources (op 2, Hyggja#29)

`sources.json` is the pinned input to `scripts/census.py`: one entry per source, with a 40-hex commit (a pin, never a branch), visibility, licence and optional path-prefix excludes. Host checkout paths are never in this file; they go on the command line (`--checkout NAME=PATH`).

**Status: DRAFT pins (2026-12-15), not frozen.**
- The list is the one nugent proposed and the beekeeper approved (live-test seq 7761): public QBP, confluent-trust, wyrd, qbp-compute-unit, qbp-systema, contextus and Mathlib (read in place); private Gleipnir and edda.
- Each repo's commit is its default-branch head on 2026-12-15. Mathlib's is the pin in QBP-implementor's `proofs/lake-manifest.json` (`fc4f59e`).
- The S3 pre-registration fixes the final pins, the Mathlib excludes and the seed for the hand-counted control. Changing them after the freeze is a rule change.

**Licences:**
- Where GitHub reports `NOASSERTION` or no licence, the entry says so. The terms are verified at the freeze, as the plan requires, and are never inferred.
- The private sources' statements stay out of any public artifact, and each owner consents per repo before their statements enter a training pool.

**Physlib** is not on the box. Fetching it (~23 MB) waits for deming's estimate. The tool works without it.
