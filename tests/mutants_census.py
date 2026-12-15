"""Mutant table for scripts/census.py, driven by tests/mutants.sh census.

Each mutant is one exact text replacement that disables one guard. The target text must occur exactly
once, or the mutant can't be built (a failure, never a kill).
"""
import sys

MUTANTS = {
    # lexing
    "mask_nested":       ("depth, j = depth + 1, j + 2", "depth, j = depth, j + 2"),
    "mask_line_comment": ('        if src.startswith("--", i):', "        if False:"),
    "mask_string":       ("""        elif c == '"':""", "        elif False:"),
    "mask_char":         ("""        elif c == "'" and (i == 0 or not IDENT_CHAR.match(src[i - 1])):""", "        elif False:"),
    "mask_raw":          ("""        elif c == "r" and (i == 0 or not IDENT_CHAR.match(src[i - 1])) and RAW_OPEN.match(src, i):""",
                          "        elif False:"),
    "statement_strings": ("    cmask = mask(src, strings=False)", "    cmask = masked"),
    "bom":               ('    if src.startswith("\\ufeff"):', "    if False:"),
    # command detection
    "column_zero":       ("            if raw_col == 0 and starts_word and not continuation:", "            if starts_word and not continuation:"),
    "mutual_column":     ("                if decl_like and raw_col == mutual_col:", "                if False:"),
    "prefix_attrs":      ('        if masked.startswith("@[", k):', "        if False:"),
    "prefix_in":         ("        m = prefix_in(masked, k, end)", "        m = None"),
    "prefix_modifiers":  ("        if w in MODIFIERS:", "        if False:"),
    "local_opens":       ('                opens["opens"].append(text)', "                pass"),
    "prefix_merge":      ("        while k >= b and idx < len(starts) - 1:", "        while False:"),
    # the statement
    "sig_let":           ("                    pending += 1", "                    pass"),
    "sig_same_line_bar": ("                    bar = i      # a same-line", "                    pass         # a same-line"),
    "sig_where":         ('                elif w == "where":', "                elif False:"),
    "sig_depth":         ('            depth += 1\n        elif ch in ")]}⦄⟩":\n            depth -= 1\n        elif depth == 0:\n',
                          '            pass\n        elif ch in ")]}⦄⟩":\n            depth -= 1\n        elif depth == 0:\n'),
    "universe":          ("            if u:\n                start = u.end()", "            if False:\n                start = u.end()"),
    "instance_priority": ('    if kind == "instance" and masked.startswith("(", start):', "    if False:"),
    # scopes and names
    "namespace_parts":   ('            for part in (nm.group(0).split(".") if nm else []):', "            for part in ([nm.group(0)] if nm else []):"),
    "end_parts":         ('            n_pop = len(nm.group(0).split(".")) if nm', "            n_pop = 1 if nm"),
    "mutual_scope":      ('        elif head == "mutual":', "        elif False:"),
    "root_name":         ('    if name.startswith("_root_."):', "    if False:"),
    # sorry and generated declarations
    "sorry_admit":       ('SORRY = re.compile(r"(?<![\\w.\'])(?:sorry|admit|native_decide)(?![\\w\'])")',
                          'SORRY = re.compile(r"(?<![\\w.\'])(?:sorry|native_decide)(?![\\w\'])")'),
    "sorry_native":      ('SORRY = re.compile(r"(?<![\\w.\'])(?:sorry|admit|native_decide)(?![\\w\'])")',
                          'SORRY = re.compile(r"(?<![\\w.\'])(?:sorry|admit)(?![\\w\'])")'),
    "gen_counts":        ("    gen = {a: len(rx.findall(masked)) for a, rx in GENERATED.items()}",
                          "    gen = {a: 0 for a, rx in GENERATED.items()}"),
    # reading at the pin
    "git_modes":         ('        if mode not in GIT_FILE_MODES or typ != "blob":\n            continue',
                          '        if False:\n            continue'),
    "lake":              ('p.startswith(".lake/") or "/.lake/" in p or ', ""),
    "exclude":           (" or any(p.startswith(e) for e in exclude):", ":"),
    "read_worktree":     ("            yield p, data", "            yield p, (Path(path) / p).read_bytes()"),
    "undecodable_row":   ('                    col["undecodable_files"] += 1\n                    ff.write(',
                          '                    col["undecodable_files"] += 1\n                    0 and ff.write('),
    "pin_hex":           ('if not isinstance(s.get("commit"), str) or not HEX40.match(s["commit"]):', "if False:"),
    "pin_commit_type":   ('    if typ != b"commit":', "    if False:"),
    "pin_present":       ('        raise Refuse(f"{s[\'name\']}: pinned commit {s[\'commit\']} is not in {path}")',
                          "        return"),
    # inputs, validation and the --out guard
    "sources_list":      ('            or not isinstance(cfg["sources"], list) or not cfg["sources"]):', "            ):"),
    "licence":           ('if not isinstance(s.get("licence"), str) or not s["licence"].strip():', "if False:"),
    "audit_same_commit": ('    if a["commit"] != commit:', "    if False:"),
    "audit_axiom_strs":  ('\n                or not all(isinstance(x, str) for x in v["axioms"])):', "):"),
    "validate_first":    ("    prepared = []\n", "    Path(args.out).mkdir(parents=True, exist_ok=True)\n    prepared = []\n"),
    "out_guard":         ("    if allow:\n        return", "    if True:\n        return"),
    "cth_comment":       ('not ln.lstrip().startswith("#")', 'not ln.startswith("#")'),
    "cth_list_size":     ('"cth_list_size": None if cth is None else len(cth),', '"cth_list_size": None,'),
    "cth_count":         ('                            col["theorem_lemma_cth_linked"] += rec["cth_linked"]', "                            pass"),
    "no_local_sorry":    ('col["theorem_lemma_no_local_sorry"] += not d["local_sorry"]', 'col["theorem_lemma_no_local_sorry"] += 1'),
    "unknown_flag":      ("        if unknown:\n            raise Refuse(f\"{flag}: not a source", "        if False:\n            raise Refuse(f\"{flag}: not a source"),
    # architect review of #36 at 8c60e54
    "include_omit_scope": ('        elif head in ("variable", "include", "omit"):', '        elif head == "variable":'),
    "prefix_in_naive":   ("    depth = 0\n    while i < end:\n        ch = masked[i]",
                          "    m = re.search(r\"\\bin\\b\", masked[i:end])\n    return (kw, i + m.end()) if m else None\n    depth = 0\n    while i < end:\n        ch = masked[i]"),
    "pairs_empty":       ("        if not sep or not k or not p:", "        if not sep:"),
    "continuations":     ('CONTINUATIONS = ("termination_by", "decreasing_by", "where")', "CONTINUATIONS = ()"),
    "prefix_in_scope":   ('PREFIX_KW = ("open", "set_option", "variable", "omit", "include", "universe")',
                          'PREFIX_KW = ("open", "set_option")'),
    "local_variables":   ('                opens["variables"].append(text)', "                pass"),
    "bar_fallback":      ("                if bar is None and \"=>\" in text[i:end if line_end < 0 else line_end]:\n                    bar = i",
                          "                if \"=>\" in text[i:end if line_end < 0 else line_end]:\n                    return i"),
    "dup_keys":          ("object_pairs_hook=_no_dup_pairs,\n                          parse_constant", "\n                          parse_constant"),
    "no_replace":        ('GIT_ENV = {"GIT_NO_REPLACE_OBJECTS": "1"}', "GIT_ENV = {}"),
    "summary_last":      ("                q.unlink()            # a stale or planted file", "                pass                  # a stale or planted file"),
    "same_repo_twice":   ("    if len(set(commits)) != len(commits) or len(set(paths)) != len(paths):", "    if False:"),
    "universes":         ('            scopes[-1]["universes"].append(" ".join(masked[k:b].split()))   # minor 4: needed to elaborate',
                          "            pass"),
    "contexts_interned": ('                    body = {k: v for k, v in d.items() if k != "context"}', "                    body = dict(d)"),
    "class_inductive":   ('        elif head == "class" and word_at(masked, skip_ws(masked, j, b))[0] == "inductive":', "        elif False:"),
    # the draw
    "draw_sort":         ("    universe.sort()", "    pass"),
    "draw_seed":         ('        if args.seed is None:\n            raise Refuse', '        if False:\n            raise Refuse'),
    "draw_bound":        ("    if n < 1 or n > len(universe):", "    if n < 1:"),
    "files_rows":        ('"theorem_lemma": sum(d["kind"] in COUNTED for d in decls)}', '"theorem_lemma": len(decls)}'),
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
    print("usage: mutants_census.py --list | --apply NAME SRC DST", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
