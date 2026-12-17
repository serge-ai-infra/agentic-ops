"""The /map skill and its template agree with each other and carry nothing from a real estate."""

import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BEGIN, END = "<!-- /map candidates: begin -->", "<!-- /map candidates: end -->"
LABELS = ("FACT", "OBSERVED", "INTERPRETED", "ASSUMPTION", "UNKNOWN")


def read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


class MapSkill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read(".claude", "skills", "map", "SKILL.md")
        cls.template = read("templates", "map", "semantics.md")

    def test_skill_name_is_map(self):
        front = self.skill.split("---")[1]
        self.assertRegex(front, r"(?m)^name: map$")
        self.assertNotIn("/onboard", self.skill)

    def test_semantics_template_has_both_candidate_markers(self):
        self.assertEqual((self.template.count(BEGIN), self.template.count(END)), (1, 1))
        self.assertLess(self.template.index(BEGIN), self.template.index(END))
        between = self.template.split(BEGIN)[1].split(END)[0]
        self.assertEqual(between.strip(), "", "the block ships empty: /map fills it")

    def test_skill_and_template_use_the_same_markers(self):
        self.assertIn(BEGIN, self.skill)
        self.assertIn(END, self.skill)

    def test_template_carries_no_account_id_or_date(self):
        self.assertEqual(re.findall(r"\d{12}", self.template), [])
        self.assertEqual(re.findall(r"\d{4}-\d\d-\d\d", self.template), [])
        self.assertEqual(re.findall(r"arn:aws", self.template + self.skill), [])

    def test_only_the_five_labels(self):
        for text in (self.skill, self.template):
            shouted = set(re.findall(r"\b[A-Z]{4,}\b", text)) - {"TARGET", "YAML"}
            self.assertLessEqual(shouted, set(LABELS), shouted)
        self.assertLessEqual(set(LABELS), set(re.findall(r"\b[A-Z]{4,}\b", self.template)))

    def test_five_candidate_classes(self):
        classes = self.skill.split("## 4. Candidates")[1].split("Confirm both facts")[0]
        self.assertEqual(len(re.findall(r"(?m)^- ", classes)), 5)
        self.assertIn("states a protocol or a port", classes)
        self.assertIn("five classes checked", self.skill)

    def test_evidence_is_cited_by_resource_id(self):
        self.assertEqual(self.skill.count("`<resource id>`, `<field>`"), 2)
        self.assertIn("never by its position", self.skill)

    def test_skill_runs_the_scan_and_forbids_other_access(self):
        self.assertIn("make scan TARGET=<target>", self.skill)
        self.assertIn("make check TARGET=<target>", self.skill)
        self.assertIn("no AWS MCP server", self.skill)
        tools = re.search(r"(?m)^allowed-tools: (.*)$", self.skill).group(1)
        self.assertNotIn("Agent", tools)

    def test_skill_reads_not_answered_and_kinds_not_collected(self):
        scan = self.skill.split("## 3. Scan")[1].split("## 4. Candidates")[0]
        self.assertIn("`not_answered`", scan)
        self.assertIn("`kinds_not_collected`", scan)
        candidates = self.skill.split("## 4. Candidates")[1].split("## 5.")[0]
        self.assertIn("network ACLs\nand functions", candidates)
        self.assertIn("that list is not complete", candidates)
        self.assertIn("not all of\nthem", scan)
        self.assertIn("scanned before these\n  keys existed", scan)
        close = self.skill.split("## 6. Close out")[1].split("## Must not")[0]
        self.assertIn("`not_answered`", close)
        self.assertIn("`kinds_not_collected`", close)


if __name__ == "__main__":
    unittest.main()
