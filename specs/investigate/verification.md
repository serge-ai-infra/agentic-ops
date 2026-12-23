**Verdict:** DOES NOT SURVIVE
Worst load-bearing item: Expected result 3, last bullet, and the checklist's second Live item. All three live verifications found statements without a label. The spec defines that as a failure of this spec. A4 is the fix for it, and no critic has checked a report written under A4.

The code, the tests, the templates, the docs and the invariants hold. The FAIL is the acceptance criterion the spec set for its own live runs. A6 records it and leaves it as written. Three more findings: one Medium, on `CLAUDE.md` and `/critic`; one Low, on L7 and state written before this change; three Nits.

Change mode, `specs/investigate/`, first pass. Scope: `git diff` (five tracked files: `CLAUDE.md`, `README.md`, `docs/install.md`, `tests/test_log_access.py`, `tools/aws-role.py`), plus the untracked `.claude/skills/investigate/SKILL.md`, `templates/investigations/plan.md` and `report.md`, `tests/test_investigate_skill.py` and `specs/investigate/`. `specs/port-terraform-rule/` was not judged. The contract is the spec's Expected result as amended by A1-A6.

The live runs are two investigation directories outside git. This file describes them by kind and count only. No AWS call was made for this pass. `make check` ran for the fictional target only.

## Findings

### F1 (High, FAIL): every live report had statements without a label when it was first checked

- **FACT.** The first live run has two verifications. Both are `SURVIVES WITH CORRECTIONS`, and both list label defects. The first lists an unlabelled title that stated an ASSUMPTION as the outcome; "Failure it causes" lines with no label; and four places in Not covered and Open questions (its `verification.md`, the claim table and the section "Label defects"). The second pass, after the revision, lists the title again (still unlabelled), a "Dropped" line with no label, and an UNKNOWN without its label in Root cause (its `verification-2.md`, the section "Remaining label defects").
- **FACT.** The second live run has one verification, `SURVIVES WITH CORRECTIONS`. Its claim table marks five statements "Unlabelled": the title, one line of Not covered, and three Dropped lines in Open questions.
- **FACT.** The same three files say that every evidence file starts with its command. That half of the criterion holds.
- **FACT.** Expected result 3: "a finding that the report has an unlabelled statement, or an evidence file without its command, is a failure of this spec". The checklist's second Live item repeats it. A6: "by the letter of Expected result 3, a failure of this spec. Recorded, not reworded … no live run has yet tested A4."
- **OBSERVED** in the files. The second run was done under A1 and A2 (A4 says so). Its report was then revised after its only verification. The revision added a `**Title rests on:** FACT …` line and `**Dropped** (<label>, …)` lines, the slots A4 added. No `verification-2.md` sits next to it. So the only report written in A4's form has not been checked by a critic.
- **Failure scenario.** The skill is accepted on the strength of tests that check its text (`tests/test_investigate_skill.py:78-96`). The spec's own Risks say this is not enough: "only the live run and the critic show that an agent follows them". The next real report then carries an unlabelled title, as both live reports did. Both times the unlabelled title was the sentence that stated an ASSUMPTION or a refuted claim as the outcome, and the title is the line a reader acts on.
- **What would turn this into a PASS:** a live run under the current skill and template whose first Report-mode verification finds no unlabelled statement and no evidence file without its command.

### F2 (Medium): `CLAUDE.md` now ties every log read to an agreed plan, and `/critic` has none

- **FACT.** `CLAUDE.md:34-36` (as changed): "Reading chosen logs while a log session is open, within a plan the operator agreed to". `CLAUDE.md:51-52` adds, under "Only after the operator's yes": "Reading logs for an investigation. `/investigate` proposes the plan first".
- **FACT.** `/critic` is unchanged (`git diff --stat` does not list it). Its Report mode tells the verifier to "Re-run the cited command … against the same or fresher raw data" (`.claude/skills/critic/SKILL.md`, "Re-derive, don't re-read", step 1). It proposes no plan and waits for no "yes".
- **OBSERVED** in the files. The first live run's `verification.md` says, in its opening lines, that the critic fetched two adjacent days of load-balancer logs, about 34 MB in all. The investigation's `plan.md` budget said "No new download". The folder times agree: two day folders were created after the plan's recorded time and before the verification was written. The investigating agent's evidence files are all dated before those folders.
- **Failure scenario.** Under `CLAUDE.md` as changed, a critic in Report mode has two options. It can stop before re-deriving from logs, which turns every log-based FACT into CANNOT VERIFY. Or it can read logs outside any agreed plan, which `CLAUDE.md` now forbids. The first live verification took the second option. That was the right check: it refuted the report's "every half hour" pattern. Under the new wording it is also a breach of contract. Neither the spec (D1 to D9) nor `CLAUDE.md` says whether the critic's reads fall under the investigation's plan, need their own "yes", or are exempt. Nothing is widened: the logs role still limits which logs can be read. The gap is in the contract.

### F3 (Low): L7 is fixed only for log access chosen after this change

- **FACT.** `logs_home` (`tools/aws-role.py:1384-1395`) finds the shared stack only through `logs.stack_region`. It reads that key from this connection's state, then from other connections to the same account. If no connection has it, it falls back to this connection's own `stack_regions(entry)[0]`. Only `cmd_logs` writes the key (`tools/aws-role.py:1478`), so no state written before this change has it.
- **FACT**, tried in a scratch directory by loading `tools/aws-role.py` with `SOURCE` pointed at fabricated state. Connection A, home region X, had logs chosen and no `logs.stack_region`. `logs_home` for connection B, home region Y, returned Y. With the key added to A, it returned X.
- **OBSERVED.** On this machine, the one connected state that has logs chosen has no `logs.stack_region` key. Only key presence was read.
- **Failure scenario.** This is exactly the case L7 describes (`specs/log-access/verification-3.md`, L7). A second connection to an account whose log access was chosen before this change, with another home region, runs `make logs`. It deploys a new stack in its own region, and the deploy fails on the role name, which is global. The fix takes effect only after the first connection runs `make logs` again and writes the key. The new test covers only state that already has the key (`tests/test_log_access.py:259-261`). D9 says the region is "kept in the state of each connection that uses it", and says nothing about state that predates it. It fails closed, as L7 did.

### Nits

- **N1.** `CLAUDE.md`, Layout: the `templates/` row says "map, investigation plan and report". The checklist asks that the layout list `templates/investigations/`, and the path itself is not named. The meaning is there; this is a wording gap, not a FAIL.
- **N2.** `README.md`: `/investigate` appears in the "How it works" diagram (`README.md:52-53`) and in the roadmap row. The "What this does about it" bullets do not mention it.
- **N3.** `tests/test_investigate_skill.py:43` checks only paths in backticks with no space. So `tools/cloudwatch-logs.py groups --target <target>`, the `make` targets and `/map` are not covered by the test. They were checked by hand and all exist: `tools/cloudwatch-logs.py:84-86` (`groups`, `--target`); `tools/alb-logs.py:184-201` (`fetch`, `--max-mb`, `query`, `--count-by`, `--limit`); `Makefile` targets `check`, `login`, `onboard`; `.claude/skills/map/`.

## Lenses: tried, nothing found

- **Reading logs before the "yes".** Step 0 runs `make check`, and with a log session open that call reads up to one event per chosen group to probe access (`tools/aws-role.py:1652-1659`). The output is discarded and never shown, and the probe predates this change. `cloudwatch-logs.py groups` reads only local state (`tools/cloudwatch-logs.py:99-103`), and `alb-logs.py fetch` prints the size and stops above `--max-mb` before downloading (`tools/alb-logs.py:125-128`). The gate in the text is `SKILL.md:68-69` and `:168`. The plan's time cannot be enforced by code. The spec says so (Risks).
- **Writes to the estate, map edits, other profiles.** `SKILL.md:169-172` forbids each of them. The only writes the skill names are the investigation directory (`SKILL.md:71-74`, `:111-121`). Map changes go into the report as proposals (`SKILL.md:135-137`). `allowed-tools` omits `Agent` (test at `tests/test_investigate_skill.py:39-40`).
- **Estate data in tracked files.** `SKILL.md:176-177` forbids it, raw logs stay under `source/` (`SKILL.md:115-116`), and `source` is gitignored (`.gitignore:2`). The diff and the new files were searched for the live runs' host, service, region, address and date strings: none found. Placeholders only (`northwind`, an invented second target name, AWS region names in tests).
- **Blast radius of the `aws-role.py` change.** `delete_from_account` (`:1751-1752`) only reorders where it looks first and still covers every region it covered before. `delete_later` (`:1783-1785`) names the logs stack's own region. The operator-stack check in `cmd_logs` (`:1471`) now uses the logs home instead of this connection's home. When one connection created both stacks, that is the same region. No case found where this is a regression.
- **Reproducibility.** The tests isolate state in a temporary directory (`tests/test_log_access.py:70-74`), and nothing reads the environment.

## Expected result, line by line

1. **PASS.** `make test`: 223 tests OK. `/usr/bin/python3 -m unittest discover tests` on Python 3.9.6: 223 OK. The 13 tests in `test_investigate_skill.py` pass.
2. **PASS in part, CANNOT VERIFY in part.** `make check TARGET=northwind` prints "northwind: not connected (run make onboard TARGET=northwind)" and exits 2. `SKILL.md:29-30` tells the agent to stop and ask. `examples/` has no diff and no untracked file. Whether an agent in Claude Code actually stops and says so needs a session transcript, and none is among the artifacts.
3. **Plan in the conversation before any log call: CANNOT VERIFY.** This needs a transcript. What the files show:
   - Second run: the time in `plan.md` comes before the two day folders fetched for it (about one minute later) and before every file in its `evidence/`.
   - First run: every evidence file is dated a few minutes after the plan's time, and the plan budgets no new download.
   - But the first plan says "The operator named no symptom". The agent proposed it from logs it had read while testing the tools before the plan. So the first run does not meet "a real symptom the operator names". The second plan says only that its question came from the first report's Open questions, not who named it.

   **Directory complete: PASS.** Both have `plan.md` with an approval time, `report.md` with all six `##` sections of the template in order plus the Investigated, Window, Evidence and Scope lines, and `evidence/` files that each start with their command. The first report predates A4's `**Title rests on:**` slot.

   **Nothing in `git status`: PASS.**

   **Critic: FAIL** (F1).
4. **PASS**, with the limit in F3. `tests/test_log_access.py:259-270`: the second connection deploys to the existing stack's region, and `none` deletes it there.

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test` passes, also with `/usr/bin/python3` (3.9) | PASS | 223 OK under both; `/usr/bin/python3` is 3.9.6 |
| `test_investigate_skill.py`: name, `make check`, `semantics.md`, both log tools, no missing path | PASS | `tests/test_investigate_skill.py:36-55`; gaps in the path test checked by hand (N3) |
| …: no log before "yes", scope growth asked again | PASS | `tests/test_investigate_skill.py:57-62`; `SKILL.md:68`, `:76-78`, `:168` |
| …: forbids editing map files, writes to the estate, AWS MCP server, other profiles | PASS | `tests/test_investigate_skill.py:51-55,64-68`; `SKILL.md:21-25,169-172` |
| …: ends by asking for `/critic <directory>` | PASS | `tests/test_investigate_skill.py:98-102`; `SKILL.md:162-164` |
| …: report and plan templates have their sections in order, and the `*Not yet verified.*` line | PASS | `tests/test_investigate_skill.py:104-108`; `templates/investigations/report.md:16-65`, `plan.md:7-31` |
| …: the example follows the templates, except Proposed map changes | PASS | `tests/test_investigate_skill.py:110-116` |
| …: no 12-digit number, date or ARN; only the five labels | PASS | `tests/test_investigate_skill.py:118-123` |
| `test_log_access.py`: second connection deploys to the existing stack's region; `none` deletes there | PASS | `tests/test_log_access.py:259-270` (limit: F3) |
| Live: investigation on an operator-named symptom; plan, "yes", then reads; directory complete | CANNOT VERIFY | order not visible in files; first run's symptom not named by the operator; directories complete (Expected result 3) |
| Live: `/critic` writes its verification; no unlabelled statement, no evidence file without its command | FAIL | F1: all three live verifications report unlabelled statements |
| Live: `git status` shows nothing under `source/` | PASS | no `source` path in `git status --porcelain`; `.gitignore:2` |
| Rules: `rules/evidence.md` | PASS | `SKILL.md:90-94,128-129,138-139`; `templates/investigations/report.md:11-14,33-35` |
| Rules: `rules/aws-safety.md` | PASS | `SKILL.md:108-109,113-116,133-134,168-171` |
| Rules: `CLAUDE.md` access steps unchanged; `/investigate` listed; layout names the templates | PASS | the diff leaves the Access section alone; Layout lists `/investigate` (N1 on the path); see F2 on the new log-read wording |
| Invariants: no target identifier; new files pass `hooks/pre-commit` after `git add -N` | PASS | scratch clone with the working-tree files and connected accounts' state visible: `git add -N`, `hooks/pre-commit --all`, exit 0, no output |
| Invariants: `examples/` unchanged | PASS | `git diff` and `git status --porcelain examples` empty |
| Invariants: `/critic` and `rules/` unchanged | PASS | `git diff --stat` lists neither |
| Docs: `README.md`: `/investigate`, L6 fixed | PASS | `README.md:32-33` (L6), `:52-53` (N2) |
| Docs: `docs/install.md`: how to start, where it is written, `/critic` finishes it | PASS | `docs/install.md:88-110` |

## What would make the CANNOT VERIFY items checkable

- **Order of plan and reads, and the agent stopping on an unconnected target:** the Claude Code transcript of each run, showing the plan, the operator's "yes" and the first log-tool call, or a run with a reviewer watching.
- **An operator-named symptom:** a live run whose `plan.md` quotes the operator's or a ticket's words as the original, as the template asks (`templates/investigations/plan.md:9`).
