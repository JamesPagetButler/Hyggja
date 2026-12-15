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


# Gemini T3 on #36: each input it named, hand-counted below
FIXTURE2 = r'''namespace Beta

theorem g_anon_sorry : True ∧ True := ⟨sorry, trivial⟩

theorem g_proj_sorry (h : True) : True := sorry.elim

theorem g_tactic_open : True := by
  open Classical in
  sorry

theorem g_admit : True := by admit

macro "mk " n:ident : command =>
  `(theorem $n : True := trivial)

/-- inline doc -/ theorem g_inline_doc : True := trivial

mutual
    theorem g_mut4_a : True := trivial
    theorem g_mut4_b : True := by
      exact trivial
end

def g_raw1 : String := r#"\"#

theorem g_after_raw : True := trivial

def g_raw2 : String := r#"one " quote
theorem fake_in_raw : True := trivial"#

set_option linter.unusedVariables false in theorem g_set_option : True := trivial

open Classical in @[simp] theorem g_open_attr : True := trivial

open Classical in open Nat in theorem g_double_open : True := trivial

@[to_additive
  (attr := simp)]
theorem g_attr_multi : True := trivial

@[simps] def g_simps : Nat := 0

theorem g_str_abc : "abc".length = 3 := rfl

theorem g_str_xyz : "xyz".length = 3 := rfl

theorem g_univ.{u} {α : Sort u} (a : α) : a = a := rfl

theorem «g guillemet» : True := trivial

theorem g_bar : Nat → True | _ => sorry

theorem g_let (n : Nat) :
    let m := n + 1
    m > n := by
  exact Nat.lt_succ_self n

theorem g_clean : True := trivial

irreducible_def g_wip : Nat := sorry

instance (priority := 100) g_inst : Inhabited Nat := ⟨0⟩

end Beta

namespace A.B
theorem g_ab : True := trivial
end B
theorem g_a : True := trivial
end A

namespace C.D
theorem g_cd : True := trivial
end C.D
theorem g_top : True := trivial
'''

COUNTED2 = {"Beta.g_anon_sorry", "Beta.g_proj_sorry", "Beta.g_tactic_open", "Beta.g_admit", "Beta.g_inline_doc",
            "Beta.g_mut4_a", "Beta.g_mut4_b", "Beta.g_after_raw", "Beta.g_set_option", "Beta.g_open_attr",
            "Beta.g_double_open", "Beta.g_attr_multi", "Beta.g_str_abc", "Beta.g_str_xyz", "Beta.g_univ",
            "Beta.«g guillemet»", "Beta.g_bar", "Beta.g_let", "Beta.g_clean", "A.B.g_ab", "A.g_a",
            "C.D.g_cd", "g_top"}
LOCAL_SORRY2 = {"Beta.g_anon_sorry", "Beta.g_proj_sorry", "Beta.g_tactic_open", "Beta.g_admit", "Beta.g_bar"}
ALL_DECLS2 = 27   # the 23 above, plus g_raw1, g_raw2, g_simps, g_inst (no macro, no irreducible_def)


def scan2():
    decls, gen = cs.scan_file(FIXTURE2)
    return {d["name"]: d for d in decls if d["name"]}, decls, gen


class GeminiScanner(unittest.TestCase):
    """Gemini T3 leg on #36, B1-B3, M1-M3, m2, m4: the inputs it named, with hand-written expectations."""
    def test_counted_and_no_phantoms(self):
        by, decls, _ = scan2()
        self.assertEqual({d["name"] for d in decls if d["kind"] in ("theorem", "lemma")}, COUNTED2)
        self.assertEqual(len(decls), ALL_DECLS2)
        self.assertFalse(any("fake_in_raw" in d["name"] or "$n" in d["name"] for d in decls))

    def test_local_sorry(self):  # B1 (⟨sorry⟩, sorry.elim), B2 (tactic open … in), admit, M3 (same-line |), m2
        _, decls, _ = scan2()
        self.assertEqual({d["name"] for d in decls if d["local_sorry"]}, LOCAL_SORRY2)

    def test_bom(self):  # B1
        decls, _ = cs.scan_file("\ufefftheorem t_bom : True := trivial\n")
        self.assertEqual([d["name"] for d in decls], ["t_bom"])

    def test_statements_keep_strings(self):  # M1
        by, _, _ = scan2()
        self.assertEqual(by["Beta.g_str_abc"]["statement_text"], ': "abc".length = 3')
        self.assertNotEqual(by["Beta.g_str_abc"]["source_text_sha"], by["Beta.g_str_xyz"]["source_text_sha"])

    def test_names(self):  # M2
        by, _, _ = scan2()
        self.assertEqual(by["Beta.g_univ"]["statement_text"], "{α : Sort u} (a : α) : a = a")
        self.assertEqual(by["Beta.«g guillemet»"]["statement_text"], ": True")
        self.assertIn("Beta.g_inst", by)

    def test_signature_ends(self):  # M3
        by, _, _ = scan2()
        self.assertEqual(by["Beta.g_bar"]["statement_text"], ": Nat → True")
        self.assertEqual(by["Beta.g_let"]["statement_text"], "(n : Nat) : let m := n + 1 m > n")

    def test_prefixes(self):  # B3, m4
        by, _, _ = scan2()
        self.assertEqual(by["Beta.g_open_attr"]["attributes"], ["simp"])
        self.assertEqual(by["Beta.g_open_attr"]["context"]["opens"], ["open Classical in"])
        self.assertEqual(by["Beta.g_double_open"]["context"]["opens"], ["open Classical in", "open Nat in"])
        self.assertEqual(by["Beta.g_attr_multi"]["attributes"], ["to_additive (attr := simp)"])

    def test_generated(self):
        _, _, gen = scan2()
        self.assertEqual(gen, {"to_additive": 1, "simps": 1, "deriving": 0})


# architect review of #36 at 8c60e54 (M1-M3, minors 4, nit): hand-counted
FIXTURE3 = r'''universe u v

theorem t_dec (n : Nat) : n = n := by
  rfl
termination_by n
decreasing_by sorry

theorem t_term (n : Nat) : n = n := by
  rfl
termination_by n

theorem w_main : True := aux
where
  aux : True := sorry

variable (k : Nat) in
theorem v_a : k = k := rfl

theorem v_b : True := trivial

omit [Inhabited Nat] in theorem o_same : True := trivial

include k in theorem i_same : True := trivial

variable (j : Nat) in theorem v_same : j = j := rfl

omit [Inhabited Nat] in
theorem o_next : True := trivial

theorem coeFn_abs (f : Lp E p μ) : ⇑|f| =ᵐ[μ] fun x => |f x| :=
  BoundedContinuousFunction.coeFn_abs _

class inductive Cls : Prop
  | mk : Cls

theorem c_comment : True := trivial -- sorry, not really
'''

COUNTED3 = {"t_dec", "t_term", "w_main", "v_a", "v_b", "o_same", "i_same", "v_same", "o_next", "coeFn_abs",
            "c_comment"}
LOCAL_SORRY3 = {"t_dec", "w_main"}


FIXTURE4 = r'''section
variable (h : 1 = 1)
include h
theorem inc : True := trivial
omit h
theorem om : True := trivial
variable (hφ : ∀ᶠ j in F, P j)
theorem after_binder_in : True := trivial
end

theorem lines_a : True := trivial
theorem lines_b : True := trivial
'''


def scan3():
    decls, gen = cs.scan_file(FIXTURE3)
    return {d["name"]: d for d in decls if d["name"]}, decls, gen


class ArchitectScanner(unittest.TestCase):
    def test_counted(self):  # M2: omit/include/variable … in never hide a theorem
        _, decls, _ = scan3()
        self.assertEqual({d["name"] for d in decls if d["kind"] in ("theorem", "lemma")}, COUNTED3)

    def test_continuations_keep_their_sorry(self):  # M1
        _, decls, _ = scan3()
        self.assertEqual({d["name"] for d in decls if d["local_sorry"]}, LOCAL_SORRY3)

    def test_in_prefix_scopes_one_command(self):  # M2
        by, _, _ = scan3()
        self.assertEqual(by["v_a"]["context"]["variables"], ["variable (k : Nat) in"])
        self.assertEqual(by["v_b"]["context"]["variables"], [])
        self.assertEqual(by["o_same"]["context"]["variables"], ["omit [Inhabited Nat] in"])
        self.assertEqual(by["i_same"]["context"]["variables"], ["include k in"])
        self.assertEqual(by["v_same"]["context"]["variables"], ["variable (j : Nat) in"])
        self.assertEqual(by["o_next"]["context"]["variables"], ["omit [Inhabited Nat] in"])

    def test_abs_bars_stay_in_the_statement(self):  # M3, the Mathlib line verbatim
        by, _, _ = scan3()
        self.assertEqual(by["coeFn_abs"]["statement_text"], "(f : Lp E p μ) : ⇑|f| =ᵐ[μ] fun x => |f x|")

    def test_universes_in_context(self):  # minor 4
        by, _, _ = scan3()
        self.assertEqual(by["v_b"]["context"]["universes"], ["universe u v"])

    def test_section_include_omit_recorded(self):  # architect re-review, major A
        by = {d["name"]: d for d in cs.scan_file(FIXTURE4)[0]}
        self.assertEqual(by["inc"]["context"]["variables"], ["variable (h : 1 = 1)", "include h"])
        self.assertEqual(by["om"]["context"]["variables"], ["variable (h : 1 = 1)", "include h", "omit h"])

    def test_binder_in_is_not_a_prefix(self):  # re-review minor 1: `∀ᶠ j in F` is not `variable … in`
        by = {d["name"]: d for d in cs.scan_file(FIXTURE4)[0]}
        self.assertEqual(by["after_binder_in"]["context"]["variables"][-1], "variable (hφ : ∀ᶠ j in F, P j)")
        self.assertEqual(by["lines_a"]["context"]["variables"], [])

    def test_line_numbers(self):  # re-review minor 3 (the running count must agree with a recount)
        by = {d["name"]: d for d in cs.scan_file(FIXTURE4)[0]}
        self.assertEqual((by["inc"]["line"], by["om"]["line"], by["lines_a"]["line"], by["lines_b"]["line"]),
                         (4, 6, 11, 12))
        self.assertEqual((by["lines_a"]["end_line"], by["lines_b"]["end_line"]), (11, 12))

    def test_class_inductive(self):  # nit
        by, _, _ = scan3()
        self.assertEqual((by["Cls"]["kind"], by["Cls"]["name"]), ("class inductive", "Cls"))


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
                         {"namespace": "Alpha", "opens": [], "variables": ["variable (n : Nat)"], "universes": []})
        self.assertEqual(by["Alpha.t_in_section"]["context"],
                         {"namespace": "Alpha", "opens": ["open Nat"],
                          "variables": ["variable (n : Nat)", "variable {m : Nat}"], "universes": []})
        self.assertEqual(by["Alpha.t_open_in_next_line"]["context"]["opens"], ["open Classical in"])  # Gemini m4
        self.assertEqual(by["Alpha.t_open_in_same_line"]["context"]["opens"], ["open Classical in"])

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
        self.assertEqual(c["out_of_scope_generated_attributes"], {"to_additive": 1, "simps": 0, "deriving": 1})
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

    # ---- Gemini T3 on #36: reading, validation, the --out guard
    def add_commit(self, files, symlinks=()):
        for rel, data in files.items():
            p = self.repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        for rel, target in symlinks:
            (self.repo / rel).symlink_to(target)
        (self.repo / "A.lean").write_text(FIXTURE, encoding="utf-8")   # undo the work-tree edit
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "more")
        self.commit = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "HEAD"], check=True,
                                     capture_output=True, text=True).stdout.strip()

    def test_symlink_and_lake_are_not_files(self):  # M4
        self.add_commit({".lake/packages/x/X.lean": b"theorem in_lake : True := trivial\n",
                         "sub/.lake/Y.lean": b"theorem in_sub_lake : True := trivial\n"},
                        symlinks=[("Link.lean", "A.lean")])
        self.assertEqual(self.run_census(), 0)
        self.assertEqual(self.summary()["sources"]["fix"]["files"], 1)
        names = {r["name"] for r in self.records()}
        self.assertFalse({"in_lake", "in_sub_lake"} & names)

    def test_undecodable_file_has_a_row(self):  # M4
        self.add_commit({"B.lean": b"\xff\xfe theorem x"})
        self.assertEqual(self.run_census(), 0)
        rows = [json.loads(x) for x in (self.out / "files.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), self.summary()["sources"]["fix"]["files"])
        self.assertEqual([r for r in rows if r["path"] == "B.lean"],
                         [{"source": "fix", "path": "B.lean", "declarations": 0, "theorem_lemma": 0, "undecodable": True}])

    def test_refused_run_writes_nothing(self):  # M5
        p = Path(self.tmp.name) / "two.json"
        p.write_text(json.dumps({"schema_version": 1, "sources": [
            {"name": "fix", "commit": self.commit, "visibility": "public", "licence": "x"},
            {"name": "gone", "commit": "e" * 40, "visibility": "public", "licence": "x"}]}), encoding="utf-8")
        code = cs.main(["--sources", str(p), "--checkout", f"fix={self.repo}", "--checkout", f"gone={self.repo}",
                        "--out", str(self.out)])
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())

    def test_sources_schema(self):  # M5
        for bad in ({"schema_version": 1, "sources": None}, {"schema_version": True, "sources": [{}]},
                    {"schema_version": 1, "sources": []}):
            with self.subTest(bad=bad):
                p = Path(self.tmp.name) / "bad.json"
                p.write_text(json.dumps(bad), encoding="utf-8")
                self.assertEqual(self.run_census(sources=str(p)), 1)

    def test_audit_validation(self):  # M5
        a = Path(self.tmp.name) / "audit.json"
        a.write_text(json.dumps({"commit": self.commit, "declarations": {
            "Alpha.t_plain": {"sorry_free": True, "axioms": [1, "propext"]}}}), encoding="utf-8")
        self.assertEqual(self.run_census("--audit", f"fix={a}"), 1)
        a.write_text("{not json", encoding="utf-8")
        self.assertEqual(self.run_census("--audit", f"fix={a}"), 1)
        self.assertEqual(self.run_census("--audit", "fix="), 1)

    def test_out_inside_dot_git_refuses(self):  # B4
        self.out = self.repo / ".git" / "census"
        self.assertEqual(self.run_census(), 1)
        self.assertFalse(self.out.exists())

    def test_tag_is_not_a_pin(self):  # m3
        self.g("tag", "-a", "v1", "-m", "v1")
        tag = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "v1"], check=True, capture_output=True,
                             text=True).stdout.strip()
        self.assertNotEqual(tag, self.commit)
        self.assertEqual(self.run_census(sources=self.sources(commit=tag)), 1)

    def test_cth_indented_comment(self):  # m3
        c = Path(self.tmp.name) / "cth.txt"
        c.write_text("  # linked\nAlpha.t_plain\n", encoding="utf-8")
        self.assertEqual(self.run_census("--cth", f"fix={c}"), 0)
        self.assertEqual(self.summary()["sources"]["fix"]["theorem_lemma_cth_linked"], 1)
        self.assertEqual(self.summary()["sources"]["fix"]["cth_list_size"], 1)

    def test_draw_ignores_source_order(self):  # m1
        self.g("init", "-q", str(Path(self.tmp.name) / "other"))
        other = Path(self.tmp.name) / "other"
        subprocess.run(["git", "-C", str(other), "config", "user.email", "t@example.invalid"], check=True)
        subprocess.run(["git", "-C", str(other), "config", "user.name", "t"], check=True)
        for i in range(3):
            (other / f"O{i}.lean").write_text("theorem o : True := trivial\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(other), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(other), "commit", "-q", "-m", "o"], check=True)
        oc = subprocess.run(["git", "-C", str(other), "rev-parse", "HEAD"], check=True, capture_output=True,
                            text=True).stdout.strip()
        a = {"name": "fix", "commit": self.commit, "visibility": "public", "licence": "x"}
        b = {"name": "oth", "commit": oc, "visibility": "public", "licence": "x"}
        outs = []
        for order in ([a, b], [b, a]):
            p = Path(self.tmp.name) / "ord.json"
            p.write_text(json.dumps({"schema_version": 1, "sources": order}), encoding="utf-8")
            import io
            from contextlib import redirect_stdout
            buf = io.StringIO()
            with redirect_stdout(buf):
                cs.main(["--sources", str(p), "--checkout", f"fix={self.repo}", "--checkout", f"oth={other}",
                         "--draw", "2", "--seed", "3"])
            outs.append(json.loads(buf.getvalue())["draw"])
        self.assertEqual(outs[0], outs[1])

    def test_committed_sources_file_loads(self):  # architect minor 5: names and visibility, by hand
        src = cs.load_sources(HERE.parent / "harness" / "census" / "sources.json")
        self.assertEqual({s["name"]: s["visibility"] for s in src},
                         {"qbp": "public", "confluent-trust": "public", "wyrd": "public", "qbp-compute-unit": "public",
                          "qbp-systema": "public", "contextus": "public", "mathlib": "public",
                          "gleipnir": "private", "edda": "private"})

    # ---- architect review of #36 at 8c60e54
    def test_duplicate_key_in_sources_refuses(self):  # M4
        p = Path(self.tmp.name) / "dup.json"
        p.write_text('{"schema_version": 1, "sources": [{"name": "fix", "commit": "%s", "visibility": "private", '
                     '"licence": "x", "visibility": "public"}]}' % self.commit, encoding="utf-8")
        self.assertEqual(self.run_census(sources=str(p)), 1)

    def test_replace_refs_are_ignored(self):  # minor 1
        blob = subprocess.run(["git", "-C", str(self.repo), "rev-parse", f"{self.commit}:A.lean"], check=True,
                              capture_output=True, text=True).stdout.strip()
        other = subprocess.run(["git", "-C", str(self.repo), "hash-object", "-w", "--stdin"], check=True,
                               capture_output=True, text=True, input="theorem replaced : True := trivial\n").stdout.strip()
        self.g("replace", blob, other)
        self.assertEqual(self.run_census(), 0)
        names = {r["name"] for r in self.records()}
        self.assertIn("Alpha.t_plain", names)
        self.assertNotIn("replaced", names)

    def test_failed_run_leaves_no_summary(self):  # minor 2
        self.assertEqual(self.run_census(), 0)
        orig = cs.read_at

        def broken(path, files):
            yield from []
            raise OSError("disk went away")
        cs.read_at = broken
        try:
            self.assertEqual(self.run_census(), 2)
        finally:
            cs.read_at = orig
        self.assertFalse((self.out / "summary.json").exists())

    def test_same_repo_twice_refuses(self):  # minor 3
        p = Path(self.tmp.name) / "twice.json"
        p.write_text(json.dumps({"schema_version": 1, "sources": [
            {"name": "fix", "commit": self.commit, "visibility": "private", "licence": "x"},
            {"name": "fix2", "commit": self.commit, "visibility": "public", "licence": "x"}]}), encoding="utf-8")
        self.assertEqual(cs.main(["--sources", str(p), "--checkout", f"fix={self.repo}",
                                  "--checkout", f"fix2={self.repo}", "--out", str(self.out)]), 1)

    def test_planted_partial_symlink_is_not_followed(self):  # re-review minor 2
        self.out.mkdir(parents=True)
        victim = Path(self.tmp.name) / "victim.txt"
        victim.write_text("keep\n", encoding="utf-8")
        (self.out / ".summary.json.partial").symlink_to(victim)
        self.assertEqual(self.run_census(), 0)
        self.assertEqual(victim.read_text(encoding="utf-8"), "keep\n")
        self.assertFalse((self.out / "summary.json").is_symlink())

    def test_empty_checkout_path_from_a_repo_cwd(self):  # re-review minor 5: git -C "" means the cwd
        import os
        here = os.getcwd()
        os.chdir(self.repo)
        try:
            self.assertEqual(cs.main(["--sources", self.sources(), "--checkout", "fix=", "--out", str(self.out)]), 1)
        finally:
            os.chdir(here)

    def test_contexts_are_interned(self):  # minor 6
        self.assertEqual(self.run_census(), 0)
        ctx = [json.loads(x) for x in (self.out / "contexts.jsonl").read_text(encoding="utf-8").splitlines()]
        shas = {c["context_sha"] for c in ctx}
        self.assertEqual(len(shas), len(ctx))
        for r in self.records():
            self.assertNotIn("context", r)
            self.assertIn(r["context_sha"], shas)

    def test_licence_required(self):
        self.assertEqual(self.run_census(sources=self.sources(licence="")), 1)


if __name__ == "__main__":
    unittest.main()
