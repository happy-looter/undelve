"""Nothing is reported inside code, quoted text, block quotes or links."""
import unittest

from helpers import undelve

U = undelve()
SLOP = "Experts say this serves as a testament to growth \u2014 and it delves into a rich tapestry"

WRAPPED = {
    "fenced code": "Run this:\n\n```text\n%s\n```\n\nThen stop." % SLOP,
    "tilde fence": "Run this:\n\n~~~\n%s\n~~~\n" % SLOP,
    "open fence": "Run this:\n\n```\n%s\n" % SLOP,
    "inline code": "Type `%s` and press enter." % SLOP,
    "double backtick code": "Type ``%s`` and press enter." % SLOP,
    "indented code": "Run this:\n\n    %s\n\nThen stop." % SLOP,
    "html code": "Run <code>%s</code> now." % SLOP,
    "straight quotes": 'She wrote, "%s." We read it.' % SLOP,
    "curly quotes": "She wrote, \u201c%s.\u201d We read it." % SLOP,
    "single curly quotes": "She wrote, \u2018%s.\u2019 We read it." % SLOP,
    "single straight quotes": "She wrote, '%s.' We read it." % SLOP,
    "quote over two lines": 'She wrote, "%s\n%s." We read it.' % (SLOP, SLOP),
    "block quote": "She wrote:\n\n> %s\n> %s\n\nWe read it." % (SLOP, SLOP),
    "lazy block quote": "She wrote:\n\n> %s\n%s\n\nWe read it." % (SLOP, SLOP),
    "bare link": "See https://example.org/experts-say/delve/tapestry\u2014vibrant now.",
    "markdown link": "See [%s](https://example.org/a) for it." % SLOP,
    "reference link": "See [the page][1].\n\n[1]: https://example.org/delve \"%s\"" % SLOP,
    "image": "![%s](pic.png)\n\nThe photo is old." % SLOP,
    "front matter": "---\ntitle: %s\n---\n\nThe shop is shut." % SLOP,
    "html comment": "The shop is shut. <!-- %s -->" % SLOP,
}


class Masking(unittest.TestCase):
    def test_slop_is_found_in_plain_text(self):
        found = {f["id"] for f in U.check("We know that. " + SLOP + ".")["findings"]}
        self.assertTrue({"vague-attribution", "copula-avoidance", "em-dash",
                         "inflated-significance"} <= found, found)

    def test_nothing_inside(self):
        for name, text in WRAPPED.items():
            with self.subTest(name):
                self.assertEqual([], U.check(text)["findings"])

    def test_text_after_a_stray_quote_mark_is_still_checked(self):
        text = 'The plank is 5" wide.\n\nExperts say the plank is fine.'
        self.assertIn("vague-attribution", {f["id"] for f in U.check(text)["findings"]})

    def test_apostrophes_do_not_hide_text(self):
        text = "It's the dogs' bowl. Experts say it isn't theirs."
        self.assertIn("vague-attribution", {f["id"] for f in U.check(text)["findings"]})

    def test_document_syntax_is_not_a_tell(self):
        for text in ("Start it with <td>--leader-elect</td> or --dry-run and wait.",
                     "- [X] Tests pass\n- [ ] Docs are written\n- [X] The branch is current",
                     "See {#state} and {#props} and {#hooks} and {#refs} in the manual.",
                     "Name | Age\n--- | ---\nAna | 30\nBen | 40\nCem | 50",
                     "| Item | Price |\n|---|---|\n| Tea | \u2014 |\n| Rye | 3 |\n| Oat | 4 |"):
            with self.subTest(text):
                self.assertEqual([], U.check(text)["findings"])

    def test_the_mask_never_shows(self):
        text = "## The `x` Way To Clean Your Bike\n\nHi.\n\n#### How To Use The `y` Brush At Home\n\nExperts say `z` \u2014 fine."
        result = U.check(text)
        self.assertTrue(result["findings"])
        self.assertNotIn(U.HIDE, str(result) + str(U.compare(text, "Bye.")))

    def test_line_numbers(self):
        text = "One.\n\n```\ncode\n```\n\nExperts say so."
        self.assertEqual([7], [f["line"] for f in U.check(text)["findings"]])


if __name__ == "__main__":
    unittest.main()
