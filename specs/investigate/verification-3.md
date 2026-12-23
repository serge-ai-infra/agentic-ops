**Verdict:** DOES NOT SURVIVE
Worst load-bearing item: the checklist's second Live item (Expected result 3, label half). A15 records it as not met and replaces it in the spec, but the checklist still carries it unchanged, so it is a FAIL as written. Two more FAILs: the A15 checklist item (no test case for several `verification-2.md` F3 gaps) and the `rules/evidence.md` item (the template now prescribes a FACT with no provenance).

Corrections: the code, the tests, the docs, the L7 fix and the A11/A12 fixes hold, and most of `verification-2.md` F3 is fixed with tests. What fails is the acceptance bookkeeping around A15, and a template line written to satisfy the linter that breaks the evidence contract. Findings: one Medium, three Low, two Nits.

This is Change mode, `specs/investigate/`, third pass. Scope: `git diff` (seven tracked files) plus the untracked `.claude/skills/investigate/`, `templates/investigations/`, `tests/test_investigate_skill.py`, `tests/test_report_lint.py`, `tools/report-lint.py` and `specs/investigate/` (this file excepted). `specs/port-terraform-rule/` was not judged. The contract is the Expected result in `spec.md` as amended through A17, and `checklist.md` as it stands. The live runs are three investigation directories outside git, called the first, second and third live run here. No AWS call was made for this pass.

## Findings

### F1 (High, FAIL): the checklist still requires what A15 says is not met

- **FACT.** `checklist.md:40-41`: "`/critic <that directory>` writes its verification; no finding of an unlabelled statement or an evidence file without its command." Unchanged since `verification-2.md`.
- **FACT.** `spec.md:238-246` (A15): the label half of Expected result 3 "is not met: the three live runs failed it, and their verifications keep that on record. It is replaced by what a check can hold". "No further live run is part of this spec."
- **FACT.** `checklist.md:43-46` replaces the A13 Live item that `verification-2.md` judged FAIL (its table, "Live (A13)") with an "(A15)" item. The item at `:40-41` was left as it was. Nothing in `checklist.md` marks it as superseded.
- **FACT.** All three live runs' first Report-mode verifications list statements without a label (`verification.md` F1, `verification-2.md` F1; re-read for this pass). No new live run exists.
- **Failure scenario.** `CLAUDE.md` "Changing the harness", step 4: "Commit only with zero FAIL." The checklist is the list a critic checks. As the files stand, the change carries a FAIL the spec itself declares not met. A commit now is a commit with a known FAIL, whatever A15 says.
- **What would turn this into a PASS:** the files agreeing with each other. Either the item is met by a run, or the checklist records the operator's decision as A15 does in the spec. That is the operator's call, not the critic's.

### F2 (Medium, FAIL on the `rules/evidence.md` item): the template prescribes a FACT that has no provenance

- **FACT.** `templates/investigations/report.md:38`: "Nothing here has been done. FACT: this run made no write to the estate." A fixed line, no provenance slot. `:48-49` prescribes, for an empty map-changes section, "None: FACT, no entry is contradicted, confirmed or missing.", also with no provenance.
- **FACT.** `rules/evidence.md`: "FACT — carries its provenance inline … A fact without provenance is an assumption that lost its label." `SKILL.md:128-129` repeats it.
- **FACT.** `tests/test_report_lint.py:81-82` makes the label on the fixed line mandatory, and `:72-74` makes the template pass.
- **FACT.** `verification-2.md` F2, failure scenario: the third live report's "FACT: nothing here has been done." "carries no provenance. That is the defect the third critic named in U1, now with a label." The revision adopted the same form into the template.
- **Failure scenario.** Every report filled from the template now contains at least one FACT with nothing behind it, copied verbatim. The linter passes it. A reader, or a critic re-deriving FACTs, finds a FACT that cannot be re-derived, by design. The label was chosen to quiet the gate, which is the habit the evidence contract exists to stop. The claim could carry provenance, for example the list of calls in `evidence/`, all of them reads. The template gives it no slot.

### F3 (Low, FAIL on the A15 checklist item): `verification-2.md` F3 gaps without a test case

`checklist.md:43-46` asks for "a case for every gap `verification-2.md` F3 listed, except one label covering several sentences". I mapped each gap to `tests/test_report_lint.py`:

- Has a case: `*` and `1)` items (`:84-87`), a line glued under a header (`:112-114`), an italic closing line (`:111`), table rows (`:96-97`), a label in a code span (`:94`), the `**Title rests on:**` position (`:99-103`), a fenced code block (`GOOD`, `:37-40`), an indented continuation (`:89-90`), the template's forms (`:72-74`).
- No case: `+` items (P9/P10; the code handles them, I checked); a claim in a heading (P7); a label word in a link target (P11) or negated (P12), or in prose (P2). The spec's A15 text gives "whether a label is right" to the critic, which can cover P2, P11 and P12. The checklist's exception does not. Nothing covers P7. The docstring declares headings "not statements" (`tools/report-lint.py:10`), and `GOOD`'s unlabelled `### 1. 502 for twenty minutes` passes, so the gap is pinned by the tests rather than closed or excepted.
- **Failure scenario for P7.** The template asks each finding heading to state "What happened, stated as the consequence" (`templates/investigations/report.md:23`). Finding headings in the example and in the third live report carry counts and existence claims. A4 gave the report title a label slot for exactly this reason; finding headings, the next lines a reader acts on, have none and are never checked.

### F4 (Low): new ways `tools/report-lint.py` passes an unlabelled statement

Each case was built in a scratch file between a valid title, a `**Title rests on:** FACT …` line, header lines and the closing line, and run through `problems()`. "Passes" means no finding. None of these is named in the docstring or the tests.

Wrongly passed:

- **W1.** Any paragraph that starts with `**Evidence:**`, `**Scope:**`, `**Window:**` or `**Investigated:**` is exempt wherever it sits (`tools/report-lint.py:28`, `:64-67`). `**Evidence:** the deploy at 10:00 broke the api.` inside a finding passes. "Evidence:" is a natural lead-in for a finding's paragraph.
- **W2.** A claim appended to a header line passes: `**Scope:** \`plan.md\`. The deploy broke the api.`
- **W3.** A header line that does not end in `.` swallows every following glued line until one does (`:66-70`). `**Window:** 09:00 to 10:00 UTC` followed directly by `The api was down for an hour.` passes. The test at `:112-114` covers only a header that ends in `.`.
- **W4.** A paragraph or item that starts with `**Title rests on:**` is skipped without any check, anywhere in the report (`:103-104`). `**Title rests on:** the api is fine.` in the middle of Findings passes. Prefixing any statement with it silences the linter.
- **W5.** A line that starts with `#` is a heading to the linter (`:61`), though Markdown needs `# ` with a space. `#3 hosts failed the health check.` as a paragraph passes.
- **W6.** A single table line, or the first row of any table, is exempt as a header (`:73-74`) without checking that a separator row follows. `| The api is down for an hour |` passes; so does a table line glued under a labelled paragraph.
- **W7.** The closing exemption accepts any text after "Checked by" (`:32`): `*Checked by nobody; the api is fine.*` passes.
- **W8.** A label word inside an HTML comment counts: `The api is fine. <!-- FACT -->` passes. (A link target and a negation still count too, P11 and P12.)
- **W9.** A fence opened with `~~~` is closed by a ` ``` ` line (`:30`, `:48-51`), so a paragraph after a mixed pair is read as code and skipped.

Wrongly failed:

- **X1.** A `**Title rests on:**` line that wraps, with its label on the second line, is rejected: only the first line under the title is read (`:111-112`).
- **X2.** An indented (four-space) code block is read as a paragraph; only fenced blocks are skipped. The docstring says "code blocks".
- **X3.** In W9's mixed pair, a `- ` line inside the block is read as an item.

**Failure scenario.** The skill tells the agent to run the linter "until it finds nothing" (`SKILL.md:144-146`). An agent that wants the gate quiet has silent exits: W1 and W4 need one prefix each. W1 and W3 can also happen by accident, in the template's own idiom. The tests use none of these shapes. They are parser gaps, not the "every sentence" gap the docstring already names, and severity is Low: a report in the template's form rarely hits them, apart from W1.

### F5 (Low): the README still states as delivered what no run showed

- **FACT.** `README.md:36-41`: "Every statement in its report carries a label: fact, observation, interpretation, assumption or unknown. A script refuses a report with an unlabelled paragraph".
- **FACT.** A17 added "that rests on the agent's contract, not on AWS" for the plan gate (`README.md:37-38`); that part of `verification-2.md` F4 is answered.
- **FACT.** No live report met "every statement carries a label" at its first verification (A15, F1 above). The script refuses nothing by itself: it prints and exits 1 (`tools/report-lint.py:124-127`). It runs only when the agent runs it, under the same contract as the plan gate (`SKILL.md:144`). No live report was linted before hand-over (`verification-2.md` F1; A15: "No further live run").
- **Failure scenario.** A reader of the public README takes full labelling and a refusing script as enforced properties. They are an instruction and a tool the agent is told to run, with zero runs under the current skill.

### Nits

- **N1.** `checklist.md:23-28` still says "the fixed 'Nothing here has been done.' … [is] not a statement". The code and `tests/test_report_lint.py:81-82` now require a label on it, as A14's withdrawal and A16 intend. The item is judged PASS against the amended spec; the checklist text is stale.
- **N2.** The checklist's skill-test item says the test checks that the skill forbids "any profile but the agent's". `tests/test_investigate_skill.py:51-55` asserts "no AWS MCP server" and the logs profile's name, not the "No other profile" sentence. The skill says it (`SKILL.md:23-24`, `:170`). Same verdict as the two earlier passes, noted now.

## How the revision answers `verification-2.md`

- **F1 (High, FAIL): not answered by evidence; answered by decision.** A14 is withdrawn, and the withdrawal names both of `verification-2.md`'s reasons. A15 replaces the criterion. No new run was made. See "A15" below and F1 above.
- **F2 (Medium, template and example fail the linter): answered in part.** The template now passes: `python3 tools/report-lint.py templates/investigations/report.md` gives "0 statement(s) without a label", exit 0, and a test holds it (`tests/test_report_lint.py:72-74`). Every form has a label slot (`templates/investigations/report.md:18`, `:38`, `:40-41`, `:48-52`, `:56-58`, `:63`, `:64`). Two parts are not answered. (a) The fixed Proposals line got the label without provenance that F2's failure scenario warned against (F2 above). (b) The example is not mentioned in the amendments and still gives 10 findings, including the missing `**Title rests on:**` line. `tests/test_investigate_skill.py:110-116` still checks section order only. The spec's Risks ("the template follows the example, and a test keeps them in step", `spec.md:133-134`) now hold the other way round, and no test sees it. `examples/` cannot change under this spec's invariants, so the harness's own linter rejects its showcase report.
- **F3 (Low, linter gaps): answered for most cases.** Fixed and tested: `*`, `+`, `1)` items (`tools/report-lint.py:29`), indented continuations (`:83-85`), table rows one by one (`:71-78`), fenced code (`:48-53`), code spans hidden (`:27`), `**Title rests on:**` only right under the title (`:110-113`), and a narrower closing exemption (`:32`). P1 is named as the critic's in the docstring (`:18-20`). Left: P7 (headings), P2/P11/P12 (a label word anywhere), and P6 in part (W7). See F3 and F4 above.
- **F4 (Low, README): answered in part.** See F5 above.
- **F5 (third run's evidence command): recorded, not changed** (`spec.md:256-257`). Acceptable: the run is closed, and A15 takes live runs out of this spec.
- **N1 (vendor message code in a test): recorded, not changed.** `tests/test_cloudwatch_logs.py:72-74` still uses it, and the hook passes it. It identifies no estate.

## A15: an open decision, not a replacement of equal weight

- **Open, not quiet.** A15 says in plain words that the criterion "is not met". It keeps the three failures on record, names itself the operator's decision, and withdraws A14 with the reasons `verification-2.md` gave. Nothing earlier in the spec was edited. I find no sign of a criterion bent to fit a result.
- **But it is a de-scoping, not a replacement.** The replacement is satisfied by construction. The template was edited until the linter passed it, and a test was written to hold that. "The linter has a test for each gap" and "the skill runs it" are already Test items of the checklist (`checklist.md:23-28`). What Expected result 3 measured, an agent producing a labelled report, is no longer measured at all. The spec's own Risks say only a live run and the critic show that an agent follows the skill (`spec.md:125-127`). After A15, the gate it adds (lint before hand-over, `SKILL.md:144-147`) has never run in a live investigation. `verification-2.md` asked for one such run; A15 declines it.
- **It is not carried through the files.** The checklist keeps the replaced item (F1). The README keeps the unreplaced claim (F5). The A15 checklist item itself is not met as written (F3).
- **Judgement.** As a recorded operator decision, A15 is legitimate to make. As an acceptance criterion, it shows that the tool exists and agrees with the template, not that `/investigate` produces labelled reports. It does not turn the label half of Expected result 3 into a PASS, and it does not claim to.

## Lenses

- **Blast radius.** `tools/report-lint.py` reads one file and writes nothing. The `aws-role.py` and `cloudwatch-logs.py` diffs are unchanged since `verification-2.md`, which traced them. I re-read the `logs_home` / `logs_regions` / `delete_from_account` paths. Deletion still covers every region it covered before, plus the logs stack's own region first. The `--pattern` rewrite touches only the first `--pattern` before parsing. A halfway stop in `cmd_logs` saves no state before the deploy succeeds. Nothing new found.
- **Reproducibility.** `make test`: 239 tests, OK. `/usr/bin/python3 -m unittest discover tests` (Python 3.9.6): 239 tests, OK. The linter tests read only the repo; the log-access tests isolate state in a temporary directory. The linter results on the live reports depend on files outside git. They are recorded here as counts only: the first and second live reports give 9 and 6 findings, the third 0. The third report's file time is later than its only verification's, as `verification-2.md` found.
- **Safety.** The skill forbids estate writes, other profiles, an AWS MCP server and map edits (`SKILL.md:21-25`, `:166-177`), and gates log reads on the plan (`:68-69`, `:168`). The linter makes no AWS call. Nothing widens access. The plan gate still rests on the agent's contract, as the spec's Risks say.
- **Identifiers.** The seven-file diff, the untracked files in scope and this file were searched for the live runs' target, service, host, region, ticket and date strings, and for 12-digit numbers. None was found apart from the vendor code already recorded (`verification-2.md` N1). In a scratch clone with the working-tree files of this change, `git add -N` on the untracked ones and `hooks/pre-commit --all` gave exit 0 with no output (see the checklist row).

## Expected result, line by line (as amended)

1. **PASS.** 239 tests OK under `make test` and under `/usr/bin/python3` 3.9.6.
2. **PASS in part, CANNOT VERIFY in part.** `examples/` has no diff and no untracked file. `SKILL.md:29-30` says to stop when a target is not connected. Whether an agent stops needs a transcript.
3. **Plan before any log read: CANNOT VERIFY** (no transcript; unchanged from `verification-2.md`). **Directory complete: PASS** for the three runs, with `verification-2.md` F5. **Nothing in `git status`: PASS.** **Label half: replaced by A15.** The original is not met (A15 says so). A15's own conditions are met in part (F3).
4. **PASS.** `tests/test_log_access.py:269-280` and `:282-294`.

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test` passes, also with `/usr/bin/python3` (3.9) | PASS | 239 OK under both; 3.9.6 |
| skill test: name, `make check`, `semantics.md`, both log tools, no missing path | PASS | `tests/test_investigate_skill.py:36-55` |
| …: no log before "yes", scope growth asked again | PASS | `tests/test_investigate_skill.py:57-62`; `SKILL.md:68`, `:76-79`, `:168` |
| …: forbids map edits, estate writes, MCP server, other profiles | PASS | `tests/test_investigate_skill.py:51-55,64-68`; `SKILL.md:23-24,166-172` (N2) |
| …: ends by asking for `/critic <directory>` | PASS | `tests/test_investigate_skill.py:98-102`; `SKILL.md:162-164` |
| …: template sections in order, `*Not yet verified.*`; plan sections | PASS | `tests/test_investigate_skill.py:104-108` |
| …: the example follows the templates except Proposed map changes | PASS | `tests/test_investigate_skill.py:110-116`, section order only (F2 answer, part b) |
| …: no 12-digit number, date, ARN; only the five labels | PASS | `tests/test_investigate_skill.py:118-123` |
| `test_report_lint.py`: labelled passes, unlabelled named with line, struck text, title line, Dropped, exempt lines, skill runs it | PASS | `tests/test_report_lint.py:69-118`; the fixed line is now a statement, as amended (N1) |
| `test_cloudwatch_logs.py` A11; `test_log_access.py` A12 | PASS | `tests/test_cloudwatch_logs.py:71-77`; `tests/test_log_access.py:232-240` |
| `test_log_access.py`: second connection deploys to the existing region; `none` deletes there | PASS | `tests/test_log_access.py:269-280`, `:282-294` |
| Live: operator-named symptom; plan, "yes", then reads; directory complete | CANNOT VERIFY | order not visible in files; no transcript; directories complete |
| Live: `/critic` writes its verification; no unlabelled statement, no evidence file without its command | FAIL | F1: all three first verifications list unlabelled statements; A15 records it as not met; the item stands in `checklist.md:40-41` |
| Live: `git status` shows nothing under `source/` | PASS | `git status --porcelain` has no `source` path |
| Live (A15): linter prints 0 on the template; a test case for each `verification-2.md` F3 gap but one | FAIL | template: "0 statement(s) without a label", exit 0; no case for `+` items, headings (P7), link target (P11), negation (P12), prose (P2) (F3) |
| Rules: `rules/evidence.md` | FAIL | `templates/investigations/report.md:38`, `:48-49`: a fixed FACT with no provenance (F2); the rest holds (`SKILL.md:90-99,123-142`) |
| Rules: `rules/aws-safety.md` | PASS | `SKILL.md:105-116,133-134,166-172` |
| Rules: `CLAUDE.md` access unchanged; `/investigate` listed; layout lists `templates/investigations/` | PASS | Access section not in the diff; `CLAUDE.md` Layout rows for skills, `tools/report-lint.py`, templates |
| Invariants: no target identifier; new files pass `hooks/pre-commit` after `git add -N` | PASS | scratch clone, `git add -N`, `hooks/pre-commit --all` exit 0, no output |
| Invariants: `examples/` unchanged | PASS | `git diff -- examples` and `git status --porcelain examples` empty |
| Invariants: `/critic` and `rules/` unchanged | PASS | `git diff --stat -- rules .claude/skills/critic` empty |
| Docs: `README.md`: `/investigate`, L6 | PASS | `README.md:32-33` (L6), `:36-41`, `:58` (wording: F5) |
| Docs: `docs/install.md`: start, where, `/critic` finishes it | PASS | `docs/install.md:88-110` |

## What would make the CANNOT VERIFY items checkable

- **Order of plan and reads, and an agent stopping on an unconnected target:** the Claude Code transcript of a run, showing the plan, the operator's "yes" and the first log-tool call, or a run watched by a reviewer. File times can only rule out the wrong order for files that were written.
- **An operator-named symptom:** a run whose `plan.md` quotes a symptom the operator or a ticket gave in its own words.
