"""Tests for scripts/check_repo.py (Hyggja#22). stdlib unittest; each test builds a throwaway git repo.

Each check has a clean case (green) and at least one planted violation (a mutant that must go red),
so a check that silently stops firing is caught.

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


class Repo:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def add(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "add", rel], check=True)

    def checks(self):
        bad, _ = cr.run(self.root)
        return sorted({b[0] for b in bad}), bad

    def close(self):
        self.tmp.cleanup()


class CheckRepoTests(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.r.add("README.md", "# x\n\nSee [spec](spec/a.md), [dir](spec), [web](https://e.org), [top](#x).\n")
        self.r.add("spec/a.md", "back to [readme](../README.md#top)\n")

    def tearDown(self):
        self.r.close()

    def test_clean(self):
        self.assertEqual(self.r.checks()[0], [])

    # conflict
    def test_conflict_marker_red(self):
        self.r.add("spec/b.md", "a\n<<<<<<< HEAD\nb\n=======\nc\n>>>>>>> other\n")
        self.assertEqual(self.r.checks()[0], ["conflict"])

    def test_markdown_rule_not_conflict(self):
        self.r.add("spec/c.md", "Title\n=====\n\n---\n")
        self.assertEqual(self.r.checks()[0], [])

    # links
    def test_broken_link_red(self):
        self.r.add("spec/d.md", "see [gone](missing.md)\n")
        self.assertEqual(self.r.checks()[0], ["links"])

    def test_link_escaping_repo_red(self):
        self.r.add("spec/e.md", "see [out](../../outside.md)\n")
        self.assertEqual(self.r.checks()[0], ["links"])

    def test_links_in_code_ignored(self):
        self.r.add("spec/f.md", "```\n[x](nope.md)\n```\nand `[y](nope.md)` inline\n")
        self.assertEqual(self.r.checks()[0], [])

    def test_untracked_target_red(self):
        (self.r.root / "spec" / "untracked.md").write_text("x")
        self.r.add("spec/g.md", "see [u](untracked.md)\n")
        self.assertEqual(self.r.checks()[0], ["links"])

    # private
    def test_heldout_path_red(self):
        self.r.add("data/heldout/p1.lean", "theorem t : True := trivial\n")
        self.assertEqual(self.r.checks()[0], ["private"])

    def test_hyggja_private_path_red(self):
        self.r.add(".hyggja-private/x.txt", "x\n")
        self.assertEqual(self.r.checks()[0], ["private"])

    # cases
    def test_cases_clean(self):
        rows = [{"case_id": "pc-1", "split": "dev", "statement_lean": "s"},
                {"case_id": "pc-2", "split": "held_back", "statement_sha": "ab"}]
        self.r.add("harness/cases/predicate/a.jsonl", "\n".join(json.dumps(x) for x in rows) + "\n")
        self.assertEqual(self.r.checks()[0], [])

    def test_held_back_text_red(self):
        for field in cr.HELD_BACK_FORBIDDEN:
            with self.subTest(field=field):
                self.r.add("harness/cases/predicate/b.jsonl",
                           json.dumps({"case_id": "pc-3", "split": "held_back", field: "secret"}) + "\n")
                self.assertEqual(self.r.checks()[0], ["cases"])

    def test_split_typo_red(self):
        self.r.add("harness/cases/predicate/e.jsonl",
                   json.dumps({"case_id": "pc-5", "split": "held-back", "statement_lean": "secret"}) + "\n")
        self.assertEqual(self.r.checks()[0], ["cases"])

    def test_split_missing_red(self):
        self.r.add("harness/cases/predicate/f.jsonl",
                   json.dumps({"case_id": "pc-6", "statement_lean": "secret"}) + "\n")
        self.assertEqual(self.r.checks()[0], ["cases"])

    def test_bad_json_red(self):
        self.r.add("harness/cases/predicate/c.jsonl", '{"case_id": "pc-4",\n')
        self.assertEqual(self.r.checks()[0], ["cases"])

    def test_non_object_red(self):
        self.r.add("harness/cases/predicate/d.jsonl", "[1, 2]\n")
        self.assertEqual(self.r.checks()[0], ["cases"])

    def test_exit_codes(self):
        self.assertEqual(cr.main(["--root", str(self.r.root)]), 0)
        self.r.add("spec/h.md", "[gone](nope.md)\n")
        self.assertEqual(cr.main(["--root", str(self.r.root)]), 1)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(cr.main(["--root", d]), 2)


if __name__ == "__main__":
    unittest.main()
