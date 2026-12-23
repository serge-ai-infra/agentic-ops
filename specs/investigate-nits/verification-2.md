**Verdict:** SURVIVES

Corrections: none to the change. Two wording points in the spec remain: Expected result 2 names the phrase "`*Checked by ...*`", but the test asserts "exempt whatever follows", and Expected result 1 says "prints nothing" (see Notes).

Scope: `git diff` (`examples/README.md`, `templates/investigations/report.md`, `tests/test_report_lint.py`) and untracked `specs/investigate-nits/` (`spec.md`, `checklist.md`, `verification.md`). `specs/port-terraform-rule/` is excluded as unrelated. No AWS calls were made, and nothing under `source/` was read.

## Does the revision answer `verification.md`?

- F1 (FAIL, the `*Checked by ...*` entry could be deleted with the tests still green): answered. FACT: `tests/test_report_lint.py:118-120` now asserts "exempt whatever follows" and "`~~~` fence". Each occurs only once in the docstring of `tools/report-lint.py`, in entries 5 (line 32) and 6 (lines 33-34). I checked this by hand in a scratch copy outside the repo (rsync without `.git`, `source/` or `specs/port-terraform-rule/`), deleted afterwards. In that copy, `make test` gave `OK` before any edit. I then removed each of the 7 "Known limits" entries in turn. Every removal failed `test_its_known_limits_are_written_down`, and `make test` exited 2:

  ```
  7 entries
  FAILED | - Headings are not checked: ...        make test exit 2
  FAILED | - A label word anywhere in the text ...  make test exit 2
  FAILED | - one prefix exempts a paragraph: ...   make test exit 2
  FAILED | - The first row of a table is taken ... make test exit 2
  FAILED | - `*Checked by ...*` as the last line ... make test exit 2
  FAILED | - `#3` at the start of a line ...        make test exit 2
  FAILED | - False alarms: a `**Title rests on:**` ... make test exit 2
  ```

  A separate run removed only the `*Checked by ...*` line, a one-line deletion confirmed by `git diff --no-index --stat`. `make test` gave `FAIL: test_its_known_limits_are_written_down ... FAILED (failures=1)`.
- F2 (the paragraph sat inside "The critic" section, before its last paragraph): answered. FACT: the paragraph is now at `examples/README.md:88-90`. It comes after "And it says what it could not check ..." (lines 85-86) and directly before `## Check it yourself` (line 92). So it now follows all of the section's text.
- Notes of `verification.md` (configured vs deployed role; stderr summary): these were not FAILs and are unchanged. See Notes below.

## Notes (not FAILs)

- FACT: Expected result 2 says the test adds "`*Checked by ...*`". The test asserts "exempt whatever follows" instead (`tests/test_report_lint.py:119`). INTERPRETED: this is the substitution that F1 called for, because the spec's literal phrase also matches docstring line 11 and so cannot detect the deletion. The spec's operative sentence ("Deleting any one entry from the docstring makes `make test` fail") holds, as shown above. The spec text was not revised to match.
- FACT: `python3 tools/report-lint.py templates/investigations/report.md` exits 0 with empty stdout. On stderr it prints `report-lint: 0 statement(s) without a label`. Expected result 1 says "prints nothing", and that stderr line is unchanged behaviour of `tools/report-lint.py`.
- INTERPRETED, carried over from `verification.md`: the template's FACT cites the role templates in the repo. A role deployed in an account could differ from them (`rules/evidence.md`, "Configured is not effective"). The spec's Risks section covers a related limit, not this one.

## Checklist

Tests
- PASS: the template's Proposals section reads "Nothing here has been done. FACT: the agent's roles allow no write (`iam/readonly-role.yaml`, `iam/logs-role.yaml`)." (`templates/investigations/report.md:38-39`).
- PASS: the FACT re-derives. `iam/readonly-role.yaml:47-78` allows only Describe/List/Get-class reads (`ec2:Describe*` ... `cloudformation:DescribeStacks`), and its second policy, `no-data` (lines 80-110), is a Deny. `iam/logs-role.yaml:92-98` has `DenyEveryOtherAction` with `NotAction` set to `logs:FilterLogEvents`, `logs:GetLogEvents`, `s3:GetObject` and `s3:ListBucket`. Neither file attaches a managed policy.
- PASS: the GOOD sample uses the same wording (`tests/test_report_lint.py:44`), and `test_the_fixed_proposals_line_is_a_statement_too` (line 82) matches it.
- PASS: `test_its_known_limits_are_written_down` asserts a phrase that is unique to each of the 7 entries, and removing any single entry fails it (hand check above).
- PASS: `test_the_example_report_predates_the_linter` exists (`tests/test_report_lint.py:134-139`). It asserts `lint.main(...) == 1` on `examples/northwind/investigations/2026-05-14-api-502/report.md`, and that `examples/README.md` contains "predates `tools/report-lint.py`".
- PASS: `make test` gives `Ran 241 tests ... OK`. `/usr/bin/python3 -m unittest discover -s tests` (Python 3.9.6) gives `Ran 241 tests ... OK`.

Live
- PASS: `python3 tools/report-lint.py templates/investigations/report.md` gives exit 0 and no stdout. The stderr summary is described in Notes.
- PASS: `python3 tools/report-lint.py examples/northwind/investigations/2026-05-14-api-502/report.md` gives exit 1 and `report-lint: 10 statement(s) without a label`.

Rules
- PASS: `rules/evidence.md`. The template's FACT carries its provenance inline, as two tracked file paths.

Invariants
- PASS: `git status` shows changes to `examples/README.md`, `templates/investigations/report.md` and `tests/test_report_lint.py`, plus the untracked spec directories. Nothing under `tools/`, `iam/` or `.claude/skills/` changed, and no file under `examples/` other than the README.
- PASS: there is no target identifier in the diff. A grep of `git diff` for 12-digit numbers, `arn:`, IPv4 addresses and instance IDs exited 1 (no match). The only names are `northwind` and `2026-05-14` (CLAUDE.md placeholders) and repo paths.
- PASS: `hooks/pre-commit --all` gives exit 0.

Docs
- PASS: `examples/README.md:88-90` says the report predates `tools/report-lint.py`, is kept as written, and that the linter lists the lines in it that carry no label.

## Lenses

- Blast radius: the change is text in one template, one test file and one README. Only reports written from the template later are affected. If the work stops halfway, a mismatch between the template and the tests shows up in `make test`.
- Reproducibility: the example test depends on the example report staying unlabelled. The spec intends this, and the README explains it. There are no manual steps and nothing is read from the environment.
- Safety (`rules/aws-safety.md`): nothing writes, widens access or reads data. No IAM file changed.
- Identifiers: none found (see Invariants).
