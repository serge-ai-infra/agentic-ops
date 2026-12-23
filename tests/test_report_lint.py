import contextlib
import importlib.util
import io
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("report_lint", os.path.join(ROOT, "tools", "report-lint.py"))
lint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint)

GOOD = """# The api returned 502 for twenty minutes

**Title rests on:** FACT, finding 1.

**Investigated:** 2026-05-14, 10:00 to 11:00 UTC, with a pause while the
operator chose a source.
**Window:** 09:00 to 10:00 UTC, 2026-05-14.

## Root cause

**UNKNOWN.** The firewall's log is not reachable.

## Findings

### 1. 502 for twenty minutes

**FACT.** 1,204 responses were 502 (`evidence/codes.txt`).

**Failure it causes.** INTERPRETED: users of the api get errors.

| Code | Count |
|---|---|
| 502 | FACT, 1,204 |

```
- not an item
# not a heading
```

## Proposals

Nothing here has been done. FACT: the agent's roles allow no write (`iam/readonly-role.yaml`).

1. **Ask the edge team**: which rule fired. INTERPRETED: it names the cause.

   It is a read only; INTERPRETED, no blast radius.

## Not covered

- **The firewall**: FACT, no access (`plan.md`).
* **The CDN**: FACT, no access.

## Open questions

- ~~Is it every hour?~~ FACT: no, `evidence/times.txt`.
- **Dropped** (FACT, `evidence/codes.txt`): a deploy at the same time.

*Not yet verified.*
"""


def found(text):
    return [n for n, _ in lint.problems(text)]


class ReportLint(unittest.TestCase):
    def test_a_labelled_report_passes(self):
        self.assertEqual(lint.problems(GOOD), [])

    def test_the_template_passes(self):
        with open(os.path.join(ROOT, "templates", "investigations", "report.md")) as f:
            self.assertEqual(lint.problems(f.read()), [])

    def test_each_paragraph_and_item_without_a_label_is_named_with_its_line(self):
        text = GOOD.replace("**Failure it causes.** INTERPRETED: users", "**Failure it causes.** Users") \
            .replace("FACT, no access (`plan.md`)", "no access")
        self.assertEqual(found(text), [19, 40])

    def test_the_fixed_proposals_line_is_a_statement_too(self):
        self.assertEqual(found(GOOD.replace(" FACT: the agent's roles allow no write (`iam/readonly-role.yaml`).", "")), [32])

    def test_every_kind_of_list_item_is_its_own_statement(self):
        self.assertEqual(found(GOOD.replace("* **The CDN**: FACT, no access.", "* **The CDN**: no access.")), [41])
        self.assertEqual(found(GOOD.replace("* **The CDN**: FACT, no access.", "+ **The CDN**: no access.")), [41])
        self.assertEqual(found(GOOD.replace("1. **Ask", "1) **Ask").replace("INTERPRETED: it names", "it names")
                               .replace("INTERPRETED, no blast", "no blast")), [34])

    def test_an_indented_paragraph_belongs_to_its_item(self):
        self.assertEqual(found(GOOD.replace("INTERPRETED: it names", "it names")), [])

    def test_a_label_inside_struck_text_or_code_does_not_count(self):
        self.assertEqual(found(GOOD.replace("~~Is it every hour?~~ FACT: no", "~~FACT: every hour.~~ No")), [45])
        self.assertEqual(found(GOOD.replace("FACT, no access (`plan.md`)", "no access (`FACT`)")), [40])

    def test_table_rows_are_statements_and_code_blocks_are_not(self):
        self.assertEqual(found(GOOD.replace("| 502 | FACT, 1,204 |", "| 502 | 1,204 |")), [23])

    def test_the_line_under_the_title_is_a_labelled_title_rests_on(self):
        self.assertEqual(found(GOOD.replace("**Title rests on:** FACT, finding 1.", "**Title rests on:** finding 1.")), [1])
        moved = GOOD.replace("**Title rests on:** FACT, finding 1.\n\n", "") \
            .replace("## Root cause", "**Title rests on:** FACT, finding 1.\n\n## Root cause")
        self.assertEqual(found(moved)[0], 1)

    def test_a_dropped_hypothesis_carries_its_label_in_the_brackets(self):
        problems = lint.problems(GOOD.replace("**Dropped** (FACT, ", "**Dropped** (see "))
        self.assertIn("dropped hypothesis", problems[0][1])

    def test_only_the_closing_line_and_finished_headers_are_exempt(self):
        self.assertEqual(found(GOOD.replace("*Not yet verified.*", "*Checked by `verification.md`.*")), [])
        self.assertEqual(found(GOOD.replace("*Not yet verified.*", "*The api is fine now.*")), [48])
        glued = GOOD.replace("**Window:** 09:00 to 10:00 UTC, 2026-05-14.",
                             "**Window:** 09:00 to 10:00 UTC, 2026-05-14.\nThe api was down.")
        self.assertEqual(found(glued), [8])

    def test_its_known_limits_are_written_down(self):
        for limit in ("Headings are not checked", "anywhere in the text counts", "one prefix",
                      "first row of a table", "HTML comment", "wraps", "exempt whatever follows",
                      "`~~~` fence"):
            self.assertIn(limit, lint.__doc__)

    def test_the_skill_runs_it_before_handing_over(self):
        with open(os.path.join(ROOT, ".claude", "skills", "investigate", "SKILL.md")) as f:
            self.assertIn("python3 tools/report-lint.py <directory>/report.md", f.read())

    def test_exit_code(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(GOOD.replace("FACT, no access (`plan.md`)", "no access"))
        self.addCleanup(os.unlink, f.name)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(lint.main([f.name]), 1)

    def test_the_example_report_predates_the_linter(self):
        example = os.path.join(ROOT, "examples", "northwind", "investigations", "2026-05-14-api-502")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(lint.main([os.path.join(example, "report.md")]), 1)
        with open(os.path.join(ROOT, "examples", "README.md")) as f:
            self.assertIn("predates `tools/report-lint.py`", f.read())


if __name__ == "__main__":
    unittest.main()
