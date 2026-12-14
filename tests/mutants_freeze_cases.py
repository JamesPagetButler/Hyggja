"""Mutant table for scripts/freeze_cases.py, driven by tests/mutants.sh freeze_cases.

Each mutant is one exact text replacement that disables one guard. The target text must occur exactly
once, or the mutant can't be built (a failure, never a kill).
"""
import sys

MUTANTS = {
    # rule 5 (refusals on the statement-match leg)
    "rule5_kind":        ('        if lab["kind"] != "human_ruling":', "        if False:"),
    "rule5_author":      ('if not _str(lab["ruler"]) or handle(lab["ruler"]) in authors | set(FORBIDDEN_LEG4_RULERS):',
                          "if False:"),
    "rule5_named":       ('if named is not None and handle(lab["ruler"]) != handle(named):', "if False:"),
    "labelling_author":  ('if r is not None and (handle(r) in {handle(a) for a in authors} or handle(r) in FORBIDDEN_LEG4_RULERS):',
                          "if False:"),
    "handle_normalise":  ('return name.strip().lstrip("@").strip().lower() if isinstance(name, str) else None',
                          "return name"),
    # rules 1-4 (ineligible labels)
    "rule2_human":       ('if lab["kind"] == "human_ruling" and handle(lab["ruler"]) in authors:', "if False:"),
    "rule2_fixture":     ("if any(handle(n) in authors for n in names):", "if False:"),
    "rule4_undeclared":  ('return "ineligible", "rule 4: tool_output artifact is not a declared crossing"',
                          'return "eligible", ""'),
    "rule4_unverified":  ('if v is None or handle(v["who"]) in authors:', "if False:"),
    "rule4_verifier":    ('if v is None or handle(v["who"]) in authors:', "if v is None:"),
    "rule1":             ('if closure(c, ctx["crossings_by_identity"]) & ctx["leg_identities"][leg]:', "if False:"),
    "rule1_transitive":  ('todo.extend(_identity(u) for u in nxt["uses"])', "pass"),
    "rule3":             ('if handle(lab["ruler"]) in mech_rulers:', "if False:"),
    # null ruler (#19, #21)
    "null_ruler_pending": ('            return "pending_ruler", "labelling ruler not yet named (§2, null-ruler rule)"',
                           "            pass"),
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
    "human_ruler":       ('if lab["kind"] == "human_ruling" and not _str(lab.get("ruler")):',
                          'if lab["kind"] == "human_ruling" and not isinstance(lab.get("ruler"), str):'),
    "dev_text":          ('raise Refuse(f"{where}: a dev case needs {k}")', "pass"),
    "na_label":          ("            if leg in ls:", "            if False:"),
    "case_unknown_field": ("""raise Refuse(f"{where}: unknown field(s) {', '.join(unknown)} (fail closed)")""", "pass"),
    "dup_case_id":       ('if c["case_id"] in seen:', "if False:"),
    "dup_keys":          ("return json.loads(text, object_pairs_hook=_no_dup_pairs)", "return json.loads(text)"),
    "stray_file":        ('raise Refuse(f"{p}: not a case file (fail closed)")', "pass"),
    # the freeze record
    "dirty":             ("            if left:", "            if False:"),
    "drift":             ("drift = [k for k in derived if m.get(k) != derived[k]]", "drift = []"),
    "declared_hash":     ('set_lines += f"{declared_sha}  MANIFEST.json#declared\\n"', 'set_lines += ""'),
    "eval_overlap":      ("        if overlap:", "        if False:"),
    "eval_check_needed": ('if a.check and eval_shas is None and (m.get("eval_sha_check") or {}).get("status") == "pass":',
                          "if False:"),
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
