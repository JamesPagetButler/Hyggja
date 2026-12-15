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
    "mask_raw":          ("""        elif c == "r" and (i == 0 or not IDENT_CHAR.match(src[i - 1])) and re.match(r'r#*"', src[i:]):""",
                          "        elif False:"),
    "statement_strings": ("    cmask = mask(src, strings=False)", "    cmask = masked"),
    "bom":               ('    if src.startswith("\\ufeff"):', "    if False:"),
    # command detection
    "column_zero":       ("            if raw_col == 0 and starts_word:", "            if starts_word:"),
    "mutual_column":     ("                if decl_like and raw_col == mutual_col:", "                if False:"),
    "prefix_attrs":      ('        if masked.startswith("@[", k):', "        if False:"),
    "prefix_in":         ("        m = PREFIX_IN.match(masked, k, end)", "        m = None"),
    "prefix_modifiers":  ("        if w in MODIFIERS:", "        if False:"),
    "local_opens":       ('                opens.append(" ".join(m.group(0).split()))', "                pass"),
    "prefix_merge":      ("        while k >= b and idx < len(starts) - 1:", "        while False:"),
    # the statement
    "sig_let":           ("                    pending += 1", "                    pass"),
    "sig_same_line_bar": ('                if at_line_start or "=>" in rest_of_line:', "                if at_line_start:"),
    "sig_where":         ('                elif w == "where":', "                elif False:"),
    "sig_depth":         ('        if ch in "([{⦃⟨":\n            depth += 1', '        if ch in "([{⦃⟨":\n            pass'),
    "universe":          ("            if u:\n                start += u.end()", "            if False:\n                start += u.end()"),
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
    "pairs_empty":       ("        if not sep or not k or not p:", "        if not sep:"),
    "validate_first":    ("    prepared = []\n", "    Path(args.out).mkdir(parents=True, exist_ok=True)\n    prepared = []\n"),
    "out_guard":         ("    if allow:\n        return", "    if True:\n        return"),
    "cth_comment":       ('not ln.lstrip().startswith("#")', 'not ln.startswith("#")'),
    "cth_count":         ('                            col["theorem_lemma_cth_linked"] += rec["cth_linked"]', "                            pass"),
    "no_local_sorry":    ('col["theorem_lemma_no_local_sorry"] += not d["local_sorry"]', 'col["theorem_lemma_no_local_sorry"] += 1'),
    "unknown_flag":      ("        if unknown:\n            raise Refuse(f\"{flag}: not a source", "        if False:\n            raise Refuse(f\"{flag}: not a source"),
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
