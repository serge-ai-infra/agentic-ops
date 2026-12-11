**Verdict:** DOES NOT SURVIVE
Worst load-bearing finding: the role can read EC2 user data and ECS task overrides today (`autoscaling:Describe*`, `ec2:Describe*`, `ecs:Describe*` allowed, not denied), contrary to the spec's Goal ("sees structure and no data") and D3.

Corrections needed: close the user-data and task-override reads in the role, keep the root sign-in separate from the operator profile, and delete stacks in the region they were deployed to. Then re-run the live items that only the operator can run.

Scope checked: `git status --porcelain -uall` (one tracked change, `.gitignore` `SPEC.md` -> `/SPEC.md`; untracked `.claude/skills/{critic,spec}/SKILL.md`, `CLAUDE.md`, `Makefile`, `iam/*.yaml`, `tools/aws-role.py`, `tests/test_*.py`, `specs/aws-readonly-access/{spec,checklist}.md`). The repo has no `rules/*.md` files (`ls rules` returns "No such file or directory"), even though `.claude/skills/critic/SKILL.md` tells the reader to read `rules/evidence.md` and `rules/aws-safety.md`. So this check was made against `CLAUDE.md`, the spec and the checklist. Live runs used only the agent profiles of the operator's test target, which has one account with two entries: no env, and `prod`.

## Findings

### High

1. **The role reads EC2 user data and ECS environment overrides.** At `iam/readonly-role.yaml:50,52,53` the role allows `ec2:Describe*`, `autoscaling:Describe*` and `ecs:Describe*`. The deny list at `:87-104` names only `ec2:DescribeInstanceAttribute` and `ec2:DescribeLaunchTemplateVersions` for user data, and only `ecs:DescribeTaskDefinition` for ECS. These calls are still allowed:
   - `autoscaling:DescribeLaunchConfigurations` returns `UserData`.
   - `ec2:DescribeSpotInstanceRequests` and `DescribeSpotFleetRequests` return `LaunchSpecification.UserData`.
   - `ecs:DescribeTasks` returns `overrides.containerOverrides[].environment`.

   Live probes with made-up names through the agent profile (none of them returned data):
   - `autoscaling describe-launch-configurations --launch-configuration-names agentic-ops-probe-does-not-exist` returned `{"LaunchConfigurations": []}`, so it is allowed.
   - `ec2 describe-spot-instance-requests --spot-instance-request-ids sir-00000000` returned `InvalidSpotInstanceRequestID.NotFound`, so it is allowed.
   - `ecs describe-tasks --cluster agentic-ops-probe-does-not-exist ...` returned `ClusterNotFoundException`, so it is allowed.
   - For comparison, `ec2 describe-launch-template-versions` returned `explicit deny`.

   Failure scenario: an account where an Auto Scaling launch configuration's user data contains a bootstrap secret. Running `aws autoscaling describe-launch-configurations --profile agentic-ops-northwind` hands that secret to the agent. This is a read the spec says is denied. It is not the "future Describe" risk the spec accepts. The checklist misses it because `tests/test_readonly_role.py:43-49` only tests the names the spec lists.

2. **Signing in as root through the "New sign-in" path overwrites the root sign-in with the operator user.** Both sign-ins use the same profile:
   - `sign_in` binds `ours = operator_profile_name(target, env)` to the new sign-in (`tools/aws-role.py:529,559-560`).
   - When that sign-in is root, `ensure_operator` runs `aws login` on the same name, `operator_profile_name(target, env)` (`:677,687,701`).
   - `cmd_onboard` then saves `admin_profile = admin`, which is that same profile, now the operator user (`:865,870,875`).

   This breaks D10 ("Root stays only as the admin profile for `disconnect`"). Failure scenarios:
   - `make disconnect` answers "yes" and tries `delete-login-profile` and `delete-stack` as the operator user. That user has no such rights (`iam/operator-user.yaml:26-35`), so the role and the user stay and the admin commands are printed (`:1055-1060`).
   - Reconnect with the operator signed out reaches `aws iam get-user` as the operator user. That call is AccessDenied, not NoSuchEntity, so it hits `raise` (`:756-760`) and onboard dies. The "I forgot it" password reset can never run.

   The operator's test target was onboarded through the "existing profile" path, so this path was not exercised live.

### Medium

3. **`disconnect` deletes stacks in the wrong region when the first working region is not the home region.** The stacks are deployed in `home` (`tools/aws-role.py:589-591` with `region=home` from `:866`, and `:683-685`). The entry saves `"region": regions[0]` (`:872`), and `disconnect` deletes in `entry["region"]` (`:1041,1051-1053`). CloudFormation `delete-stack` on a stack that does not exist succeeds. The installed CLI's `StackDeleteComplete` waiter treats `ValidationError` as `success`; that was read from the local botocore `waiters-2.json`. Failure scenario: home `us-east-1`, regions `eu-west-1`. After "yes", `disconnect` prints `OK role agentic-ops-readonly ... deleted`, but the role and the operator user (who has a console password) remain in the account. Reconnect also passes `home = entry["region"]` to `ensure_role`/`ensure_operator` (`:722,744,764`), which is a second place where the two regions get mixed up.

4. **An interrupted onboard leaves a root-bound `agentic-ops-*-operator` profile that nothing cleans up.** `sign_in` writes the profile and runs `aws login` (`:559-560`) before any state is saved (`:876`). If onboard stops after that (declined operator user, Ctrl-C, deploy failure), there is no entry, so `make disconnect` answers "not connected" (`:404-407`). `sign_in` also hides `agentic-ops-*` profiles from the profile list (`:530`). Seen live: `~/.aws/config` on this Mac has one `agentic-ops-<name>-operator` profile with `login_session = arn:aws:iam::<account>:root` and no `source/<name>/` directory. A root console session therefore sits in the harness's own profile namespace, outside the agent profile's guarantees, and the harness cannot remove it.

### Low

5. **The reconnect prompt differs between spec and checklist.** The spec's Expected result says "no question when all are healthy". The code always asks `Regions (Enter keeps them)` (`:784`). The checklist allows that prompt, so it is not a FAIL, but the spec and the code disagree.
6. **The guard does not cover the "broader policy attached later" case.** D3 says the Deny covers "Lambda configuration", but `lambda:GetFunctionConfiguration` is not denied. Live, it is refused only with "no identity-based policy allows". The same holds for `logs:StartLiveTail` and `ssm:GetCommandInvocation`. If someone attaches `ReadOnlyAccess`, function environment variables become readable.
7. **The agent's access depends on absolute paths written at onboard.** The agent profile stores absolute paths to the interpreter and to `tools/aws-role.py` (`:639-641`). If the repo is moved or re-cloned elsewhere, every agent call fails until onboard is run again. The Homebrew installer is fetched from `HEAD` unpinned (`:63,437`), but only after a typed "yes".
8. **The critic skill points to files that do not exist.** `.claude/skills/critic/SKILL.md` requires `rules/evidence.md` and `rules/aws-safety.md`, which are not in the repo.

## Checklist

### Tests
- PASS. `make test` ran 33 tests, `OK`.
- PASS. `tests/test_readonly_role.py`:
  - `:31-36` checks that only `Describe|List|Get` actions are allowed and no service-wide `*`.
  - `:43-49` checks every deny name in the checklist.
  - `:51-54` checks `Default: 43200`, which matches `iam/readonly-role.yaml:18`.
  - The test is sound for the names it checks. Finding 1 is outside what it checks.
- PASS. `tests/test_aws_role.py` covers:
  - profile names with and without env: `:22-26`
  - an entry being replaced vs. added: `:44-54`
  - duration accepted and refused, `0`, `13h`, `abc`: `:58-67`
  - serve / renew / 15m floor / ended / none: `:75-107`
  - expiry capped at the deadline: `:90-93`
  - `make login` named in the failure messages: `:95-107`
  - 12-digit account ID: `:37-40`

### Live
- CANNOT VERIFY. `make onboard` with no arguments. Code: `ask_names` `:828-853`, `finish_onboard` `:881-891`. Needs the operator to run it in a terminal on a Mac and share the transcript.
- PASS (code and tests; not run live). Bad name refused before anything is installed. `ask_new_name` validates at `:811-814`, before `check_platform`/`ensure_tools` (`:858-860`). `main` validates `--target` before any command (`:1099-1100`). `test_names_are_restricted` refuses `north wind`. Running `onboard` from the agent was blocked by policy, so there is no live run.
- PASS (live). `make check` printed four OK lines and the time left:
  `<target> (agentic-ops-<target>), session 18m left, regions us-east-1:`, then `OK assumes the role arn:aws:sts::<account>:assumed-role/agentic-ops-readonly/agentic-ops`, `OK can describe infrastructure`, `OK cannot read secrets`, `OK cannot read task definitions`.
- PASS (live). After the session ends, `aws sts get-caller-identity --profile agentic-ops-<target>` returned `Error when retrieving credentials from custom-process: session for <target> ended at <deadline>: run make login TARGET=<target>` (exit 255). An entry whose cache is from before the window existed answers `no session for <target>/prod: run make login TARGET=<target> ENV=prod`.
- CANNOT VERIFY. Root onboard creates the operator user. Partial evidence: both operator profiles of the test target are bound to `user/agentic-ops-operator`, and `make check` passed before the deadline. Needs a transcript of an onboard signed in as root through *both* the existing-profile and the New-sign-in paths (finding 2).
- PASS (code; not run live). `make login` with a root operator profile: `:911-913` dies with "...Run make onboard again". Becomes checkable live when the operator runs `make login` against a root-bound operator profile.
- PASS (live). `echo | make login TARGET=<target>` returned `ERROR: 'make login' signs in or changes the account, so it runs only in a terminal, by the operator.`, with make `Error 1` and exit 2.
- CANNOT VERIFY. `DURATION=20m` renewal at about 16m. Partial evidence: the cache holds `deadline` and `credentials.Expiration` 1 s apart; the end of the window is shown above. Needs the operator to run `make login ... DURATION=20m`, then the agent to make a call at about 16m and record that the cache's `Expiration` changed.
- CANNOT VERIFY. Reconnect on a healthy connection. Code: no deploy and no `set_password` on healthy pieces (`:726-792`); `merge_entry` replaces (`:807`). Live `aws.json` holds exactly one entry per env. Needs an operator transcript.
- CANNOT VERIFY. Reconnect with the operator signed out. Code `:767-771` offers the password or the "I forgot" choice, and the reset happens only on the second option. Finding 2 breaks this on the New-sign-in root path. Needs an operator transcript on both root paths.
- CANNOT VERIFY, at risk. `make disconnect`. Code `:1028-1081` removes the profiles, cache and entry and deletes the stacks after "yes", but findings 2 and 3 show cases where the role and user survive while it reports success or fails. Needs an operator run where home != `regions[0]`, then read-only `aws iam get-role` from an admin.

### Rules
- PASS. The agent profile holds only `credential_process` and `region`: the live `~/.aws/config` sections for both agent profiles show those two keys only, and `write_agent_profile` removes the section first (`:642-644`).
- PASS. `tests/test_operator_user.py:16-28`: actions limited to `iam:GetRole` and `sts:AssumeRole` on `:role/${RoleName}`, the two managed policies, no `AccessKey`/`LoginProfile`.
- PASS. The temporary password never appears in an argument list: it is written to a `mkstemp` file (0600) and passed as `--cli-input-json file://...` (`:664-671`).
- PASS. No long-lived keys. Nothing calls `CreateAccessKey`. `aws_access_key_id` appears only as a read in `profile_kinds` (`:294`).
- PASS. Every write and install comes after a typed "yes":
  - brew `:435,444,454`
  - deploy `:588`, `:681`
  - password replace `:661`
  - delete `:1040`
  - The "I forgot" reset (`:767-770`) goes through a menu choice rather than a typed "yes"; this is an explicit choice by the operator.
- PASS. `need_tty` guards onboard, login and disconnect (`:857,895,1029`), and login was observed refusing. `make check` ran without a TTY.

### Invariants
- PASS. No target identifiers in the tracked diff or the new files. A grep for 12-digit numbers other than `123456789012`/`111111111111`/`222222222222` and for real target names finds nothing; the examples use `northwind`.
- PASS. Per-target data stays out of git. `source` is a symlink that `.gitignore:2` ignores (`git check-ignore -v source`). The live state, cache and lock files are all under it.
- PASS. Session cache files are 0600: `session.json` and `session-prod.json` are `-rw-------`, and `write_private` uses `0o600` (`:356-363`).

### Docs
- PASS. The docstring (`tools/aws-role.py:1-41`) and `make help` cover onboard, login, check, disconnect (and test) plus `TARGET`, `ENV`, `DURATION`.
- PASS. `CLAUDE.md:9` says `make onboard TARGET=<name>`, and `bootstrap` appears nowhere.

## Expected result, line by line

- `make test` matches: all OK.
- `make onboard (northwind, sandbox)`: not observed (operator-only).
- `make check` matches the format: target/env, profile, time left, regions, and four OK lines with the assumed-role ARN.
- After DURATION the profile errors and names `make login`. The text is "session ... ended at", not "session expired"; the checklist wording ("ended") matches.
- `echo | make login` matches: refused, non-zero.
- Reconnect: not observed. The code always asks for regions (finding 5).
- `make disconnect`: not observed. It can fail as described in findings 2 and 3.
- `git status` matches: no new tracked path after the live runs.

## What would make each CANNOT VERIFY checkable

The operator runs the following in a terminal and saves the transcripts, with account IDs redacted, next to this file under `source/`:

1. `make onboard` with no arguments.
2. Root onboards through both sign-in paths.
3. `make login DURATION=20m`, plus the agent's call at about 16m together with the cache `Expiration` before and after.
4. Reconnect while healthy and while signed out.
5. `make disconnect` with home != first region, followed by a read-only `aws iam get-role --role-name agentic-ops-readonly` from an admin profile.
