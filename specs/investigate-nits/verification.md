**Verdict:** DOES NOT SURVIVE
Worst finding: F1, L2's known-limits test does not fail when the `*Checked by ...*` entry is deleted, which Expected result 2 requires.

Corrections: the L2 test needs a phrase that is unique to the `*Checked by ...*` entry, and the README paragraph sits inside "The critic" section rather than after its text; L1, the tests, the hook and the invariants hold.

Scope: `git diff` (`examples/README.md`, `templates/investigations/report.md`, `tests/test_report_lint.py`) and untracked `specs/investigate-nits/` (`spec.md`, `checklist.md`). `specs/port-terraform-rule/` is excluded as unrelated. No AWS calls were made and nothing under `source/` was read.

## Findings

### F1 (FAIL): deleting one known-limits entry does not fail the test

FACT: the asserted phrase "`*Checked by ...*`" (`tests/test_report_lint.py:119`) occurs twice in the docstring of `tools/report-lint.py`:

```
11:lines, and the closing line (`*Not yet verified.*`, or `*Checked by ...*`).
32:- `*Checked by ...*` as the last line is exempt whatever follows "by".
```

FACT: the check was done by hand in a scratch copy outside the repo (rsync without `.git` and `source/`, deleted afterwards). Each of the seven "Known limits" entries was removed in turn, and each time `test_report_lint.ReportLint.test_its_known_limits_are_written_down` was run with `/usr/bin/python3`:

```
7 entries
FAILED | - Headings are not checked: ...
FAILED | - A label word anywhere in the text counts: ...
FAILED | - one prefix exempts a paragraph: ...
FAILED | - The first row of a table is taken for its header, ...
passed | - `*Checked by ...*` as the last line is exempt whatever fol...
FAILED | - `#3` at the start of a line is read as a heading; a `~~~` ...
FAILED | - False alarms: a `**Title rests on:**` line that wraps, ...
```

Failure scenario (INTERPRETED, rests on the two facts above): someone deletes the `*Checked by ...*` limit from the docstring, and `make test` stays green. This contradicts Expected result 2 ("Deleting any one entry from the docstring makes `make test` fail") and checklist item 4.

### F2 (deviation from Expected result 3): the paragraph is inside the section, not after its text

FACT: the new paragraph is at `examples/README.md:85-87`. The section "## The critic" runs from line 56 to line 92 (`## Check it yourself`), and its last paragraph, "And it says what it could not check ..." (lines 89-90), comes after the new one. Expected result 3 says "in one paragraph after 'The critic' section's text".

INTERPRETED: in the original, the "it" of "And it says what it could not check" referred to the verification, the subject of the section. It now directly follows a paragraph whose subject is the report and the linter, so a reader can take "it" to mean the report or the linter. The content requirements are met (see the Docs item); this placement is the only deviation. It is recorded against Expected result 3, not as a separate checklist FAIL.

### Notes (not FAILs)

- INTERPRETED: the template's FACT cites the role templates in this repo. In a report, it is a claim about the roles deployed in the account. `rules/evidence.md` ("Configured is not effective") would ask for the deployed policy, and a role deployed by the account's admin could differ from the file. The spec's Risks discuss a related gap (other ways around the roles), not this one.
- FACT: the Expected result says the template lint "prints nothing". In fact stdout is empty, but stderr carries `report-lint: 0 statement(s) without a label`, and the exit code is 0. That line comes from `tools/report-lint.py:142`, which is unchanged by this diff. This is a wording point in the spec, not a defect in the change.

## Checklist

Tests
- PASS: the template's Proposals section contains "Nothing here has been done. FACT: the agent's roles allow no write" and cites both IAM files (`templates/investigations/report.md:38-39`).
- PASS: the FACT re-derives. `iam/readonly-role.yaml` allows only Describe/List/Get-class reads (Sid `Describe`: `ec2:Describe*` ... `cloudformation:DescribeStacks`, with no write action). `iam/logs-role.yaml` has `DenyEveryOtherAction` with `NotAction` set to `logs:FilterLogEvents`, `logs:GetLogEvents`, `s3:GetObject` and `s3:ListBucket`.
- PASS: the GOOD sample uses the same wording (`tests/test_report_lint.py:44`) and cites only `iam/readonly-role.yaml`. The old sample was shortened the same way, and `test_the_fixed_proposals_line_is_a_statement_too` (line 82) was updated to match.
- FAIL: "removing any one entry from the docstring fails it" does not hold for the `*Checked by ...*` entry (F1).
- PASS: `test_the_example_report_predates_the_linter` exists (`tests/test_report_lint.py:134-139`). It asserts `lint.main(...)` == 1 on the example report and the phrase "predates `tools/report-lint.py`" in `examples/README.md`.
- PASS: `make test` gives `Ran 241 tests ... OK`. `/usr/bin/python3 -m unittest discover -s tests` (Python 3.9.6) gives `Ran 241 tests ... OK`.

Live
- PASS: `python3 tools/report-lint.py templates/investigations/report.md` gives exit 0, empty stdout, and the stderr summary "0 statement(s)" (see Notes).
- PASS: `python3 tools/report-lint.py examples/northwind/investigations/2026-05-14-api-502/report.md` gives exit 1 and `report-lint: 10 statement(s) without a label`.

Rules
- PASS: `rules/evidence.md`. The template's FACT carries provenance inline: two tracked file paths.

Invariants
- PASS: `git diff --stat` touches only `examples/README.md`, `templates/investigations/report.md` and `tests/test_report_lint.py`. Nothing under `tools/`, `iam/` or `.claude/skills/` changed, and no other file under `examples/`.
- PASS: there is no target identifier in the diff. A grep for 12-digit numbers, `arn:`, IPv4 and instance IDs found nothing. The only names are `northwind` and `2026-05-14` (CLAUDE.md placeholders) and repo paths.
- PASS: `hooks/pre-commit --all` gives exit 0.

Docs
- PASS: `examples/README.md:85-87` says the report predates the linter, is kept as written, and that the linter lists its unlabelled lines. Its placement is in F2.

## Lenses

- Blast radius: the change is text in one template, one test file and one README. The template change affects only reports written later. Stopping halfway leaves the tests consistent with whichever template line is present (`make test` covers both).
- Reproducibility: the example test depends on the example report staying unlabelled. The spec makes this intended, and the README says why.
- Safety (`rules/aws-safety.md`): nothing writes, widens access or reads data. No IAM file changed.
- Identifiers: none found (see Invariants).
