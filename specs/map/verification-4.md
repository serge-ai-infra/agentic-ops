**Verdict:** SURVIVES WITH CORRECTIONS

Worst load-bearing finding: two Live items, `make login` ending with the scan and `/map` leaving the operator's text alone on a second run, still have no evidence beyond unit tests and the skill's wording (finding 1).

Corrections: no checklist item fails and the code findings of `verification-3.md` are answered, but the acceptance claim is narrower than the checklist reads: two Live items need the operator's terminal, the live run again exercised only the network branch and one subnet group, and a scan in which the VPC call answers while most others are refused still replaces the map with exit 0.

Change mode, fresh context, artifacts only. Fourth verification: `verification.md`, `verification-2.md` and `verification-3.md` exist and the work was revised after each. Scope: `git diff` plus untracked files, without `specs/port-terraform-rule/`. Checked on a machine with one connected account, referred to as `<target>` (environment `default`, one region `<region>`). The session was live for the first part of the run and its window ended during it, so both the session-dependent items and the item about a scan without a session were checked on the real target. The profile was verified with one trivial read before anything was re-derived through it (`make check`: `OK    assumes the role`, `OK    can describe infrastructure`).

## `verification-3.md`, finding by finding

Each was checked in the code and, where possible, by running it.

1. **An all-denied scan still costs the last good map, and a refused renewal counts as denied** — ANSWERED for the case it names. FACT: `tools/aws-scan.py:692-700` (`not_replacing`) returns a reason when any call failed or when `ec2.describe-vpcs` has status ok in no region; `:799-803` moves such a scan to `raw/.<env>.failed/` and returns before the swap at `:804-810`; `main` prints `FAIL  the map was not replaced (...)` and returns 1 (`:858-862`). Reproduced through the real `main()` against a temporary directory with the test stub: a clean scan, then one in which every call returns the refused-renewal text quoted in `verification-3.md`: `NOTE  27 calls: 0 ok, 22 denied, 0 failed, 5 skipped`, `FAIL  the map was not replaced (ec2.describe-vpcs answered in no region)`, exit 1, every file of the clean scan byte-identical, `raw/` holds `.default.failed` and `default`, and `map_line` on the surviving manifest reports the clean scan's age. Unit tests: `tests/test_aws_scan.py:481`, `:496`. Spec D7 (`specs/map/spec.md:93-95`), `docs/install.md:66-68` and `.claude/skills/map/SKILL.md:44-47` say the same. What remains is narrower: finding 2 below.
2. **Three Live outcomes rest on unit tests or on a supporting run** — ANSWERED FOR ONE of three, by this run and not by a revision: the scan without a session was checked on the real target (Live, below). The other two are CANNOT VERIFY again: finding 1 below.
3. **The live run still covers only part of the tree** — NOT ANSWERED, and not answerable by a revision: it is a property of the account. OBSERVED again: all five dependent calls had `invocations: 0`; `compute` and `routing` are `{}`. Finding 3 below.
4. **A reference to something not collected is rendered without a mark** — ANSWERED for subnet groups, which is what D9 now promises (`specs/map/spec.md:109-110`). FACT: `tools/aws-scan.py:350-353` (`known`) splits a group's members into `subnets` and `subnets_not_collected`; used for database and cache subnet groups at `:517` and `:543`. OBSERVED live: the one subnet group shows one member under `subnets` and five under `subnets_not_collected`; one of the five, asked for by id through the agent's profile, returns `InvalidSubnetID.NotFound`, and the unfiltered subnet count is 1, so the split matches what the API holds. Not extended to the subnets of a scaling group, a container service, a Kubernetes cluster or a load balancer, which are still copied as given (`:445`, `:458`, `:467`, `:489`); the spec does not promise it.
5. **The summary's first line says OK whatever the counts are** — ANSWERED. FACT: `tools/aws-scan.py:617-620` prints `FAIL` with failed calls, `NOTE` with denied or skipped ones, `OK` otherwise. Unit test: `tests/test_aws_scan.py:503`. Seen in the reproduction above (`NOTE  27 calls: 0 ok, ...`).
6. **The checklist keeps growing after sign-off** — NOT CHANGED, and one more item was added the same way: `specs/map/checklist.md:25`, marked with the verification that caused it. Four marked additions now (`:23`, `:25`, `:32`, `:42`) under `:3` "Fixed at sign-off". All four tighten the list.

## Checklist

### Tests

- PASS — `make test` passes: `Ran 121 tests in 0.257s`, `OK`.
- PASS — `test_every_call_is_allowed_by_the_role`: `tests/test_aws_scan.py:166`; ok.
- PASS — `test_every_call_is_a_read`: `tests/test_aws_scan.py:182`; ok.
- PASS — `test_every_call_is_regional`: `tests/test_aws_scan.py:188`; ok.
- PASS — `test_no_call_reads_target_health`: `tests/test_aws_scan.py:193`; ok.
- PASS — `test_every_command_uses_the_agent_profile`: `tests/test_aws_scan.py:413`; one `--profile` per invocation, none of the six `CREDENTIAL_ENV` names in the child environment.
- PASS — `test_no_session_writes_nothing_and_exits_1`: `tests/test_aws_scan.py:527`. The test mocks `scan`; the same was checked live on the real target, below.
- PASS — `test_access_denied_is_recorded_and_exit_is_0`: `tests/test_aws_scan.py:447`.
- PASS — `test_other_failure_is_recorded_and_exit_is_1`: `tests/test_aws_scan.py:458`.
- PASS — `test_a_scan_with_failed_calls_replaces_nothing`: `tests/test_aws_scan.py:466`.
- PASS — `test_a_scan_that_cannot_list_vpcs_replaces_nothing`: `tests/test_aws_scan.py:481`; reproduced independently, above.
- PASS — `test_manifest_counts_match_the_raw_files`: `tests/test_aws_scan.py:435`.
- PASS — `test_a_scan_replaces_its_environment_as_a_whole`: `tests/test_aws_scan.py:533`; both halves present.
- PASS — `test_a_scan_leaves_other_environments_alone`: `tests/test_aws_scan.py:579`; passes, but since the last revision the scan it runs replaces nothing (finding 5). The property was confirmed separately: a clean scan of a second environment, then a failed one, left every file of the first byte-identical.
- PASS — `test_a_second_scan_at_the_same_time_is_refused`: `tests/test_aws_scan.py:548`; the lock is at `tools/aws-scan.py:730-738`, taken before `_scan` touches the staging directory.
- PASS — `test_a_hand_written_topology_stops_the_scan_before_any_call`: `tests/test_aws_scan.py:593`; `stub.calls == []`, file byte-identical.
- PASS — `test_header_values_in_rule_conditions_are_removed`: `tests/test_aws_scan.py:370`.
- PASS — `test_resources_are_placed_under_their_vpc`: `tests/test_aws_scan.py:282`.
- PASS — `test_rules_nest_under_listeners_under_load_balancers`: `tests/test_aws_scan.py:334`.
- PASS — `test_a_resource_without_a_vpc_is_listed_outside_vpcs`: `tests/test_aws_scan.py:342`.
- PASS — `test_default_vpc_is_marked`: `tests/test_aws_scan.py:356`.
- PASS — `test_what_only_places_other_things_is_in_the_map_itself`: `tests/test_aws_scan.py:293`.
- PASS — `test_no_state_in_the_tree`: `tests/test_aws_scan.py:361`.
- PASS — `test_not_covered_lists_denied_failed_skipped_and_unmapped_types`: `tests/test_aws_scan.py:518`.
- PASS — `test_topology_yaml_has_every_environment_present`: `tests/test_aws_scan.py:586`.
- PASS — `test_yaml_writer_quotes_what_would_change_meaning`: `tests/test_aws_scan.py:242`; two-space nesting at `:252`. Probed beyond the test with thirty more strings (numbers in other notations, reserved words in other cases, leading symbols, a trailing space, a doubled space, a line break): each came out quoted or is a valid plain scalar.
- PASS — `test_generated_file_starts_with_the_marker`: `tests/test_aws_scan.py:265`.
- PASS — `test_login_runs_the_scan_for_the_environment_it_opened`: `tests/test_aws_role.py:533`.
- PASS — `test_login_with_scan_0_does_not_scan`: `tests/test_aws_role.py:540`.
- PASS — `test_a_failed_scan_does_not_fail_login`: `tests/test_aws_role.py:545`.
- PASS — `test_check_reports_map_age_and_never_fails_on_it`: `tests/test_aws_role.py:498`.
- PASS — `test_skill_name_is_map`: `tests/test_map_skill.py:23`.
- PASS — `test_semantics_template_has_both_candidate_markers`: `tests/test_map_skill.py:28`.
- PASS — `test_template_carries_no_account_id_or_date`: `tests/test_map_skill.py:38`.

All 33 named tests appear in `unittest -v` output with `ok`.

### Live

- PASS — `make check TARGET=<target>`, with the session live: exit 0; `OK    assumes the role`, `OK    can describe infrastructure`, `OK    cannot read secrets`, `OK    cannot read task definitions`.
- PASS — `make scan TARGET=<target>`: exit 0, twice; `OK    27 calls: 27 ok, 0 denied, 0 failed`.
- PASS — manifest: 27 calls, none without a status; 27 with status ok; 27 JSON files under the region directory, plus `manifest.json` and `topology.json` beside it.
- PASS — two consecutive scans: the command lists are equal; `diff` of the two `topology.yaml` shows one line, `collected_at`.
- PASS — VPC count: `topology.yaml` 1, `aws ec2 describe-vpcs --query 'length(Vpcs)'` through the agent's profile 1. Subnets of that VPC: map 1, `describe-subnets --filters Name=vpc-id,...` 1, unfiltered 1.
- PASS — resources re-derived from the raw file their call wrote: the subnet (`ec2.describe-subnets.json`: same `VpcId`, CIDR, zone), the route table (`ec2.describe-route-tables.json`: same `VpcId`, `Main: true`, both routes with their `GatewayId`; the subnet's `routes_to_internet_gateway: true` follows from the main table's route through the gateway), both security groups (`ec2.describe-security-groups.json`: same `VpcId`, `GroupName`, one ingress line per `IpPermissions` entry), and the database subnet group (`rds.describe-db-subnet-groups.json`: same `VpcId`; its six members are the union of `subnets` and `subnets_not_collected`). All sit under the VPC the raw file names.
- PASS (vacuous) — `outside_vpcs` is `[]` in this account. The placement of an unplaceable resource is shown only by the unit test.
- PASS — the state `grep` on `topology.yaml` returns nothing (exit 1).
- CANNOT VERIFY — `make login` ends with the scan summary and renews `collected_at`; `SCAN=0` leaves it. Needs the operator's terminal, and nothing on disk records it: the manifest found at the start of this run was newer than the session file, so an earlier scan had already replaced whatever `login` wrote. Checkable by the operator: note `collected_at`, run `make login TARGET=<target>`, compare; then `make login TARGET=<target> SCAN=0`, compare again. The three unit tests pass and `Makefile:15` turns `SCAN=0` into `--no-scan`.
- PASS — `make check` age line: `OK    map scanned just now` thirteen seconds after the second scan; `OK    map scanned 9m ago` nine minutes and twenty-five seconds after it (`collected_at` against `date -u`).
- PASS — without a session, on the real target, after its window had ended: `make check` printed `FAIL  no live session: run make login TARGET=<target>`; `make scan TARGET=<target>` printed the same line and the tool exited 1 (`make: *** [scan] Error 1`); `ls -lR source/<target>/map` before and after: `diff` empty; checksums of all 31 files identical; `make check` afterwards still reported the age of the last clean scan.
- CANNOT VERIFY — a hand-added line outside the block survives a second `/map`. Running `/map` is the work under test, and no before/after copy of a second run exists on disk. Checkable by the operator: add a line outside the markers, copy the file, run `/map <target>`, `diff` the text outside the markers. What the disk shows: `semantics.md` exists; outside the markers it differs from `templates/map/semantics.md` in the title line only; its modification time predates this run's scans, so the scans did not touch it.
- PASS — the one candidate present is labelled ASSUMPTION, cites two raw file, resource id and field references and has a `Confirmed by` line. Both references re-derive from the raw file as it is after this run's scans: the name at the cited group's `GroupName`, the contradiction at the same group's `IpPermissions`.

### Rules

- PASS — no AWS call outside describe, list, get: the table (`tools/aws-scan.py:137-186`) is the only source of commands (`:651`); the `aws-role.py` diff adds no AWS call, only `subprocess.call` of the scan tool (`tools/aws-role.py:1216-1225`).
- PASS — no volatile state in `topology.yaml` (grep above; `build_region` copies no state field and drops scaling-group members and gone resources); `meta.collected_at` is in the live file.
- PASS — manifest counts (above); the tagging limit is stated in the generated file (`tools/aws-scan.py:70-71`, present live as `not_covered.note`); closure through `outside_vpcs` and `unmapped_types`, both present live. See finding 4 for a zero that the region node itself does not qualify.
- PASS — five labels: `tests/test_map_skill.py:43` and a read of both files; the template uses all five, the skill no other.
- PASS — `.claude/skills/map/SKILL.md:28-30`: "No other profile, no AWS MCP server, no credentials in the environment, even when one of them is at hand."

### Invariants

- PASS — searched every file in scope, the three earlier verifications included, by value for the connected target's name, account ID, VPC, subnet, gateway, route table and security group ids, the security group names, its region in the new files, and this run's date: none. By pattern: no 12-digit number other than `123456789012` and the repeated-digit fixtures already in `tests/test_aws_role.py`; no ARN with another account; no resource id of real length; no domain other than `example.com` and vendor hosts; dates `2026-05-14` and one invented `2026-04-14` (`tests/test_aws_role.py:500`). Notes under Identifiers below.
- PASS — `git status --short` lists nothing under `source/` (`source` is a symlink out of the tree and is ignored).
- PASS — the `/onboard` grep returns nothing (exit 1).
- NOT APPLICABLE — `hooks/pre-commit` is not in the tree (`ls hooks`: no such directory), recorded as the checklist prescribes.
- PASS — `tools/aws-scan.py:44-55`: `argparse`, `collections`, `concurrent.futures`, `datetime`, `fcntl`, `importlib.util`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`. `ast.parse(..., feature_version=(3, 9))` accepts both tools and the three test files. Not run on a 3.9 interpreter: none is installed here.

### Docs

- PASS — `CLAUDE.md:27` (`make scan` under "Without asking"), `:18-20` (read `semantics.md` first), `:69`, `:71`, `:72` (Layout).
- PASS — `docs/install.md:38` among the daily commands; `:99`, `:101`, `:102` carry the same three rows as `CLAUDE.md`.
- PASS — `make help`: `make scan        [TARGET=] [ENV=]  Scan the account's VPCs ...` and `make login       TARGET= [ENV=] [DURATION=1h] [SCAN=0] ...`.
- PASS — `docs/install.md:51-52`: "`make login` ends with a scan of the environment it opened; `SCAN=0` skips it."
- PASS — `README.md` is not in `git status --short`.

## Expected result, line by line

- `make scan` output: header, calls line, VPC line, NOTE line and `written` line match in form; exit 0.
- `topology.yaml`: marker first, `target`, `environments.default.meta` with `collected_at`, `sources`, `not_covered`; `regions.<region>.vpcs.<id>` with `cidrs`, `default` and all four sections, two of them `{}`; `outside_vpcs: []`. Differences from the sketch, as before: `name` is absent when the VPC has no Name tag, and `not_covered` carries only the keys that have content.
- `make login` block: CANNOT VERIFY live; unit tests pass.
- `make check` age line: matches. The never-scanned line is the expected text plus the arguments; shown by the unit test only.
- `make login SCAN=0`: unit test and the Makefile flag; live CANNOT VERIFY.
- Without a session: "the `make check` message, exit 1, nothing changed" holds on the real target (Live, above).
- Hand-written `topology.yaml`: unit test, and the real `main()` against a temporary directory: exit 1, 0 CLI invocations, the directory unchanged, a `FAIL` line naming the file. Not staged on the real target: it would mean replacing a file under `source/` by hand.
- `/map` leaves the template sections and a candidates block: confirmed from the file on disk. Second-run invariance and the chat close-out: CANNOT VERIFY.
- `make test` passes; the `/onboard` grep is empty.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL.

1. **Two Live outcomes still rest on unit tests and on prompt text.** `login` scanning and `SCAN=0`; `/map` leaving the operator's text alone on a second run. Each is CANNOT VERIFY above with what would settle it. The second is the behaviour the spec's last Risk names as checked "by the live run and the critic, not by `make test`" (`specs/map/spec.md:251-252`), and D12 (`:122-126`) promises byte-identity; a critic that may not run the skill cannot supply it. Failure if it does not hold: an operator's confirmed entries in `semantics.md`, the file `CLAUDE.md:18` tells every later session to read first, are rewritten by a rerun, and nothing reports it.

2. **A scan in which the VPC call answers and most others are refused still replaces the map, exit 0.** FACT: `not_replacing` looks at failed calls and at `ec2.describe-vpcs` only (`tools/aws-scan.py:692-700`). Reproduced through the real `main()` with the test stub, after a clean scan: the VPC call ok, every other call returning the refused-renewal text: `NOTE  27 calls: 1 ok, 21 denied, 0 failed, 5 skipped`, `OK    2 VPCs in 1 region; 0 resources outside any VPC`, `OK    ...topology.yaml written`, exit 0; `topology.yaml` 190 lines → 62, `raw/default/` down to 3 files. Failure: the role's policy is narrowed by the account's admin, or the hourly renewal is refused after the first answers of a scan have arrived, while the window is open; a rescan the agent may run without asking (`CLAUDE.md:27`) swaps a complete snapshot for the VPC list, and `make check` reports a fresh map. The denials are named in the summary and in `not_covered.denied`, so nothing is hidden; what is lost is the previous evidence. This is D7 as written ("Denied is an answer", `specs/map/spec.md:88-89`), a consequence of the design and not a deviation, and much narrower than what `verification-3.md` reported. The operator decides whether it is acceptable.

3. **The live run still covers only part of the tree.** OBSERVED: the dependent calls (listeners, rules, container services, Kubernetes clusters) ran zero invocations; `compute` and `routing` are empty; of `data_stores` one subnet group exists. So the spec's first Risk (real response shapes, pagination to the end) is open for those branches, for every `expand` function, and for the header scrub, which has never met a real rule. Not a defect in the code. Checkable by scanning an account that has those resources and repeating the re-derivation there.

4. **A region that refuses everything is rendered like an empty one.** FACT: a region's node is built from the calls that answered (`tools/aws-scan.py:791-792`), so with none it is `vpcs: {}` and `outside_vpcs: []`; the VPC line of the summary is `OK` whenever the map is replaced (`:628-629`). Reproduced with two regions, the second refusing every call: `OK    2 VPCs in 2 regions`, exit 0, and under the second region `vpcs: {}`; the refusal is listed only in `meta.not_covered.denied`, as `ec2.describe-vpcs in <region>`. Failure: an organisation policy that denies a region the operator listed at onboarding; a reader of that region's node sees a zero that describes the instrument (`rules/evidence.md`, "A blind instrument"), and has to go to `meta` to learn it. Disclosed, but not where the zero is.

5. **One named test no longer exercises what its name says.** FACT: `tests/test_aws_scan.py:579-584` checks that scanning `prod` leaves `raw/sandbox/` alone by running the `prod` scan with `ec2.describe-vpcs` denied; since the revision that answered `verification-3.md` finding 1, such a scan replaces nothing and renders nothing, so the test would pass even if a replacing scan damaged another environment. The property holds (checked separately, see the checklist line); the test stopped guarding it.

6. **The checklist keeps growing after sign-off.** See `verification-3.md` finding 6 above: four marked additions now.

7. **Cosmetic.** `tools/aws-scan.py:23-25`: the paragraph about `describe-vpcs` sits inside the status legend, so the `skipped` line reads as part of it. `.claude/skills/map/SKILL.md:44` and `docs/install.md:66-67` carry lines well past the wrap of their neighbours. No behaviour depends on either.

## Lenses

- **Blast radius** — findings 2 and 4. Otherwise contained: writes only under `source/<target>/map/`; a scan killed midway leaves the previous snapshot and a `raw/.<env>.tmp` that the next scan removes; a scan with failed calls, or without a VPC answer, leaves everything and is kept in `raw/.<env>.failed/` until the next scan; a concurrent scan is refused before any call; a failed or refused scan does not change `login`'s result (unit tests). `tools/aws-role.py:90-91` now refuses `default` as an environment name in every command, `disconnect` included: an account connected under that name before this change could not be disconnected through `make`; ASSUMPTION that none exists, confirmed or killed by listing the entries of `aws.json` on machines that used the earlier version. An environment disconnected later stays in `topology.yaml` until its `raw/<env>/` is removed by hand, as Rollback implies.
- **Reproducibility** — `AWS_CONFIG_FILE` stays on purpose (`tools/aws-scan.py:234`); other CLI settings of the caller's environment (endpoint, CA bundle, retry mode) still reach the CLI. `/map` is prompt text and is not covered by `make test`. No manual step outside the code for the scan.
- **Safety** — nothing writes to the estate; no access is widened; `iam/` is untouched; the table is checked against the role's Allow and Deny lists and ran live with 0 denied for the 22 calls that ran. Files under `raw/` and `topology.yaml` are created mode 0600, outside the tree; `semantics.md` and the directories take the default mode. The header scrub covers header conditions only; query-string values in a rule condition are kept and rendered (`tools/aws-scan.py:292-296`), which the spec's Risks name as "one known case, not the class". During this run the checker made, besides `make check` and `make scan`, only `describe-vpcs`, `describe-subnets` and `describe-availability-zones` calls through the agent's profile.
- **Identifiers** — no FAIL. Notes for the operator's judgement under `rules/aws-safety.md`, "Nothing target-specific in the tree": the four verification files this change adds to a public tree say, without naming anything, which kinds of resource the connected account does and does not hold; and the test fixtures use private address ranges and a second invented date outside the placeholder table (`tests/test_aws_scan.py:32-39`, `tests/test_aws_role.py:500`), as the spec's own Expected result does. None matches a pattern or a real value searched for.
