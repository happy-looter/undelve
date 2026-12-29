#!/usr/bin/env python3
"""Count how often each rule fires on human and on AI texts.

    python3 tests/corpus_report.py CORPUS_FOLDER [--half tune|report|all] [--full] [--json]

CORPUS_FOLDER holds human-*.jsonl and ai-*.jsonl, one {"text": ...} per line, such as
tests/eval/slopbench/corpus in github.com/pablocaeg/sloptotal. Files with "polished" in
the name are skipped. Even lines are the tuning half, odd lines the reporting half.
"""
import argparse
import collections
import glob
import json
import os

from helpers import undelve


def load(folder, side, half):
    texts = []
    for path in sorted(glob.glob(os.path.join(folder, side + "-*.jsonl"))):
        if "polished" in path:
            continue
        with open(path, encoding="utf-8") as handle:
            for n, line in enumerate(handle):
                if half == "all" or n % 2 == (0 if half == "tune" else 1):
                    row = json.loads(line)
                    texts.append((row.get("source", os.path.basename(path)), row["text"]))
    return texts


def measure(folder, half="report", full=False):
    checker = undelve()
    out = {"half": half, "strength": "full" if full else "light", "texts": {}, "any_finding": {}, "any_ban": {}, "any_except_house_style": {}, "rules": {}}
    verdicts = {i: r["verdict"] for i, r in checker.RULES.items() if r.get("detector") and r["verdict"] in ("ban", "limit")}
    house = {"em-dash", "emoji-decoration"}
    shares = {}
    for side in ("human", "ai"):
        texts = load(folder, side, half)
        hits = collections.Counter()
        for _, text in texts:
            found = {f["id"] for f in checker.check(text, full=full)["findings"] if f["verdict"] in ("ban", "limit")}
            hits.update(found)
            hits["*any"] += bool(found)
            hits["*house"] += bool(found - house)
            hits["*ban"] += any(verdicts[i] == "ban" for i in found - house)
        out["texts"][side] = len(texts)
        shares[side] = {key: round(100 * n / max(1, len(texts)), 2) for key, n in hits.items()}
        out["any_finding"][side] = shares[side].get("*any", 0)
        out["any_except_house_style"][side] = shares[side].get("*house", 0)
        out["any_ban"][side] = shares[side].get("*ban", 0)
    for rule_id, verdict in verdicts.items():
        out["rules"][rule_id] = {"verdict": verdict, "human_pct": shares["human"].get(rule_id, 0.0),
                                 "ai_pct": shares["ai"].get(rule_id, 0.0)}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder")
    parser.add_argument("--half", choices=("tune", "report", "all"), default="report")
    parser.add_argument("--full", action="store_true", help="measure check --full")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = measure(args.folder, args.half, args.full)
    if args.json:
        print(json.dumps(result, indent=1))
        return
    print("%s half: %s texts" % (args.half, result["texts"]))
    for key in ("any_finding", "any_except_house_style", "any_ban"):
        print("%-24s human %5.1f%%   ai %5.1f%%" % (key, result[key]["human"], result[key]["ai"]))
    for rule_id, r in sorted(result["rules"].items(), key=lambda x: (x[1]["verdict"], -x[1]["human_pct"])):
        print("%-6s %-26s human %6.2f%%   ai %6.2f%%" % (r["verdict"], rule_id, r["human_pct"], r["ai_pct"]))


if __name__ == "__main__":
    main()
