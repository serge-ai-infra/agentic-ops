**Verdict:** DOES NOT SURVIVE
Worst load-bearing item: Expected result 3 and the checklist's Live items, as amended by A14. No live run has met the criterion in either wording. The only run that comes close reached zero linter findings only after its critic had run, partly through labels added for the linter.

Corrections: the code, the tests, the docs, the invariants, and the answers to `verification.md`'s F2, F3 and N1/N2 all hold. The FAIL is the acceptance criterion for the live runs. Beside it are one Medium finding (the template and the example disagree with the new linter), three Low findings (gaps in the linter, an overclaim in the README, a rule in the third run that held only in part) and one Nit.

This is Change mode, `specs/investigate/`, second pass. Scope: `git diff` (seven tracked files) plus the untracked `.claude/skills/investigate/`, `templates/investigations/`, `tests/test_investigate_skill.py`, `tests/test_report_lint.py`, `tools/report-lint.py` and `specs/investigate/`. `specs/port-terraform-rule/` was not judged. The contract is the Expected result in `spec.md`, as amended by A1 to A14. The live runs are three investigation directories outside git, called the first, second and third live run here. No AWS call was made for this pass.

## Findings

### F1 (High, FAIL): no live run meets Expected result 3, in its original wording or as A14 reads it

- **FACT.** The third live run has one Report-mode verification, `SURVIVES WITH CORRECTIONS`. Its section "Statements without a label" lists U1, the fixed Proposals line, and U2, an unlabelled sentence in a Not covered item. It accepts a third, U3. So under the original wording all three live runs fail. A13 says the same ("two in the third").
- **FACT.** A14 reads the label half of the criterion as follows: "the report as handed over passes `tools/report-lint.py`, and the critic finds no unlabelled statement the linter missed".
- **FACT.** No live report was linted before it was handed over. `tools/report-lint.py`, `tests/test_report_lint.py` and the current `SKILL.md` were last written after all three live reports and their first verifications (file times). The third verification does not mention the linter.
- **FACT.** The third report as it stands passes: `python3 tools/report-lint.py <third run>/report.md` gives "0 statement(s) without a label", exit 0. But that report was edited after its verification. Line 134 now reads "FACT: nothing here has been done." (this was U1). Line 139 says "*Label added … after `tools/report-lint.py`.*" on Proposal 1, which the verification's claim table lists as present at hand-over. So the report as handed over would not have printed 0.
- **INTERPRETED,** from the third verification's U2 and the linter's unit (`tools/report-lint.py:27-43`, one paragraph or list item each): U2 was an unlabelled sentence inside a Not covered item. In the current text that item also carries "(FACT, finding 4)". If it carried that label at hand-over, the linter would have passed the item. The critic would then have found an unlabelled statement the linter missed, which fails A14's second half too. The text as handed over is not kept, so this rests on the current item. Case P1 below shows the mechanism.
- **Failure scenario.** The spec is accepted on the strength of A14. The next real report passes the linter with an unlabelled sentence after a labelled one, or with a label written only to quiet the linter. The reader takes "lint clean" to mean "every statement labelled", which is the claim in `README.md:37-39`.
- **What would turn this into a PASS:** a live run under the current skill whose report passes the linter before hand-over, and whose first Report-mode verification finds no unlabelled statement the linter missed and no evidence file without its command.

### F2 (Medium): the template, and the example the template follows, fail the linter the skill now requires

- **FACT.** `python3 tools/report-lint.py templates/investigations/report.md` gives 8 findings. They include the template's own slots: the Proposals item (`templates/investigations/report.md:41-42`), the map-change item (`:50-51`), the Not covered item (`:55-56`) and the answered-question form `~~<Answered question>?~~ Answered: <how, with provenance>.` (`:61`). None of these has a label slot. `:48` suggests writing "None" under Proposed map changes, and a bare "None." is flagged (case F5 below).
- **FACT.** `python3 tools/report-lint.py examples/northwind/investigations/2026-05-14-api-502/report.md` gives 9 findings. Two are the missing `**Title rests on:**` line and the FICTIONAL banner. The rest are two "Failure it causes" lines, Proposals and Not covered items. `tests/test_investigate_skill.py:110-116` still passes, because it checks only section order.
- **FACT.** Of the 13 findings on the first two live reports, 11 sit in these unlabelled template forms: Proposals items, Not covered items and answered questions. The other two are the first report's missing `**Title rests on:**` line and a Not covered item in the second report.
- **Failure scenario.** An agent fills the template as written, and the linter rejects the result. `SKILL.md:144-146` says to run the linter "until it finds nothing", so the agent adds labels to proposals and answered questions in order to pass. The third report shows this: "FACT: nothing here has been done." carries no provenance. That is the defect the third critic named in U1, now with a label. A4 gave the title and the Dropped lines a label slot when the rule alone did not hold. A13 added a gate without giving the other forms a slot. The spec's Risks also say "a test keeps [template and example] in step", and the gate now disagrees with both.

### F3 (Low): `tools/report-lint.py` passes unlabelled statements in several common forms

I built the cases in a scratch file and loaded the module. Each case sits between a valid title line, header lines and the closing line. "Passes" means 0 findings.

Wrongly passed:

- **P1.** `**FACT.** 5 errors (…). The cause is a bad deploy.` The linter's unit is the paragraph or the list item (`:27-43`), not the statement of `rules/evidence.md`. A single label covers any number of sentences after it. This is the U2 shape.
- **P5, P9, P10.** Lists with `*` or `+` bullets, or numbered `1)`, are not items (`ITEM`, `:23`). Consecutive items merge into one unit, so one label covers them all.
- **P4.** A line written directly under `**Scope:**`, with no blank line between, is swallowed into the header block and excluded (`:31-40`, the `meta` flag).
- **P6.** Any italic paragraph at the end is exempt as "the closing line" (`:46-47`, `:53-54`), whatever it says.
- **P7.** A claim in a heading, such as `### 1. The deploy at 10:00 broke the api`, is never checked. The template asks finding headings to state the consequence (`templates/investigations/report.md:23`).
- **P8.** A table counts as one paragraph, so one cell reading `FACT` labels every row.
- **P2, P3, P11, P12.** A label word anywhere counts: in prose ("the critic called this a FACT once"), in a code span, in a link target, or negated ("Not an ASSUMPTION: …"). A13 says the linter checks presence, not correctness. These cases show the presence check is looser than a label at the start of a statement.
- **P17.** The `**Title rests on:**` check (`:64-66`) accepts the line anywhere in the file, not under the title.

Wrongly failed:

- **F1.** A fenced code block gives three findings: a `-` line and a `#` line inside the fence are read as an item and a heading.
- **F2.** A continuation paragraph indented under a list item is flagged as a separate statement.
- **F3–F5.** The template's own answered, proposal and "None" forms are flagged (see F2 above).
- **F6.** A template instruction left in as an HTML comment is flagged. This one is arguably right.

**Failure scenario.** The paragraph-sized unit (P1) is the one that matters: it is exactly where the third run's U2 sat. The others are parser gaps that a report in the template's own form does not hit, apart from P7. The tests (`tests/test_report_lint.py`) use only `-` and `1.` lists and one sentence per labelled paragraph, so they exercise none of these cases.

### F4 (Low): `README.md` states as delivered what the live runs did not show

- **FACT.** `README.md:36-39`: "reads logs only after your yes. Every statement in its report carries a label".
- **FACT.** No live report met that at its first verification (F1). The linter checks a label per paragraph, not per statement (F3, P1). The plan gate rests on the agent's contract, as the spec's Risks say ("The log role limits which logs, not when they are read").
- **FACT.** The two neighbouring bullets do carry that caveat: logs "rests on its contract, not on AWS" (`README.md:26-28`), and the session "AWS does not enforce the deadline" (`:32-33`). This bullet does not.
- **Failure scenario.** A reader of the public README takes the plan gate and full labelling as enforced properties. They are aims, checked afterwards by `/critic`.

### F5 (Low): the third run met D3's "exact command" only in part

- **FACT,** from the third run's verification, "Evidence files", E2: a derived file's head command writes stdout only, but the file holds a line that the tool prints on stderr. Re-running the command as written gives a different `reasons:` line. E1: a cited `DBInstanceNotFound` result is in no evidence file.
- **FACT.** Every evidence file in all three runs starts with a `# $` command line. I checked the first line of each.
- **INTERPRETED.** The letter of Expected result 3 ("an evidence file without its command") holds. D3's "the exact command that produced it, so the critic can run it again" holds only in part. A command was present but it was not the exact one. This is recorded here so that a later run is checked against D3, not only against the presence of a `# $` line.

### Nit

- **N1.** The new test in `tests/test_cloudwatch_logs.py:71-77` uses a real vendor message code as its pattern. The spec and the docstring use an invented `-"DEBUG"`. The code identifies no estate, and the hook passes it, so this is not a FAIL. An invented token would follow `rules/aws-safety.md` ("Generalise the rule").

## How the revision answers `verification.md`

- **F1 (High, FAIL): not answered.** A10 restated the condition. A13 added the linter. A14 reworded the criterion. A third live run was made, but under an earlier skill (file times), and its first verification still found U1 and U2. See F1 above.
- **F2 (Medium, `CLAUDE.md` versus `/critic`): answered.** `CLAUDE.md:34-37` now allows log reads in `/investigate` within the agreed plan, and in `/critic` on "the same sources the work under check read". The third run's critic read only its run's chosen group, by its own account.
- **F3 (Low, L7 for state from before the change): answered.** `logs_home` (`tools/aws-role.py:1398-1414`) now looks for the stack with `find_stack` in every home region of the account's connections when no `stack_region` is kept. `cmd_logs` passes the admin profile (`:1461`). Deletion looks in `logs_regions` (`:1417-1421`, `:1523`, `:1773-1774`), which covers the same regions. Test: `tests/test_log_access.py:282-294`, which passes. One edge was not tested: `delete_later` (`:1806-1807`) calls `logs_home` without an admin, so it falls back to this connection's region. Before the change it printed the same thing, so this is no regression.
- **N1: answered.** `CLAUDE.md:91` names `investigations/plan.md` and `report.md` under `templates/`.
- **N2: answered.** `README.md:36-39` adds a bullet (see F4 for its wording).
- **N3: left as the spec says (A9).** The skill's new `python3 tools/report-lint.py …` path is not caught by the path test either: `tests/test_investigate_skill.py:43` needs `tools/` right after the backtick. The file exists.

## A14: correction or moved goalposts

A14 is partly a legitimate correction and partly moved goalposts. As written, it does not turn F1 into a PASS.

- **Legitimate.** The original criterion asked a sample of one to be perfect, judged by critics who disagree on what counts as a statement (the third critic accepted U3). A mechanical gate plus a residual critic check is a sound way to make labelling repeatable. A14 also keeps the critic half and says plainly that the original wording failed three times.
- **Moved goalposts, in three places.**
  1. A13 declares the fixed Proposals line "not a statement". That is exactly U1, which a critic had just found unlabelled, so the residual check is narrowed around a defect already found.
  2. "8, 5 and 0" is measured on reports "as closed". The 0 belongs to a report edited after its critic, partly for the linter. As evidence for the gate this is circular. A14's own wording is "as handed over".
  3. The linter's unit (paragraph or item) is coarser than the unit of `rules/evidence.md` (statement). So "passes the linter" is a weaker property than the original, and its gap is the shape of U2.
- A14 also supersedes A10 ("stands until … no unlabelled statement") without saying so.
- **Accepted as a reading of the criterion; not met.** It should be tested by one live run under the current skill, linted before hand-over and then checked by a critic.

## Lenses

- **Blast radius.** The `aws-role.py` change touches only where the logs stack is looked for, created and deleted. Every path still covers the regions it covered before, plus the other connections' home regions (`:1390-1395`). It stops at the first region holding a live stack (`:1003-1015`). A halfway stop in `cmd_logs` writes no state before the deploy (`:1497-1503`). The `cloudwatch-logs.py` argv rewrite (`:94-98`) touches the first `--pattern` only. `report-lint.py` is read-only. Nothing else was found.
- **Reproducibility.** The tests isolate state in a temporary directory, and both interpreters ran 234 tests, OK. Not checked: whether CloudWatch accepts a filter pattern made only of exclusion terms. The docstring now advertises one (`tools/cloudwatch-logs.py:9`), and the third run used a positive leading term with a control instead. Checking it needs a live read, which this change-mode pass did not need. **UNKNOWN**; one `filter` call with `--pattern '-"x"'` on a chosen group would answer it.
- **Safety.** The skill forbids writes, other profiles, an MCP server and map edits (`SKILL.md:166-177`). The linter reads one file. The only AWS calls added are `describe-stacks` through the operator's admin profile, inside `make logs`, which is the operator's command. Nothing widens access.
- **Identifiers.** The seven-file diff, the untracked files and this file were searched for the live runs' names, regions, hosts and dates. Only placeholders and invented values were found (`northwind`, a second invented target, AWS region names in tests). The one exception is N1. In a scratch clone with the working-tree files, `git add -N` and the connected accounts' state visible, `hooks/pre-commit --all` exits 0 with no output. A planted 12-digit number in an intent-to-add file was refused, so the run does see such files.

## Expected result, line by line

1. **PASS.** `make test`: 234 tests OK. `/usr/bin/python3 -m unittest discover tests` on Python 3.9.6: 234 tests OK.
2. **PASS in part, CANNOT VERIFY in part.** `make check TARGET=northwind` prints "northwind: not connected (run make onboard TARGET=northwind)" and exits 2. `SKILL.md:29-30` says to stop. `examples/` has no diff. Whether an agent stops needs a transcript.
3. **Plan before any log read: CANNOT VERIFY.** What the files show for the third run: `plan.md` records an approval time and two extensions, each with a time and a trigger. Every evidence file is dated after the approval, and those of each extension after its time. The plan's question was an example the operator agreed to, not a symptom the operator named in their own words (`plan.md`, Question). It is closer than the first run, and still not plainly "a real symptom the operator names". **Directory complete: PASS** for all three runs, with F5. **Nothing in `git status`: PASS.** **Critic: FAIL** (F1).
4. **PASS.** `tests/test_log_access.py:269-280` covers a second connection, and `:282-294` covers state from before `stack_region` was kept.

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test` passes, also with `/usr/bin/python3` (3.9) | PASS | 234 OK under both; 3.9.6 |
| skill test: name, `make check`, `semantics.md`, both log tools, no missing path | PASS | `tests/test_investigate_skill.py:36-55`; N3 stays |
| …: no log before "yes", scope growth asked again | PASS | `tests/test_investigate_skill.py:57-62`; `SKILL.md:68`, `:76-79`, `:168` |
| …: forbids map edits, estate writes, MCP server, other profiles | PASS | `tests/test_investigate_skill.py:51-55,64-68`; `SKILL.md:21-25,166-172` |
| …: ends by asking for `/critic <directory>` | PASS | `tests/test_investigate_skill.py:98-102`; `SKILL.md:162-164` |
| …: template sections in order, `*Not yet verified.*`; plan sections | PASS | `tests/test_investigate_skill.py:104-108` |
| …: the example follows the templates except Proposed map changes | PASS | `tests/test_investigate_skill.py:110-116` (section order only; see F2) |
| …: no 12-digit number, date, ARN; only the five labels | PASS | `tests/test_investigate_skill.py:118-123` |
| `test_report_lint.py`: labelled passes, unlabelled named with line, struck text, title line, Dropped, exempt lines, skill runs it | PASS | `tests/test_report_lint.py:50-88`; gaps beyond the tests in F3 |
| `test_cloudwatch_logs.py` A11; `test_log_access.py` A12 | PASS | `tests/test_cloudwatch_logs.py:71-77`; `tests/test_log_access.py:232-240` |
| `test_log_access.py`: second connection deploys to the existing region; `none` deletes there | PASS | `tests/test_log_access.py:269-280`, also `:282-294` (A8) |
| Live: operator-named symptom; plan, "yes", then reads; directory complete | CANNOT VERIFY | order not visible in files; third run's question was an agreed example; directories complete (F5) |
| Live: `/critic` writes its verification; no unlabelled statement, no evidence file without its command | FAIL | F1: all three first verifications list unlabelled statements; A14 not met by any run |
| Live: `git status` shows nothing under `source/` | PASS | `git status --porcelain` has no `source` path; `.gitignore:2-3` |
| Live (A13): linter prints 0 on that directory; the critic's re-run agrees | FAIL | 0 now on the third report, but only after edits made after its critic and for the linter (report line 139); its critic never ran the linter (F1) |
| Rules: `rules/evidence.md` | PASS | `SKILL.md:90-99,123-142`; `templates/investigations/report.md:11-14,33-35` |
| Rules: `rules/aws-safety.md` | PASS | `SKILL.md:105-116,133-134,166-172` |
| Rules: `CLAUDE.md` access unchanged; `/investigate` listed; layout lists `templates/investigations/` | PASS | Access section not in the diff; `CLAUDE.md:86`, `:91` |
| Invariants: no target identifier; new files pass `hooks/pre-commit` after `git add -N` | PASS | scratch clone, `hooks/pre-commit --all` exit 0; N1 noted |
| Invariants: `examples/` unchanged | PASS | `git status --porcelain examples` and `git diff -- examples` empty |
| Invariants: `/critic` and `rules/` unchanged | PASS | `git diff --stat -- rules .claude` empty |
| Docs: `README.md`: `/investigate`, L6 | PASS | `README.md:32-33`, `:36-39`, `:56-57` (wording: F4) |
| Docs: `docs/install.md`: start, where, `/critic` finishes it | PASS | `docs/install.md:88-110` |

## What would make the CANNOT VERIFY items checkable

- **Order of plan and reads; an agent stopping on an unconnected target:** the Claude Code transcript of a run, showing the plan, the operator's "yes" and the first log-tool call, or a run watched by a reviewer. File times can only rule out the wrong order for files that were written, not for reads whose output was never saved.
- **An operator-named symptom:** a run whose `plan.md` quotes a symptom the operator or a ticket gave in its own words, not an example the agent offered.
