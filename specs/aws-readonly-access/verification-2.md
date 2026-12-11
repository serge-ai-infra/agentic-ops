**Verdict:** DOES NOT SURVIVE
Worst load-bearing finding: on a Mac with no other AWS CLI profile (the spec's "clean Mac"), a new sign-in to the wrong account ends the run (`tools/aws-role.py:588-589`) instead of asking again, contrary to the checklist item and spec Flow step 3.

The data-read hole, the root/operator profile collision and the wrong-region stack delete found in `verification.md` are fixed (the data-read hole is confirmed live). One checklist FAIL remains (the wrong-account retry on a clean Mac). The other open items are the stale-entry delete-stack false success, orphaned profiles after an interrupted onboard, three reads missing from the Deny guard, and spec/code drift.

Scope: `git status --porcelain -uall`. One tracked change, `.gitignore` (`SPEC.md` -> `/SPEC.md`). Untracked: `.claude/skills/{critic,spec}/SKILL.md`, `CLAUDE.md`, `Makefile`, `iam/{readonly-role,operator-user}.yaml`, `tools/aws-role.py`, `tests/test_*.py`, `specs/aws-readonly-access/*`. The repo has no `rules/` directory (`ls rules`: "No such file or directory"), although `.claude/skills/critic/SKILL.md:16,50,88-89,107` and `.claude/skills/spec/SKILL.md:28,32,67,75` refer to it. This check therefore uses `CLAUDE.md`, the spec and the checklist only.

Live calls went through the agent profile of the operator's test target only (`agentic-ops-<target>`, read-only role) plus `make check TARGET=<target>`. Only describe/list/get calls were made, and calls expected to be denied. One of those was a `cloudformation delete-stack` on a made-up stack name, and it was denied. The operator-only commands (`onboard`, `login`, `disconnect`) were not run.

## Previous findings (`verification.md`): answered?

1. **High: user data and ECS overrides readable.** **Answered, confirmed live.**
   - The Deny now lists the missing calls (`iam/readonly-role.yaml:105-108`): `ecs:DescribeTasks`, `autoscaling:DescribeLaunchConfigurations`, `ec2:DescribeSpotInstanceRequests`, `ec2:DescribeSpotFleetRequests`.
   - `tests/test_readonly_role.py:50-53` checks them.
   - Live, each of these returns `... with an explicit deny in an identity-based policy`: `autoscaling describe-launch-configurations`, `ec2 describe-spot-instance-requests`, `ec2 describe-spot-fleet-requests`, `ecs describe-tasks`, `ec2 describe-launch-template-versions`.
   - The deployed role stack `agentic-ops-readonly` is `UPDATE_COMPLETE`.
2. **High: a root new sign-in overwrote the admin with the operator.** **Answered in code; not exercised live.**
   - A new sign-in now goes to a separate `...-admin` profile (`tools/aws-role.py:85-87,574`). `ensure_operator` writes `...-operator` (`:750`). The entry saves `admin_profile` = the root profile (`:997`).
   - `disconnect` (`:1161`) and the Reconnect `get-user` call (`:874`) therefore run as root.
   - `test_admin_profile_differs_from_operator` (`tests/test_aws_role.py:213-215`) checks that the names differ.
3. **Medium: stacks deleted in the wrong region.** **Answered for new entries; a residue remains (finding 2 below).**
   - The entry saves `stack_region` = home (`:994`). `disconnect` (`:1164`) and Reconnect (`:820,923`) use it.
4. **Medium: an interrupted onboard leaves a root-bound profile.** **Not answered (finding 3).**
5. **Low: Reconnect always asks for regions.** **Not answered.**
   - The spec's Expected result still says "no question when all are healthy". `:906` always asks.
6. **Low: guard misses Lambda config, live tail, command output.** **Answered for the named calls.**
   - `:109-111` add `lambda:GetFunctionConfiguration`, `logs:StartLiveTail` and `ssm:GetCommandInvocation`.
   - Live, `get-function-configuration` and `get-command-invocation` are refused by the explicit deny.
   - Similar calls are still missing from the Deny (finding 4).
7. **Low: absolute paths in the agent profile.** **Not answered.** `:711-713` still writes them. The PATH `python3` is now preferred over `sys.executable`.
8. **Low: `rules/*.md` missing.** **Not answered.**

## Findings

### Medium

1. **A wrong-account (or failed) new sign-in on a clean Mac ends the run.** (FAIL on the checklist, see below.)
   - `sign_in` builds `others` from existing non-harness profiles (`:575`). On a clean Mac that list is empty, so no menu is shown and `new_sign_in` runs directly (`:579-585`).
   - When it returns `None` (wrong account `:619-621`, `aws login` failed `:614-615`, CLI unusable `:622-623`), `:588-589` does `die("stopped; rerun make onboard.")`.
   - Failure scenario: the operator follows the spec from a clean Mac, and the browser is still signed in to another account. The message is right and `-admin` is removed. But the run exits: the operator must rerun `make onboard` and re-enter the target and environment, instead of being asked for the account again.
   - The spec says "on a failure the profile is removed and the sign-in menu comes back" (Flow step 3) and "only Ctrl-C stops" (step 0).
   - The retry works correctly when at least one other profile exists.
2. **`disconnect` reports success when the stack is not in the region it uses.**
   - `region = entry.get("stack_region") or entry.get("region")` (`:1164`). Entries written before this revision have no `stack_region` and fall back to `regions[0]`. On this Mac the `prod` entry of the test target has no `stack_region`. Its `region` happens to be where both stacks live (`describe-stacks` in that region: `UPDATE_COMPLETE` / `CREATE_COMPLETE`), so it is safe here.
   - Reconnect then makes the guess permanent: `home` falls back to `entry["region"]` (`:820`) and is written back as `stack_region` (`:923`). A `stack_state` of `absent` is shown only as "?" (`:854-855`), not as a problem.
   - The same false success happens when the admin deployed the role by hand (D6) in another region or under another stack name.
   - Why the success is false: `delete-stack` on a missing stack succeeds, and the `stack-delete-complete` waiter treats `ValidationError` as success (`verification.md`, finding 3). So `:1177` prints `OK role ... deleted` while the role and the operator user (who has a console password) remain.
   - Nothing checks `iam get-role` / `get-user` after the delete.
3. **Interrupted onboarding still leaves harness profiles that nothing removes.**
   - `new_sign_in` cleans up only on its own failures (`:624-631`). After a successful root sign-in into `...-admin`, a Ctrl-C, a deploy `die` (`:759`), or choosing an existing profile after declining the operator (`:992` back to `sign_in`) leaves `...-admin` bound to root with no entry. `disconnect` answers "not connected" (`:452`), and `sign_in`/Reconnect hide `agentic-ops-*` profiles (`:575,837`).
   - `operator_sign_in` writes the region into `...-operator` before signing in (`:771`). A stop at `:785` or Ctrl-C leaves a region-only profile.
   - Observed on this Mac (read from `~/.aws/config`, key names only):
     - one `agentic-ops-<other>-operator` with `login_session` ending `:root`, and no `source/<other>/aws.json`;
     - two region-only `agentic-ops-<other2>[-<env>]-operator` profiles, also with no state.
   - Which revision created them is UNKNOWN; this revision's code paths can create both kinds.

### Low

4. **The Deny guard is still missing reads that `ReadOnlyAccess` would grant (D3: "even if a broader policy is attached later").** These return data, and live they are refused only because no Allow names them ("no identity-based policy allows"), not by the explicit Deny:
   - `lambda:ListVersionsByFunction`: returns each version's `Environment.Variables`.
   - `ec2:GetLaunchTemplateData`: returns an instance's `UserData`.
   - `ssm:ListCommandInvocations --details`: returns command output.
5. **Spec D5 and the code name the operator profile differently.** For a non-root new sign-in the operator profile is `...-admin` (`:986`), not `...-operator` as D5 says. The comment at `:834-835` ("a new sign-in would reuse the operator's profile name") is stale.
6. **Ctrl-D at an arrow-key menu does nothing.** `select` reads raw keys and ignores `\x04` (`:273-286`). Ctrl-D stops the run only at typed prompts (`input()`, then `EOFError`, then "stopped." at `:1229-1231`). `q` and Ctrl-C do stop at menus.
7. `CLAUDE.md:4` refers to `README.md`, which does not exist.

Identifiers (harness lens): none found. A grep of all untracked files and `.gitignore` found:
- no 12-digit numbers other than `123456789012`, `111111111111` and `222222222222`;
- no ARNs other than those with `123456789012`;
- no IPs, hostnames or real target names;
- no dates other than `2026-05-14` and the IAM/CFN version strings.

## Checklist

### Tests
- PASS. `make test` ran 38 tests, `OK`.
- PASS. `tests/test_readonly_role.py`:
  - `:31-36`: read verbs only, no service-wide `*`.
  - `:43-55`: all 15 deny names in the checklist.
  - `:57-60`: `Default: 43200`, which matches `iam/readonly-role.yaml:18`.
  - `:38-41`: no Allow is covered by a Deny.
- PASS. `tests/test_aws_role.py` covers:
  - names with and without env: `:22-26`
  - replace vs add: `:44-54`
  - durations, including `0`, `13h`, `abc`: `:58-67`
  - serve / renew / 15m floor / ended / none: `:75-107`
  - deadline cap: `:90-93`
  - "make login" in the messages: `:95-107`
  - 12 digits: `:37-40`

### Live
- CANNOT VERIFY. `make onboard` with no arguments. Code: `ask_names` `:946-969`, `finish_onboard` `:1004-1014`. Needs an operator transcript.
- PASS (code). A bad name, an 11-digit ID and an unknown region are asked again through `ask_until` (`:933,606-607,702-703`). The `test_ask_until_asks_again` and `test_regions_problem` tests cover this. Not run live (operator-only).
- **FAIL** (code). Wrong account: the message (`:620`) and the removal of `-admin` (`:626-630`) are right. On a Mac with no other profile the run exits (`:588-589`) instead of asking again (finding 1). Making the live part checkable needs an operator transcript on a Mac with and without other profiles.
- PASS (code). Root says "no" to the operator: `ensure_operator` returns `None` (`:754-755`), and `cmd_onboard` loops back to `sign_in` (`:988-992`). Not run live.
- PASS (code) for typed prompts. Menus ignore Ctrl-D (finding 6). Not run live.
- PASS (live). `make check TARGET=<target>`: `<target> (agentic-ops-<target>), session 46m left, regions us-east-1:`, then four `OK` lines (assumes the role `arn:aws:sts::<account>:assumed-role/agentic-ops-readonly/agentic-ops`, can describe, cannot read secrets, cannot read task definitions).
- PASS (code and tests; observed live in `verification.md`). After the session ends the profile names `make login`: `:163-165` and `test_after_the_deadline_names_make_login`. Not re-run: the only expired session is on a profile outside this run's pinned wrapper. `make check` reports it as `session expired ... FAIL no live session: run make login TARGET=<target> ENV=prod`.
- CANNOT VERIFY. Root onboard creates the user and `make check` passes. The live state shows both operator profiles bound to `user/agentic-ops-operator`, the operator stack `CREATE_COMPLETE`, and `make check` passing. Needs a transcript of a root onboard through the new-sign-in path.
- PASS (code). `make login` with a root operator profile: `:1034-1036` names `make onboard`.
- PASS (code; observed live in `verification.md`). `echo | make login` refuses: `need_tty` at `:1018` runs first. Not re-run (operator-only command).
- CANNOT VERIFY. `DURATION=20m` renewal. Needs the operator's `make login ... DURATION=20m`, then an agent call at about 16m with the cache `Expiration` read before and after.
- CANNOT VERIFY. Reconnect with the admin signed out: `:824-844` offers existing profiles and checks the account, and nothing recreates on that path. Needs an operator transcript.
- CANNOT VERIFY. Reconnect on a healthy connection: the code has no deploy on `same` (`:852-853`); `merge_entry` replaces the entry (`:924`). Live `aws.json` has one entry per env. Needs a transcript.
- CANNOT VERIFY. "template differs" then "template current" (`:848-853`, `update_stack` `:799-808`). The stack's `UPDATE_COMPLETE` is consistent with it. Needs a transcript.
- CANNOT VERIFY. Operator signed out: `:884-888` offers the password, and the reset happens only on "I forgot", with a typed "yes" to replace (`:733`). Needs a transcript.
- CANNOT VERIFY, at risk (finding 2). `make disconnect`: `:1151-1206`. Needs an operator run, then read-only `iam get-role --role-name agentic-ops-readonly` from an admin profile.

### Rules
- PASS. The agent profile holds only `credential_process` (`:714-716`). Live, both agent sections hold `credential_process` and `region` only.
- PASS. `tests/test_operator_user.py:16-28`.
- PASS. The password goes through a `mkstemp` file (0600) via `--cli-input-json file://` (`:736-743`).
- PASS. No long-lived keys: no `CreateAccessKey`, and `aws_access_key_id` is only read (`:309`).
- PASS. Every write and install comes after a typed "yes":
  - brew `:480,489,499`
  - role deploy `:651`
  - operator deploy `:754`
  - stack update `:802`
  - password replace `:733`
  - delete `:1163`
- PASS. `need_tty` guards onboard, login and disconnect (`:973,1018,1152`). `make check` ran here without a TTY.

### Invariants
- PASS. No target identifiers in the diff (grep above).
- PASS. `git status --ignored`: `source` is ignored (`.gitignore:2`). After the live runs there are no new tracked or untracked paths beyond the change itself.
- PASS. Session caches are `-rw-------` (`session.json`, `session-prod.json`), written by `write_private` with mode 0600 (`:401-408`). The `.lock` files are 0644 and hold nothing.

### Docs
- PASS. The docstring `:1-41` and `make help` cover onboard, login, check, disconnect and test, plus `TARGET`, `ENV`, `DURATION`.
- PASS. `CLAUDE.md:9` says `make onboard`, and `bootstrap` appears in no file except the specs.

## Expected result, line by line
- `make test`: matches (38 OK).
- `make onboard`: not observed (operator-only).
- `make check`: matches the format and has four `OK` lines.
- After DURATION: matches by code and tests; seen live in `verification.md`.
- `echo | make login`: matches by code; seen live in `verification.md`.
- Reconnect: not observed. The code always asks for regions, against "no question when all are healthy" (previous finding 5).
- `make disconnect`: not observed. Finding 2 can make it report a deletion that did not happen.
- `git status`: matches.

## What would make each CANNOT VERIFY checkable
The operator runs the following in a terminal and keeps the transcripts under `source/` with account IDs redacted:

1. `make onboard` with no arguments on a Mac with no other profiles. This covers finding 1 as well.
2. A root onboard through the new-sign-in path.
3. `make login DURATION=20m`, with the agent's call at about 16m.
4. Reconnect while healthy, after a template edit, with the admin signed out, and with the operator signed out.
5. `make disconnect`, followed by an admin's read-only `iam get-role` / `iam get-user`.
