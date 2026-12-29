# Lane: stop-slop

Source: https://github.com/hardikpandya/stop-slop at commit `8da1f03` (main). All numbers are from the GitHub API on 2026-12-29. Claims are VERIFIED (I opened the source) unless marked UNVERIFIED. Rule data: `data/stop-slop.jsonl`.

PR and issue links follow one form: `https://github.com/hardikpandya/stop-slop/pull/<n>` and `/issues/<n>`.

## Sources

| Source | Stars | Licence | Last push | Why it matters |
|---|---|---|---|---|
| https://github.com/hardikpandya/stop-slop | 19,872 | MIT | 2026-03-17 | The base. No commits for 9 months, 59 open issues and PRs |
| https://github.com/holtskinner/stop-slop-gemini | 2 | MIT | 2026-11-10 | Best rewrite in the fork tree, with registers, a linter and 9 test cases |
| https://github.com/abossard/stop-slop | 2 | MIT | 2026-11-24 | Rebuilt on one 2026 reading study, with a parser-based checker |
| https://github.com/kaliyuga187/stop-slop | 1 | MIT | 2026-05-15 | CI lint and a weekly rule miner. No new rules |
| https://github.com/johnie/stop-slop-se | 1 | MIT | 2026-03-18 | Swedish. The only fork with an `evals.json` (6 prompts, no results) |
| https://github.com/Lekha-Reddy-git-hub/stop-ai-writing-slop | 2 | MIT | 2026-01-14 | Same text as PR #5, so count once |
| https://github.com/Chaosman-One/Stop-Slop-v2 (issue #10, not a fork) | 23 | MIT | 2026-03-22 | Opposite method, without banned lists in context |
| https://github.com/apurvrdx1/tagore (issue #17) | 59 | MIT | 2026-05-28 | Merges this rubric with blader/humanizer. Repo not read, only the issue |
| https://arxiv.org/abs/2610.29162 (Clark, Martin, Mahowald) | - | - | 2026-10-21 | Measures which constructions models overuse |
| https://arxiv.org/abs/2609.15369 (SlopShape) | - | - | v3 | Measures document structure |

Other starred forks with their own commits: Korean (jun0-ds), Japanese (rluisr), Indonesian (mlintangmz2765, same as PR #26), Russian (VyacheslavTeplyakov, API reports no licence), a dating coach (asiffisa, same as PR #6) and a promo video (novruz2403-glitch). None adds English rules.

## 1. Rules

Full list with exact terms is in the data file. The upstream skill has about 30 distinct rules in 1,995 words:

- Phrases: throat-clearing openers, emphasis crutches, business jargon, all adverbs, filler, meta-commentary, false intimacy, telling instead of showing, vague declaratives.
- Structures: binary contrast, negative listing, dramatic fragments, rhetorical setups, false agency, narrator from a distance, passive voice, Wh- starters, triads, self-answered questions, punchy endings, em dashes, staccato, lazy extremes.

PRs and forks add what upstream misses:

| Added rule | Where | Example |
|---|---|---|
| Trailing -ing clause | #8, #52, #66, holtskinner | "highlighting the team's commitment to reliability" -> cut |
| Synonym cycling | #8, #52, #66 | "scheduler / orchestrator / coordinator" for one thing -> one name |
| Vague attribution | #28, #52, #62, #66 | "Studies show" -> name the study or cut. Never invent one |
| Copula avoidance | #8 | "serves as" -> "is" |
| AI vocabulary | #8, #27, #28, #52, #62, holtskinner | "delve", "tapestry", "pivotal". Upstream has none of these |
| Chatbot residue, citation tokens, tracking parameters | #4, #8, #52, holtskinner | "I hope this helps", `oaicite`, `utm_source=chatgpt.com` |
| Colon reveal | #66 | "The best part: it learns." -> "It learns." |
| Trailing "not just X" | #57 | "negotiation leverage, not just a sales tool" -> "negotiation leverage" |
| Punctuation swap is not a fix | #57 | "not X. It's Y." still has the tell |
| Replace dashes by role | #60 | "The rain stopped, the match resumed" is a comma splice. Use a period |
| Document shape | #73 | Opening roadmap, thesis up front, old way vs new way, closing recap |
| Retrieval narration | holtskinner | "After reviewing your recent Gmail threads..." -> state the finding |
| Reading load | abossard | "a community service honor cord" -> "an honor cord for community service" |
| No hard-wrapped lines, plain output | #56, #48 | Line breaks at column 80 show up in Teams and email |

### Rules the sources disagree on

| Rule | Absolute ban | Limited or allowed |
|---|---|---|
| All adverbs | upstream | #16, #52, #62, #66, holtskinner |
| Passive voice | upstream | #8, #22, #52, #53, #62, holtskinner |
| Em dashes | upstream, #57 | #4, #8, #38, #62, #66, holtskinner |
| Triads | upstream, Chaosman-One | #4, #8, #22, #62, holtskinner |
| Wh- starters | upstream | #62, holtskinner (bans clefts only) |
| "You" beats "people" | upstream | #52, #66 |

#52, #62 and holtskinner soften both the adverb and the passive rule. #66 softens adverbs only and keeps "active voice required". No PR or issue argues for either ban.

## 2. Method

- Upstream has one pass: 8 core rules, 12 quick checks, then a self-score on 5 dimensions (revise below 35/50). References load on demand.
- The score has no anchors, so the model grades itself with nothing to compare against. holtskinner adds text for each band and a floor of 6 per dimension. Issue #17 adds Voice, because "mechanics-only scoring lets a piece pass while still being voiceless".
- Modes are edit and audit without rewriting (#15, #22, #52, #66, holtskinner).
- #8, #52 and holtskinner set rule strength by text type.
- holtskinner skips references and the linter for text under about 150 words.
- Chaosman-One claims that a list of banned phrases makes the model use them. It shows no test, and its own SKILL.md still has failure examples marked with a cross. One commenter on #10 had the impression that the positive version for drafting, with the ban list as final filter, worked best.
- #73 and #62 fix content and shape before words.

## 3. Triggering

Upstream description: "Remove AI writing patterns from prose. Use when drafting, editing, or reviewing text to eliminate predictable AI tells."

- `metadata.trigger` is not a standard field, but it was moved there because Claude Desktop rejected it at top level (#2, #3).
- holtskinner adds "Don't use for" cases: code, raw data, legal contracts, verbatim quotes. #16 adds a skip list too.
- Packaging breaks the skill. #46 reports that `npx skills` installs SKILL.md without `references/`, while #35 says it tested the same route and it worked. I tested neither. #65 shows `gh skill install` finds nothing while SKILL.md sits at the repo root. A `skills/<name>/` folder solves both.

## 4. Damage

- **The examples change the meaning.** Example 2 turns "most teams struggle" into "Teams struggle". holtskinner calls this an accuracy bug.
- **The examples cut the logic.** #42 says that "Move faster. Your competition is." loses the "because", and proposes "Move faster, because your competition already is."
- **The examples break the rules.** Example 4 contains an em dash. Six PRs fix it (open: #25, #29, #47, #67; closed: #4, #54) and issue #14 reports it. Example 2 uses "Nobody". Example 5 ends in "learning, not productivity", which is a contrast. #36 objects to "aligned" as plain language.
- **It flattens technical text.** From regular use, #15 says the rules "over-fire and push the rewrite into something flatter than the original".
- **Dash removal creates errors.** In #60, about 69 blind replacements gave about 3 comma splices, in the most prominent sentences.
- **Shorter is not always easier.** abossard says that dropping "that" and stacking nouns makes text slower to read. I infer that upstream's push to cut words can cause this. Nobody tested it.
- **It invites invention.** "Be specific" without a guard makes models add facts. #8 does it in its own examples: "RS256-signed JWTs" and "Q4 revenue was $2.3M" are not in the source text. #52, #62, #66 and #73 forbid this.

## 5. Proof

Neither upstream nor any PR or fork shows a before/after measurement on real output.

| Claim | Status |
|---|---|
| Models put human verbs on things and use rare word sequences more than people do, all 9 frontier models tested | VERIFIED, arXiv 2610.29162. English only, preprint. It did not test whether instructions fix it |
| Structure alone identifies AI blog posts: 97.0 macro-F1, 96.1 after rewording | VERIFIED, arXiv 2609.15369 v3. PR #73 quotes 98.0 and 98.1, right for v1 and v2 |
| Strongest structure signals: restated conclusion (gap 0.650), summary section (0.609), old-vs-new contrast (0.497), thesis before the first section (0.419) | VERIFIED, v3 Table 6. B2B blog posts only |
| PR #73: payoff in the title, numbered lists | Weak. v3 removed the title and list features because they reacted to formatting |
| PR #73: stakes escalation | In v1, gone from v3 |
| PR #8: AI words are "100-1,000x" more frequent | Antislop's abstract says "some slop patterns" exceed 1,000x. Not checked for the words in this list |
| PR #16: score 59 -> 97 | Measures packaging with the author's own tool, not writing |
| PR #38 comment: "v2", 838 lines, `patterns.json`, 0 false hits | Not in the PR. It has one commit, 603 added lines and no such file. By reading, its table parser also skips every table row, so jargon and contrast patterns never load. I did not run it |
| Detectors mislabel non-native writers | VERIFIED at abstract level, arXiv 2304.02819. The 61.3% figure in #62 is UNVERIFIED |

## 6. What it does best and what to leave out

Keep: false agency (issue #64 says another project took it from here), the contrast catalogue, vague declaratives, short size, the final checklist.

Leave out: the bans on all adverbs, all passive voice and all Wh- openers; the unanchored 35/50 score; all five upstream examples unless rewritten.

### Verdict on every open PR (25)

| PR | Verdict | Reason |
|---|---|---|
| #5 | adapt | Take email openers, corrective reveals and transformation chains. "You can't have X without Y" is often a true statement |
| #7 | reject | Promotion for another agent |
| #8 | adapt | Take registers, copula, -ing, synonym cycling, false ranges. Drop examples that invent facts |
| #16 | adapt | Take edge cases and "revert if meaning changes". Drop the safety block written for a scoring tool |
| #20 | reject | Link to a Chinese version. Out of scope, may go in a list of related projects |
| #22 | adapt | Take the technical exceptions and `[keep]`. Drop "simply call the method", a filler use |
| #25 | reject | Right about the bug, but the example needs a rewrite, not a semicolon |
| #26 | reject | Indonesian. Overwrites the English files |
| #29 | reject | Same as #25 |
| #35 | adapt | One-line install is useful, but test that references arrive (#46) |
| #38 | reject | Right idea but broken code, so build a linter from scratch |
| #39 | reject | French, good work but out of scope |
| #43 | reject | Accent on "cliche". Irrelevant to a new repo |
| #47 | adapt | Take the idea: run the skill on its own docs, as a test |
| #48 | adopt | Plain output. Add the no hard wrap line from #56 |
| #49 | reject | Adds one adverb, "cleanly", with no evidence |
| #52 | adapt | Take severity levels, chatbot residue, tokens, no invention. Drop French |
| #57 | adapt | Take "punctuation swap is not a fix" and the trailing "not just X". The absolute dash rule is a style choice (see DECIDE) |
| #58 | reject | Unrelated dashboard |
| #60 | adopt | Dash replacement by role, en dash stays in ranges, re-read after bulk edits |
| #62 | adapt | Take clusters over single words, citation checks, no authorship claims, protection for non-native English. Too soft as the only rule set |
| #66 | adapt | Closest to a better upstream. Take modes, voice, minimum edit, colon reveal. Add registers |
| #67 | reject | Same bug as #25, mixed with fork branding |
| #72 | reject | Student homework |
| #73 | adapt | Take four shape rules that v3 supports. Mark the title, list and stakes rules as unproven |

### Closed PRs (14)

Merged: #1 (split into references), #3 (frontmatter). Useful though closed: #4 (assistant voice, stacked hedges, exceptions), #28 (rewrite instruction per pattern), #53 (academic limits, no rules yet), #65 (folder layout), #40 (removes "aligned"), #45 (plugin manifest). Nothing to take: #6, #37, #41, #54, #74, #76.

### Issues (40: 34 open, 6 closed)

- Rules or complaints, used above or in the data file: #10, #14, #15, #17, #27, #36, #42, #46, #50, #56, #59, #64.
- Packaging and features: #2, #12, #33, #55, #71. Comparison list: #51.
- Other languages: #19, #21, #23, #78. Wanted, and none is English.
- Noise (homework, empty, jokes, promotion): #9, #11, #13, #18, #24, #30, #31, #32, #34, #61, #63, #68, #69, #70, #75, #77, #79, #80. Several people pasted essays to be cleaned, so some visitors take the repo for a service.

## Local copies compared with upstream main

- The skill copy is identical in all 7 files.
- A second copy is installed as the plugin `stop-slop:stop-slop`. It has only SKILL.md, so its links to `references/` go nowhere. Its description has no "use when" text, the original frontmatter sits in the body, and the headings lost their `#` marks.

## Reading depth

- I opened the description, comments and diff of all 39 PRs. I read #1, #6, #26, #39, #58, #74 and the French half of #52 only in part, and of #8 the added lines.
- I opened all 40 issues and all 45 comments, but skimmed long pasted homework.
- I compared all 60 starred forks with upstream on their default branch. 11 have own commits, and two more keep their work on a side branch (tdimino = #8, RajeshKalidandi = #29). The first REST API list had duplicates, so I repeated it with cursors: 1,474 unique forks, the same 60 starred. The API counter says 1,481.
- Forks without stars (1,414) were not compared.
