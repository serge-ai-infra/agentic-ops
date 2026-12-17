**Verdict:** SURVIVES WITH CORRECTIONS

Worst load-bearing finding: a scan in which every call is classed `denied` still replaces the last good snapshot with an empty map and exits 0, and a refused session renewal is classed `denied` (finding 1).

Corrections: no checklist item fails and the code findings of `verification-2.md` are answered, but the protection added for failed scans does not cover the denied path, three Live items still need the operator's terminal, and the live run still exercises only the network branch and one subnet group.

Change mode, fresh context, artifacts only. Third verification: `verification.md` and `verification-2.md` exist and the work was revised after each. Scope: `git diff` plus untracked files, without `specs/port-terraform-rule/`. Checked on a machine with one connected account, referred to as `<target>` (environment `default`, one region `<region>`), with a live session. The profile was verified with one trivial read before anything was re-derived through it (`make check`: `OK    assumes the role`, `OK    can describe infrastructure`).

## `verification-2.md`, finding by finding

Each was checked in the code and, where possible, by running it.

1. **A scan whose calls fail replaces the last good snapshot, and `make check` calls the result OK** — ANSWERED for failed calls. FACT: `tools/aws-scan.py:775-779` moves a scan with any `failed` record to `raw/.<env>.failed/` and returns before the swap at `:780-786`; `branches()` skips dot-directories (`:689`), so the kept scan never enters `topology.yaml`; `main` prints `FAIL  the map was not replaced` and returns 1 (`:834-837`). Reproduced with the test stub in a temporary directory: a clean scan, then one in which every call errors (`Counter({'failed': 22, 'skipped': 5})`), then one with a single failed call: every file of the clean scan byte-identical both times, `raw/` holds `.default.failed` and `default`, and `map_line` on the surviving manifest reports the age of the clean scan (`OK    map scanned 5h00m ago`), not a fresh one. Spec D7 (`specs/map/spec.md:88-95`), `docs/install.md:66-68` and `.claude/skills/map/SKILL.md:44-47` say the same. Unit tests: `tests/test_aws_scan.py:465`, `:480`. The same loss is still reachable through `denied`: finding 1 below.
2. **The live run covers only part of the tree** — NOT ANSWERED, and not answerable by a revision: it is a property of the account. OBSERVED in this run: all five dependent calls had `invocations: 0`. See finding 3.
3. **Two Live outcomes rest on unit tests alone** — NOT ANSWERED. `login` scanning with and without `SCAN=0`, and `/map` leaving the operator's text alone, are CANNOT VERIFY again below, with what would settle them.
4. **`default` is both a directory name and a possible environment name** — ANSWERED. FACT: `tools/aws-role.py:90-91` refuses `default` as an environment in `profile_name`, which `main` calls for every command that has a target (`:1451-1452`). Unit test: `tests/test_aws_role.py:35`. Spec D2 states it (`specs/map/spec.md:63-64`).
5. **A candidate cites its evidence by array index** — ANSWERED. FACT: `.claude/skills/map/SKILL.md:79-80` asks for `<resource id>`, `<field>`, and `:84-85` forbids position; guarded by `tests/test_map_skill.py:55`. OBSERVED: the candidate on disk cites a resource id on both lines and no index.
6. **The checklist was amended after sign-off** — NOT CHANGED, and one more item was added the same way (`specs/map/checklist.md:23`, `:30`, `:40`, each marked with the verification that caused it, under `:3` "Fixed at sign-off"). All three tighten the list. Noted so the amendment stays visible.

## Checklist

### Tests

- PASS — `make test` passes: `Ran 118 tests in 0.240s`, `OK`.
- PASS — `test_every_call_is_allowed_by_the_role`: `tests/test_aws_scan.py:165`; ok.
- PASS — `test_every_call_is_a_read`: `tests/test_aws_scan.py:181`; ok.
- PASS — `test_every_call_is_regional`: `tests/test_aws_scan.py:187`; ok.
- PASS — `test_no_call_reads_target_health`: `tests/test_aws_scan.py:192`; ok.
- PASS — `test_every_command_uses_the_agent_profile`: `tests/test_aws_scan.py:412`; one `--profile` per invocation, none of the six `CREDENTIAL_ENV` names in the child environment.
- PASS — `test_no_session_writes_nothing_and_exits_1`: `tests/test_aws_scan.py:496`. The test mocks `scan`; re-checked without the mock, see Live.
- PASS — `test_access_denied_is_recorded_and_exit_is_0`: `tests/test_aws_scan.py:446`.
- PASS — `test_other_failure_is_recorded_and_exit_is_1`: `tests/test_aws_scan.py:457`.
- PASS — `test_a_scan_with_failed_calls_replaces_nothing`: `tests/test_aws_scan.py:465`; reproduced independently, above.
- PASS — `test_manifest_counts_match_the_raw_files`: `tests/test_aws_scan.py:434`.
- PASS — `test_a_scan_replaces_its_environment_as_a_whole`: `tests/test_aws_scan.py:502`; both halves present (a runner that dies after five calls leaves `raw/default/` and `topology.yaml` as they were; the next scan removes the stale file).
- PASS — `test_a_scan_leaves_other_environments_alone`: `tests/test_aws_scan.py:548`.
- PASS — `test_a_second_scan_at_the_same_time_is_refused`: `tests/test_aws_scan.py:517`; the lock is at `tools/aws-scan.py:707-715`, taken before `_scan` touches the staging directory.
- PASS — `test_a_hand_written_topology_stops_the_scan_before_any_call`: `tests/test_aws_scan.py:562`; `stub.calls == []`, file byte-identical. Re-checked through the real `main()`, see Expected result.
- PASS — `test_header_values_in_rule_conditions_are_removed`: `tests/test_aws_scan.py:369`.
- PASS — `test_resources_are_placed_under_their_vpc`: `tests/test_aws_scan.py:281`; VPC id, subnets, subnet group.
- PASS — `test_rules_nest_under_listeners_under_load_balancers`: `tests/test_aws_scan.py:333`.
- PASS — `test_a_resource_without_a_vpc_is_listed_outside_vpcs`: `tests/test_aws_scan.py:341`.
- PASS — `test_default_vpc_is_marked`: `tests/test_aws_scan.py:355`.
- PASS — `test_what_only_places_other_things_is_in_the_map_itself`: `tests/test_aws_scan.py:292`.
- PASS — `test_no_state_in_the_tree`: `tests/test_aws_scan.py:360`; positive control on the raw files.
- PASS — `test_not_covered_lists_denied_failed_skipped_and_unmapped_types`: `tests/test_aws_scan.py:487`.
- PASS — `test_topology_yaml_has_every_environment_present`: `tests/test_aws_scan.py:555`.
- PASS — `test_yaml_writer_quotes_what_would_change_meaning`: `tests/test_aws_scan.py:241`; two-space nesting at `:251`.
- PASS — `test_generated_file_starts_with_the_marker`: `tests/test_aws_scan.py:264`.
- PASS — `test_login_runs_the_scan_for_the_environment_it_opened`: `tests/test_aws_role.py:533`.
- PASS — `test_login_with_scan_0_does_not_scan`: `tests/test_aws_role.py:540`.
- PASS — `test_a_failed_scan_does_not_fail_login`: `tests/test_aws_role.py:545`; exit code 1 and `OSError`.
- PASS — `test_check_reports_map_age_and_never_fails_on_it`: `tests/test_aws_role.py:498`; fresh, old, never: exit 0 in all three.
- PASS — `test_skill_name_is_map`: `tests/test_map_skill.py:23`.
- PASS — `test_semantics_template_has_both_candidate_markers`: `tests/test_map_skill.py:28`.
- PASS — `test_template_carries_no_account_id_or_date`: `tests/test_map_skill.py:38`.

All 32 named tests appear in `unittest -v` output with `ok`.

### Live

- PASS — `make check TARGET=<target>`: exit 0; `OK    assumes the role`, `OK    can describe infrastructure`, `OK    cannot read secrets`, `OK    cannot read task definitions`.
- PASS — `make scan TARGET=<target>`: exit 0, twice; `OK    27 calls: 27 ok, 0 denied, 0 failed`.
- PASS — manifest: 27 calls, none without a status; 27 with status ok; 27 JSON files under the region directory; every `file` in the manifest exists, and the number of parts in each equals its `invocations`.
- PASS — two consecutive scans: the command lists are equal; `diff` of the two `topology.yaml` shows one line, `collected_at`.
- PASS — VPC count: `topology.yaml` 1, `aws ec2 describe-vpcs --query 'length(Vpcs)'` through the agent's profile 1. Subnets of that VPC: map 1, `describe-subnets --filters Name=vpc-id,...` 1, and unfiltered 1.
- PASS — resources re-derived from the raw file their call wrote: the subnet (`ec2.describe-subnets.json`: same `VpcId`, CIDR, zone), the route table (`ec2.describe-route-tables.json`: same `VpcId`, `Main: true`, both routes with their `GatewayId`), both security groups (`ec2.describe-security-groups.json`: same `VpcId`, `GroupName`, one ingress line per `IpPermissions` entry), the internet gateway (`ec2.describe-internet-gateways.json`: attachment to the same VPC), and outside the network branch the database subnet group (`rds.describe-db-subnet-groups.json`: same `VpcId`, same member list). All sit under the VPC the raw file names.
- PASS (vacuous) — `outside_vpcs` is `[]` in this account. The placement of an unplaceable resource is shown only by the unit test.
- PASS — the state `grep` on `topology.yaml` returns nothing (exit 1).
- CANNOT VERIFY — `make login` ends with the scan summary and renews `collected_at`; `SCAN=0` leaves it. Needs the operator's terminal, and nothing on disk records it: the manifest found before this run was newer than the session file. Checkable by the operator: note `collected_at`, run `make login TARGET=<target>`, compare; then `make login TARGET=<target> SCAN=0`, compare again. The three unit tests pass, and `Makefile:15` turns `SCAN=0` into `--no-scan`.
- PASS — `make check` age line: `OK    map scanned 7m ago` before this run's scans; `OK    map scanned just now` four seconds after the second one (`collected_at` against `date -u`); `OK    map scanned 2m ago` two minutes later.
- CANNOT VERIFY — without a session on a real target: the session was live and may not be closed by the checker. Checkable once the window has expired: `ls -lR source/<target>/map`, `make scan`, `ls -lR` again. Supporting evidence, not the live item: the real `main()` with `SOURCE` pointed at a temporary directory holding a connected entry and no session file returned 1, made 0 CLI invocations, left `ls -lR` unchanged and printed `FAIL  no live session: run make login TARGET=northwind`.
- CANNOT VERIFY — a hand-added line outside the block survives a second `/map`. Running `/map` is the work under test, and no before/after copy of a second run exists on disk. Checkable by the operator: add a line outside the markers, copy the file, run `/map <target>`, `diff` the text outside the markers. What the disk shows: `semantics.md` exists; outside the markers it differs from `templates/map/semantics.md` in the title line only; this run's two scans left it byte-identical (`cmp`).
- PASS — the one candidate present is labelled ASSUMPTION, cites two raw file, resource id and field references and has a `Confirmed by` line. Both references re-derive from the raw file as it is after this run's scans: the name at the cited group's `GroupName`, the contradiction at the same group's `IpPermissions`.

### Rules

- PASS — no AWS call outside describe, list, get: the table (`tools/aws-scan.py:134-183`) is the only source of commands (`:642`); the `aws-role.py` diff adds no AWS call, only `subprocess.call` of the scan tool (`tools/aws-role.py:1216-1225`).
- PASS — no volatile state in `topology.yaml` (grep above; `build_region` copies no state field and drops scaling-group members and gone resources); `meta.collected_at` is in the live file.
- PASS — manifest counts (above); the tagging limit is stated in the generated file (`tools/aws-scan.py:67-68`, present live as `not_covered.note`); closure through `outside_vpcs` and `unmapped_types`, both present live.
- PASS — five labels: `tests/test_map_skill.py:43` and a read of both files; the template uses all five, the skill no other.
- PASS — `.claude/skills/map/SKILL.md:28-30`: "No other profile, no AWS MCP server, no credentials in the environment, even when one of them is at hand."

### Invariants

- PASS — the change contains no account ID other than `123456789012` (and the repeated-digit fixtures already in `tests/test_aws_role.py`), no resource ID, no hostname, no domain other than `example.com` and vendor documentation hosts, and none of the connected target's name, account ID, VPC, subnet, gateway, route table or security group ids or names (searched for by value in every file in scope, the two earlier verifications included). Dates: `2026-05-14` and one invented `2026-04-14` (`tests/test_aws_role.py:500`). Notes under Identifiers below.
- PASS — `git status --short` lists nothing under `source/`.
- PASS — the `/onboard` grep returns nothing (exit 1).
- NOT APPLICABLE — `hooks/pre-commit` is not in the tree (`ls hooks`: no such directory), recorded as the checklist prescribes.
- PASS — `tools/aws-scan.py:41-52`: `argparse`, `collections`, `concurrent.futures`, `datetime`, `fcntl`, `importlib.util`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`. `ast.parse(..., feature_version=(3, 9))` accepts both tools and the three test files. Not run on a 3.9 interpreter: none is installed here.

### Docs

- PASS — `CLAUDE.md:27` (`make scan` under "Without asking"), `:18-20` (read `semantics.md` first), `:69`, `:71`, `:72` (Layout).
- PASS — `docs/install.md:38` among the daily commands; `:99`, `:101`, `:102` carry the same three rows as `CLAUDE.md`.
- PASS — `make help`: `make scan        [TARGET=] [ENV=]  Scan the account's VPCs ...` and `make login       TARGET= [ENV=] [DURATION=1h] [SCAN=0] ...`.
- PASS — `docs/install.md:51-53`: "`make login` ends with a scan of the environment it opened; `SCAN=0` skips it."
- PASS — `README.md` is not in `git status --short`.

## Expected result, line by line

- `make scan` output: header, calls line, VPC line, NOTE line and `written` line match in form; exit 0.
- `topology.yaml`: marker first, `target`, `environments.default.meta` with `collected_at`, `sources`, `not_covered`; `regions.<region>.vpcs.<id>` with `cidrs`, `default`, and all four sections, two of them `{}`; `outside_vpcs: []`. Differences from the sketch, as before: `name` is absent when the VPC has no Name tag, and `not_covered` carries only the keys that have content.
- `make login` block: CANNOT VERIFY live; unit tests pass.
- `make check` age line: matches. The never-scanned line is the expected text plus the arguments (`NOTE  no map yet: run make scan TARGET=...`); shown by the unit test only.
- `make login SCAN=0`: unit test and the Makefile flag; live CANNOT VERIFY.
- Without a session: "the `make check` message, exit 1, nothing changed" holds in the supporting run; live CANNOT VERIFY.
- Hand-written `topology.yaml`: unit test, and the real `main()` against a temporary directory with a stubbed live session: exit 1, 0 CLI invocations, `ls -lR` unchanged, a `FAIL` line naming the file. Not staged on the real target: it would mean replacing a file under `source/` by hand.
- `/map` leaves the template sections and a candidates block: confirmed from the file on disk. Second-run invariance and the chat close-out: CANNOT VERIFY.
- `make test` passes; the `/onboard` grep is empty.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL.

1. **An all-denied scan still costs the last good map, and a refused renewal counts as denied.** FACT: only `failed` records divert a scan (`tools/aws-scan.py:777`); `denied` goes on to the swap and the render (`:780-786`), exit 0. FACT: `invoke` classes an error as `denied` when `role.denied` finds `AccessDenied`, `UnauthorizedOperation`, `not authorized` or `explicit deny` anywhere in the CLI's stderr (`tools/aws-scan.py:645`, `tools/aws-role.py:269-271`). FACT: when the hourly renewal inside a session window is refused, the agent profile's credential helper prints `cannot renew the session for ... (<last line of the assume-role error>): run make login ...` (`tools/aws-role.py:1255-1256`, `renew_failed_message`). ASSUMPTION: the CLI relays that text in its own error (`Error when retrieving credentials from custom-process: ...`), and a refused `AssumeRole` reads `An error occurred (AccessDenied) ... is not authorized to perform: sts:AssumeRole ...`; confirmed or killed by one run with the role's trust removed on a test account. Reproduced with the test stub returning that text for every call, after a clean scan: `role.denied(msg): True`, `Counter({'denied': 22, 'skipped': 5})`, `topology.yaml` 188 lines → 44 with `vpcs: {}`, `raw/default/` 29 files → 2, `main` exit 0 with `OK    27 calls: 0 ok, 22 denied, 0 failed, 5 skipped`, `OK    0 VPCs in 1 region`, `OK    ...topology.yaml written`, and `map_line` then prints `OK    map scanned just now`. Failure: the role is deleted, its trust or its policy is changed by the account's admin, or an organisation policy lands, while the window recorded by `make login` is still open (up to 12h); the agent, which may run `make scan` without asking (`CLAUDE.md:27`), replaces a complete snapshot with an empty one and every line it prints says OK. The denials are listed under `not_covered.denied`, so the file does not lie; what is lost is the evidence, and the sentence in D7, "A failed scan must not cost the last good map, nor make `make check` report a fresh one" (`specs/map/spec.md:93-94`), holds for one of the two ways a scan can come back empty. D7 also says "Denied is an answer", so this is a consequence of the design, not a deviation; the case where the top-level VPC call itself is denied, or nothing at all is `ok`, is not distinguished from a role that lacks one service. No test covers a scan with zero `ok` calls.

2. **Three Live outcomes rest on unit tests or on a supporting run.** `login` scanning and `SCAN=0`; no session on a real target; `/map` leaving the operator's text alone. Each is CANNOT VERIFY above with what would settle it. The third is the one the spec's last Risk names as not covered by `make test`.

3. **The live run still covers only part of the tree.** OBSERVED: the dependent calls (listeners, rules, container services, Kubernetes clusters) ran zero invocations, and the compute and routing sections are empty. So the spec's first Risk (real response shapes, pagination to the end) is open for `compute`, `routing`, most of `data_stores`, every `expand` function, and the header scrub, which has never met a real rule; and three of the role's actions the table relies on have never been exercised against the deployed role. Not a defect in the code. Checkable by scanning an account that has those resources and repeating the re-derivation there.

4. **A reference to something not collected is rendered without a mark.** FACT: a subnet group's members are copied as given (`tools/aws-scan.py:506-509`, `:532-535`), and the same holds for the subnets of a scaling group, a service or a load balancer; nothing compares them with the collected subnets, although a whole VPC known only by reference is flagged `described: false` (`:340`). OBSERVED live: a group's member list and the subnets section of its VPC do not have the same ids. A reader can see it by comparing the two sections; the map does not say it. An observation, not a failure of any checklist item.

5. **The summary's first line says OK whatever the counts are.** FACT: `tools/aws-scan.py:609` prints `OK    N calls: ...` also when calls failed or none answered; the `FAIL` lines follow it. Cosmetic next to finding 1, and part of why that case reads as a success.

6. **The checklist keeps growing after sign-off.** See `verification-2.md` finding 6 above: three marked additions now.

## Lenses

- **Blast radius** — finding 1. Otherwise contained: writes only under `source/<target>/map/`; a scan killed midway leaves the previous snapshot and a `raw/.<env>.tmp` that the next scan removes; a scan with failed calls leaves everything and is kept in `raw/.<env>.failed/` until the next clean scan; a concurrent scan is refused before any call; a failed or refused scan does not change `login`'s result (unit tests). An environment disconnected later stays in `topology.yaml` until its `raw/<env>/` is removed by hand, as Rollback implies.
- **Reproducibility** — `AWS_CONFIG_FILE` stays on purpose (`tools/aws-scan.py:231`); other CLI settings of the caller's environment (endpoint, CA bundle, retry mode) still reach the CLI. `/map` is prompt text and is not covered by `make test`. No manual step outside the code for the scan.
- **Safety** — nothing writes to the estate; no access is widened; `iam/` is untouched; the table is checked against the role's Allow and Deny lists and ran live with 0 denied for the 22 calls that ran. Files under `raw/` and `topology.yaml` are created mode 0600, outside the tree; `semantics.md` and the directories take the default mode. The header scrub covers header conditions only; query-string values in a rule condition are kept and rendered (`tools/aws-scan.py:289-293`), which the spec's Risks name as "one known case, not the class".
- **Identifiers** — no FAIL. Notes for the operator's judgement under `rules/aws-safety.md`, "Nothing target-specific in the tree": the three verification files this change adds to a public tree say, without naming anything, which kinds of resource the connected account does and does not hold and which class the one candidate belongs to; and the test fixtures use private address ranges and a second invented date outside the placeholder table (`tests/test_aws_scan.py:32-39`, `tests/test_aws_role.py:500`), as the spec's own Expected result does. None matches a pattern or a real value searched for.
