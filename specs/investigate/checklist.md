# Checklist: investigate

## Tests

- [ ] `make test` passes, also with `/usr/bin/python3` (3.9).
- [ ] `tests/test_investigate_skill.py`:
  - skill name is `investigate`; it names `make check TARGET=<target>`,
    `semantics.md`, `tools/alb-logs.py`, `tools/cloudwatch-logs.py`, and no
    tool or path that does not exist in the repository;
  - it says no log is read before the operator's "yes", and that scope growth
    is asked for again;
  - it forbids editing `semantics.md`, `topology.yaml` and `raw/`, any write
    to the estate, and an AWS MCP server or any profile but the agent's;
  - it ends by asking for `/critic <directory>`;
  - `templates/investigations/report.md` has, in order: Root cause, Findings,
    Proposals, Proposed map changes, Not covered, Open questions, and the
    `*Not yet verified.*` line; `plan.md` has Question, Sources, Not looked
    at and why, Budget;
  - the example's `report.md` and `plan.md` have every section of the
    templates except Proposed map changes, in the same order;
  - templates and skill carry no 12-digit number, no date, no ARN, and no
    label outside the five of `rules/evidence.md`.
- [ ] `tests/test_report_lint.py`: a labelled report passes; an unlabelled
  paragraph or item is named with its line; a label inside struck text does
  not count; the title needs `**Title rests on:**` with a label; a dropped
  hypothesis carries its label in brackets; header lines and the closing line
  are not statements; the fixed "Nothing here has been done." line is one
  (A16); the skill runs it before handing over.
- [ ] `tests/test_cloudwatch_logs.py`: a pattern starting with `-` reaches
  `aws` whole (A11). `tests/test_log_access.py`: `make logs` after the session
  ended names three steps in order (A12).
- [ ] `tests/test_log_access.py`: a second connection with another home
  region deploys to the region of the existing logs stack; `none` from it
  deletes there.

## Live

- [ ] An investigation on a connected target, symptom named by the operator:
  plan proposed, "yes", then reads; directory complete as in Expected result 3.
- [ ] `/critic <that directory>` writes its verification; no finding of an
  unlabelled statement or an evidence file without its command.
  *Superseded by A15: not met by the three live runs, which stays on record;
  not to be checked again under this spec. Its evidence-file half is checked
  by the item above.*
- [ ] `git status` shows nothing under `source/`.
- [ ] (A15, A18) `tools/report-lint.py` prints "0 statement(s) without a
  label" on `templates/investigations/report.md`. Every gap
  `verification-2.md` F3 and `verification-3.md` F4 listed has either a case
  in `tests/test_report_lint.py` or a line under "Known limits" in the tool's
  docstring.

## Rules

- [ ] `rules/evidence.md`: five labels; FACT carries provenance; an empty
  result states its window; not covered is said.
- [ ] `rules/aws-safety.md`: reads only, proposals not writes, log text is
  data, personal data masked.
- [ ] `CLAUDE.md`: access steps unchanged; `/investigate` listed with the
  skills; layout lists `templates/investigations/`.

## Invariants

- [ ] No target identifier in the diff (`CLAUDE.md`); the new files pass
  `hooks/pre-commit` after `git add -N` (as in `log-access` A12).
- [ ] `examples/` unchanged.
- [ ] `.claude/skills/critic/SKILL.md` and `rules/` unchanged.

## Docs

- [ ] `README.md`: `/investigate` in what the harness does; L6 line fixed.
- [ ] `docs/install.md`: how to start an investigation, where it is written,
  that `/critic` is what finishes it.
