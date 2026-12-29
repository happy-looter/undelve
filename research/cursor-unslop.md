# Lane: cursor-unslop

Checked 2026-12-29. Everything is VERIFIED (source opened) unless marked UNVERIFIED.

## Sources

| Source | Stars | Licence | Last push | Role |
|---|---|---|---|---|
| [cursor/plugins](https://github.com/cursor/plugins) at `572c1166` | 28,499 (whole repo, not the skill) | API reports none at the root. [pstack/LICENSE](https://github.com/cursor/plugins/blob/main/pstack/LICENSE) is MIT (Lauren Tan), [cursor-team-kit/LICENSE](https://github.com/cursor/plugins/blob/main/cursor-team-kit/LICENSE) is MIT (Cursor) | 2026-12-29 | unslop, technical-writing, teach, bro, no-prose, deslop |
| [glaforge/deslopify](https://github.com/glaforge/deslopify) | 49 | None. Do not copy text | 2026-03-08 | Upstream of the locally installed skill |
| [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop) | 19,872 | MIT | 2026-03-17 | Comparison only (other lane owns it) |
| [blader/humanizer](https://github.com/blader/humanizer) | 85,464 | MIT | 2026-12-28 | Origin of most unslop rules |
| [tropes.fyi](https://tropes.fyi/tropes-md) | n/a | No licence found on the home page | n/a | Origin of deslopify's list |

## Lineage (matters for vote counting)

- **unslop is mostly a condensed humanizer.** 24 of the 31 rules in unslop's [first version](https://github.com/cursor/plugins/blob/24bd6eb895d63a6e76fabfea2cb344384d177d79/pstack/skills/unslop/SKILL.md) (2026-05-22) match humanizer rules in the same order, with the same names ("Copula avoidance", "Synonym cycling", "False ranges") and the same examples. The "Adding soul" section repeats humanizer lines nearly word for word, such as "agents churning away at 3am" and "Perfect structure feels algorithmic". humanizer had this text by [2026-05-19](https://github.com/blader/humanizer/blob/62a3810/SKILL.md). unslop never credits it, while humanizer credits [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing).
- Of the 28 rules live today, 19 come from humanizer. Nine are unslop's own: 14 (colon) and 26 to 33. humanizer already had a passive-voice rule, so 29 may be derived too.
- **deslopify is one copied file.** Its style guide says "Source: tropes.fyi", and the skill adds only a four-step workflow, so it is a tropes.fyi vote.
- All `cursor/plugins (...)` entries in the data file come from one repo and mostly one author, so count them as one vote per rule.

## 1. Rules

The full list is in `data/cursor-unslop.jsonl` (132 lines). These are the useful rules that stop-slop's SKILL.md lacks:

| Rule | Example from the source |
|---|---|
| 13, second half: no parentheses as a dash replacement | v1 reason: it "just trades one tell for another" |
| 14: no mid-sentence colon | "If you're coming from traditional automation: instead of registering event handlers, you describe conditions" |
| 16: a bold label may not restate its line; a bold lead-in with new detail is fine | Bad: "**Performance:** Performance improved...". Fine: "**Schema in TypeScript.** Tables live in one file." |
| 26: tech metaphor nouns | "Wedge in" becomes "add" |
| 27: mechanism over feeling | "the database stays close at hand" becomes "`.toSQL()` returns the exact string sent to the database" |
| 27: swap test | Cut a sentence that could appear unchanged in another project's docs |
| 32: mannered prose | "A dial worth turning" becomes "a parameter worth varying" |
| 33: over-compression | "Parser rejects bad date → exit 2, no write" becomes "The parser rejects a bad date, exits with code 2, and writes nothing." |

Overlapping skills in the same repo:

- [technical-writing](https://github.com/cursor/plugins/blob/main/pstack/skills/technical-writing/SKILL.md): sentence caps (about 20 words for instructions, 25 for the rest), "this" may not point at a whole clause, opinion only in explanation. It has an escape hatch: "When a rule makes a sentence worse, fix the sentence another way or leave it alone."
- [teach](https://github.com/cursor/plugins/blob/main/pstack/skills/teach/SKILL.md): bans framing labels ("the key insight"), importance flags ("this is the tricky part"), mirror sentences and tidy closers ("it all falls out"). It protects real hedges: "its hedges are findings, not style".
- [poteto-mode](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/SKILL.md), line 104: each claim gets its evidence or a label (measured, inferred, guess).
- [deslop](https://github.com/cursor/plugins/blob/main/cursor-team-kit/skills/deslop/SKILL.md): cleans code, not prose, so it is not in the data file. Useful as a boundary and a naming warning.
- [bro](https://github.com/cursor/plugins/blob/main/pstack/skills/bro/SKILL.md): one instruction, "State it more simply and concisely, like one human talking to another." A cheap baseline for our tests.

### unslop against stop-slop SKILL.md

"Refs" means the match is only in stop-slop's `references/` files.

| unslop rule | stop-slop SKILL.md | Verdict |
|---|---|---|
| 3 trailing -ing phrases | none | only here |
| 5 vague attributions | none (refs: "It is believed that") | only here |
| 7 AI vocabulary | none (refs share only "landscape") | only here |
| 8 serves as, boasts | none | only here |
| 9 not just X, but Y | rule 2, check "not X, it's Y" | in both |
| 10 no forced threes | rule 6 "Two items beat three" | contradicts: natural number here, prefer two there |
| 11 one name per thing | none | only here |
| 12 false ranges | none | only here |
| 13 em dashes | rule 6, em dash check | in both; en dashes and parentheses only here |
| 14 mid-sentence colon | none | only here |
| 15 boldface | none | only here |
| 16 restating bold label | none | only here |
| 17 sentence case headings | none | only here |
| 18 emojis | none | only here |
| 19 straight quotes | none | only here |
| 20 chatbot phrases | none | only here |
| 22 praise openers | none | only here |
| 23 filler | rule 1 | in both |
| 24 one hedge at most | rule 7 "Skip softening" (refs: "no hedges") | contradicts: one hedge is allowed here |
| 25 generic conclusions | rule 4 vague declaratives, partly | in both, different angle |
| 26 metaphor nouns | none (refs: other jargon) | only here |
| 27 mechanism or number, swap test | rule 4 "Be specific" | in both; swap test only here |
| 28 one idea per sentence | rule 6 "Vary rhythm" | contradicts in effect: splitting makes the short, even sentences stop-slop bans |
| 29 active voice, passive if the actor is unknown | rule 3 "No passive constructions" | contradicts on the exception |
| 30 adverbs: cut or use a stronger verb | rule 1 "all adverbs" | in both, stricter there |
| 31 plain word | none (refs: jargon table) | only here |
| 32 mannered prose, aphorisms | rule 8 "Cut quotables", rule 3 false agency | in both |
| 33 no over-compression | rule 2 "dramatic fragmentation", partly | in both; arrows and dropped articles only here |

Of the 28 rules, 16 are only here, 8 are in both and 4 contradict.

| Only in stop-slop SKILL.md | Note |
|---|---|
| Throat-clearing ("here's what/this/that") | unslop 23 covers filler, not this form |
| Negative listing, rhetorical setups | "Not a X... Not a Y... A Z." |
| False agency for all things | unslop 32 covers only personified code |
| Every sentence needs a human subject | **Contradicts unslop's own examples**: "the compiler validates queries" has no human subject |
| Lazy extremes (every, always, never) | |
| Put the reader in the room, "You" beats "People" | |
| Vary rhythm, end paragraphs differently | unslop had this until 2026-09-07 |
| Trust readers | |
| No Wh- sentence openers | Likely to over-edit |
| Meta-joiners ("The rest of this essay...") | |
| 1 to 10 score on five dimensions, revise below 35/50 | unslop has no score |

## 2. Method

- Today it has one instruction, "Scan for the patterns below, then rewrite", plus 28 one-line rules, but no second pass, score or output format.
- It started with four steps, including "Add soul" and a self-audit ("What makes this obviously AI generated?").
- Rule numbers are stable ids that other skills cite, and a removed rule leaves a gap. Worth copying.
- It keeps shrinking, from 936 words in May to 394 now.

| Commit | Date | Change to unslop |
|---|---|---|
| [24bd6eb8](https://github.com/cursor/plugins/commit/24bd6eb895d63a6e76fabfea2cb344384d177d79) | 2026-05-22 | First version, 31 rules, "Adding soul", self-audit |
| [ba7781cc](https://github.com/cursor/plugins/pull/102) | 2026-05-29 | Adds "gold-plating" |
| [99559f2f](https://github.com/cursor/plugins/pull/187) | 2026-08-02 | Plainer rule names, more metaphor nouns, swap test |
| [73f8be48](https://github.com/cursor/plugins/pull/300) | 2026-09-01 | `disable-model-invocation: true`, no reason given |
| [e8d856f0](https://github.com/cursor/plugins/pull/329) | 2026-09-07 | Drops soul and rules 1, 2, 4, 6, 21. Adds 32 and 33 |
| [70b2dc8b](https://github.com/cursor/plugins/pull/414) | 2026-09-22 | Drops the self-audit |
| [00b14f1d](https://github.com/cursor/plugins/pull/538) | 2026-10-10 | Wording only |
| [bc697d0a](https://github.com/cursor/plugins/pull/572) | 2026-10-11 | Drops "Must always apply." from the description |
| [2f87c854](https://github.com/cursor/plugins/pull/1249) | 2026-11-16 | One line per rule. Most before/after examples go |

## 3. Triggering

- Now: `Cut AI tells from any writing.` with `disable-model-invocation: true`. It runs on `/unslop`, or when another skill reads the file.
- The old text "Must always apply." made agents run it on sight of the description ([#234](https://github.com/cursor/plugins/pull/234)). Agents follow a command in a description.
- Adding the flag while keeping that sentence confused users ([#308](https://github.com/cursor/plugins/issues/308)). Two PRs to remove it closed unmerged ([#379](https://github.com/cursor/plugins/pull/379), [#396](https://github.com/cursor/plugins/pull/396)), and users still ask for automatic use ([#1318](https://github.com/cursor/plugins/issues/1318)).
- The flag also hides the skill from the agent's list and blocks the Skill tool, so other skills need its file path ([#527](https://github.com/cursor/plugins/issues/527), fixed for one hub in [#577](https://github.com/cursor/plugins/pull/577)).
- The best trigger wording was never merged ([#146](https://github.com/cursor/plugins/pull/146), closed): 'Use when the user says "unslop", "sounds like AI", "humanize this"', plus a "Not for" clause.
- Seven pstack skills besides poteto-mode name unslop as their prose step: technical-writing, show-me-your-work, blast-radius, recall, teach, automate-me and poteto-help (which only points to it).
- deslopify triggers on "deslopify, naturalize, or remove AI tropes" and tells the model to read the full style guide every time.

## 4. Damage

- **Lost facts and literal terms.** [#1551](https://github.com/cursor/plugins/pull/1551), current unslop on three drafts, 5 runs each, Sonnet. It lost "attack surface", "test harness", the reason unsigned requests are rejected and the author's emoji in 5 of 5. With three added lines, all were kept in 5 of 5. The author closed it 12 hours later unreviewed, so main still has the fault.
- **The fix may freeze false certainty.** There, 2 of 5 runs on main noted a fix was untested, and 0 of 5 did with the patch. The author says 5 runs are too few to tell.
- **Choppy prose.** [#331](https://github.com/cursor/plugins/pull/331) replaced 224 semicolons with periods and says "a few sentences read choppier than before".
- **Replacement tells.** Rules 13 and 33 exist because removing dashes brings parentheses, and trimming brings fragments and arrows.
- **Flat voice.** I found no complaint. The voice section was cut because it held no instruction, not because it was shown to do harm.
- **Self-contradiction.** The first version bans adverbs and metaphors, then asks for "some mess". The two halves come from different sources.

## 5. Proof

| Claim | Evidence | Weight |
|---|---|---|
| unslop loses facts and literal terms | #1551, 30 outputs | Small but direct. One model, drafts written by Claude, tested terms are also the rule's examples |
| Codex overuses "canonical" | [#399](https://github.com/cursor/plugins/pull/399): 2.22 per 10,000 words against 0.158 in human developer text, about 14 times. Banning it cut unwanted uses from 7 to 0 in 12 texts per tool per version | Best corpus evidence in this lane. Different subjects and years, as the author says |
| Cuts to unslop changed no required behaviour | [#329](https://github.com/cursor/plugins/pull/329): before and after evals with hard gates and a blinded judge | Data not published. Gates checked steps and dashes, not prose quality |
| Self-audit is not needed on Opus 5.5 | [#414](https://github.com/cursor/plugins/pull/414): internal eval, "small cross-check" on one other model | Data not published. Do not generalise to other models |
| Claim labels work | [#341](https://github.com/cursor/plugins/pull/341): 5 of 5 replies with labels, 0 of 5 without | About reports, not prose style |

- Neither unslop nor deslopify has a test suite.
- [slack-prompt-shape.test.ts](https://github.com/cursor/plugins/blob/main/orchestrate/skills/orchestrate/scripts/__tests__/slack-prompt-shape.test.ts) is a small CI check for banned phrases and em dashes, with an allowlist for files that quote them as examples. A repo about slop needs that allowlist.
- [no-prose](https://github.com/cursor/plugins/blob/main/pstack/skills/no-prose/SKILL.md) describes a blinded test for each rule: set the prune rule first, three runs per condition, judge from another vendor. It is a good test template, but I found no published result.

## 6. What to take and what to leave

Take:
- Rules 26, 27 and 33, the parentheses half of 13, and stable rule ids.
- All three lines from #1551, plus teach's "hedges are findings".
- technical-writing's escape hatch.
- tropes.fyi's status tags. The [current file](https://tropes.fyi/tropes-md) lists 49 tropes, each tagged consistent, rising, new or fading. deslopify's copy has 34 and no tags. Tropes now marked fading include "delve" and friends, false ranges, "serves as" and trailing -ing phrases. New ones include premise stacking, preamble, compulsive counting and self-echo. One author judged those tags.

Leave out:
- "Let some mess in" and forced opinions, which ask the model to invent a voice.
- A total colon ban, and "watermark" (#448).
- The bare one-line form without examples. #1249 dropped the examples and no published eval covers that.
- deslopify's text (no licence). Go to tropes.fyi and ask there.

## Issues and PRs

I downloaded all 1,593 issues and PRs plus 667 of 673 issue comments and filtered them locally, because the search API was rate-limited. Terms: `unslop`, `deslop`, `slop`, `prose`, `technical-writing`, `em dash`, `AI writing`, `humaniz`, `writing`. I also checked the changed files of all 1,379 PRs for unslop, deslop, technical-writing and no-prose paths.

- 161 matches: 155 by text, 6 only by changed files (300, 537, 1143, 1190, 1468, 1518).
- Read: 55 with body, a few very long ones cut (34 of those with all comments), 5 opening section only, 101 only the text around the match. The 101 use the term in passing.
- glaforge/deslopify: 0 issues, 0 PRs.

### Open items about prose rules or triggering

| # | What | Verdict |
|---|---|---|
| [399](https://github.com/cursor/plugins/pull/399) | Add "canonical" to rule 26 | **Adopt** as limit, keep literal uses such as canonical URL |
| [630](https://github.com/cursor/plugins/issues/630) | "rather than" contrasts, "Let me..." updates | **Adapt** using the wording of closed #639: only cut when the comparison adds nothing. Keep process narration as a chat rule |
| [1234](https://github.com/cursor/plugins/pull/1234) | Broader dash ban, no underscores, no `---` | **Adapt**: keep only "no horizontal rules between sections". Rule 13 covers the dashes, and underscore emphasis is normal Markdown |
| [226](https://github.com/cursor/plugins/pull/226) | "Typo": en dashes to em dashes | **Reject**. It is no typo and would drop the en dash ban |
| [477](https://github.com/cursor/plugins/pull/477) | Missing "that" in technical-writing | **Reject**. That sentence is gone from main |
| [749](https://github.com/cursor/plugins/pull/749) | Test a how-to by having a fresh agent build from it | **Reject** here, a good doc test but not about slop |
| [107](https://github.com/cursor/plugins/issues/107) | Writing plugins; Chinese tells differ | **Reject** for our English scope. Pointer: pencil20388-eng/stop-slop-zh (UNVERIFIED) |
| [1318](https://github.com/cursor/plugins/issues/1318) | Let users opt in to automatic use | **Adapt**: ship an on-demand skill and document a one-line opt-in |
| [392](https://github.com/cursor/plugins/pull/392) | Descriptions must match how a skill is invoked | **Adopt** as a rule for our frontmatter |
| [537](https://github.com/cursor/plugins/pull/537) | `agents/openai.yaml` with `allow_implicit_invocation: false` | **Adapt** if we support Codex; Codex ignores the Claude flag, per #734 comments |
| [1379](https://github.com/cursor/plugins/pull/1379) | recall without unslop; confidence labels | **Reject** the change. Shows that skills depending on other skills cause friction |
| [994](https://github.com/cursor/plugins/pull/994) | Ellora: review loop against a voice profile | **Reject**. Hosted service, not reviewed. Idea noted: voice from the user's own samples |
| [546](https://github.com/cursor/plugins/issues/546) | Vietnamese law text with `/unslop` | **Reject**. A misplaced prompt |

### Open items about code or UI slop

| # | Verdict |
|---|---|
| [371](https://github.com/cursor/plugins/pull/371), [853](https://github.com/cursor/plugins/pull/853), [1012](https://github.com/cursor/plugins/issues/1012), [1153](https://github.com/cursor/plugins/pull/1153), [1160](https://github.com/cursor/plugins/issues/1160) | **Reject** the content (code cleanup). Lesson: a skill that calls another plugin's skill fails silently when it is missing, so ours must stand alone |
| [862](https://github.com/cursor/plugins/pull/862), [864](https://github.com/cursor/plugins/issues/864), [1242](https://github.com/cursor/plugins/pull/1242) | **Reject**. Code cleanup or routing |
| [984](https://github.com/cursor/plugins/issues/984), [985](https://github.com/cursor/plugins/pull/985), [217](https://github.com/cursor/plugins/pull/217), [732](https://github.com/cursor/plugins/pull/732) | **Reject**. UI design or general plugin |

### Other open matches, rejected as out of scope

The term appears in passing, or the PR copies the skills to another tool without changing a prose rule: 1518, 1517, 1513, 1504, 1468, 1447, 1441, 1416, 1376, 1343, 1334, 1233, 1173, 1146, 1143, 1052, 894, 870, 860, 846, 839, 783, 780, 734, 688, 682, 652, 640, 601, 593, 592, 476, 455, 377, 359, 326, 250, 195, 173, 141.

### Closed without merge, still useful

| # | Verdict |
|---|---|
| [1551](https://github.com/cursor/plugins/pull/1551) literal terms, author's emoji, facts survive | **Adopt** all three |
| [639](https://github.com/cursor/plugins/pull/639) empty contrasts, action-only updates | **Adopt** the "keep comparisons that explain a real choice" wording |
| [176](https://github.com/cursor/plugins/pull/176) "load-bearing", "gate" | **Adapt** as limit with a literal exemption. Evidence is one person's joke at work |
| [146](https://github.com/cursor/plugins/pull/146) trigger description | **Adapt** |
| [448](https://github.com/cursor/plugins/pull/448) "watermark" | **Reject**, too narrow |

## Not checked

- 101 matches were read only around the match.
- PRs with more than 100 changed files were checked on the first 100 paths.
- Inline review comments were read for 10 core PRs only.
- The Wikipedia page and the licence of tropes.fyi beyond its home page.
- The evals behind #329 and #414 are not public.
