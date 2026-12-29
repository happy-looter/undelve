"""Shared paths and small helpers for the tests."""
import atexit
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

TESTS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS)
SKILL = os.path.join(ROOT, "skills", "undelve")
SCRIPT = os.path.join(SKILL, "scripts", "undelve.py")
RULES = os.path.join(ROOT, "rules", "rules.json")
CHOICES = os.path.join(os.path.dirname(ROOT), "undelve-choices.json")

sys.dont_write_bytecode = True
# An empty home folder: the user's own ~/.undelve.json must not change a test.
os.environ["HOME"] = tempfile.mkdtemp(prefix="undelve-home-")
atexit.register(shutil.rmtree, os.environ["HOME"], True)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def undelve():
    return load_module(SCRIPT, "undelve")


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def rules():
    return read_json(RULES)["rules"]


def fixture(name):
    return read_json(os.path.join(TESTS, "fixtures", name))


def run(*args, stdin=None, cwd=None, script=SCRIPT, home=None):
    """Run the checker as a user would. Returns (exit code, stdout, stderr)."""
    if isinstance(stdin, str):
        stdin = stdin.encode("utf-8")
    done = subprocess.run([sys.executable, script, *args], input=stdin or b"",
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd or TESTS,
                          env=dict(os.environ, HOME=home or os.environ["HOME"]))
    return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")
