# aws-readonly-access

## Goal

From a clean Mac to an agent that reads a target's AWS account through a
read-only role, in one command. The role sees structure and no data; its
session lasts as long as the operator chose at login, then stops until the
operator signs in again by hand.

## Non-goals

- Scanning the estate into `topology.yaml` (`/onboard` skill, next spec).
- Log, metric or database access for investigations: a later, separate grant.
- Tools other than AWS CLI (`session-manager-plugin`, `mysql`, `claude`): `make doctor`, later.
- Linux and Windows. macOS only; other systems get a clear refusal.
- IAM Identity Center (SSO), cross-account trust, Terraform version of the role.

## Decisions

- **D1 Sign-in with `aws login`** (AWS CLI, console credentials in the
  browser): no SSO, no long-lived access keys anywhere. An IAM user needs the
  managed policy `SignInLocalDevelopmentAccess`.
- **D2 A role for the agent, never the operator's sign-in.** The agent's
  profile carries only the role's credentials.
- **D3 No data.** Allow `Describe*` / `List*` / metadata `Get*` only. An
  explicit Deny covers data reads even if a broader policy is attached later:
  S3 objects, secrets, SSM parameters, KMS decrypt, sessions and commands, log
  events, EC2 user data (instances, launch templates and configurations, spot
  requests), Lambda configuration, ECS task definitions and task overrides,
  command output. Lost on purpose: ECS task status and stop reasons
  (`DescribeTasks`); they return with the investigation grant, together with logs.
  "No data" is this stage's scope (the map of an account), not the harness's
  concept: investigations need logs, and a later spec grants CloudWatch Logs
  and load balancer logs while secrets, parameters, user data and writes stay
  denied.
- **D4 Session window with a hard end.** `make login DURATION=8h` (15m..12h,
  default 1h) sets a deadline. AWS caps a role taken from an `aws login` or
  federated sign-in at 1h (role chaining), so the role is taken for at most 1h
  at a time; inside the window the agent's profile (`credential_process`)
  renews it through the operator's existing sign-in, never through a browser.
  Served credentials never outlive the deadline; after it, and whenever a
  renewal fails, the profile answers "run make login". Commands that sign in
  or write refuse to run without a terminal (TTY).
- **D5 Per target.** Profiles `agentic-ops-<target>[-<env>]` (agent) and
  `agentic-ops-<target>[-<env>]-operator` (operator's sign-in), and
  `...-admin` for a new sign-in made by onboard, so a root sign-in never
  shares a name with the operator user's; state in
  `source/<target>/aws.json`, one entry per account; session cache in
  `source/<target>/session[-<env>].json` (0600).
- **D6 Role creation inside onboard.** Role present → use it. Absent and the
  operator may create it → show what will be created, "yes", deploy. Absent and
  no rights → print the template path and the one command for the account's
  admin, wait for the role to appear.
- **D7 Regions discovered.** One cheap read per enabled region; regions with
  resources are proposed, the operator confirms, the list is saved per account.
  Reconnect keeps the saved list without asking; `REGIONS=a,b` changes it, and
  it asks only when a saved or given region is not enabled in the account.
- **D8 `make disconnect`** removes the profiles, the cache and the entry, signs
  out, and deletes the role on "yes" if allowed. Each stack is looked up in
  the saved stack region, then the working regions, then us-east-1, and
  deleted where found; IAM then confirms the role and user are gone. If
  either is still there, it names it and removes nothing local, so the run
  can be repeated. Never touches investigations under `source/`.
- **D9 Who runs what.** Agent: `make check`, `make test`. Operator only:
  `make onboard`, `make login`, `make disconnect`.
- **D10 Root sign-in gets an operator user.** AWS never lets root take a role.
  When the chosen sign-in is root, onboard deploys the role with it, then on
  "yes" creates the IAM user `agentic-ops-operator` (`iam/operator-user.yaml`):
  managed `SignInLocalDevelopmentAccess` and `IAMUserChangePassword`, inline
  `sts:AssumeRole` + `iam:GetRole` on the role only, no keys. A temporary
  console password (reset required) is set through a 0600 file and printed
  once. The operator signs out of root in the browser, signs in as the user,
  and `aws login` binds the operator profile to it. Root stays only as the
  admin profile for `disconnect`.
- **D11 Reconnect checks and repairs.** `make onboard` lists connected
  targets first. Reconnect probes each piece of an existing connection (admin
  sign-in, role, operator, regions, agent profile) and asks only where one is
  broken: a role or operator stack whose deployed template differs from the
  file is shown and updated on "yes"; a signed-out operator signs in again
  with its own password; a new
  temporary password only on "I forgot it". If the admin sign-in cannot be
  refreshed, the operator picks another existing profile for the same account
  and the check goes on; existing users and roles are never recreated.

## Flow

```
xcode-select --install                    # once, before cloning: git, make, python3
git clone ... && cd agentic-ops

make onboard                              # TARGET= / ENV= optional; asked when missing
  -. profiles agentic-ops-* that no entry names (an interrupted run): listed, removed on "yes"
  0. target name (northwind) and optional environment (sandbox), validated before anything runs
     (every typed answer: a typo is explained and asked again; only Ctrl-C stops)
  1. macOS? python3 >= 3.9?
  2. brew missing -> install it ("yes"); aws missing or too old for `aws login` -> brew install/upgrade awscli
  3. sign-in: pick an existing profile, or enter account ID + region
       -> console link https://<account-id>.signin.aws.amazon.com/console
       -> aws login --profile agentic-ops-northwind-sandbox-admin (browser, MFA)
       -> sts get-caller-identity: account must match; on a failure the profile is
          removed and the sign-in menu comes back
  4. role agentic-ops-readonly: present / create on "yes" / hand to admin (D6)
  5. regions: discovered, confirmed (D7)
  6. profile agentic-ops-northwind-sandbox: credential_process -> tools/aws-role.py creds
  7. first make login, then make check

make login TARGET=northwind ENV=sandbox DURATION=8h   # daily; browser if the sign-in expired
make check [TARGET=northwind]                         # agent may run it
make disconnect TARGET=northwind ENV=sandbox
```

## Affected

- `iam/operator-user.yaml` — new (D10).
- `iam/readonly-role.yaml` — ECS deny; `MaxSessionDuration` default 12h
  (used only by sign-ins AWS does not cap at 1h).
- `tools/aws-role.py` — rewritten: `onboard`, `login`, `creds`, `check`, `disconnect`.
- `Makefile` — `onboard`, `login`, `check`, `disconnect`, `test`, `help`.
- `tests/test_readonly_role.py`, `tests/test_operator_user.py`, `tests/test_aws_role.py`.
- On the operator's machine, outside the tree: `~/.aws/config` (two profiles
  per account), `source/<target>/aws.json`, `source/<target>/session*.json`,
  the `source` symlink if missing; Homebrew and AWS CLI if missing.

## Expected result

```
make test                       -> all tests OK
make onboard  (answers: northwind, sandbox)
                                -> ends with make check output below
make check
  northwind/sandbox (agentic-ops-northwind-sandbox), session 59m left, regions eu-west-1:
    OK    assumes the role      arn:aws:sts::<account>:assumed-role/agentic-ops-readonly/agentic-ops
    OK    can describe infrastructure
    OK    cannot read secrets
    OK    cannot read task definitions
(after DURATION)
aws sts get-caller-identity --profile agentic-ops-northwind-sandbox
                                -> error: session expired ... run make login TARGET=northwind ENV=sandbox
echo | make login TARGET=northwind ENV=sandbox
                                -> refuses: needs a terminal
make onboard -> Reconnect northwind/sandbox
                                -> one line per piece (admin, role, operator, regions, agent
                                   profile), no question when all are healthy, no password
                                   reset; entry replaced not duplicated
make disconnect TARGET=northwind ENV=sandbox
                                -> profiles, cache and entry gone; role deleted on "yes"
git status                      -> no new tracked path after any of the above
```

## Steps

1. Template: ECS deny, `MaxSessionDuration` 12h; policy tests.
2. `tools/aws-role.py`: pure helpers first (naming, state merge, duration
   parsing, cache expiry, region choice) with unit tests; then the commands.
3. `Makefile`.
4. Live run on the operator's sandbox account, then `/critic`.

## Rollback

- Code: revert the commit.
- Account: `make disconnect`, or `aws cloudformation delete-stack --stack-name
  agentic-ops-readonly` by the account's admin.
- Machine: Homebrew and AWS CLI stay; they are ordinary tools.

## Risks

- `aws login` needs a recent AWS CLI (Nov 2025+). Brew-installed CLI is
  upgraded; a CLI installed another way is reported, not replaced.
- The window's deadline lives in the 0600 session file; a process running as
  the operator can edit it, or use the operator's own profiles directly. The
  window stops an agent that follows `CLAUDE.md`, not an attacker on the
  machine. A hook that blocks other `--profile` values is a later change.
- Near the deadline AWS's 15m minimum applies: the last credentials may stay
  valid up to 15m after it, though the profile stops serving them at it.
- Trust is the account root: any principal in the account allowed
  `sts:AssumeRole` on the role can take it. Narrower trust is a later change.
- Two targets in one account share the role; disconnecting one and deleting
  the role cuts the other. `disconnect` names the other targets before asking.
- `Describe*` wildcards grow as AWS adds actions; a future `Describe` that
  returns data is allowed until the Deny list names it.
- TTY refusal stops an agent's Bash tool, not a determined process with a
  pseudo-terminal; it prevents accidents, not an attacker on the machine.
- The operator user has a console password and no MFA; its rights are only
  sign-in and taking the read-only role, so a leaked password reads structure,
  not data. Adding MFA is a later change.
- Session credentials sit in a 0600 file under `source/` until they expire.
