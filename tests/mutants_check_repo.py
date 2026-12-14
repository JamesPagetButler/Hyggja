"""Mutant table for scripts/check_repo.py, driven by tests/mutants_check_repo.sh.

Each mutant is one exact text replacement that disables one guard. The target text must occur exactly
once, or the mutant can't be built (a failure, never a kill).
"""
import sys

RUN = ("bad = (check_modes(entries) + check_conflict(root, files) + check_links(root, files)\n"
       "           + check_private([p for _, p in entries]) + check_cases(root, files) + check_stray(root, files))")

MUTANTS = {
    # whole checks
    "modes":     (RUN, RUN.replace("check_modes(entries)", "[]")),
    "conflict":  (RUN, RUN.replace("check_conflict(root, files)", "[]")),
    "links":     (RUN, RUN.replace("check_links(root, files)", "[]")),
    "private":   (RUN, RUN.replace("check_private([p for _, p in entries])", "[]")),
    "cases":     (RUN, RUN.replace("check_cases(root, files)", "[]")),
    "stray":     (RUN, RUN.replace("check_stray(root, files)", "[]")),
    # guards inside checks
    "split_enum":        ("if not isinstance(split, str) or split not in SPLITS:", "if False:"),
    "held_back_fields":  ('if split == "held_back":', "if False:"),
    "field_statement":   ('HELD_BACK_FORBIDDEN = ("statement_lean", "informal_claim", "candidate_body")',
                          'HELD_BACK_FORBIDDEN = ("informal_claim", "candidate_body")'),
    "field_informal":    ('HELD_BACK_FORBIDDEN = ("statement_lean", "informal_claim", "candidate_body")',
                          'HELD_BACK_FORBIDDEN = ("statement_lean", "candidate_body")'),
    "field_candidate":   ('HELD_BACK_FORBIDDEN = ("statement_lean", "informal_claim", "candidate_body")',
                          'HELD_BACK_FORBIDDEN = ("statement_lean", "informal_claim")'),
    "nested_walk":       ("    for k in walk_keys(obj):\n        if not k.isascii():",
                          "    for k in list(obj):\n        if not k.isascii():"),
    "dup_keys":          ("return json.loads(text, object_pairs_hook=_no_dup_pairs)", "return json.loads(text)"),
    "key_normalise":     ('return unicodedata.normalize("NFKC", k).strip().lower()', "return k"),
    "non_ascii_key":     ('            why.append(f"non-ASCII key {k!r}")', "            pass"),
    "file_allowlist":    ('bad.append(("cases", f, "file type not allowed under harness/cases/ (fail closed)"))', "pass"),
    "private_ignorecase": ("held[-_]?out)(?:$|[._-])\", re.IGNORECASE)", "held[-_]?out)(?:$|[._-])\")"),
    "conflict_diff3":    (r'CONFLICT = re.compile(r"^(<{7}|>{7}|\|{7})( |$)|^={7}$")',
                          r'CONFLICT = re.compile(r"^(<{7}|>{7})( |$)|^={7}$")'),
    "fence_close_match": ("if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not line[m.end():].strip():",
                          "if m:"),
    "md_not_utf8":       ('bad.append(("links", f, "Markdown file is not UTF-8 text (fail closed)"))', "pass"),
}


def main(argv):
    if argv[:1] == ["--list"]:
        print(" ".join(MUTANTS))
        return 0
    if argv[:1] == ["--apply"] and len(argv) == 4:
        name, src, dst = argv[1:]
        old, new = MUTANTS[name]
        s = open(src, encoding="utf-8").read()
        if s.count(old) != 1:
            print(f"target for {name} found {s.count(old)} times, need exactly 1", file=sys.stderr)
            return 1
        open(dst, "w", encoding="utf-8").write(s.replace(old, new))
        return 0
    print("usage: mutants_check_repo.py --list | --apply NAME SRC DST", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
