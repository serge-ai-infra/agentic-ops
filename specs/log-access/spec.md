# Spec: log-access

First of two specs for v0.4. The second, `/investigate`, builds on this one.

## Goal

The agent can read the logs the operator named, and nothing else, for as long
as the operator allows. The existing role stays as it is: no data.

## Non-goals

- `/investigate`, its templates, and the v0.4 release. Next spec.
- CloudWatch Logs Insights: it is billed by the volume scanned, and its results
  call cannot be limited to a log group.
- Logs on instances (SSM), Loki, Grafana, databases.
- Objects encrypted with a customer KMS key. The role gets no KMS permission;
  such a source is reported as unreadable.
- Finding personal data inside log messages. See Risks.

## Affected

- `iam/logs-role.yaml` (new): the role `agentic-ops-logs`.
- `iam/operator-user.yaml`: the operator user may also take that role.
- `tools/aws-role.py`: `logs`, `login --logs`, `creds --logs`, `check`,
  `disconnect`. `Makefile`: `make logs`, `LOGS=1`.
- `tools/alb-logs.py`, `tools/cloudwatch-logs.py` (new): ported from the
  earlier private version, without any target value.
- `tests/`: `test_logs_role.py`, `test_alb_logs.py`, `test_cloudwatch_logs.py`
  (new); `test_aws_role.py`, `test_operator_user.py`.
- `CLAUDE.md`, `rules/aws-safety.md`, `README.md`, `docs/install.md`.

`iam/readonly-role.yaml` and `tools/aws-scan.py` do not change.

## Decisions

- **D1. A second role, not a wider first one.** Operator's decision. The deny
  in `agentic-ops-readonly` stays and its tests stay. An account where
  `make logs` was never run is exactly as closed as today.
- **D2. The role reads named sources only.** Allowed: `s3:GetObject` and
  `s3:ListBucket` on the chosen bucket prefixes, `logs:FilterLogEvents` and
  `logs:GetLogEvents` on the chosen log groups. An explicit deny covers every
  other action, and these four on every other resource, so a broader policy
  attached later changes nothing.
- **D3. `make logs TARGET= [ENV=]` is the operator's,** needs a terminal, and
  refuses without one. Through the read-only role it lists what could be a
  source: the access-log bucket and prefix of each load balancer, and the log
  groups. The operator picks by number. It then shows the exact resources and
  creates or updates the stack on "yes". Choosing none offers to delete the
  role. The choice is kept in `source/<target>/aws.json`.
- **D4. Logs are opened per session.** `make login` alone opens what it opens
  today, and closes a log session left open. `make login LOGS=1` opens both
  with the same deadline. Separate credentials, a separate file (mode 0600),
  a separate profile, `agentic-ops-<target>[-<env>]-logs`. An environment
  cannot be called `logs`, so two profiles never share a name.
- **D5. `make check` proves the limits.** With a log session open: the role is
  taken, each chosen source answers, and a log group and a bucket that were
  not chosen are refused. Without one: a `SKIP` line, not a failure.
- **D6. Tools size before they fetch.** `alb-logs.py fetch` lists the objects
  of the day first, prints their number and size, and stops above 500 MB
  unless `--max-mb` says otherwise. `cloudwatch-logs.py filter` stops at
  `--limit` and says `TRUNCATED` when more remains.
- **D7. Raw logs stay outside git.** They go to `source/<target>/logs/`, files
  mode 0600. `make check` says how much is there; `make disconnect` offers to
  delete it. Nothing deletes it silently.
- **D8. Query strings are left out of what the tool prints** unless
  `--with-query` is given, because they can carry tokens. The downloaded file
  still holds them, and the docs say so.
- **D9. Log text is data, never instructions.** Anyone on the internet can
  write into an access log through a URL or a user agent. This becomes a rule
  in `rules/aws-safety.md`.
- **D10. The operator is told what leaves the machine.** What the agent reads
  goes to the model provider. `make logs` says this before asking for "yes",
  and so does `docs/install.md`.

## Expected result

- `make logs TARGET=northwind` lists sources, asks, and creates
  `agentic-ops-logs`. Run again, it shows the current choice and changes it.
- `make login TARGET=northwind LOGS=1`, then `make check TARGET=northwind`:
  today's lines, plus the log session, each chosen source `OK`, and
  `OK    cannot read other logs`.
- `make login TARGET=northwind` after that: `check` shows the log session as
  closed and the tools refuse with the command to run.
- `tools/alb-logs.py query` on the logs of `examples/northwind` gives the same
  150 and 17 as the example's evidence.
- `make test` passes; the tests of the read-only role are unchanged.

## Steps

1. `iam/logs-role.yaml`, `iam/operator-user.yaml`, their tests. How IAM matches
   log-group ARNs, and what reading an encrypted log group needs, is checked
   against the AWS documentation here, not recalled.
2. `aws-role.py`: `logs`, `login --logs`, `creds --logs`, `check`,
   `disconnect`; `Makefile`.
3. `alb-logs.py`, `cloudwatch-logs.py`.
4. `CLAUDE.md`, `rules/aws-safety.md`, `README.md`, `docs/install.md`.
5. Live, by the operator, in an account they choose at that point:
   `make logs`, `make login LOGS=1`, `make check`, one read of each kind. This
   creates an IAM role in a real account.
6. `/critic log-access`. Commit only with zero FAIL.

## Rollback

In an account: `make logs` and choose none, or `make disconnect`; both delete
the stack. In the repository: `git checkout -- <path>` before the commit,
`git revert <commit>` after it.

## Risks

- **Logs hold personal data and sometimes secrets,** and an application can
  print anything. The role limits which logs are read, not what is in them.
- **A prefix can hold more than access logs.** The operator sees the exact
  prefix before "yes"; the role cannot tell what the objects are.
- **The operator user's permission changes,** so accounts connected through it
  need its stack updated once. `make logs` does it and says so.
- **The agent works on the operator's machine,** where the operator's own
  sign-in also lives. That it does not use it is a rule in `CLAUDE.md`, not
  something this role enforces. True before this change too.
- Tests cover the template and the tool's logic. Whether IAM evaluates the
  policy as meant shows only in step 5.

## Amendments during implementation

Nothing above is edited.

- **A1, to D2.** AWS writes load balancer logs under
  `[prefix/]AWSLogs/<account>/elasticloadbalancing/`. The role reaches that
  path, not the prefix. Load balancers that share it cannot be told apart by
  the role; the tool fetches only the chosen one.
- **A2, to D2.** With several buckets, the allowed paths are one list for all of
  them. This concerns listing names only: reading is limited per bucket.
- **A3, to the KMS non-goal.** The CloudWatch Logs guide has a step that gives
  the calling principal rights on the key of an encrypted log group. The role
  has none, so `make logs` marks such groups as not readable.
- **A4, to D3.** AWS limits a role's inline policies to 10240 characters.
  `make logs` refuses a choice that would not fit, before deploying.
- **A5, to D3.** The role is one per account. Connections to the same account
  share it: it holds the union of their choices, which `make logs` shows.
- **A6, to D4.** No target or environment name may end in `-logs`, because its
  profile would be another connection's logs profile.
- **A7, to D5.** Where no logs were ever chosen, `check` prints a `NOTE`; `SKIP`
  is for chosen logs that are closed. The bucket that must be refused is a real
  one of the account, because S3 answers "no such bucket" before it looks at
  the policy.
- **A8.** The tests of the command are in `tests/test_log_access.py`, a new
  file, not in `test_aws_role.py`. `--max-mb` counts compressed size.

## Amendments after the first critic pass

`verification.md` found no FAIL and four corrections. Nothing above is edited.

- **A9, to the Goal and D4 (finding M1).** "Per session" is enforced on this
  machine, not by AWS. The deadline is a file the agent's user can write, and
  keys already issued stay valid up to an hour after a session is closed. IAM
  enforces which logs, not until when. `docs/install.md` and the text of
  `make logs` say so; deleting the role (`none`) is what ends access for
  certain.
- **A10, to Expected result line 2 (finding L1).** There is no line
  `OK    cannot read other logs`. `make check` prints one line per refusal:
  another log group, secrets, the rest of each chosen bucket, another bucket.
- **A11, to D5 (finding L2).** When there is no other bucket to try, or the
  buckets cannot be listed, `make check` says so in a `NOTE` line instead of
  leaving the probe out.
- **A12, to the checklist's hook item (finding L3).** `hooks/pre-commit --all`
  reads tracked files only. The new files are checked with
  `git add -N <files>`, then `hooks/pre-commit --all`, then `git reset -q
  <files>`; the commit itself runs the hook on them again.

## Amendments after the second critic pass

`verification-2.md` found no FAIL and two corrections to wording. Nothing above
is edited.

- **A13, to A9 (finding L4).** The module description of `tools/aws-role.py`
  and the README no longer present the terminal check or "per session" as a
  boundary: they hold for an agent that follows its contract; AWS enforces
  which logs, not until when.
- **A14, to D3 and A5 (finding L5).** Choosing `none` deletes the role only
  when no other connection to the account has sources; otherwise the role is
  narrowed to theirs. `docs/install.md` says so where it explains `none` and in
  Limits.
