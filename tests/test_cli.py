"""Commands, exit codes, settings file, speed, and no side effects."""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from helpers import SCRIPT, SKILL, rules, run

BAD = "Experts say the bridge is unsafe."
CLEAN = "The city inspection says the bridge is unsafe."


class Cli(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def file(self, name, content):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as handle:
            handle.write(content if isinstance(content, bytes) else content.encode("utf-8"))
        return path

    def expect(self, code, *args, **options):
        got, out, err = run(*args, cwd=self.dir, **options)
        self.assertNotIn("Traceback", err)
        self.assertEqual(code, got, out + err)
        return out, err

    def test_exit_codes_for_check(self):
        self.expect(1, "check", self.file("bad.md", BAD))
        self.expect(0, "check", self.file("ok.md", CLEAN))
        self.expect(0, "check", self.file("empty.md", ""))
        self.expect(0, "check", self.file("space.md", " \n\n"))
        self.expect(2, "check", os.path.join(self.dir, "missing.md"))
        self.expect(2, "check", self.dir)
        self.expect(2, "check", self.file("latin1.md", "caf\xe9 \xff".encode("latin-1")))
        self.expect(2, "check", self.file("utf16.md", BAD.encode("utf-16")))
        self.expect(2, "check")
        self.expect(2, "nonsense")
        self.expect(2)

    def test_byte_order_mark_is_fine(self):
        self.expect(0, "check", self.file("bom.md", b"\xef\xbb\xbf" + CLEAN.encode()))

    def test_hint_alone_exits_0(self):
        out, _ = self.expect(0, "check", "-", "--json", stdin="It\u2019s late and it's dark.")
        self.assertEqual(["hint"], [f["verdict"] for f in json.loads(out)["findings"]])

    def test_standard_input(self):
        self.expect(1, "check", "-", stdin=BAD)
        self.expect(0, "check", "-", stdin="")
        self.expect(2, "check", "-", stdin=b"\xff\xfe\xfa")
        self.expect(0, "compare", self.file("a.md", CLEAN), "-", stdin=CLEAN)
        self.expect(2, "compare", "-", "-", stdin=CLEAN)

    def test_json_shape(self):
        out, _ = self.expect(1, "check", "-", "--json", stdin=BAD)
        data = json.loads(out)
        self.assertEqual({"findings", "stats"}, set(data))
        self.assertEqual({"id", "verdict", "line", "match", "count", "allowed", "message"},
                         set(data["findings"][0]))
        self.assertEqual({"words", "sentences", "sentence_length_cv"}, set(data["stats"]))

    def test_compare_exit_codes(self):
        a, b = self.file("a.md", "We sold 12."), self.file("b.md", "We sold 13.")
        self.expect(0, "compare", a, a)
        out, _ = self.expect(1, "compare", a, b, "--json")
        self.assertEqual(["12"], json.loads(out)["lost"]["numbers"])
        self.expect(1, "compare", a, b, "--added-only")
        self.expect(2, "compare", a)
        self.expect(2, "compare", a, os.path.join(self.dir, "missing.md"))
        self.expect(0, "compare", self.file("e.md", ""), self.file("f.md", ""))

    def test_enable_and_disable(self):
        text = "Residents must utilize the rear door."
        self.expect(0, "check", "-", stdin=text)
        self.expect(1, "check", "-", "--enable", "plain-words", stdin=text)
        self.expect(1, "check", "-", "--enable", "all-caps,plain-words", stdin=text)
        self.expect(0, "check", "-", "--disable", "vague-attribution", stdin=BAD)
        self.expect(2, "check", "-", "--enable", "no-such-rule", stdin=text)
        _, err = self.expect(0, "check", "-", "--enable", "read-aloud", stdin=text)
        self.assertIn("read-aloud", err)

    def test_settings_file(self):
        self.file(".undelve.json", '{"enable": ["plain-words"], "disable": ["vague-attribution"]}')
        self.expect(0, "check", "-", stdin=BAD)
        self.expect(1, "check", "-", stdin="Residents must utilize the rear door.")
        for wrong in ("{", "[]", '{"enable": "plain-words"}', '{"enable": ["no-such-rule"]}', '{"enable": [1]}'):
            self.file(".undelve.json", wrong)
            self.expect(2, "check", "-", stdin=CLEAN)

    def test_full(self):
        text = "We sell bread, cheese, and fruit. Bring gloves, a lamp, and soup.\n\n" + "The road runs along the river for a mile. " * 45
        out, _ = self.expect(1, "check", "-", "--full", "--json", stdin=text)
        full = {f["id"]: f["verdict"] for f in json.loads(out)["findings"]}
        self.assertEqual("limit", full["triad"])
        out, _ = self.expect(0, "check", "-", "--json", "--disable", "uniform-sentence-length", stdin=text)
        self.assertEqual({"triad": "hint"}, {f["id"]: f["verdict"] for f in json.loads(out)["findings"]})

    def test_settings_in_the_home_folder(self):
        home = tempfile.mkdtemp(dir=self.dir)

        def write(folder, data):
            with open(os.path.join(folder, ".undelve.json"), "w", encoding="utf-8") as handle:
                handle.write(data if isinstance(data, str) else json.dumps(data))

        plain = "Residents must utilize the rear door."
        write(home, {"enable": ["plain-words"], "disable": ["vague-attribution"]})
        self.expect(1, "check", "-", stdin=plain, home=home)
        self.expect(0, "check", "-", stdin=BAD, home=home)
        self.expect(0, "check", "-", stdin=plain)
        write(self.dir, {"disable": ["plain-words"], "enable": ["vague-attribution"]})  # the project wins
        self.expect(0, "check", "-", stdin=plain, home=home)
        self.expect(1, "check", "-", stdin=BAD, home=home)
        self.expect(1, "check", "-", "--enable", "plain-words", stdin=plain, home=home)  # the command line wins over both
        os.remove(os.path.join(self.dir, ".undelve.json"))
        write(home, "{")
        _, err = self.expect(2, "check", "-", stdin=CLEAN, home=home)
        self.assertIn(home, err)
        self.expect(1, "check", "-", stdin=BAD, home=os.path.join(self.dir, "nowhere"))

    def test_the_three_house_style_rules_from_the_home_folder(self):
        home = tempfile.mkdtemp(dir=self.dir)
        with open(os.path.join(home, ".undelve.json"), "w", encoding="utf-8") as handle:
            handle.write('{"enable": ["straight-quotes", "comma-outside-quotes", "italic-names"]}')
        text = "The \u201cRing of Fire,\u201d a zone of quakes, is wide."
        out, err = self.expect(1, "check", "-", "--json", stdin=text, home=home)
        self.assertEqual({"straight-quotes", "comma-outside-quotes"}, {f["id"] for f in json.loads(out)["findings"]})
        self.assertIn("italic-names", err)
        out, _ = self.expect(0, "list", "--unchecked", home=home)
        self.assertIn("italic-names", out)

    def test_list_unchecked(self):
        out, _ = self.expect(0, "list", "--unchecked", "--json")
        listed = {r["id"] for r in json.loads(out)["rules"]}
        want = {r["id"] for r in rules()
                if r["verdict"] in ("ban", "limit") and not r.get("detector")}
        self.assertTrue(want <= listed)
        self.assertEqual({"false-agency", "promotional-language", "em-dash", "summary-ending"}, listed & {r["id"] for r in rules() if r.get("detector")})
        out, _ = self.expect(0, "list", "--unchecked")
        self.assertIn("synonym-cycling", out)
        self.expect(0, "list")

    def test_skill_folder_works_when_copied_alone(self):
        copy = os.path.join(self.dir, "copy")
        shutil.copytree(SKILL, copy)
        script = os.path.join(copy, "scripts", "undelve.py")
        self.expect(1, "check", "-", stdin=BAD, script=script)

    def test_dropped_reason_exits_1(self):
        a = self.file("a.md", "The pump runs at night because spare parts are cheap.")
        b = self.file("b.md", "The pump runs at night.")
        out, _ = self.expect(1, "compare", a, b)
        self.assertIn("because", out)
        self.expect(0, "compare", a, b, "--added-only")

    def test_compare_says_what_it_did_not_check(self):
        a = self.file("a.md", "The pump runs at night because parts are cheap. It cost $12.")
        out, _ = self.expect(0, "compare", a, a)
        self.assertNotIn("No lost or added facts", out)
        for word in ("numbers", "names", "quotes", "links", "not checked", "original"):
            self.assertIn(word, out)
        out, _ = self.expect(0, "compare", a, "-", "--added-only", stdin="The pump runs at night.")
        self.assertIn("No added numbers, names, quotes, links or code found", out)
        self.assertIn("Claims and causes are not checked, so reread them against the source.", out)
        out, _ = self.expect(1, "compare", a, "-", "--added-only", stdin="The pump cost $13.")
        self.assertIn("Claims and causes are not checked", out)
        out, _ = self.expect(0, "compare", a, a, "--json")
        self.assertIn("not checked", json.loads(out)["not_checked"])

    def test_length_is_shown_and_growth_exits_1(self):
        a = self.file("a.md", "The gate is shut.")
        out, _ = self.expect(0, "compare", a, a)
        self.assertIn("4 words before, 4 after", out)
        out, _ = self.expect(1, "compare", a, "-", stdin="The gate is now shut again.")
        self.assertIn("4 words before, 6 after", out)
        self.assertIn("longer", out)
        for option in ("--added-only", "--shorter"):
            out, _ = self.expect(0, "compare", a, "-", option, stdin="The gate is shut, and the gate is shut.")
            self.assertNotIn("words before", out)

    def test_shorter(self):
        a = self.file("a.md", "The pump runs at night because parts are cheap. It cost $12. The lid is red. Tolls may rise.")
        out, _ = self.expect(0, "compare", a, "-", "--shorter", stdin="The pump runs at night. Tolls may rise.")
        cuts = [line for line in out.split("\n") if line.startswith("cut")]
        self.assertEqual(1, len(cuts), out)
        self.assertIn("2 sentences", cuts[0])
        self.assertIn("because", cuts[0])
        self.assertNotIn("The lid is red", out)
        out, _ = self.expect(1, "compare", a, "-", "--shorter", stdin="The pump runs at night. Tolls will rise.")
        self.assertIn("may", out)
        self.expect(2, "compare", a, a, "--shorter", "--added-only")

    def test_internal_error_exits_2_with_one_line(self):
        def broken(change):
            copy = tempfile.mkdtemp(dir=self.dir)
            shutil.copytree(os.path.join(SKILL, "scripts"), os.path.join(copy, "scripts"))
            path = os.path.join(copy, "scripts", "rules.json")
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            os.remove(path)
            if change:
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(change(text))
            return os.path.join(copy, "scripts", "undelve.py")

        cases = {
            "no rules file": None,
            "rules file cut off": lambda text: text[:500],
            "rules file without rules": lambda text: "{}",
            "broken pattern": lambda text: text.replace("contentReference", "(contentReference", 1),
            "unknown detector": lambda text: text.replace('"hidden_characters"', '"no_such_detector"', 1),
        }
        for name, change in cases.items():
            with self.subTest(name):
                script = broken(change)
                for args in (["check", "-"], ["compare", self.file("c.md", CLEAN), "-"]):
                    _, err = self.expect(2, *args, stdin=CLEAN, script=script)
                    self.assertEqual(1, len(err.strip().split("\n")), err)

    def test_speed(self):
        sentence = ("The library in Leeds opened a reading room, and %d people came to see it on the "
                    "first day, although the weather was poor. Experts say it matters \u2014 a lot. ")
        text = "".join(sentence % n + ("\n\n" if n % 4 == 0 else "") for n in range(190))
        self.assertGreater(len(text.split()), 5000)
        path = self.file("long.md", text)
        start = time.time()
        self.expect(1, "check", path)
        check = time.time() - start
        start = time.time()
        self.expect(0, "compare", path, path)
        both = time.time() - start
        self.assertLess(check, 2)
        self.assertLess(both, 2)

    def test_hostile_input_does_not_hang(self):
        for text in ('"' * 20000, "`" * 20000, "[" * 20000, "a, " * 10000, "> " * 9000,
                     "No x. " * 4000, "<" * 20000, "A" * 60000, "- **a:** b\n" * 4000):
            with self.subTest(text[:12]):
                start = time.time()
                code, _, err = run("check", "-", stdin=text)
                self.assertNotIn("Traceback", err)
                self.assertIn(code, (0, 1))
                self.assertLess(time.time() - start, 5)

    def test_hostile_input_does_not_hang_compare(self):
        a = self.file("a.md", CLEAN)
        for text in ("Aa " * 20000, "may " * 20000, "1 2 " * 9000, "a without b " * 4000, '"a ' * 8000):
            with self.subTest(text[:12]):
                start = time.time()
                self.expect(1, "compare", a, "-", stdin=text)
                self.assertLess(time.time() - start, 5)


class NoSideEffects(unittest.TestCase):
    def test_only_local_standard_library_imports(self):
        with open(SCRIPT, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                names.add(node.module.split(".")[0])
        self.assertTrue(names <= {"argparse", "bisect", "collections", "difflib", "json", "os",
                                  "re", "statistics", "sys", "unicodedata"}, names)

    def test_no_network_and_no_writes(self):
        watch = (
            "import sys, runpy, os\n"
            "def hook(event, args):\n"
            "    if event.split('.')[0] in ('socket', 'subprocess', 'urllib', 'ftplib', 'http'):\n"
            "        os.write(2, b'BLOCKED ' + event.encode()); os._exit(9)\n"
            "    if event == 'open' and (set(str(args[1] or 'r')) & set('wax+') or (args[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)):\n"
            "        os.write(2, b'BLOCKED write'); os._exit(9)\n"
            "    if event in ('os.remove', 'os.rename', 'os.mkdir', 'os.system'):\n"
            "        os.write(2, b'BLOCKED ' + event.encode()); os._exit(9)\n"
            "sys.addaudithook(hook)\n"
            "sys.argv = sys.argv[1:]\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')\n"
        )
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.md")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(BAD)
            for args in (["check", path], ["compare", path, path], ["list"]):
                done = subprocess.run([sys.executable, "-c", watch, SCRIPT, *args],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=folder)
                self.assertIn(done.returncode, (0, 1), done.stderr)
            self.assertEqual(["a.md"], os.listdir(folder))


if __name__ == "__main__":
    unittest.main()
