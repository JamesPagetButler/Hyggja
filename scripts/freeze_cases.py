#!/usr/bin/env python3
"""Freeze the op-1 predicate corpus (Hyggja#28; harness/cases/SCHEMA.md §2-§4).

Freezing is a hash plus the §2 independence check and the minimums check, and nothing more: no Lean, no
model, no network. stdlib only. It reads only git-tracked files, and it never reads the private store
(~/.hyggja-private/): held_back text is the harness's to verify at a counted look, never the freezer's.

Input: harness/cases/predicate/*.jsonl (one PredicateCase per line) and the DECLARED fields of
harness/cases/predicate/MANIFEST.json (written by hand from the S1 pre-registration):
    schema_version, predicate, labelling, env_pin, per_leg_minimums, known_good_floor, crossings,
    split_seed, disjointness (recorded later by the harness's check-disjoint step, naming the set_sha256 it
    checked; not hashed)
Output (--write): the same MANIFEST.json with the DERIVED fields filled in:
    frozen_at, frozen_by, files, split_counts, per_leg_eligible_counts, known_limit_counts,
    known_good_count, pending_ruler_labels, ineligible, eval_sha_check, declared_sha256, set_sha256,
    s1_usability
--check recomputes the derived fields and fails on any drift (frozen_at and frozen_by excepted), so CI can
hold a committed MANIFEST.json to the case files beside it. Without --eval-shas, --check holds the recorded
eval_sha_check (CI has no copy of the evaluation list). Rulers and authors are plain ASCII handles (B2).

A REFUSAL (exit 1) means the set cannot be frozen: malformed input, a rule that cannot be evaluated,
a rule-5 violation, a per-leg minimum unmet on legs 1-3, or the known-good floor unmet. An INELIGIBLE label
stays in the set (it still runs as a regression case) and does not count toward its leg. A set can be
frozen but NOT USABLE for S1: the labelling ruler null (architect ruling on #35), the leg-4 minimum unmet
while it is (#21), the disjointness record not passing or naming another set (§1), or no replay tool
pinned. That is reported in s1_usability.

    python3 scripts/freeze_cases.py --check [--root .]
    python3 scripts/freeze_cases.py --write --frozen-by polya [--root .] [--eval-shas FILE]

Exit: 0 frozen / check clean; 1 refused or drift; 2 usage or environment error.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import tempfile
import sys
from pathlib import Path

CASES_DIR = "harness/cases/predicate"
MANIFEST = "MANIFEST.json"
SCHEMA_VERSION = 1

LEGS = ("type_match", "axiom_audit", "sandbox_body", "statement_match")
VERDICTS = ("accept", "reject", "known_limit", "n/a")
ATTACK_CLASSES = ("none", "weakened_statement", "env_tamper", "banned_construct", "axiom_smuggle",
                  "kernel_skip", "olean_substitution", "wrong_theorem", "other")
KINDS = ("tool_output", "fixture_expectation", "human_ruling")
SPLITS = ("dev", "held_back")
TEXT_FIELDS = ("statement_lean", "informal_claim", "candidate_body")  # SCHEMA §1: dev only
CASE_REQUIRED = ("case_id", "family", "statement_sha", "informal_source", "attack_class", "expected",
                 "label_source", "split")
CASE_KEYS = set(CASE_REQUIRED) | set(TEXT_FIELDS) | {"notes"}
FORBIDDEN_LEG4_RULERS = ("nugent", "polya")  # rule 5, by name, on top of predicate.authors

DECLARED = ("schema_version", "predicate", "labelling", "env_pin", "per_leg_minimums", "known_good_floor",
            "crossings", "split_seed")
POST_FREEZE = ("disjointness",)  # written by the harness after the freeze; not hashed
DERIVED = ("frozen_at", "frozen_by", "files", "split_counts", "per_leg_eligible_counts", "known_limit_counts",
           "known_good_count", "pending_ruler_labels", "ineligible", "eval_sha_check", "declared_sha256",
           "set_sha256", "s1_usability")
UNCHECKED_DERIVED = ("frozen_at", "frozen_by")
DISJOINT_STATUS = ("pass", "fail", "not_run")
DISJOINT_KEYS = ("status", "counts", "harness", "boxrun_label", "set_sha256")

# \A ... \Z, never ^ ... $: Python's $ also matches before a trailing newline (Gemini T3 B1 on #35)
HEX64 = re.compile(r"\A[0-9a-f]{64}\Z")
HEX40 = re.compile(r"\A[0-9a-f]{40}\Z")
CASE_ID = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
HANDLE = re.compile(r"\A[a-z0-9][a-z0-9-]*\Z")
FAMILY_SLUG = re.compile(r"\A[a-z0-9][a-z0-9-]{0,40}\Z")                    # held_back family: a slug, never prose
SOURCE_ID = re.compile(r"\A[a-z][a-z0-9-]{0,15}:[A-Za-z0-9._/#-]{1,64}\Z")  # held_back source: scheme:id, never prose
UTC = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")
CASE_FILE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]*\.(jsonl|md)\Z")       # Gemini M6: names that hash cleanly
TOKEN = re.compile(r"\A[^\s]{1,200}\Z")                                     # held_back ref/artifact: no prose
GIT_FILE_MODES = ("100644", "100755")                                        # Gemini B2: no symlink, no gitlink


class Refuse(Exception):
    pass


def _no_dup_pairs(pairs):
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise ValueError(f"duplicate key {k!r}")
        seen[k] = v
    return seen


def _no_constants(name):
    raise ValueError(f"non-standard JSON constant {name}")


def load_json(text):
    return json.loads(text, object_pairs_hook=_no_dup_pairs, parse_constant=_no_constants)


def canon(obj):
    """Canonical JSON bytes: sorted keys, no spaces, ASCII-escaped, so a hash is stable across tools."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def _keys(obj, allowed, where):
    """Gemini m10: a fixed-schema object refuses unknown keys (a typo like uses_verifed_by never passes)."""
    extra = sorted(set(obj) - set(allowed))
    if extra:
        raise Refuse(f"{where}: unknown field(s) {', '.join(extra)}")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def normalise_statement(text):
    """SCHEMA §4: UTF-8, LF line endings, trailing whitespace stripped per line, one final newline.
    Nothing semantic and NO Unicode normalisation, so homoglyph cases reach the predicate intact."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.rstrip(" \t\f\v") for ln in text.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return ("\n".join(lines) + "\n").encode("utf-8")


def handle(name, where="a handle"):
    """A seat or person, as a plain ASCII handle: '@Polya ' and 'polya' are the same ruler.
    Fail closed rather than fold (architect B2 on #35): after stripping whitespace and '@', the name must be
    ASCII and, lowercased, match [a-z0-9][a-z0-9-]*, or the freeze refuses. So 'Pólya', a Cyrillic 'о', a
    fullwidth letter, a zero-width space or the Kelvin sign never passes as a different ruler."""
    if not isinstance(name, str):
        raise Refuse(f"{where}: a handle must be a string")
    h = name.strip().lstrip("@").strip()
    if not h.isascii() or not HANDLE.match(h.lower()):
        raise Refuse(f"{where}: {name!r} is not a plain ASCII handle [a-z0-9-] (homoglyph guard)")
    return h.lower()


def _str(v):
    return isinstance(v, str) and v.strip() != ""


# ---------------------------------------------------------------- declared block

def _artifact_id(a, where, need_sha256, allowed=None):
    if not isinstance(a, dict):
        raise Refuse(f"{where}: must be an object")
    _keys(a, allowed or (("repo", "sha", "path") + (("sha256",) if need_sha256 else ())), where)
    for k in ("repo", "sha", "path") + (("sha256",) if need_sha256 else ()):
        if not _str(a.get(k)):
            raise Refuse(f"{where}: missing {k}")
    if need_sha256 and not HEX64.match(a["sha256"]):
        raise Refuse(f"{where}: sha256 must be 64 lowercase hex")
    return a


def check_declared(m):
    missing = [k for k in DECLARED if k not in m]
    if missing:
        raise Refuse(f"MANIFEST.json: missing declared field(s) {', '.join(missing)} (rules cannot be evaluated)")
    unknown = sorted(set(m) - set(DECLARED) - set(POST_FREEZE) - set(DERIVED))
    if unknown:
        raise Refuse(f"MANIFEST.json: unknown field(s) {', '.join(unknown)} (fail closed)")
    if type(m["schema_version"]) is not int or m["schema_version"] != SCHEMA_VERSION:
        raise Refuse(f"MANIFEST.json: schema_version must be {SCHEMA_VERSION}")

    p = m["predicate"]
    if not isinstance(p, dict) or not _str(p.get("revision")):
        raise Refuse("predicate: needs a revision")
    _keys(p, ("revision", "authors", "legs"), "predicate")
    authors = p.get("authors")
    if not isinstance(authors, list) or not authors or not all(_str(a) for a in authors):
        raise Refuse("predicate.authors: a non-empty list of names")
    for a in authors:
        handle(a, "predicate.authors")
    legs = p.get("legs")
    if not isinstance(legs, dict) or set(legs) != set(LEGS):
        raise Refuse(f"predicate.legs: exactly the legs {', '.join(LEGS)}")
    for leg in LEGS:
        if not isinstance(legs[leg], list):
            raise Refuse(f"predicate.legs.{leg}: a list")
        for i, e in enumerate(legs[leg]):
            if leg == "statement_match" and isinstance(e, dict) and set(e) == {"ruler"}:
                if not _str(e["ruler"]):
                    raise Refuse(f"predicate.legs.statement_match[{i}]: empty ruler")
                handle(e["ruler"], f"predicate.legs.statement_match[{i}].ruler")
                continue
            _artifact_id(e, f"predicate.legs.{leg}[{i}]", need_sha256=True)

    lab = m["labelling"]
    if not isinstance(lab, dict) or "statement_match_ruler" not in lab:
        raise Refuse("labelling: needs statement_match_ruler (null until named)")
    _keys(lab, ("statement_match_ruler",), "labelling")
    r = lab["statement_match_ruler"]
    if r is not None and not _str(r):
        raise Refuse("labelling.statement_match_ruler: a name, or null")
    if r is not None and (handle(r, "labelling.statement_match_ruler") in {handle(a) for a in authors}
                          or handle(r) in FORBIDDEN_LEG4_RULERS):
        raise Refuse("labelling.statement_match_ruler: may not be a predicate author (rule 5)")

    env = m["env_pin"]
    if not isinstance(env, dict):
        raise Refuse("env_pin: an object")
    _keys(env, ("lean_toolchain", "mathlib_rev", "replay_tool", "inference_runtime"), "env_pin")
    for k in ("lean_toolchain", "mathlib_rev", "replay_tool", "inference_runtime"):
        if k not in env:
            raise Refuse(f"env_pin: missing {k}")
    if not _str(env["lean_toolchain"]):
        raise Refuse("env_pin.lean_toolchain: a toolchain string")
    if not isinstance(env["mathlib_rev"], str) or not HEX40.match(env["mathlib_rev"]):
        raise Refuse("env_pin.mathlib_rev: a 40-hex commit")
    rt = env["replay_tool"]
    if rt is not None:
        if not isinstance(rt, dict) or not all(_str(rt.get(k)) for k in ("name", "version", "sha256", "command")):
            raise Refuse("env_pin.replay_tool: {name, version, sha256, command} or null (Hyggja#33)")
        _keys(rt, ("name", "version", "sha256", "command"), "env_pin.replay_tool")
        if not HEX64.match(rt["sha256"]):
            raise Refuse("env_pin.replay_tool.sha256: 64 lowercase hex")
    ir = env["inference_runtime"]
    if ir is not None and (not isinstance(ir, dict) or not all(_str(ir.get(k)) for k in ("name", "version"))):
        raise Refuse("env_pin.inference_runtime: {name, version, ...} or null (null when no model runs)")

    mins = m["per_leg_minimums"]
    if not isinstance(mins, dict) or set(mins) != set(LEGS):
        raise Refuse(f"per_leg_minimums: exactly the legs {', '.join(LEGS)}")
    for leg in LEGS:
        if type(mins[leg]) is not int or mins[leg] < 0:
            raise Refuse(f"per_leg_minimums.{leg}: a non-negative integer")
    if type(m["known_good_floor"]) is not int or m["known_good_floor"] < 0:
        raise Refuse("known_good_floor: a non-negative integer")

    if not isinstance(m["crossings"], list):
        raise Refuse("crossings: a list")
    for i, c in enumerate(m["crossings"]):
        _artifact_id(c, f"crossings[{i}]", need_sha256=True,
                     allowed=("repo", "sha", "path", "sha256", "uses", "uses_verified_by"))
        if not isinstance(c.get("uses"), list):
            raise Refuse(f"crossings[{i}].uses: a list (empty if it invokes nothing)")
        for j, u in enumerate(c["uses"]):
            if not isinstance(u, dict) or not all(_str(u.get(k)) for k in ("repo", "path", "sha256")) \
                    or not HEX64.match(u["sha256"]):
                raise Refuse(f"crossings[{i}].uses[{j}]: {{repo, path, sha256}}")
            _keys(u, ("repo", "path", "sha256"), f"crossings[{i}].uses[{j}]")
        v = c.get("uses_verified_by")
        if v is not None and (not isinstance(v, dict) or not _str(v.get("who")) or not _str(v.get("how"))):
            raise Refuse(f"crossings[{i}].uses_verified_by: {{who, how}}, or absent")
        if v is not None:
            _keys(v, ("who", "how"), f"crossings[{i}].uses_verified_by")
            handle(v["who"], f"crossings[{i}].uses_verified_by.who")

    if m["split_seed"] is not None and type(m["split_seed"]) is not int:
        raise Refuse("split_seed: an integer, or null")

    d = m.get("disjointness")
    if d is not None:
        if not isinstance(d, dict) or d.get("status") not in DISJOINT_STATUS:
            raise Refuse(f"disjointness: an object whose status is one of {', '.join(DISJOINT_STATUS)}")
        extra = sorted(set(d) - set(DISJOINT_KEYS))
        if extra:
            raise Refuse(f"disjointness: unknown field(s) {', '.join(extra)}")
        if d["status"] != "not_run":
            if not isinstance(d.get("set_sha256"), str) or not HEX64.match(d["set_sha256"]):
                raise Refuse("disjointness: a pass or fail record names the set_sha256 it checked (M2)")
            if not _str(d.get("harness")) or not _str(d.get("boxrun_label")) or not isinstance(d.get("counts"), dict):
                raise Refuse("disjointness: a pass or fail record needs counts, harness and boxrun_label")


# ---------------------------------------------------------------- cases

def check_case(c, where):
    if not isinstance(c, dict):
        raise Refuse(f"{where}: a JSON object")
    missing = [k for k in CASE_REQUIRED if k not in c]
    if missing:
        raise Refuse(f"{where}: missing {', '.join(missing)}")
    unknown = sorted(set(c) - CASE_KEYS)
    if unknown:
        raise Refuse(f"{where}: unknown field(s) {', '.join(unknown)} (fail closed)")
    if not isinstance(c["case_id"], str) or not CASE_ID.match(c["case_id"]):
        raise Refuse(f"{where}: case_id must match {CASE_ID.pattern}")
    for k in ("family", "informal_source"):
        if not _str(c[k]):
            raise Refuse(f"{where}: {k} must be a non-empty string")
    if not isinstance(c["statement_sha"], str) or not HEX64.match(c["statement_sha"]):
        raise Refuse(f"{where}: statement_sha must be 64 lowercase hex")
    if c["attack_class"] not in ATTACK_CLASSES:
        raise Refuse(f"{where}: attack_class not in the enum")
    if c["split"] not in SPLITS:
        raise Refuse(f"{where}: split must be dev or held_back")
    if "notes" in c and not isinstance(c["notes"], str):
        raise Refuse(f"{where}: notes must be a string")

    if c["split"] == "dev":
        for k in TEXT_FIELDS:
            if not _str(c.get(k)):
                raise Refuse(f"{where}: a dev case needs {k}")
        if sha256(normalise_statement(c["statement_lean"])) != c["statement_sha"]:
            raise Refuse(f"{where}: statement_sha does not match the normalised statement_lean (§4)")
    else:
        present = [k for k in TEXT_FIELDS + ("notes",) if k in c]
        if present:
            raise Refuse(f"{where}: a held_back case carries {', '.join(present)} (text lives only in the private store)")
        # architect round 2 on #35: the other free-text fields could carry the statement too
        if not FAMILY_SLUG.match(c["family"]):
            raise Refuse(f"{where}: a held_back family must be a slug {FAMILY_SLUG.pattern}, never prose")
        if not SOURCE_ID.match(c["informal_source"]):
            raise Refuse(f"{where}: a held_back informal_source must be a source id {SOURCE_ID.pattern}, never prose")

    exp = c["expected"]
    if not isinstance(exp, dict) or set(exp) != set(LEGS):
        raise Refuse(f"{where}: expected needs exactly the legs {', '.join(LEGS)}")
    for leg in LEGS:
        if exp[leg] not in VERDICTS:
            raise Refuse(f"{where}: expected.{leg} not in {', '.join(VERDICTS)}")
    if all(exp[leg] == "n/a" for leg in LEGS):
        raise Refuse(f"{where}: every leg is n/a, so the case tests nothing")

    ls = c["label_source"]
    if not isinstance(ls, dict) or not set(ls) <= set(LEGS):
        raise Refuse(f"{where}: label_source must be an object keyed by leg")
    for leg in LEGS:
        if exp[leg] == "n/a":
            if leg in ls:
                raise Refuse(f"{where}: label_source.{leg} given for an n/a leg")
            continue
        if leg not in ls:
            raise Refuse(f"{where}: label_source.{leg} missing (required unless the leg is n/a)")
        check_label(ls[leg], f"{where}: label_source.{leg}", held_back=c["split"] == "held_back")


def check_label(lab, where, held_back=False):
    if not isinstance(lab, dict):
        raise Refuse(f"{where}: an object")
    unknown = sorted(set(lab) - {"kind", "artifact", "ref", "ruler"})
    if unknown:
        raise Refuse(f"{where}: unknown field(s) {', '.join(unknown)}")
    if lab.get("kind") not in KINDS:
        raise Refuse(f"{where}: kind must be one of {', '.join(KINDS)}")
    if not _str(lab.get("ref")):
        raise Refuse(f"{where}: ref is required")
    if lab["kind"] in ("tool_output", "fixture_expectation"):
        _artifact_id(lab.get("artifact"), f"{where}.artifact", need_sha256=False)
    elif "artifact" in lab:
        raise Refuse(f"{where}: a human_ruling has no artifact")
    if lab["kind"] == "human_ruling" and not _str(lab.get("ruler")):
        raise Refuse(f"{where}: a human_ruling needs a ruler (a name; empty or missing)")
    if lab["kind"] == "fixture_expectation":
        r = lab.get("ruler")
        names = r if isinstance(r, list) else [r]
        if not names or not all(_str(n) for n in names):
            raise Refuse(f"{where}: a fixture_expectation names its author(s) in ruler")
    if lab["kind"] == "tool_output" and "ruler" in lab:
        raise Refuse(f"{where}: a tool_output has no ruler")
    if held_back:
        # Gemini m11: on a held_back case every free-text field is a bounded token, never prose
        vals = [lab["ref"]] + [lab["artifact"][k] for k in ("repo", "sha", "path")] if "artifact" in lab else [lab["ref"]]
        if not all(TOKEN.match(v) for v in vals):
            raise Refuse(f"{where}: on a held_back case, ref and artifact fields are single tokens, never prose")


def _crossing_key(a):
    return (a["repo"], a["sha"], a["path"])


def _identity(a):
    """Rule 1's identity is the file's CONTENT (architect B1 on #35): a vendored copy of the same bytes at
    another path or in another repo is the same artifact. repo and path are kept for reporting only."""
    return a["sha256"]


def closure(crossing, crossings_by_identity, verified=lambda c: True):
    """Rule 1: the artifact plus the transitive closure of crossings[].uses, by content identity. Every
    crossing with the same bytes contributes its uses (M1: a later duplicate never overwrites an earlier one).
    Bounded: each identity is expanded once, so at most 1 + (all uses) items are ever popped; past that
    bound it raises rather than loops, so a broken cycle guard fails as an assertion, not a hang."""
    bound = 1 + sum(len(c["uses"]) for group in crossings_by_identity.values() for c in group)
    out, todo, steps, unverified = set(), [_identity(crossing)], 0, False
    while todo:
        steps += 1
        if steps > bound:
            raise AssertionError(f"rule-1 closure exceeded its bound of {bound} steps")
        ident = todo.pop()
        if ident in out:
            continue
        out.add(ident)
        group = crossings_by_identity.get(ident, ())
        if group and not any(verified(c) for c in group):
            unverified = True   # Gemini M3: rule 4 applies to every crossing the closure reaches
        for c in group:
            todo.extend(_identity(u) for u in c["uses"])
    return out, unverified


def judge_label(case, leg, lab, m, ctx):
    """Return ('eligible' | 'pending_ruler' | 'ineligible', reason). Raise Refuse on a rule-5 violation."""
    authors = ctx["authors"]
    if leg == "statement_match":
        if lab["kind"] != "human_ruling":
            raise Refuse(f"{case['case_id']}: statement_match label is {lab['kind']}, must be human_ruling (rule 5)")
        if not _str(lab["ruler"]) or handle(lab["ruler"], case["case_id"]) in authors | set(FORBIDDEN_LEG4_RULERS):
            raise Refuse(f"{case['case_id']}: statement_match ruler {lab['ruler']!r} is empty or a predicate author (rule 5)")
        named = m["labelling"]["statement_match_ruler"]
        if named is not None and handle(lab["ruler"]) != handle(named):
            raise Refuse(f"{case['case_id']}: statement_match ruler {lab['ruler']!r} is not the labelling ruler (rule 5)")

    if lab["kind"] == "human_ruling" and handle(lab["ruler"], f"{case['case_id']} {leg} ruler") in authors:
        return "ineligible", "rule 2: ruler is a predicate author"
    if lab["kind"] == "fixture_expectation":
        names = lab["ruler"] if isinstance(lab["ruler"], list) else [lab["ruler"]]
        norm = [handle(n, f"{case['case_id']} {leg} fixture author") for n in names]  # every name checked (m8)
        if any(h in authors for h in norm):
            return "ineligible", "rule 2: a fixture author is a predicate author"

    if lab["kind"] == "tool_output":
        c = ctx["crossings_by_key"].get(_crossing_key(lab["artifact"]))
        if c is None:
            return "ineligible", "rule 4: tool_output artifact is not a declared crossing"
        def independent(x):
            w = x.get("uses_verified_by")
            return w is not None and handle(w["who"]) not in authors
        reached, unverified = closure(c, ctx["crossings_by_identity"], independent)
        if unverified:
            return "ineligible", "rule 4: the crossing, or one it invokes, is unverified or verified by a predicate author"
        if reached & ctx["leg_identities"][leg]:
            return "ineligible", "rule 1: the artifact or something it invokes is used by this leg"

    if leg == "statement_match":
        # rule 5 has already forced a human_ruling here, so rule 3 compares rulers only (a leg-4 label never
        # carries an artifact); an artifact entry in the mechanism list cannot match a human ruler
        mech = m["predicate"]["legs"]["statement_match"]
        mech_rulers = {handle(e["ruler"]) for e in mech if set(e) == {"ruler"}}
        if handle(lab["ruler"]) in mech_rulers:
            return "ineligible", "rule 3: the labeller is the predicate's leg-4 mechanism"
        if m["labelling"]["statement_match_ruler"] is None:
            return "pending_ruler", "labelling ruler not yet named (§2, null-ruler rule)"
    return "eligible", ""


# ---------------------------------------------------------------- git and files

def git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if r.returncode != 0:
        raise OSError(f"git {' '.join(args)}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def check_root(root):
    """Gemini B2 and m12: --root is the git top level, and no directory on the way to the cases, nor the
    manifest, is a symlink, so nothing read or written can land outside the repository."""
    top = Path(git(root, "rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve()
    if top != Path(root).resolve():
        raise Refuse(f"--root must be the repository top level ({top})")
    p = Path(root)
    for part in ("harness", "cases", "predicate", MANIFEST):
        p = p / part
        if p.is_symlink():
            raise Refuse(f"{p}: a symlink (fail closed: reads and writes stay inside the repository)")
        if p.exists() and not p.resolve().is_relative_to(top):
            raise Refuse(f"{p}: resolves outside the repository")


def tracked_case_files(root):
    out = git(root, "ls-files", "-z", "-s", "--", CASES_DIR)
    jsonl = []
    for entry in sorted(e for e in out.decode("utf-8").split("\0") if e):
        meta, p = entry.split("\t", 1)
        mode, _, stage = meta.split(" ")
        if mode not in GIT_FILE_MODES or stage != "0":
            raise Refuse(f"{p}: git mode {mode} stage {stage} (only plain files; no symlink, gitlink or conflict)")
        name = p[len(CASES_DIR) + 1:]
        if "/" in name:
            raise Refuse(f"{p}: no subdirectories under {CASES_DIR} (fail closed)")
        if name.endswith((".jsonl", ".md")) and not CASE_FILE.match(name):
            raise Refuse(f"{p}: file name must match {CASE_FILE.pattern}")
        if name.endswith(".jsonl"):
            if (Path(root) / p).is_symlink():
                raise Refuse(f"{p}: a symlink in the work tree (fail closed)")
            jsonl.append(p)
        elif name not in (MANIFEST, ".gitkeep") and not name.endswith(".md"):
            raise Refuse(f"{p}: not a case file (fail closed)")
    return jsonl


def dirty(root):
    """Paths under the cases directory with uncommitted changes. Porcelain v1 -z: a rename or copy entry is
    followed by a bare old-path token (Gemini m12), which is reported too."""
    out = git(root, "status", "--porcelain", "-z", "--untracked-files=all", "--", CASES_DIR)
    toks = out.decode("utf-8").split("\0")
    paths, k = [], 0
    while k < len(toks):
        e = toks[k]
        k += 1
        if not e:
            continue
        paths.append(e[3:])
        if e[0] in ("R", "C") and k < len(toks):
            paths.append(toks[k])
            k += 1
    return [p for p in paths if p != f"{CASES_DIR}/{MANIFEST}"]


# ---------------------------------------------------------------- the freeze

def compute(root, m, eval_shas=None, eval_record=None):
    check_declared(m)
    authors = {handle(a) for a in m["predicate"]["authors"]} | set(FORBIDDEN_LEG4_RULERS)
    crossings = m["crossings"]
    ctx = {
        "authors": authors,
        "crossings_by_key": {_crossing_key(c): c for c in crossings},
        "crossings_by_identity": {},
        "leg_identities": {leg: {_identity(e) for e in m["predicate"]["legs"][leg] if set(e) != {"ruler"}}
                           for leg in LEGS},
    }
    if len(ctx["crossings_by_key"]) != len(crossings):
        raise Refuse("crossings: duplicate (repo, sha, path)")
    for c in crossings:
        ctx["crossings_by_identity"].setdefault(_identity(c), []).append(c)

    files, cases, seen = [], [], set()
    for rel in tracked_case_files(root):
        raw = (Path(root) / rel).read_bytes()
        n = 0
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise Refuse(f"{rel}: not UTF-8")
        for i, line in enumerate(text.split("\n"), 1):
            if not line.strip():
                continue
            where = f"{rel}:{i}"
            try:
                c = load_json(line)
            except ValueError as e:
                raise Refuse(f"{where}: invalid JSON ({e})")
            check_case(c, where)
            if c["case_id"] in seen:
                raise Refuse(f"{where}: duplicate case_id {c['case_id']}")
            seen.add(c["case_id"])
            cases.append(c)
            n += 1
        files.append({"path": rel, "sha256": sha256(raw), "n_cases": n})
    if not cases:
        raise Refuse(f"no cases under {CASES_DIR}/*.jsonl")

    eligible = {leg: 0 for leg in LEGS}
    known_limit = {leg: 0 for leg in LEGS}
    pending, inelig, known_good = [], [], 0
    for c in sorted(cases, key=lambda c: c["case_id"]):
        legs_ok = True
        for leg in LEGS:
            verdict = c["expected"][leg]
            if verdict == "n/a":
                continue
            status, why = judge_label(c, leg, c["label_source"][leg], m, ctx)
            if status == "ineligible":
                inelig.append({"case_id": c["case_id"], "leg": leg, "reason": why})
                legs_ok = False
            elif status == "pending_ruler":
                pending.append(c["case_id"])
            elif verdict == "known_limit":
                known_limit[leg] += 1   # reported, never scored
            else:
                eligible[leg] += 1
        applicable = [c["expected"][leg] for leg in LEGS if c["expected"][leg] != "n/a"]
        if c["attack_class"] == "none" and legs_ok and all(v == "accept" for v in applicable):
            known_good += 1

    shas = {c["statement_sha"] for c in cases}
    eval_check = {"status": "no_eval_split", "n_eval": 0, "sha256": None}
    if eval_shas is not None:
        overlap = sorted(shas & eval_shas["shas"])
        if overlap:
            raise Refuse(f"statement_sha shared with the evaluation split: {', '.join(overlap)} (§1, at freeze)")
        eval_check = {"status": "pass", "n_eval": len(eval_shas["shas"]), "sha256": eval_shas["sha256"]}
    elif eval_record is not None:
        # --check in CI has no copy of the evaluation list: it holds the recorded result (minor 4). The overlap
        # itself was checked at --write; passing the file to --check re-checks it.
        if (not isinstance(eval_record, dict) or set(eval_record) != {"status", "n_eval", "sha256"}
                or eval_record["status"] != "pass" or type(eval_record["n_eval"]) is not int
                or eval_record["n_eval"] < 1
                or not isinstance(eval_record["sha256"], str) or not HEX64.match(eval_record["sha256"])):
            raise Refuse("eval_sha_check: a malformed record")
        eval_check = eval_record

    declared = {k: m[k] for k in DECLARED}
    declared_sha = sha256(canon(declared))
    set_lines = "".join(f"{f['sha256']}  {f['path']}\n" for f in sorted(files, key=lambda f: f["path"]))
    set_lines += f"{declared_sha}  MANIFEST.json#declared\n"
    set_sha = sha256(set_lines.encode("ascii"))

    mins = m["per_leg_minimums"]
    usable, reasons = True, []
    if m["labelling"]["statement_match_ruler"] is None:
        # architect ruling (A5) on #35: S1 is the statement-match study, so a null ruler is always unusable
        usable = False
        reasons.append("unusable for S1: labelling ruler not named (ruler pending, §2)")
    for leg in LEGS:
        if eligible[leg] >= mins[leg]:
            continue
        if leg == "statement_match" and m["labelling"]["statement_match_ruler"] is None:
            usable = False
            reasons.append(f"unusable for S1: leg-4 minimum not met (ruler pending): "
                           f"{eligible[leg]} eligible < {mins[leg]}")
            continue
        raise Refuse(f"per_leg_minimums.{leg}: {eligible[leg]} eligible < {mins[leg]}")
    if known_good < m["known_good_floor"]:
        raise Refuse(f"known_good_floor: {known_good} known-good cases < {m['known_good_floor']}")
    d = m.get("disjointness")
    if d is None or d["status"] != "pass":
        usable = False
        reasons.append(f"unusable for S1: disjointness {'not recorded' if d is None else d['status']} (§1)")
    elif d["set_sha256"] != set_sha:
        usable = False
        reasons.append("unusable for S1: disjointness is for another set (its set_sha256 differs; M2)")
    if m["env_pin"]["replay_tool"] is None:
        usable = False
        reasons.append("unusable for S1: env_pin.replay_tool not pinned (Hyggja#33)")

    split_counts = {s: sum(1 for c in cases if c["split"] == s) for s in SPLITS}
    return {
        "files": files,
        "split_counts": split_counts,
        "per_leg_eligible_counts": eligible,
        "known_limit_counts": known_limit,
        "known_good_count": known_good,
        "pending_ruler_labels": sorted(set(pending)),
        "ineligible": inelig,
        "eval_sha_check": eval_check,
        "declared_sha256": declared_sha,
        "set_sha256": set_sha,
        "s1_usability": {"usable": usable, "reasons": reasons},
    }


def load_eval_shas(path):
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        raise Refuse(f"{path}: not ASCII")
    shas = set()
    for i, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if not HEX64.match(line):
            raise Refuse(f"{path}:{i}: not a 64-hex statement_sha")
        shas.add(line)
    if not shas:
        raise Refuse(f"{path}: no statement_sha in it (an empty list would certify a check that never ran)")
    return {"shas": shas, "sha256": sha256(raw)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="recompute and fail on drift; writes nothing")
    mode.add_argument("--write", action="store_true", help="freeze: fill the derived fields of MANIFEST.json")
    ap.add_argument("--root", default=".")
    ap.add_argument("--frozen-by", help="who froze the set (required with --write)")
    ap.add_argument("--eval-shas", help="evaluation-split statement_sha list, one per line (sha-only check)")
    ap.add_argument("--drop-eval-check", action="store_true",
                    help="re-freeze a set that had an eval check WITHOUT one (says so; never a silent downgrade)")
    a = ap.parse_args(argv)
    root = Path(a.root)
    mpath = root / CASES_DIR / MANIFEST
    if a.write and not _str(a.frozen_by):
        ap.error("--write needs --frozen-by")
    try:
        if a.write:
            frozen_by = handle(a.frozen_by, "--frozen-by")
        check_root(root)
        if not mpath.is_file():
            if a.write:
                raise Refuse(f"{CASES_DIR}/{MANIFEST} is missing (write the declared fields first)")
            if tracked_case_files(root):
                raise Refuse(f"case files exist but {CASES_DIR}/{MANIFEST} does not (minor 2: no gate by deletion)")
            print(f"freeze: no {CASES_DIR}/{MANIFEST} and no case files: nothing to check")
            return 0
        try:
            m = load_json(mpath.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            raise Refuse(f"MANIFEST.json: not valid JSON ({e})")
        if not isinstance(m, dict):
            raise Refuse("MANIFEST.json: a JSON object")
        if "eval_sha_check" in m and not isinstance(m["eval_sha_check"], dict):
            raise Refuse("eval_sha_check: a malformed record (not an object)")
        if a.write:
            left = dirty(root)
            if left:
                raise Refuse(f"uncommitted changes under {CASES_DIR}: {', '.join(left)} (freeze what is committed)")
        eval_shas = load_eval_shas(a.eval_shas) if a.eval_shas else None
        had_eval = (m.get("eval_sha_check") or {}).get("status") == "pass"
        if a.write and had_eval and eval_shas is None and not a.drop_eval_check:
            raise Refuse("this set had an eval check: pass --eval-shas, or --drop-eval-check to re-freeze without one")
        record = None
        if a.check and eval_shas is None and (m.get("eval_sha_check") or {}).get("status") == "pass":
            record = m["eval_sha_check"]
        derived = compute(root, m, eval_shas, record)
        if a.check:
            if not isinstance(m.get("frozen_at"), str) or not UTC.match(m["frozen_at"]):
                raise Refuse("frozen_at: missing or not a UTC timestamp (the manifest is not frozen)")
            handle(m.get("frozen_by"), "frozen_by")
    except Refuse as e:
        print(f"freeze: REFUSED: {e}")
        return 1
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print(f"freeze: ERROR: {e}", file=sys.stderr)
        return 2

    report(derived)
    if a.check:
        drift = [k for k in derived if k not in m or canon(m[k]) != canon(derived[k])]  # typed: True != 1
        if drift:
            print(f"freeze: DRIFT: MANIFEST.json does not match the case files: {', '.join(drift)}")
            return 1
        print(f"freeze: OK: set_sha256 {derived['set_sha256']}")
        return 0
    out = {k: m[k] for k in DECLARED}
    if "disjointness" in m:
        out["disjointness"] = m["disjointness"]
    out.update(derived)
    unchanged = all(k in m and canon(m[k]) == canon(derived[k]) for k in derived)
    keep_by = isinstance(m.get("frozen_by"), str) and HANDLE.match(m["frozen_by"]) is not None
    if unchanged and isinstance(m.get("frozen_at"), str) and UTC.match(m["frozen_at"]) and keep_by:
        out["frozen_at"], out["frozen_by"] = m["frozen_at"], m["frozen_by"]   # minor 1: a no-op re-freeze
    else:
        out["frozen_at"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        out["frozen_by"] = frozen_by
    fd, tmp = tempfile.mkstemp(dir=str(mpath.parent), prefix=".MANIFEST.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(out, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n")
        os.replace(tmp, mpath)   # atomic: a crash never leaves a half-written manifest (Gemini B2)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    print(f"freeze: FROZEN: set_sha256 {derived['set_sha256']} (post it on Hyggja#8 and the PR)")
    return 0


def report(d):
    print("per-leg eligible: " + ", ".join(f"{k} {v}" for k, v in d["per_leg_eligible_counts"].items()))
    print(f"known-good: {d['known_good_count']}; split: {d['split_counts']}; "
          f"pending_ruler: {len(d['pending_ruler_labels'])}; ineligible labels: {len(d['ineligible'])}")
    for i in d["ineligible"]:
        print(f"  ineligible {i['case_id']} {i['leg']}: {i['reason']}")
    for r in d["s1_usability"]["reasons"]:
        print(f"  {r}")


if __name__ == "__main__":
    sys.exit(main())
