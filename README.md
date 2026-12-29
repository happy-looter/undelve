# undelve

A skill for coding agents that removes AI writing patterns from English prose and checks that the facts survive.

Many repos do the first half. Most copy their rules from each other, and few measure anything. undelve pools those rules with the measurements we found, and counts how many sources hold each one independently. Because several of the other tools lose facts on the way, a script compares the text before and after each edit.

undelve mostly leaves human writing alone. In a test on 30 mixed texts it left 19 of 20 human texts exactly as they were, while another skill left 7. That was one small test, described under [Results](#results).

## What is different

- **Copies count once.** We read 2,263 rule rows from skills, linters, papers and guides and merged them into 276 rules, plus 4 groups we left out, such as commit messages. One more rule came from a reader's notes. Rules copied from Wikipedia's "Signs of AI writing" or from blader/humanizer count as one source, although 21 repos and pages carry them. 85 of the 276 have only one source. See [research/RANKING.md](research/RANKING.md).
- **Evidence is separate from popularity.** Some popular rules fail when you count. In our count, people used the passive voice more than AI did (AI at 0.84 times the human rate), so that rule is optional here. See [research/evidence-and-evals.md](research/evidence-and-evals.md).
- **A script looks for lost facts.** One study of 11 commercial humanizers found that each changed or dropped a number, date, name or quote in 35 to 65% of the documents that had one ([arXiv:2611.00359](https://arxiv.org/abs/2611.00359)). `undelve.py compare` lists lost and added numbers, names, quotes, links and code. It also reports sentences, reasons, conditions and exceptions that are gone, figures or names that moved to the wrong item, and changes in how certain a claim is. It reports a text that grew, and it ends with what it did not check.
- **Two strengths, two rounds at most.** Light is the default and makes small edits. Full rewrites sentences, for a text that needs it throughout, and keeps the same rules for facts and quotes. Small edits come first because of a study of AI-drafted essays, in which people chose the version that had been rewritten 16 times in 8% of judgments. After 16 single local edits, 46% preferred the edited text, 16% the original, and 38% saw no difference ([arXiv:2612.40127](https://arxiv.org/abs/2612.40127)).

## Install

The skill is the folder [skills/undelve](skills/undelve). It needs nothing else from this repo, but copy all of it, because `SKILL.md` uses the script and the references. The checker needs Python 3.9 or newer and no packages. Without Python the skill still works from its reference files, but no script looks for lost facts.

Get the repo, then copy or link the skill. The paths are for Claude Code; other agents have their own skills folder.

```bash
git clone https://github.com/happy-looter/undelve.git
cd undelve
mkdir -p ~/.claude/skills

# copy
cp -R skills/undelve ~/.claude/skills/

# or link, so that updates to this repo arrive by themselves
ln -s "$PWD/skills/undelve" ~/.claude/skills/undelve
```

## Use

Ask your agent in plain words:

- "undelve this email"
- "Write the release note, then undelve it"
- "Check this post for AI patterns, change nothing"
- "This text is AI-written, undelve it in full strength"

You can also run the checker yourself:

```bash
python3 skills/undelve/scripts/undelve.py check draft.md
python3 skills/undelve/scripts/undelve.py check draft.md --full
python3 skills/undelve/scripts/undelve.py compare original.md draft.md
python3 skills/undelve/scripts/undelve.py compare source.md summary.md --added-only
python3 skills/undelve/scripts/undelve.py compare longer.md shorter.md --shorter
python3 skills/undelve/scripts/undelve.py list --unchecked
```

`--full` makes the check stricter about groups of three. `--added-only` lists what a summary says and its source does not. `--shorter` is for a text you cut on purpose. It counts the cuts and lists only lost hedges, swapped figures, additions and new patterns.

Use `-` as the file name to read standard input. Add `--json` to any command for output that a program can read. The exit code is 0 for clean, 1 for findings and 2 for wrong use, an unreadable file or an internal error. A hint alone gives 0. The checker skips code, quoted text, block quotes and links.

## Verdicts

A person reviewed all 276 rules and gave each one a verdict. Later the same person moved three optional rules to limit and added two limits and three optional rules, so there are 281 now. [docs/design.md](docs/design.md) lists the changes.

| Verdict | Rules | Meaning |
|---|---|---|
| Ban | 21 | Always fixed, except inside quotes, code, names and real technical terms |
| Limit | 92 | Fine now and then, fixed when a text overuses it. The allowance grows with text length |
| Optional | 131 | A style choice, off until you switch it on |
| Drop | 37 | Not in the skill. Kept in `rules/rules.json` |

Two exceptions:

- 11 of the optional rules are always on, because they protect the text. [SKILL.md](skills/undelve/SKILL.md) lists them.
- The checker reports two more as a hint, for the user to decide: mixed curly and straight quotes in one text, and skipped heading levels. In light strength, two groups of three in one paragraph can also be a hint.

The verdict column in `research/RANKING.md` shows the proposals from before this review. The final verdicts are in [rules/rules.json](rules/rules.json).

## Switch rules on or off

For one run:

```bash
python3 skills/undelve/scripts/undelve.py check draft.md --enable plain-words --disable em-dash
```

Separate several ids with commas. For a project, put a file named `.undelve.json` in the folder you work in:

```json
{"enable": ["plain-words"], "disable": ["em-dash"]}
```

A file with the same name in your home folder holds for all your projects. The project's file wins over it, and the command line wins over both. For example, this `~/.undelve.json` asks for straight quotes with commas after the closing one, and for names such as film titles in italics:

```json
{"enable": ["straight-quotes", "comma-outside-quotes", "italic-names"]}
```

The rule ids are in [rules/rules.json](rules/rules.json) and in the [reference files](skills/undelve/references/). To change a verdict for good, edit `rules/rules.json` and run `python3 build/build.py`, which regenerates the references and the checker's copy of the rules.

## Results

### Human and AI texts in mixed order

On 2026-12-30 we compared undelve with another skill. Two Claude agents, one per skill, got the same 30 texts, 20 by people and 10 by AI. The task did not say which was which, or whether anything was wrong with them. Another agent, without knowing the skill, looked for changes in meaning.

| | undelve | other skill |
|---|---|---|
| Human texts left exactly as they were | 19 of 20 | 7 of 20 |
| Words changed in human texts, on average | 0.2% | 5.6% |
| AI texts edited | 9 of 10 | 10 of 10 |
| Words changed in AI texts, on average | 10% | 28% |
| Changes in meaning, human texts | 0 | 12, all minor |
| Changes in meaning, AI texts | 8, all minor | 17, all minor |

- We changed rules afterwards, so the result describes an earlier version of the skill.
- Each skill ran once, with one model, and a model did the fact check.
- None of the AI texts came from Claude.
- Nobody has judged whether changing 10% of the words is enough for an AI text.
- [tests/measure_edits.py](tests/measure_edits.py) counts the changed words. The texts are not in this repo, because their licences differ.

I also tested it against another skill and preferred undelve.

### The checker

On 2026-12-30, 99 of the 101 tests in [tests](tests) passed in a fresh clone, and 2 were skipped. One of the 2 needs a set of texts and the other our review export. Neither is in this repo, and both tests passed when run with them. We also ran `check` on 812 human and 812 AI texts that we had not used to tune it. This is the share of texts with at least one finding:

| Findings counted | Human texts | AI texts |
|---|---|---|
| Any ban or limit | 29.6% | 68.3% |
| The same, without em dashes and emoji | 22.0% | 57.9% |
| Bans only, without em dashes and emoji | 3.8% | 20.3% |

A script can check 18 of the 21 bans. These fired on human texts:

| Ban | Human texts | AI texts |
|---|---|---|
| `em-dash` | 9.6% | 23.5% |
| `summary-ending` | 1.5% | 8.3% |
| `vague-attribution` | 0.9% | 5.8% |
| `copula-avoidance` | 0.4% | 2.8% |
| `dramatic-reveal` | 0.2% | 0.1% |
| `hidden-characters` | 0.2% | 0.1% |
| `no-tradeoff-promise` | 0.2% | 0.9% |
| `inflated-significance` | 0.1% | 4.6% |
| `formulaic-challenges` | 0.1% | 1.6% |
| `sycophancy` | 0.1% | 0.0% |

The other 8 fired on no human text. The figures for every rule are in [tests/corpus-results.json](tests/corpus-results.json).

Read these numbers with care:

- The texts have almost no formatting, so 0% for chat leftovers, emoji, headings or lists proves nothing.
- A finding on a human text can be correct, because the em dash is there. The table shows how often undelve would step in on human writing, but we did not count how often it is wrong.
- 29.6% of human texts and 68.3% of AI texts have a finding, so a finding does not show who wrote a text.

## Limits of the evidence

- **A count of sources only shows agreement.** A source that credits nobody may still be a copy. The ranking marks these as unknown.
- **Our own count covers one collection of texts.** It holds 1,626 human and 1,626 AI texts of plain prose, and the checker figures above use half of it. Most of the AI texts come from cheap and open models and almost none from Claude.
- **Patterns age.** A 2026 study found that 65% of tells belong to a single model family ([Graphite](https://graphite.io/research/ai-tells)). Word lists go out of date first.
- **People write this way too.** In one study, a search for "not X but Y" was right 82% of the time on model text and 17% on human text ([arXiv:2607.21498](https://arxiv.org/abs/2607.21498)).
- **Many rules are taste.** The em dash ban is a house style. Newer models may use fewer em dashes than people do, so a dash proves nothing.
- **The script checks only wording.** It cannot tell whether a sentence is true or useful. It can also miss a swapped figure or a lost hedge when the sentence was reworded too, so the skill tells the agent to read those sentences against the original.

undelve does not judge who wrote a text or try to beat detectors. It covers English only.

## Repo

| Path | Content |
|---|---|
| [skills/undelve](skills/undelve) | The skill: instructions, references, checker |
| [rules/rules.json](rules/rules.json) | All rules with verdict, evidence and example. The source for the generated files |
| [build/build.py](build/build.py) | Generates the references and the checker's rule file |
| [tests](tests) | Tests for the checker and the build, and scripts that measure a corpus or an edit |
| [research](research) | Four research reports and the ranking, dated 2026-12-29. They name some files that are not in this repo |
| [docs/design.md](docs/design.md) | Design and checker contract |

## Licence and credits

MIT, see [LICENSE](LICENSE). The rules and examples are in our own words. [CREDITS.md](CREDITS.md) names every source and its licence.
