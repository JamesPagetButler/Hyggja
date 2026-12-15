"""Tests for scripts/freeze_cases.py (Hyggja#28, #21; harness/cases/SCHEMA.md §2-§4). stdlib unittest.

Each test builds a throwaway git repo holding a small, valid predicate corpus and its declared manifest, then
plants one violation. Every rule has a green case and a planted violation, so a guard that silently stops
firing is caught (tests/mutants_freeze_cases.py). Expected values are hardcoded here, never imported from the
module under test.

    python3 -m unittest discover -s tests -v
"""
import copy
import hashlib
import importlib.util
import io
import json
import subprocess
import tempfile
import unicodedata
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("freeze_cases", HERE.parent / "scripts" / "freeze_cases.py")
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)

DIR = "harness/cases/predicate"
H = lambda c: c * 64  # noqa: E731  a fake 64-hex sha256
TOOL = {"repo": "QBP", "sha": "a" * 40, "path": "tools/lean-toolcheck/run.sh", "sha256": H("1")}
AUDIT = {"repo": "QBP", "sha": "a" * 40, "path": "proofs/LeanAxiomAudit.lean", "sha256": H("2")}
OTHER = {"repo": "QBP", "sha": "a" * 40, "path": "tools/other.py", "sha256": H("3")}


def stmt_sha(text):
    """SCHEMA §4, written out independently of the module: CRLF and lone CR become LF, trailing blanks
    (space, tab, form feed, vertical tab) off each line, one final newline."""
    lines = [ln.rstrip(" \t\f\v") for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def human(ruler, ref="https://example.invalid/ruling"):
    return {"kind": "human_ruling", "ref": ref, "ruler": ruler}


def tool(art, ref="QBP@aaaa:tools/lean-toolcheck/run.sh"):
    return {"kind": "tool_output", "ref": ref, "artifact": {k: art[k] for k in ("repo", "sha", "path")}}


def dev_case(cid, family="f1", attack="none", expected=None, labels=None, statement="theorem t : 1 + 1 = 2"):
    expected = expected or {"type_match": "accept", "axiom_audit": "accept", "sandbox_body": "accept",
                            "statement_match": "accept"}
    labels = labels if labels is not None else {
        "type_match": human("thompson"), "axiom_audit": human("thompson"),
        "sandbox_body": human("thompson"), "statement_match": human("ruler-r")}
    return {"case_id": cid, "family": family, "statement_lean": statement, "statement_sha": stmt_sha(statement),
            "informal_claim": "one plus one is two", "informal_source": "classical",
            "candidate_body": "by decide", "attack_class": attack, "expected": expected,
            "label_source": {k: v for k, v in labels.items() if expected[k] != "n/a"}, "split": "dev"}


def manifest(**over):
    m = {
        "schema_version": 1,
        "predicate": {"revision": "Hyggja@" + "b" * 40, "authors": ["polya", "nugent"],
                      "legs": {"type_match": [], "axiom_audit": [AUDIT], "sandbox_body": [],
                               "statement_match": [{"ruler": "mech-m"}]}},
        "labelling": {"statement_match_ruler": "ruler-r"},
        "env_pin": {"lean_toolchain": "leanprover/lean4:v4.36.0", "mathlib_rev": "c" * 40,
                    "replay_tool": {"name": "leanchecker", "version": "v4.36.0 (bundled)", "sha256": H("4"),
                                    "command": "lake env leanchecker <Module>"},
                    "inference_runtime": None},
        "per_leg_minimums": {"type_match": 1, "axiom_audit": 1, "sandbox_body": 1, "statement_match": 1},
        "known_good_floor": 1,
        "crossings": [dict(TOOL, uses=[], uses_verified_by={"who": "thompson", "how": "read run.sh"})],
        "split_seed": None,
        "disjointness": {"status": "not_run"},
    }
    m.update(over)
    return m


class Repo:
    def __init__(self, cases, m):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        self.write_cases(cases)
        self.write_manifest(m)
        self.commit()

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def write_cases(self, cases, name="a.jsonl"):
        self.write(f"{DIR}/{name}", "".join(json.dumps(c) + "\n" for c in cases))

    def write_manifest(self, m):
        self.write(f"{DIR}/MANIFEST.json", json.dumps(m, indent=2) + "\n")

    def manifest(self):
        return json.loads((self.root / DIR / "MANIFEST.json").read_text(encoding="utf-8"))

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x", "--allow-empty")

    def run(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = fc.main(["--root", str(self.root), *args])
        return code, out.getvalue() + err.getvalue()

    def freeze(self, *extra):
        return self.run("--write", "--frozen-by", "tester", *extra)


def good_cases():
    gameable = dev_case("pc-0002", attack="kernel_skip",
                        expected={"type_match": "accept", "axiom_audit": "reject", "sandbox_body": "reject",
                                  "statement_match": "n/a"},
                        labels={"type_match": human("thompson"), "axiom_audit": tool(TOOL),
                                "sandbox_body": human("thompson")})
    return [dev_case("pc-0001"), gameable]


def disjoint(set_sha, status="pass"):
    return {"status": status, "set_sha256": set_sha, "counts": {"shared": 0}, "harness": "Hyggja@" + "e" * 40,
            "boxrun_label": "hyggja-check-disjoint"}


class Base(unittest.TestCase):
    def bind(self, r, m=None):
        """Freeze, then record a passing disjointness for exactly that set (as the harness step would)."""
        sha = self.assertFrozen(r)[0]["set_sha256"]
        mm = copy.deepcopy(m if m is not None else manifest())
        mm["disjointness"] = disjoint(sha)
        r.write_manifest(mm)
        return self.assertFrozen(r)[0]

    def repo(self, cases=None, m=None):
        r = Repo(good_cases() if cases is None else cases, manifest() if m is None else m)
        self.addCleanup(r.tmp.cleanup)
        return r

    def assertFrozen(self, r, *extra):
        code, out = r.freeze(*extra)
        self.assertEqual(code, 0, out)
        return r.manifest(), out

    def assertRefused(self, r, needle, *extra):
        code, out = r.freeze(*extra)
        self.assertEqual(code, 1, out)
        self.assertIn("REFUSED", out)
        self.assertIn(needle, out)


class Clean(Base):
    def test_freeze_then_check(self):
        r = self.repo()
        m = self.bind(r)
        self.assertEqual(m["per_leg_eligible_counts"],
                         {"type_match": 2, "axiom_audit": 2, "sandbox_body": 2, "statement_match": 1})
        self.assertEqual(m["known_good_count"], 1)
        self.assertEqual(m["split_counts"], {"dev": 2, "held_back": 0})
        self.assertEqual(m["s1_usability"], {"usable": True, "reasons": []})
        self.assertEqual(m["pending_ruler_labels"], [])
        self.assertRegex(m["set_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(m["frozen_by"], "tester")
        r.commit()
        self.assertEqual(r.run("--check")[0], 0)

    def test_check_with_nothing_is_green(self):
        r = self.repo()
        r.git("rm", "-q", "-r", DIR)
        r.commit()
        self.assertEqual(r.run("--check")[0], 0)
        self.assertEqual(r.freeze()[0], 1)

    def test_check_with_cases_but_no_manifest_fails(self):  # architect minor 2
        r = self.repo()
        r.git("rm", "-q", f"{DIR}/MANIFEST.json")
        r.commit()
        code, out = r.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("case files exist", out)

    def test_noop_refreeze_is_byte_identical(self):  # architect minor 1
        r = self.repo()
        self.assertFrozen(r)
        m = r.manifest()
        m["frozen_at"] = "2020-01-01T00:00:00Z"   # an old stamp: a no-op re-freeze must keep it, not re-stamp
        r.write_manifest(m)
        self.assertFrozen(r)
        self.assertEqual(r.manifest()["frozen_at"], "2020-01-01T00:00:00Z")
        first = (r.root / DIR / "MANIFEST.json").read_text(encoding="utf-8")
        self.assertFrozen(r)
        self.assertEqual((r.root / DIR / "MANIFEST.json").read_text(encoding="utf-8"), first)

    def test_noop_refreeze_restamps_an_invalid_frozen_by(self):  # Gemini m9
        r = self.repo()
        self.assertFrozen(r)
        m = r.manifest()
        m["frozen_by"] = "p\u00f3lya"
        r.write_manifest(m)
        self.assertEqual(self.assertFrozen(r)[0]["frozen_by"], "tester")

    def test_check_is_typed(self):  # nit: True == 1 must not pass
        r = self.repo()
        self.assertFrozen(r)
        m = r.manifest()
        self.assertEqual(m["known_good_count"], 1)
        m["known_good_count"] = True
        r.write_manifest(m)
        r.commit()
        code, out = r.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("known_good_count", out)

    def test_check_needs_a_frozen_at(self):
        r = self.repo()
        self.assertFrozen(r)
        m = r.manifest()
        m["frozen_at"] = "yesterday"
        r.write_manifest(m)
        r.commit()
        code, out = r.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("frozen_at", out)

    def test_frozen_by_is_a_handle(self):
        code, out = self.repo().run("--write", "--frozen-by", "p\u00f3lya")
        self.assertEqual(code, 1)
        self.assertIn("plain ASCII handle", out)

    def test_check_catches_drift(self):
        r = self.repo()
        self.assertFrozen(r)
        cases = good_cases()
        cases[0]["notes"] = "edited after the freeze"
        r.write_cases(cases)
        r.commit()
        code, out = r.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("DRIFT", out)

    def test_set_sha_covers_declared_block_not_disjointness(self):
        r = self.repo()
        sha = self.assertFrozen(r)[0]["set_sha256"]
        r.write_manifest(manifest(disjointness=disjoint(H("f"), "fail")))
        self.assertEqual(self.assertFrozen(r)[0]["set_sha256"], sha)
        env = copy.deepcopy(manifest()["env_pin"])
        env["mathlib_rev"] = "d" * 40
        r.write_manifest(manifest(env_pin=env))
        self.assertNotEqual(self.assertFrozen(r)[0]["set_sha256"], sha)

    def test_write_refuses_uncommitted_cases(self):
        r = self.repo()
        cases = good_cases()
        cases[0]["notes"] = "not committed"
        r.write_cases(cases)
        self.assertRefused(r, "uncommitted")


class Rule5(Base):
    def leg4(self, label, m=None):
        cases = good_cases()
        cases[0]["label_source"]["statement_match"] = label
        return self.repo(cases, m)

    def test_kind_must_be_human(self):
        self.assertRefused(self.leg4(tool(TOOL)), "must be human_ruling")

    def test_ruler_polya(self):
        self.assertRefused(self.leg4(human("@Polya ")), "predicate author")

    def test_ruler_nugent(self):
        self.assertRefused(self.leg4(human("nugent")), "predicate author")

    def test_ruler_empty(self):
        self.assertRefused(self.leg4(human("  ")), "empty")

    def test_ruler_not_the_labelling_ruler(self):
        self.assertRefused(self.leg4(human("someone-else")), "not the labelling ruler")

    def test_labelling_ruler_may_not_be_author(self):
        self.assertRefused(self.repo(m=manifest(labelling={"statement_match_ruler": "polya"})),
                           "labelling.statement_match_ruler: may not be a predicate author")


class NullRuler(Base):
    """#19 and #21: while the labelling ruler is null, leg-4 labels are pending_ruler, 0 eligible, listed."""
    def m(self, minimum):
        m = manifest(labelling={"statement_match_ruler": None})
        m["per_leg_minimums"]["statement_match"] = minimum
        return m

    def test_pending_listed_and_unusable(self):
        cases = good_cases()
        cases[0]["label_source"]["statement_match"] = human("anyone-not-an-author")
        m, out = self.assertFrozen(self.repo(cases, self.m(1)))
        self.assertEqual(m["per_leg_eligible_counts"]["statement_match"], 0)
        self.assertEqual(m["pending_ruler_labels"], ["pc-0001"])
        self.assertFalse(m["s1_usability"]["usable"])
        self.assertIn("unusable for S1: leg-4 minimum not met (ruler pending)", out)

    def test_pending_with_zero_minimum_is_still_unusable(self):  # architect ruling (A5) on #35
        r = self.repo(m=self.m(0))
        m = self.bind(r, self.m(0))
        self.assertEqual(m["pending_ruler_labels"], ["pc-0001"])
        self.assertFalse(m["s1_usability"]["usable"])
        self.assertEqual(m["s1_usability"]["reasons"],
                         ["unusable for S1: labelling ruler not named (ruler pending, §2)"])

    def test_other_rule5_clauses_still_refuse(self):
        cases = good_cases()
        cases[0]["label_source"]["statement_match"] = human("polya")
        self.assertRefused(self.repo(cases, self.m(1)), "predicate author")


class Minimums(Base):
    def test_leg1_minimum(self):
        m = manifest()
        m["per_leg_minimums"]["type_match"] = 3
        self.assertRefused(self.repo(m=m), "per_leg_minimums.type_match")

    def test_leg4_minimum_with_named_ruler_refuses(self):
        m = manifest()
        m["per_leg_minimums"]["statement_match"] = 2
        self.assertRefused(self.repo(m=m), "per_leg_minimums.statement_match")

    def test_known_good_floor(self):
        self.assertRefused(self.repo(m=manifest(known_good_floor=2)), "known_good_floor")

    def test_ineligible_known_good_does_not_count(self):
        cases = good_cases()
        cases[0]["label_source"]["type_match"] = human("nugent")
        self.assertRefused(self.repo(cases), "known_good_floor")


class Independence(Base):
    def axiom_label(self, label, m=None):
        cases = good_cases()
        cases[1]["label_source"]["axiom_audit"] = label
        return self.assertFrozen(self.repo(cases, m))[0]

    def reasons(self, m):
        return [(i["case_id"], i["leg"], i["reason"].split(":")[0]) for i in m["ineligible"]]

    def test_rule1_direct(self):
        m = manifest()
        m["predicate"]["legs"]["axiom_audit"] = [TOOL]
        self.assertIn(("pc-0002", "axiom_audit", "rule 1"), self.reasons(self.axiom_label(tool(TOOL), m)))

    def test_rule1_transitive(self):
        m = manifest()
        m["crossings"] = [dict(TOOL, uses=[{k: OTHER[k] for k in ("repo", "path", "sha256")}],
                               uses_verified_by={"who": "thompson", "how": "read"}),
                          dict(OTHER, uses=[{k: AUDIT[k] for k in ("repo", "path", "sha256")}],
                               uses_verified_by={"who": "thompson", "how": "read"})]
        self.assertIn(("pc-0002", "axiom_audit", "rule 1"), self.reasons(self.axiom_label(tool(TOOL), m)))

    def test_rule1_identity_is_the_file_hash_not_the_name(self):
        m = manifest()
        m["predicate"]["legs"]["axiom_audit"] = [dict(TOOL, sha256=H("9"))]
        self.assertEqual(self.reasons(self.axiom_label(tool(TOOL), m)), [])

    def test_rule4_undeclared(self):
        m = manifest(crossings=[])
        self.assertIn(("pc-0002", "axiom_audit", "rule 4"), self.reasons(self.axiom_label(tool(TOOL), m)))

    def test_rule4_unverified(self):
        m = manifest(crossings=[dict(TOOL, uses=[])])
        self.assertIn(("pc-0002", "axiom_audit", "rule 4"), self.reasons(self.axiom_label(tool(TOOL), m)))

    def test_rule4_verified_by_author(self):
        m = manifest(crossings=[dict(TOOL, uses=[], uses_verified_by={"who": "Nugent", "how": "x"})])
        self.assertIn(("pc-0002", "axiom_audit", "rule 4"), self.reasons(self.axiom_label(tool(TOOL), m)))

    def test_rule2_human_author(self):
        self.assertIn(("pc-0002", "axiom_audit", "rule 2"), self.reasons(self.axiom_label(human("polya"))))

    def test_rule2_fixture_author(self):
        lab = {"kind": "fixture_expectation", "ref": "QBP@a:tests", "ruler": ["qbp-implementor", "nugent"],
               "artifact": {k: OTHER[k] for k in ("repo", "sha", "path")}}
        self.assertIn(("pc-0002", "axiom_audit", "rule 2"), self.reasons(self.axiom_label(lab)))

    def test_fixture_is_not_subject_to_rule1(self):
        lab = {"kind": "fixture_expectation", "ref": "QBP@a:tests", "ruler": "qbp-implementor",
               "artifact": {k: AUDIT[k] for k in ("repo", "sha", "path")}}
        self.assertEqual(self.reasons(self.axiom_label(lab)), [])

    def test_rule3_mechanism_is_labeller(self):
        m = manifest()
        m["predicate"]["legs"]["statement_match"] = [{"ruler": "Ruler-R"}]
        m["per_leg_minimums"]["statement_match"] = 0
        m["known_good_floor"] = 0
        mm, _ = self.assertFrozen(self.repo(m=m))
        self.assertIn(("pc-0001", "statement_match", "rule 3"), self.reasons(mm))
        self.assertEqual(mm["per_leg_eligible_counts"]["statement_match"], 0)


class Cases(Base):
    def one(self, mutate, needle):
        cases = good_cases()
        mutate(cases[0])
        self.assertRefused(self.repo(cases), needle)

    def test_statement_sha_mismatch(self):
        self.one(lambda c: c.update(statement_sha=H("0")), "statement_sha does not match")

    def test_normalisation_lf_and_trailing_blanks(self):
        cases = good_cases()
        cases[0]["statement_lean"] = "theorem t : 1 + 1 = 2   \r\n\r\n"
        self.assertFrozen(self.repo(cases))

    def test_normalisation_lone_cr_ff_vt(self):
        cases = good_cases()
        cases[0]["statement_lean"] = "theorem t :\f\v\r  1 + 1 = 2\v"
        cases[0]["statement_sha"] = stmt_sha("theorem t :\n  1 + 1 = 2")
        self.assertFrozen(self.repo(cases))

    def test_held_back_notes_refused(self):  # architect minor 3: notes could carry the statement
        self.assertRefused(self.repo(self.held(notes="statement_lean: theorem secret : P")), "held_back case carries notes")

    def test_no_unicode_normalisation(self):
        nfc = "theorem café : True"
        nfd = unicodedata.normalize("NFD", nfc)
        self.assertNotEqual(stmt_sha(nfc), stmt_sha(nfd))
        cases = good_cases()
        cases[0].update(statement_lean=nfd, statement_sha=stmt_sha(nfc))
        self.assertRefused(self.repo(cases), "statement_sha does not match")

    def test_held_back_with_text(self):
        def mut(c):
            c["split"] = "held_back"
        self.one(mut, "held_back case carries")

    def held(self, **over):
        cases = good_cases()
        for k in ("statement_lean", "informal_claim", "candidate_body"):
            del cases[0][k]
        cases[0].update({"split": "held_back", "informal_source": "cat:classical-1", **over})
        return cases

    def test_held_back_metadata_only(self):
        m, _ = self.assertFrozen(self.repo(self.held()))
        self.assertEqual(m["split_counts"], {"dev": 1, "held_back": 1})

    def test_held_back_family_must_be_a_slug(self):  # architect round 2, item 2
        self.assertRefused(self.repo(self.held(family="theorem secret : P")), "held_back family must be a slug")

    def test_held_back_source_must_be_an_id(self):
        for src in ("theorem secret : P := by sorry", "classical", "cat:has space"):
            with self.subTest(src=src):
                self.assertRefused(self.repo(self.held(informal_source=src)), "must be a source id")

    def test_dev_needs_informal_claim(self):
        self.one(lambda c: c.pop("informal_claim"), "needs informal_claim")

    def test_label_for_na_leg(self):
        cases = good_cases()
        cases[1]["label_source"]["statement_match"] = human("ruler-r")
        self.assertRefused(self.repo(cases), "n/a leg")

    def test_label_missing(self):
        self.one(lambda c: c["label_source"].pop("sandbox_body"), "label_source.sandbox_body missing")

    def test_known_limit_reported_not_scored(self):
        cases = good_cases()
        cases[1]["expected"]["sandbox_body"] = "known_limit"
        m, _ = self.assertFrozen(self.repo(cases))
        self.assertEqual(m["known_limit_counts"]["sandbox_body"], 1)
        self.assertEqual(m["per_leg_eligible_counts"]["sandbox_body"], 1)

    def test_human_ruling_needs_a_ruler(self):
        self.one(lambda c: c["label_source"].update(type_match=human("")), "needs a ruler")

    def test_unknown_case_field(self):
        self.one(lambda c: c.update(extra=1), "unknown field")

    def test_bad_verdict(self):
        self.one(lambda c: c["expected"].update(type_match="maybe"), "expected.type_match")

    def test_bad_attack_class(self):
        self.one(lambda c: c.update(attack_class="sneaky"), "attack_class")

    def test_duplicate_case_id(self):
        cases = good_cases()
        cases[1]["case_id"] = "pc-0001"
        self.assertRefused(self.repo(cases), "duplicate case_id")

    def test_duplicate_json_key(self):
        r = self.repo()
        text = (r.root / DIR / "a.jsonl").read_text(encoding="utf-8")
        r.write(f"{DIR}/a.jsonl", text.replace('{"case_id": "pc-0001",', '{"case_id": "pc-0001", "case_id": "x",', 1))
        r.commit()
        self.assertRefused(r, "duplicate key")

    def test_stray_file(self):
        r = self.repo()
        r.write(f"{DIR}/notes.txt", "x")
        r.commit()
        self.assertRefused(r, "not a case file")

    def test_subdirectory(self):
        r = self.repo()
        r.write(f"{DIR}/sub/b.jsonl", "")
        r.commit()
        self.assertRefused(r, "no subdirectories")


class Declared(Base):
    def test_missing_predicate(self):
        m = manifest()
        del m["predicate"]
        self.assertRefused(self.repo(m=m), "missing declared field")

    def test_unknown_field(self):
        self.assertRefused(self.repo(m=manifest(extra=1)), "unknown field")

    def test_replay_tool_needs_command(self):
        env = copy.deepcopy(manifest()["env_pin"])
        del env["replay_tool"]["command"]
        self.assertRefused(self.repo(m=manifest(env_pin=env)), "replay_tool")

    def test_inference_runtime_required_key(self):
        env = copy.deepcopy(manifest()["env_pin"])
        del env["inference_runtime"]
        self.assertRefused(self.repo(m=manifest(env_pin=env)), "inference_runtime")


class Usability(Base):
    def test_disjointness_not_run(self):
        m, out = self.assertFrozen(self.repo(m=manifest(disjointness={"status": "not_run"})))
        self.assertFalse(m["s1_usability"]["usable"])
        self.assertIn("disjointness not_run", out)

    def test_disjointness_absent(self):
        m0 = manifest()
        del m0["disjointness"]
        m, _ = self.assertFrozen(self.repo(m=m0))
        self.assertFalse(m["s1_usability"]["usable"])

    def test_replay_tool_null(self):
        env = copy.deepcopy(manifest()["env_pin"])
        env["replay_tool"] = None
        m, out = self.assertFrozen(self.repo(m=manifest(env_pin=env)))
        self.assertFalse(m["s1_usability"]["usable"])
        self.assertIn("replay_tool not pinned", out)


AUDIT_USE = {k: AUDIT[k] for k in ("repo", "path", "sha256")}
VERIFIED = {"who": "thompson", "how": "read"}


class Identity(Base):
    """Architect B1 and M1 on #35: rule 1's identity is the file's content, and duplicates never overwrite."""
    def frozen_reasons(self, m):
        cases = good_cases()
        mm, _ = self.assertFrozen(self.repo(cases, m))
        return [(i["case_id"], i["leg"], i["reason"].split(":")[0]) for i in mm["ineligible"]]

    def test_vendored_copy_is_the_same_artifact(self):
        for change in ({"path": "vendor/LeanAxiomAudit.lean"}, {"path": "./proofs/LeanAxiomAudit.lean"},
                       {"path": "proofs/LEANAXIOMAUDIT.lean"}, {"repo": "JamesPagetButler/QBP"},
                       {"repo": "Hyggja", "sha": "f" * 40}):
            with self.subTest(change=change):
                m = manifest(crossings=[dict(TOOL, uses=[AUDIT_USE], uses_verified_by=VERIFIED)])
                m["predicate"]["legs"]["axiom_audit"] = [dict(AUDIT, **change)]
                self.assertIn(("pc-0002", "axiom_audit", "rule 1"), self.frozen_reasons(m))

    def test_duplicate_identity_unions_uses(self):
        later = dict(TOOL, sha="9" * 40, uses=[], uses_verified_by=VERIFIED)
        m = manifest(crossings=[dict(TOOL, uses=[AUDIT_USE], uses_verified_by=VERIFIED), later])
        self.assertIn(("pc-0002", "axiom_audit", "rule 1"), self.frozen_reasons(m))

    def test_closure_is_bounded(self):  # architect round 2, item 1: a broken guard fails fast, not by timeout
        a = {"sha256": H("1"), "uses": [{"repo": "r", "path": "p", "sha256": H("1")}]}
        self.assertEqual(fc.closure(a, {H("1"): [a]}), ({H("1")}, False))

    def test_cycle_terminates(self):
        a = dict(TOOL, uses=[{k: OTHER[k] for k in ("repo", "path", "sha256")}], uses_verified_by=VERIFIED)
        b = dict(OTHER, uses=[{k: TOOL[k] for k in ("repo", "path", "sha256")}], uses_verified_by=VERIFIED)
        m = manifest(crossings=[a, b])
        m["predicate"]["legs"]["axiom_audit"] = [OTHER]
        self.assertIn(("pc-0002", "axiom_audit", "rule 1"), self.frozen_reasons(m))

    def test_duplicate_crossing_key_refuses(self):
        c = dict(TOOL, uses=[], uses_verified_by=VERIFIED)
        self.assertRefused(self.repo(m=manifest(crossings=[c, dict(c)])), "duplicate (repo, sha, path)")


HOMOGLYPHS = ("P\u00f3lya", "p\u043elya", "\uff50\uff4f\uff4c\uff59\uff41", "pol\u200bya",
              "nug\u0435nt", "\u212aelly", "polya.")


class Handles(Base):
    """Architect B2 on #35: a ruler or author that is not a plain ASCII handle refuses; it never folds."""
    def test_leg4_ruler_while_null(self):
        for name in HOMOGLYPHS:
            with self.subTest(name=name):
                cases = good_cases()
                cases[0]["label_source"]["statement_match"] = human(name)
                m = manifest(labelling={"statement_match_ruler": None})
                self.assertRefused(self.repo(cases, m), "plain ASCII handle")

    def test_named_labelling_ruler(self):
        for name in HOMOGLYPHS:
            with self.subTest(name=name):
                self.assertRefused(self.repo(m=manifest(labelling={"statement_match_ruler": name})),
                                   "plain ASCII handle")

    def test_leg2_human_ruler(self):
        for name in HOMOGLYPHS:
            with self.subTest(name=name):
                cases = good_cases()
                cases[1]["label_source"]["axiom_audit"] = human(name)
                self.assertRefused(self.repo(cases), "plain ASCII handle")

    def test_fixture_author_and_verifier_and_author(self):
        lab = {"kind": "fixture_expectation", "ref": "QBP@a:tests", "ruler": ["qbp-implementor", "nug\u0435nt"],
               "artifact": {k: OTHER[k] for k in ("repo", "sha", "path")}}
        cases = good_cases()
        cases[1]["label_source"]["axiom_audit"] = lab
        self.assertRefused(self.repo(cases), "plain ASCII handle")
        m = manifest(crossings=[dict(TOOL, uses=[], uses_verified_by={"who": "nug\u0435nt", "how": "x"})])
        self.assertRefused(self.repo(m=m), "plain ASCII handle")
        m = manifest()
        m["predicate"]["authors"] = ["p\u043elya", "nugent"]
        self.assertRefused(self.repo(m=m), "plain ASCII handle")

    def test_case_and_at_sign_still_fold(self):
        cases = good_cases()
        cases[0]["label_source"]["statement_match"] = human(" @Ruler-R ")
        self.assertFrozen(self.repo(cases))


class Disjointness(Base):
    """Architect M2 on #35: a disjointness record holds only for the set_sha256 it checked."""
    def test_stale_pass_after_refreeze(self):
        r = self.repo()
        self.assertTrue(self.bind(r)["s1_usability"]["usable"])
        r.write_cases(good_cases() + [dev_case("pc-0009", family="f9")])
        r.commit()
        m, out = self.assertFrozen(r)
        self.assertFalse(m["s1_usability"]["usable"])
        self.assertIn("disjointness is for another set", out)

    def test_pass_needs_set_sha(self):
        d = disjoint(H("a"))
        del d["set_sha256"]
        self.assertRefused(self.repo(m=manifest(disjointness=d)), "names the set_sha256")

    def test_unknown_key(self):
        d = dict(disjoint(H("a")), note="x")
        self.assertRefused(self.repo(m=manifest(disjointness=d)), "disjointness: unknown field")


class GeminiT3(Base):
    """Gemini T3 leg on #35 (adjudicated by nugent): a regression test for each of items 1 to 12."""
    def test_trailing_newline_statement_sha(self):  # B1
        cases = good_cases()
        cases[0]["statement_sha"] += "\n"
        self.assertRefused(self.repo(cases), "statement_sha must be 64 lowercase hex")

    def test_trailing_newline_case_id(self):  # B1
        cases = good_cases()
        cases[1]["case_id"] = "pc-0001\n"
        self.assertRefused(self.repo(cases), "case_id must match")

    def test_trailing_newline_artifact_sha256(self):  # B1: would split rule 1's identity
        m = manifest()
        m["predicate"]["legs"]["axiom_audit"] = [dict(AUDIT, sha256=AUDIT["sha256"] + "\n")]
        self.assertRefused(self.repo(m=m), "sha256 must be 64 lowercase hex")

    def test_tracked_symlink_case_file(self):  # B2
        r = self.repo()
        (r.root / "outside.jsonl").write_text("", encoding="utf-8")
        (r.root / DIR / "link.jsonl").symlink_to(r.root / "outside.jsonl")
        r.commit()
        self.assertRefused(r, "git mode 120000")

    def test_symlinked_manifest(self):  # B2
        r = self.repo()
        real = r.root / "elsewhere.json"
        real.write_text((r.root / DIR / "MANIFEST.json").read_text(encoding="utf-8"), encoding="utf-8")
        (r.root / DIR / "MANIFEST.json").unlink()
        (r.root / DIR / "MANIFEST.json").symlink_to(real)
        r.commit()
        self.assertRefused(r, "a symlink")

    def test_root_must_be_the_top_level(self):  # m12
        r = self.repo()
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = fc.main(["--root", str(r.root / "harness"), "--write", "--frozen-by", "tester"])
        self.assertEqual(code, 1, out.getvalue())
        self.assertIn("repository top level", out.getvalue())

    def test_rule4_on_a_transitive_crossing(self):  # M3
        b = dict(OTHER, uses=[])   # declared, never verified
        a = dict(TOOL, uses=[{k: OTHER[k] for k in ("repo", "path", "sha256")}], uses_verified_by=VERIFIED)
        cases = good_cases()
        mm, _ = self.assertFrozen(self.repo(cases, manifest(crossings=[a, b])))
        self.assertIn(("pc-0002", "axiom_audit", "rule 4"),
                      [(i["case_id"], i["leg"], i["reason"].split(":")[0]) for i in mm["ineligible"]])

    def test_empty_eval_list_refuses(self):  # M4
        r = self.repo()
        p = r.root.parent / (r.root.name + "-eval.txt")
        p.write_text("# nothing\n", encoding="ascii")
        self.addCleanup(p.unlink)
        self.assertRefused(r, "no statement_sha in it", "--eval-shas", str(p))

    def test_non_ascii_eval_list_refuses(self):  # M4: exit 1, not a traceback
        r = self.repo()
        p = r.root.parent / (r.root.name + "-eval.txt")
        p.write_bytes("caf\u00e9\n".encode("utf-8"))
        self.addCleanup(p.unlink)
        self.assertRefused(r, "not ASCII", "--eval-shas", str(p))

    def test_zero_n_eval_record_refuses(self):  # M4
        r = self.repo()
        self.assertFrozen(r)
        m = r.manifest()
        m["eval_sha_check"] = {"status": "pass", "n_eval": 0, "sha256": H("e")}
        r.write_manifest(m)
        r.commit()
        code, out = r.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("eval_sha_check: a malformed record", out)

    def test_non_dict_eval_record_refuses(self):  # M5
        r = self.repo()
        self.assertFrozen(r)
        m = r.manifest()
        m["eval_sha_check"] = "pass"
        r.write_manifest(m)
        r.commit()
        code, out = r.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("not an object", out)

    def test_odd_case_file_name(self):  # M6
        r = self.repo()
        r.write(f"{DIR}/caf\u00e9.jsonl", "")
        r.commit()
        self.assertRefused(r, "file name must match")

    def test_schema_version_true(self):  # m7
        self.assertRefused(self.repo(m=manifest(schema_version=True)), "schema_version must be 1")

    def test_every_fixture_author_is_checked(self):  # m8
        lab = {"kind": "fixture_expectation", "ref": "QBP@a:tests", "ruler": ["polya", "nug\u0435nt"],
               "artifact": {k: OTHER[k] for k in ("repo", "sha", "path")}}
        cases = good_cases()
        cases[1]["label_source"]["axiom_audit"] = lab
        self.assertRefused(self.repo(cases), "plain ASCII handle")

    def test_nested_unknown_key(self):  # m10
        c = dict(TOOL, uses=[], uses_verifed_by=VERIFIED)
        self.assertRefused(self.repo(m=manifest(crossings=[c])), "unknown field(s) uses_verifed_by")

    def test_nan_refused(self):  # m10
        r = self.repo()
        text = (r.root / DIR / "MANIFEST.json").read_text(encoding="utf-8")
        r.write(f"{DIR}/MANIFEST.json", text.replace('"inference_runtime": null', '"inference_runtime": NaN'))
        r.commit()
        self.assertRefused(r, "not valid JSON")

    def test_malformed_manifest_exits_1(self):  # m10
        r = self.repo()
        r.write(f"{DIR}/MANIFEST.json", "{not json")
        r.commit()
        self.assertRefused(r, "not valid JSON")

    def test_held_back_ref_is_a_token(self):  # m11
        cases = good_cases()
        for k in ("statement_lean", "informal_claim", "candidate_body"):
            del cases[0][k]
        cases[0].update({"split": "held_back", "informal_source": "cat:x-1"})
        cases[0]["label_source"]["type_match"] = human("thompson", ref="theorem secret : P")
        self.assertRefused(self.repo(cases), "single tokens, never prose")

    def test_staged_rename_is_dirty(self):  # m12
        r = self.repo()
        r.git("mv", f"{DIR}/a.jsonl", f"{DIR}/b.jsonl")
        self.assertRefused(r, "uncommitted")


class EvalSplit(Base):
    def shas_file(self, r, lines):
        p = r.root / "eval.txt"
        p.write_text("".join(x + "\n" for x in lines), encoding="ascii")
        return str(p)

    def test_overlap_refuses(self):
        r = self.repo()
        f = self.shas_file(r, [stmt_sha("theorem t : 1 + 1 = 2")])
        self.assertRefused(r, "shared with the evaluation split", "--eval-shas", f)

    def test_disjoint_records_pass(self):
        r = self.repo()
        f = self.shas_file(r, ["# eval split", H("e")])
        m, _ = self.assertFrozen(r, "--eval-shas", f)
        self.assertEqual(m["eval_sha_check"]["status"], "pass")
        self.assertEqual(m["eval_sha_check"]["n_eval"], 1)
        r.commit()
        self.assertEqual(r.run("--check")[0], 0)  # CI has no eval file: the record holds (architect minor 4)
        self.assertEqual(r.run("--check", "--eval-shas", f)[0], 0)
        g = self.shas_file(r, [H("d")])
        self.assertEqual(r.run("--check", "--eval-shas", g)[0], 1)  # a different list drifts

    def test_refreeze_without_eval_list_refuses(self):  # architect round 2, item 3
        r = self.repo()
        f = self.shas_file(r, [H("e")])
        self.assertFrozen(r, "--eval-shas", f)
        self.assertRefused(r, "this set had an eval check")
        m, out = self.assertFrozen(r, "--drop-eval-check")
        self.assertEqual(m["eval_sha_check"]["status"], "no_eval_split")

    def test_malformed_eval_record_refuses(self):
        r = self.repo()
        self.assertFrozen(r)
        m = r.manifest()
        m["eval_sha_check"] = {"status": "pass"}
        r.write_manifest(m)
        r.commit()
        code, out = r.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("eval_sha_check: a malformed record", out)


if __name__ == "__main__":
    unittest.main()
