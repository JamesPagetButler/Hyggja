# scripts/

| File | What | Origin |
|---|---|---|
| `check_repo.py` | Hyggja basic repo checks (Hyggja#22); see its docstring | written here |
| `census.py` | op-2 census, source tier: source-written declarations at each source's pinned commit, `local_sorry`, context, the hand-count draw (Hyggja#29; `harness/census/`); see its docstring | written here |
| `freeze_cases.py` | op-1 case-set freeze: hash, independence rules 1-5, minimums, S1 usability (Hyggja#28; `harness/cases/SCHEMA.md` §2-§4); see its docstring | written here |
| `check_action_pins.py` | every GitHub Actions `uses:` pinned to a 40-hex sha + tag comment | vendored, below |

**PROVENANCE `check_action_pins.py`:** byte-identical copy of `JamesPagetButler/Gleipnir` `scripts/check_action_pins.py` at `7bb30c2d1092a0bebb6598ee0a1c8652b92e7492` (Gleipnir#34), sha256 `29b449fdac4d8613ec7a2d64a14eb39d8df0fb1a52f2d7c18a3a2ad6bbfa0176`. Don't edit it here. A change goes to Gleipnir first and is re-vendored with a new provenance line.
