"""Each detector fires on bad text and stays silent on good text."""
import os
import unittest

from corpus_report import measure
from helpers import TESTS, fixture, read_json, rules, undelve

U = undelve()
RULES = {r["id"]: r for r in rules()}
CHECKED = {i: r for i, r in RULES.items() if r.get("detector") and r["verdict"] != "drop"}
FIX = fixture("detectors.json")


def ids(text, enable=()):
    return {f["id"] for f in U.check(text, enable=enable)["findings"]}


class Bans(unittest.TestCase):
    def test_fires_on_bad_and_not_on_better(self):
        for rule_id, rule in CHECKED.items():
            if rule["verdict"] != "ban":
                continue
            with self.subTest(rule_id):
                self.assertIn(rule_id, ids(FIX["bad"].get(rule_id, rule["example"]["bad"])))
                self.assertNotIn(rule_id, ids(rule["example"]["better"]))


    def test_normal_sentences_about_users_and_thinking(self):
        for text in FIX["not_reasoning"]:
            with self.subTest(text):
                self.assertEqual([], U.check(text)["findings"])

    def test_leftover_reasoning(self):
        for text in FIX["reasoning"]:
            with self.subTest(text):
                self.assertIn("reasoning-residue", ids(text))


class Limits(unittest.TestCase):
    def test_fires_on_overuse_and_not_on_better(self):
        for rule_id, rule in CHECKED.items():
            if rule["verdict"] != "limit":
                continue
            with self.subTest(rule_id):
                self.assertIn(rule_id, ids(FIX["overuse"][rule_id]))
                self.assertNotIn(rule_id, ids(rule["example"]["better"]))

    def test_one_use_is_never_a_finding(self):
        for rule_id, rule in CHECKED.items():
            if rule["verdict"] != "limit":
                continue
            for finding in U.check(rule["example"]["bad"])["findings"]:
                if finding["verdict"] == "limit" and finding["id"] != "title-tagline":  # one in the main title counts
                    with self.subTest(rule_id + " / " + finding["id"]):
                        self.assertGreater(finding["count"], finding["allowed"])
                        self.assertGreaterEqual(finding["allowed"], 1)

    def test_allowance_grows_with_length(self):
        short = "Moreover, it rained. Furthermore, it was cold. "
        filler = "We walked to the shop and bought bread for the week. " * 200
        self.assertIn("formal-transitions", ids(short))
        self.assertNotIn("formal-transitions", ids(short + filler))


class Triads(unittest.TestCase):
    def test_one_group_per_paragraph(self):
        for text in FIX["triads"]:
            with self.subTest(text):
                self.assertIn("triad", ids(text))

    def test_what_may_stay(self):
        for text in FIX["not_triads"]:
            with self.subTest(text):
                self.assertNotIn("triad", ids(text))

    def test_the_message_does_not_ask_to_split_a_group(self):
        found = [f for f in U.check(FIX["triads"][0])["findings"] if f["id"] == "triad"]
        self.assertIn("When in doubt, leave the group alone", found[0]["message"])
        self.assertIn("repeats another item or says nothing", found[0]["message"])

    def test_two_in_a_paragraph_of_a_long_text_is_a_hint_and_a_limit_in_full(self):
        text = ("We sell bread, cheese, and fruit. Bring gloves, a lamp, and soup.\n\n"
                + "The road to the hall runs along the river for a mile. " * 40)
        self.assertEqual({"hint"}, {f["verdict"] for f in U.check(text)["findings"] if f["id"] == "triad"})
        self.assertEqual({"limit"}, {f["verdict"] for f in U.check(text, full=True)["findings"] if f["id"] == "triad"})
        crowded = "We sell bread, cheese, and fruit. Bring gloves, a lamp, and soup."
        self.assertEqual({"limit"}, {f["verdict"] for f in U.check(crowded)["findings"] if f["id"] == "triad"})

    def test_only_the_paragraph_with_two_is_listed(self):
        text = ("We sell bread, cheese, and fruit.\n\nThe hall is cold, dark, and damp. Bring gloves, a lamp, and soup.\n\n"
                + "The road to the hall runs along the river for a mile. " * 40)
        lines = {f["line"] for f in U.check(text)["findings"] if f["id"] == "triad"}
        self.assertEqual({3}, lines)


class EmDash(unittest.TestCase):
    def test_a_news_dateline_stays(self):
        for text in FIX["datelines"]:
            with self.subTest(text):
                self.assertNotIn("em-dash", ids(text))
                self.assertIn("em-dash", ids(text + " It rained \u2014 a lot."))
                self.assertNotIn("em-dash", ids("The storm is over.\n\n" + text))

    def test_what_only_looks_like_one(self):
        for text in FIX["not_datelines"]:
            with self.subTest(text):
                self.assertIn("em-dash", ids(text))


class RepeatedPassive(unittest.TestCase):
    def test_repeated(self):
        for text in FIX["repeated_passive"]:
            with self.subTest(text):
                self.assertIn("repeated-passive", ids(text))

    def test_different_or_few(self):
        for text in FIX["not_repeated_passive"]:
            with self.subTest(text):
                self.assertNotIn("repeated-passive", ids(text))


class HouseStyle(unittest.TestCase):
    def test_straight_quotes(self):
        on = ["straight-quotes"]
        found = U.check("It\u2019s \u201cfine\u201d here.\n\nIt's fine.\n\nThat\u2019s all.", enable=on)["findings"]
        self.assertEqual([1, 3 + 2], [f["line"] for f in found])
        self.assertNotIn("curly-quotes", {f["id"] for f in found})
        self.assertNotIn("straight-quotes", ids("It's \"fine\" and `\u201cx\u201d` is code.", enable=on))
        self.assertNotIn("straight-quotes", ids("It\u2019s fine."))

    def test_comma_outside_quotes(self):
        on = ["comma-outside-quotes"]
        for text in FIX["comma_inside"]:
            with self.subTest(text):
                self.assertIn("comma-outside-quotes", ids(text, enable=on))
                self.assertNotIn("comma-outside-quotes", ids(text))
        for text in FIX["comma_belongs"]:
            with self.subTest(text):
                self.assertNotIn("comma-outside-quotes", ids(text, enable=on))


class TitleTagline(unittest.TestCase):
    def test_one_in_the_main_title_is_enough(self):
        for text in FIX["taglines"]:
            with self.subTest(text):
                self.assertIn("title-tagline", ids(text + "\n\nShips use the canal every day."))

    def test_one_in_a_lower_heading_is_not_enough(self):
        text = "# The Panama Canal\n\nShips use it.\n\n## The locks: a staircase for ships\n\nThey lift ships."
        self.assertNotIn("title-tagline", ids(text))
        self.assertIn("title-tagline", ids(text + "\n\n## The lake: a sea in the hills\n\nIt holds fresh water."))

    def test_labels_times_and_titles_of_works_stay(self):
        for title in FIX["not_taglines"]:
            for mark in ("# ", "## "):
                with self.subTest(mark + title):
                    text = "%s%s\n\nThe pump runs at night.\n\n%s%s\n\nThe lid is red." % (mark, title, mark, title)
                    self.assertNotIn("title-tagline", ids(text))


class Optional(unittest.TestCase):
    def test_off_by_default_and_works_when_enabled(self):
        for rule_id, rule in CHECKED.items():
            if rule["verdict"] != "optional" or rule.get("always_on"):
                continue
            bad = FIX["bad"].get(rule_id, rule["example"]["bad"])
            with self.subTest(rule_id):
                off = {f["id"] for f in U.check(bad)["findings"] if f["verdict"] == "optional"}
                self.assertNotIn(rule_id, off)
                self.assertIn(rule_id, ids(bad, enable=[rule_id]))
                self.assertNotIn(rule_id, ids(rule["example"]["better"], enable=[rule_id]))


class Quiet(unittest.TestCase):
    def test_better_examples_hold_no_finding_at_all(self):
        for rule_id, rule in RULES.items():
            if rule_id in FIX["better_holds_tell"]:
                continue
            with self.subTest(rule_id):
                found = [f for f in U.check(rule["example"]["better"])["findings"]
                         if f["verdict"] in ("ban", "limit")]
                self.assertEqual([], found)

    def test_technical_sense_is_left_alone(self):
        for text in FIX["technical"]:
            with self.subTest(text):
                self.assertEqual([], U.check(text + " " + text)["findings"])

    def test_disable(self):
        text = "Certainly! Here is the text. As an AI language model, I cannot check it."
        self.assertIn("cutoff-disclaimer", ids(text))
        left = U.check(text, disable=["cutoff-disclaimer"])["findings"]
        self.assertNotIn("cutoff-disclaimer", {f["id"] for f in left})


class Corpus(unittest.TestCase):
    """The live check needs the corpus: UNDELVE_CORPUS=folder python3 -m unittest."""

    def judge(self, result):
        for rule_id, row in result["rules"].items():
            if row["verdict"] == "ban" and not RULES[rule_id].get("house_style"):
                with self.subTest(rule_id):
                    self.assertLessEqual(row["human_pct"], 2.0)

    def test_recorded_result_covers_every_detector(self):
        recorded = read_json(os.path.join(TESTS, "corpus-results.json"))
        want = {i for i, r in CHECKED.items() if r["verdict"] in ("ban", "limit")}
        self.assertEqual(want, set(recorded["rules"]))
        self.judge(recorded)

    @unittest.skipUnless(os.environ.get("UNDELVE_CORPUS"), "UNDELVE_CORPUS is not set")
    def test_live(self):
        self.judge(measure(os.environ["UNDELVE_CORPUS"]))


class Hints(unittest.TestCase):
    def verdicts(self, text, **options):
        return {f["id"]: f["verdict"] for f in U.check(text, **options)["findings"]}

    def test_curly_quotes_only_when_mixed(self):
        self.assertEqual({"curly-quotes": "hint"}, self.verdicts("It\u2019s late and it's dark."))
        self.assertEqual({}, self.verdicts("It\u2019s late and that\u2019s fine."))
        self.assertEqual({}, self.verdicts("It's late and that's fine."))

    def test_heading_levels(self):
        text = "# Garden\n\nWe grow beans here.\n\n#### Roses\n\nThey bloom in June."
        self.assertEqual("hint", self.verdicts(text).get("heading-levels"))
        self.assertEqual("optional", self.verdicts(text, enable=["heading-levels"]).get("heading-levels"))
        self.assertNotIn("heading-levels", self.verdicts(text.replace("####", "##")))


if __name__ == "__main__":
    unittest.main()
