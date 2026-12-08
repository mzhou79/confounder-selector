#!/usr/bin/env python3
"""Validate a Confounder Selector evidence ledger.

Two layers:
  1. Structure: the ledger must conform to references/evidence-schema.json
     (uses the `jsonschema` package when installed, otherwise a built-in
     subset validator that reads the same schema file -- no duplicated rules).
  2. Provenance and category rules: every variable comes from a real paper;
     "must_include" needs peer-reviewed support, pre-exposure timing and
     evidence beyond adjustment practice; "further_consideration" needs a
     reason label; the source scope (PubMed only vs. preprints) is respected
     (see references/literature-protocol.md).

This script does NOT contact PubMed/Crossref. Run scripts/verify_citations.py
first so that `verification_status` reflects a real lookup.

Usage: validate_evidence.py LEDGER.json [--strict]
Exit codes: 0 pass, 1 errors (or warnings with --strict), 2 bad input.
"""
import argparse
import json
import re
import sys
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "references" / "evidence-schema.json"

TRUSTED_STATUSES = {"verified"}
FAILED_STATUSES = {"mismatch", "not_found"}
PREPRINT_DBS = {"arxiv", "medrxiv", "biorxiv", "other_preprint"}
CAUSAL_SUPPORT = {"causes_exposure", "causes_outcome", "associated_with_exposure", "associated_with_outcome"}
MAX_QUOTE_WORDS = 40


# ---------------------------------------------------------------- structure
_TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool,
    "integer": int, "number": (int, float),
}


def _mini_validate(inst, schema, path="$"):
    """Subset of JSON Schema sufficient for evidence-schema.json."""
    errs = []
    t = schema.get("type")
    if t:
        py = _TYPES[t]
        ok = isinstance(inst, py) and not (t in ("integer", "number") and isinstance(inst, bool))
        if not ok:
            return [f"{path}: expected {t}"]
    if "enum" in schema and inst not in schema["enum"]:
        errs.append(f"{path}: {inst!r} not one of {schema['enum']}")
    if isinstance(inst, str):
        if len(inst.strip()) < schema.get("minLength", 0):
            errs.append(f"{path}: too short")
        if "pattern" in schema and not re.search(schema["pattern"], inst):
            errs.append(f"{path}: {inst!r} does not match {schema['pattern']}")
    if isinstance(inst, (int, float)) and not isinstance(inst, bool):
        if "minimum" in schema and inst < schema["minimum"]:
            errs.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and inst > schema["maximum"]:
            errs.append(f"{path}: above maximum {schema['maximum']}")
    if isinstance(inst, list):
        if len(inst) < schema.get("minItems", 0):
            errs.append(f"{path}: needs at least {schema['minItems']} item(s)")
        if "maxItems" in schema and len(inst) > schema["maxItems"]:
            errs.append(f"{path}: at most {schema['maxItems']} item(s)")
        if "items" in schema:
            for i, item in enumerate(inst):
                errs += _mini_validate(item, schema["items"], f"{path}[{i}]")
    if isinstance(inst, dict):
        for k in schema.get("required", []):
            if k not in inst:
                errs.append(f"{path}: missing required '{k}'")
        props = schema.get("properties", {})
        for k, v in inst.items():
            if k in props:
                errs += _mini_validate(v, props[k], f"{path}.{k}")
            elif isinstance(schema.get("additionalProperties"), dict):
                errs += _mini_validate(v, schema["additionalProperties"], f"{path}.{k}")
    return errs


def structural_errors(data, schema):
    try:
        import jsonschema  # type: ignore
    except ImportError:
        return _mini_validate(data, schema)
    validator = jsonschema.Draft202012Validator(schema)
    out = []
    for e in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        loc = "$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in e.absolute_path)
        out.append(f"{loc}: {e.message}")
    return out


# ---------------------------------------------------------------- provenance
def _is_trusted(p, peer_reviewed_only=False):
    """Uploaded by the researcher, or retrieved and verified (and peer reviewed if required)."""
    if p.get("source_type") == "uploaded":
        return True
    if p.get("verification_status") not in TRUSTED_STATUSES:
        return False
    return p.get("peer_reviewed", False) or not peer_reviewed_only


def provenance_checks(data):
    errors, warnings = [], []
    q = data.get("question", {})
    scope = q.get("source_scope")
    estimand = q.get("estimand")

    papers = {}
    for i, p in enumerate(data.get("papers", [])):
        pid = p.get("id")
        if pid in papers:
            errors.append(f"papers[{i}]: duplicate paper id '{pid}'")
        papers[pid] = p
        uploaded = p.get("source_type") == "uploaded"
        if uploaded != (p.get("source_db") == "uploaded"):
            errors.append(f"paper '{pid}': source_db 'uploaded' must go with source_type 'uploaded'")
        if p.get("source_db") == "pubmed" and not p.get("pmid") and p.get("verification_status") == "verified":
            errors.append(f"paper '{pid}': verified PubMed record without a PMID")
        if p.get("source_db") in PREPRINT_DBS and p.get("peer_reviewed"):
            errors.append(f"paper '{pid}': {p['source_db']} records are preprints; set peer_reviewed to false")
        if scope == "pubmed_only" and not uploaded and p.get("source_db") != "pubmed":
            errors.append(f"paper '{pid}': source scope is PubMed only, but this paper comes from {p.get('source_db')}")
        if not uploaded:
            if p.get("verification_status") == "not_applicable":
                errors.append(f"paper '{pid}': retrieved papers cannot be 'not_applicable'; verify them")
            if p.get("verification_status") == "verified" and not (p.get("pmid") or p.get("doi") or p.get("arxiv_id")):
                errors.append(f"paper '{pid}': marked verified but has no PMID, DOI or arXiv ID")
            if p.get("verification_status") == "unverified":
                warnings.append(f"paper '{pid}': retrieved but unverified; run verify_citations.py or check its record page")
    if any(p.get("source_type") == "retrieved" for p in papers.values()) and not data.get("search_log"):
        errors.append("retrieved papers present but search_log is empty; log every query that found them")
    if scope == "pubmed_only":
        for s in data.get("search_log", []):
            if s.get("source") != "pubmed":
                errors.append(f"search '{s.get('query')}': source scope is PubMed only, but it searched {s.get('source')}")

    cited, seen_vars = set(), set()
    for i, c in enumerate(data.get("candidates", [])):
        var = c.get("variable", f"candidates[{i}]")
        key = var.strip().lower()
        if key in seen_vars:
            errors.append(f"'{var}': listed more than once; merge the sources")
        seen_vars.add(key)
        cat, reason = c.get("category"), c.get("reason")
        ev = c.get("evidence", [])
        any_ok, peer_ok, peer_types, peer_adjust_papers = False, False, set(), set()
        for j, e in enumerate(ev):
            pid = e.get("paper_id")
            cited.add(pid)
            p = papers.get(pid)
            if p is None:
                errors.append(f"'{var}' evidence[{j}]: unknown paper '{pid}'")
                continue
            if p.get("verification_status") in FAILED_STATUSES:
                errors.append(f"'{var}' cites paper '{pid}', which failed verification ({p['verification_status']}); remove or correct it")
            if _is_trusted(p):
                any_ok = True
            if _is_trusted(p, peer_reviewed_only=True):
                peer_ok = True
                peer_types.add(e.get("support_type"))
                if e.get("support_type") == "adjusted_in_model":
                    peer_adjust_papers.add(pid)
            q_ = e.get("quote")
            if q_ and len(q_.split()) > MAX_QUOTE_WORDS:
                warnings.append(f"'{var}' evidence[{j}]: quote exceeds {MAX_QUOTE_WORDS} words")

        if not ev and not c.get("researcher_proposed"):
            errors.append(f"'{var}': has no source; every variable must come from a paper (or be marked researcher_proposed)")
        elif ev and not any_ok and not c.get("researcher_proposed"):
            errors.append(f"'{var}': none of its sources is uploaded or verified")

        if cat == "further_consideration":
            if not reason:
                errors.append(f"'{var}': 'further_consideration' needs a reason label (e.g. 'potential mediator')")
            elif reason == "other" and not (c.get("reason_note") or "").strip():
                errors.append(f"'{var}': reason 'other' needs a short reason_note")
        elif cat == "must_include":
            if reason:
                warnings.append(f"'{var}': 'must_include' variables do not take a reason label; it will be ignored")
            if not peer_ok:
                if any_ok:
                    errors.append(f"'{var}': only non-peer-reviewed sources support it; move it to further_consideration (reason 'non-peer-reviewed evidence only')")
                else:
                    errors.append(f"'{var}': 'must_include' needs at least one uploaded or verified peer-reviewed source")
            elif not (peer_types & CAUSAL_SUPPORT) and len(peer_adjust_papers) < 2:
                errors.append(f"'{var}': 'must_include' needs evidence linking it to the exposure or outcome, or adjustment in at least two papers; otherwise use reason 'adjustment practice only'")
            timing = c.get("measurement_timing")
            if timing != "pre_exposure":
                msg = f"'{var}': 'must_include' requires a pre-exposure measurement (timing is '{timing}')"
                (errors if estimand == "total_effect" or timing in ("unclear", "time_varying") else warnings).append(msg)
            if c.get("researcher_proposed") and not peer_ok:
                errors.append(f"'{var}': researcher-proposed variables without literature belong in further_consideration")

    for pid, p in papers.items():
        if p.get("required") and pid not in cited and not (p.get("required_note") or "").strip():
            errors.append(f"required paper '{pid}' is not cited by any variable; cite it or add required_note explaining why")
    return errors, warnings


def validate(data, schema=None):
    """Return (errors, warnings)."""
    if schema is None:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return ["Root must be an object"], []
    s_errs = structural_errors(data, schema)
    if s_errs:
        return s_errs, []  # provenance checks assume valid structure
    return provenance_checks(data)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ledger")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = ap.parse_args(argv)
    try:
        data = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"Could not read JSON: {e}", file=sys.stderr)
        return 2
    errors, warnings = validate(data)
    for e in errors:
        print("ERROR:", e, file=sys.stderr)
    for w in warnings:
        print("WARNING:", w, file=sys.stderr)
    if errors or (args.strict and warnings):
        return 1
    print(f"PASS: structure, provenance and category checks passed ({len(warnings)} warning(s)).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
