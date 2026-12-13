#!/usr/bin/env python3
"""
Check the patch set before it is applied to a source tree.

A hunk header carries the number of lines it removes and adds; a header that
disagrees with its body makes `patch` apply the hunk at the wrong place, or
reject it, and the failure surfaces much later as a compile error in an
unrelated file. `patch.py` orders the set by file name alone, so two patches
with the same name would also shadow each other.

    python3 browser/scripts/check-patches.py
"""

import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "patches"
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def hunks(text):
    """(line number, header old/new counts, body old/new counts) for every hunk."""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = HUNK.match(lines[i])
        if not m:
            i += 1
            continue
        old = new = 0
        j = i + 1
        while j < len(lines):
            body = lines[j]
            if body.startswith(("@@ ", "diff --git", "--- ", "+++ ")):
                break
            if body.startswith("\\"):
                pass  # "\ No newline at end of file" belongs to neither side
            elif body == "" or body.startswith(" "):
                old += 1
                new += 1
            elif body.startswith("-"):
                old += 1
            elif body.startswith("+"):
                new += 1
            else:
                break
            j += 1
        want_old = 1 if m.group(2) is None else int(m.group(2))
        want_new = 1 if m.group(4) is None else int(m.group(4))
        yield i + 1, want_old, want_new, old, new
        i = j


def main():
    patches = sorted(ROOT.rglob("*.patch"))
    problems = []
    for name, n in Counter(p.name for p in patches).items():
        if n > 1:
            problems.append(f"{name}: {n} patches share this file name, and patch.py orders by name alone")
    total = 0
    for p in patches:
        where = p.relative_to(ROOT)
        text = p.read_text(encoding="utf-8", errors="replace")
        if not text.strip():
            problems.append(f"{where}: empty")
            continue
        count = 0
        for line, want_old, want_new, old, new in hunks(text):
            count += 1
            if (want_old, want_new) != (old, new):
                problems.append(f"{where}:{line}: header says -{want_old} +{want_new}, body has -{old} +{new}")
        if count == 0:
            problems.append(f"{where}: no hunk")
        total += count
    if problems:
        sys.exit("patch set problems:\n" + "\n".join(f"  {x}" for x in problems))
    print(f"patch set OK: {len(patches)} patches, {total} hunks")


if __name__ == "__main__":
    main()
