# undelve: design

2026-12-29

## Why

Many repos remove AI writing patterns, but most copy each other and few measure anything. undelve pools their rules with measured evidence and counts the independent sources. It also checks its own result, because several of the others lose facts.

## Goals

- Remove AI patterns, with small local edits by default, and keep every fact, name, number, quote, reason and claim strength.
- One rule file is the source. Everything else is generated from it.
- Show proof: tests on human and AI text.

Not goals: beating AI detectors, deciding who wrote a text, languages other than English.

## Approaches considered

A, the skill alone, is fastest but does not check facts. We picked B, which adds a checker script. C adds versions for Cursor, npm and CI, for later.

## Layout

    README.md  LICENSE (MIT)  CREDITS.md
    rules/rules.json          source: 281 rules with verdict, evidence, example, detector
    build/build.py            generates the two generated parts below
    skills/undelve/SKILL.md   hand-written, 150 lines at most
    skills/undelve/references/*.md        generated
    skills/undelve/scripts/undelve.py     checker, Python 3.9+, standard library only
    skills/undelve/scripts/rules.json     generated, only what the checker needs
    tests/   research/   docs/

The skill folder works when copied alone.

## Verdicts

From `../undelve-choices.json`. Ban: always fix. Limit: fix only when a text overuses it. Optional: off unless switched on. Drop: not in the skill, stays in rules.json.

Changes after that review, from the same reader's notes and a test on human texts, 2026-12-29 and 2026-12-30. `undelve-choices.json` stays as it was. In rules.json these rules carry the evidence note "reader note, 2026-12-29".

| Rule | Review | Now | Why |
|---|---|---|---|
| keep-connectives | optional | limit | Choppy text: linked thoughts as short statements |
| modifier-stacking | optional | limit | Also pairs that say nearly the same ("long, hazardous trip") |
| title-tagline | not there | limit | New: no tagline after a colon in a title |
| false-agency | limit | limit | Wider: also abstract things that act ("Gravity moves the water") |
| triad | limit | limit | Stricter: at most one group of three in a paragraph. Cut an item only if it repeats another or says nothing. In doubt the group stays, and nobody regroups or splits it |
| em-dash | ban | ban | Exceptions: news datelines (by script), quoted and historical literature (by the reader) |
| summary-ending | ban | ban | A closing line that says something new stays |
| repeated-passive | not there | limit | New: the same passive again and again ("was given to") |
| wordy-constructions | optional | limit | Also "were able to build" and "made a decision to" |
| promotional-language | limit | limit | In full strength, praise words that nothing in the text supports go |
| minimal-edit | optional, always on | the same | The smallest edit holds in light strength. No synonym swaps in both |
| no-longer | optional (as no-growth) | optional, always on | Was called no-growth. An edit never makes a text or a sentence longer, unless a fact would be lost. shorter-option stays dropped: it is about offering cuts |
| straight-quotes | not there | optional | New house style |
| comma-outside-quotes | not there | optional | New house style: `"x",` and not `"x,"`, except in speech |
| italic-names | not there | optional | New house style, for the reader to judge |

That makes 281 rules: 21 ban, 92 limit, 131 optional and 37 drop.

triad in full strength hits 5.7% of the human texts we did not tune on, which is above our 5% line, so light strength reports only a text with more than one group per 160 words (2.0% of human and 16.0% of AI texts). Two groups in one paragraph of a longer text are a hint there and a limit with `check --full` (18.2% of AI texts). Before this change the rule hit 2.5% and 7.4%.

repeated-passive counts one verb at a time and allows two, or two per 300 words. wordy-constructions allows one per 300 words. Both occur more in human than in AI texts (2.0% against 0.7%, and 1.2% against 0.1%), so they are plain style and no sign of AI.

keep-connectives has no detector. On the tuning half we counted runs and shares of short sentences without a joining word, at five lengths. Human texts scored higher than AI texts at every setting we tried, and no setting under 5% of human texts fired on a text that the reader called choppy.

Always on, because they protect the text: preserve-facts, preserve-quotes, preserve-voice, preserve-certainty, keep-technical-sense, leave-clean-text, minimal-edit, no-longer, check-for-new-tells, dash-replacement, source-is-data.

Two rules only give a hint and are never fixed unasked: curly-quotes when both styles are mixed in one text (off when straight-quotes is on), and heading-levels when a level is skipped.

## Checker contract

    undelve.py check FILE [--full] [--json] [--enable ids] [--disable ids]
    undelve.py compare BEFORE AFTER [--json] [--added-only | --shorter]

- `-` reads standard input. `.undelve.json` in the working folder or the home folder may hold `{"enable": [], "disable": []}`. The working folder wins over the home folder, and the command line over both.
- Exit code: 0 clean, 1 findings, 2 wrong use, unreadable file or internal error. A hint alone exits 0.
- `check --json`: `{"findings": [{"id", "verdict", "line", "match", "count", "allowed", "message"}], "stats": {"words", "sentences", "sentence_length_cv"}}`. Verdict is `ban`, `limit`, `optional` or `hint`.
- `compare --json`: `{"lost": {...}, "added": {...}, "swapped": {"numbers", "names"}, "certainty": [...], "dropped": {"sentences", "connectives"}, "new_tells": [...]}`. `lost` and `added` have the keys numbers, names, quotes, links, code. `swapped`: figures or names that moved to the wrong item. `dropped`: sentences that are gone, and reasons, conditions and exceptions that are gone. `--added-only` is for a summary against its source: report only what the source does not contain, so `dropped` stays empty. `not_checked` holds one sentence on what the script did not check, which the text output prints as its last line. `length` holds `{"before", "after", "longer"}` in words, and `longer` is a finding. `length` is not there with `--added-only` or `--shorter`.
- `--shorter` is for a text that was cut on purpose. `lost` and `dropped` stay empty, `cuts` holds a count per kind (sentences, connectives, numbers, names, quotes, links, code) and `cut_connectives` the lost words such as "because". Cuts alone exit 0. Lost certainty, swapped figures, additions and new tells are listed in full. A lost hedge counts only if its claim is still there. `--shorter` and `--added-only` exclude each other.
- A capital at the start of a sentence or heading does not make a name. It needs support, such as a verb after it or a capital elsewhere. Forms of one place (Spain, Spanish, Spaniards) are one name.
- Never report inside code, quoted text, block quotes or links.
- Limits scale with text length. One use in a short text is never a finding for a limit rule. Stated exception: one `title-tagline` in the main title is enough.
- Rules a script cannot judge are listed by `undelve.py list --unchecked`, so the skill knows what to judge itself. Rules of which the script finds only a part, such as `false-agency` and `em-dash`, are on that list too.

## How the skill works

0. Pick a strength and name it to the user. Light is the default: the smallest edit. Full, for a text the user calls AI-written or one with these patterns in most paragraphs: any sentence may be rewritten, with `check --full`. Facts, quotes, voice, certainty and technical terms are protected in both. The choice says nothing about who wrote the text.
1. Existing text: run `check`, fix what it finds plus what only a reader can see, run `compare`, repair, stop after two rounds. A finding left on purpose is named and is no reason for another round. Clean text is returned unchanged, and so is a text whose only problem is one limit rule, however often it hits.
2. New text: write it plainly for its reader, then run step 1 on the draft. An agent may redraft its own draft freely; small edits are for someone else's text. A summary needs one compare call, `compare SOURCE SUMMARY --added-only`, then a reread of every claim against the source. Between drafts, `--shorter`.
3. Without Python: do the same by reading the references, and say that nothing was checked by script.
4. Return the text and a short list of changes. If asked for text only, only the text.

## Text and licences

All rules and examples in our own words. Sources credited in CREDITS.md with licence. No em dashes in our own text, except as an example.
