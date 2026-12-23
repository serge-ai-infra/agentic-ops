# investigate-nits

## Goal

Close the three Low findings of `specs/investigate/verification-4.md` (L1, L2,
L3): the template's "Nothing here has been done." gets a FACT that supports it,
the linter's known-limits test holds every entry, and the example report's
linter result is written down where a reader of the example sees it.

## Non-goals

- The two nits of the same verification (the README bullet's wording, a skill
  test for "No other profile"). Not asked for here.
- Changing what `tools/report-lint.py` checks. Its code stays as it is.
- Editing the example's `report.md`, `plan.md`, `evidence/` or
  `verification.md`. The example was published as written
  (`specs/example-investigation/spec.md`); its report predates the linter.
- Any AWS call, any change to `iam/`.

## Affected

- `templates/investigations/report.md`: the Proposals line.
- `tests/test_report_lint.py`: the GOOD sample's Proposals line;
  `test_its_known_limits_are_written_down`; one new test for the example.
- `examples/README.md`: one paragraph on the linter.
- `specs/investigate-nits/`: this spec and its checklist.

## Expected result

1. L1. The template's Proposals section starts:

   ```
   Nothing here has been done. FACT: the agent's roles allow no write
   (`iam/readonly-role.yaml`, `iam/logs-role.yaml`).
   ```

   The FACT is about what could have been done through the agent's profiles,
   which is what the sentence claims; its provenance is two tracked files. The
   phrase "Nothing here has been done." stays, so the skill and
   `tests/test_investigate_skill.py` need no change.

   `python3 tools/report-lint.py templates/investigations/report.md` prints
   nothing and exits 0.

2. L2. `test_its_known_limits_are_written_down` asserts a phrase from each of
   the seven entries of the linter's "Known limits" list, adding
   "`*Checked by ...*`" and "`~~~` fence" to the five it asserts now. Deleting
   any one entry from the docstring makes `make test` fail.

3. L3. `examples/README.md` says, in one paragraph after "The critic" section's
   text, that the example's report predates `tools/report-lint.py`, is kept as
   written, and that the linter lists statements in it without a label.
   A test `test_the_example_report_predates_the_linter` asserts both: the linter
   exits 1 on the example's report, and `examples/README.md` contains
   "predates `tools/report-lint.py`". If someone later relabels the example so
   that it passes, the test fails and the README sentence is the thing to
   change.

4. `make test` passes, also with `/usr/bin/python3` (3.9).

## Steps

1. Template line (L1); update the GOOD sample in `tests/test_report_lint.py` to
   the same wording.
2. Known-limits test (L2).
3. README paragraph and the example test (L3).
4. `make test`; `hooks/pre-commit --all`.

## Rollback

Each step is a text change in one or two tracked files: `git checkout -- <file>`
before commit, `git revert` after.

## Risks

- L1's FACT says what the roles allow, not what the agent did through another
  way (a shell on the operator's machine, another profile). The contract
  forbids those; the FACT does not cover them. A critic may say so; the
  sentence claims nothing about the operator's machine.
- A phrase test (L2, L3) checks that words are there, not that they are true.
- The example test pins a known defect: it passes while the example is wrong.
  That is the point, and the README says why.
