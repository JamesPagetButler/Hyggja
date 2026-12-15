"""Mutant table for scripts/census.py, driven by tests/mutants.sh census.

Each mutant is one exact text replacement that disables one guard. The target text must occur exactly
once, or the mutant can't be built (a failure, never a kill).
"""
import sys

MUTANTS = {
    # lexing: comments, strings, char literals
    "mask_nested":       ("depth, j = depth + 1, j + 2", "depth, j = depth, j + 2"),
    "mask_line_comment": ('        if src.startswith("--", i):', "        if False:"),
    "mask_string":       ("""        elif c == '"':""", "        elif False:"),
    "mask_char":         ("""        elif c == "'" and (i == 0 or not IDENT_CHAR.match(src[i - 1])):""", "        elif False:"),
    # commands and scopes
    "attrs_strip":       ('        if not s.startswith("@["):', "        if True:"),
    "attrs_own_line":    ("        if attrs and not rest.strip():", "        if False:"),
    "open_in":           ('        if toks[:1] == ["open"] and "in" in toks[1:]:', "        if False:"),
    "namespace_push":    ('        if head == "namespace" and len(toks) > 1:', "        if False:"),
    "scope_pop":         ("            if len(scopes) > 1:\n                scopes.pop()", "            if False:\n                scopes.pop()"),
    "mutual_scope":      ('        elif head == "mutual":', "        elif False:"),
    "indent_bound":      ("len(ln) - len(s) <= 2", "len(ln) - len(s) <= 0"),
    "root_name":         ('    if name.startswith("_root_."):', "    if False:"),
    # the statement
    "sig_bar":           ('            if ch == "|" and at_line_start:', "            if False:"),
    "sig_where":         ('            if text.startswith("where", k)', "            if False and text.startswith(\"where\", k)"),
    "sig_depth":         ('        if ch in "([{⦃⟨":\n            depth += 1', '        if ch in "([{⦃⟨":\n            pass'),
    # sorry and generated declarations
    "sorry_token":       ('SORRY_TOKENS = ("sorry", "admit", "native_decide")', 'SORRY_TOKENS = ("admit", "native_decide")'),
    "native_decide":     ('SORRY_TOKENS = ("sorry", "admit", "native_decide")', 'SORRY_TOKENS = ("sorry", "admit")'),
    "gen_attrs":         ('            gen[a] += len(re.findall(r"(?<![\\w.])" + a + r"(?![\\w\'])", ln))', "            pass"),
    "gen_deriving":      ('        gen["deriving"] += len(re.findall(r"(?<![\\w.])deriving(?![\\w\'])", ln))', "        pass"),
    # sources, pins and the record
    "read_worktree":     ("            yield f, data", "            yield f, (Path(path) / f).read_bytes()"),
    "exclude":           ("                   and not any(p.startswith(e) for e in exclude))", "                   )"),
    "pin_hex":           ('if not isinstance(s.get("commit"), str) or not HEX40.match(s["commit"]):', "if False:"),
    "pin_present":       ('raise Refuse(f"{s[\'name\']}: pinned commit {s[\'commit\']} is not in {path}")', "pass"),
    "draw_seed":         ('        if args.seed is None:\n            raise Refuse', '        if False:\n            raise Refuse'),
    "draw_bound":        ("    if n < 1 or n > len(universe):", "    if n < 1:"),
    "files_rows":        ('"theorem_lemma": sum(d["kind"] in COUNTED for d in decls)}', '"theorem_lemma": len(decls)}'),
    "licence":           ('if not isinstance(s.get("licence"), str) or not s["licence"].strip():', "if False:"),
    "audit_same_commit": ('    if a["commit"] != commit:', "    if False:"),
    "cth_count":         ('                            col["theorem_lemma_cth_linked"] += rec["cth_linked"]', "                            pass"),
    "no_local_sorry":    ('col["theorem_lemma_no_local_sorry"] += not d["local_sorry"]', 'col["theorem_lemma_no_local_sorry"] += 1'),
    "out_in_repo":       ('if inside.returncode == 0 and inside.stdout.strip() == b"true" and not args.allow_out_in_repo:', "if False:"),
    "unknown_flag":      ("        if unknown:\n            raise Refuse(f\"{flag}: not a source", "        if False:\n            raise Refuse(f\"{flag}: not a source"),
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
