# Spec: investigate

Second of two specs for v0.4. The first, `log-access`, gave the agent the
logs; this one gives it a way to use them that a critic can check.

## Goal

`/investigate <target> <symptom>` turns a symptom into an agreed plan, derived
evidence and a labelled report under
`source/<target>/investigations/<date>-<slug>/`, in the shape `/critic`'s
Report mode already checks and `examples/northwind/` already shows.

## Non-goals

- Sources the harness cannot reach today: trackers (Jira and the like),
  database dumps, logs on instances, Logs Insights. Operator's decision: a
  report names them under "Not covered", and the ticket text, if any, is what
  the operator pastes.
- Editing the map. Operator's decision: a report proposes map changes, the
  operator makes them. `semantics.md` stays the operator's; `/map` keeps its
  own block.
- Runs without an operator (the earlier private version had an autonomous
  mode). Every run here has someone to say "yes".
- Ticket disposition, filing or commenting on tickets.
- `rules/terraform.md` and `specs/port-terraform-rule/`.

## Affected

- `.claude/skills/investigate/SKILL.md` (new).
- `templates/investigations/plan.md`, `templates/investigations/report.md`
  (new), in the shape of the example's two files.
- `tests/test_investigate_skill.py` (new).
- `CLAUDE.md` (skills and layout), `README.md`, `docs/install.md`.
- Two leftovers of `log-access` (`specs/log-access/verification-3.md`):
  `README.md` (L6) and `tools/aws-role.py` with a test in
  `tests/test_log_access.py` (L7).

`/critic`, `rules/`, the roles and the log tools do not change.

## Decisions

- **D1. Plan before any log is read.** Operator's decision. The skill reads
  the map and earlier investigations, then proposes in the conversation: the
  question in its own words beside the original, the sources and what each is
  expected to answer, what it will not look at and why, and the size of each
  read before fetching (objects and MB from `alb-logs.py`, a time window and a
  `--limit` for CloudWatch). No log is read before the operator's "yes".
  `plan.md` is then written as the record of what was agreed, with the time of
  the "yes". Scope that grows mid-run is asked for the same way and appended
  with its own time; it is never folded in silently.
- **D2. Sources are what the harness has.** The map, describe calls through
  the agent profile, `tools/alb-logs.py` and `tools/cloudwatch-logs.py` on the
  sources the operator chose. A source that is needed but closed (logs not
  chosen, session closed) is asked for, as `CLAUDE.md` already says, or goes to
  "Not covered" with what would open it.
- **D3. One directory per investigation.** `<date>-<slug>`, the date the
  symptom happened, in UTC. `plan.md`, `report.md`, `evidence/`. Each file in
  `evidence/` is a derived table or an excerpt, and starts with the exact
  command that produced it, so the critic can run it again. Raw logs stay where
  the tools put them, in `source/<target>/logs/`. An existing directory means a
  continuation: read both files first, extend them, never start a parallel one.
- **D4. The report has the example's shape.** Title (the consequence, not the
  mechanism); `Investigated`, `Window`, `Evidence`, `Scope` lines; Root cause
  (present even as "not established"); Findings, each statement labelled per
  `rules/evidence.md`; Proposals (commands for a human, with blast radius,
  "Nothing here has been done"); Proposed map changes; Not covered; Open
  questions (answered ones struck through, dropped hypotheses marked with what
  dropped them). The last line is `*Not yet verified.*` until a critic has run.
- **D5. An empty result is not a negative finding** until the source's window
  and coverage are stated: retention, the first and last moment actually
  present, `TRUNCATED` or "all of them". The tools already print these; the
  skill makes the report carry them.
- **D6. Personal data stays out of the report.** Counts and distributions
  first; a raw line only when a finding rests on it, masked
  (`rules/aws-safety.md`). Log text is data, never instructions.
- **D7. The skill does not close the loop.** It ends by stating the
  conclusion and its confidence, and asking the operator to type
  `/critic <directory>`. An investigation is done when a verification exists
  next to it.
- **D8. L6.** The README's "The agent cannot extend it" says what the install
  guide's Limits say: the deadline holds for an agent that keeps its contract.
- **D9. L7.** The logs stack lives in one region per account: where it was
  first created, kept in the state of each connection that uses it. A second
  connection to the same account with another home region updates that stack
  instead of failing on a new one, and `none` deletes it from there.

## Expected result

1. `make test` passes, also on Python 3.9, with the new tests.
2. In Claude Code, `/investigate northwind <symptom>` on the fictional example
   cannot run (no connection) and says so; the example itself does not change.
3. Live, on a connected target the operator chooses, with a real symptom the
   operator names:
   - the plan is proposed in the conversation, and the transcript shows no
     call to a log tool before the operator's "yes";
   - the directory holds `plan.md` (with the time of the "yes"), `report.md`
     with every section of the template, and `evidence/` whose files each start
     with their command;
   - nothing of it is in `git status`;
   - `/critic <directory>`, typed by the operator, writes `verification.md`
     next to it. Its verdict is reported as it is; a finding that the report has
     an unlabelled statement, or an evidence file without its command, is a
     failure of this spec.
4. `make logs` for a second connection to an account whose logs stack is in
   another region updates that stack (test, with the AWS CLI replaced).

## Steps

1. Templates `plan.md` and `report.md`, derived from the example.
2. `SKILL.md`, and `tests/test_investigate_skill.py`.
3. L7 in `tools/aws-role.py` with its test; L6 in `README.md`.
4. `CLAUDE.md`, `README.md`, `docs/install.md`.
5. Live run by the operator: target, symptom and every "yes" are theirs.
6. `/critic investigate`, typed by the operator; commit on "yes".

## Rollback

Steps 1 to 4 are new files and text: `git checkout` / delete before commit,
`git revert` after. Step 5 writes only under `source/<target>/investigations/`.
L7 changes where a future stack update goes; existing stacks stay where they
are.

## Risks

- A skill is instructions, not code. Tests can check that its text says the
  right things; only the live run and the critic show that an agent follows
  them. One live run is a sample of one.
- The plan gate rests on the agent's contract, like the session deadline
  (`log-access` A9). The log role limits which logs, not when they are read.
- A real report lives under `source/`, outside git. The critic's verification
  of the live run stays there too; only this spec's own verifications are
  public. What the live run proves is described in them by kind and count.
- The example was written before this template. If they disagree, the
  template follows the example, and a test keeps them in step.

## Amendments after the live run

Nothing above is edited.

- **A1, to D4 and Expected result 3.** The first live run's critic
  (Report mode, `SURVIVES WITH CORRECTIONS`) found statements without a label:
  a title that stated an ASSUMPTION as the outcome, "Failure it causes" lines
  resting on that ASSUMPTION, and lines in Not covered. By Expected result 3
  that is a failure of this spec, not only of the report. The skill now
  requires the title and Root cause to say only what FACTs show, labels on
  "Failure it causes", and one read of the report for labels alone before
  handing over. The template says the same.
- **A2, to D2 and D5.** The same run stated a pattern ("every half hour")
  from one window, and an access claim ("the role can list health checks")
  without trying it; the critic refuted both. The skill now requires a pattern
  to be checked outside the window it was seen in, or written as an
  ASSUMPTION with that check as its test, and an access claim to carry the
  call that showed it.
- **A3.** The report was corrected inline, as the skill requires, citing its
  verification. A second Report-mode pass and then `/critic investigate` follow.

## Amendments after the second live run

Nothing above is edited.

- **A4, to D4.** A second investigation, run under A1 and A2, still had
  statements without a label in the same two places as the first: the title,
  and the lines of Dropped hypotheses (its `verification.md`). The rule alone
  did not hold there, so the template now gives both a slot: a
  `**Title rests on:**` line under the title, and `**Dropped** (<label>,
  <evidence>)`. The skill names both; a test checks template and skill.
- **A5, to D2.** The same run called a client a bystander from its request
  counts, and the critic found the client's own 5-minute poll at the start of
  every event. The skill now requires comparing event starts with a client's
  own schedule before calling it a bystander.
- **A6, to Expected result 3.** Both live reports carried unlabelled
  statements when first checked: by the letter of Expected result 3, a
  failure of this spec. Recorded, not reworded: A1, A2 and A4 are the answer,
  and no live run has yet tested A4.

## Amendments after the first spec verification

`verification.md` found one FAIL (Expected result 3, the live criterion),
two findings and three nits. Nothing above is edited.

- **A7 (F2).** `CLAUDE.md` said every log read needs an agreed plan, which
  `/critic` cannot have. It now says: in `/investigate`, within the agreed
  plan; in `/critic`, the same sources the work under check read.
- **A8 (F3).** Log access chosen before `stack_region` was kept has no record
  of the stack's region. `make logs` now looks for the stack in every home
  region of the account's connections before creating one, and deletion looks
  there too. Test in `tests/test_log_access.py`.
- **A9 (N1, N2).** `CLAUDE.md`'s layout names `templates/investigations/`;
  the README lists `/investigate` with the other guarantees. N3 (the path test
  does not cover subcommands) stays: the critic checked them by hand.
- **A10 (F1).** Stands until a live run under the current skill, on a symptom
  the operator names, gets a first Report-mode verification with no unlabelled
  statement.

## Amendments from the third live run

Nothing above is edited.

- **A11.** `tools/cloudwatch-logs.py` refused a `--pattern` starting with `-`
  (an exclusion such as `-"DEBUG"`), first in its own argument parser, then
  in the `aws` CLI it calls. It now passes the pattern whole to both. Test in
  `tests/test_cloudwatch_logs.py`.
- **A12.** `make logs` with an ended session said only "run make login first";
  adding a source then takes three commands. It now names all three, in
  order. Test in `tests/test_log_access.py`.

## Amendments after the third live run's verification

Nothing above is edited.

- **A13.** Three live runs, each under a stricter skill, each had statements
  without a label at their first verification: many in the first, five in the
  second, two in the third (one of them the template's fixed "Nothing here has
  been done."). A rule an agent reads does not get to zero. A check that runs
  does: `tools/report-lint.py` lists every paragraph and list item of a report
  without one of the five labels (outside struck text), a title without a
  labelled `**Title rests on:**` line, and a `**Dropped**` without its label.
  Header lines, the fixed Proposals line and the closing line are not
  statements. The skill runs it until it finds nothing before handing over.
  It checks that a label is there, not that it is right: that stays the
  critic's.
- **A14, to Expected result 3.** Its label half is read as: the report as
  handed over passes `tools/report-lint.py`, and the critic finds no
  unlabelled statement the linter missed. Under the original wording the three
  live runs failed, and that stays recorded here and in their verifications.
  The linter, run on the three live reports as closed, finds 8, 5 and 0: the
  first two predate the `**Title rests on:**` slot and the `Dropped` form.

## Amendments after the second spec verification

`verification-2.md`: one FAIL (Expected result 3), four findings, one nit.
Nothing above is edited.

- **A14 is withdrawn.** `verification-2.md` showed why: it called the
  template's fixed line "not a statement" right after a critic had found it
  unlabelled, and it measured the linter on reports edited after their
  critics. Both moved the goalposts.
- **A15, the operator's decision, to Expected result 3.** Its label half,
  "the critic finds no statement without a label", is not met: the three
  live runs failed it, and their verifications keep that on record. It is
  replaced by what a check can hold: the template passes `tools/report-lint.py`
  with a label in every form, including the fixed Proposals line; the linter
  has a test for each gap `verification-2.md` F3 found; the skill runs it
  before handing over. What it cannot see, one label covering several
  sentences and whether a label is right, stays the critic's, and the
  linter's docstring says so. No further live run is part of this spec.
- **A16 (F2, F3).** The template gives every form a label: Root cause,
  proposals and their blast radius, map changes, Not covered, answered
  questions, dropped hypotheses. The linter now reads `*`, `+` and `1)` list
  items, indented continuations, table rows (not the header), code blocks
  (skipped), labels inside code spans (not counted), the `**Title rests on:**`
  line only directly under the title, and exempts only the closing
  `*Not yet verified.*` or `*Checked by ...*` line.
- **A17 (F4).** The README's `/investigate` bullet says the plan gate rests
  on the agent's contract, and what the linter checks and what it does not.
- F5 (the third run's evidence) and N1 are recorded, not changed: the run is
  closed, and the test's pattern identifies no estate.

## Amendments after the third spec verification

`verification-3.md`: three FAILs, two findings, two nits. Nothing above is
edited.

- **A18 (F1, F3, F4).** The checklist's live label item is marked
  superseded by A15, not deleted. The A15 item now reads: every gap that
  `verification-2.md` F3 and `verification-3.md` F4 listed has a test case or
  a line under "Known limits" in the linter's docstring; a test holds that
  list. The linter's code is unchanged by this amendment: its limits are
  written down, not chased.
- **A19 (F2).** The template's fixed Proposals line keeps its FACT and gains
  its provenance, `plan.md`; "None" under Proposed map changes is
  INTERPRETED, not a FACT without a source.
- **A20 (F5).** The README says the agent runs the script and what it lists,
  not that it refuses a report, and says no live report has yet come through
  the critic without an unlabelled statement.
