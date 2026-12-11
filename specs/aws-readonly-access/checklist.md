# aws-readonly-access — acceptance checklist

Fixed at sign-off. Each item is checked by a command or a line of the diff.

## Tests

- [ ] `make test` passes.
- [ ] `tests/test_readonly_role.py`: Allow holds only `Describe*` / `List*` /
      `Get*`, no service-wide `*`; Deny covers `s3:GetObject`,
      `secretsmanager:GetSecretValue`, `ssm:GetParameter`, `kms:Decrypt`,
      `ssm:StartSession`, `ecs:DescribeTaskDefinition`,
      `ec2:DescribeInstanceAttribute`, `lambda:ListFunctions`,
      `lambda:GetFunctionConfiguration`, `ecs:DescribeTasks`,
      `autoscaling:DescribeLaunchConfigurations`,
      `ec2:DescribeSpotInstanceRequests`, `ec2:DescribeSpotFleetRequests`,
      `logs:StartLiveTail`, `ssm:GetCommandInvocation`;
      `MaxSessionDuration` default is 43200.
- [ ] `tests/test_aws_role.py` covers: profile names with and without `ENV`;
      a repeat entry for the same account replaces, a new `ENV` adds;
      `DURATION` parsing (`30m`, `1h`, `12h` ok; `0`, `13h`, `abc` refused);
      the session plan (serve / renew for min(1h, time left) but not under
      15m / ended / none); served expiry never past the deadline; failures
      name "make login"; account ID must be 12 digits.

## Live (operator's sandbox account)

- [ ] `make onboard` with no arguments asks for target and environment, then
      completes on a Mac and ends with `make check` output and the daily commands.
- [ ] A bad target name (`North Wind`), an 11-digit account ID and an unknown
      region are each explained and asked again; the run goes on.
- [ ] New sign-in to the wrong account (browser signed in elsewhere): the
      message says so, `agentic-ops-<target>-admin` is gone from
      `~/.aws/config`, and the sign-in menu comes back.
- [ ] Root sign-in, "no" to the operator user: back to the sign-in menu, no exit.
- [ ] After an onboard stopped with Ctrl-C mid-way, the next `make onboard`
      lists its `agentic-ops-*` profiles that no entry names and removes them
      on "yes"; profiles of connected targets and non-`agentic-ops-` profiles
      are never listed. Without `source/` (fresh clone, moved repo) nothing is
      listed.
- [ ] Ctrl-D at any question prints "stopped." with no traceback.
- [ ] `make check` prints four `OK` lines and the time left for that account.
- [ ] After the session ends, `aws sts get-caller-identity --profile
      agentic-ops-northwind-sandbox` fails with a message naming `make login`.
- [ ] Signed in as root: onboard deploys the role, creates `agentic-ops-operator`
      after "yes", prints a temporary password once, and ends signed in as that
      user; `make check` passes.
- [ ] `make login` with a root operator profile refuses with a message naming `make onboard`.
- [ ] `echo | make login TARGET=northwind ENV=sandbox` refuses (no TTY), exit non-zero.
- [ ] `make login TARGET=northwind DURATION=20m`: after ~16m the agent's calls
      still work (credentials renewed without a browser, new expiry in the
      session file); after 20m `aws sts get-caller-identity --profile
      agentic-ops-northwind` fails with "ended ... run make login".
- [ ] Reconnect with the admin profile signed out and not refreshed: offers the
      existing profiles, goes on with one for the same account, never recreates
      the role or the operator user.
- [ ] Reconnect refreshing the admin while the browser is signed in as
      `agentic-ops-operator`: a warning comes before `aws login`; if the admin
      profile ends up bound to the operator user, it is marked ✗ with the
      repair steps, never ✓.
- [ ] `make onboard` → Reconnect on a healthy connection: no deploy, no
      password reset, no question at all; one entry in
      `source/northwind/aws.json`.
- [ ] `make onboard TARGET=northwind REGIONS=eu-west-1,us-east-1` on a
      connected target: regions marked updated and saved, agent profile
      region follows the first; `REGIONS=eu-west-9` is explained and asked again.
- [ ] After a change to `iam/readonly-role.yaml`, Reconnect marks the role
      "template differs", updates it after "yes", and the next Reconnect shows
      "template current".
- [ ] Reconnect with the operator signed out (`aws logout --profile
      agentic-ops-northwind-sandbox-operator`): offers sign-in with the
      existing password; the password is reset only on "I forgot it".
- [ ] `make disconnect TARGET=northwind ENV=sandbox`: both profiles gone from
      `~/.aws/config`, cache and entry gone, role (and operator user, if
      created) deleted after "yes", and `aws iam get-role` answers NoSuchEntity.
- [ ] `disconnect` signs out and removes only sign-in profiles onboard made
      (`agentic-ops-*`); after Reconnect switches the admin to an existing
      profile, that profile is never touched.
- [ ] An entry without `stack_region` whose stack lives in another region:
      disconnect finds and deletes it there; if the role is still in IAM it
      says so, exits non-zero and keeps the profiles and the entry.

## Rules

- [ ] The agent's profile never holds the operator's credentials: it has only
      `credential_process` (no `source_profile`, no keys).
- [ ] `tests/test_operator_user.py`: the user's only actions are
      `sts:AssumeRole` and `iam:GetRole` on the role; managed policies are
      the two sign-in ones; no access key, no password in the template.
- [ ] The temporary password never appears in a process argument list.
- [ ] No long-lived keys: nothing calls `iam:CreateAccessKey` or writes
      `aws_access_key_id` to `~/.aws`.
- [ ] Every write to the account (`deploy`, `delete-stack`) and every
      install (`brew`) happens after a typed "yes".
- [ ] `onboard`, `login`, `disconnect` refuse without a TTY; `check` does not need one.

## Invariants

- [ ] No target identifier in the diff: no account ID, real ARN or profile of
      a real estate. Examples use `northwind`.
- [ ] Everything per-target is under `source/` or `~/.aws/config`; `git status`
      after a live run shows no new tracked path.
- [ ] Session cache files are mode 0600.

## Docs

- [ ] `tools/aws-role.py` docstring and `make help` describe every command,
      `TARGET`, `ENV`, `DURATION`.
- [ ] `CLAUDE.md` entry point updated: `make onboard` (not `make bootstrap`).
