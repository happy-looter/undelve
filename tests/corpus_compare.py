#!/usr/bin/env python3
"""Plant harmless and harmful changes in human texts and count what compare reports.

    python3 tests/corpus_compare.py CORPUS_FOLDER [--half tune|report|all] [--every N]

CORPUS_FOLDER: see corpus_report.py.
"""
import argparse
import collections
import concurrent.futures
import os
import random
import re
import textwrap

from corpus_report import load
from helpers import SCRIPT, load_module

U = load_module(os.environ.get("UNDELVE_SCRIPT", SCRIPT), "undelve")  # another version of the checker, to compare rates


def rewrap(text):
    parts = text.split("\n\n")
    return "\n\n".join(p if "\n" in p or re.match(r"\s*([-*#>|]|\d+[.)])", p) else
                       textwrap.fill(p, 72, break_long_words=False, break_on_hyphens=False) for p in parts)


def paragraphs_reversed(text):
    return text if re.search("[\"\u201c]", text) else "\n\n".join(text.split("\n\n")[::-1])


def outside_quotes(pattern, new):
    def change(text):
        return text if re.search("[\"\u201c\u2018]|(?<!\\w)'", text) else re.sub(pattern, new, text)
    return change


HARMLESS = {
    "same text": lambda text: text,
    "lines wrapped again": rewrap,
    "paragraphs in reverse order": paragraphs_reversed,
    "is not to isn't": lambda text: contraction(text),
    "because to since": outside_quotes(r"\bbecause\b", "since"),
    "may to might": outside_quotes(r"\bmay\b", "might"),
    "% to percent": outside_quotes(r"(\d)%", r"\1 percent"),
    "no thousands comma": outside_quotes(r"(?<=\d),(?=\d{3}\b)", ""),
}


def contraction(text):
    changed = outside_quotes(r"\b(did|does|is|was|are|were) not\b", r"\1n't")(text)
    return text if changed == text else changed.replace("n't", "n\u2019t") if "\u2019" in text else changed


def cut(pattern, new=""):
    """Change one random match."""
    def change(text):
        found = list(re.finditer(pattern, text))
        if not found:
            return None
        m = random.choice(found)
        return text[:m.start()] + (new(m) if callable(new) else new) + text[m.end():]
    return change


def digit(text):
    changed = cut(r"(?<![\w.,])\d{2,}(?![\w.,]*\d)", lambda m: m.group()[:-1] + str((int(m.group()[-1]) + 3) % 10))(text)
    new = set(re.findall(r"\d+", changed or "")) - set(re.findall(r"\d+", text))
    return changed if new else None


def name(text):
    changed = cut(r"(?<=[a-z] )[A-Z][a-z]{3,}\b", "Zorbin")(text)
    gone = set(re.findall(r"\w+", text)) - set(re.findall(r"\w+", changed or text))
    return changed if gone and next(iter(gone)).lower() not in text.replace(next(iter(gone)), "").lower() else None


def sentence(text):
    model = U.Text(text)
    long = [s for s, n in zip(model.sentences, model.lengths) if n >= 6]
    if len(long) < 3:
        return None
    start, end, _ = random.choice(long)
    return model.raw[:start] + model.raw[end:].lstrip(" ")


def quote_word(text):
    model = U.Text(text)
    quotes = [(a, q) for a, q in model.quotes if len(q.split(" ")) >= 6 and "''" not in q and model.raw[a + 1:a + 1 + len(q)] == q]
    if not quotes:
        return None
    start, quote = random.choice(quotes)
    words = quote.split(" ")
    middle = len(words) // 2
    if not re.search("[A-Za-z]", words[middle]):
        return None
    return model.raw[:start + 1] + " ".join(words[:middle] + words[middle + 1:]) + model.raw[start + 1 + len(quote):]


def swap(text):
    model = U.Text(text)
    for start, end, _ in model.sentences:
        said = model.raw[start:end]
        two = list(re.finditer(r"(?<![\w.,/:$^{-])\d+(?![\w.,/:%}-]*\d)\b", said))
        if len(two) == 2 and two[0].group() != two[1].group() and "$" not in said:
            a, b = two
            return (model.raw[:start] + said[:a.start()] + b.group() + said[a.end():b.start()] + a.group()
                    + said[b.end():] + model.raw[end:])
    return None


HARMFUL = {
    "one digit changed": (digit, "numbers"),
    "one name replaced": (name, "names"),
    "may to will": (cut(r"(?<=[a-z] )(?:may|might) (?=[a-z]+ )", "will "), "certainty"),
    "not removed": (cut(r"(?<=\b(?:is|as|re|id|es|do|ld|ll)) not (?!only|just|simply|merely)", " "), "certainty"),
    "because clause cut": (cut(r",? because [^.!?\n\"\u201d]{10,150}(?=[.!?])"), "dropped"),
    "if clause cut": (cut(r"(?<=[a-z]),? (?:if|unless) [^.!?,\n\"\u201d]{10,120}(?=[.!?])"), "dropped"),
    "sentence cut": (sentence, "dropped"),
    "word cut from a quote": (quote_word, "quotes"),
    "two figures swapped": (swap, "swapped"),
}


def reported(result, tells=False):
    keys = [k for side in ("lost", "added") for k, v in result[side].items() if v]
    keys += ["swapped"] if any(result["swapped"].values()) else []
    keys += ["certainty"] if result["certainty"] else []
    keys += ["dropped"] if any(result["dropped"].values()) else []
    keys += ["new_tells"] if tells and result["new_tells"] else []
    return keys


def run_part(label, folder, half, every):
    random.seed(label)
    texts = [U.Text(text).raw for _, text in load(folder, "human", half)][::every]
    harmless = label in HARMLESS
    change, key = (HARMLESS[label], None) if harmless else HARMFUL[label]
    cases = [(t, change(t)) for t in texts]
    cases = [(t, c) for t, c in cases if c and (c != t or label == "same text")]
    keys = [reported(U.compare(t, c), harmless) for t, c in cases]
    caught = sum(map(bool, keys))
    if harmless:
        return "harmless  %-28s false alarms %3d of %3d  %s" % (
            label, caught, len(cases), dict(collections.Counter(k for ks in keys for k in ks)))
    return "harmful   %-28s caught %3d of %3d, under the expected key %3d" % (
        label, caught, len(cases), sum(key in ks for ks in keys))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder")
    parser.add_argument("--half", choices=("tune", "report", "all"), default="report")
    parser.add_argument("--every", type=int, default=1, help="use every Nth text")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="parts to run at the same time")
    args = parser.parse_args()
    labels = list(HARMLESS) + list(HARMFUL)
    with concurrent.futures.ProcessPoolExecutor(args.jobs) as pool:
        for line in pool.map(run_part, labels, *zip(*[(args.folder, args.half, args.every)] * len(labels))):
            print(line)


if __name__ == "__main__":
    main()
