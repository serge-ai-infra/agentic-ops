# Checklist: example-investigation

Fixed at sign-off. `/critic example-investigation` checks against this without
the conversation.

## Tests

- [ ] `make test` passes: 168 tests, also under the system Python 3.9.
- [ ] `test_evidence_commands_print_what_the_files_hold` — runs each `# $ `
      line against freshly generated logs.
- [ ] `test_generated_logs_are_the_same_every_time`.
- [ ] `test_every_example_file_says_it_is_fictional` — within its first five
      lines.
- [ ] `test_only_placeholder_values_are_used` — dates, IP addresses, domains
      and 12-digit numbers, in the tracked files and in the generated logs.
- [ ] `test_links_in_the_walkthrough_exist`, and every file of the
      investigation is linked.
- [ ] `test_numbers_in_the_walkthrough_match_the_evidence`.

## Live

- [ ] From the repository root, `python3 examples/northwind/make-logs.py`,
      then each evidence command pasted by hand: same output.
- [ ] `hooks/pre-commit --all` with the new files: exit 0, no output.
- [ ] `git status` shows nothing under `cache/`.

## Content

- [ ] `verification.md` opens with `**Verdict:** DOES NOT SURVIVE`, refutes
      the root cause from the `target` column, and holds at least one
      `CANNOT VERIFY` with what would make it checkable.
- [ ] Every statement in `report.md` carries a label of `rules/evidence.md`;
      its counts and times match the evidence.
- [ ] `plan.md` says who exported the logs, what was excluded and why.
- [ ] Claims about ALB log fields agree with the AWS documentation.
- [ ] The walkthrough says what is invented and that the critic's pass is real,
      and that one line was added to its file.
- [ ] Nothing refers to a tool or command this repository does not have.

## Rules

- [ ] `rules/aws-safety.md`, "Nothing target-specific in the tree": no line
      could identify anyone; each file says it is fictional.
- [ ] The remediation is a proposal with its command and blast radius.

## Invariants

- [ ] No target identifiers in the diff.
- [ ] `git status` shows nothing under `source/`.
- [ ] `iam/`, `tools/` and `hooks/` are not in the diff.
- [ ] The commit is made through the active hook, without `--no-verify`.
- [ ] Python 3.9, standard library only.

## Docs

- [ ] `README.md` links to the example; the release plan row is unchanged.
- [ ] `CLAUDE.md` Layout has a row for `examples/`.
- [ ] `.claude/skills/critic/SKILL.md` names `examples/` under Report mode.

## Added after verification.md

- [ ] The labels item under Content is replaced by this one (spec A5): every
      unlabelled statement of `report.md` is of a kind that the published
      verification names or A5 lists, the walkthrough says that labels are
      missing, and the counts and times match the evidence.
- [ ] `report.md`, `plan.md`, `evidence/`, `semantics.md` and the example's
      `verification.md` are the files that `specs/example-investigation/verification.md`
      describes: the line numbers it cites still hold.
- [ ] With an extra `verification-2.md` in the investigation, in a scratch
      clone, `make test` passes.
- [ ] The walkthrough gives the rate next to "six minutes", splits the 150 into
      22 and 128, and says that a second run is not independent.
- [ ] `make test` still runs 168 tests.
