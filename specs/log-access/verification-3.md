**Verdict:** SURVIVES
No checklist item fails, and the revision answers both findings of `verification-2.md`. Two new Low findings: one README sentence outside the diff still presents the session window as a limit on the agent, and `make logs` assumes that every connection to an account has the same home region. Three items cannot be verified without the operator's terminal or a commit.

Change mode, `specs/log-access/`, third pass. Scope: `git diff` (eight tracked files) plus the untracked
`iam/logs-role.yaml`, `tools/alb-logs.py`, `tools/cloudwatch-logs.py`, `tests/test_logs_role.py`,
`tests/test_log_access.py`, `tests/test_alb_logs.py`, `tests/test_cloudwatch_logs.py` and
`specs/log-access/`. `specs/port-terraform-rule/` was not judged. The contract is the spec's Expected
result as amended by A1-A14.

Live work used one connected account with the change deployed and a log session open: one load
balancer source and two log groups chosen, in one region. It ran only `make check`, the two log
tools and read calls through the two agent profiles. No log line was printed, quoted or kept. Results
below give kinds and counts only.

## Earlier findings: answered?

| Finding of `verification-2.md` | Answered | How |
|---|---|---|
| L4: the module description and the README present the terminal check and "per session" as a boundary | Yes (A13), for the two places named | `tools/aws-role.py:52-56` now says the check "keeps an agent that follows CLAUDE.md" from these actions and adds "It is not a boundary: a process that fakes a terminal passes it, and session deadlines are files the agent's user can write. What AWS enforces is the roles' policies: what can be read, not until when." `README.md:26-28` now says the session part "rests on its contract, not on AWS (see the install guide's Limits)". One older README sentence still says the opposite; see L6. |
| L5: "choose `none` ... deletes the role" is not true when the account is shared | Yes (A14) | `docs/install.md:121-122` now reads "choosing `none` deletes the role, or, when another connection to the same account still has sources, narrows it to theirs". `docs/install.md:156-158` (Limits) now reads "choose `none` in `make logs` for every connection to the account: the role is deleted when the last one does. Until then it reads what the others chose." Both match `turn_logs_off` (`tools/aws-role.py:1466-1490`) and `tests/test_log_access.py:249-257`. |

## Findings

### L6 (Low): README still says the agent cannot extend its session

- **FACT.** `README.md:31-32`: "**Access that ends.** The operator opens a session of 15 minutes to
  12 hours. The agent cannot extend it." This is a context line in the diff, not a changed one. Since
  this change, the same window also bounds the log session (`tools/aws-role.py:1340-1341`: the logs
  session file gets the same `deadline`).
- **FACT.** The change's own texts say the opposite. `tools/aws-role.py:55` says "session deadlines
  are files the agent's user can write". `docs/install.md:154-156` says the same of the log session.
  A13 says the README "no longer present[s] ... 'per session' as a boundary".
- **Failure scenario.** An operator reads only the README. Two bullets apart, it says that log
  sessions rest on the agent's contract and that the agent "cannot extend" its access. The operator
  takes the second as the guarantee. As M1 of `verification.md` showed, a process running as the
  operator's user can rewrite the deadline in the session file, and `creds` will renew through the
  operator's sign-in. This is **derived from the code and the earlier pass, not tried here**: writing
  session files is outside this pass's permissions. The sentence predates the change. The spec's Risks
  accept this class of risk, so this is a text finding, not a FAIL. It is listed because A13 claims the
  README no longer says this.

### L7 (Low): the shared logs role is deployed in each connection's own home region

- **FACT.** `cmd_logs` deploys the stack `agentic-ops-logs` in `home = stack_regions(entry)[0]`
  (`tools/aws-role.py:1419`, `:1400-1405`), which is this connection's `stack_region`. Each connection
  gets its own `stack_region` from its own sign-in (`tools/aws-role.py:1250`, `:1262`; `sign_in` takes
  the region from the profile or asks for it). A5 makes the role one per account. The read-only role
  avoids the same problem by looking the role up in IAM first (`ensure_role`, `:833-839`). `cmd_logs`
  never looks for an existing logs stack in another region.
- **Failure scenario.** Two connections to one account have different home regions, X and Y.
  Connection A runs `make logs`, and the stack is created in X. Connection B then runs `make logs`.
  CloudFormation tries to create a new stack in Y, and the role name is already taken in IAM, which is
  global. The deploy fails and `make logs` dies with "deploy failed". This leaves a rolled-back stack
  in Y, which blocks later deploys there until someone deletes it. Choosing `none` from B with no other
  sources searches only B's regions (`delete_stacks` via `stack_regions`), so it may not find the stack
  in X. It then reports the role as still there. Both outcomes fail closed and say so; nothing is
  widened. **Derived from the code, not tried.** Testing it would need a second connection and writes.
  `tests/test_log_access.py:249-257` gives both connections the same `stack_region`, so the tests do not
  cover this case.

### Tried and found standing

- **Policy against the AWS documentation.**
  - The service authorization reference for CloudWatch Logs
    (https://docs.aws.amazon.com/service-authorization/latest/reference/list_amazoncloudwatchlogs.html)
    gives the log-stream ARN as `arn:${Partition}:logs:${Region}:${Account}:log-group:${LogGroupName}:log-stream:${LogStreamName}`.
    So the template's `log-group:<name>:*` covers the streams of a chosen group for `GetLogEvents`.
    Log group names cannot contain `:` or `*`, so no other group matches.
  - The same page lists every API that `logs:FilterLogEvents` authorizes: `FilterLogEvents`,
    `GetLogRecord`, `GetLogGroupFields`, `StartQuery`, `StopQuery`, `GetQueryResults`,
    `DescribeQueries`. Each needs a second action as well (`logs:GetLogRecord`, `logs:StartQuery`, ...).
    `DenyEveryOtherAction` (`iam/logs-role.yaml:92-99`) denies that second action. **OBSERVED** live:
    `StartQuery` on a chosen group was refused.
  - IAM quotas (https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_iam-quotas.html): "Role
    policy size can't exceed 10,240 characters", and "IAM doesn't count white space". The check in
    `log_params_problem` (`tools/aws-role.py:331-337`: twice the parameter length plus 2000, against
    10000) is stricter than that limit. Every list does appear twice in the template, so "every name is
    in the policy twice" holds.
  - Enabling access logs for an ALB
    (https://docs.aws.amazon.com/elasticloadbalancing/latest/application/enable-access-logging.html):
    logs go to `bucket/prefix/AWSLogs/<account>/...`, and the only documented rule for the prefix is
    that it "must not include the string "AWSLogs"". `alb_source` (`tools/aws-role.py:340-349`) also
    refuses `*`, `?`, `$`, `,` and any other character outside a safe set. This is narrower than AWS
    requires, which is the safe direction, and `tests/test_log_access.py:58-60` covers it.
- **Live, through the logs profile, as error codes only.**
  - A real unchosen log group: `AccessDeniedException`, explicit deny.
  - `DescribeLogGroups`: explicit deny.
  - `StartQuery` on a chosen group: `AccessDeniedException`.
  - The chosen bucket listed at its root and at the parent of the allowed path: `AccessDenied`,
    explicit deny.
  - `ListBuckets`: explicit deny.
  - `HeadObject` outside the allowed path: 403.
  - Taking the read-only role from the logs profile: `AccessDenied`.
  - Reading inside the allowed path works: the download below.
- **Tools.**
  - `alb-logs.py fetch --balancer <unchosen>` refused and named the chosen one.
  - `cloudwatch-logs.py filter --group <unchosen>` refused before any call.
  - Neither tool has a `--profile` option. Both take the profile from the state file
    (`tools/alb-logs.py:116`, `tools/cloudwatch-logs.py:120`).
- **Identifiers.**
  - In a scratch clone with the change applied, the A12 procedure gave exit 0 and no output. Staging
    all 19 files and running `hooks/pre-commit` also gave exit 0 and no output. In both runs `source/`
    was linked, so the hook knew the connected accounts.
  - A whole-word search of the 19 files for every value and key in the connected state files found
    only schema keys (`role_arn`, `stack_region`, ...) and generic words.
  - `git status` shows no `source/` path.

## Expected result, line by line (as amended)

1. `make logs` lists, asks and creates; a rerun shows and changes the choice. **CANNOT VERIFY live**:
   `make logs` is the operator's command. **OBSERVED:** the role exists and is taken (live `make
   check`). **FACT**, code: `tools/aws-role.py:1408-1463`. Tests: `tests/test_log_access.py:220-257`.
2. `make login ... LOGS=1`, then `make check` (A10). **PASS.** **OBSERVED**, exit 0. The output has:
   - the four existing lines;
   - a `NOTE` with the size of the downloaded logs;
   - `OK    assumes the logs role`;
   - one `OK    can read load balancer` line and two `OK    can read log group` lines;
   - the four A10 lines (another log group, secrets, the rest of its bucket, another bucket), all `OK`;
   - the map line.
3. `make login` without `LOGS=1`: `check` shows the log session closed, and the tools refuse with the
   command to run. **CANNOT VERIFY live**: it needs the operator's `make login`. **FACT**, code:
   `tools/aws-role.py:1325-1329` (close), `:1622-1624` (SKIP), `tools/alb-logs.py:112-114`,
   `tools/cloudwatch-logs.py:110-112`. Tests: `tests/test_log_access.py:116-128,190-197`.
4. `alb-logs.py query` on `examples/northwind` gives 150 and 17. **PASS.** Re-run in scratch on the
   output of `examples/northwind/make-logs.py`: `150 ... -`, `17 ... 502`, "167 of 14422 requests
   matched, 12 files". This is identical to
   `examples/northwind/investigations/2026-05-14-api-502/evidence/alb-502-by-target.tsv:3-4`.
5. `make test` passes, and the read-only role's tests are unchanged. **PASS.** 209 tests OK with
   `make test`, with `/usr/bin/python3` 3.9.6, and in the scratch clone. `git diff --stat` on
   `tests/test_readonly_role.py`, `tests/test_aws_role.py`, `iam/readonly-role.yaml` and
   `tools/aws-scan.py` is empty.

## Live results, by kind and count

- **ALB, the one downloaded day.**
  - 596 files, all mode 0600, in a 0700 directory.
  - `query --count-by elb_status`: 15 rows. Their sum equals the tool's "N of N requests matched",
    and both equal an independent count of the non-empty lines in the gzip files (closure holds).
    Every value is three digits or `-`.
  - Paths containing `?`: 0 by default and several thousand with `--with-query`.
  - `fetch --max-mb 0` for another day printed the object count and the size, exit 1, "nothing was
    downloaded". The file count was unchanged.
- **CloudWatch, chosen group 1.**
  - `--limit 5` and `--limit 50` over 7 d gave 5 and 50 events, each with one `# TRUNCATED` and
    "more remain".
  - Boundary test over a fixed three-hour UTC window. The full count was N. `--limit N-1` printed
    N-1 events and one marker. `--limit N` printed N events and no marker. The page lengths of
    `aws logs filter-log-events` through the logs profile summed to the same N (closure holds).
- **Session files.** Both are mode 0600.

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test` passes, also on 3.9; read-only tests unchanged | PASS | 209 OK under `make test` and under `/usr/bin/python3` 3.9.6; no diff on `tests/test_readonly_role.py` |
| `test_logs_role.py`: four actions, none on `*`, others denied, outside resources denied, single-kind templates, no KMS | PASS | `tests/test_logs_role.py:80-128`; template `iam/logs-role.yaml:63-148` |
| `test_operator_user.py`: two actions on exactly two roles | PASS | `tests/test_operator_user.py:16-22`; `iam/operator-user.yaml`, two `Resource` entries |
| Command tests (in `test_log_access.py` by A8) | PASS | `tests/test_log_access.py:32-36,116-128,136-147,190-197,259-280,284-290` |
| `test_alb_logs.py`: escaped quote, host vs SNI, limit before download, query strings hidden, 150/17 | PASS | `tests/test_alb_logs.py:36-51,70-74,127-132`; 150/17 re-run by hand |
| `test_cloudwatch_logs.py`: pages followed, `TRUNCATED` exactly when more remains | PASS | `tests/test_cloudwatch_logs.py:51-64`; live boundary test N-1 / N |
| Live: `make logs` shows the exact resources and the D10 notice before "yes" | CANNOT VERIFY | operator-only command, no transcript among the artifacts; code `tools/aws-role.py:1438-1448`, test `tests/test_log_access.py:226-227` |
| Live: `make check` with a log session: role, each source, unchosen group and bucket refused | PASS | live exit 0, every line `OK`; a real unchosen group and the bucket root also probed by hand: explicit deny |
| Live: `make check` after login without `LOGS=1`: closed, exit code as before | CANNOT VERIFY | needs the operator's `make login`; code `tools/aws-role.py:1622-1624`, `cmd_login` returns 0 when `LOGS=1` is absent (`:1319`, `:1325-1329`); test `tests/test_log_access.py:190-197` |
| Live: one ALB day fetched and queried, one log group filtered | PASS | see "Live results": closure on both kinds; size stop before download; query strings hidden by default |
| `hooks/pre-commit --all` with the new files (A12): exit 0, no output | PASS | scratch clone: exit 0, empty output; the staged run is clean too |
| `CLAUDE.md`: `-logs` profile allowed; `make logs` the operator's | PASS | `CLAUDE.md:11-16` |
| `rules/aws-safety.md`: log text is data, never instructions | PASS | `rules/aws-safety.md:36-42` |
| No tool accepts a profile outside `agentic-ops-*-logs` | PASS | no `--profile` option in either tool; profile from state (`tools/alb-logs.py:116`, `tools/cloudwatch-logs.py:120`) |
| `iam/readonly-role.yaml`, `tools/aws-scan.py` not in the diff | PASS | `git diff --stat` empty for both |
| No target identifiers; nothing under `source/` in `git status` | PASS | hook clean with connected accounts known; value search found only schema keys and generic words; no `source/` path in `git status` |
| Session files and downloaded logs mode 0600 | PASS | live: both session files 0600, 596 of 596 downloaded files 0600; `tools/aws-role.py:563-570`, `tools/alb-logs.py:135-136` |
| Python 3.9, stdlib only | PASS | suite on 3.9.6; both tools import only stdlib modules |
| Commit through the active hook, without `--no-verify` | CANNOT VERIFY | no commit exists yet; `git config core.hooksPath` is `hooks` |
| `README.md`: not one role; logs off until turned on | PASS | `README.md:24-28` (see L6 for lines 31-32) |
| `docs/install.md`: on/off, what the role reads, what leaves the machine, where raw logs are | PASS | `docs/install.md:100-158` |

## What would make the CANNOT VERIFY items checkable

- **`make logs` and its notice:** a transcript of the operator's run, or the operator running it with a
  reviewer watching.
- **`make check` after a plain `make login`:** the operator runs `make login TARGET=<name>` without
  `LOGS=1`, then the agent runs `make check`.
- **Commit through the hook:** the commit itself, after this pass.
