# investigate-nits — acceptance checklist

## Tests

- [ ] `templates/investigations/report.md` Proposals section contains
      "Nothing here has been done. FACT: the agent's roles allow no write" and
      cites `iam/readonly-role.yaml` and `iam/logs-role.yaml`.
- [ ] `iam/readonly-role.yaml` allows only `Describe*`, `List*`, `Get*` reads
      that do not change state, and `iam/logs-role.yaml` denies every action
      but `logs:FilterLogEvents`, `logs:GetLogEvents`, `s3:GetObject`,
      `s3:ListBucket` (so the FACT re-derives).
- [ ] The GOOD sample in `tests/test_report_lint.py` uses the same Proposals
      wording.
- [ ] `test_its_known_limits_are_written_down` asserts a phrase from each of
      the seven "Known limits" entries in `tools/report-lint.py`; removing any
      one entry from the docstring fails it (check by hand on a copy).
- [ ] `test_the_example_report_predates_the_linter` exists and asserts the
      linter's exit 1 on `examples/northwind/investigations/2026-05-14-api-502/report.md`
      and the phrase "predates `tools/report-lint.py`" in `examples/README.md`.
- [ ] `make test` passes; `/usr/bin/python3 -m unittest discover -s tests` passes.

## Live

- [ ] `python3 tools/report-lint.py templates/investigations/report.md` → no
      output, exit 0.
- [ ] `python3 tools/report-lint.py examples/northwind/investigations/2026-05-14-api-502/report.md`
      → exit 1 (unchanged).

## Rules

- [ ] `rules/evidence.md`: the template's FACT carries provenance inline.

## Invariants

- [ ] `git diff` touches no file under `examples/` except `examples/README.md`,
      and no file under `tools/`, `iam/`, `.claude/skills/`.
- [ ] No target identifier in the diff (`CLAUDE.md`, Identifiers).
- [ ] `hooks/pre-commit --all` exits 0.

## Docs

- [ ] `examples/README.md` paragraph says the report predates the linter, is
      kept as written, and that the linter lists statements in it without a
      label.
