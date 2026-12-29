"""The script that counts how much an edit changed."""
import os
import tempfile
import unittest

from measure_edits import measure


class Measure(unittest.TestCase):
    def test_groups_changes_and_length(self):
        with tempfile.TemporaryDirectory() as before, tempfile.TemporaryDirectory() as after:
            for folder, texts in ((before, ("It\u2019s an old red gate.", "The gate is shut.")),
                                  (after, ("It's an old red gate.", "The door is shut now."))):
                for name, text in zip(("01.md", "02.md"), texts):
                    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
                        handle.write(text)
            result = measure(before, after, {"01.md": "human", "02.md": "ai"})
        self.assertEqual((0, 0), result["human"]["01.md"])
        self.assertEqual((0.4, 0.2), tuple(round(x, 3) for x in result["ai"]["02.md"]))


if __name__ == "__main__":
    unittest.main()
