"""Tests for scripts/census.py (Hyggja#29). stdlib unittest; no Lean.

The fixture below is written by hand, and so is every expected count and name (architect, #29: expected values
are never computed by census.py). Each guard has a planted violation (tests/mutants_census.py).

    python3 -m unittest discover -s tests -v
"""
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("census", HERE.parent / "scripts" / "census.py")
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)

FIXTURE = """import Mathlib.Logic.Basic

/-! # Module doc mentioning theorem fake_module_doc : True -/

namespace Alpha

variable (n : Nat)

/-- doc: theorem fake_doc : False -/
theorem t_plain : n = n := rfl

lemma l_multiline
    (a b : Nat)
    (h : a = b) :
    b = a := by
  exact h.symm

/- outer /- nested theorem fake_nested : 1 = 2 -/ still comment
theorem fake_in_block : True := trivial -/

-- theorem fake_line_comment : True := trivial

private theorem t_private : True := trivial

protected lemma l_protected : True := by
  sorry

@[simp]
theorem t_attr_own_line : (1 : Nat) + 0 = 1 := rfl

@[simp, norm_cast] theorem t_attr_same_line : True := by native_decide

def d_string : String := "theorem fake_string : True"

def d_multiline_string : String := "line one
theorem fake_string_line : True"

def d_char : Char := '"'

theorem t_default (x : Nat := 0) : x = x := rfl

theorem t_prime (h' : True) : True := h'

section Inner
open Nat
variable {m : Nat}

theorem t_in_section : m = m := rfl

end Inner

open Classical in
theorem t_open_in_next_line : True := trivial

open Classical in theorem t_open_in_same_line : True := trivial

mutual
  theorem t_mutual_a : True := trivial
  theorem t_mutual_b : True := trivial
end

theorem t_match : (n : Nat) → n + 0 = n
  | 0 => rfl
  | k + 1 => rfl

theorem _root_.t_root : True := trivial

@[to_additive]
theorem t_mul_one : True := trivial

structure S where
  x : Nat
  deriving Repr

instance instS : Inhabited S := ⟨⟨0⟩⟩

instance : Inhabited Nat := ⟨0⟩

example : True := trivial

end Alpha
"""

# hand-counted from FIXTURE above
COUNTED = {"Alpha.t_plain", "Alpha.l_multiline", "Alpha.t_private", "Alpha.l_protected", "Alpha.t_attr_own_line",
           "Alpha.t_attr_same_line", "Alpha.t_prime", "Alpha.t_in_section", "Alpha.t_open_in_next_line",
           "Alpha.t_open_in_same_line", "Alpha.t_mutual_a", "Alpha.t_mutual_b", "Alpha.t_match", "t_root",
           "Alpha.t_mul_one", "Alpha.t_default"}
LOCAL_SORRY = {"Alpha.l_protected", "Alpha.t_attr_same_line"}
ALL_DECLS = 23   # the 16 above, plus d_string, d_multiline_string, d_char, S, instS, an anonymous instance, an example


def scan():
    decls, gen = cs.scan_file(FIXTURE)
    return {d["name"]: d for d in decls if d["name"]}, decls, gen


class Scanner(unittest.TestCase):
    def test_counted_names(self):
        by, decls, _ = scan()
        self.assertEqual({d["name"] for d in decls if d["kind"] in ("theorem", "lemma")}, COUNTED)
        self.assertEqual(len(decls), ALL_DECLS)

    def test_comments_and_strings_never_count(self):
        _, decls, _ = scan()
        names = " ".join(d["name"] for d in decls)
        for fake in ("fake_module_doc", "fake_doc", "fake_nested", "fake_in_block", "fake_line_comment", "fake_string", "fake_string_line"):
            self.assertNotIn(fake, names)

    def test_local_sorry(self):
        _, decls, _ = scan()
        self.assertEqual({d["name"] for d in decls if d["local_sorry"]}, LOCAL_SORRY)

    def test_multiline_statement(self):
        by, _, _ = scan()
        self.assertEqual(by["Alpha.l_multiline"]["statement_text"], "(a b : Nat) (h : a = b) : b = a")
        self.assertEqual(by["Alpha.t_plain"]["statement_text"], ": n = n")

    def test_match_statement_stops_at_bar(self):
        by, _, _ = scan()
        self.assertEqual(by["Alpha.t_match"]["statement_text"], ": (n : Nat) → n + 0 = n")

    def test_statement_respects_brackets_and_where(self):
        by, _, _ = scan()
        self.assertEqual(by["Alpha.t_default"]["statement_text"], "(x : Nat := 0) : x = x")
        self.assertEqual(by["Alpha.S"]["statement_text"], "")

    def test_text_sha_is_of_the_statement_only(self):
        by, _, _ = scan()
        import hashlib
        self.assertEqual(by["Alpha.t_plain"]["source_text_sha"], hashlib.sha256(b": n = n\n").hexdigest())
        self.assertEqual(by["Alpha.t_private"]["source_text_sha"], by["t_root"]["source_text_sha"])

    def test_context(self):
        by, _, _ = scan()
        self.assertEqual(by["Alpha.t_plain"]["context"],
                         {"namespace": "Alpha", "opens": [], "variables": ["variable (n : Nat)"]})
        self.assertEqual(by["Alpha.t_in_section"]["context"],
                         {"namespace": "Alpha", "opens": ["open Nat"],
                          "variables": ["variable (n : Nat)", "variable {m : Nat}"]})
        self.assertEqual(by["Alpha.t_open_in_next_line"]["context"]["opens"], [])

    def test_modifiers_and_attributes(self):
        by, _, _ = scan()
        self.assertEqual(by["Alpha.t_private"]["modifiers"], ["private"])
        self.assertEqual(by["Alpha.l_protected"]["modifiers"], ["protected"])
        self.assertEqual(by["Alpha.t_attr_own_line"]["attributes"], ["simp"])
        self.assertEqual(by["Alpha.t_attr_same_line"]["attributes"], ["simp, norm_cast"])

    def test_generated_attributes_counted(self):
        _, _, gen = scan()
        self.assertEqual(gen, {"to_additive": 1, "simps": 0, "deriving": 1})

    def test_kinds(self):
        _, decls, _ = scan()
        kinds = sorted(d["kind"] for d in decls if d["kind"] not in ("theorem", "lemma"))
        self.assertEqual(kinds, ["def", "def", "def", "example", "instance", "instance", "structure"])

    def test_no_type_fingerprint_field(self):  # absent by design until op 4 (nugent and architect, #29 Q2)
        _, decls, _ = scan()
        self.assertTrue(all("type_fingerprint" not in d and "statement_sha" not in d for d in decls))


class Sources(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.repo, self.out = base / "repo", base / "out"
        self.repo.mkdir()
        g = lambda *a: subprocess.run(["git", "-C", str(self.repo), *a], check=True, capture_output=True)  # noqa
        g("init", "-q")
        g("config", "user.email", "t@example.invalid")
        g("config", "user.name", "t")
        (self.repo / "A.lean").write_text(FIXTURE, encoding="utf-8")
        (self.repo / "test").mkdir()
        (self.repo / "test" / "T.lean").write_text("theorem in_test : True := trivial\n", encoding="utf-8")
        (self.repo / "notes.md").write_text("theorem not_lean : True\n", encoding="utf-8")
        g("add", "-A")
        g("commit", "-q", "-m", "x")
        self.commit = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "HEAD"], check=True,
                                     capture_output=True, text=True).stdout.strip()
        # an edit after the pin: the census must read the commit, not the working tree
        (self.repo / "A.lean").write_text("theorem only_in_worktree : True := trivial\n", encoding="utf-8")
        self.g = g

    def sources(self, **over):
        s = {"name": "fix", "commit": self.commit, "visibility": "private", "licence": "Apache-2.0",
             "exclude": ["test/"]}
        s.update(over)
        p = Path(self.tmp.name) / "sources.json"
        p.write_text(json.dumps({"schema_version": 1, "sources": [s]}), encoding="utf-8")
        return str(p)

    def run_census(self, *extra, sources=None):
        return cs.main(["--sources", sources or self.sources(), "--checkout", f"fix={self.repo}",
                        "--out", str(self.out), *extra])

    def summary(self):
        return json.loads((self.out / "summary.json").read_text(encoding="utf-8"))

    def records(self):
        return [json.loads(x) for x in (self.out / "declarations.jsonl").read_text(encoding="utf-8").splitlines()]

    def test_counts_at_the_pinned_commit(self):
        self.assertEqual(self.run_census(), 0)
        c = self.summary()["sources"]["fix"]
        self.assertEqual(c["files"], 1)              # test/ excluded; notes.md is not Lean
        self.assertEqual(c["declarations"], ALL_DECLS)
        self.assertEqual(c["theorem_lemma"], 16)
        self.assertEqual(c["theorem_lemma_no_local_sorry"], 14)
        self.assertIsNone(c["theorem_lemma_cth_linked"])
        self.assertEqual(c["generated_attributes"], {"to_additive": 1, "simps": 0, "deriving": 1})
        names = {r["name"] for r in self.records()}
        self.assertNotIn("only_in_worktree", names)
        self.assertNotIn("in_test", names)

    def test_unknown_unless_audited(self):
        self.run_census()
        for r in self.records():
            self.assertEqual((r["sorry_free"], r["axioms"], r["cth_linked"]), ("unknown", "unknown", "unknown"))
            self.assertEqual(r["visibility"], "private")

    def test_audit_joined_only_at_the_same_commit(self):
        a = Path(self.tmp.name) / "audit.json"
        a.write_text(json.dumps({"commit": self.commit, "declarations": {
            "Alpha.t_plain": {"sorry_free": True, "axioms": ["propext"]}}}), encoding="utf-8")
        self.assertEqual(self.run_census("--audit", f"fix={a}"), 0)
        by = {r["name"]: r for r in self.records()}
        self.assertEqual((by["Alpha.t_plain"]["sorry_free"], by["Alpha.t_plain"]["axioms"]), (True, ["propext"]))
        self.assertEqual(by["Alpha.t_prime"]["sorry_free"], "unknown")
        self.assertEqual(self.summary()["sources"]["fix"]["audited_sorry_free"], 1)

    def test_stale_audit_is_listed_not_joined(self):
        a = Path(self.tmp.name) / "audit.json"
        a.write_text(json.dumps({"commit": "f" * 40, "declarations": {
            "Alpha.t_plain": {"sorry_free": True, "axioms": []}}}), encoding="utf-8")
        self.assertEqual(self.run_census("--audit", f"fix={a}"), 0)
        by = {r["name"]: r for r in self.records()}
        self.assertEqual(by["Alpha.t_plain"]["sorry_free"], "unknown")
        self.assertEqual(self.summary()["stale_audits"]["fix"]["commit"], "f" * 40)

    def test_cth_column(self):
        c = Path(self.tmp.name) / "cth.txt"
        c.write_text("# linked\nAlpha.t_plain\nAlpha.d_string\n", encoding="utf-8")
        self.assertEqual(self.run_census("--cth", f"fix={c}"), 0)
        self.assertEqual(self.summary()["sources"]["fix"]["theorem_lemma_cth_linked"], 1)

    def test_deterministic(self):
        self.run_census()
        first = self.summary()["declarations_sha256"]
        self.run_census()
        self.assertEqual(self.summary()["declarations_sha256"], first)

    def test_a_ref_is_not_a_pin(self):  # HEAD resolves, so only the 40-hex rule can refuse it
        self.assertEqual(self.run_census(sources=self.sources(commit="HEAD")), 1)

    def test_missing_commit_refuses(self):
        self.assertEqual(self.run_census(sources=self.sources(commit="e" * 40)), 1)

    def test_out_inside_a_repo_refuses(self):
        self.out = self.repo / "out"
        self.assertEqual(self.run_census(), 1)
        self.assertEqual(self.run_census("--allow-out-in-repo"), 0)

    def test_missing_checkout_refuses(self):
        self.assertEqual(cs.main(["--sources", self.sources(), "--out", str(self.out)]), 1)

    def test_unknown_source_flag_refuses(self):
        self.assertEqual(self.run_census("--cth", "other=/x"), 1)

    def test_files_jsonl_per_file_counts(self):  # what the hand count is compared against
        self.run_census()
        rows = [json.loads(x) for x in (self.out / "files.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(rows, [{"source": "fix", "path": "A.lean", "declarations": ALL_DECLS, "theorem_lemma": 16}])

    def draw(self, *extra):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cs.main(["--sources", self.sources(exclude=[]), "--checkout", f"fix={self.repo}", *extra])
        return code, buf.getvalue()

    def test_draw_is_seeded_and_scanner_free(self):
        code, out = self.draw("--draw", "2", "--seed", "7")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["draw"], [{"source": "fix", "path": "A.lean"},
                                                   {"source": "fix", "path": "test/T.lean"}])
        self.assertEqual(self.draw("--draw", "1", "--seed", "7")[1], self.draw("--draw", "1", "--seed", "7")[1])
        self.assertFalse(self.out.exists())   # a draw writes nothing

    def test_draw_needs_a_seed(self):
        self.assertEqual(self.draw("--draw", "1")[0], 1)

    def test_draw_bounded(self):
        self.assertEqual(self.draw("--draw", "3", "--seed", "1")[0], 1)

    def test_licence_required(self):
        self.assertEqual(self.run_census(sources=self.sources(licence="")), 1)


if __name__ == "__main__":
    unittest.main()
