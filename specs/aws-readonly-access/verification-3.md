**Verdict:** DOES NOT SURVIVE
Worst load-bearing finding: after a Reconnect replaces a lost root admin sign-in with an existing profile, `make disconnect` signs out and deletes that profile, which the harness did not create (`tools/aws-role.py:920,1015,1292-1299`). Two checklist items FAIL: orphan cleanup and Ctrl-D.

What needs correcting: carry `admin_profile_created` correctly when the admin profile is swapped; find connected targets before `source` exists; stop at Ctrl-D in menus. The three verification-2 corrections that were load-bearing (wrong-account retry, disconnect false success, orphan profiles) are answered in code.

Scope: `git status --porcelain`. One tracked change: `.gitignore` (`SPEC.md` -> `/SPEC.md`). Untracked: `.claude/skills/{critic,spec}/SKILL.md`, `CLAUDE.md`, `Makefile`, `iam/{readonly-role,operator-user}.yaml`, `tools/aws-role.py`, `tests/test_*.py`, `specs/aws-readonly-access/*`.

There is no `rules/` directory (`ls rules`: "No such file or directory"), although both skills refer to `rules/*.md`. This check therefore uses `CLAUDE.md`, the spec and the checklist only.

Live calls:
- Only through the agent profile of the operator's test target (`agentic-ops-<target>`, read-only role), plus `make check TARGET=<target>`.
- Describe/list/get calls only, no writes.
- Operator-only commands (`onboard`, `login`, `disconnect`) were not run.
- Statements marked **operator-reported** come from transcripts the operator ran and pasted. The critic did not observe those runs.

## Previous findings (`verification-2.md`): answered?

1. **Medium: a wrong-account sign-in on a clean Mac ends the run.** **Answered.**
   - With no other profiles, `sign_in` now loops back to `new_sign_in` with what was typed (`:608-619`) instead of calling `die`.
   - Tested by `test_failed_new_sign_in_on_a_clean_mac_asks_again` (`tests/test_aws_role.py:241-258`).
2. **Medium: `disconnect` reports a deletion that did not happen.** **Answered.**
   - `delete_from_account` (`:1244-1268`) looks for each stack in `stack_regions` (`:819-826`: stack_region, region, regions, us-east-1) and deletes it where it is found.
   - It then asks IAM (`iam_exists`, `:844-852`).
   - If anything is left, `cmd_disconnect` exits non-zero and keeps the profiles and the entry (`:1285-1288`).
   - Tested at `tests/test_aws_role.py:292-304`.
   - Residue: Reconnect still saves the guessed region as `stack_region` when no stack is found (`:923,1015`). This is harmless now that disconnect searches every region and IAM has the last word.
3. **Medium: interrupted onboards leave profiles behind.** **Answered for the normal case.**
   - `clean_orphans` (`:432-458`) runs at the start of `onboard`.
   - Operator-reported: three orphan profiles were listed and removed on "yes".
   - Consistent with that, `~/.aws/config` now holds only four `agentic-ops-*` sections (section names read only), and the entries name all four.
   - A new gap: finding 2.
4. **Low: the Deny guard misses three reads.** **Not answered.**
   - `iam/readonly-role.yaml:87-111` is unchanged on this point.
   - Live, `lambda list-versions-by-function`, `ec2 get-launch-template-data` and `ssm list-command-invocations --details` are each refused with "because no identity-based policy allows", not by the explicit deny.
   - So `ReadOnlyAccess` attached later would expose Lambda environment variables, instance user data and command output.
5. **Low: spec D5 and the code name the profiles differently.** **Answered in the spec.** D5 now names `...-admin`. Two stale texts remain:
   - the comment at `:909-910` ("a new sign-in would reuse the operator's profile name");
   - the docstring at `:20`, which presents `-operator` as the operator's sign-in in every case.
6. **Low: Ctrl-D does nothing at a menu.** **Not answered.** `select` (`:273-286`) still ignores `\x04`. This is now marked FAIL against the checklist item (see below).
7. **Low: `CLAUDE.md:4` refers to `README.md`.** **Not answered.** `ls README.md`: "No such file or directory".

Still open from `verification.md`:
- The absolute interpreter and script paths in the agent profile (`:742-744`).
- The missing `rules/*.md`.

The "Reconnect always asks for regions" finding is answered: it asks only on a typo or a region that is not enabled (`:989-1001`).

## Findings

### High

1. **`disconnect` deletes the operator's own profile after an admin swap.**
   - On a root onboard through New sign-in, the entry gets `admin_profile_created: True`, because `admin != operator` (`:1091`).
   - When Reconnect cannot refresh that admin, the operator picks an existing non-harness profile (`others`, `:912-913`).
   - The entry is then rewritten with `admin_profile=<picked>` (`:920`) and saved (`:1015`), but `admin_profile_created` stays `True`.
   - `cmd_disconnect` then runs `aws logout --profile <picked>` and `remove_profile(<picked>)` (`:1292-1299`). It does this even when the operator answers "no" to deleting the role.

   Failure scenario:
   - Root onboard, then the root sign-in lapses.
   - At Reconnect the operator declines the refresh and picks `default` (or a company admin/SSO profile) for the same account.
   - Later, `make disconnect` signs that profile out and removes its `[profile default]` section from `~/.aws/config`. The harness never owned that profile.
   - The checklist covers this path only up to "goes on with one for the same account". No test covers it.
   - The live entries on this Mac predate `admin_profile_created`, so they are not exposed today.

### Medium

2. **Orphan cleanup lists connected targets' profiles when `source` is missing.** (FAIL, see the checklist.)
   - `cmd_onboard` calls `clean_orphans` (`:1066`) before `ensure_source` (`:1070`).
   - `all_targets` returns `[]` when `REPO/source` does not exist (`:472-475`).
   - So in a fresh clone or a moved repo, every `agentic-ops-*` profile is listed under "Profiles from an unfinished onboard (no connection uses them)" (`:445`), even though the state is still in `~/.agentic-ops/source`. The same happens when `AGENTIC_OPS_HOME` differs.
   - On "yes", the profiles are removed and the sessions signed out, so the agent loses access to every connected target.
   - `test_nothing_connected_means_every_own_profile_is_left_over` (`tests/test_aws_role.py:316-317`) encodes the premise, but not where "nothing connected" comes from.
   - A moved or re-cloned repo is already a known scenario (absolute paths, `verification.md` finding 7).

### Low

3. Deny guard gaps: previous finding 4, live evidence above.
4. Stale comment and docstring: previous finding 5.
5. `README.md` is missing: previous finding 7.

Identifiers (harness lens): none found. A grep of every untracked file and `.gitignore` found:
- no 12-digit numbers other than `123456789012`, `111111111111` and `222222222222`;
- no ARN except a template string (`:668`) and `<account>` in the spec;
- no IPs other than the RFC 5737 range in `CLAUDE.md`;
- no dates other than `2026-05-14` and the policy/template version strings;
- no real target name and no domains outside AWS, Homebrew and `example.com`.

## Checklist

### Tests
- PASS. `make test`: `Ran 44 tests ... OK`.
- PASS. `tests/test_readonly_role.py`:
  - `:31-36`: read verbs only, no service-wide `*`.
  - `:43-55`: all 15 names in the checklist.
  - `:57-60`: `Default: 43200`, which matches `iam/readonly-role.yaml:18`.
- PASS. `tests/test_aws_role.py` covers names, replace vs add, durations (`0`, `13h`, `abc` refused), the serve/renew/15m/ended/none plan, the deadline cap, "make login" in the messages and 12-digit IDs. The line references in `verification-2.md` still hold.

### Live
- CANNOT VERIFY. `make onboard` with no arguments (`ask_names` `:1038-1061`, `finish_onboard` `:1097-1107`). Needs a transcript on a Mac with no AWS profiles.
- PASS (code and tests; not run live). Bad name, 11-digit ID and unknown region are all asked again through `ask_until`: `:1025`, `:636-637`, `:733-734`, `:996`.
- PASS (code and test; not run live). Wrong account:
  - the message is printed (`:651-652`);
  - `-admin` is signed out and removed (`:657-661`);
  - the run asks again, including on a clean Mac (`:614-619`, test `:241-258`).
- PASS (code; not run live). Root, "no" to the operator user: `ensure_operator` returns `None` (`:785-786`), and the onboard loops back to `sign_in` (`:1081-1085`).
- **FAIL.** Orphan cleanup.
  - In the normal case the listing and removal work (`:432-458`; operator-reported: three removed on "yes").
  - But "profiles of connected targets ... are never listed" does not hold when `source` is absent at the time of the check (finding 2).
- **FAIL.** "Ctrl-D at any question prints 'stopped.'"
  - Typed prompts raise `EOFError`, and `main` prints "stopped." (`:1336-1338`).
  - Arrow-key menus run in cbreak mode, where Ctrl-D arrives as `\x04`, and `select` ignores it (`:273-286`). The menu stays and nothing is printed.
  - No traceback, but the item is not met.
- PASS (live). `make check TARGET=<target>` printed `<target> (agentic-ops-<target>), session 43m left, regions us-east-1:`, then four `OK` lines (`assumes the role arn:aws:sts::<account>:assumed-role/agentic-ops-readonly/agentic-ops`, can describe infrastructure, cannot read secrets, cannot read task definitions).
- PASS (code and tests; observed live in `verification.md`).
  - After the session ends, the profile error names `make login` (`:163-165`).
  - Live, the expired `prod` entry shows `FAIL no live session: run make login TARGET=<target> ENV=prod` in `make check`.
  - Not re-run through the profile: the wrapper is pinned to the live profile.
- CANNOT VERIFY. Root onboard creates the user and `make check` passes.
  - Live: the operator stack is `CREATE_COMPLETE`, both entries have `operator_user: true`, and `make check` passes.
  - Needs a transcript of a root onboard through New sign-in.
- PASS (code). `make login` with a root operator profile: `:1127-1129` names `make onboard`.
- PASS (code; observed live in `verification.md`). `echo | make login` refuses: `need_tty` runs first (`:1111`, `:353-356`). Not re-run here (operator-only command).
- CANNOT VERIFY. `DURATION=20m` renewal. Needs the operator's `make login ... DURATION=20m`, then an agent call at about 16m, with the cache `Expiration` read before and after.
- CANNOT VERIFY. Reconnect with the admin signed out.
  - Code: `:908-920` offers existing profiles, refuses another account or the operator user, and recreates nothing.
  - Finding 1 is a consequence of this path.
  - Needs a transcript.
- PASS (code; not run live). Reconnect while the browser is signed in as the operator user:
  - the warning comes before the refresh (`:895-897`);
  - an admin bound to the operator user is marked ✗ with the repair steps (`:904-911`).
- PASS (code; live run operator-reported). Healthy Reconnect:
  - Code: no deploy on `same` (`:933-934`), no password path while the operator probes OK (`:951-952`), and regions are not asked (`:998-1001`).
  - Operator-reported: every line ✓ and no question.
  - Observed: `aws.json` holds one entry per env.
- PASS (code; not run live). `REGIONS=`: a valid list is marked ↻ and saved, and the agent profile region follows `regions[0]` (`:990-992,1008,1015`). `eu-west-9` is asked again (`:993-997`).
- PASS (code; live corroborated, operator-reported).
  - Code: "template differs" leads to an update after "yes", and a match shows "template current" (`:929-934`, `:866-875`).
  - Operator-reported: drift was shown and updated on "yes", and a later Reconnect was all ✓.
  - Observed: the role stack is `UPDATE_COMPLETE`, last updated on the day of this check.
- PASS (code; not run live). Operator signed out: the menu offers the existing password first (`:965-969`). A reset happens only on "I forgot", and replacing an existing password still needs a typed "yes" (`:764`).
- CANNOT VERIFY. `make disconnect`, code `:1271-1312`. Needs an operator run, then a read-only `iam get-role` / `get-user` from an admin profile. Finding 1 applies.
- PASS (code and tests). An entry without `stack_region`: the stack is found in another region, and a role left in IAM is reported, exits non-zero, and keeps everything local (`:1258-1265,1285-1288`; tests `:292-304`).

### Rules
- PASS. The agent profile holds only `credential_process` and `region` (live key names; `:745-747`).
- PASS. `tests/test_operator_user.py` and `iam/operator-user.yaml:22-35`.
- PASS. The temporary password goes through a `mkstemp` file and `--cli-input-json file://` (`:766-774`).
- PASS. No `CreateAccessKey` anywhere. `aws_access_key_id` is only read (`:309`).
- PASS. Every write and install comes after a typed "yes":
  - brew `:509,518,528`
  - role deploy `:682`
  - operator deploy `:785`
  - stack update `:869`
  - password replace `:764`
  - delete `:1283`
  - orphan removal `:448`
- PASS. `need_tty` guards onboard, login and disconnect (`:1065,1111,1272`). `make check` ran here without a TTY.

### Invariants
- PASS. No target identifiers (grep above).
- PASS. `source` is a gitignored symlink (`.gitignore:2`), and `git status` shows nothing beyond the change.
- PASS. `session.json` and `session-prod.json` are `-rw-------`, and `write_private` uses 0600 (`:401-408`).

### Docs
- PASS. The docstring `:1-41` and `make help` (`Makefile:7-21`) describe onboard, login, check, disconnect, test, `TARGET`, `ENV` and `DURATION`. Stale wording at `:20` (Low 4).
- PASS. `CLAUDE.md:9` says `make onboard`.

## Expected result, line by line
- `make test`: matches.
- `make onboard`: not observed.
- `make check`: matches.
- After DURATION: matches (code and tests; earlier live run).
- `echo | make login`: matches (code; earlier live run).
- Reconnect: matches per code and the operator's report.
- `make disconnect`: not observed; finding 1 can remove a profile that is not the harness's.
- `git status`: matches.

## What would make each CANNOT VERIFY checkable
Operator transcripts, with account IDs redacted and kept under `source/`:
1. `make onboard` with no arguments on a Mac with no profiles.
2. A root onboard through New sign-in.
3. `make login DURATION=20m`, plus the agent's call at about 16m with the cache `Expiration` before and after.
4. Reconnect with the admin signed out.
5. `make disconnect`, followed by an admin's read-only `iam get-role` / `iam get-user`.
