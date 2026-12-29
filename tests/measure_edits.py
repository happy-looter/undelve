#!/usr/bin/env python3
"""How much did each tool change? Texts left alone, share of words changed, length.

    python3 tests/measure_edits.py BEFORE_FOLDER EDITED_FOLDER [EDITED_FOLDER ...] [--groups groups.json] [--json]

Each folder holds the same file names (*.md, *.txt). groups.json may put the texts in groups,
for example {"01.md": "human", "02.md": "ai"}. Curly and straight quotation marks count as equal.
Standard library only.
"""
import argparse
import difflib
import json
import os
import re
import statistics

FLAT = str.maketrans("\u201c\u201d\u2018\u2019", "\"\"''")


def tokens(path):
    with open(path, encoding="utf-8") as handle:
        return re.findall(r"\w+(?:['-]\w+)*|[^\w\s]", handle.read().translate(FLAT))


def changed(before, after):
    """Words and marks that were replaced, added or removed, as a share of the original."""
    steps = difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
    return sum(max(i2 - i1, j2 - j1) for step, i1, i2, j1, j2 in steps if step != "equal") / max(1, len(before))


def measure(before, edited, groups=None):
    """{group: {file: (share changed, change in length)}}"""
    out = {}
    for name in sorted(os.listdir(before)):
        path = os.path.join(edited, name)
        if not name.endswith((".md", ".txt")) or not os.path.exists(path):
            continue
        a, b = tokens(os.path.join(before, name)), tokens(path)
        out.setdefault((groups or {}).get(name, "all"), {})[name] = (changed(a, b), len(b) / max(1, len(a)) - 1)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("before")
    parser.add_argument("edited", nargs="+")
    parser.add_argument("--groups")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    groups = None
    if args.groups:
        with open(args.groups, encoding="utf-8") as handle:
            groups = json.load(handle)
    result = {os.path.basename(os.path.normpath(folder)): measure(args.before, folder, groups) for folder in args.edited}
    if args.json:
        print(json.dumps(result, indent=1))
        return
    for tool, by_group in result.items():
        for group, rows in sorted(by_group.items()):
            share, length = [r[0] for r in rows.values()], [r[1] for r in rows.values()]
            print("%-14s %-8s %3d texts, %3d left alone, words changed: mean %.1f%%, median %.1f%%, most %.1f%%, length %+.1f%%" % (
                tool, group, len(rows), sum(s == 0 for s in share), 100 * statistics.mean(share),
                100 * statistics.median(share), 100 * max(share), 100 * statistics.mean(length)))


if __name__ == "__main__":
    main()
