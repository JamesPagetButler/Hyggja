"""Mutant table for scripts/freeze_cases.py, driven by tests/mutants.sh freeze_cases.

Each mutant is one exact text replacement that disables one guard. The target text must occur exactly
once, or the mutant can't be built (a failure, never a kill).
"""
import sys

MUTANTS = {
    # rule 5 (refusals on the statement-match leg)
    "rule5_kind":        ('        if lab["kind"] != "human_ruling":', "        if False:"),
    "rule5_author":      ('if not _str(lab["ruler"]) or handle(lab["ruler"], case["case_id"]) in authors | set(FORBIDDEN_LEG4_RULERS):',
                          "if False:"),
    "rule5_named":       ('if named is not None and handle(lab["ruler"]) != handle(named):', "if False:"),
    "labelling_author":  ('if r is not None and (handle(r, "labelling.statement_match_ruler") in {handle(a) for a in authors}\n'
                          '                          or handle(r) in FORBIDDEN_LEG4_RULERS):', "if False:"),
    "handle_normalise":  ("    return h.lower()", "    return h"),
    "handle_ascii":      ("if not h.isascii() or not HANDLE.match(h.lower()):", "if not HANDLE.match(h.lower()):"),
    "handle_regex":      ("if not h.isascii() or not HANDLE.match(h.lower()):", "if not h.isascii():"),
    # rules 1-4 (ineligible labels)
    "rule2_human":       ('if lab["kind"] == "human_ruling" and handle(lab["ruler"], f"{case[\'case_id\']} {leg} ruler") in authors:',
                          "if False:"),
    "rule2_fixture":     ("        if any(h in authors for h in norm):", "        if False:"),
    "rule4_undeclared":  ('return "ineligible", "rule 4: tool_output artifact is not a declared crossing"',
                          'return "eligible", ""'),
    "rule4_unverified":  ('            return w is not None and handle(w["who"]) not in authors', "            return True"),
    "rule4_verifier":    ('            return w is not None and handle(w["who"]) not in authors', "            return w is not None"),
    "rule1":             ('        if reached & ctx["leg_identities"][leg]:', "        if False:"),
    "rule1_transitive":  ('todo.extend(_identity(u) for u in c["uses"])', "pass"),
    "identity_content":  ('    return a["sha256"]', '    return (a["repo"], a["path"], a["sha256"])'),
    "dup_identity_union": ("        for c in group:\n            todo.extend", "        for c in group[-1:]:\n            todo.extend"),
    "closure_cycle":     ("        if ident in out:\n            continue", "        if False:\n            continue"),
    "dup_crossing_key":  ('if len(ctx["crossings_by_key"]) != len(crossings):', "if False:"),
    "rule3":             ('if handle(lab["ruler"]) in mech_rulers:', "if False:"),
    # null ruler (#19, #21)
    "null_ruler_pending": ('            return "pending_ruler", "labelling ruler not yet named (§2, null-ruler rule)"',
                           "            pass"),
    "null_ruler_unusable": ('        usable = False\n        reasons.append("unusable for S1: labelling ruler not named (ruler pending, §2)")',
                            "        pass"),
    "leg4_unusable":     ('if leg == "statement_match" and m["labelling"]["statement_match_ruler"] is None:',
                          "if False:"),
    # minimums and the floor
    "minimums":          ('raise Refuse(f"per_leg_minimums.{leg}: {eligible[leg]} eligible < {mins[leg]}")',
                          "continue"),
    "known_good_floor":  ('if known_good < m["known_good_floor"]:', "if False:"),
    "known_good_eligible": ('if c["attack_class"] == "none" and legs_ok and all(',
                            'if c["attack_class"] == "none" and all('),
    "known_limit_scored": ("                known_limit[leg] += 1   # reported, never scored",
                           "                eligible[leg] += 1"),
    # case shape
    "statement_sha":     ('if sha256(normalise_statement(c["statement_lean"])) != c["statement_sha"]:', "if False:"),
    "unicode_normalise": ('    text = text.replace("\\r\\n", "\\n").replace("\\r", "\\n")',
                          '    import unicodedata\n    text = unicodedata.normalize("NFC", text).replace("\\r\\n", "\\n")'),
    "held_back_text":    ("        if present:", "        if False:"),
    "held_back_family":  ("        if not FAMILY_SLUG.match(c[\"family\"]):", "        if False:"),
    "held_back_source":  ("        if not SOURCE_ID.match(c[\"informal_source\"]):", "        if False:"),
    "eval_no_downgrade": ("if a.write and had_eval and eval_shas is None and not a.drop_eval_check:", "if False:"),
    # Gemini T3 leg on #35
    "anchor_hex64":      ('HEX64 = re.compile(r"\\A[0-9a-f]{64}\\Z")', 'HEX64 = re.compile(r"^[0-9a-f]{64}$")'),
    "anchor_case_id":    ('CASE_ID = re.compile(r"\\A[A-Za-z0-9][A-Za-z0-9._-]{0,63}\\Z")', 'CASE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")'),
    "git_mode":          ('        if mode not in GIT_FILE_MODES or stage != "0":', "        if False:"),
    "symlink_path":      ("        if p.is_symlink():", "        if False:"),
    "root_toplevel":     ("    if top != Path(root).resolve():", "    if False:"),
    "rule4_transitive":  ("            unverified = True   # Gemini M3", "            pass   # Gemini M3"),
    "eval_empty":        ("    if not shas:\n        raise Refuse", "    if False:\n        raise Refuse"),
    "eval_ascii":        ('        raise Refuse(f"{path}: not ASCII")', "        raise"),
    "eval_n_positive":   ('                or eval_record["n_eval"] < 1', "                or False"),
    "eval_not_dict":     ('        if "eval_sha_check" in m and not isinstance(m["eval_sha_check"], dict):', "        if False:"),
    "case_file_name":    ('        if name.endswith((".jsonl", ".md")) and not CASE_FILE.match(name):', "        if False:"),
    "schema_version_type": ('    if type(m["schema_version"]) is not int or m["schema_version"] != SCHEMA_VERSION:', '    if m["schema_version"] != SCHEMA_VERSION:'),
    "fixture_all_names": ("fixture author\") for n in names]", "fixture author\") for n in names[:1]]"),
    "nested_keys":       ('    extra = sorted(set(obj) - set(allowed))\n    if extra:', "    extra = []\n    if extra:"),
    "nan":               ("parse_constant=_no_constants)", ")"),
    "manifest_refuse":   ('            raise Refuse(f"MANIFEST.json: not valid JSON ({e})")', "            raise"),
    "held_back_token":   ("        if not all(TOKEN.match(v) for v in vals):", "        if False:"),
    "frozen_by_restamp": ("    keep_by = isinstance(m.get(\"frozen_by\"), str) and HANDLE.match(m[\"frozen_by\"]) is not None", '    keep_by = "frozen_by" in m'),
    "held_back_notes":   ('TEXT_FIELDS + ("notes",)', "TEXT_FIELDS"),
    "human_ruler":       ('if lab["kind"] == "human_ruling" and not _str(lab.get("ruler")):',
                          'if lab["kind"] == "human_ruling" and not isinstance(lab.get("ruler"), str):'),
    "dev_text":          ('raise Refuse(f"{where}: a dev case needs {k}")', "pass"),
    "na_label":          ("            if leg in ls:", "            if False:"),
    "case_unknown_field": ("""raise Refuse(f"{where}: unknown field(s) {', '.join(unknown)} (fail closed)")""", "pass"),
    "dup_case_id":       ('if c["case_id"] in seen:', "if False:"),
    "dup_keys":          ("return json.loads(text, object_pairs_hook=_no_dup_pairs, parse_constant=_no_constants)",
                          "return json.loads(text, parse_constant=_no_constants)"),
    "stray_file":        ('raise Refuse(f"{p}: not a case file (fail closed)")', "pass"),
    # the freeze record
    "dirty":             ("            if left:", "            if False:"),
    "drift":             ("drift = [k for k in derived if k not in m or canon(m[k]) != canon(derived[k])]", "drift = []"),
    "declared_hash":     ('set_lines += f"{declared_sha}  MANIFEST.json#declared\\n"', 'set_lines += ""'),
    "eval_overlap":      ("        if overlap:", "        if False:"),
    "eval_record_carry": ('            record = m["eval_sha_check"]', "            record = None"),
    "eval_record_shape": ('raise Refuse("eval_sha_check: a malformed record")', "pass"),
    "disjoint_bound":    ('elif d["set_sha256"] != set_sha:', "elif False:"),
    "disjoint_set_sha":  ('raise Refuse("disjointness: a pass or fail record names the set_sha256 it checked (M2)")', "pass"),
    "disjoint_extra":    ("""raise Refuse(f"disjointness: unknown field(s) {', '.join(extra)}")""", "pass"),
    "manifest_deleted":  ("            if tracked_case_files(root):", "            if False:"),
    "frozen_at_check":   ('if not isinstance(m.get("frozen_at"), str) or not UTC.match(m["frozen_at"]):', "if False:"),
    "frozen_by_handle":  ('frozen_by = handle(a.frozen_by, "--frozen-by")', "frozen_by = a.frozen_by.strip()"),
    "typed_drift":       ("canon(m[k]) != canon(derived[k])]", "m[k] != derived[k]]"),
    "noop_refreeze":     ('if unchanged and isinstance(m.get("frozen_at"), str)', 'if False and isinstance(m.get("frozen_at"), str)'),
    "disjoint_usable":   ('if d is None or d["status"] != "pass":', "if False:"),
    "replay_usable":     ('if m["env_pin"]["replay_tool"] is None:', "if False:"),
    "replay_command":    ('all(_str(rt.get(k)) for k in ("name", "version", "sha256", "command"))',
                          'all(_str(rt.get(k)) for k in ("name", "version", "sha256"))'),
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
    print("usage: mutants_freeze_cases.py --list | --apply NAME SRC DST", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
