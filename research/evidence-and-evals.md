# Evidence and evals

Date: 2026-12-29. Lane: `evidence-and-evals`. Data file: `data/evidence-and-evals.jsonl` (895 lines).
VERIFIED means I opened the source and found the claim there. UNVERIFIED means second-hand.

## The short version

1. New tells are replacing the famous ones, so a skill built on a fixed word list goes stale within a model generation.
2. Structure lasts longer than words: trailing "-ing" clauses, "rather than" and "not X but Y" contrasts, groups of three, and even sentence lengths still separate 2026 AI text from human text.
3. Several popular rules point the wrong way. Passive voice, "very", "in order to", parentheses and exclamation marks are more common in human text than in AI text.
4. Rewriting the whole text again and again makes it worse for people, while model judges like it more each round. So make small local edits, and do not let a model judge the prose.
5. Public humanizers often damage facts, so a script must test that names, dates, numbers and quotes are kept.

## Sources

### Guides and studies

| Source | Status | Licence | Date |
|---|---|---|---|
| [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), revision 1393750282 | VERIFIED. Read: caveats, language, style, human, ineffective and historical signs, and most content signs. Not read: citation, markup and comment sections | CC BY-SA (copying text means share-alike) | 2026-12-28 |
| [Its Style subpage](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing/Style), revision 1393772412 | VERIFIED, first third read | CC BY-SA | 2026-12-29 |
| [Graphite: AI Tells](https://graphite.io/research/ai-tells), with updates for [Opus 5.5](https://graphite.io/research/ai-tells-opus-5-5-update) and [Gemini 4 Argon](https://graphite.io/research/ai-tells-gemini-4-argon-update) | VERIFIED. A marketing agency, not peer reviewed; data is downloadable | none stated: cite figures, do not copy lists wholesale | Sep to Oct 2026 |
| [SlopBench corpus in sloptotal](https://github.com/pablocaeg/sloptotal/tree/HEAD/tests/eval/slopbench) | VERIFIED, and I ran my own counts on it | per row, see test plan | Oct 2026 |
| The Economist, "How to spot AI writing", 30 July 2026 | UNVERIFIED, site blocks fetching; known through Wikipedia | | |

### Papers

31 papers downloaded from arXiv. I read passages of the full text for 18 and only the abstract for 13. This report uses 24 of the 31. Nearly all are preprints or arXiv copies of published work.

| Paper | Read | Used for |
|---|---|---|
| [2410.16107](https://arxiv.org/abs/2410.16107) Reinhart, PNAS 2025 | text | grammar differences |
| [2406.07016](https://arxiv.org/abs/2406.07016) Kobak | text | excess words, 15 million abstracts |
| [2412.11385](https://arxiv.org/abs/2412.11385) Juzek and Ward | text | 21 focal words |
| [2502.09606](https://arxiv.org/abs/2502.09606) Geng and Trotta | text | "delve" falling after 2024 |
| [2506.21817](https://arxiv.org/abs/2506.21817) | text | synonym groups rise together |
| [2509.09596](https://arxiv.org/abs/2509.09596) | text | 12 terms, 2.4 million papers |
| [2404.08627](https://arxiv.org/abs/2404.08627) | text search | "is" and "are" falling |
| [2603.27006](https://arxiv.org/abs/2603.27006) Freeburg | text | em dash by model |
| [2607.21498](https://arxiv.org/abs/2607.21498) Boggia | text | "not X but Y" by genre |
| [2501.15654](https://arxiv.org/abs/2501.15654) Russell | text | what expert readers notice |
| [2509.19163](https://arxiv.org/abs/2509.19163) Shaib, COLM 2026 | text | what people call slop |
| [2409.14509](https://arxiv.org/abs/2409.14509) Chakrabarty | text | professional edits |
| [2612.40127](https://arxiv.org/abs/2612.40127) SlopBench essays | text | revision harms, judge bias |
| [2611.00359](https://arxiv.org/abs/2611.00359) | text | fact loss in humanizers |
| [2604.14111](https://arxiv.org/abs/2604.14111) | text | 11 older models, 8 genres |
| [2304.02819](https://arxiv.org/abs/2304.02819) Liang | text | non-native writers flagged |
| [2501.03437](https://arxiv.org/abs/2501.03437) DAMAGE | text | humanizer quality tiers |
| [2606.29540](https://arxiv.org/abs/2606.29540), [2608.05889](https://arxiv.org/abs/2608.05889), [2508.01930](https://arxiv.org/abs/2508.01930), [2507.13614](https://arxiv.org/abs/2507.13614), [2409.01754](https://arxiv.org/abs/2409.01754), [2604.11687](https://arxiv.org/abs/2604.11687), [2502.12150](https://arxiv.org/abs/2502.12150) | abstract | em dash trends, training cause, variation, speech, overshoot, model fingerprints |

### Tools

Stars, licence and last push come from the GitHub API on 2026-12-29. I read the code or README and ran none of it, so "offline" is what the project states or what the code shows.

| Tool | Stars | Licence | Language | Last push | Offline | What it does |
|---|---|---|---|---|---|---|
| [vale-cli/vale](https://github.com/vale-cli/vale) | 6581 | MIT | Go | 2026-12-27 | yes | General prose linter, runs style packages |
| [btford/write-good](https://github.com/btford/write-good) | 5114 | MIT | JavaScript | 2025-03-10 | yes | Older style linter, no AI rules |
| [amperser/proselint](https://github.com/amperser/proselint) | 4613 | BSD-3 | JavaScript per API | 2026-09-04 | yes | Older style linter |
| [textlint/textlint](https://github.com/textlint/textlint) | 3236 | MIT | TypeScript | 2026-12-28 | yes | Linter framework |
| [ItsssssJack/SlopMonster](https://github.com/ItsssssJack/SlopMonster) | 1472 | MIT | Python | 2026-09-26 | checker yes, second-model edit no | Five categories, score out of 5 |
| [seyedehsanhadi/sloptrim](https://github.com/seyedehsanhadi/sloptrim) | 459 | Apache-2.0 | Python | 2026-12-28 | yes | 71 patterns, score 0 to 100, published benchmark |
| [sam-paech/slop-forensics](https://github.com/sam-paech/slop-forensics) | 373 | MIT | Notebook, Python | 2025-11-01 | analysis yes, generation no | Builds slop lists from model output |
| [pablocaeg/sloptotal](https://github.com/pablocaeg/sloptotal) | 354 | MIT | Python | 2026-12-24 | after a 10 GB download | 23 AI detectors with calibrated score |
| [berelevant-ai/slopless](https://github.com/berelevant-ai/slopless) | 345 | MIT | TypeScript | 2026-11-04 | default rules yes, "Jev" checks no | textlint rules, tuned on 21 million human words |
| [eric-tramel/slop-guard](https://github.com/eric-tramel/slop-guard) | 175 | MIT | Python | 2026-07-09 | yes | 24 rules, thresholds can be fitted to a corpus |
| [FeedHive/ai-slop-detector](https://github.com/FeedHive/ai-slop-detector) | 170 | MIT | JavaScript | 2026-10-12 | yes, a list | 120 patterns with rewrites, no tests |
| [tbhb/vale-ai-tells](https://github.com/tbhb/vale-ai-tells) | 162 | MIT | Shell, YAML | 2026-11-03 | yes | 137 Vale rules, plus 18 experimental |
| [distil-labs/distil-ai-slop-detector](https://github.com/distil-labs/distil-ai-slop-detector) | 98 | Apache-2.0 | JavaScript | 2026-09-07 | in the browser, per its description | Classifier, not opened further |
| [gouwsxander/slop-detector](https://github.com/gouwsxander/slop-detector) | 62 | MIT | Python | 2025-12-16 | after model download | BERT classifier trained on Wikipedia |
| [0xBreadguy/ai-slop-lint](https://github.com/0xBreadguy/ai-slop-lint) | 53 | Apache-2.0 per API, README says MIT or Apache | Rust | 2026-12-23 | yes | 42 rules plus a before/after fact check |
| [sam-paech/slop-score](https://github.com/sam-paech/slop-score) | 45 | MIT for its own code and lists, CC BY-SA for word frequencies | HTML, JavaScript | 2025-11-22 | scoring yes | 60% words, 25% "not X but Y", 15% trigrams |
| [slopvac/slopvac](https://github.com/slopvac/slopvac) | 17 | Apache-2.0 | Rust | 2026-12-29 | yes with `--offline` | Linter with the most complete test bench |
| [eugeniughelbur/clearmode](https://github.com/eugeniughelbur/clearmode) | 5 | MIT | Python | 2026-08-29 | yes | 43 rules on four axes |
| [thrash-d/slop-linter](https://github.com/thrash-d/slop-linter) | 2 | MIT | Python, Vale | 2026-12-24 | yes | 79 own rules plus 37 copied from vale-ai-tells |

## 1. Which tells have evidence

Evidence levels:
- **Measured**: someone counted it in human and AI text.
- **Expert-observed**: editors or trained readers report it, with examples.
- **Folklore**: repeated in lists without data, or the data points the other way.

"My count" is a check I made with my own script on the SlopBench corpus: 1,626 human texts from before November 2022 against 1,626 AI texts from 2026 on the same topics and lengths, about 483,000 words a side. It uses rough regular expressions. The AI side is mostly cheap and open models (DeepSeek 4.1, GPT-6 Luna, Qwen 3.8, GLM 5.3, Llama 4, Mistral Small) with almost no Claude. The prompts asked for plain prose, so formatting tells cannot show up. The script is not in this repo. "Docs" is the share of texts with at least one hit.

### Still strong in 2026

| Tell | Level | Evidence | My count: AI vs human rate | Docs, human / AI |
|---|---|---|---|---|
| Even sentence lengths | measured | [Graphite](https://graphite.io/research/ai-tells), all nine models | variation 0.35 vs 0.50; best single separator (AUC 0.75) | |
| Trailing "-ing" clause | measured | [2410.16107](https://arxiv.org/abs/2410.16107): GPT-4o 5.3x | 2.4x | 40% / 71% |
| Group of three | measured (mine), expert-observed | [Wikipedia](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), [2501.15654](https://arxiv.org/abs/2501.15654) | 2.1x | 37% / 59% |
| Abstract nouns (-tion, -ment, -ness, -ity) | measured | [2410.16107](https://arxiv.org/abs/2410.16107): 1.5 to 2.1x | 1.5x | 89% / 94% |
| "rather than" | measured | Graphite: "rather than merely" in Opus 5 | 4.3x | 4% / 15% |
| "not X but Y" family | measured, depends on genre | Graphite: "not simply" in GPT-6 Astra. [2607.21498](https://arxiv.org/abs/2607.21498): above human only in speeches, below human in Q&A | 3.6x | 9% / 24% |
| "This matters", "matters because" | measured | Graphite: Opus 5.5 and Astra | 2.8x, rare | 1% / 3% |
| Rating words: dependable, steady, meaningful, thoughtful, practical | measured | Graphite: dependable in Astra and Opus 5.5 | 6.1x | 2% / 13% |
| "serves as", "stands as" | measured | Wikipedia; "is" and "are" fell in abstracts ([2404.08627](https://arxiv.org/abs/2404.08627)) | 4.1x; is/are/was/were 0.80x | 2% / 6% |
| "In conclusion", "Ultimately" openers | measured (mine) | Wikipedia lists section summaries as historical | 5.3x | 2% / 8% |
| Unnamed "experts say" | measured (mine), expert-observed | Wikipedia | 12.5x, rare | 0.3% / 4% |
| Metaphor in place of a plain statement | measured by a model judge | Graphite: Astra, Opus 5.5 and Gemini 4 Argon | not counted | |
| Low relevance, low density | expert-observed | [2509.19163](https://arxiv.org/abs/2509.19163): among the strongest predictors of a "slop" label | not counted | |
| All quotes sound the same | expert-observed | [2501.15654](https://arxiv.org/abs/2501.15654): 22.3% of expert explanations | not counted | |

### Outdated or changed

| Tell | What changed | Source |
|---|---|---|
| "delve" and its set | My count finds "delve" in 0.1% of both sides. The whole classic list (delve, tapestry, testament, pivotal, intricate, meticulous, vibrant, underscore, showcase, interplay) hits only 8% of 2026 AI texts, against 1.3% of human ones. A hit still means something, but a clean result means little. | [2502.09606](https://arxiv.org/abs/2502.09606), my count |
| Em dash | Wikipedia moved it to historical signs (2022 to September 2026). Per 1,000 words: humans 3.14, Opus 5 2.92, Opus 5.5 0.015, Astra about one-eighth of the human rate. GLM and Mistral still overuse it in my count (3.2 and 5.3 against 1.1 human). | Graphite, [2603.27006](https://arxiv.org/abs/2603.27006) |
| Missing dashes and varied punctuation | Wikipedia now names this as a possible sign, tagged "citation needed". My count supports it for parentheses (0.18x), semicolons (0.66x) and colons (0.62x). | Wikipedia, my count |
| Promotional tone, cutoff disclaimers, refusals, section summaries, synonym cycling | Listed by Wikipedia as historical. | Wikipedia |
| "Furthermore", "Additionally" | None in GPT-6 Astra, but in 45% of Gemini 4 Argon articles. | Graphite |
| The set of tells as a whole | 65% of tells are unique to one model family. 55 to 72% are unique to one of two consecutive versions. | Graphite |

### Folklore, or pointing the wrong way

| Popular rule | Evidence against it |
|---|---|
| Passive voice is an AI tell | GPT-4o used the agentless passive at half the human rate ([2410.16107](https://arxiv.org/abs/2410.16107)). My count: 0.84x. |
| Cut every "very", "really", "quite" | Human signs. My count: 0.32x. Wikipedia lists "very", "perhaps", "tends to" as signs of human writing. |
| "in order to", "due to the fact" show AI | Human signs. My count: 0.19x. Wikipedia agrees. |
| Avoid exclamation marks and asides | Human signs. My count: 0.13x and 0.18x. Graphite agrees. |
| Formal, bland, mixed-register or error-free prose shows AI | Wikipedia lists all four as ineffective signs. |
| Any single transition word shows AI | Wikipedia: "this is not a strong tell". |
| Vary your vocabulary | AI articles already use a wider vocabulary than human ones (Graphite). |
| Curly quotes | sloptrim measured that its rule fires on 68.7% of human documents, and stopped scoring it. |
| Contractions prove a human | No difference in my count (1.06x). An older study found models overuse them ([2604.14111](https://arxiv.org/abs/2604.14111)), and Gemini nearly dropped them (Graphite). |

Some of these are still good plain-language rules, and the skill should call them that, not AI tells.

### Where sources disagree

- Wikipedia says a word being overused does not make its synonyms suspect. [2506.21817](https://arxiv.org/abs/2506.21817) finds whole synonym groups rising together.
- Kobak and Juzek name overused words. [2409.01754](https://arxiv.org/abs/2409.01754) shows people now say these words unprompted, so one hit proves little.

### Wikipedia's own caveats

- The guide is for finding undisclosed AI text on Wikipedia. It warns that some signs may not apply elsewhere, and that it is weaker for fiction and other non-informational writing.
- It tells readers not to rely on detectors alone or on their own judgment. It cites studies where people did no better than chance, and one where heavy LLM users got 90% right.
- **Trap for anyone copying the raw page:** it contains a hidden joke section, "Avoidance of penguin comparisons", placed off-screen. A scraper picks it up as a real sign, so I left it out. If any skill bans or asks for penguin comparisons, it copied the page blindly.
- A GPT-6 word list ("quietly", "steady", "matters" and others) sits in an HTML comment, marked as an unreliable source. I left that out too.

## 2. How the skill should work, according to the evidence

- **One pass, small edits.** In [2612.40127](https://arxiv.org/abs/2612.40127), people chose a 16-times rewritten essay in 8% of judgments. Even one full critique-and-rewrite round won only 27%. Sixteen single, local edits did no harm: 46% preferred the edited text, 16% the original, 38% saw no difference. The essays were Opus 4.8 drafts, not business copy.
- **Limit, do not ban.** Asking a model to restate affirmatively cut "not X but Y" to zero, below the human rate ([2607.21498](https://arxiv.org/abs/2607.21498)). [2604.11687](https://arxiv.org/abs/2604.11687) reports the same overshoot in trained rewriters.
- **Separate three reasons for a rule:** chat residue (always remove), AI pattern (limit by density), plain language (optional style).
- **Date the word list and tag it by model.** Keep it in one file that can be replaced.
- **Start with substance.** Readers who label slop react most to irrelevant and thin content, which no word list sees.

## 3. Triggering

Not my lane, except that the skill should not run by default on text the user wrote. Detectors wrongly flagged 61% of essays by non-native English writers ([2304.02819](https://arxiv.org/abs/2304.02819)), so a rule set used on such text can erase a person's own voice.

## 4. Damage

- **Facts.** All 11 commercial humanizers changed or dropped a number, date, name or quote in 35 to 65% of documents that had one. Quotes suffered most. An open model reworded 67 to 78% of quoted spans although its prompt forbade it ([2611.00359](https://arxiv.org/abs/2611.00359)). A prompt rule is not enough, so check with a script.
- **Contrast rules misfire on people.** A regex for "not X but Y" was right 82% of the time on model text and 17% on human text ([2607.21498](https://arxiv.org/abs/2607.21498)). slopvac notes that its contrast rule fired five times on 92 public documents and none was slop.
- **Broad rule packs are noisy.** The author of slop-linter ran vale-ai-tells on 45 published articles and got 299 alerts, mostly on normal how-to prose. A subset of 37 rules gave 38.
- **College essays look like AI.** In my count, 80% of human college essays have a trailing "-ing" clause, 80% a group of three and 39% an em dash.
- **Long Markdown files score high.** sloptrim flagged 18 of 102 READMEs written before 2022.
- **Model judges reward the damage.** Eight judges preferred the over-revised essay in 69 to 100% of comparisons.

## 5. Which tools have tests

| Tool | Proof | Weakness |
|---|---|---|
| sloptotal SlopBench | 1,626 human and 1,626 AI texts, 15 genres, false positives per genre, failures published | Tests authorship detection, not rewriting |
| slopvac | 1,499 manifest records with licence and hash, planted defects, clean controls, fact-loss checks, thresholds per severity | Tiny user base. 21 rules are labelled "measured", but I found no numbers per rule, so I graded them folklore |
| slopless | Rules tuned on 13,680 human files. One rule had 15 bad flags in 21 million words | Reports false positives, little on recall |
| sloptrim | Ranking score 0.78 to 0.94 on 30 pairs per arm | Models from 2024 and 2025. At its default threshold it catches 3% of Claude 3.5 text |
| slop-score, slop-forensics | Lists built by comparing model and human text | Mostly fiction, last updated November 2025 |
| slop-guard | Can fit thresholds to a corpus | I saw no accuracy result for the default rules |
| ai-slop-lint, vale-ai-tells, clearmode, slop-linter, SlopMonster | Fixtures and unit tests | No measurement on real human text beyond small samples |
| FeedHive | none | A list only |

### Test plan (proposal)

The thresholds are my proposals, except where a source is named.

**Texts.** Fix the sample before writing the skill and keep a third unseen.

| Set | Size | From | Licence |
|---|---|---|---|
| H: human | 120 | [SlopBench](https://github.com/pablocaeg/sloptotal/tree/HEAD/tests/eval/slopbench/corpus): Wikinews, Stack Exchange, arXiv abstracts, Gutenberg, the three Liang essay sets. [slopvac corpus](https://github.com/slopvac/slopvac/tree/HEAD/evals/corpus): READMEs, PRs, commits, UI strings, tutorials from before November 2022 | CC BY 2.5, CC BY-SA 4.0, CC0, public domain, MIT; slopvac per record, mostly MIT, Apache-2.0, BSD |
| A: AI | 120 | 80 paired AI texts from SlopBench (repo MIT) and 40 we generate with current Claude, GPT and Gemini, since Claude is nearly absent there | MIT, ours |
| P: pairs | 50 | [GoHumanize](https://huggingface.co/datasets/gohumanize/gohumanize-open-humanizer-dataset) test rows: AI-styled input, human original from US agencies | CC BY 4.0 |

Skip the SlopBench rows marked "research use" (Reddit, Amazon, XSum, ELI5, WritingPrompts) and CC-News. I found no openly licensed human email set.

**Checks.** Compare three versions each time: no skill, a one-line prompt ("remove AI writing patterns"), and our skill. Run each three times.

| # | Question | Metric | Pass |
|---|---|---|---|
| 1 | Are facts kept? | Script: numbers, dates, names, URLs, code and quoted text, before against after | 100% of quotes, URLs and code; at least 99% of numbers and names; none invented |
| 2 | Is meaning kept? | Script for flipped or dropped not, must, may, only. Then two-way entailment (NLI), with a person reading every text below 0.80, the cutoff used in [this benchmark](https://huggingface.co/datasets/wiltodelta/ai-text-humanizer-bench) | 0 flips; at least 95% of texts pass |
| 3 | Is human text left alone? | Share of words changed on set H | Median 2% or less; 90% of texts under 5%; non-native essays no worse than the rest |
| 4 | Do tells drop to a human level? | Rate per 1,000 words for the section 1 tells, against the same genre in H | Within the human middle half for at least 80% of tells; none pushed to zero where people use it |
| 5 | Any new tells? | Sentence-length variation, dash, colon, parenthesis and fragment rates | No measure moves further from the human median |
| 6 | Do people prefer it? | Blind A/B on 30 texts from A, order shuffled, "same" allowed | Rewrite chosen in at least 21 of the 30 (p = 0.02 against chance); "same" counts as not chosen |
| 7 | Is it stable? | Run the skill on its own output | Second run changes under 2% of words |
| 8 | Does each rule earn its place? | Human and AI hit rates per rule | Ban: at most 2% of human texts and at least 3x in AI. Limit: at least 1.5x. Otherwise drop it or move it to plain language |

Use a model judge only to sort texts for a person, never as the pass for check 6. Do not use a detector score as a goal. The scripts for checks 1, 3, 4, 5, 7 and 8 need no model. slopvac's `evals/meaning.py` and `evals/facts.py` (Apache-2.0) are a good base for 1 and 2.

## 6. What to take, what to leave

**Take**
- slopvac: fact and meaning checks, licensed human corpus, planted-defect tests.
- ai-slop-lint: the `--against` idea, which flags numbers, URLs and negations lost in an edit, and naming a fix for each finding.
- sloptrim: rules that only advise and never score, chosen because they mark register.
- slopless: tuning each rule on human text and publishing the bad flags.
- Graphite: per-model lists with ratios. Cite the numbers and recount on our own corpus, because no licence is stated.
- Wikipedia: the ineffective signs and human signs, which most skills skip.

**Leave out**
- One score from 0 to 100 as the goal, which invites synonym swapping.
- Loops that rewrite until the linter is silent (slopless recommends this), given the revision study.
- Total bans on dashes, passives, adverbs or groups of three, sold as AI detection. A house style may still ban dashes; call it house style.
- slop-score's word list for business text, because it is full of fantasy names.

## Notes on the data file

- 895 lines, 35 source names, of which 11 are linters. The three Graphite entries are one study and count as one vote; the same goes for the Wikipedia page and its Style subpage.
- `evidence` is what that source shows for that rule, not what the field knows. Most linter rows are therefore "none". Use the tables in section 1 as the second axis.
- `derived_from` for linters is set per project from its credits, unless the source gives it per rule (slopvac, slop-linter). FeedHive, slop-guard and ai-slop-lint credit no list. ai-slop-lint states that its rules were written independently; the other two are unknown. All three overlap heavily with common lists, so three full votes may be too many.
- Wikipedia feeds at least seven of the 11 linters: vale-ai-tells, slop-linter, slopless, SlopMonster, clearmode, sloptrim (it says "community-documented signs", my inference) and, through vale-ai-tells, slopvac. Agreement between them is mostly one vote.
- Left out: slopvac's ASD-STE100, inclusive-language and docs rules, slop-linter's code-comment rules, vale-ai-tells' commit rules.
- My own counts are not in the file, so they do not add a vote.
