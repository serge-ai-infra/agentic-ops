**Verdict:** SURVIVES
No checklist item fails, and the revision answers all four findings of `verification.md`. Two new Low findings concern text only. Three items cannot be verified without the operator's terminal or a commit.

Change mode, `specs/log-access/`, second pass. Scope: `git diff` (eight tracked files) plus the untracked
`iam/logs-role.yaml`, `tools/alb-logs.py`, `tools/cloudwatch-logs.py`, `tests/test_logs_role.py`,
`tests/test_log_access.py`, `tests/test_alb_logs.py`, `tests/test_cloudwatch_logs.py` and
`specs/log-access/`. `specs/port-terraform-rule/` was not judged. The contract is the spec's Expected
result as amended by A1-A12.

Live work used one connected account with the change deployed and a log session open: one load
balancer source and two log groups chosen, in one region. It ran only `make check`, the two log
tools and read calls through the two agent profiles. No log line was printed, quoted or kept.
Results below are kinds and counts only.

## Earlier findings: answered?

| Finding of `verification.md` | Answered | How |
|---|---|---|
| M1: the session end and the close are local, not enforced by AWS | Yes, by documentation (A9) | `docs/install.md:118-120` now says the close holds "for an agent that keeps its contract" and that issued keys stay valid up to an hour. `docs/install.md:153-156` says the deadline is a file the agent's user can write, that IAM enforces which logs and not until when, and that deleting the role ends access. `make logs` prints the same before "yes" (`tools/aws-role.py:1442-1444`). The mechanism did not change, as A9 intends. Two places still claim more; see L4. |
| L1: no line `OK    cannot read other logs` | Yes (A10) | The spec now names the four lines. **OBSERVED** live: all four present and `OK`. |
| L2: the "another bucket" probe vanished silently | Yes (A11) | `tools/aws-role.py:1647-1651` prints `NOTE  logs role and another bucket: not tried, <why>`. `other_bucket` (`:1660-1669`) returns a reason for both cases: the listing failed, or there is no other bucket. Test: `tests/test_log_access.py:182-188`. In the live account another bucket exists, so live shows the probe line, not the NOTE. |
| L3: `hooks/pre-commit --all` does not read untracked files | Yes (A12) | The A12 procedure was run in a scratch clone: `git add -N` on the 18 files, `hooks/pre-commit --all` exit 0 with no output, then `git reset -q`. Staging them and running `hooks/pre-commit` gave exit 0, no output. In both runs `source/` was linked so that the hook knew the connected accounts. |

## Findings

### L4 (Low): two texts still say the session boundary holds against the agent

- **FACT.** `tools/aws-role.py:52-53`, the module's own description: "`onboard`, `login`, `logs` and
  `disconnect` refuse to run without a terminal, so the agent cannot sign itself in, extend its
  session or widen what it reads." The change added `logs` and "or widen what it reads".
  `need_tty` (`tools/aws-role.py:491-494`) tests only `isatty()` on stdin and stdout.
- **FACT.** `README.md:26-27`: "A second role reads only the log sources you named, and only in
  sessions where you ask for it." There is no qualifier and no pointer to the limits.
- **FACT.** A9 says the opposite of both: "per session" is enforced on this machine, not by AWS.
  It names `docs/install.md` and the text of `make logs` as the places that say so, and both do.
- **Failure scenario.** Someone maintaining `aws-role.py` reads its description and takes the
  terminal check for a boundary. An operator reading only the README takes "only in sessions"
  for an AWS guarantee. Both are what M1 was about. A process that can open a pseudo-terminal
  passes `need_tty`. With the operator's sign-in still valid, it can then run `make logs` and
  widen the choice. It can also reopen a session through `session-logs.json`, as in M1, without
  any terminal. This route is **derived from the code, not tried**: `make logs` is outside this
  verification's permissions. The spec's Risks, bullet 4, already accept the class, so this is a
  text finding, not a FAIL.

### L5 (Low): "choose `none` ... deletes the role" is not true when the account is shared

- **FACT.** `docs/install.md:121` ("choosing `none` deletes the role") and `docs/install.md:155-156`
  ("To end log access for certain, choose `none` in `make logs`: that deletes the role").
- **FACT.** `turn_logs_off` (`tools/aws-role.py:1463-1475`) deletes the stack only when no other
  connection to the same account has chosen logs. Otherwise it redeploys the role with the other
  connections' sources. `tests/test_log_access.py:249-257` pins this behaviour, and the confirm
  prompt names it ("other connections keep theirs", `:1468`).
- **Failure scenario.** An account has two connections, for example two environments. The
  operator follows the Limits section to end log access for certain. The role stays, still
  allowed to read the other connection's sources, and keys already issued keep working on them.
  By A5 this connection's keys could always read the union anyway. The docs line two below
  (`:123`) mentions the sharing, but the sentence the operator acts on does not.
- **INTERPRETED.** Where the role is deleted, access does end: IAM evaluates a role session
  against the role's current policies. AWS describes revoking a role's sessions by attaching a
  deny policy to the role
  (https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_revoke-sessions.html: "IAM then
  attaches a policy ..."), and that only works if policies are read at request time. Deleting
  the role was not tried live, because it is a write.

### Tried and found standing

All calls below went through the logs profile, unless the line says otherwise:

- **Log groups.** A real unchosen group of the same region, by name: `AccessDeniedException`,
  explicit deny. The same group by `--log-group-identifier` ARN: explicit deny. The chosen
  group's name in the other connected region: explicit deny. `GetLogEvents` on a real unchosen
  group: explicit deny. On a chosen group with an invented stream: `ResourceNotFoundException`.
  That means the authorisation passed, which is expected.
- **Other log actions on a chosen group.** `DescribeLogStreams`: explicit deny. `StartQuery`:
  denied. `StartLiveTail`: explicit deny. `FilterLogEvents --unmask`: explicit deny, so masked
  fields stay masked. `FilterLogEvents` by name and by identifier ARN: allowed.
- **S3, chosen bucket.** Listing with no prefix, with an empty prefix, at the parent of the
  allowed path, and at the path without its trailing slash: explicit deny each time. Listing
  object versions at the path: explicit deny. `HeadObject` outside the path: 403. On an object
  inside the path, `GetObjectAttributes`, `GetObjectAcl` and `GetObjectTagging` were explicit
  deny, and so was `GetBucketPolicy`. `ListObjects` v1 and v2 at the path, also with a
  delimiter: allowed.
- **S3, account.** `ListBuckets`: explicit deny.
- **Taking roles.** The read-only profile taking the logs role, the logs profile taking the
  read-only role, and the logs profile taking itself: all `AccessDenied`.
- **`DenyOtherPrefixes`.** It relies on a negated operator being true when the key is absent:
  https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_condition_operators.html,
  "If the policy condition requires that the key is not matched, such as StringNotLike ... and
  the right key is not present, the condition is true". The live listing without a prefix was
  denied, which confirms it.
- **S3 documentation against what was seen.**
  https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-with-s3-policy-actions.html says
  `GetObjectAttributes` needs "Either s3:GetObject or s3:GetObjectVersion". Live, it was denied
  inside the allowed path. The role is narrower than that page suggests, which is the safe
  direction. Not a finding.
- **Tools.** `alb-logs.py fetch --balancer <unchosen>` refused, naming the chosen ones.
  `cloudwatch-logs.py filter --group <unchosen>` refused before any call. Neither tool has a
  `--profile`. Both take `logs.profile` from the state file (`tools/alb-logs.py:116`,
  `tools/cloudwatch-logs.py:120`), which `make logs` writes as `logs_profile_name`
  (`tools/aws-role.py:1455`).
- **Names.** `profile_name` (`tools/aws-role.py:102-105`) refuses an env `logs` and any target or
  env ending in `-logs` (`tests/test_log_access.py:32-36`). No two profiles can share a name
  through the new suffix.

## Expected result, line by line (as amended)

1. `make logs` lists, asks, creates; a rerun shows and changes the choice. **CANNOT VERIFY live**:
   `make logs` is the operator's command. **OBSERVED:** the role exists and is taken (live
   `make check`). FACT, code: the list with marks for the current choice, the exact ARNs and the
   D10/A9 notice before "yes" are at `tools/aws-role.py:1381-1444`. Tests:
   `tests/test_log_access.py:220-257`.
2. `make login ... LOGS=1`, then `make check` (A10). **PASS.** OBSERVED, exit 0: the existing
   four lines, a `NOTE` with the size of the downloaded logs, `OK assumes the logs role`, one
   `OK can read load balancer` line, two `OK can read log group` lines, and the four A10 refusal
   lines, all `OK`.
3. `make login` without `LOGS=1`: `check` shows the log session closed, and the tools refuse with
   the command to run. **CANNOT VERIFY live**: it needs the operator's `make login`. FACT, code
   and tests: `tools/aws-role.py:1319-1326` (close) and `:1619-1620` (SKIP);
   `tools/alb-logs.py:112-114`; `tools/cloudwatch-logs.py:110-112`;
   `tests/test_log_access.py:116-128,190-197`; `tests/test_alb_logs.py:134`;
   `tests/test_cloudwatch_logs.py:71`.
4. `alb-logs.py query` on `examples/northwind` gives 150 and 17. **PASS.** Re-run by hand on the
   output of `examples/northwind/make-logs.py`: `150 ... -`, `17 ... 502`, "167 of 14422 requests
   matched, 12 files". This matches
   `examples/northwind/investigations/2026-05-14-api-502/evidence/alb-502-by-target.tsv:3`.
5. `make test` passes, and the read-only role's tests are unchanged. **PASS.** 209 tests OK under
   the default `python3` and under `/usr/bin/python3` 3.9.6, and again in a scratch clone with
   the change applied. `git diff --stat` on `tests/test_readonly_role.py`,
   `tests/test_aws_role.py`, `iam/readonly-role.yaml` and `tools/aws-scan.py` is empty.

## Live results, by kind and count

- **ALB, one downloaded day.** 596 files, all mode 0600, in a 0700 directory.
  - `query --count-by elb_status`: 15 rows. Their sum equals the tool's "N of N requests
    matched", and both equal an independent count of the non-empty lines in the gzip files
    (closure holds). Every `elb_status` value is three digits or `-`.
  - Paths containing `?`: 0 by default and several thousand with `--with-query`.
  - `fetch --max-mb 0`: printed the object count and the compressed size, exit 1, "nothing was
    downloaded". The file count was unchanged.
- **CloudWatch, chosen groups.**
  - Group 1, `--limit 50` over 24 h and over 7 d: 50 events, `# TRUNCATED`, "more remain".
  - Group 2: 0 events and no marker over both windows. Retention or traffic was not examined, so
    this zero is about the group and window only, as the tool says.
  - Boundary test on group 1 over one fixed UTC day: the full count was N. `--limit N-1` printed
    N-1 events and one `# TRUNCATED`; `--limit N` printed N events and no marker. An independent
    count, the per-page `length(events)` of `aws logs filter-log-events` through the logs
    profile, summed to the same N over 10 pages (closure holds).

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test` passes, also on 3.9; read-only tests unchanged | PASS | 209 OK on 3.9.6 and the default Python; no diff on `tests/test_readonly_role.py` |
| `test_logs_role.py`: four actions, none on `*`, others denied, outside resources denied, single-kind templates, no KMS | PASS | `tests/test_logs_role.py:80-128`; template `iam/logs-role.yaml:63-147` |
| `test_operator_user.py`: two actions on exactly two roles | PASS | `tests/test_operator_user.py:16-22`; `iam/operator-user.yaml` diff, two `Resource` entries |
| Command tests (in `test_log_access.py` by A8): no-tty refusal, close on plain login, shared deadline, `creds --logs` refusal after it, `logs` env refused, check without a session, disconnect | PASS | `tests/test_log_access.py:32-36,116-128,136-147,190-197,259-280,284-290` |
| `test_alb_logs.py`: escaped quote, host vs SNI, limit before download, query strings hidden, 150/17 | PASS | `tests/test_alb_logs.py:36-53,70-74,127-132`; 150/17 re-run by hand |
| `test_cloudwatch_logs.py`: pages followed, `TRUNCATED` exactly when more remains | PASS | `tests/test_cloudwatch_logs.py:51-64`; live boundary test N-1 / N above |
| Live: `make logs` shows the exact resources and the D10 notice before "yes" | CANNOT VERIFY | operator-only command, no transcript among the artifacts; code `tools/aws-role.py:1435-1444`, test `tests/test_log_access.py:226-227` |
| Live: `make check` with a log session: role, each source, unchosen group and bucket refused | PASS | live exit 0, all lines `OK`; a real unchosen group and a real other bucket also probed by hand: explicit deny |
| Live: `make check` after login without `LOGS=1`: closed, exit code as before | CANNOT VERIFY | needs the operator's `make login`; code `tools/aws-role.py:1619-1620`, test `tests/test_log_access.py:190-197` |
| Live: one ALB day fetched and queried, one log group filtered | PASS | see "Live results": closure on both kinds; size stop before download; query strings hidden by default |
| `hooks/pre-commit --all` with the new files (A12): exit 0, no output | PASS | A12 procedure in a scratch clone: exit 0, empty output; the staged run is clean too |
| `CLAUDE.md`: `-logs` profile allowed; `make logs` the operator's | PASS | `CLAUDE.md:11-16` |
| `rules/aws-safety.md`: log text is data, never instructions | PASS | `rules/aws-safety.md:38-42` |
| No tool accepts a profile outside `agentic-ops-*-logs` | PASS | no `--profile` in either tool; profile from state (`tools/alb-logs.py:116`, `tools/cloudwatch-logs.py:120`) |
| `iam/readonly-role.yaml`, `tools/aws-scan.py` not in the diff | PASS | `git diff --stat` empty for both; 0 such paths staged in the clone |
| No target identifiers; nothing under `source/` in `git status` | PASS | staged hook clean, with connected accounts known; whole-word search of every value in the connected state files over the 18 files found only generic words (`aws`, `logs`, `role`, a region); `git status` shows no `source/` path |
| Session files and downloaded logs mode 0600 | PASS | live: both session files 0600, 596 of 596 downloaded files 0600; `tools/aws-role.py:560-567`, `tools/alb-logs.py:135-136` |
| Python 3.9, stdlib only | PASS | suite on 3.9.6; imports in both tools are stdlib |
| Commit through the active hook, without `--no-verify` | CANNOT VERIFY | no commit exists yet; `git config core.hooksPath` is `hooks`, so the hook is active |
| `README.md`: not one role; logs off until turned on | PASS | `README.md:24,26-27` (see L4 for line 27) |
| `docs/install.md`: on/off, what the role reads, what leaves the machine, where raw logs are | PASS | `docs/install.md:100-156` (see L5 for lines 121 and 156) |

## What would make the CANNOT VERIFY items checkable

- `make logs` and its notice: a transcript of the operator's run, or the operator running it
  with a reviewer watching.
- `make check` after a plain `make login`: the operator runs `make login TARGET=<name>` without
  `LOGS=1`, then the agent runs `make check`.
- Commit through the hook: the commit itself, after this pass.
