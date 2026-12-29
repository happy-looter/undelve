#!/usr/bin/env python3
"""undelve: find AI writing patterns in English prose, and check that an edit kept the facts.

    undelve.py check FILE [--full] [--json] [--enable ids] [--disable ids]
    undelve.py compare BEFORE AFTER [--json] [--added-only | --shorter]
    undelve.py list [--unchecked] [--json]

FILE may be - for standard input. .undelve.json in the working folder or in the home folder
may hold {"enable": [], "disable": []}. The working folder wins.
Exit code: 0 clean, 1 findings, 2 wrong use, unreadable file or internal error. A hint alone gives 0.

Python 3.9+, standard library only. It only reads files and prints, and uses no network.
"""
import argparse
import bisect
import collections
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = ".undelve.json"
HIDE = "\ue000"  # stands in for a character that no rule may look at

# ---------------------------------------------------------------- rules


def load_rules():
    with open(os.path.join(HERE, "rules.json"), encoding="utf-8") as handle:
        return json.load(handle)


def fail(message):
    """One line on standard error and exit code 2."""
    print("undelve: %s" % " ".join(str(message).split()), file=sys.stderr)
    sys.exit(2)


try:
    DATA = load_rules()
    RULES = {rule["id"]: rule for rule in DATA["rules"]}
    STARTERS = frozenset(DATA["common_starters"].split())
except (OSError, ValueError, KeyError, TypeError) as error:
    if __name__ != "__main__":
        raise
    fail("cannot read rules.json next to this script (%s: %s)" % (type(error).__name__, error))

SENTENCE_START = (
    r"(?:(?<=[.!?]\s)\s?|(?<=[.!?][)\"'*_" + HIDE + r"]\s)\s?"
    r"|^[ \t]*(?:(?:[-*+]|\d{1,2}[.)])[ \t]+)?(?:[*_]{1,2})?)(?=(?-i:[A-Z]))"
)
_compiled = {}


def expand(pattern):
    """<S> means start of a sentence. A space also matches one line break."""
    out, in_class, i = [], False, 0
    while i < len(pattern):
        char = pattern[i]
        if char == "\\":
            out.append(pattern[i:i + 2])
            i += 2
            continue
        if char == "[" and not in_class:
            in_class = True
        elif char == "]" and in_class and pattern[i - 1] != "[":
            in_class = False
        if char == " " and not in_class:
            follows = pattern[i + 1:i + 2]
            out.append(r"\s" if follows and follows in "?*+{" else r"\s{1,2}")
        else:
            out.append(char)
        i += 1
    return "".join(out).replace("<S>", SENTENCE_START)


def regex(rule_id):
    if rule_id not in _compiled:
        rule = RULES[rule_id]
        if rule_id == "ai-vocabulary":
            parts = [r"(?<!\w)(?:%s)(?!\w)" % expand(word["pattern"]) for word in DATA["words"]]
        else:
            parts = [expand(p) for p in rule["detector"]["patterns"]]
        _compiled[rule_id] = [re.compile(p, re.I | re.M) for p in parts]
    return _compiled[rule_id]


# ---------------------------------------------------------------- text model

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
LIST_ITEM = re.compile(r"^[ \t]*(?:[-*+\u2022]|\d{1,3}[.)])[ \t]+(?=\S)")
RULE_LINE = re.compile(r"^[ \t]{0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
LINK = re.compile(
    r"!?\[[^\[\]]{0,600}\]\((?:[^()\s]|\([^()\s]*\)){0,2000}(?:\s+\"[^\"\n]*\")?\s*\)"
    r"|!?\[[^\[\]\n]{1,600}\]\[[^\[\]\n]{0,200}\]"
    r"|^ {0,3}\[[^\[\]\n]{1,200}\]:[ \t]*\S.*$"
    r"|<?\bhttps?://[^\s<>\"\u201c\u201d]+>?"
    r"|\bwww\.[^\s<>\"\u201c\u201d]+"
    r"|(?<![\w@.-])[\w-]{1,80}(?:\.[\w-]{1,80}){1,6}/[^\s<>\"\u201c\u201d]*"
    r"|(?<![\w.+-])[\w.+-]{1,80}@[\w-]{1,80}(?:\.[\w-]{1,80})+", re.M)
URL = re.compile(r"(?:https?://|www\.)[^\s<>\"\u201c\u201d)\]]+"
                 r"|(?<![\w@.-])[\w-]{1,80}(?:\.[\w-]{1,80}){1,6}/[^\s<>\"\u201c\u201d)\]]*")
HTML_BLOCK = re.compile(r"<(code|pre|kbd|samp|script|style|blockquote|q)\b[^>\n]{0,300}>.*?</\1>", re.I | re.S)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
HTML_TAG = re.compile(r"</?(?:a|abbr|b|br|code|details|div|em|h[1-6]|hr|i|img|li|ol|p|pre|q|s|small|span|strong|"
                      r"sub|summary|sup|table|tbody|td|th|thead|tr|u|ul|video|source|picture)\b[^>\n]{0,500}>", re.I)
MATH = re.compile(r"\$\$[^$]{1,2000}\$\$|\$(?=[^$]{0,400}[\\^_{=])(?:[^$\n]|\n(?![ \t]*\n)){1,400}\$")
WORD = re.compile(r"[^\W_]+(?:['\u2019\-][^\W_]+)*")
SENTENCE_END = re.compile(r"[.!?\u2026]+[\"'\u201d\u2019)\]*_" + HIDE + r"]*\s+(?=[\"'\u201c\u2018(\[*_]*(?:[^\W\d_a-z]|\d|" + HIDE + "))")
ABBREVIATION = re.compile(r"(?:\b(?:mr|mrs|ms|dr|prof|st|vs|fig|no|inc|ltd|jr|sr|al|gen|sen|rep|gov|cf|approx|e\.g|i\.e)|(?<![^\W_])[A-Z])\.$", re.I)


class Text:
    """A text with code, quoted text, block quotes and links hidden, offsets unchanged."""

    def __init__(self, raw):
        self.raw = raw = raw.replace("\r\n", "\n").replace("\r", "\n")
        self.line_starts = [0] + [m.end() for m in re.finditer("\n", raw)]
        self.code, self.links, self.quotes, self.quote_marks = [], [], [], []
        chars = list(raw)
        self._hide_code(chars)
        self.no_code = "".join(chars)
        self._hide_links(chars)
        self.no_links = "".join(chars)
        self._hide_quotes(chars)
        masked = "".join(chars)
        self.masked = masked.replace("\u2019", "'").replace("\u2018", "'")
        self._read_blocks()
        self._read_sentences()
        self.words = len(WORD.findall(self.no_code))

    # -- hiding

    @staticmethod
    def _hide(chars, start, end):
        for i in range(start, end):
            if chars[i] != "\n":
                chars[i] = HIDE

    def _lines(self, text):
        start = 0
        for line in text.split("\n"):
            yield start, line
            start += len(line) + 1

    def _hide_code(self, chars):
        raw = self.raw
        lines = list(self._lines(raw))
        i = 0
        if lines and lines[0][1].strip() == "---":
            for j in range(1, min(len(lines), 200)):
                if lines[j][1].strip() in ("---", "..."):
                    if any(":" in line for _, line in lines[1:j]):
                        self._hide(chars, 0, lines[j][0] + len(lines[j][1]))
                        i = j + 1
                    break
        blank, in_list = True, False
        while i < len(lines):
            start, line = lines[i]
            fence = FENCE.match(line)
            if fence:
                mark = fence.group(1)
                j = i + 1
                while j < len(lines) and not re.match(r"^ {0,3}%s{%d,}[ \t]*$" % (re.escape(mark[0]), len(mark)), lines[j][1]):
                    j += 1
                end = lines[min(j, len(lines) - 1)]
                body_start = min(start + len(line) + 1, len(raw))
                body_end = end[0] if j < len(lines) else len(raw)
                self.code.append(raw[body_start:body_end].strip())
                self._hide(chars, start, end[0] + len(end[1]))
                i, blank = j + 1, True
                continue
            if not line.strip():
                blank = True
            else:
                indented = line.startswith(("    ", "\t"))
                if indented and blank and not in_list:
                    j = i
                    while j < len(lines) and (lines[j][1].startswith(("    ", "\t")) or not lines[j][1].strip()):
                        j += 1
                    self.code.append(raw[start:lines[j - 1][0] + len(lines[j - 1][1])].strip())
                    self._hide(chars, start, lines[j - 1][0] + len(lines[j - 1][1]))
                    i = j
                    continue
                if LIST_ITEM.match(line):
                    in_list = True
                elif not indented and blank and not line.startswith(" "):
                    in_list = False
                blank = False
            i += 1
        for pattern in (HTML_COMMENT, HTML_BLOCK, MATH):
            text = "".join(chars)
            for m in pattern.finditer(text):
                if pattern is MATH:
                    self.code.append(m.group())
                if pattern is HTML_BLOCK and m.group(1).lower() not in ("blockquote", "q"):
                    self.code.append(re.sub(r"<[^>]*>", "", m.group()).strip())
                self._hide(chars, m.start(), m.end())
        self._hide_inline_code(chars)

    def _hide_inline_code(self, chars):
        text = "".join(chars)
        breaks = [m.start() for m in re.finditer(r"\n[ \t]*\n", text)]
        runs = [(m.start(), m.end()) for m in re.finditer("`+", text)]
        by_length = collections.defaultdict(list)
        for start, end in runs:
            by_length[end - start].append(start)
        done = 0
        for start, end in runs:
            if start < done:
                continue
            same = by_length[end - start]
            k = bisect.bisect_right(same, start)
            if k == len(same):
                continue
            b = bisect.bisect_right(breaks, start)
            if b < len(breaks) and breaks[b] < same[k]:
                continue
            done = same[k] + end - start
            self.code.append(text[end:same[k]].strip())
            self._hide(chars, start, done)

    def _hide_links(self, chars):
        text = "".join(chars)
        for m in URL.finditer(text):
            self.links.append((m.start(), m.group().rstrip(".,;:!?'*_")))
        for m in LINK.finditer(text):
            end = m.end()
            if not m.group().endswith((")", "]", ">")):
                end -= len(m.group()) - len(m.group().rstrip(".,;:!?"))
            self._hide(chars, m.start(), end)
        text = "".join(chars)
        for m in HTML_TAG.finditer(text):
            self._hide(chars, m.start(), m.end())

    def _hide_quotes(self, chars):
        text = "".join(chars)
        # block quotes, with the lines that carry on without a mark
        inside, block = False, []
        for start, line in list(self._lines(text)) + [(len(text), "")]:
            if re.match(r"^ {0,3}>", line):
                inside = True
            elif inside and (not line.strip() or HEADING.match(line) or LIST_ITEM.match(line) or RULE_LINE.match(line)):
                inside = False
            if inside:
                block.append(re.sub(r"^ {0,3}(?:> ?)+", "", self.raw[start:start + len(line)]))
                self._hide(chars, start, start + len(line))
            elif block:
                self.quotes.append((start, " ".join(block).strip()))
                block = []
        text = "".join(chars)
        position = 0
        for part in re.split(r"(\n[ \t]*\n)", text):
            self._hide_quotes_in(chars, text, position, position + len(part))
            position += len(part)

    def _hide_quotes_in(self, chars, text, start, end):
        def closers(mark):
            return [i for i in range(start + 1, end) if text[i] == mark and not text[i - 1].isspace()
                    and not (i + 1 < end and text[i + 1].isalnum())]

        close = {}
        i = start
        while i < end:
            char = text[i]
            if char not in "\"\u201c\u201e'\u2018\u00ab":
                i += 1
                continue
            before = text[i - 1] if i > start else " "
            after = text[i + 1] if i + 1 < end else " "
            curly = char in "\u201c\u201e\u00ab"
            if not curly and (before.isalnum() or after.isspace()):
                i += 1
                continue
            if char in "'\u2018" and re.match(r"\d0s\b|(?:tis|twas|em|til|cause|n)\b", text[i + 1:i + 7], re.I):
                i += 1
                continue
            marks = {"\"": "\"", "\u201c": "\u201d", "\u201e": "\u201c\u201d", "'": "'", "\u2018": "\u2019", "\u00ab": "\u00bb"}[char]
            if marks not in close:
                close[marks] = sorted(sum((closers(m) for m in marks), []))
            k = bisect.bisect_right(close[marks], i)
            stop = close[marks][k] if k < len(close[marks]) else None
            if stop is None and curly and char != "\u00ab":
                stop = end - 1  # a speech that runs on into the next paragraph
            if stop is None or stop <= i + 1 or (char in "'\u2018" and stop - i > 600):
                i += 1
                continue
            self.quote_marks += [i, stop]
            self.quotes.append((i, self.raw[i + 1:stop + (text[stop] not in "\"\u201d\u201c'\u2019\u00bb")]))
            keep = stop - 1 if text[stop - 1] in ".!?" and re.match(r"\s+[^\W\d_a-z]|\s*$", text[stop + 1:stop + 4]) else None
            self._hide(chars, i, stop + 1)
            if keep is not None:
                chars[keep] = text[keep]
            i = stop + 1

    # -- structure

    def _read_blocks(self):
        """Blocks are (kind, start, end, level). Kinds: heading, item, table, rule, para."""
        self.blocks = blocks = []
        lines = list(self._lines(self.masked))
        current = None

        def close():
            nonlocal current
            if current:
                blocks.append(tuple(current))
            current = None

        for n, (start, line) in enumerate(lines):
            end = start + len(line)
            heading = HEADING.match(line)
            if not line.strip():
                close()
            elif heading:
                close()
                blocks.append(("heading", start + heading.start(2), start + heading.end(2), len(heading.group(1))))
            elif RULE_LINE.match(line) or re.match(r"^=+\s*$", line):
                title = lines[n - 1][1].strip() if n else ""
                if current and current[0] == "para" and line.strip()[0] in "-=" and current[1] == lines[n - 1][0] \
                        and len(title.split()) <= 12 and not title.endswith((".", "!", ":", ",")):
                    blocks.append(("heading", current[1], current[2], 1 if line.strip()[0] == "=" else 2))
                    current = None
                else:
                    close()
                    blocks.append(("rule", start, end, 0))
            elif line.lstrip().startswith("|"):
                if not current or current[0] != "table":
                    close()
                    current = ["table", start, end, 0]
                current[2] = end
            elif LIST_ITEM.match(line):
                close()
                current = ["item", start, end, 0]
            elif not current and re.match(r"^(\*\*|__)[^*_]{2,80}\1:?\s*$", line):
                inner = re.match(r"^(?:\*\*|__)(.*?)(?:\*\*|__):?\s*$", line)
                blocks.append(("heading", start + inner.start(1), start + inner.end(1), 0))
            else:
                if current and current[0] == "table":
                    close()
                if not current:
                    current = ["para", start, end, 0]
                current[2] = end
        close()

    def _read_sentences(self):
        """Sentences are (start, end, block number), from paragraphs and list items."""
        self.sentences = sentences = []
        for number, (kind, start, end, _) in enumerate(self.blocks):
            if kind not in ("para", "item"):
                continue
            part = self.masked[start:end]
            if kind == "item":
                skip = LIST_ITEM.match(part)
                start += skip.end() if skip else 0
                part = self.masked[start:end]
            last = 0
            for m in SENTENCE_END.finditer(part):
                stop = m.end()
                piece = part[last:m.start() + 1]
                if part[m.start()] == "." and ABBREVIATION.search(piece[-12:]):
                    continue
                if piece.strip():
                    sentences.append((start + last, start + m.end() - (len(m.group()) - len(m.group().rstrip())), number))
                last = stop
            if part[last:].strip():
                sentences.append((start + last, end, number))
        self.lengths = [len(WORD.findall(self.no_code[a:b])) for a, b, _ in sentences]

    def line(self, offset):
        return bisect.bisect_right(self.line_starts, offset)

    def headings(self):
        return [(a, self.masked[a:b], level) for kind, a, b, level in self.blocks if kind == "heading"]

    def variation(self):
        """Spread of sentence lengths divided by the mean. None below two sentences."""
        lengths = [n for n in self.lengths if n]
        if len(lengths) < 2:
            return None
        return statistics.pstdev(lengths) / statistics.mean(lengths)

    def ending(self):
        """Offset where the last paragraph starts, or the second half of a one-paragraph text."""
        paras = [b for b in self.blocks if b[0] in ("para", "item")]
        if not paras:
            return len(self.masked)
        if len(paras) > 1:
            return paras[-1][1]
        half = self.sentences[len(self.sentences) // 2:] if len(self.sentences) > 1 else self.sentences
        return half[0][0] if half else paras[0][1]


# ---------------------------------------------------------------- detectors in code
# Each gets (text, options) and returns a list of (offset, matched text), or
# {"hits": [...], "count": n, "allowed": n} when it judges the text as a whole.

SMALL_WORDS = frozenset("a an the of to in for and or on with at by from as is vs via but nor so yet if".split())
STOP_WORDS = SMALL_WORDS | frozenset(
    "i we you he she it they me us him her them my our your his its their this that these those be am are was were been "
    "being do does did have has had not no there here than then when while who whom which what where why how all any both "
    "each more most other some such only own same too very can will just also into over under about up out off now".split())
EMOJI = "[\u2600-\u27bf\u2b00-\u2bff\U0001f1e6-\U0001f1ff\U0001f300-\U0001faff]"
CYRILLIC_OR_GREEK = "\u0391\u0392\u0395\u0396\u0397\u0399\u039a\u039c\u039d\u039f\u03a1\u03a4\u03a5\u03a7\u03bf\u03bd\u0400-\u04ff"


def excerpt(text, start, end, limit=80):
    found = " ".join(text.raw[start:end].split())
    return found if len(found) <= limit else found[:limit - 3].rstrip() + "..."


def d_words(text, options):
    hits = [(m.start(), m.group()) for pattern in regex("ai-vocabulary") for m in pattern.finditer(text.masked)]
    return sorted(set(hits))


def d_hidden_characters(text, options):
    hits = []
    source = text.masked
    for m in re.finditer("[\u200b\u2060\ufeff\u00ad\u202a-\u202e\u2061-\u2064\u2066-\u2069\u2000-\u2008\u200a\u200c\u200d\u200e\u200f\U000e0000-\U000e007f]", source):
        char, at = m.group(), m.start()
        if char == "\ufeff" and at == 0:
            continue
        near = source[max(0, at - 1):at] + source[at + 1:at + 2]
        if char in "\u200c\u200d\u200e\u200f" and not re.search("[A-Za-z .,]", near):
            continue  # joined emoji, or a script that needs joiners
        hits.append((at, "U+%04X" % ord(char)))
    for m in re.finditer(r"[^\W\d_]{3,}", source):
        word = m.group()
        if re.search("[%s]" % CYRILLIC_OR_GREEK, word) and len(re.findall("[A-Za-z]", word)) >= 2:
            hits.append((m.start(), word))
    return sorted(hits)


# "LOS ANGELES (AP) -", "PARIS, March 3 (Reuters) -": place, then state, date or agency, then a dash and a new sentence
DATELINE = re.compile(
    r"(?:(?P<place>[A-Z][A-Z.'-]+(?: [A-Z][A-Z.'-]+){0,3})(?P<more>(?:, [A-Z][\w.]+(?: \d{1,2})?){0,2}(?: \([A-Z][\w/ .-]{1,30}\))?)"
    r"|[A-Z][a-z]+(?:[ -][A-Z][a-z]+){0,2}(?:, [A-Z][\w.]+(?: \d{1,2})?){0,2} \((?:[A-Z]{2,5}|Reuters|Bloomberg)\))\s?$")


def is_dateline(text, start, end):
    """Is this dash part of a news dateline at the start of a paragraph?"""
    n = bisect.bisect_right([b[1] for b in text.blocks], start) - 1
    if n < 0 or text.blocks[n][0] != "para" or start - text.blocks[n][1] > 80:
        return False
    if not re.match(r"\s?[\"\u201c" + HIDE + r"]?(?:[A-Z]|" + HIDE + ")", text.masked[end:end + 4]):
        return False
    m = DATELINE.match(text.masked[text.blocks[n][1]:start])
    # WARNING and NOTE are words, not places
    return bool(m) and not (m.group("place") and not m.group("more") and all(
        w.lower().strip(".") in STARTERS for w in m.group("place").split()))


def d_em_dash(text, options):
    hits = []
    for m in re.finditer(r"\u2014+|(?<=[\w)])---?(?=[^\W\d_])|(?<=[\w,.)" + HIDE + r"]) ---? (?=\S)", text.masked):
        line_start = text.line_starts[text.line(m.start()) - 1]
        line_end = text.masked.find("\n", m.start())
        line = text.masked[line_start:line_end if line_end >= 0 else None]
        if re.match(r"^\s*\|", line) and re.search(r"\|\s*\u2014\s*\|", line):
            continue  # an empty table cell
        if is_dateline(text, m.start(), m.end()):
            continue
        hits.append((m.start(), " ".join(text.raw[max(line_start, m.start() - 20):m.end() + 20].split())))
    return hits


def d_emoji_decoration(text, options):
    hits = [(m.start(1), m.group(1)) for m in re.finditer(
        r"^[ \t]*(?:[-*+]\s+|\d{1,2}[.)]\s+|#{1,6}\s+)?(?:\*\*)?(" + EMOJI + "\ufe0f?)", text.masked, re.M)]
    for start, title, _ in text.headings():
        hits += [(start + m.start(), m.group()) for m in re.finditer(EMOJI, title)]
    return sorted(set(hits))


def d_uniform_sentences(text, options):
    size = options["min_sentences"]
    lengths = [(n, s) for n, s in zip(text.lengths, text.sentences) if n and text.blocks[s[2]][0] == "para"]
    best = None
    if len(lengths) >= size:
        values = [n for n, _ in lengths]
        spread = statistics.pstdev(values) / statistics.mean(values)
        if spread <= options["max_cv"]:
            best = (lengths[0][1][0], len(lengths), spread)
    if not best:
        return []
    return {"hits": [(best[0], "%d sentences of similar length, variation %.2f" % (best[1], best[2]))],
            "count": best[1], "allowed": size - 1}


def d_one_line_closer(text, options):
    hits = []
    by_block = collections.defaultdict(list)
    for sentence in text.sentences:
        by_block[sentence[2]].append(sentence)
    start = re.compile(r"(?:and |but |because |maybe )?(?:(?:that|this)(?:'s| is| was| changes| matters| works| says| makes)|it (?:matters|shows|works|adds up))\b", re.I)
    for number, sentences in by_block.items():
        if len(sentences) < 2 or text.blocks[number][0] != "para":
            continue
        a, b, _ = sentences[-1]
        last = text.masked[a:b]
        if len(WORD.findall(last)) <= options["max_words"] and start.match(last) and not last.rstrip().endswith("?"):
            hits.append((a, excerpt(text, a, b)))
    return hits


def d_title_case(text, options):
    hits = []
    for start, title, _ in text.headings():
        words = re.findall(r"[^\W\d_][\w']*", title)
        main = [w for w in words[1:] if w.lower() not in SMALL_WORDS]
        common = [w for w in main if w.lower() in STARTERS or w.lower() in STOP_WORDS]
        if len(main) >= 3 and len(common) >= 2 and all(w[0].isupper() for w in main):
            hits.append((start, excerpt(text, start, start + len(title))))
    return hits


TITLE_LABEL = re.compile(
    r"^(?:(?:\w+ )?(?:\d[\d./-]*\w?|[ivxlc]+|[a-z]|one|two|three|four|five|six|seven|eight|nine|ten)"
    r"|.*\b(?:19|20)\d\d|.*\b(?:part|chapter|section|step|lesson|day|week|episode|volume|book) \w+"
    r"|(?:feat|fix|docs?|chore|refactor|tests?|perf|ci|build|style|revert)?(?:\([^)]*\))?!?|(?:\w+ )?(?:error|warning|note|notes|tip|tips|problem|solution|example|examples|question|answer|fix|bug|feature|option|case|issue|todo|"
    r"faq|update|summary|status|context|decision|review|recipe|task|the latest|source|more|edit|tl;?dr|location|exercise|figure|table|step|version|re|times?|interview))$", re.I)


def d_title_tagline(text, options):
    """A colon in a title with a line of at least three words after it."""
    titles = [(a, b, level) for kind, a, b, level in text.blocks if kind == "heading"]
    first = text.blocks[0] if text.blocks else None
    if first and first[0] == "para" and len(text.blocks) > 1 and "\n" not in text.masked[first[1]:first[2]] \
            and first[2] - first[1] <= 100 and re.match(r"[^\W\d_][^:|]*\s[^:|]*: [^:|]+$", text.masked[first[1]:first[2]]) \
            and not re.search(r"[.!?]\s|[.!?:,;]\s*$", text.masked[first[1]:first[2]]):
        titles.insert(0, (first[1], first[2], 1))  # a title without a mark
    hits, main = [], False
    for n, (start, end, level) in enumerate(titles):
        title = text.masked[start:end]
        if HIDE in title or re.search(r"[*_][^*_]*:[^*_]*[*_]", title.strip("*_ ")):
            continue  # code, or the name of a work
        m = re.match(r"([^:]{2,70}):\s+(.+)$", title.strip("*_ "))
        if m and not TITLE_LABEL.match(m.group(1).strip()) and len(re.findall(r"[^\W\d_][\w'-]*", m.group(2))) >= options["min_words"]:
            hits.append((start, excerpt(text, start, end)))
            main = main or n == 0
    allowed = 0 if main else max(1, text.words // 1500)
    return {"hits": hits, "count": len(hits), "allowed": allowed}


GROUP_WORD = r"[^\W\d_][\w'-]*"


def group_pattern(first, second, third, comma):
    item = lambda n: r"%s(?: %s){0,%d}" % (GROUP_WORD, GROUP_WORD, n - 1)  # noqa: E731
    lead = "" if comma else r"(?:\w+ly |the |a |an |our |its |their |his |her )?"
    return re.compile(expand(r"(?<![\w'-])(%s%s), (%s),%s (?:and|or) (%s)" % (
        lead, item(first), item(second), "" if comma else "?", item(third))).replace(",?", "" if not comma else ","), re.I)


# "gloves, a lamp, and soup" may have longer items than "gloves, soup and bread"
GROUPS_OF_THREE = (group_pattern(4, 5, 3, True), group_pattern(1, 2, 2, False))
CLAUSE_OPENERS = frozenset(
    "i we you he she it they there this that these those then so not yet but also even now who which whom where when while".split())
SENTENCE_OPENERS = frozenset(
    "in on at by for from with after before during since as when if while although though because however moreover furthermore "
    "additionally instead then today yesterday thus also but and so yet or yes no well oh now finally first second lastly here "
    "there despite until once unless of through throughout according like unlike".split())
NOT_AN_ITEM = frozenset("including especially particularly such left based known called namely notably mostly mainly partly outside inside without above below near beyond across between".split())
CATCH_ALL = frozenset("other others some many so such any all more most".split())
PLAIN_VERBS = frozenset("is was are were has had have will would can could may might must did does do said says went came".split())


def groups_of_three(text):
    """(start, end) of each "a, b and c". Lists of four or more, of names, and clauses do not count."""
    found = []
    for pattern in GROUPS_OF_THREE:
        for m in pattern.finditer(text.masked):
            items = [part.split() for part in m.groups()]
            first = [words[0].lower() for words in items]
            if re.search(r",\s*(?:\w+ly\s+)?$", text.masked[max(0, m.start() - 12):m.start()]):
                continue  # the end of a longer list
            if first[0] in SENTENCE_OPENERS or first[1] in CLAUSE_OPENERS | SENTENCE_OPENERS | NOT_AN_ITEM \
                    or first[2] in CLAUSE_OPENERS | CATCH_ALL:
                continue
            verbs = items[1] + items[2][:2] + (items[0] if pattern is GROUPS_OF_THREE[1] else [])
            if any(w.lower() in PLAIN_VERBS for w in verbs):
                continue
            if first[1] in ("a", "an") and (first[0] in ("my", "the", "our", "his", "her", "their") or items[0][-1][0].isupper()):
                continue  # my aunt, a nurse, and my uncle
            if first[1].endswith("ing") and not any(w.lower().endswith("ing") for w in items[0]):
                continue
            capital = [any(w[0].isupper() for w in words) for words in items]
            if all(capital) or (pattern is GROUPS_OF_THREE[1] and (capital[1] or capital[2])):
                continue
            if not any(m.start() < end and m.end() > start for start, end in found):
                found.append((m.start(), m.end()))
    return sorted(found)


def d_triads(text, options):
    """More than one group of three in a paragraph, or too many in the whole text."""
    by_block = collections.defaultdict(list)
    starts = [b[1] for b in text.blocks]
    for start, end in groups_of_three(text):
        by_block[bisect.bisect_right(starts, start) - 1].append((start, excerpt(text, start, end)))
    count = sum(map(len, by_block.values()))
    whole = max(1, text.words // 160)
    crowded = [hit for hits in by_block.values() if len(hits) > 1 or count > whole for hit in hits]
    # Within the allowance for the whole text, two in one paragraph also occur in many human texts:
    # a hint in light strength, a limit in full strength.
    return {"hits": sorted(crowded), "count": count, "allowed": min(whole, len(by_block)), "soft": count <= whole}


PASSIVE = re.compile(expand(
    r"\b(?:is|are|was|were|been|being|be) (?:\w+ly |also |then |later |first |not |never )?(\w{2,}ed|given|taken|made|held|sent|built|shown|chosen|"
    r"driven|won|paid|sold|bought|brought|caught|written|found|put|set|cut|led|shot|thrown|drawn|run|seen|kept)\b"), re.I)
STATES = frozenset(
    "based located used called named married supposed interested related associated situated involved considered required allowed "
    "needed tired excited concerned designed limited advanced dedicated bored worried scared surrounded filled covered engaged "
    "united mixed need speed indeed".split())
HANDED_OVER = frozenset("given awarded granted presented conferred handed bestowed".split())


def d_repeated_passive(text, options):
    same = collections.defaultdict(list)
    for m in PASSIVE.finditer(text.masked):
        verb = m.group(1).lower()
        if verb not in STATES:
            same["given" if verb in HANDED_OVER else verb].append((m.start(), excerpt(text, m.start(), m.end())))
    allowed = max(2, 2 * text.words // 300)
    over = {verb: hits for verb, hits in same.items() if len(hits) > allowed}
    if not over:
        return []
    return {"hits": sorted(h for hits in over.values() for h in hits), "count": max(map(len, over.values())), "allowed": allowed}


def d_straight_quotes(text, options):
    """One hit per line that holds a curly mark. The words inside a quote stay out of it."""
    marks, hits = set(text.quote_marks), {}
    for m in re.finditer("[\u2018\u2019\u201c\u201d]", text.no_links):
        if m.start() in marks or text.masked[m.start()] != HIDE:
            hits.setdefault(text.line(m.start()), []).append((m.start(), m.group()))
    return [(found[0][0], " ".join(char for _, char in found[:12])) for _, found in sorted(hits.items())]


SPEECH = (r"(?:said|says|say|asked|asks|told|tells|wrote|writes|replied|answered|added|shouted|whispered|explained|noted|warned|cried|called out|"
          r"argued|insisted|recalled|joked|muttered|continued|announced|declared|exclaimed|admitted|agreed|thought|laughed|sighed|snapped)")


def d_comma_in_quotes(text, options):
    hits = []
    for start, stop in zip(text.quote_marks[::2], text.quote_marks[1::2]):
        if text.raw[stop - 1] != "," or stop <= start + 1:
            continue
        before, after = text.raw[max(0, start - 40):start], text.raw[stop + 1:stop + 50]
        if re.match(r"\s*(?:[\w'\u2019.]+\s+){0,3}%s\b" % SPEECH, after, re.I) or re.search(r"\b%s\b[^.!?]{0,15}$" % SPEECH, before, re.I):
            continue
        hits.append((start, excerpt(text, start, stop + 1)))
    return hits


def d_bullets_overuse(text, options):
    items = [b for b in text.blocks if b[0] == "item"]
    count = lambda b: len(WORD.findall(text.no_code[b[1]:b[2]]))  # noqa: E731
    inside = sum(count(b) for b in items)
    total = inside + sum(count(b) for b in text.blocks if b[0] == "para")
    if not options["min_items"] <= len(items) <= options["max_items"] or inside < options["min_share"] * total:
        return []
    # only list items that are full sentences could have been prose
    full = sum(1 for b in items if count(b) >= 4 and text.masked[b[1]:b[2]].rstrip().endswith((".", "!", "?")))
    if full < 0.8 * len(items):
        return []
    return {"hits": [(items[0][1], "%d list items hold %d%% of the text" % (len(items), 100 * inside // total))],
            "count": len(items), "allowed": options["min_items"] - 1}


def d_fragment_runs(text, options):
    hits, run = [], []

    def close():
        if len(run) >= options["min_run"]:
            hits.append((run[0][0], excerpt(text, run[0][0], run[-1][1])))
        run.clear()

    for sentence, length in zip(text.sentences, text.lengths):
        a, b, block = sentence
        words = text.masked[a:b]
        short = 0 < length <= options["max_words"] and HIDE not in words and words.rstrip().endswith((".", "!")) \
            and not re.match(r"\W*(?:i|we|you|he|she|it|they|there|this|that)\b", words, re.I) \
            and text.blocks[block][0] == "para"
        if run and run[-1][2] != block:
            close()
        if short:
            run.append(sentence)
        else:
            close()
    close()
    return hits


def d_uniform_paragraphs(text, options):
    paras = [(a, len(WORD.findall(text.no_code[a:b]))) for kind, a, b, _ in text.blocks if kind == "para"]
    if len(paras) < options["min_paragraphs"]:
        return []
    sizes = [n for _, n in paras if n]
    if len(sizes) < options["min_paragraphs"]:
        return []
    spread = statistics.pstdev(sizes) / statistics.mean(sizes)
    if spread > options["max_cv"]:
        return []
    return {"hits": [(paras[0][0], "%d paragraphs of about %d words" % (len(sizes), statistics.mean(sizes)))],
            "count": len(sizes), "allowed": options["min_paragraphs"] - 1}


def d_one_line_paragraphs(text, options):
    counts = collections.Counter(s[2] for s in text.sentences)
    best, run = [], []
    for number, (kind, a, b, _) in enumerate(text.blocks):
        length = len(WORD.findall(text.no_code[a:b]))
        if kind == "para" and counts[number] == 1 and length <= options["max_words"] and HIDE not in text.masked[a:b]:
            run.append((a, b))
            best = max(best, run, key=len)
        else:
            run = []
    if len(best) < options["min_run"]:
        return []
    return {"hits": [(best[0][0], "%d one-sentence paragraphs in a row" % len(best))],
            "count": len(best), "allowed": options["min_run"] - 1}


def d_horizontal_rules(text, options):
    return [(a, excerpt(text, a, b)) for kind, a, b, _ in text.blocks if kind == "rule" and HIDE not in text.masked[a:b]]


def sections(text):
    """Each heading with the blocks up to the next heading."""
    found = []
    for block in text.blocks:
        if block[0] == "heading":
            found.append((block, []))
        elif found:
            found[-1][1].append(block)
    return found


def d_tiny_sections(text, options):
    hits = []
    for heading, body in sections(text):
        if body and all(b[0] == "para" for b in body):
            words = text.no_code[body[0][1]:body[-1][2]]
            if HIDE not in words and len(WORD.findall(words)) <= options["max_words"]:
                hits.append((heading[1], excerpt(text, heading[1], heading[2])))
    return hits


def content_words(text):
    return {stem(w) for w in WORD.findall(text.lower()) if w not in STOP_WORDS}


def d_heading_echo(text, options):
    hits = []
    for heading, body in sections(text):
        if not body or body[0][0] != "para":
            continue
        title = content_words(text.masked[heading[1]:heading[2]])
        first = next((s for s in text.sentences if s[0] >= body[0][1]), None)
        if not first or len(title) < 2:
            continue
        said = content_words(text.masked[first[0]:first[1]])
        announces = re.match(r"\W*(?:this|these|here|below|in this|the following)\b", text.masked[first[0]:first[1]], re.I)
        if len(title & said) >= options["min_overlap"] * len(title) and len(said - title) <= (3 if announces else 1):
            hits.append((first[0], excerpt(text, first[0], first[1])))
    return hits


def d_heading_levels(text, options):
    hits, last = [], None
    for start, title, level in text.headings():
        if level and last and level > last + 1:
            hits.append((start, "%s (level %d after level %d)" % (excerpt(text, start, start + len(title), 50), level, last)))
        last = level or last
    return hits


def d_curly_quotes(text, options):
    curly = re.search("[\u2018\u2019\u201c\u201d]", text.no_links)
    straight = re.search(r"(?<=\w)'(?=[a-z])|(?<!\d)\"", text.no_links)
    if not (curly and straight):
        return []
    later = max(curly, straight, key=lambda m: m.start())
    return [(later.start(), "both \u201c\u201d\u2019 and \"' in one text")]


def d_long_paragraphs(text, options):
    counts = collections.Counter(s[2] for s in text.sentences)
    return [(text.blocks[n][1], "%d sentences" % c) for n, c in sorted(counts.items())
            if c > options["max_sentences"] and text.blocks[n][0] == "para"]


def d_long_sentences(text, options):
    return [(s[0], "%d words: %s" % (n, excerpt(text, s[0], s[1], 60)))
            for s, n in zip(text.sentences, text.lengths) if n > options["max_words"]]


def d_repeated_openers(text, options):
    hits, run = [], []
    for sentence in text.sentences + [(0, 0, -1)]:
        first = WORD.match(text.masked[sentence[0]:sentence[1]])
        opener = first.group().lower() if first else None
        if run and (opener != run[-1][1] or sentence[2] != run[-1][0][2]):
            if len(run) >= options["min_run"]:
                hits.append((run[0][0][0], "%d sentences open with \"%s\"" % (len(run), run[0][1])))
            run = []
        if opener:
            run.append((sentence, opener))
    return hits


def d_bold_decoration(text, options):
    hits = []
    for kind, a, b, _ in text.blocks:
        bold = list(re.finditer(r"\*\*[^*\n]+\*\*|__[^_\n]+__", text.masked[a:b])) if kind in ("para", "item") else []
        if len(bold) > options["max_bold"]:
            hits.append((a + bold[0].start(), "%d bold parts in one paragraph" % len(bold)))
    return hits


def d_small_tables(text, options):
    hits = []
    for kind, a, b, _ in text.blocks:
        rows = [r for r in text.masked[a:b].split("\n") if r.strip()] if kind == "table" else []
        body = [r for r in rows if not re.match(r"^[\s|:\-]+$", r)]
        if rows and len(body) <= options["max_rows"]:
            hits.append((a, excerpt(text, a, b)))
    return hits


def d_repeated_phrases(text, options):
    size = options["min_words"]
    words = [(m.start(), m.group().lower()) for m in WORD.finditer(text.masked)]
    seen, hits, last = {}, [], -size
    for i in range(len(words) - size + 1):
        phrase = tuple(w for _, w in words[i:i + size])
        if phrase in seen and i >= last + size and sum(w not in STOP_WORDS for w in phrase) >= 2:
            hits.append((words[i][0], " ".join(phrase)))
            last = i
        seen.setdefault(phrase, i)
    return hits


BUILTIN = {name[2:]: function for name, function in list(globals().items()) if name.startswith("d_")}


def find(rule_id, text):
    """All hits of one rule: (hits, count, allowed, soft). soft: a limit in full strength, a hint in light."""
    rule = RULES[rule_id]
    detector = rule["detector"]
    allowed = detector.get("allow", 0)
    if detector.get("per_words"):
        allowed = max(allowed, allowed * text.words // detector["per_words"])
    if detector["kind"] == "builtin":
        hits = BUILTIN[detector["name"]](text, detector.get("params", {}))
        if isinstance(hits, dict):
            return hits["hits"], hits["count"], hits["allowed"], hits.get("soft", False)
        return hits, len(hits), allowed, False
    scope = detector.get("scope")
    hits = {}
    if scope == "heading":
        pieces = [(start, title) for start, title, _ in text.headings()]
    elif scope == "links":
        pieces = text.links
    else:
        pieces = [(0, text.masked)]
    begin = text.ending() if detector.get("where") == "last_paragraph" else 0
    if text.words > detector.get("max_text_words", text.words):
        return [], 0, allowed, False
    for offset, piece in pieces:
        for pattern in regex(rule_id):
            for m in pattern.finditer(piece, begin):
                found = m.group()
                start = offset + m.start() + len(found) - len(found.lstrip())
                if found.strip():
                    hits.setdefault(start, excerpt(text, start, offset + m.end()))
    # drop a hit that starts inside an earlier one
    kept, end = [], -1
    for start in sorted(hits):
        if start >= end:
            kept.append((start, hits[start]))
            end = start + len(hits[start])
    return kept, len(kept), allowed, False


def verdict_of(rule_id, enable=()):
    rule = RULES[rule_id]
    if rule_id in enable:
        return "optional" if rule["verdict"] in ("optional", "drop") else rule["verdict"]
    if rule.get("hint"):
        return "hint"
    return rule["verdict"] if rule["verdict"] in ("ban", "limit") else None


def scan(text, enable=(), disable=(), full=False):
    """Every active rule with its hits, also when the count is within the allowance."""
    out = {}
    if not text.masked.strip():
        return out
    for rule_id, rule in RULES.items():
        verdict = verdict_of(rule_id, enable)
        if rule_id == "curly-quotes" and "straight-quotes" in enable:
            continue
        if rule.get("detector") and verdict and rule_id not in disable:
            hits, count, allowed, soft = find(rule_id, text)
            out[rule_id] = ("hint" if soft and not full else verdict, hits, count, allowed)
    return out


def report(text, found):
    order = {"ban": 0, "limit": 1, "optional": 2, "hint": 3}
    findings = []
    for rule_id, (verdict, hits, count, allowed) in found.items():
        if count <= allowed:
            continue
        for offset, match in hits:
            findings.append({"id": rule_id, "verdict": verdict, "line": text.line(offset), "match": match,
                             "count": count, "allowed": allowed, "message": RULES[rule_id]["rule"]})
    findings.sort(key=lambda f: (order[f["verdict"]], f["line"], f["id"]))
    return findings


def check(raw, enable=(), disable=(), full=False):
    text = Text(raw)
    spread = text.variation()
    return {"findings": report(text, scan(text, enable, disable, full)),
            "stats": {"words": text.words, "sentences": len(text.sentences),
                      "sentence_length_cv": None if spread is None else round(spread, 2)}}


# ---------------------------------------------------------------- compare

MONTHS = {name: n + 1 for n, name in enumerate(
    "january february march april may june july august september october november december".split())}
MONTHS.update({name[:3]: n for name, n in list(MONTHS.items())})
MONTHS["sept"] = 9
MONTH = "|".join(sorted((m.capitalize() for m in MONTHS), key=len, reverse=True))
UNITS = dict([(w, n) for n, w in enumerate(
    "two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen "
    "nineteen".split(), 2)] + [("one", 1), ("zero", 0)])
TENS = {w: 10 * n for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
SCALE = {"hundred": 100, "thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9, "trillion": 10 ** 12,
         "k": 1000, "m": 10 ** 6, "bn": 10 ** 9, "dozen": 12}
SPELLED = "|".join(list(UNITS) + list(TENS) + ["hundred", "thousand", "million", "billion", "trillion", "dozen"])
MEASURES = {}
for group in ("percent per_cent %", "point points", "second seconds sec secs", "minute minutes min mins", "hour hours hr hrs",
              "day days", "week weeks", "month months", "year years yr yrs", "decade decades", "century centuries",
              "km kilometre kilometres kilometer kilometers", "metre metres meter meters", "cm centimetre centimetres centimeter centimeters",
              "mm millimetre millimetres millimeter millimeters", "mile miles mi", "foot feet ft", "inch inches",
              "kg kilo kilos kilogram kilograms", "gram grams", "lb lbs pound_weight", "tonne tonnes ton tons",
              "litre litres liter liters", "kb", "mb megabyte megabytes", "gb gigabyte gigabytes", "tb terabyte terabytes",
              "ms millisecond milliseconds", "degree degrees"):
    for unit in group.split():
        MEASURES[unit] = group.split()[0]
CURRENCY = {"$": "$", "us$": "$", "dollar": "$", "dollars": "$", "usd": "$", "\u20ac": "\u20ac", "euro": "\u20ac", "euros": "\u20ac",
            "eur": "\u20ac", "\u00a3": "\u00a3", "gbp": "\u00a3", "pounds": "\u00a3", "\u00a5": "\u00a5", "yen": "\u00a5"}
NUMBER = re.compile(
    r"(?P<iso>\b(?:19|20)\d\d-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])\b)"
    r"|(?P<version>(?<![\w.])v?\d+(?:\.\d+){2,}\b)"
    r"|(?:(?P<sign>US\$|[$\u20ac\u00a3\u00a5])\s?|(?<![\w.,]))(?P<digits>\d{1,3}(?:,\d{3})+(?!\d)|\d+)(?P<dec>\.\d+)?"
    r"(?:[ \u00a0\n-]?(?P<scale>hundred|thousand|million|billion|trillion|bn|k|m)\b)?(?:st|nd|rd|th)?"
    r"(?:[ \u00a0\n-]?(?P<unit>%%|per ?cent\b|percentage points?\b|[A-Za-z]+\b))?"
    r"|\b(?P<words>(?:(?:a|an)\s(?=(?:hundred|thousand|million|billion|dozen)\b))?(?:%s)(?:(?:[ \n-]| and )(?:%s))*)\b"
    r"(?:[ \n-](?P<wunit>per ?cent\b|percentage points?\b|[A-Za-z]+\b))?" % (SPELLED, SPELLED), re.I)


def spelled(words):
    total, part = 0, 0
    for word in re.split(r"[\s-]+", words.lower()):
        if word in UNITS:
            part += UNITS[word]
        elif word in TENS:
            part += TENS[word]
        elif word in ("a", "an"):
            part = 1
        elif word in ("hundred", "dozen"):
            part = (part or 1) * SCALE[word]
        elif word in SCALE:
            total += (part or 1) * SCALE[word]
            part = 0
    return total + part


def plain(value):
    return ("%.6f" % value).rstrip("0").rstrip(".")


Number = collections.namedtuple("Number", "start end key measure shown")


def numbers_in(text):
    """Numbers, percentages, amounts and dates. key is comparable across notations."""
    found = []

    def add(start, end, key, measure=None):
        found.append(Number(start, end, key, measure, text[start:end].strip(" -.,")))

    def unit_of(unit, after_sign):
        unit = re.sub(r"\s+", "", (unit or "").lower())
        # (sign, measure, does the number include the word after it)
        if unit in ("%", "percent"):
            return "%", None, True
        if unit.startswith("percentagepoint"):
            return "pp", None, True
        if after_sign:
            return CURRENCY[after_sign.lower()], None, unit in CURRENCY
        if unit in CURRENCY:
            return CURRENCY[unit], None, True
        return "", MEASURES.get(unit), unit in MEASURES

    position = 0
    while True:
        m = NUMBER.search(text, position)
        if not m:
            break
        position = m.end()
        if m.group("iso"):
            year, month, day = m.group().split("-")
            add(m.start(), m.start() + 4, year)
            found.append(Number(m.start() + 5, m.start() + 7, "month %d" % int(month), None, m.group()))
            found.append(Number(m.start() + 8, m.end(), str(int(day)), None, m.group()))
        elif m.group("version"):
            add(m.start(), m.end(), m.group().lower().lstrip("v"))
        elif m.group("digits"):
            value = float(m.group("digits").replace(",", "") + (m.group("dec") or ""))
            value *= SCALE.get((m.group("scale") or "").lower(), 1)
            sign, measure, whole = unit_of(m.group("unit"), m.group("sign"))
            end = m.end() if whole else (m.end("scale") if m.group("scale") else m.end("dec") if m.group("dec") else m.end("digits"))
            add(m.start(), end, sign + plain(value), measure)
            position = end
        else:
            words = m.group("words")
            sign, measure, whole = unit_of(m.group("wunit"), None)
            end = m.end() if whole else m.end("words")
            position = max(end, m.start() + 1)
            if words.lower() == "one":
                continue  # more often a pronoun than a number
            add(m.start(), end, sign + plain(spelled(words)), measure)
    before = re.compile(r"(?:\d(?:st|nd|rd|th)?|\b(?:in|on|by|of|to|until|since|early|late|mid|after|before|from|last|next|this|every|through|during|between|and|for|each)) $", re.I)
    for m in re.finditer(r"\b(%s)\b" % MONTH, text):
        name = m.group().lower()
        near = before.search(text[max(0, m.start() - 9):m.start()].replace("\n", " "))
        digits = re.match(r"\.?\s\d", text[m.end():m.end() + 3])
        if digits or (near and (len(name) > 3 or name == "may")) or (len(name) > 4 and name not in ("march", "august")):
            add(m.start(), m.end(), "month %d" % MONTHS[name])
    found.sort()
    return found


NAME = re.compile(r"(?:[A-Z]\.){2,}|[^\W\d_][\w]*(?:[-'\u2019&][^\W_]\w*)*")
SMALL_IN_NAMES = frozenset("of the and for de la von van".split())
TITLES = frozenset("mayor president minister senator professor doctor judge captain king queen prince princess sir lord lady "
                   "chef coach engineer director chairman governor bishop pope general colonel sergeant detective".split())
NOT_NAMES = frozenset("i i'm i've i'd i'll ok okay ps mr mrs ms dr am pm certainly absolutely".split())
OPENS = re.compile(r"(?:^|[.!?:;\u2014\u2026]|[\"'\u201c\u2018(\[*_#>|-]|\n|" + HIDE + r")\s*(?:[-*+]\s+|\d+[.)]\s+)?[\"'\u201c\u2018(\[*_]*$")
# "Drain it", "Book the ferry": a verb, not a name
COMMAND = re.compile(r"\s+(?:it|them|this|these|those|the|a|an|your|my|our|their|his|her|all|each|every|some|any|both)\b")
Name = collections.namedtuple("Name", "start end key shown sequence")


# What can follow a name at the start of a sentence: a verb, "and" with another name, or an apposition.
AFTER_NAME = re.compile(
    r"['\u2019]s?\s|,\s(?:the|a|an|who|whose|which|then|now|\d)|\s+(?:(?-i:and [A-Z])|and (?:his|her|their|its)\b|(?:is|was|were|are|has|had|have|will|would|can|could|may|might|must|"
    r"did|does|do|also|then|later|first|never|still|now|won|lost|said|says|sold|bought|went|came|made|took|gave|told|ran|led|left|got|built|"
    r"wrote|held|kept|met|paid|put|set|cut|let|began|became|broke|brought|chose|drew|drove|fell|felt|flew|found|fought|grew|hid|hit|knew|"
    r"rose|sang|sat|saw|sent|shot|shut|spoke|spent|stood|swam|taught|thought|threw|understood|wore|[a-z]{2,}ed|[a-z]{2,}[a-rt-z]s)\b)", re.I)
PARTICLES = ("over", "out", "up", "down", "off", "back", "in", "on", "through", "away")


def plain_word(key):
    """A normal English word, also one that the word list lacks: a known word plus an ending or particle."""
    if key in STARTERS or key in STOP_WORDS or key.endswith("ly") or stem(key) in STARTER_STEMS:
        return True
    if len(key) > 6 and re.search(r"(?:tion|sion|ment|ness|ship|ism|hood|less|ful|ility|ology)s?$", key):
        return True
    for ending in ("age", "al", "ance", "able", "ive", "ation", "ity", "ous", "ure"):
        base = key[:-len(ending)]
        if key.endswith(ending) and len(base) >= 4 and (base in STARTERS or base + "e" in STARTERS):
            return True
    for part in PARTICLES:
        rest = key[len(part):] if key.startswith(part) else key[:-len(part)] if key.endswith(part) else ""
        if len(rest) >= 4 and rest in STARTERS:
            return True
    return False


def name_key(found):
    """(word without 's and the like, the form to compare)"""
    word = re.sub(r"['\u2019](?:s|re|ve|ll|d|m)?$", "", found)
    return word, word.replace(".", "").replace("\u2019", "'").lower()


def capitals(text):
    """(match, word, key, opens) for each word with a capital. opens: the place alone explains the capital."""
    raw = text.no_links
    title_case = {start for start, _ in d_title_case(text, {})}
    cased = [(a, b) for kind, a, b, _ in text.blocks if kind == "heading" and a in title_case]
    months = {n.start for n in numbers_in(raw) if n.key.startswith("month")}
    found = []
    for m in NAME.finditer(raw):
        word, key = name_key(m.group())
        if not any(c.isupper() for c in word) or re.search(r"n['\u2019]t$", word) or key in NOT_NAMES or m.start() in months:
            continue
        opens = bool(OPENS.search(raw[max(0, m.start() - 12):m.start()]) or m.start() == 0
                     or any(a <= m.start() < b for a, b in cased))
        found.append((m, word, key, opens))
    return found


def capitals_inside(text):
    """Words that also have a capital where nothing but a name explains it."""
    return {key for _, _, key, opens in capitals(text) if not opens}


def names_in(text, lower_elsewhere=frozenset(), inside=None):
    """Names. A capital at the start of a sentence or heading is not enough: it needs other support."""
    raw = text.no_links
    inside = capitals_inside(text) if inside is None else inside
    headings = [(a, b) for kind, a, b, _ in text.blocks if kind == "heading"]
    lower_stems = {stem(w) for w in lower_elsewhere}
    found, sequence, last_end = [], [], None
    for m, word, key, opens in capitals(text):
        common = key in STARTERS or key in STOP_WORDS or key in lower_elsewhere or key.endswith("ly")
        if common and (opens or word.isupper()) and key != "us" and not place_of(key):
            continue
        if opens and key not in inside and not place_of(key):
            if key in TITLES or plain_word(key) or stem(key) in lower_stems or COMMAND.match(raw, m.end()):
                continue
            supported = any(c.isupper() for c in word[1:]) or re.match(r"(?: |\n)[A-Z][\w-]", raw[m.end():m.end() + 3]) or (
                AFTER_NAME.match(raw, m.start() + len(word)) and not any(a <= m.start() < b for a, b in headings))
            if not supported:
                continue
        if last_end is not None and len(sequence) < 8 and re.fullmatch(r"\s+(?:(?:of|the|and|for|de|la|von|van)\s+){0,2}", raw[last_end:m.start()]):
            sequence.append(key)
        else:
            sequence = [key]
        found.append(Name(m.start(), m.end(), key, word, sequence))
        last_end = m.end()
    return found


# Places whose people or adjective have another form. Longer regular forms (Bavaria, Bavarian) need no entry.
PLACE_FORMS = """
america american us usa|argentina argentine argentinian|austria austrian|australia australian aussie|bangladesh bangladeshi
belgium belgian|brazil brazilian|britain british briton uk|bulgaria bulgarian|burma burmese|canada canadian|chile chilean|china chinese
colombia colombian|croatia croatian croat|cuba cuban|cyprus cypriot|denmark danish dane|egypt egyptian|england english englishman englishmen
estonia estonian|ethiopia ethiopian|europe european eu|finland finnish finn|france french frenchman frenchmen frenchwoman|germany german
ghana ghanaian|greece greek|hungary hungarian|iceland icelandic icelander|india indian|indonesia indonesian|iran iranian|iraq iraqi
ireland irish irishman irishmen|israel israeli|italy italian|japan japanese|kenya kenyan|korea korean|kuwait kuwaiti|latvia latvian
lebanon lebanese|libya libyan|lithuania lithuanian|malaysia malaysian malay|malta maltese|mexico mexican|morocco moroccan|nepal nepalese nepali
netherlands holland dutch dutchman dutchmen|nigeria nigerian|norway norwegian|pakistan pakistani|panama panamanian|paris parisian|peru peruvian
philippines filipino filipina philippine|poland polish pole|portugal portuguese|quebec quebecois|romania romanian|russia russian|rwanda rwandan
scotland scottish scot scotsman|serbia serbian serb|slovakia slovak slovakian|slovenia slovene slovenian|somalia somali|soviet ussr
spain spanish spaniard|sudan sudanese|sweden swedish swede|switzerland swiss|syria syrian|taiwan taiwanese|texas texan|thailand thai|tunisia tunisian
turkey turkish turk|ukraine ukrainian|uruguay uruguayan|venezuela venezuelan|vietnam vietnamese|wales welsh welshman|yemen yemeni|zambia zambian
africa african|asia asian|algeria algerian|bolivia bolivian|cambodia cambodian khmer|ecuador ecuadorian|georgia georgian|haiti haitian|jamaica jamaican
jordan jordanian|kosovo kosovar|luxembourg luxembourger|madagascar malagasy|mongolia mongolian|afghanistan afghan|albania albanian
armenia armenian|bosnia bosnian|congo congolese|czechia czech|guatemala guatemalan|honduras honduran|moldova moldovan|nicaragua nicaraguan
senegal senegalese|singapore singaporean|tanzania tanzanian|uganda ugandan|venice venetian|naples neapolitan|moscow muscovite|rome roman|vienna viennese
"""
PLACES = {form: group.split()[0] for group in PLACE_FORMS.strip().replace("\n", "|").split("|") for form in group.split()}
PEOPLE_ENDINGS = ("n", "an", "ian", "er", "ese", "i", "ic", "ish")


def place_of(key):
    return PLACES.get(key) or (PLACES.get(key[:-1]) if key.endswith("s") else None)


def same_place(a, b):
    """Bavaria and Bavarians, Florida and Floridian. Only for longer words: Julia is not Julian."""
    if a.endswith("s") and a[:-1].endswith(PEOPLE_ENDINGS) and len(a) > 6:
        a = a[:-1]
    if b.endswith("s") and b[:-1].endswith(PEOPLE_ENDINGS) and len(b) > 6:
        b = b[:-1]
    place, people = sorted((a, b), key=len)
    return a == b or (len(place) >= 6 and any(people in (place + e, place[:-1] + e) for e in PEOPLE_ENDINGS))


def missing_names(names, words, others):
    """Names whose word does not occur in the other text, in any case, as an abbreviation or as a form of the same place."""
    initials = {"".join(k[0] for k in n.sequence) for n in others if len(n.sequence) > 1}
    places = {place_of(n.key) for n in others} | {place_of(i) for i in initials}
    out = []
    for name in names:
        short = "".join(k[0] for k in name.sequence) if len(name.sequence) > 1 else ""
        if name.key in words or any(p in words for p in name.key.split("-") if "-" in name.key and len(p) > 3):
            continue
        if name.key in initials or (short and short in words):
            continue
        place = place_of(name.key) or place_of(short)
        if (place and place in places) or any(same_place(name.key, w) for w in words if w[:4] == name.key[:4]):
            continue
        if name.shown not in out:
            out.append(name.shown)
    return out


def only_words(text):
    return " ".join(w.lower().replace("\u2019", "'") for w in WORD.findall(text))


def clean_link(url):
    url = re.sub(r"(?<=[?&])(?:utm_source|utm_medium|ref|referrer)=(?:chatgpt|openai|claude|anthropic|perplexity|gemini|copilot|grok|bard)[\w.%-]*&?", "", url, flags=re.I)
    return re.sub(r"^https?://(?:www\.)?|^www\.", "", url.rstrip("?&/")).rstrip("/")


def stem(word):
    word = word.lower().replace("\u2019", "'").split("'")[0]
    for ending in ("ing", "ies", "ed", "es", "s", "e"):
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            word = word[:-len(ending)]
            break
    return word[:-1] if len(word) > 3 and word[-1] == word[-2] else word


STARTER_STEMS = frozenset(stem(w) for w in STARTERS if len(w) > 3)
BEFORE_NUMBER = (
    r"(?=\s+(?:[$\u20ac\u00a3]?\d|(?:%s)\b|an? (?:hundred|thousand|million|billion|dozen|third|quarter|half|minute|hour|day|week|month|year|decade|century|mile)\b))"
    % "|".join(w for w in list(UNITS) + list(TENS) if w != "zero"))
CERTAINTY = {
    "possible": r"(?-i:may|might|could|Might|Could)\b(?! \d)|possibly\b|perhaps\b|maybe\b|potentially\b|conceivably\b",
    "probable": r"probably\b|likely\b|presumably\b",
    "about": r"(?:about|around|some)" + BEFORE_NUMBER + r"|(?:roughly|approximately|nearly|almost|circa)\b|(?:an )?estimated\b|~(?=\d)",
    "at least": r"at least\b|(?:more than|over)" + BEFORE_NUMBER,
    "at most": r"(?:up to|at most|less than|fewer than|under)" + BEFORE_NUMBER,
    "must": r"must\b|(?:have|has|had|needs?|needed) to\b|(?:is|are) required\b|mandatory\b|shall\b",
    "should": r"should\b|ought to\b|recommend(?:s|ed)?\b|advis(?:e|es|ed)\b",
    "seems": r"(?:seems?|seemed|appears? to|appeared to|suggests?|suggested|apparently|reportedly|allegedly|supposedly)\b|according to\b|claim(?:s|ed)? (?:that|to|it|he|she|they|the|there|its|their|his|her)\b",
    "often": r"(?:often|usually|typically|generally|sometimes|occasionally|mostly|frequently|rarely|in (?:some|most|many) cases|tends? to|most of)\b",
}
CERTAINTY = {name: re.compile(r"(?<!\w)(?:%s)" % pattern, re.I) for name, pattern in CERTAINTY.items()}
NEGATION = re.compile(r"\b(?:not|never|no|none|neither|nor|cannot|nobody|nothing)\b|n['\u2019]t\b", re.I)
CONTRAST = re.compile(r"(?:\bnot|n['\u2019]t) (?:just|only|simply|merely|even)\b|(?:\bnot|n['\u2019]t)\b[^.!?]{2,60}\bbut\b"
                      r"|(?:n['\u2019]t|\bnot)\b[^.,;!?]{2,60}[,;.] (?:it|this|that|they)\b|, not\b|\bno longer\b|\bno (?:need|doubt)\b", re.I)
CERTAINTY_WORDS = frozenset(stem(w) for w in (
    "may might could possibly perhaps maybe potentially probably likely about around roughly approximately nearly almost "
    "estimated must need needs required should seems appears suggests apparently reportedly often usually typically "
    "generally sometimes never cannot don won didn doesn isn aren wasn weren hasn haven").split())


def statement(text, start, end):
    said = " ".join(text.no_code[start:end].replace("\u2019", "'").split())
    return said, content_words(said) - CERTAINTY_WORDS


def still_said(said, found, words, first_only=False):
    """Is the thing that a hedge belongs to still in the other text? If not, the hedge went with its claim."""
    def near(part):
        return [w for w in (stem(x) for x in WORD.findall(part) if x.lower() not in STOP_WORDS) if w not in CERTAINTY_WORDS]

    stop = CLAUSE.search(said, found.end())
    anchor = near(said[found.end():stop.start() if stop else len(said)])[:1 if first_only else 2]
    if not anchor:
        begin = max([m.end() for m in CLAUSE.finditer(said, 0, found.start())] or [0])
        anchor = near(said[begin:found.start()])[-2:]
    return not anchor or any(w in words for w in anchor)


def certainty_changes(before, after, added_only=False, shorter=False):
    """Sentences that say the same thing with another degree of certainty."""
    old = [statement(before, a, b) for a, b, _ in before.sentences]
    new = [statement(after, a, b) for a, b, _ in after.sentences]
    out, seen = [], set()

    def share(part, whole):
        return len(part & whole) / len(part) if part else 0

    def index(statements):
        places = collections.defaultdict(set)
        for n, (_, words) in enumerate(statements):
            for word in words:
                places[word].add(n)
        return places

    def partners(words, statements, places, least):
        counts = collections.Counter(n for w in words for n in places.get(w, ()))
        near = [(share(words, statements[n][1]), n) for n in counts]
        near = sorted((s, -n) for s, n in near if s >= least)
        return [statements[-n] for _, n in reversed(near)]

    def add(said, now, lost, added):
        key = (said, now)
        if key not in seen:
            seen.add(key)
            out.append({"before": " ".join(said.split()), "after": " ".join(now.split()), "lost": lost, "added": added})

    def compare_sides(one, two, places, least, reverse):
        for said, words in one:
            if len(words) < 2:
                continue
            near = partners(words, two, places, least)
            if not near:
                continue
            best, best_words = near[0]
            others = " ".join(s for s, _ in near)
            other_words = set().union(*(w for _, w in near))
            gone = []
            for name, pattern in CERTAINTY.items():
                found = pattern.search(said)
                number = name in ("about", "at least", "at most")
                if found and not pattern.search(others) and (
                        not (shorter or number) or still_said(said, found, other_words, number)):
                    gone.append(found.group())
            no_one, no_two = (bool(NEGATION.search(CONTRAST.sub(" ", s))) for s in (said, best))
            if share(best_words, words) >= 0.9 and share(words, best_words) >= 0.9:
                # nearly the same words: count every negation
                no_one, no_two = len(NEGATION.findall(said)), len(NEGATION.findall(best))
            if no_one > no_two and share(best_words, words) >= 0.7 and share(words, best_words) >= 0.7:
                found = NEGATION.search(said)
                if not shorter or still_said(said, found, best_words, True):
                    gone.append(found.group())
            if gone:
                add(*((best, said, [], gone) if reverse else (said, best, gone, [])))

    if added_only:
        # start from the summary: which source sentence does it restate, and is a hedge gone?
        places = index(old)
        for said, words in new:
            if len(words) < 2:
                continue
            near = partners(words, old, places, 0.75)
            if not near:
                continue
            source, source_words = near[0]
            lost = [CERTAINTY[c].search(source).group() for c in ("possible", "probable", "seems", "must", "should")
                    if CERTAINTY[c].search(source) and not CERTAINTY[c].search(said)
                    and still_said(source, CERTAINTY[c].search(source), words)]
            no_source, no_said = (bool(NEGATION.search(CONTRAST.sub(" ", s))) for s in (source, said))
            denied = NEGATION.search(source) if no_source else None
            if no_source != no_said and share(source_words, words) >= 0.7 and (not denied or still_said(source, denied, words, True)):
                lost.append("not") if no_source else None
                if no_said:
                    add(source, said, lost, ["not"])
                    continue
            # a hedge that belongs to a part the summary left out does not count
            if lost and share(source_words, words) >= 0.4:
                add(source, said, lost, [])
        return out
    compare_sides(old, new, index(new), 0.5, False)
    compare_sides(new, old, index(old), 0.5, True)
    return out


# How a sentence can tie a claim to its reason, condition or exception. The first pattern
# counts in the text before, the second in the text after, where any wording will do.
CONNECTIVES = {
    "reason": (r"(?<!not )\bbecause\b|\bsince (?!then\b|last\b|early\b|late\b|the (?:\w+ )?(?:start|beginning|end|age|day|time|war|\d)|\w+ing\b|(?-i:[A-Z])|\d)|\bdue to\b|\bowing to\b|\bso that\b",
               r"\b(?:because|since|as|due to|owing to|so|therefore|thus|hence|that is why|that's why|which is why|the reason|thanks to|caused|causes?|for|given|after|led|leads)\b"),
    "condition": (r"\bif\b|\bunless\b|\bprovided(?: that)?\b(?! by| with)|\bas long as\b|\bin case\b",
                  r"\b(?:if|unless|provided|as long as|in case|when|whenever|once|whether|should|otherwise|without|until|depending|only)\b"),
    "exception": (r"\bexcept\b|\balthough\b|\beven though\b|(?<!as )(?<!even )\bthough\b|\bapart from\b|\bdespite\b",
                  r"\b(?:except|unless|although|though|but|however|yet|despite|while|whereas|apart from|other than|excluding|still|even|not|without|nevertheless|only)\b"),
    "only": (r"(?<!not )(?<!n't )(?<!the )\bonly\b(?! (?:to|then)\b)", r"\b(?:only|just|solely|alone|merely|exclusively|sole|nobody|no one|none|except|unless|nothing)\b"),
}
LEAD_IN = re.compile(r"^\W*(?:put (?:simply|differently|another way)|simply put|in other words|that is to say|to put it \w+|moreover|furthermore|"
                     r"additionally|in addition|importantly|notably|ultimately|overall|in fact|of course|it is (?:worth|important)[^,.]{0,20} that)\b,?", re.I)
LINK_WORDS = frozenset(stem(w) for w in "because since unless except although though despite provided however therefore thus".split())
CONNECTIVES = {name: tuple(re.compile(p, re.I) for p in pair) for name, pair in CONNECTIVES.items()}
MAY_GO = ("chatbot-residue", "cutoff-disclaimer", "reasoning-residue", "sycophancy", "summary-ending",
          "generic-future-ending", "dramatic-reveal", "emphasis-crutch", "lets-dive-in",
          "inflated-significance", "vague-declaratives", "one-line-closer", "formulaic-challenges", "imagine-world",
          "contrarian-hook", "fake-casual", "prompt-echo", "fractal-summary", "aphorism", "analogy", "mirror-phrases")
LEFTOVERS = ("cutoff-disclaimer", "placeholder-left", "markup-leak", "chatbot-residue", "reasoning-residue")


def dropped(before, after):
    """Sentences that are gone, and reasons, conditions and exceptions that are gone."""
    def parts(text):
        out = []
        for a, b, _ in text.sentences:
            said, _ = statement(text, a, b)
            out.append((said, content_words(LEAD_IN.sub("", said)) - CERTAINTY_WORDS - LINK_WORDS))
        return out

    old, new = parts(before), parts(after)
    places = collections.defaultdict(set)
    for n, (_, words) in enumerate(new):
        for word in words:
            places[word].add(n)
    pairs = []
    for i, (_, words) in enumerate(old):
        for n, common in collections.Counter(n for w in words for n in places.get(w, ())).items():
            pairs.append((-common / len(words), abs(i - n), i, n))
    pairs.sort()
    # Each word in the new text can stand for one old sentence. So a sentence that is gone
    # does not hide behind a neighbour on the same subject.
    used = collections.defaultdict(set)
    covered, matches = collections.defaultdict(set), collections.defaultdict(list)
    for score, _, i, n in pairs:
        fresh = (old[i][1] & new[n][1]) - used[n] - covered[i]
        if fresh and (len(fresh) >= 2 or len(old[i][1]) <= 3 or -score >= 0.5):
            covered[i] |= fresh
            used[n] |= fresh
            matches[i].append(n)
    residue = collections.defaultdict(int)
    for rule_id in MAY_GO:
        if RULES.get(rule_id, {}).get("detector"):
            for offset, match in find(rule_id, before)[0]:
                k = bisect.bisect_right([s[0] for s in before.sentences], offset) - 1
                residue[k] += len(content_words(match))
    everything = set().union(*(words for _, words in new)) if new else set()
    out = {"sentences": [], "connectives": []}
    for i, (said, words) in enumerate(old):
        shown = " ".join(said.split())
        if not words:
            continue
        whole = max((len(words & new[n][1]) / len(words) for n in range(len(new))), default=0)
        # a short version of the sentence is a close match too
        shortened = any(len(new[n][1]) >= 2 and len(words & new[n][1]) >= 0.8 * len(new[n][1]) for n in matches[i])
        if len(covered[i]) < 0.4 * len(words) and whole < 0.65 and not shortened:
            if residue[i] and len(words) - residue[i] <= 2:
                continue
            if len(words) < 2 and words & everything:
                continue
            out["sentences"].append(shown)
            continue
        near = sorted(set(matches[i]) | {n for n in range(len(new)) if len(words & new[n][1]) >= 0.5 * len(words)})
        around = " ".join(new[n][0] for n in near)
        following = " ".join(new[n + 1][0] for n in near if n + 1 < len(new))
        there = set().union(*(new[n][1] for n in near)) if near else set()
        # the edit only took words away
        cut_short = len(near) == 1 and len(there - words) <= 0.1 * len(there) and len(words - there) >= 2
        gone = []
        for name, (strict, loose) in CONNECTIVES.items():
            found = strict.search(said)
            # after a split, the link can open the next sentence
            if found and cut_short and len(strict.findall(said)) > len(strict.findall(around)):
                gone.append(found.group().strip())
            elif found and not loose.search(around) and not re.match(r"(?i)(?:that is why|so|therefore|but|however|this is because)\b", following):
                gone.append(found.group().strip())
        if gone:
            out["connectives"].append({"before": shown, "after": " ".join(around.split()), "lost": gone})
    return out


def number_context(text, spots, number, width=6):
    """Words near a number, the nearest weigh most."""
    begin, end = spots
    weights = {}
    for piece, step in ((text[max(begin, number.start - 300):number.start], -1), (text[number.end:min(end, number.end + 300)], 1)):
        words = [stem(w) for w in WORD.findall(piece) if w.lower() not in SMALL_WORDS and not w[0].isdigit()][::step][:width]
        for distance, word in enumerate(words):
            weights[word] = max(weights.get(word, 0), 1 / (1 + distance))
    return weights


CLAUSE = re.compile(r"[,;:()]\s|\b(?:and|but|while|whereas|against|compared|versus|vs|after|before|then|or)\b")


def clause_words(text, start, end, number):
    """The words that share a clause with a number."""
    start, end = max(start, number.start - 300), min(end, number.end + 300)
    left = [m.end() for m in CLAUSE.finditer(text, start, number.start)]
    right = CLAUSE.search(text, number.end, end)
    begin, stop = (left[-1] if left else start), (right.start() if right else end)
    return content_words(text[begin:number.start] + " " + text[number.end:stop])


def swapped(before, after, lost, added):
    """Numbers and names that are all still there, but on the wrong thing."""
    out = {"numbers": [], "names": []}

    def joined_dates(numbers, source):
        """12 March 2019 and March 12, 2019 are one value."""
        out = []
        for number in numbers:
            last = out[-1] if out else None
            if last and re.fullmatch(r"(?:st|nd|rd|th)?[ ,.-]{1,2}(?:of )?", source[last.end:number.start]) \
                    and "month" in last.key + number.key and last.key.count("/") < 2:
                out[-1] = Number(last.start, number.end, "/".join(sorted(last.key.split("/") + [number.key])), None, source[last.start:number.end])
            else:
                out.append(number)
        return out

    def frames(text, names, keep):
        """Each sentence with its numbers (or names) replaced by a slot."""
        source = text.no_links
        numbers = joined_dates(numbers_in(source), source)
        table = collections.defaultdict(list)
        spots = numbers if keep == "numbers" else names
        starts = [s.start for s in spots]
        for a, b, _ in text.sentences:
            inside = spots[bisect.bisect_left(starts, a):bisect.bisect_left(starts, b)]
            if not inside:
                continue
            frame, last = [], a
            for spot in inside:
                if spot.start >= last:
                    frame.append(source[last:spot.start] + " SLOT ")
                    last = spot.end
            frame.append(source[last:b])
            table[only_words("".join(frame))].append((tuple(s.key for s in inside), " ".join(source[a:b].split())))
        return table

    names_before, names_after = names_in(before), names_in(after)
    gone = {"numbers": {n.key for n in numbers_in(before.no_links)} - {n.key for n in numbers_in(after.no_links)},
            "names": {n.lower() for n in lost["names"]}}
    for kind in ("numbers", "names"):
        one, two = frames(before, names_before, kind), frames(after, names_after, kind)
        for frame, values in one.items():
            if frame not in two or collections.Counter(v for v, _ in values) == collections.Counter(v for v, _ in two[frame]):
                continue
            news = {v for v, _ in two[frame]}
            for value, said in values:
                parts = {part for key in value for part in key.split("/")}
                if value not in news and not parts & gone[kind] and not (kind == "names" and out["numbers"]):
                    out[kind].append(said)
    if out["numbers"]:
        return out
    # the same check for sentences that were also reworded
    def spots(text):
        source = text.no_links
        numbers = numbers_in(source)
        counts = collections.Counter(n.key for n in numbers)
        starts = [s[0] for s in text.sentences]
        found = {}
        for number in numbers:
            k = bisect.bisect_right(starts, number.start) - 1
            if counts[number.key] == 1 and k >= 0 and number.start < text.sentences[k][1]:
                start, end, _ = text.sentences[k]
                found[number.key] = (k, number, number_context(source, (start, end), number), clause_words(source, start, end, number))
        return found

    def alike(a, b):
        return sum(min(w, b[word]) for word, w in a.items() if word in b)

    one, two = spots(before), spots(after)
    keys = sorted((k for k in one if k in two), key=lambda k: one[k][1].start)
    for i, a in enumerate(keys):
        for b in keys[i + 1:i + 6]:
            if one[b][0] - one[a][0] > 1:
                break
            straight = alike(one[a][2], two[a][2]) + alike(one[b][2], two[b][2])
            cross = alike(one[a][2], two[b][2]) + alike(one[b][2], two[a][2])
            own = min(alike(one[a][2], two[b][2]) - alike(one[a][2], two[a][2]),
                      alike(one[b][2], two[a][2]) - alike(one[b][2], two[b][2]))
            only_a, only_b = one[a][3] - one[b][3], one[b][3] - one[a][3]
            crossed = len(only_a & two[b][3]), len(only_b & two[a][3])
            stayed = len(only_a & two[a][3]) + len(only_b & two[b][3])
            if (cross > straight + 1 and own > 0.25) or (min(crossed) >= 1 and sum(crossed) >= stayed + 2):
                pair = "%s and %s" % (one[a][1].shown, one[b][1].shown)
                if pair not in out["numbers"]:
                    out["numbers"].append(pair)
    return out


def new_tells(before, after, enable, disable, added_only):
    old, new = scan(before, enable, disable), scan(after, enable, disable)
    source = only_words(before.raw)
    out = []
    over = report(after, new)
    for finding in over:
        rule_id = finding["id"]
        was = old.get(rule_id)
        if added_only:
            if only_words(finding["match"]) and only_words(finding["match"]) in source:
                continue
        elif was and was[2] >= new[rule_id][2]:
            continue
        if was and finding["match"] in {match for _, match in was[1]}:
            continue
        if rule_id == "uniform-sentence-length" and (before.variation() or 0) - after.variation() < 0.05:
            continue  # it was already close to the limit
        out.append({"id": rule_id, "line": finding["line"], "match": finding["match"], "message": finding["message"]})
    if added_only:
        return out

    def count(pattern, text):
        return len(re.findall(pattern, text.masked))

    if count("\u2014| -- ", after) < count("\u2014| -- ", before) and "dash-replacement" not in disable:
        for name, pattern in (("spaced hyphens", r"\w - \w|\w \u2013 \w"), ("double hyphens", r"\w ?-- ?\w"), ("semicolons", ";"), ("brackets", r"\(")):
            more = count(pattern, after) - count(pattern, before)
            if more > 0:
                out.append({"id": "dash-replacement", "line": 1, "match": "%d more %s" % (more, name),
                            "message": RULES["dash-replacement"]["rule"]})
    if "check-for-new-tells" not in disable:
        def add(match, message):
            out.append({"id": "check-for-new-tells", "line": 1, "match": match, "message": message})

        a, b = before.variation(), after.variation()
        if a and b and len(after.sentences) >= 6 and len(before.sentences) >= 6 and b < 0.4 and a - b > 0.12:
            add("sentence length variation %.2f, was %.2f" % (b, a), "The edit made the rhythm more even.")
        if count(r"(?i)\brather than\b", after) > count(r"(?i)\brather than\b", before) \
                and len(find("not-x-but-y", after)[0]) < len(find("not-x-but-y", before)[0]):
            add("rather than", "One contrast pattern replaced another.")
    return out


def compare(raw_before, raw_after, added_only=False, enable=(), disable=(), shorter=False):
    before, after = Text(raw_before), Text(raw_after)
    lost, added = {}, {}
    one, two = numbers_in(before.no_links), numbers_in(after.no_links)

    def missing_numbers(these, those, other_text):
        keys, out = {n.key for n in those}, []
        measures = collections.defaultdict(set)
        for n in those:
            measures[n.key].add(n.measure)
        for n in these:
            if n.key == "1" and re.search(r"\b(?:one|a|an|single)\b", other_text.no_links, re.I):
                continue
            wrong_unit = n.measure and n.key in keys and None not in measures[n.key] and n.measure not in measures[n.key]
            if (n.key not in keys or wrong_unit) and n.shown not in out:
                out.append(n.shown)
        return out

    lost["numbers"], added["numbers"] = missing_numbers(one, two, after), missing_numbers(two, one, before)

    def all_words(text):
        words = set()
        for m in NAME.finditer(text.no_links):
            word = name_key(m.group())[1]
            words.add(word)
            words.update(p for p in re.split(r"[-&]", word) if len(p) > 1)
        return words

    def lower_words(text):
        return {w.lower() for w in WORD.findall(text.no_links) if w.islower()}

    lower = lower_words(before) | lower_words(after)
    inside = capitals_inside(before) | capitals_inside(after)
    names_one, names_two = names_in(before, lower, inside), names_in(after, lower, inside)
    gone = [(at, at + len(match)) for rule_id in LEFTOVERS if RULES.get(rule_id, {}).get("detector")
            for at, match in find(rule_id, before)[0]]
    names_one = [n for n in names_one if not any(a <= n.start < b for a, b in gone)]
    lost["names"] = missing_names(names_one, all_words(after), names_two)
    added["names"] = missing_names(names_two, all_words(before), names_one)

    def missing_quotes(these, those):
        inside = [only_words(q) for _, q in those.quotes]
        anywhere = only_words(those.no_links)
        out = []
        for _, quote in these.quotes:
            words = only_words(quote.replace(HIDE, " "))
            loose = added_only or len(words.split()) <= 2
            if not words or any(words in q for q in inside) or (loose and words in anywhere) or (not added_only and words in " ".join(inside)):
                continue
            shown = quote.strip().rstrip(",")
            if shown not in out:
                out.append(shown)
        return out

    lost["quotes"], added["quotes"] = missing_quotes(before, after), missing_quotes(after, before)

    def missing(these, those, clean):
        have = {clean(x) for x in those}
        return list(dict.fromkeys(x for x in these if clean(x) and clean(x) not in have))

    links_one, links_two = [u for _, u in before.links], [u for _, u in after.links]
    lost["links"], added["links"] = missing(links_one, links_two, clean_link), missing(links_two, links_one, clean_link)
    squeeze = lambda code: " ".join(code.split())  # noqa: E731
    lost["code"], added["code"] = missing(before.code, after.code, squeeze), missing(after.code, before.code, squeeze)
    if added_only:
        lost = {key: [] for key in lost}
        source = squeeze(before.raw)
        added["code"] = [c for c in added["code"] if squeeze(c) not in source]
    result = {"lost": lost, "added": added, "swapped": swapped(before, after, lost, added),
              "certainty": certainty_changes(before, after, added_only, shorter),
              "dropped": {"sentences": [], "connectives": []} if added_only else dropped(before, after),
              "new_tells": new_tells(before, after, enable, disable, added_only)}
    if not (added_only or shorter):
        result["length"] = {"before": before.words, "after": after.words, 
                            "longer": after.words > before.words and "no-longer" not in disable}
    if shorter:
        links = [w for link in result["dropped"]["connectives"] for w in link["lost"]]
        result["cuts"] = {"sentences": len(result["dropped"]["sentences"]), "connectives": len(links)}
        result["cuts"].update((key, len(items)) for key, items in lost.items())
        result["cut_connectives"] = links
        result["lost"] = {key: [] for key in lost}
        result["dropped"] = {"sentences": [], "connectives": []}
    return result


# ---------------------------------------------------------------- command line


class Problem(Exception):
    """Wrong use or an unreadable file. Ends with exit code 2."""


def read(path):
    try:
        if path == "-":
            data = sys.stdin.buffer.read()
        else:
            with open(path, "rb") as handle:
                data = handle.read()
    except OSError as error:
        raise Problem("cannot read %s: %s" % (path, error.strerror or error))
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Problem("%s is not UTF-8 text" % ("standard input" if path == "-" else path))


def settings_file(path):
    """(enable, disable) from one settings file, empty when it does not exist."""
    if not os.path.isfile(path):
        return set(), set()
    try:
        data = json.loads(read(path))
    except ValueError:
        raise Problem("%s is not valid JSON" % path)
    if not isinstance(data, dict):
        raise Problem("%s must hold an object" % path)
    out = []
    for key in ("enable", "disable"):
        ids = data.get(key, [])
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            raise Problem("%s: \"%s\" must be a list of rule ids" % (path, key))
        out.append(set(ids))
    return tuple(out)


def settings(args):
    """The home folder's file, then the project's, then the command line. The later one wins."""
    enable, disable = settings_file(os.path.join(os.path.expanduser("~"), SETTINGS))
    on, off = settings_file(SETTINGS)
    enable, disable = (enable - off) | on, (disable - on) | off

    def split(values):
        return {i for value in values or [] for i in re.split(r"[,\s]+", value) if i}

    on, off = split(getattr(args, "enable", None)), split(getattr(args, "disable", None))
    enable, disable = (enable - off) | on, (disable - on) | off
    unknown = sorted((enable | disable) - set(RULES))
    if unknown:
        raise Problem("unknown rule: %s" % ", ".join(unknown))
    for rule_id in sorted(enable):
        if not RULES[rule_id].get("detector"):
            print("note: %s has no script check, judge it yourself" % rule_id, file=sys.stderr)
    return enable, disable


def show_check(result):
    for f in result["findings"]:
        count = " (%d uses, %d allowed)" % (f["count"], f["allowed"]) if f["verdict"] == "limit" else ""
        print("line %d: %s %s: %s%s\n    %s" % (f["line"], f["verdict"], f["id"], json.dumps(f["match"], ensure_ascii=False), count, f["message"]))
    stats = result["stats"]
    spread = stats["sentence_length_cv"]
    print("%s. %s, %s%s." % (
        plural(len(result["findings"]), "findings") if result["findings"] else "Clean",
        plural(stats["words"], "words"), plural(stats["sentences"], "sentences"),
        "" if spread is None else ", sentence length variation %.2f" % spread))


def show_compare(result, mode):
    for side in ("lost", "added"):
        for kind, items in result[side].items():
            for item in items:
                print("%s %s: %s" % (side, kind, json.dumps(item, ensure_ascii=False)))
    for kind, items in result["swapped"].items():
        for item in items:
            print("swapped %s: %s" % (kind, item))
    for change in result["certainty"]:
        print("certainty: %s\n    before: %s\n    after:  %s" % (
            ", ".join(["lost \"%s\"" % w for w in change["lost"]] + ["added \"%s\"" % w for w in change["added"]]),
            change["before"], change["after"]))
    for sentence in result["dropped"]["sentences"]:
        print("dropped sentence: %s" % sentence)
    for link in result["dropped"]["connectives"]:
        print("dropped %s\n    before: %s\n    after:  %s" % (
            ", ".join("\"%s\"" % w for w in link["lost"]), link["before"], link["after"]))
    for tell in result["new_tells"]:
        print("new tell, line %d: %s: %s\n    %s" % (tell["line"], tell["id"], json.dumps(tell["match"], ensure_ascii=False), tell["message"]))
    cuts = result.get("cuts")
    if cuts and any(cuts.values()):
        parts = [plural(n, name) for name, n in cuts.items() if n and name != "connectives"]
        if cuts["connectives"]:
            parts.append("%s inside kept sentences (%s)" % (
                plural(cuts["connectives"], "reasons or conditions"), ", ".join(json.dumps(w) for w in result["cut_connectives"])))
        print("cut: %s. Run without --shorter to see them." % ", ".join(parts))
    if not any_difference(result):
        print("No %s numbers, names, quotes, links or code found%s, no lost hedge, no new tell." % {
            "added_only": ("added", ""), "shorter": ("added", ", no swapped figure"),
            "full": ("lost or added", ", no swapped figure, no dropped sentence")}[mode])
    length = result.get("length")
    if length:
        print("%d words before, %d after.%s" % (length["before"], length["after"], (
            " The text got %s longer.\n    %s" % (plural(length["after"] - length["before"], "words"), RULES["no-longer"]["rule"])
            if length["longer"] else "")))
    print(NOT_CHECKED[mode])


def plural(count, name):
    if count == 1:
        return "1 " + {"reasons or conditions": "reason or condition", "code": "piece of code"}.get(name, name.rstrip("s"))
    return "%d %s" % (count, "pieces of code" if name == "code" else name)


NOT_CHECKED = {
    "added_only": "Claims and causes are not checked, so reread them against the source.",
    "shorter": "Claims and causes are not checked, so reread each sentence you kept against the original.",
    "full": "Meaning is not checked, so reread each sentence you reworded against the original.",
}


def any_difference(result):
    return bool(result.get("length", {}).get("longer") or result["certainty"] or result["new_tells"] or any(result["dropped"].values()) or any(result["swapped"].values())
                or any(result["lost"].values()) or any(result["added"].values()))


def listed(unchecked, enable, disable):
    out = []
    for rule_id, rule in RULES.items():
        verdict = "always on" if rule.get("always_on") else verdict_of(rule_id, enable)
        if not verdict or rule_id in disable:
            continue
        by = "check" if rule.get("detector") else rule.get("checked_by")
        if unchecked and by and not rule.get("reader_part"):
            continue
        out.append({"id": rule_id, "verdict": verdict, "checked_by": by, "rule": rule["rule"],
                    "why_unchecked": rule.get("unchecked_because") or rule.get("reader_part")})
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(prog="undelve.py", description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("check", help="find AI writing patterns in a text")
    one.add_argument("file")
    one.add_argument("--full", action="store_true", help="full strength: stricter about groups of three")
    two = commands.add_parser("compare", help="find facts that an edit lost or added")
    two.add_argument("before")
    two.add_argument("after")
    kind = two.add_mutually_exclusive_group()
    kind.add_argument("--added-only", action="store_true", help="for a summary: report only what the source does not contain")
    kind.add_argument("--shorter", action="store_true", help="for a text you cut on purpose: count the cuts, list everything else")
    three = commands.add_parser("list", help="list the active rules")
    three.add_argument("--unchecked", action="store_true", help="only the rules that a script cannot judge")
    for command in (one, two, three):
        command.add_argument("--json", action="store_true")
        command.add_argument("--enable", action="append", metavar="IDS", help="switch on optional rules, separated by commas")
        command.add_argument("--disable", action="append", metavar="IDS")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        enable, disable = settings(args)
        if args.command == "list":
            result = {"rules": listed(args.unchecked, enable, disable)}
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=1))
            else:
                for rule in result["rules"]:
                    print("%s (%s): %s" % (rule["id"], rule["verdict"], rule["rule"]))
            return 0
        if args.command == "check":
            result = check(read(args.file), enable, disable, args.full)
            failed = any(f["verdict"] != "hint" for f in result["findings"])
            show = show_check
        else:
            if args.before == args.after == "-":
                raise Problem("only one of the two texts can come from standard input")
            mode = "added_only" if args.added_only else "shorter" if args.shorter else "full"
            result = compare(read(args.before), read(args.after), args.added_only, enable, disable, args.shorter)
            failed = any_difference(result)
            result["not_checked"] = NOT_CHECKED[mode]

            def show(found):
                show_compare(found, mode)
        print(json.dumps(result, ensure_ascii=False, indent=1)) if args.json else show(result)
        return 1 if failed else 0
    except Problem as problem:
        print("undelve: %s" % problem, file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        code = main()
        sys.stdout.flush()
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        code = 1
    except KeyboardInterrupt:
        fail("stopped")
    except Exception as error:  # a fault in the checker must never look like a finding
        fail("internal error, nothing was checked (%s: %s)" % (type(error).__name__, error))
    sys.exit(code)
