#!/usr/bin/env python3
"""Normalize and diff two UI snapshots (accessibility-tree text or page text).

Strips volatile content (timestamps, uuids, generated ids, relative times) so the
diff shows real UI changes, not noise. Extra app-specific volatile patterns can be
masked with --mask (regex, repeatable).

Usage:
    snapshot_diff.py before.snapshot after.snapshot [--mask REGEX ...] [--json]

Output: unified diff of normalized snapshots on stdout; with --json, a summary
object {changed, added_lines, removed_lines, diff} instead.
"""
import argparse
import difflib
import json
import re
import sys

DEFAULT_MASKS = [
    # ISO timestamps and common date/time formats
    (r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?(\.\d+)?(Z|[+-]\d{2}:?\d{2})?", "<TIMESTAMP>"),
    # clock times require a colon — a bare "N/NN" is more often pagination ("Page 2/12")
    # or a counter ("3/50 selected"), and masking those erases real UI changes
    (r"\b\d{1,2}:\d{2}(:\d{2})?(\s?(AM|PM|am|pm))?\b", "<TIME>"),
    (r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", "<DATE>"),
    (r"\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4}", "<DATE>"),
    # relative times, incl. abbreviated units ("2 min ago", "3 hrs ago", "10m ago")
    (r"\b(a|an|\d+)\s*(s|sec|secs|second|seconds|m|min|mins|minute|minutes|h|hr|hrs|hour|hours"
     r"|d|day|days|w|wk|wks|week|weeks|mo|mos|month|months|y|yr|yrs|year|years)\.?\s+ago\b", "<RELTIME>"),
    (r"\bjust now\b", "<RELTIME>"),
    # uuids / long hex ids / long numeric ids
    (r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b", "<UUID>"),
    (r"\b[0-9a-fA-F]{16,}\b", "<HEXID>"),
    (r"\bid[=:]\s*\d{4,}\b", "id=<ID>"),
    # framework ref ids that change per capture (e.g. ref_12, #ember123, :r5:)
    (r"\bref_\d+\b", "<REF>"),
    (r":r[0-9a-z]+:", "<REACTID>"),
]


def normalize(text: str, extra_masks: list[str]) -> list[str]:
    masks = DEFAULT_MASKS + [(m, "<MASKED>") for m in extra_masks]
    lines = []
    for line in text.splitlines():
        for pattern, repl in masks:
            line = re.sub(pattern, repl, line)
        # collapse runs of whitespace; they vary with tree indentation of dynamic nodes
        lines.append(re.sub(r"[ \t]+", " ", line.rstrip()))
    return lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--mask", action="append", default=[],
                    help="extra volatile regex to mask (repeatable)")
    ap.add_argument("--json", action="store_true", help="emit JSON summary")
    args = ap.parse_args()

    with open(args.before, encoding="utf-8", errors="replace") as f:
        before = normalize(f.read(), args.mask)
    with open(args.after, encoding="utf-8", errors="replace") as f:
        after = normalize(f.read(), args.mask)

    diff = list(difflib.unified_diff(before, after, fromfile="before",
                                     tofile="after", lineterm=""))
    added = sum(1 for l in diff if l.startswith("+") and not l.startswith("+++"))
    removed = sum(1 for l in diff if l.startswith("-") and not l.startswith("---"))

    if args.json:
        print(json.dumps({"changed": bool(diff), "added_lines": added,
                          "removed_lines": removed, "diff": "\n".join(diff)}))
    else:
        if diff:
            print("\n".join(diff))
        else:
            print("(no differences after normalization)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
