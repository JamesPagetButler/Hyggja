"""Tests for scripts/check_repo.py (Hyggja#22, #26). stdlib unittest; each test builds a throwaway git repo.

Each guard has a clean case (green) and planted violations (mutants that must go red), so a guard that
silently stops firing is caught. Expected values are hardcoded here, never imported from the module under
test (Gemini T3 B5: importing the forbidden list made the field test tautological).

    python3 -m unittest discover -s tests -v
"""
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_repo", HERE.parent / "scripts" / "check_repo.py")
cr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cr)

FORBIDDEN = ("statement_lean", "informal_claim", "candidate_body")  # SCHEMA.md §1 R3(a); hardcoded on purpose
CASE = "harness/cases/predicate/"


class Repo:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def add(self, rel, text, binary=False):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        (p.write_bytes if binary else lambda t: p.write_text(t, encoding="utf-8"))(text)
        self.git("add", rel)

    def add_case(self, obj, name="x.jsonl"):
        self.add(CASE + name, (obj if isinstance(obj, str) else json.dumps(obj)) + "\n")

    def checks(self):
        bad, _ = cr.run(self.root)
        return sorted({b[0] for b in bad})

    def close(self):
        self.tmp.cleanup()


class Base(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.r.add("README.md", "# x\n\nSee [spec](spec/a.md), [dir](spec), [web](https://e.org), [top](#x).\n")
        self.r.add("spec/a.md", "back to [readme](../README.md#top)\n")

    def tearDown(self):
        self.r.close()

    def red(self, check):
        self.assertEqual(self.r.checks(), [check])

    def green(self):
        self.assertEqual(self.r.checks(), [])


class Clean(Base):
    def test_clean(self):
        self.green()

    def test_exit_codes(self):
        self.assertEqual(cr.main(["--root", str(self.r.root)]), 0)
        self.r.add("spec/h.md", "[gone](nope.md)\n")
        self.assertEqual(cr.main(["--root", str(self.r.root)]), 1)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(cr.main(["--root", d]), 2)


class Modes(Base):
    def test_symlink_red(self):
        (self.r.root / "other").mkdir()
        (self.r.root / "harness/cases").mkdir(parents=True)
        (self.r.root / "harness/cases/link").symlink_to("../../other")
        self.r.git("add", "harness/cases/link")
        self.red("modes")

    def test_submodule_red(self):
        self.r.git("update-index", "--add", "--cacheinfo", "160000,1111111111111111111111111111111111111111,harness/cases/sub")
        self.red("modes")


class Conflict(Base):
    def test_each_marker_red(self):
        for i, marker in enumerate(("<<<<<<< HEAD", "=======", ">>>>>>> other", "||||||| base")):
            with self.subTest(marker=marker):
                self.r.add(f"spec/m{i}.md", f"a\n{marker}\nb\n")
                self.assertIn("conflict", self.r.checks())
                self.r.git("rm", "-q", "--cached", f"spec/m{i}.md")

    def test_marker_after_bom_red(self):
        self.r.add("spec/bom.md", "﻿<<<<<<< HEAD\n")
        self.red("conflict")

    def test_non_utf8_text_still_scanned(self):
        self.r.add("spec/latin.txt", b"caf\xe9\n<<<<<<< HEAD\n", binary=True)
        self.red("conflict")

    def test_binary_skipped(self):
        self.r.add("spec/blob.bin", b"\x00\x01<<<<<<< HEAD\n", binary=True)
        self.green()

    def test_markdown_rule_not_conflict(self):
        self.r.add("spec/c.md", "Title\n=====\n\n---\n")
        self.green()


class Links(Base):
    def test_broken_link_red(self):
        self.r.add("spec/d.md", "see [gone](missing.md)\n")
        self.red("links")

    def test_link_escaping_repo_red(self):
        self.r.add("spec/e.md", "see [out](../../outside.md)\n")
        self.red("links")

    def test_root_relative(self):
        self.r.add("spec/r.md", "see [a](/spec/a.md)\n")
        self.green()
        self.r.add("spec/r2.md", "see [b](/spec/nope.md)\n")
        self.red("links")

    def test_untracked_target_red(self):
        (self.r.root / "spec" / "untracked.md").write_text("x")
        self.r.add("spec/g.md", "see [u](untracked.md)\n")
        self.red("links")

    def test_links_in_code_ignored(self):
        self.r.add("spec/f.md", "```\n[x](nope.md)\n```\n~~~\n[y](nope.md)\n~~~\nand `[z](nope.md)` inline\n")
        self.green()

    def test_inline_triple_backtick_does_not_open_fence(self):
        self.r.add("spec/i.md", "```code``` here\n[gone](nope.md)\n")
        self.red("links")

    def test_mismatched_fence_does_not_close(self):
        self.r.add("spec/j.md", "~~~\n```\n[x](nope.md)\n~~~\n[gone](nope.md)\n")
        self.red("links")

    def test_inner_other_fence_stays_code(self):
        # a ``` line inside a ~~~ block is code, not a close; correct handling keeps this green
        self.r.add("spec/k.md", "~~~\n```\n[x](nope.md)\n```\n~~~\n")
        self.green()

    def test_uppercase_md_checked(self):
        self.r.add("spec/K.MD", "[gone](nope.md)\n")
        self.red("links")

    def test_non_utf8_md_red(self):
        self.r.add("spec/l.md", b"caf\xe9 [gone](nope.md)\n", binary=True)
        self.red("links")


class Private(Base):
    def test_variants_red(self):
        for p in ("data/heldout/p.lean", "Heldout/p.lean", "HELDOUT/p.lean", ".heldout/p.lean", "held-out/p.lean",
                  "held_out/p.lean", "data/heldout.jsonl", "x/heldout.tar.gz", "hyggja-private/x.txt",
                  ".hyggja-private/x.txt", "Hyggja-Private/x.txt", "hyggja_private/x.txt", "hyggja-private.zip"):
            with self.subTest(path=p):
                self.r.add(p, "x\n")
                self.assertIn("private", self.r.checks())
                self.r.git("rm", "-q", "--cached", p)

    def test_held_back_name_allowed(self):
        self.r.add_case({"case_id": "a", "split": "held_back", "statement_sha": "ab"}, name="held_back.jsonl")
        self.green()


class Cases(Base):
    def test_clean(self):
        self.r.add(CASE + "a.jsonl", json.dumps({"case_id": "1", "split": "dev", "statement_lean": "s"}) + "\n"
                   + json.dumps({"case_id": "2", "split": "held_back", "statement_sha": "ab",
                                 "label_source": {"type_match": {"kind": "human_ruling"}}}) + "\n\n")
        self.r.add(CASE + "MANIFEST.json", json.dumps({"schema_version": 1}))
        self.r.add(CASE + "README.md", "notes\n")
        self.r.add(CASE + ".gitkeep", "")
        self.green()

    def test_each_forbidden_field_red(self):
        for field in FORBIDDEN:
            with self.subTest(field=field):
                self.r.add_case({"case_id": "3", "split": "held_back", field: "secret"})
                self.red("cases")

    def test_nested_field_red(self):
        for obj in ({"split": "held_back", "candidates": [{"candidate_body": "s"}]},
                    {"split": "held_back", "case": {"statement_lean": "s"}}):
            with self.subTest(obj=obj):
                self.r.add_case(obj)
                self.red("cases")

    def test_key_variants_red(self):
        for key in ("Statement_lean", "STATEMENT_LEAN", "statement_lean ", "stаtement_lean", "ｓtatement_lean"):
            with self.subTest(key=key):
                self.r.add_case({"split": "held_back", key: "s"})
                self.red("cases")

    def test_duplicate_key_red(self):
        self.r.add_case('{"case_id": "1", "split": "held_back", "statement_lean": "s", "split": "dev"}')
        self.red("cases")

    def test_split_fail_closed(self):
        for split in ("held-back", "Held_back", " held_back", None, ["held_back"], {}):
            with self.subTest(split=split):
                obj = {"case_id": "1", "statement_lean": "s"}
                if split is not None:
                    obj["split"] = split
                self.r.add_case(obj)
                self.red("cases")

    def test_file_type_allowlist(self):
        for name in ("held.json", "held.JSONL", "held.jsonl.gz", "held.yaml", "held.ndjson", "held.lean"):
            with self.subTest(name=name):
                self.r.add(CASE + name, "x\n")
                self.assertIn("cases", self.r.checks())
                self.r.git("rm", "-q", "--cached", CASE + name)

    def test_manifest_duplicate_key_red(self):
        self.r.add(CASE + "MANIFEST.json", '{"a": 1, "a": 2}')
        self.red("cases")

    def test_bad_json_red(self):
        self.r.add_case('{"case_id": "4",')
        self.red("cases")

    def test_non_object_red(self):
        self.r.add_case("[1, 2]")
        self.red("cases")

    def test_non_utf8_red(self):
        self.r.add(CASE + "n.jsonl", b'{"split": "dev", "x": "\xe9"}\n', binary=True)
        self.red("cases")


class Stray(Base):
    def test_stray_held_back_red(self):
        for rel, text in (("data/c.jsonl", json.dumps({"split": "held_back", "statement_lean": "s"}) + "\n"),
                          ("eval/h.json", json.dumps({"rows": [{"split": "held-back", "Candidate_Body": "s"}]}))):
            with self.subTest(rel=rel):
                self.r.add(rel, text)
                self.red("stray")
                self.r.git("rm", "-q", "--cached", rel)

    def test_unrelated_json_ok(self):
        self.r.add("data/other.jsonl", json.dumps({"k": 1}) + "\nnot json\n")
        self.r.add("data/dev.json", json.dumps({"split": "dev", "statement_lean": "s"}))
        self.green()


if __name__ == "__main__":
    unittest.main()
