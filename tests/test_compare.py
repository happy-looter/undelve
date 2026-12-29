"""compare catches changed facts and stays quiet on harmless edits."""
import unittest

from helpers import undelve

U = undelve()

BASE = (
    "The city opened the Harbour Bridge on 12 March 2019. It cost $4.2 million and carries "
    "18,000 cars a day, against 11,500 on the old bridge. Engineer Priya Nair said, "
    "\"We built it to last eighty years.\" Tolls may rise in 2026 if repair costs go up. "
    "The ferry company Nordlink sold two boats and kept three. "
    "The old crossing, which the ferries had served since the harbour was dug, stays open for walkers and bicycles during the summer. Ana Ruiz won 14 seats and "
    "Tom Beck won 9. The council did not approve the second tunnel. "
    "Drivers must buy a pass before Friday. Use of the pass probably fell in June. "
    "About 40 percent of drivers use a pass. "
    "Details are at https://example.org/bridge and in `config.yaml`."
)

# name, old text, new text, where the change must be reported
PLANTED = [
    ("number", "18,000", "19,000", "numbers"),
    ("number dropped", "carries 18,000 cars a day", "carries many cars a day", "numbers"),
    ("decimal", "$4.2 million", "$4.3 million", "numbers"),
    ("magnitude", "$4.2 million", "$4.2 billion", "numbers"),
    ("currency", "$4.2 million", "\u20ac4.2 million", "numbers"),
    ("spelled number", "sold two boats", "sold four boats", "numbers"),
    ("percent", "About 40 percent", "About 45 percent", "numbers"),
    ("unit lost", "About 40 percent of drivers", "About 40 drivers", "numbers"),
    ("day", "12 March 2019", "13 March 2019", "numbers"),
    ("month", "12 March 2019", "12 May 2019", "numbers"),
    ("year", "12 March 2019", "12 March 2018", "numbers"),
    ("year dropped", "12 March 2019", "12 March", "numbers"),
    ("surname", "Priya Nair", "Priya Nayar", "names"),
    ("name dropped", "Engineer Priya Nair said", "The engineer said", "names"),
    ("company", "Nordlink", "Northlink", "names"),
    ("name at sentence start", "Ana Ruiz won", "Ada Ruiz won", "names"),
    ("weekday", "before Friday", "before Monday", "names"),
    ("place", "Harbour Bridge", "Garden Bridge", "names"),
    ("quote reworded", "We built it to last eighty years", "We made it to last eighty years", "quotes"),
    ("quote dropped", "said, \"We built it to last eighty years.\"", "said it will last.", "quotes"),
    ("quote marks removed", "\"We built it to last eighty years.\"", "we built it to last eighty years.", "quotes"),
    ("link", "example.org/bridge", "example.org/bridges", "links"),
    ("link dropped", "Details are at https://example.org/bridge and in", "Details are in", "links"),
    ("code", "`config.yaml`", "`config.yml`", "code"),
    ("may dropped", "Tolls may rise", "Tolls rise", "certainty"),
    ("may to will", "Tolls may rise", "Tolls will rise", "certainty"),
    ("probably dropped", "probably fell", "fell", "certainty"),
    ("about dropped", "About 40 percent", "40 percent", "certainty"),
    ("must to should", "must buy", "should buy", "certainty"),
    ("not dropped", "did not approve", "did approve", "certainty"),
    ("not dropped, verb changed", "did not approve", "approved", "certainty"),
    ("swapped figures", "18,000 cars a day, against 11,500", "11,500 cars a day, against 18,000", "swapped"),
    ("swapped results", "Ana Ruiz won 14 seats and Tom Beck won 9", "Ana Ruiz won 9 seats and Tom Beck won 14", "swapped"),
    ("swapped small figures", "sold two boats and kept three", "sold three boats and kept two", "swapped"),
    ("swapped figures, reworded", "carries 18,000 cars a day, against 11,500 on the old bridge", "carries 11,500 cars each day, while the old bridge had 18,000", "swapped"),
    ("swapped results, reworded", "Ana Ruiz won 14 seats and Tom Beck won 9", "Tom Beck took 14 seats, while Ana Ruiz took 9", "swapped"),
    ("swapped names", "Ana Ruiz won 14 seats and Tom Beck won 9", "Tom Beck won 14 seats and Ana Ruiz won 9", "swapped"),
]

HARMLESS = [
    ("active voice", "The council did not approve the second tunnel.", "The second tunnel was not approved by the council."),
    ("percent sign", "About 40 percent", "About 40%"),
    ("about to roughly", "About 40 percent", "Roughly 40 percent"),
    ("may to might", "Tolls may rise", "Tolls might rise"),
    ("may moved", "Tolls may rise in 2026 if repair costs go up.", "If repair costs go up, tolls may rise in 2026."),
    ("date order", "12 March 2019", "March 12, 2019"),
    ("iso date", "12 March 2019", "2019-03-12"),
    ("digits for words", "sold two boats and kept three", "sold 2 boats and kept 3"),
    ("no thousands comma", "18,000 cars", "18000 cars"),
    ("curly quotes", "\"We built it to last eighty years.\"", "\u201cWe built it to last eighty years.\u201d"),
    ("quote first", "Engineer Priya Nair said, \"We built it to last eighty years.\"", "\"We built it to last eighty years,\" said engineer Priya Nair."),
    ("must to has to", "Drivers must buy", "Drivers have to buy"),
    ("contraction", "did not approve", "didn't approve"),
    ("verb changed", "carries 18,000 cars a day", "handles 18,000 cars a day"),
    ("two sentences", "It cost $4.2 million and carries", "It cost $4.2 million. It carries"),
    ("figures in another order", "sold two boats and kept three", "kept three boats and sold two"),
    ("results in another order", "Ana Ruiz won 14 seats and Tom Beck won 9", "Tom Beck won 9 seats and Ana Ruiz won 14"),
    ("figures moved", "carries 18,000 cars a day, against 11,500 on the old bridge", "carries 18,000 cars a day; the old bridge carried 11,500"),
    ("filler cut", "Details are at", "You can find details at"),
]

# text for dropped sentences, reasons, conditions and exceptions
MANUAL = (
    "The pump runs at night because spare parts are cheap. Drain the tank if it freezes. "
    "The alarm rings unless someone holds the key. Every valve is steel except the red one. "
    "The hose fits both pumps, although the seal is thin. Only a trained worker may open the lid. "
    "We painted the shed since the wood was rotten. The spare filter lies on the top shelf. "
    "Workers wash the filter every week, so the water stays clear. "
    "The gauge shows the pressure in the left pipe."
)

DROPPED = [
    ("reason", " because spare parts are cheap", "", "because"),
    ("condition", " if it freezes", "", "if"),
    ("exception, unless", " unless someone holds the key", "", "unless"),
    ("exception, except", " except the red one", "", "except"),
    ("concession", ", although the seal is thin", "", "although"),
    ("only", "Only a trained worker", "A trained worker", "Only"),
    ("since as a reason", " since the wood was rotten", "", "since"),
    ("whole sentence", "The spare filter lies on the top shelf. ", "", "The spare filter lies on the top shelf."),
    ("last sentence", " The gauge shows the pressure in the left pipe.", "", "The gauge shows the pressure in the left pipe."),
    ("sentence that shares words with another", "Workers wash the filter every week, so the water stays clear. ", "",
     "Workers wash the filter every week, so the water stays clear."),
]

KEPT = [
    ("because to since", "because spare parts", "since spare parts"),
    ("because to so", "The pump runs at night because spare parts are cheap.", "Spare parts are cheap, so the pump runs at night."),
    ("if moved", "Drain the tank if it freezes.", "If the tank freezes, drain it."),
    ("although to but", ", although the seal is thin", ", but the seal is thin"),
    ("unless to if not", "unless someone holds the key", "if nobody holds the key"),
    ("except to apart from", "except the red one", "apart from the red one"),
    ("two sentences joined", "Drain the tank if it freezes. The alarm rings", "Drain the tank if it freezes, and the alarm rings"),
    ("one sentence split", "Workers wash the filter every week, so the water stays clear.", "Workers wash the filter every week. That is why the water stays clear."),
    ("passive to active", "Every valve is steel", "All valves are steel"),
]

EMPTY = {"numbers": [], "names": [], "quotes": [], "links": [], "code": []}


def places(result):
    found = set()
    for side in ("lost", "added"):
        found |= {key for key, items in result[side].items() if items}
    if any(result["swapped"].values()):
        found.add("swapped")
    if result["certainty"]:
        found.add("certainty")
    if any(result["dropped"].values()):
        found.add("dropped")
    return found


class Compare(unittest.TestCase):
    def test_planted_changes_are_caught(self):
        self.assertGreaterEqual(len(PLANTED), 20)
        for name, old, new, where in PLANTED:
            with self.subTest(name):
                self.assertIn(old, BASE)
                self.assertIn(where, places(U.compare(BASE, BASE.replace(old, new, 1))))

    def test_identical_text_is_silent(self):
        result = U.compare(BASE, BASE)
        words = result.pop("length")
        self.assertEqual(words["before"], words["after"])
        self.assertFalse(words["longer"])
        self.assertEqual({"lost": EMPTY, "added": EMPTY, "swapped": {"numbers": [], "names": []},
                          "certainty": [], "dropped": {"sentences": [], "connectives": []}, "new_tells": []}, result)

    def test_dropped_sentences_and_connectives(self):
        for name, old, new, want in DROPPED:
            with self.subTest(name):
                self.assertIn(old, MANUAL)
                dropped = U.compare(MANUAL, MANUAL.replace(old, new, 1))["dropped"]
                self.assertEqual([want], dropped["sentences"] + [w for c in dropped["connectives"] for w in c["lost"]])

    def test_reworded_connectives_are_kept(self):
        for name, old, new in KEPT:
            with self.subTest(name):
                self.assertIn(old, MANUAL)
                result = U.compare(MANUAL, MANUAL.replace(old, new, 1))
                self.assertEqual({"sentences": [], "connectives": []}, result["dropped"])

    def test_a_repeated_point_and_chat_residue_may_go(self):
        before = "Certainly! The lift is out of order. Put differently, the lift is out of order now. I hope this helps!"
        self.assertEqual(set(), places(U.compare(before, "The lift is out of order.")))

    def test_dropped_is_not_used_for_a_summary(self):
        result = U.compare(MANUAL, "The pump runs at night.", added_only=True)
        self.assertEqual({"sentences": [], "connectives": []}, result["dropped"])

    def test_harmless_rewordings_are_silent(self):
        for name, old, new in HARMLESS:
            with self.subTest(name):
                self.assertIn(old, BASE)
                result = U.compare(BASE, BASE.replace(old, new, 1))
                self.assertEqual(set(), places(result), result)
                self.assertEqual([], result["new_tells"])

    def test_sentence_order_may_change(self):
        parts = BASE.split(". ")
        moved = ". ".join(parts[:-1][::-1]) + ". " + parts[-1]
        self.assertEqual(set(), places(U.compare(BASE, moved)))

    def test_cutting_slop_is_silent(self):
        before = ("Certainly! Moreover, the bakery stands as a testament to patience. Ultimately, "
                  "it sells rye bread, and it could potentially open on Sundays.")
        after = "The bakery sells rye bread and could open on Sundays."
        result = U.compare(before, after)
        self.assertEqual(set(), places(result), result)

    def test_heading_case_is_not_a_name(self):
        result = U.compare("## How To Clean Your Bike\n\nUse soap.", "## How to clean your bike\n\nUse soap.")
        self.assertEqual(set(), places(result), result)

    def test_a_command_is_not_a_name(self):
        result = U.compare("Drain it before noon. Descale the pump twice.", "You must drain nothing.")
        self.assertEqual([], result["lost"]["names"])

    def test_new_tells(self):
        before = "The hut \u2014 our last hope \u2014 was full. We slept outside."
        dash = U.compare(before, "The hut - our last hope - was full. We slept outside.")
        self.assertIn("dash-replacement", {t["id"] for t in dash["new_tells"]})
        slop = U.compare("The hut was full.", "The hut stands as a testament to its fame.")
        self.assertIn("copula-avoidance", {t["id"] for t in slop["new_tells"]})
        rhythm = U.compare(
            "The hut was full when we came. We slept outside, under the old pine by the river, "
            "with two blankets. Cold. Tom lit a fire and cooked rice. Nobody slept much that "
            "night because of the wind and the owls in the tree above us. We left at six.",
            "The hut was full when we came. We slept outside by the river. Tom lit a fire and "
            "cooked rice. The wind kept us all awake. The owls sat in the tree. We left the "
            "place at six.")
        self.assertIn("check-for-new-tells", {t["id"] for t in rhythm["new_tells"]})


class AddedOnly(unittest.TestCase):
    def test_good_summary_is_silent(self):
        summary = ("The Harbour Bridge opened in March 2019 and cost $4.2 million. It carries 18,000 "
                   "cars a day. Tolls may rise in 2026.")
        result = U.compare(BASE, summary, added_only=True)
        self.assertEqual(set(), places(result), result)

    def test_invented_facts_in_a_summary(self):
        summary = ("The Harbour Bridge opened in April 2019 and cost $4.2 million. Mayor Olsen said it "
                   "\"changed the city\". It carries 21,000 cars a day. Tolls will rise in 2026.")
        result = U.compare(BASE, summary, added_only=True)
        self.assertEqual(EMPTY, result["lost"])
        self.assertEqual({"April", "21,000"}, set(result["added"]["numbers"]))
        self.assertEqual(["Olsen"], result["added"]["names"])
        self.assertEqual(["changed the city"], result["added"]["quotes"])
        self.assertEqual(1, len(result["certainty"]))

    def test_abbreviation_of_a_name_in_the_source_is_not_new(self):
        source = "The World Health Organization met in Geneva. Germany paid for it."
        result = U.compare(source, "The WHO met in Geneva at German expense.", added_only=True)
        self.assertEqual(set(), places(result), result)


# (source, summary): the same place or people in another form, or a plain word in front
NOT_NEW = [
    ("Spaniards planned a canal in 1513. The survey came from Spain.", "The Spanish planned a canal in 1513."),
    ("He spoke of Chinese control.", "He spoke of control by China."),
    ("The French engineers left.", "Engineers from France left, and one Frenchman stayed."),
    ("Dutch ships came first.", "Ships from the Netherlands came first."),
    ("The Swiss firm paid.", "The firm from Switzerland paid."),
    ("Workers from Poland arrived.", "Polish workers arrived, and the Poles stayed."),
    ("The Bavarians objected.", "Bavaria objected."),
    ("Trade with Peru grew.", "Peruvian trade grew."),
    ("The Danes and the Finnish crew met.", "Denmark and Finland sent crews."),
    ("Americans built it.", "America built it."),
    ("The Turkish fleet left.", "The fleet from Turkey left."),
    ("The canal passed to Panama in 1999.", "## Handover to Panama\n\nThe canal passed to Panama in 1999."),
    ("People were angry after the vote.", "Resentment grew after the vote."),
    ("The lake loses water.", "## Drainage\n\nThe lake loses water."),
    ("The lake loses water.", "Outflow lowers the lake."),
    ("The two sides signed in May 1977.", "Reversion began with the signing in May 1977."),
]

# a summary sentence with a name that the source does not hold
NEW_NAMES = [
    ("Olsen signed the treaty.", "Olsen"),
    ("Kowalski won the vote in 1977.", "Kowalski"),
    ("## Rotterdam and the canal\n\nShips from Rotterdam use the canal.", "Rotterdam"),
    ("Zuma, the mayor, opened the canal.", "Zuma"),
    ("Siemens's engineers built the canal.", "Siemens"),
    ("The canal was built by Bechtel.", "Bechtel"),
    ("Marta Kim ran the canal.", "Marta"),
    ("Volvo and Panama signed the treaty.", "Volvo"),
    ("The Portuguese fleet used the canal.", "Portuguese"),
    ("Iceland is a member of the treaty.", "Iceland"),
    ("Panama asked the IMF for money.", "IMF"),
    ("Johnston ran the canal.", "Johnston"),
    ("Juliane ran the canal with Panama.", "Juliane"),
    ("Panama hired Julian for the canal.", "Julian"),
    ("Austria used the canal.", "Austria"),
]
NAMES_SOURCE = ("Panama ran the canal, and Johnson and Julia signed the treaty in 1977. Ships from Australia use it. "
                "The mayor opened the vote. A member paid money to the engineers and to the fleet.")


class Names(unittest.TestCase):
    def test_forms_of_one_place_and_plain_words_are_not_new(self):
        for source, summary in NOT_NEW:
            with self.subTest(summary):
                self.assertEqual([], U.compare(source, summary, added_only=True)["added"]["names"])
                self.assertEqual([], U.compare(source, summary)["added"]["names"])

    def test_new_names_are_caught(self):
        for summary, name in NEW_NAMES:
            with self.subTest(summary):
                self.assertIn(name, U.compare(NAMES_SOURCE, summary, added_only=True)["added"]["names"])

    def test_names_with_an_apostrophe_are_not_lost_from_the_same_text(self):
        for text in ("Then Olsen'd left the U.S. with O\u2019Brien's boat.", "We met Kim'll and Lee've on the way to D'Arcy's."):
            with self.subTest(text):
                self.assertEqual(set(), places(U.compare(text, text)))

    def test_a_number_is_shown_without_the_next_word(self):
        result = U.compare("It paid $5.3 million at auction and 14 seats.", "It paid at auction.")
        self.assertEqual(["$5.3 million", "14"], result["lost"]["numbers"])


SHORT = ("The pump runs at night because spare parts are cheap. Workers must wash the filter by hand. "
         "Tolls may rise in 2026. The gauge shows 40 bar on the left and 60 bar on the right.")


class Hedges(unittest.TestCase):
    def test_a_word_that_is_no_hedge(self):
        for before, after in [
            ("Bakers were thinking about a guild as early as 1420.", "Bakers were thinking of a guild as early as 1420."),
            ("Panama denied both claims.", "Panama denied both statements."),
            ("The crowd condemned the treaty almost at once.", "The crowd condemned the treaty."),
        ]:
            with self.subTest(before):
                self.assertEqual([], U.compare(before, after)["certainty"])

    def test_a_hedge_that_went_with_its_clause(self):
        source = ("The bakery closed in 1902 after reportedly losing $90 million. "
                  "A foreign company ran two ports near the canal, but it did not control the canal itself.")
        summary = "The bakery closed in 1902. A foreign company ran two ports near the canal."
        for options in ({"added_only": True}, {"shorter": True}):
            with self.subTest(str(options)):
                self.assertEqual([], U.compare(source, summary, **options)["certainty"])

    def test_a_hedge_whose_claim_stayed(self):
        source = "The bakery reportedly spent $90 million on the ovens in 1902. The council did not approve the port."
        for summary, lost in [("The bakery spent $90 million on the ovens.", "reportedly"),
                              ("The council approved the port.", "not")]:
            for options in ({"added_only": True}, {"shorter": True}):
                with self.subTest(summary + str(options)):
                    self.assertEqual([[lost]], [c["lost"] for c in U.compare(source, summary, **options)["certainty"]])


class Length(unittest.TestCase):
    def test_growth_is_a_finding(self):
        result = U.compare("The gate is shut.", "The gate is now shut again.")
        self.assertEqual({"before": 4, "after": 6, "longer": True}, result["length"])
        self.assertTrue(U.any_difference(result))
        self.assertFalse(U.compare("The gate is shut.", "The gate is now shut again.", disable=["no-longer"])["length"]["longer"])

    def test_equal_or_shorter_is_not(self):
        for after in ("The gate is shut.", "The gate was shut.", "The gate shut.", "The **gate** is shut."):
            with self.subTest(after):
                self.assertFalse(U.compare("The gate is shut.", after)["length"]["longer"])

    def test_a_dash_that_becomes_a_comma_does_not_count(self):
        result = U.compare("The hut \u2014 our last hope \u2014 was full.", "The hut, our last hope, was full.")
        self.assertEqual({"before": 7, "after": 7, "longer": False}, result["length"])

    def test_not_for_a_summary_or_a_cut(self):
        for options in ({"added_only": True}, {"shorter": True}):
            with self.subTest(str(options)):
                result = U.compare("The gate is shut.", "The gate is shut, and the gate is shut.", **options)
                self.assertNotIn("length", result)
                self.assertFalse(U.any_difference(result))


class Shorter(unittest.TestCase):
    def test_cuts_become_counts(self):
        result = U.compare(SHORT, "The pump runs at night. Tolls may rise in 2026.", shorter=True)
        self.assertEqual({"sentences": 2, "connectives": 1, "numbers": 2, "names": 0, "quotes": 0, "links": 0, "code": 0},
                         result["cuts"])
        self.assertEqual(EMPTY, result["lost"])
        self.assertEqual({"sentences": [], "connectives": []}, result["dropped"])
        self.assertFalse(U.any_difference(result))

    def test_real_faults_are_still_listed(self):
        for old, new, where in [("may rise", "will rise", "certainty"), ("must wash", "wash", "certainty"),
                                ("2026", "2027", "numbers"), ("40 bar on the left and 60", "60 bar on the left and 40", "swapped"),
                                ("Workers must", "Olsen and his workers must", "names")]:
            with self.subTest(new):
                short = SHORT.replace(old, new).replace(" because spare parts are cheap", "")
                result = U.compare(SHORT, short, shorter=True)
                self.assertIn(where, places(result))
                self.assertTrue(U.any_difference(result))


if __name__ == "__main__":
    unittest.main()
