#!/usr/bin/env python3
"""Report changed-line count for a diff and compare against review-quality thresholds.

Thresholds come from the two source articles:
  400 lines - 2006 study: review quality degrades significantly beyond this point
  600 lines - median size of an AI-generated PR

Usage:
  python diff_size_check.py                     # unstaged + staged changes vs HEAD
  python diff_size_check.py --staged            # staged changes only
  python diff_size_check.py --base main         # all changes vs a base ref
  python diff_size_check.py --stdin < patch.diff
  python diff_size_check.py --json
  python diff_size_check.py --fail-over 400     # exit 1 when over the limit

Pure standard library, no external dependencies. Output is ASCII-only.
"""

import argparse
import json
import subprocess
import sys

WARN_LINES = 400
AI_MEDIAN_LINES = 600


def git_numstat(args):
    cmd = ["git", "diff", "--numstat"]
    if args.staged:
        cmd.append("--cached")
    if args.base:
        cmd.append(args.base)
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except FileNotFoundError:
        sys.exit("ERROR: git not found. Use --stdin to pass a diff directly.")
    except subprocess.CalledProcessError as exc:
        sys.exit("ERROR: git diff failed: " + (exc.stderr or "").strip())
    return parse_numstat(result.stdout)


def parse_numstat(text):
    added = deleted = files = 0
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        a, d = parts[0], parts[1]
        if a == "-" or d == "-":  # binary file
            continue
        try:
            added += int(a)
            deleted += int(d)
            files += 1
        except ValueError:
            continue
    return added, deleted, files


def parse_unified_diff(text):
    added = deleted = 0
    files = 0
    for line in text.splitlines():
        if line.startswith("+++ ") or line.startswith("--- "):
            if line.startswith("+++ ") and not line.startswith("+++ /dev/null"):
                files = max(files, 1)
        elif line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            deleted += 1
    return added, deleted, files


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--staged", action="store_true", help="inspect staged changes only")
    parser.add_argument("--base", metavar="REF", help="compare against a base ref")
    parser.add_argument("--stdin", action="store_true", help="read a unified diff from stdin")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--fail-over", type=int, metavar="N",
                        help="exit 1 when changed lines exceed N")
    args = parser.parse_args()

    if args.stdin:
        added, deleted, files = parse_unified_diff(sys.stdin.read())
    else:
        added, deleted, files = git_numstat(args)

    changed = added + deleted

    if changed > WARN_LINES:
        verdict = "OVER_400_LINE_THRESHOLD"
    elif changed > WARN_LINES // 2:
        verdict = "APPROACHING_THRESHOLD"
    else:
        verdict = "WITHIN_REVIEWABLE_RANGE"

    if changed >= AI_MEDIAN_LINES:
        note = ("At or above the median AI-generated PR size. Prefer intent, "
                "acceptance criteria and verification evidence over line-by-line diff reading.")
    elif changed > WARN_LINES:
        note = "Beyond the range where humans demonstrably review well. Suggest splitting the change."
    else:
        note = "Small, digestible change. Review flow can stay human-centric."

    payload = {
        "added": added,
        "deleted": deleted,
        "changed_lines": changed,
        "files": files,
        "threshold_400": WARN_LINES,
        "ai_pr_median_600": AI_MEDIAN_LINES,
        "verdict": verdict,
        "note": note,
    }

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print("Changed lines: {} (+{} / -{}) across {} file(s)".format(
            changed, added, deleted, files))
        print("Verdict: {}".format(verdict))
        print("Note: {}".format(note))

    if args.fail_over is not None and changed > args.fail_over:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
