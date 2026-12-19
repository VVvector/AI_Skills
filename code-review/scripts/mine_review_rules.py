#!/usr/bin/env python3
"""Extract recurring candidate rule topics from historical code review comments.

Implements the reduce/extract part of the Codify pipeline described in
"Fighting Slop". Starting recipe: mine the last 1000 comments, extract the
top 20 recurring issues, then turn them into automated CI checks.

Output is a shortlist of CANDIDATE topics, not finished rules. Each topic
must still be written up with an owner using assets/invariant-template.md and
validated in shadow mode before becoming a blocking check.

Input formats (auto-detected, or forced with --format):
  json    - a JSON array of strings, or of objects with body/text/comment/path
  jsonl   - one JSON value per line (same shapes as json)
  text    - one comment per line

Usage:
  python mine_review_rules.py --input comments.json --top 20
  python mine_review_rules.py --input comments.txt --format text --json
  cat comments.jsonl | python mine_review_rules.py --top 10

Pure standard library, no external dependencies. Output is ASCII-only.
"""

import argparse
import json
import re
import sys
from collections import Counter

STOPWORDS = set("""
a an the and or but if then else for to of in on at by with from as is are was
were be been being this that these those it its i you we they he she my our your
their not no yes can could should would will may might must do does did done have
has had about into over under again more most some any all each other such only
own same so than too very just also now here there when where why how what which
who whom please thanks thank code change changes changed pr pull request review
reviewer comment comments line lines file files think looks like want need make
use using used get got see seems maybe instead don didn doesn isn wasn can't
""".split())

WORD_RE = re.compile(r"[a-z][a-z0-9_+#.-]{1,}")
CJK_RE = re.compile(r"[\u4e00-\u9fff]+")
BODY_KEYS = ("body", "text", "comment", "message", "content", "diff_hunk")
PATH_KEYS = ("path", "file", "file_path")


def load_comments(path, fmt):
    if path:
        with open(path, "r", encoding="utf-8") as handle:
            raw = handle.read()
    else:
        raw = sys.stdin.read()
    if not raw.strip():
        sys.exit("ERROR: no input provided")
    if fmt is None:
        stripped = raw.lstrip()
        fmt = "json" if stripped.startswith("[") else (
            "jsonl" if stripped.startswith("{") else "text")

    comments = []
    if fmt == "json":
        data = json.loads(raw)
        if not isinstance(data, list):
            sys.exit("ERROR: json input must be an array")
        comments = [normalize(item) for item in data]
    elif fmt == "jsonl":
        for line in raw.splitlines():
            line = line.strip()
            if line:
                comments.append(normalize(json.loads(line)))
    else:
        comments = [{"body": line, "path": ""} for line in raw.splitlines() if line.strip()]
    return [c for c in comments if c["body"]]


def normalize(item):
    if isinstance(item, str):
        return {"body": item, "path": ""}
    if isinstance(item, dict):
        body = next((str(item[k]) for k in BODY_KEYS if item.get(k)), "")
        path = next((str(item[k]) for k in PATH_KEYS if item.get(k)), "")
        return {"body": body, "path": path}
    return {"body": str(item), "path": ""}


def tokenize(text):
    text = text.lower()
    words = [w.strip("._-+#") for w in WORD_RE.findall(text)]
    words = [w for w in words if len(w) > 2 and w not in STOPWORDS and not w.isdigit()]
    # Lightweight CJK bigrams so Chinese review comments also produce topics.
    for chunk in CJK_RE.findall(text):
        words += [chunk[i:i + 2] for i in range(len(chunk) - 1)]
    return words


def analyze(comments, top):
    unigrams = Counter()
    bigrams = Counter()
    topic_examples = {}
    topic_paths = {}
    for c in comments:
        words = tokenize(c["body"])
        unigrams.update(words)
        pairs = ["{} {}".format(words[i], words[i + 1]) for i in range(len(words) - 1)]
        bigrams.update(pairs)
        for bg in set(pairs):
            topic_examples.setdefault(bg, c["body"].strip().replace("\n", " ")[:180])
            if c["path"]:
                topic_paths.setdefault(bg, c["path"])

    candidates = []
    for phrase, count in bigrams.most_common(top * 4):
        if count < 2:
            continue
        # Prefer phrases made of individually frequent words (recurring issues).
        score = count + 0.5 * min(unigrams[p] for p in phrase.split())
        candidates.append({
            "topic": phrase,
            "occurrences": count,
            "score": round(score, 1),
            "example": topic_examples.get(phrase, ""),
            "sample_path": topic_paths.get(phrase, ""),
        })
        if len(candidates) >= top:
            break
    return {
        "comments_analyzed": len(comments),
        "top_keywords": [w for w, _ in unigrams.most_common(15)],
        "candidates": candidates,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", metavar="FILE", help="input file; omit to read stdin")
    parser.add_argument("--format", choices=("json", "jsonl", "text"),
                        help="force input format (auto-detected by default)")
    parser.add_argument("--top", type=int, default=20, help="number of candidate topics")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args()

    result = analyze(load_comments(args.input, args.format), args.top)

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        print("Analyzed {} review comments".format(result["comments_analyzed"]))
        print("Top keywords: " + ", ".join(result["top_keywords"]))
        print("\nCandidate recurring issues (write up with assets/invariant-template.md):")
        for i, c in enumerate(result["candidates"], 1):
            suffix = " path=" + c["sample_path"] if c["sample_path"] else ""
            print("{:2d}. {} (x{}){}".format(i, c["topic"], c["occurrences"], suffix))
            print("    e.g. {}".format(c["example"]))
        if not result["candidates"]:
            print("(no phrase repeated at least twice; enlarge the corpus)")
        print("\nREMINDER: candidates are not rules. Assign an owner, verify in "
              "shadow mode, and expect only a minority to become deterministic CI checks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
