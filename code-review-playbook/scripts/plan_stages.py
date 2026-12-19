#!/usr/bin/env python3
"""Suggest orthogonal review stages for a diff.

Pure standard library. Output is ASCII to avoid Windows console encoding issues.
The output is a SUGGESTION: final stage selection belongs to the planning stage,
which applies "Always err on the side of running more stages".
"""

import argparse
import json
import sys

CORE_STAGES = ["goal", "implementation", "execution-flow"]
OPTIONAL_STAGES = ["resources", "locking", "security", "performance", "hardware"]

PATH_HINTS = {
    "hardware": [
        "drivers/", "arch/", "sound/", "soc/", "dts", "bindings/", "device-tree",
        "firmware/", "hw/", "hal/", "peripheral",
    ],
    "security": [
        "auth/", "security/", "crypto/", "selinux/", "acl", "permission",
        "webhook", "login", "session", "sanitize", "validation/",
    ],
    "locking": [
        "lock/", "sync/", "concurrency/", "atomic/", "rcu", "thread", "async/",
    ],
    "resources": [
        "alloc/", "memory/", "pool/", "lifecycle", "db/", "migration", "storage/",
    ],
    "performance": [
        "perf/", "cache/", "scheduler/", "hotpath", "benchmark/", "index/",
    ],
}

TEXT_HINTS = {
    "hardware": [
        "register", "irq", "dma_", "mmio", "ioremap", "gpio", "pinctrl", "clk_",
        "power_domain", "spin_lock_irq", "readl", "writel", "dt_", "of_property",
    ],
    "security": [
        "copy_to_user", "copy_from_user", "ioctl", "netlink", "sysfs", "untrusted",
        "capable(", "cap_", "token", "secret", "credential", "deserialize",
        "ssrf", "csrf", "xss", "threat_model", "bounds_check", "sanitize",
    ],
    "locking": [
        "mutex", "spinlock", "spin_lock", "rcu_read", "synchronize_rcu", "atomic_",
        "semaphore", "workqueue", "tokio::", "spawn(", "await ", "smp_mb",
        "seqlock", "barrier(", "lock_guard", "condvar",
    ],
    "resources": [
        "malloc", "kzalloc", "kmalloc", "devm_", "kfree", "free(", "drop(",
        "refcount", "kref", "arc::", "box::", "cancel_work", "del_timer",
        "teardown", "cleanup", "shutdown", "unregister", "rollback", "transaction",
    ],
    "performance": [
        "fsync", "flush_workqueue", "broadcast", "ipi", "fast_path", "offload",
        "false_sharing", "cacheline", "o(n)", "hot_path", "prefetch", "batch",
    ],
}

TRIVIAL_PATHS = [".md", ".rst", ".txt", "readme", "changelog", "license", "docs/", "comment"]


def parse_diff(text):
    paths, added = [], []
    for line in text.splitlines():
        if line.startswith("+++ "):
            p = line[4:].strip()
            if p.startswith("b/"):
                p = p[2:]
            if p != "/dev/null":
                paths.append(p)
        elif line.startswith("+") and not line.startswith("+++"):
            added.append(line[1:])
    return paths, "\n".join(added).lower()


def is_trivial(paths, added_text):
    if not paths:
        return False
    doc_only = all(any(t in p.lower() for t in TRIVIAL_PATHS) for p in paths)
    code_words = ["fn ", "def ", "function ", "class ", "struct ", "=", "return ", "if ("]
    no_code = not any(w in added_text for w in code_words)
    return doc_only and no_code


def suggest(paths, added_text, all_stages=False):
    lower_paths = [p.lower() for p in paths]
    hits = {stage: [] for stage in OPTIONAL_STAGES}

    for stage, hints in PATH_HINTS.items():
        for p in lower_paths:
            for h in hints:
                if h in p:
                    hits[stage].append("path:" + h)
                    break
    for stage, hints in TEXT_HINTS.items():
        for h in hints:
            if h in added_text:
                hits[stage].append("code:" + h)

    trivial = is_trivial(paths, added_text)
    reasons = {}
    for stage in OPTIONAL_STAGES:
        if hits[stage]:
            reasons[stage] = "signals: " + ", ".join(sorted(set(hits[stage]))[:4])
        elif trivial:
            reasons[stage] = "omitted: trivial doc/comment-only change"
        else:
            reasons[stage] = "included by CRITICAL BIAS RULE (no explicit signal)"

    if trivial and not all_stages:
        relevant = []
    elif all_stages:
        relevant = list(OPTIONAL_STAGES)
    else:
        relevant = list(OPTIONAL_STAGES)  # bias rule: include by default

    efforts = {}
    for stage in CORE_STAGES:
        efforts[stage] = "medium" if trivial else "high"
    for stage in relevant:
        efforts[stage] = "high"

    return {
        "core_stages": CORE_STAGES,
        "relevant_stages": relevant,
        "skipped_stages": [s for s in OPTIONAL_STAGES if s not in relevant],
        "stage_efforts": efforts,
        "reasons": reasons,
        "trivial_change": trivial,
        "changed_paths": paths[:20],
        "bias_rule": "CRITICAL BIAS RULE: Always err on the side of running more stages",
        "note": "Suggestion only. Planning stage makes the final call; add project-specific stages as needed.",
    }


def print_text(r):
    print("Core stages (always run): " + ", ".join(r["core_stages"]))
    print("Optional stages to run: " + (", ".join(r["relevant_stages"]) or "(none)"))
    if r["skipped_stages"]:
        print("Skipped: " + ", ".join(r["skipped_stages"]))
    print("Effort: " + ", ".join("{}={}".format(k, v) for k, v in r["stage_efforts"].items()))
    print("Trivial change: " + ("yes" if r["trivial_change"] else "no"))
    if r["changed_paths"]:
        print("Changed paths (up to 20): " + ", ".join(r["changed_paths"]))
    print("Reasons:")
    for stage in OPTIONAL_STAGES:
        print("  {:12s} {}".format(stage, r["reasons"][stage]))
    print(r["bias_rule"])


def main():
    ap = argparse.ArgumentParser(description="Suggest review stages for a diff")
    ap.add_argument("path", nargs="?", help="diff file (or use --stdin)")
    ap.add_argument("--stdin", action="store_true", help="read diff from stdin")
    ap.add_argument("--paths", help="comma-separated changed paths, no diff needed")
    ap.add_argument("--all", action="store_true", dest="all_stages",
                    help="force all optional stages even for trivial changes")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args()

    if args.paths:
        paths = [p.strip() for p in args.paths.split(",") if p.strip()]
        text = ""
    elif args.stdin:
        text = sys.stdin.read()
        paths, added = parse_diff(text)
        text = added
    elif args.path:
        with open(args.path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
        paths, added = parse_diff(raw)
        text = added
    else:
        ap.error("provide a diff path, --stdin, or --paths")

    r = suggest(paths, text.lower(), args.all_stages)
    if args.json:
        print(json.dumps(r, indent=2, ensure_ascii=True))
    else:
        print_text(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
