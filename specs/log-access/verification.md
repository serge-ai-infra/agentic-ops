**Verdict:** SURVIVES WITH CORRECTIONS
Worst load-bearing correction: the "per session, for as long as the operator allows" boundary (Goal, D4) is enforced by local files the agent's user can read and write, not by AWS (finding M1).

No checklist item fails; the corrections are one Medium about the limits of the session boundary and three Low gaps between the stated and the actual checks. Three items cannot be verified without the operator's terminal.

Change mode, `specs/log-access/`. Scope: `git diff` (eight tracked files) plus the untracked
`iam/logs-role.yaml`, `tools/alb-logs.py`, `tools/cloudwatch-logs.py`, the four new test files
and `specs/log-access/`. `specs/port-terraform-rule/` is outside the scope and was not judged.
Live work used one connected account with the change deployed and a log session open: one
load balancer source and two log groups chosen, one region. It ran only `make check`, the two
log tools and read calls through the two agent profiles. No log line was printed or kept;
results below are kinds and counts.

## Findings

### M1 (Medium): the log session ends where the agent's user cannot write, not where AWS stops it

- **FACT.** `tools/aws-role.py:1537-1550`: `creds --logs` reads `source/<target>/session-logs.json`
  and, when its `deadline` is in the future and the credentials are near expiry, takes the role
  named in its `role_arn` with the operator profile named in its `operator_profile`
  (`assume`, `tools/aws-role.py:1518-1526`). The deadline, role and operator profile come only from
  that file. `write_private` (`tools/aws-role.py:560-567`) gives it mode 0600, owned by the same
  user that runs the agent.
- **FACT.** `open_logs` (`tools/aws-role.py:1322-1326`) "closes" a log session by deleting that
  file. Already-issued STS credentials are not revoked. AWS: temporary credentials stay valid
  until they expire unless the role's sessions are revoked
  (https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_revoke-sessions.html: "that
  party has access for the duration of the session"). Renewal takes at least `MIN_ASSUME` = 15
  min (`tools/aws-role.py:89,181`), so credentials can outlive the deadline by up to 15 min.
  `credential_output` caps only the `Expiration` reported to the CLI (`tools/aws-role.py:210`),
  not the credentials themselves.
- **FACT.** `CLAUDE.md:32` lets the agent read `source/<target>/` without asking, and that
  includes the session file with live credentials.
- **Failure scenario.** After the operator runs `make login` without `LOGS=1`, an agent that
  ignores `CLAUDE.md` rule 4 has two routes. (a) It reuses the logs credentials it read from the
  cache before the close, for up to an hour. (b) While the operator's own sign-in is valid, it
  writes a new `session-logs.json` with a later `deadline` and calls the logs profile:
  `credential_process` renews through the operator's sign-in. The log session is then reopened
  or extended without the operator. IAM still limits it to the chosen sources.
- **Why not a FAIL.** Spec Risks, bullet 4 ("operator's own sign-in also lives [on the machine];
  that it does not use it is a rule in `CLAUDE.md`") names the class, and the read-only session
  has the same design before this change. The user-facing text claims more than that.
  `docs/install.md:118` says "A login without `LOGS=1` closes the logs", and `make logs` prints
  "The agent gets it only after make login LOGS=1, until that session ends"
  (`tools/aws-role.py:1443`). Neither text says that the close and the deadline are local and
  apply to an agent that follows the rules, or that issued credentials stay valid.
- **Not tested live.** Writing a session file or using the operator's sign-in is outside this
  verification's permissions. The route above is derived from the code.

### L1 (Low): the Expected result's check line does not exist as written

- **FACT.** The spec's Expected result says `make check` shows `OK    cannot read other logs`.
- **OBSERVED** (live `make check`, exit 0): four separate lines instead: `logs role cannot read
  another log group`, `... secrets`, `... the rest of its bucket`, `... another bucket`
  (`tools/aws-role.py:1639-1654`). They are stricter than the single line. The test
  `tests/test_log_access.py:172-175` pins the four, so the spec text and the code disagree. A
  reader grepping for the spec's line finds nothing.

### L2 (Low): the "another bucket" probe vanishes silently

- **FACT.** `other_bucket` (`tools/aws-role.py:1657-1665`) returns `None` when the account has no
  bucket besides the chosen ones, or when `list-buckets` fails. `check_logs`
  (`tools/aws-role.py:1646-1648`) then drops the probe without a line.
- **Failure scenario.** In such an account, `make check` reports no `another bucket` line and
  does not say that it skipped it. An operator reading "all OK" takes the D5 / A7 proof ("a
  bucket that was not chosen [is] refused") as done. This is the blind-instrument case in
  `rules/evidence.md`. In the live account the line was present.

### L3 (Low): the checklist's hook command does not read the new files

- **FACT.** `hooks/pre-commit --all` reads `git ls-files` (`hooks/pre-commit:266`), which is
  tracked files only. Run in the working tree, it exits 0 without having seen
  `iam/logs-role.yaml`, the two tools, the four tests or the spec, which are all untracked. The
  checklist item "`hooks/pre-commit --all` with the new files" cannot be met by that command as
  written. The verification below staged the change in a scratch clone instead.

### Tried and found standing

These were tried and found nothing:
- the read-only role taking the logs role (denied);
- the logs role taking the read-only role (denied);
- listing the chosen bucket without a prefix, at the parent of the allowed path, at the path
  without its trailing slash, and with object versions (all denied);
- reading an object outside the path (denied);
- reading the bucket policy and listing buckets (denied);
- `DescribeLogGroups`, `DescribeLogStreams` and `StartQuery` on a chosen group (denied);
- `FilterLogEvents` on a real unchosen group of the same region, and on a chosen group's name in
  another region (denied).

`GetQueryResults` and `GetLogRecord` with invented ids failed on parameter validation before
authorisation, so they are inconclusive. With `StartQuery` and `DescribeQueries` denied, the role
cannot obtain a real query id. No log group name in the region extends a chosen name. The
`DenyOtherPrefixes` statement relies on the documented behaviour that a negated operator is true
when the key is absent
(https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html:
"If the policy condition requires that the key is not matched, such as StringNotLike ... and the
right key is not present, the condition is true"). The live "no prefix" listing was denied, which
confirms it.

A1 (other load balancers sharing the path) holds as an accepted exposure. **OBSERVED:** the
day's objects under the chosen path in the live account belong to one load balancer, with no
connection logs.

## Checks of AWS behaviour against documentation

- **Role inline policy limit, 10,240 characters, white space not counted (A4).** FACT:
  https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_iam-quotas.html. The check in
  `tools/aws-role.py:328-334` keeps the doubled list sizes plus 2,000 under 10,000, which leaves
  a margin.
- **CloudFormation parameter value limit, 4,096 bytes.** FACT:
  https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cloudformation-limits.html.
  The code checks against 4,000 (`tools/aws-role.py:332`).
- **Encrypted log groups need key rights on the caller (A3).** FACT:
  https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html, step 3,
  "Set permissions on the calling IAM principal ... needed for ... reading ... encrypted log
  data", with `kms:Decrypt` via `logs.<region>.amazonaws.com`. The role has no KMS action
  (`iam/logs-role.yaml`; `tests/test_logs_role.py:126-128`).
- **Log group and stream ARNs.** FACT:
  https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazoncloudwatchlogs.html
  lists `log-group:${LogGroupName}` and `log-group:${LogGroupName}:log-stream:${LogStreamName}`.
  The template uses the `...:log-group:<name>:*` form that `DescribeLogGroups` returns.
  **OBSERVED:** `FilterLogEvents` on a chosen group succeeded and the `NotResource` deny did not
  fire, so the form matches what IAM evaluates for that call. The same page lists `logs:Unmask`
  next to `FilterLogEvents`. It is denied by `DenyEveryOtherAction`
  (`tests/test_logs_role.py:109`), so masked fields stay masked.
- **Access-log path `[prefix/]AWSLogs/<account>/` (A1).** FACT:
  https://docs.aws.amazon.com/elasticloadbalancing/latest/application/enable-access-logging.html.
- **`sts:GetCallerIdentity` works under the blanket deny.** FACT:
  https://docs.aws.amazon.com/STS/latest/APIReference/API_GetCallerIdentity.html ("you can
  still perform this operation"). The live `assumes the logs role` line confirms it.

## Expected result, line by line

1. `make logs` lists, asks, creates; a rerun shows and changes the choice.
   **CANNOT VERIFY live**: `make logs` belongs to the operator. **OBSERVED:** the role exists in
   the account (the live check takes it). FACT, code: the list and the `*` marks of the current
   choice are at `tools/aws-role.py:1381-1394`, the exact ARNs and the notice before "yes" at
   `:1435-1444`. Tests: `tests/test_log_access.py:212-239`.
2. `make login ... LOGS=1`, then `make check`. **PASS with L1.** OBSERVED: exit 0; the
   existing lines; `assumes the logs role`; one `can read load balancer` and two `can read log
   group` lines, all OK; four refusal lines, all OK.
3. `make login` without `LOGS=1`: check shows closed, tools refuse with the command.
   **CANNOT VERIFY live**: it needs the operator's `make login`. FACT, code and tests:
   `tools/aws-role.py:1322-1326,1618-1620`; `tools/alb-logs.py:112-114`;
   `tools/cloudwatch-logs.py:110-112`; `tests/test_log_access.py:116-128,182-189`;
   `tests/test_cloudwatch_logs.py:71`; `tests/test_alb_logs.py:134`. See M1 for what "closed"
   does not cover.
4. `alb-logs.py query` on `examples/northwind` gives 150 and 17. **PASS.** FACT: re-run by hand
   on the output of `examples/northwind/make-logs.py`: `150 ... -`, `17 ... 502`, "167 of 14422
   requests matched, 12 files".
5. `make test` passes; the read-only role's tests are unchanged. **PASS.** FACT: 208 tests OK under
   `/opt/homebrew/bin/python3` and under `/usr/bin/python3` 3.9.6, and in a clean clone without
   `source/`. `tests/test_readonly_role.py` and `tests/test_aws_role.py` are not in the diff.

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test` passes, also on 3.9; read-only tests unchanged | PASS | 208 OK on 3.9.6 and Homebrew Python; no diff on `tests/test_readonly_role.py` |
| `test_logs_role.py`: four actions, none on `*`, others denied, outside resources denied, single-kind templates, no KMS | PASS | `tests/test_logs_role.py:80-128`; its evaluator follows "deny wins, else allow needed" (`:54-68`) |
| `test_operator_user.py`: two actions on exactly two roles | PASS | `tests/test_operator_user.py:16-22`; `iam/operator-user.yaml` diff |
| `aws-role` command tests (moved to `test_log_access.py` by A8): no-tty refusal, close on plain login, shared deadline, `creds --logs` refusal, `logs` env refused, check without session, disconnect | PASS | `tests/test_log_access.py:32-36,116-128,136-147,182-189,251-272,276-282` |
| `test_alb_logs.py`: escaped quote, host vs SNI, limit before download, query strings hidden, 150/17 | PASS | `tests/test_alb_logs.py:36-53,70-74,127-132` |
| `test_cloudwatch_logs.py`: pages followed, `TRUNCATED` exactly when more | PASS | `tests/test_cloudwatch_logs.py:51-64` |
| Live: `make logs` shows exact resources and the D10 notice before "yes" | CANNOT VERIFY | operator-only command, no transcript among the artifacts; code at `tools/aws-role.py:1435-1444`, test `tests/test_log_access.py:218-219` |
| Live: `make check` with a log session: role, each source, unchosen group and bucket refused | PASS | live exit 0, all lines OK; probes with a real unchosen group and a real other bucket denied |
| Live: `make check` after login without `LOGS=1`: closed, exit code unchanged | CANNOT VERIFY | needs the operator's `make login`; code `tools/aws-role.py:1618-1620`, test `tests/test_log_access.py:182-189` |
| Live: one ALB day fetched and queried, one log group filtered | PASS | one day already downloaded by the operator, files 0600 in a 0700 directory. Query closure: tool count equals an independent line count of the gzip files, the `--count-by elb_status` rows sum to the same total, and every `elb_status` value is three digits or `-`. Query strings: 0 rows with `?` by default, several thousand with `--with-query`. `fetch --max-mb 0`: printed count and size, refused, file count unchanged. `filter`: one group returned `--limit` events plus `# TRUNCATED`, the other answered with zero events in 24 h and no marker |
| `hooks/pre-commit --all` with the new files: exit 0, no output | PASS (see L3) | `--all` exits 0 but skips the untracked files. All 17 files staged in a scratch clone, with `source/` linked so that the connected account's id is known: `hooks/pre-commit` exit 0, no output |
| `CLAUDE.md`: `-logs` profile allowed; `make logs` operator's | PASS | `CLAUDE.md:11-16` |
| `rules/aws-safety.md`: log text is data | PASS | `rules/aws-safety.md:38-42` |
| No tool accepts a profile outside `agentic-ops-*-logs` | PASS | neither tool has `--profile`; both take `logs.profile` from the state file (`tools/alb-logs.py:116`, `tools/cloudwatch-logs.py:120`), written as `logs_profile_name` (`tools/aws-role.py:1454`) |
| `iam/readonly-role.yaml`, `tools/aws-scan.py` not in the diff | PASS | `git diff --name-only`; staged clone shows 0 such paths |
| No target identifiers; nothing under `source/` in `git status` | PASS | staged hook clean; grep for the connected target's name and account id over the scope: none; `source` is ignored (`.gitignore:2`) |
| Session files and downloaded logs mode 0600 | PASS | live: both session files 0600, all downloaded files 0600; `tools/aws-role.py:560-567`, `tools/alb-logs.py:134-136` |
| Python 3.9, stdlib only | PASS | suite on 3.9.6; imports in both tools are stdlib |
| Commit through the active hook, without `--no-verify` | CANNOT VERIFY | no commit exists yet. The live `make check` printed no "hook is not active" note, so the hook is active now |
| `README.md`: not one role; logs off until turned on | PASS | `README.md:24,26` |
| `docs/install.md`: on/off, what the role reads, what leaves the machine, where raw logs are | PASS | `docs/install.md:100-144` (see M1 on line 118) |
