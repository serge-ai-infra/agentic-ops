**Verdict:** SURVIVES WITH CORRECTIONS
Worst load-bearing item: F1, the template's fixed Proposals line now carries a FACT with provenance, but the FACT is about what the plan allows, not about what the run did, so the sentence it is attached to ("Nothing here has been done.") is still not covered by a label that supports it.

Corrections: no checklist item fails; three Low findings (the fixed Proposals line, a test that holds only part of the "Known limits" list A18 says it holds, the example report still failing the harness's own linter) and two Nits.

Change mode, `specs/investigate/`, fourth pass. Scope: `git diff` (seven tracked files: `CLAUDE.md`, `README.md`, `docs/install.md`, `tests/test_cloudwatch_logs.py`, `tests/test_log_access.py`, `tools/aws-role.py`, `tools/cloudwatch-logs.py`) plus the untracked `.claude/skills/investigate/SKILL.md`, `templates/investigations/plan.md` and `report.md`, `tests/test_investigate_skill.py`, `tests/test_report_lint.py`, `tools/report-lint.py` and `specs/investigate/` (this file excepted). `specs/port-terraform-rule/` was not judged. The contract is the Expected result of `spec.md` as amended through A20, and `checklist.md` as it stands. No AWS call was made, and nothing under `source/` was read for this pass.

## Findings

### F1 (Low): the fixed Proposals line proves a permission, not an absence of action

- **FACT.** `templates/investigations/report.md:38-39`: "Nothing here has been done. FACT: the plan allows no write (`plan.md`, "Not looked at")."
- **FACT.** `templates/investigations/plan.md:29`: "**Any write** to the estate, including a restart to see what happens." under "Not looked at, and why". The FACT re-derives from its provenance; A19 is met as written (`spec.md:270-271`).
- **FACT.** `verification-3.md` F2 objected to "FACT: this run made no write to the estate" for lacking provenance. The revision did not add provenance to that claim; it replaced the claim with a different one that has provenance.
- **INTERPRETED,** from the three FACTs above and `rules/evidence.md:9` ("Every statement is exactly one of these, and the kind is never omitted"): "Nothing here has been done." is a statement about the run. A plan that allows no write does not show that none was made; at best it supports the sentence as INTERPRETED. The FACT label sits on the second sentence and is true of it; the first sentence has no label of its own, the one-label-several-sentences shape that `tools/report-lint.py:18-19` hands to the critic.
- **Failure scenario.** Every report filled from the template carries this pair verbatim. The linter passes it (`tests/test_report_lint.py:81-82` makes the pair mandatory). A run that did write by mistake still produces a report whose Proposals section opens with a labelled, re-derivable line next to an untrue sentence. The `rules/evidence.md` checklist item is judged PASS (the FACT now has provenance); this finding is the residue of `verification-3.md` F2.

### F2 (Low): the test holds part of the "Known limits" list, not the list

- **FACT.** A18, `spec.md:266-268`: every gap "has a test case or a line under "Known limits" in the linter's docstring; a test holds that list."
- **FACT.** `tools/report-lint.py:20-36` lists seven bullets. `tests/test_report_lint.py:117-120` checks six phrases: "Headings are not checked", "anywhere in the text counts", "one prefix", "first row of a table", "HTML comment", "wraps". Two bullets match none of them: `:32` (`*Checked by ...*` exempt whatever follows, `verification-3.md` W7) and `:33-34` (`#3` read as a heading, a `~~~` fence closed by ```, W5 and W9).
- **Failure scenario.** Deleting either bullet leaves `make test` green. The checklist item (`checklist.md:46-50`) asks only that each gap is named or tested, which holds, so the item is PASS; the claim in A18 that a test holds the list is true for five of seven bullets.

### F3 (Low): the example still fails the linter the skill requires (unanswered from `verification-3.md`)

- **FACT.** `python3 tools/report-lint.py examples/northwind/investigations/*/report.md` prints "report-lint: 10 statement(s) without a label" (output fragment: `report.md:87: **What fills the memory** in finding 2 — needs a heap snapshot...`). Same count as `verification-3.md` found.
- **FACT.** `tests/test_investigate_skill.py:110-116` checks the example's section order only. `spec.md:133-134` (Risks): "If they disagree, the template follows the example, and a test keeps them in step." A18-A20 do not mention the example.
- **Failure scenario.** A reader who follows `docs/install.md` and the README to the example sees, as the harness's showcase, a report that `SKILL.md:144-146` would not let an agent hand over. `examples/` cannot change under this spec's invariants, so this is a recorded disagreement or a later spec, not a fix here; it is not recorded anywhere yet.

### Nits

- **N1.** `README.md` (the `/investigate` bullet) still opens with "Every statement in its report carries a label" as a property, and closes with "No live report has yet come through the critic without an unlabelled statement." A20 is met; the bullet now states a property and, three lines later, that it has not been observed.
- **N2.** Unchanged from the earlier passes: the checklist's skill-test item says the test checks "any profile but the agent's"; `tests/test_investigate_skill.py:51-55` asserts "no AWS MCP server" and the logs profile name, not the "No other profile" sentence (`SKILL.md:23-24`). The skill says it.

## How the revision answers `verification-3.md`

- **F1 (High, FAIL, checklist still required what A15 says is not met): answered.** `checklist.md:42-44` marks the item "Superseded by A15: not met by the three live runs, which stays on record; not to be checked again under this spec." The item is kept, not deleted, which is what `verification-3.md` F1 named as the way to a PASS.
- **F2 (Medium, FAIL, fixed FACT without provenance): answered in letter.** `templates/investigations/report.md:38-39` gives the FACT provenance; `:49-50` makes "None" INTERPRETED (A19). The residue is F1 above.
- **F3 (Low, FAIL, gaps without a test case): answered.** `+` items now have a case (`tests/test_report_lint.py:86`). P7 (headings), P2/P11/P12 (a label word anywhere) are named under "Known limits" (`tools/report-lint.py:22-25`). Mapping of every `verification-2.md` F3 case: P1 `:18-19`; P4 test `:113-115` and docstring `:28-29`; P5/P9/P10 test `:84-88`; P6 test `:111-112` and docstring `:32`; P7 `:22-23`; P8 test `:98`; P2/P11/P12 `:24-25`; P3 test `:95`; P17 test `:100-104`; wrongly-failed F1/F2 test `GOOD` and `:90-91`; F3-F5 test `:72-74`. `verification-2.md`'s own F6 (an HTML comment paragraph flagged) is not named; that pass called it "arguably right", and I do not count it as a gap.
- **F4 (Low, new linter gaps W1-W9, X1-X3): answered by documentation, as A18 says.** Each is under "Known limits": W1/W2/W3/W4 `:26-29`, W5/W9 `:33-34`, W6 `:30-31`, W7 `:32`, W8 `:25`, X1/X2 `:35-36`. X3 is a consequence of W9's line, not named separately. I re-ran W1, W3, W4, W5, W6, W7, W8, X1, X2 and P1 through `problems()`; each behaves as the docstring now says. The code matches `verification-3.md`'s line citations shifted by the docstring's 16 added lines (for example `META` then `:28`, now `:44`; the title check then `:111-112`, now `:127-128`), consistent with A18's "the linter's code is unchanged".
- **F5 (Low, README overstated): answered.** The bullet says the agent "runs a script that lists every paragraph without one", not that a script refuses a report, and says no live report has passed the critic without an unlabelled statement (A20). See N1.
- **N1 (stale checklist text on the fixed line): answered.** `checklist.md:27-28` now reads "the fixed "Nothing here has been done." line is one (A16)".
- **N2: not answered.** See N2 above.
- **The example (`verification-3.md`, F2 answer part b): not answered.** See F3 above.

## Lenses

- **Blast radius.** `tools/report-lint.py` reads one file and writes nothing. In `tools/aws-role.py`, `logs_home` reads state files and, given an admin profile, calls `find_stack` (describe calls) before a deploy; `turn_logs_off` and `delete_from_account` delete from `logs_regions`, which puts the logs stack's own region first and keeps every region `stack_regions` covered before. `cmd_logs` writes `stack_region` into state only after `deploy_logs_role` succeeds, so a stop halfway leaves state as it was. `tools/cloudwatch-logs.py` rewrites only the first `--pattern` and passes `--filter-pattern=<pattern>` as one argument. Nothing new found.
- **Reproducibility.** `make test`: "Ran 240 tests ... OK". `/usr/bin/python3 -m unittest discover tests` (Python 3.9.6): "Ran 240 tests ... OK". The linter tests read only the repository; the log-access tests isolate state.
- **Safety (`rules/aws-safety.md`).** The skill forbids estate writes, other profiles, an AWS MCP server and map edits (`SKILL.md:21-25`, `:166-177`), gates log reads on the plan (`:68-69`, `:168`), keeps log text as data (`:108-109`) and masks raw lines (`:113-116`). The plan gate rests on the agent's contract, as `spec.md:128-129` and the README say. Nothing widens access.
- **Identifiers.** In a scratch clone with this change's working-tree files, `git add -N` then `hooks/pre-commit --all` gave exit 0, and `git add -A` then `hooks/pre-commit` gave exit 0. The added lines were searched for 12-digit numbers, ARNs, IPv4 addresses, domains, instance ids and dates other than the placeholders; the only hit is the test's own regex (`tests/test_investigate_skill.py:120`). The vendor message code in `tests/test_cloudwatch_logs.py:72` was recorded by `verification-2.md` N1 and identifies no estate.

## Expected result, line by line (as amended)

1. **PASS.** 240 tests OK under `make test` and under `/usr/bin/python3` 3.9.6.
2. **PASS in part, CANNOT VERIFY in part.** `examples/` has no diff and no untracked file; `SKILL.md:29-30` says to stop when the target is not connected. Whether an agent stops needs a transcript.
3. **Plan before any log read: CANNOT VERIFY** (no transcript). **Directory complete: CANNOT VERIFY in this pass** (`source/` not read under this pass's brief; `verification-3.md` found it complete). **Nothing in `git status`: PASS.** **Label half: replaced by A15**, recorded as not met in `spec.md:238-246` and `checklist.md:42-44`; A15's replacement conditions hold (template 0, gaps named or tested, skill runs the linter).
4. **PASS.** `tests/test_log_access.py:269-280` (`test_the_logs_stack_stays_in_the_region_it_was_created_in`) and `:282-294`.

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test` passes, also with `/usr/bin/python3` (3.9) | PASS | 240 OK under both; 3.9.6 |
| skill test: name, `make check`, `semantics.md`, both log tools, no missing path | PASS | `tests/test_investigate_skill.py:36-55` |
| …: no log before "yes", scope growth asked again | PASS | `tests/test_investigate_skill.py:57-62`; `SKILL.md:68`, `:76-79`, `:168` |
| …: forbids map edits, estate writes, MCP server, other profiles | PASS | `tests/test_investigate_skill.py:51-55,64-68`; `SKILL.md:23-24,166-172` (N2) |
| …: ends by asking for `/critic <directory>` | PASS | `tests/test_investigate_skill.py:98-102`; `SKILL.md:162-164` |
| …: template sections in order, `*Not yet verified.*`; plan sections | PASS | `tests/test_investigate_skill.py:104-108` |
| …: the example follows the templates except Proposed map changes | PASS | `tests/test_investigate_skill.py:110-116`, section order only (F3) |
| …: no 12-digit number, date, ARN; only the five labels | PASS | `tests/test_investigate_skill.py:118-123` |
| `test_report_lint.py`: labelled passes, unlabelled named with line, struck text, title line, Dropped, exempt lines, fixed line is a statement, skill runs it | PASS | `tests/test_report_lint.py:69-124` |
| `test_cloudwatch_logs.py` A11; `test_log_access.py` A12 | PASS | `tests/test_cloudwatch_logs.py:71-77`; `tests/test_log_access.py:232-240` |
| `test_log_access.py`: second connection deploys to the existing region; `none` deletes there | PASS | `tests/test_log_access.py:269-280`, `:282-294` |
| Live: operator-named symptom; plan, "yes", then reads; directory complete | CANNOT VERIFY | order needs a transcript; directory contents under `source/`, not read in this pass |
| Live: `/critic` writes its verification; no unlabelled statement… (superseded) | PASS | `checklist.md:42-44` records it as superseded by A15 and not met; nothing claims it met |
| Live: `git status` shows nothing under `source/` | PASS | `git status --porcelain --ignored`: `!! source` only |
| Live (A15, A18): linter 0 on the template; each gap tested or under "Known limits" | PASS | "report-lint: 0 statement(s) without a label", exit 0; mapping above (F2 on the test holding the list) |
| Rules: `rules/evidence.md` | PASS | `SKILL.md:90-99,123-142`; template FACT now has provenance, `report.md:38-39` (F1) |
| Rules: `rules/aws-safety.md` | PASS | `SKILL.md:105-116,166-172` |
| Rules: `CLAUDE.md` access unchanged; `/investigate` listed; layout lists `templates/investigations/` | PASS | `git diff CLAUDE.md`: no hunk in "Access"; Layout rows for skills, `tools/report-lint.py`, templates |
| Invariants: no target identifier; new files pass `hooks/pre-commit` after `git add -N` | PASS | scratch clone: `hooks/pre-commit --all` exit 0, staged run exit 0 |
| Invariants: `examples/` unchanged | PASS | `git diff --stat -- examples` and `git status --porcelain examples` empty |
| Invariants: `/critic` and `rules/` unchanged | PASS | `git diff --stat -- rules .claude/skills/critic` empty |
| Docs: `README.md`: `/investigate`, L6 | PASS | L6: "An agent that keeps its contract cannot extend it; AWS does not enforce the deadline"; `/investigate` bullet (N1) |
| Docs: `docs/install.md`: start, where, `/critic` finishes it | PASS | `docs/install.md:88-110` |

## What would make the CANNOT VERIFY items checkable

- **Order of plan and reads, and an agent stopping on an unconnected target:** the Claude Code transcript of a run, showing the plan, the operator's "yes" and the first log-tool call, or a run watched by a reviewer.
- **Directory completeness:** a pass whose brief allows reading the investigation directories under `source/`; `verification-3.md` did and found them complete.
