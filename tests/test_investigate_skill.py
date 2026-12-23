"""The /investigate skill, its templates and the example agree, and carry nothing from a real estate."""

import glob
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LABELS = {"FACT", "OBSERVED", "INTERPRETED", "ASSUMPTION", "UNKNOWN"}
REPORT = ["Root cause", "Findings", "Proposals", "Proposed map changes", "Not covered", "Open questions"]
PLAN = ["Question", "Sources", "Not looked at, and why", "Budget"]


def read(*parts):
    with open(os.path.join(ROOT, *parts)) as f:
        return f.read()


def sections(text):
    return re.findall(r"(?m)^## (.+)$", text)


def section(text, title):
    return text.split("## " + title)[1].split("\n## ")[0]


class InvestigateSkill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read(".claude", "skills", "investigate", "SKILL.md")
        cls.plan = read("templates", "investigations", "plan.md")
        cls.report = read("templates", "investigations", "report.md")
        example = glob.glob(os.path.join(ROOT, "examples", "*", "investigations", "*"))
        cls.example = [(read(d, "plan.md"), read(d, "report.md")) for d in example]

    def test_name_and_tools(self):
        front = self.skill.split("---")[1]
        self.assertRegex(front, r"(?m)^name: investigate$")
        tools = re.search(r"(?m)^allowed-tools: (.*)$", front).group(1)
        self.assertNotIn("Agent", tools)

    def test_every_path_it_names_exists(self):
        named = set(re.findall(r"`((?:tools|rules|templates|\.claude)/[^`<> ]+)`", self.skill))
        self.assertIn("tools/alb-logs.py", named)
        self.assertIn("tools/cloudwatch-logs.py", named)
        for path in named:
            self.assertTrue(os.path.exists(os.path.join(ROOT, path)), path)
        for gone in ("/onboard", "rules/terraform.md", "db-dump", "app-logs", "oncall", "Insights query"):
            self.assertNotIn(gone, self.skill)

    def test_access_is_the_harness_own(self):
        self.assertIn("make check TARGET=<target>", self.skill)
        self.assertIn("semantics.md", section(self.skill, "0. Orient"))
        self.assertIn("no AWS MCP server", self.skill)
        self.assertIn("`agentic-ops-<target>[-<env>]-logs`", self.skill)

    def test_no_log_before_yes_and_no_silent_growth(self):
        gate = section(self.skill, "2. Propose the plan, and wait")
        self.assertIn("Read no log before the operator's yes", gate)
        self.assertIn("scope never grows\nsilently", gate)
        self.assertIn("with the time of the yes", gate)
        self.assertIn("Read a log before the plan's yes", section(self.skill, "Must not"))

    def test_map_and_estate_are_not_written(self):
        never = section(self.skill, "Must not")
        self.assertIn("Edit `semantics.md`, `topology.yaml` or `raw/`", never)
        self.assertIn("Write to the estate", never)
        self.assertIn("The\n  operator makes the change", section(self.skill, "4. Write the report"))

    def test_empty_result_needs_its_window(self):
        self.assertIn("An empty result is a finding only with its window", self.skill)
        self.assertIn("An empty result is a finding only with its window", self.report)

    def test_evidence_files_carry_their_command(self):
        self.assertIn("each starting with the exact command that produced it", section(self.skill, "3. Collect"))
        self.assertIn("never copy them into `evidence/`", self.skill)

    def test_lessons_of_the_first_live_run(self):
        collect = section(self.skill, "3. Collect")
        self.assertIn("A pattern is checked outside the window it was seen in", collect)
        self.assertIn("What a role can or cannot read is tried, not recalled", collect)
        report = section(self.skill, "4. Write the report")
        self.assertIn("**The title** says only what the FACTs show", report)
        self.assertIn("never stated as the outcome", report)
        self.assertIn("read the report once for labels only", report)
        self.assertIn("labelled like any other", report)
        self.assertIn("Label, then who or what breaks", self.report)
        self.assertIn("A client is a bystander only after its own schedule is checked", collect)

    def test_title_and_dropped_lines_carry_a_label_slot(self):
        self.assertIn("**Title rests on:**", self.report)
        self.assertLess(self.report.index("**Title rests on:**"), self.report.index("## Root cause"))
        self.assertIn("**Dropped** (FACT, <evidence>", self.report)
        report = section(self.skill, "4. Write the report")
        self.assertIn("`**Title rests on:**`", report)
        self.assertIn("`**Dropped** (<label>, <evidence>)`", report)

    def test_ends_by_asking_for_the_critic(self):
        handover = section(self.skill, "5. Hand over")
        self.assertIn("`/critic <directory>`", handover)
        self.assertIn("*Not yet verified.*", self.skill)
        self.assertTrue(self.report.rstrip().endswith("*Not yet verified.*"))

    def test_templates_have_their_sections_in_order(self):
        self.assertEqual(sections(self.report), REPORT)
        self.assertEqual(sections(self.plan), PLAN)
        for title in REPORT:
            self.assertIn("**" + title + "**", section(self.skill, "4. Write the report"))

    def test_the_example_follows_the_templates(self):
        self.assertTrue(self.example)
        for plan, report in self.example:
            self.assertEqual(sections(plan), PLAN)
            self.assertEqual(sections(report), [s for s in REPORT if s != "Proposed map changes"])
            self.assertIn("Nothing here has been done.", report)
            self.assertIn("Nothing here has been done.", self.report)

    def test_nothing_real_and_only_the_five_labels(self):
        for text in (self.skill, self.plan, self.report):
            self.assertEqual(re.findall(r"\d{12}|arn:aws|\d{4}-\d\d-\d\d", text), [])
            shouted = set(re.findall(r"\b[A-Z]{4,}\b", text)) - {"TARGET", "UTC", "TRUNCATED", "YYYY", "CLAUDE"}
            self.assertLessEqual(shouted, LABELS, shouted)
        self.assertLessEqual(LABELS, set(re.findall(r"\b[A-Z]{4,}\b", self.report)))


if __name__ == "__main__":
    unittest.main()
