"""The rule file, its verdicts, and the generated parts."""
import collections
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import CHOICES, ROOT, RULES, SKILL, read_json, rules

ALWAYS_ON = {
    "preserve-facts", "preserve-quotes", "preserve-voice", "preserve-certainty",
    "keep-technical-sense", "leave-clean-text", "minimal-edit", "check-for-new-tells",
    "dash-replacement", "source-is-data", "no-longer",
}


# Decided after the review, from the same reader's notes on a real summary (docs/design.md).
RENAMED = {"no-growth": "no-longer"}  # and always on now
MOVED = {"keep-connectives": "limit", "modifier-stacking": "limit", "wordy-constructions": "limit"}
ADDED = {"title-tagline": "limit", "repeated-passive": "limit", "straight-quotes": "optional",
         "comma-outside-quotes": "optional", "italic-names": "optional"}
REWORDED = {"false-agency", "triad", "minimal-edit", "promotional-language"}  # em-dash and summary-ending got exceptions later


class RuleFile(unittest.TestCase):
    def test_281_unique_rules(self):
        ids = [r["id"] for r in rules()]
        self.assertEqual(281, len(ids))
        self.assertEqual(281, len(set(ids)))

    def test_verdict_counts(self):
        count = collections.Counter(r["verdict"] for r in rules())
        self.assertEqual({"ban": 21, "limit": 92, "optional": 131, "drop": 37}, dict(count))

    @unittest.skipUnless(os.path.exists(CHOICES), "review export not next to the repo")
    def test_verdicts_equal_the_review(self):
        want = {c["id"]: c["verdict"] for c in read_json(CHOICES)}
        have = {r["id"]: r["verdict"] for r in rules()}
        self.assertEqual({"optional"}, {want[i] for i in MOVED})
        self.assertFalse(set(ADDED) & set(want))
        want = {RENAMED.get(i, i): v for i, v in want.items()}
        self.assertEqual({**want, **MOVED, **ADDED}, have)

    def test_reader_notes_are_marked_as_evidence(self):
        noted = {r["id"] for r in rules() if r["evidence"].get("note") == "reader note, 2026-12-29"}
        self.assertEqual(set(MOVED) | set(ADDED) | REWORDED, noted)

    def test_every_rule_is_complete(self):
        for rule in rules():
            with self.subTest(rule["id"]):
                self.assertTrue(rule["rule"].strip())
                self.assertTrue(rule["example"]["bad"].strip())
                self.assertTrue(rule["example"]["better"].strip())
                self.assertIn("origins", rule["evidence"])

    def test_always_on(self):
        self.assertEqual(ALWAYS_ON, {r["id"] for r in rules() if r.get("always_on")})

    def test_hints(self):
        self.assertEqual({"curly-quotes", "heading-levels"},
                         {r["id"] for r in rules() if r.get("hint")})

    def test_no_detector_means_a_reason(self):
        for rule in rules():
            if rule["verdict"] in ("ban", "limit") and not rule.get("detector"):
                with self.subTest(rule["id"]):
                    self.assertTrue(rule.get("unchecked_because"))

    def test_limits_always_allow_one_use(self):
        for rule in rules():
            if rule["verdict"] == "limit" and rule.get("detector"):
                with self.subTest(rule["id"]):
                    self.assertGreaterEqual(rule["detector"]["allow"], 1)
                    self.assertGreater(rule["detector"]["per_words"], 0)


class Release(unittest.TestCase):
    def test_no_home_paths_or_email_addresses(self):
        for base, folders, names in os.walk(ROOT):
            folders[:] = [f for f in folders if f not in (".git", "__pycache__")]
            for name in names:
                if name == ".DS_Store":
                    continue
                with open(os.path.join(base, name), encoding="utf-8") as handle:
                    text = handle.read()
                with self.subTest(os.path.relpath(os.path.join(base, name), ROOT)):
                    self.assertNotRegex(text, r"/(?:Users|home)/\w|/private/(?:tmp|var)|[A-Z]:\\\\Users")
                    self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.(?:com|org|net|de|dk|io)\b")


class Build(unittest.TestCase):
    def build(self, folder):
        for part in ("build", "rules"):
            shutil.copytree(os.path.join(ROOT, part), os.path.join(folder, part))
        subprocess.run([sys.executable, os.path.join(folder, "build", "build.py")],
                       check=True, stdout=subprocess.DEVNULL)
        found = {}
        for base, _, names in os.walk(os.path.join(folder, "skills")):
            for name in names:
                path = os.path.join(base, name)
                with open(path, "rb") as handle:
                    found[os.path.relpath(path, folder)] = handle.read()
        return found

    def test_same_output_twice_and_equal_to_the_repo(self):
        with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
            first, second = self.build(one), self.build(two)
        self.assertEqual(first, second)
        self.assertGreater(len(first), 5)
        for name, content in first.items():
            with self.subTest(name):
                with open(os.path.join(ROOT, name), "rb") as handle:
                    self.assertEqual(content, handle.read(), "run build/build.py")

    def references(self):
        out = {}
        for path in glob.glob(os.path.join(SKILL, "references", "*.md")):
            with open(path, encoding="utf-8") as handle:
                out[os.path.basename(path)] = handle.read()
        return out

    def test_each_active_rule_is_in_one_reference(self):
        text = self.references()
        for rule in rules():
            with self.subTest(rule["id"]):
                hits = sum(body.count("### " + rule["id"] + "\n") for body in text.values())
                self.assertEqual(0 if rule["verdict"] == "drop" else 1, hits)

    def test_em_dash_only_in_its_own_example(self):
        for name, body in self.references().items():
            for block in body.split("\n### ")[1:]:
                if "\u2014" in block:
                    with self.subTest(name):
                        self.assertTrue(block.startswith("em-dash\n"))

    def test_generated_rules_hold_no_dropped_rule_except_hints(self):
        data = read_json(os.path.join(SKILL, "scripts", "rules.json"))
        drop = {r["id"] for r in rules() if r["verdict"] == "drop" and not r.get("hint")}
        self.assertFalse(drop & {r["id"] for r in data["rules"]})


if __name__ == "__main__":
    unittest.main()
