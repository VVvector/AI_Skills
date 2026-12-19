#!/usr/bin/env python3
"""Validate the code-review-playbook findings protocol.

Pure standard library. Output is ASCII to avoid Windows console encoding issues.
Exit code 1 on any FAIL; warnings do not fail unless --strict is given.
"""

import argparse
import json
import sys

ARRAYS = ["findings", "inconclusive_concerns", "dismissed_concerns"]
SEVERITIES = ["Critical", "High", "Medium", "Low"]
CLASSES = ["CORRECTNESS", "RULE"]
SIDES = ["PARENT", "REVISION"]
SIGNALS = ["mixed_signals", "speculative_dismissal", "speculative_concern", "series_interaction", "human_decision"]
LOC_FIELDS = ["file", "function_or_symbol", "line", "code_snippet", "side", "why_this_location_matters"]


def load(path, use_stdin):
    raw = sys.stdin.read() if use_stdin else open(path, "r", encoding="utf-8").read()
    try:
        return json.loads(raw)
    except ValueError as e:
        return {"__parse_error__": str(e)}


class Report:
    def __init__(self):
        self.fails, self.warns = [], []

    def fail(self, msg):
        self.fails.append("FAIL: " + msg)

    def warn(self, msg):
        self.warns.append("WARN: " + msg)

    def finish(self, strict):
        for w in self.warns:
            print(w)
        if self.fails:
            for f in self.fails:
                print(f)
            print("RESULT: INVALID ({} errors, {} warnings)".format(len(self.fails), len(self.warns)))
            return 1
        n = len(self.warns) if strict else 0
        if strict and n:
            print("RESULT: INVALID under --strict ({} warnings)".format(n))
            return 1
        print("RESULT: VALID ({} errors, {} warnings)".format(len(self.fails), len(self.warns)))
        return 0


def check_location(rep, where, loc):
    if not isinstance(loc, dict):
        rep.fail("{}: location is not an object".format(where))
        return
    for k in LOC_FIELDS:
        if k not in loc:
            rep.fail("{}: location missing '{}'".format(where, k))
    side = loc.get("side")
    if side is not None and side not in SIDES:
        rep.fail("{}: location.side must be PARENT or REVISION (got {})".format(where, side))
    line = loc.get("line")
    if line is not None and (not isinstance(line, int) or isinstance(line, bool)):
        rep.fail("{}: location.line must be integer or null".format(where))
    if not loc.get("code_snippet"):
        rep.warn("{}: location.code_snippet is empty".format(where))


def check_item(rep, item, where, consolidated):
    if not isinstance(item, dict):
        rep.fail("{}: item is not an object".format(where))
        return
    for key in ["id", "type", "reasoning", "locations"]:
        if key not in item:
            rep.fail("{}: missing '{}'".format(where, key))
    if not item.get("id"):
        rep.fail("{}: empty id".format(where))
    if not item.get("reasoning"):
        rep.fail("{}: empty reasoning".format(where))
    elif len(str(item["reasoning"])) < 40:
        rep.warn("{}: reasoning looks too short to carry concrete code proof".format(where))
    if consolidated:
        ids = item.get("source_ids")
        if not isinstance(ids, list) or not ids:
            rep.fail("{}: source_ids must be a non-empty array (LINEAGE REQUIREMENT)".format(where))
    pe = item.get("preexisting")
    if pe is not None and not isinstance(pe, bool):
        rep.fail("{}: preexisting must be boolean".format(where))
    locs = item.get("locations")
    if locs is None:
        locs = []
    if not isinstance(locs, list):
        rep.fail("{}: locations must be an array".format(where))
    else:
        if not locs:
            rep.warn("{}: no locations provided".format(where))
        for i, loc in enumerate(locs):
            check_location(rep, "{}/locations[{}]".format(where, i), loc)


def check_finding(rep, item, where):
    cls = item.get("class")
    if cls not in CLASSES:
        rep.fail("{}: class must be CORRECTNESS or RULE (DECISION belongs to the L2 decision track, not findings)".format(where))
    sev = item.get("severity")
    if sev not in SEVERITIES:
        rep.fail("{}: severity must be one of {} (got {})".format(where, SEVERITIES, sev))
    if not item.get("severity_explanation"):
        rep.fail("{}: missing severity_explanation".format(where))
    elif len(str(item["severity_explanation"])) < 60:
        rep.warn("{}: severity_explanation may not cover the three dimensions".format(where))
    if item.get("speculative") is True:
        if sev in ("Critical", "High"):
            rep.fail("{}: speculative finding must be capped at Medium or Low".format(where))
        if not item.get("speculative_reason"):
            rep.warn("{}: speculative finding lacks speculative_reason".format(where))


def check_inconclusive(rep, item, where):
    sig = item.get("signal_reason")
    if sig is not None and sig not in SIGNALS:
        rep.warn("{}: unknown signal_reason '{}'".format(where, sig))


def check_dismissal(rep, item, where, input_ids):
    src = item.get("source_ids") or []
    promoted = [s for s in src if str(s).startswith("C")]
    if promoted and not item.get("counter_evidence"):
        rep.fail("{}: CRITICAL INVARIANT - concern {} dismissed without counter_evidence; "
                 "route to inconclusive_concerns instead".format(where, ",".join(map(str, promoted))))
    if not item.get("counter_evidence") and not item.get("reasoning"):
        rep.fail("{}: dismissal needs concrete counter-evidence code".format(where))
    if input_ids is not None:
        for s in src:
            if str(s) not in input_ids:
                rep.warn("{}: source_ids references unknown input '{}'".format(where, s))


def main():
    ap = argparse.ArgumentParser(description="Validate code-review-playbook findings JSON")
    ap.add_argument("path", nargs="?", help="consolidated JSON file (or use --stdin)")
    ap.add_argument("--stdin", action="store_true", help="read JSON from stdin")
    ap.add_argument("--inputs", help="stage-output JSON to check lineage coverage against")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    args = ap.parse_args()

    if not args.path and not args.stdin:
        ap.error("provide a JSON path or --stdin")

    data = load(args.path, args.stdin)
    rep = Report()
    if "__parse_error__" in data:
        rep.fail("JSON parse error: " + str(data["__parse_error__"]))
        return rep.finish(args.strict)

    for name in ARRAYS:
        if name not in data:
            rep.fail("missing '{}' array".format(name))
        elif not isinstance(data[name], list):
            rep.fail("'{}' must be an array".format(name))

    input_ids = None
    if args.inputs:
        inp = load(args.inputs, False)
        if "__parse_error__" in inp:
            rep.fail("--inputs JSON parse error: " + str(inp["__parse_error__"]))
        else:
            input_ids = set()
            for key in ["concerns", "dismissed_concerns"]:
                for it in inp.get(key) or []:
                    if isinstance(it, dict) and it.get("id"):
                        input_ids.add(str(it["id"]))

    seen, all_source_ids = {}, []
    for name in ARRAYS:
        items = data.get(name) or []
        if not isinstance(items, list):
            continue
        for i, item in enumerate(items):
            where = "{}[{}]".format(name, i)
            check_item(rep, item, where, consolidated=True)
            if not isinstance(item, dict):
                continue
            iid = item.get("id")
            if iid:
                if iid in seen:
                    rep.fail("{}: duplicate id '{}' (first seen at {})".format(where, iid, seen[iid]))
                else:
                    seen[iid] = where
            src = item.get("source_ids") or []
            if isinstance(src, list):
                all_source_ids.extend(str(s) for s in src)
            if name == "findings":
                check_finding(rep, item, where)
            elif name == "inconclusive_concerns":
                check_inconclusive(rep, item, where)
            else:
                check_dismissal(rep, item, where, input_ids)

    if input_ids is not None:
        missing = sorted(input_ids - set(all_source_ids))
        if missing:
            rep.fail("LINEAGE REQUIREMENT: input ids not covered by any source_ids: " + ", ".join(missing))
        print("Lineage: {}/{} input ids covered".format(len(input_ids) - len(missing), len(input_ids)))

    counts = ", ".join("{}={}".format(k, len(data.get(k) or [])) for k in ARRAYS)
    print("Counts: " + counts)
    return rep.finish(args.strict)


if __name__ == "__main__":
    sys.exit(main())
