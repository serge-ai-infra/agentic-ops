"""examples/northwind: what the files say is what the commands in them print."""
import gzip
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(ROOT, "examples", "northwind")
CASE = os.path.join(EXAMPLE, "investigations", "2026-05-14-api-502")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def example_files():
    """Every file of the example, except verifications a reader adds by running the critic again."""
    for base, dirs, names in os.walk(os.path.join(ROOT, "examples")):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in names:
            if not name.startswith(".") and not re.fullmatch(r"verification-\d+\.md", name):
                yield os.path.join(base, name)


class Example(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.logs = self.make("cache/northwind")

    def make(self, where):
        subprocess.run([sys.executable, os.path.join(EXAMPLE, "make-logs.py"), where],
                       cwd=self.tmp, check=True, stdout=subprocess.DEVNULL)
        return os.path.join(self.tmp, where)

    def generated(self, top):
        out = {}
        for base, _, names in os.walk(top):
            for name in names:
                with open(os.path.join(base, name), "rb") as f:
                    out[os.path.relpath(os.path.join(base, name), top)] = f.read()
        return out

    def test_evidence_commands_print_what_the_files_hold(self):
        ran = 0
        for name in sorted(os.listdir(os.path.join(CASE, "evidence"))):
            head, _, rest = read(os.path.join(CASE, "evidence", name)).partition("\n# $ ")
            if not rest:
                self.assertEqual(name, "kernel-oom.txt")  # the one that cannot be re-run
                continue
            command, _, body = rest.partition("\n")
            done = subprocess.run(["sh", "-c", command], cwd=self.tmp, stdout=subprocess.PIPE, check=True)
            self.assertEqual(done.stdout.decode(), body, name)
            ran += 1
        self.assertEqual(ran, 3)

    def test_generated_logs_are_the_same_every_time(self):
        first, again = self.generated(self.logs), self.generated(self.make("again"))
        self.assertEqual(len(first), 14)
        self.assertEqual(first, again)

    def test_every_example_file_says_it_is_fictional(self):
        files = list(example_files())
        self.assertGreaterEqual(len(files), 8)
        for path in files:
            self.assertIn("fictional", "\n".join(read(path).split("\n")[:5]).lower(), path)

    def test_only_placeholder_values_are_used(self):
        texts = {path: read(path) for path in example_files()}
        for name, data in self.generated(self.logs).items():
            texts[name] = (gzip.decompress(data) if name.endswith(".gz") else data).decode()
        for path, text in texts.items():
            self.assertLessEqual(set(re.findall(r"\b\d{4}-\d{2}-\d{2}(?!\d)", text)), {"2026-05-14"}, path)
            for address in re.findall(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])", text):
                self.assertTrue(address.startswith("192.0.2."), "%s: %s" % (path, address))
            for domain in re.findall(r"\b(?:[a-z0-9-]+\.)+(?:com|net|org|io|dev|internal|local)\b", text):
                if domain != "docs.aws.amazon.com":  # public documentation the critic cites
                    self.assertTrue(domain == "example.com" or domain.endswith(".example.com"),
                                    "%s: %s" % (path, domain))
            for number in re.findall(r"(?<!\d)\d{12}(?!\d)", text):
                self.assertIn(number, ("123456789012", "0" * 12), path)

    def test_links_in_the_walkthrough_exist(self):
        links = set(re.findall(r"\]\(([^)#]+)\)", read(os.path.join(ROOT, "examples", "README.md"))))
        linked = {os.path.normpath(os.path.join(ROOT, "examples", link)) for link in links}
        for path in linked:
            self.assertTrue(os.path.isfile(path), path)
        self.assertEqual({p for p in example_files() if p.startswith(CASE)} - linked, set())

    def test_numbers_in_the_walkthrough_match_the_evidence(self):
        text = read(os.path.join(ROOT, "examples", "README.md"))
        evidence = "\n".join(read(os.path.join(CASE, "evidence", n))
                             for n in sorted(os.listdir(os.path.join(CASE, "evidence"))))
        blocks = re.findall(r"```text\n(.*?)```", text, re.S)
        self.assertEqual(len(blocks), 2)
        for block in blocks:
            self.assertIn(block, evidence)
        by_minute, by_target = ([int(n) for n in found] for found in (
            re.findall(r"\t(\d+)$", blocks[0], re.M), re.findall(r"^(\d+)\t", blocks[1], re.M)))
        self.assertEqual(sum(by_minute), sum(by_target))
        self.assertIn("%d of the %d requests" % (by_target[0], sum(by_target)), text.replace("\n", " "))
        for time in re.findall(r"\b\d\d:\d\d:\d\d\b", text):
            self.assertIn("T" + time + "+0000 northwind-api-a kernel", evidence)
