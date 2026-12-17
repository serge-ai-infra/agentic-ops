**Verdict:** SURVIVES WITH CORRECTIONS

Worst load-bearing finding: two overlapping scans of one environment both exit 0 and leave `raw/<env>/` with a manifest that lists files which are not on disk (finding 1).

Corrections: no checklist item fails, but the swap is not safe against a concurrent scan, three resource types are marked covered and never rendered, the spec narrates a finding from a real estate, and the live run exercised only the network part of the tree, so the spec's first Risk is still open for compute, routing and data stores.

Change mode, fresh context, artifacts only. Scope: `git diff` plus untracked files, without `specs/port-terraform-rule/`. Checked on a machine with one connected account, referred to as `<target>` (environment `default`, one region `<region>`), with a live session. No earlier `verification.md` existed.

## Checklist

### Tests

- PASS — `make test` passes: `Ran 109 tests ... OK`.
- PASS — `test_every_call_is_allowed_by_the_role`: `tests/test_aws_scan.py:163`, each action matched against the `discovery` Allow list and the `no-data` Deny list of `iam/readonly-role.yaml`; ran ok.
- PASS — `test_every_call_is_a_read`: `tests/test_aws_scan.py:179`; command and action both restricted to describe, list, get.
- PASS — `test_every_call_is_regional`: `tests/test_aws_scan.py:185`.
- PASS — `test_no_call_reads_target_health`: `tests/test_aws_scan.py:190`.
- PASS — `test_every_command_uses_the_agent_profile`: `tests/test_aws_scan.py:377`; one `--profile` per invocation, five credential variables absent from the child environment (see observation 8 for what is not stripped).
- PASS — `test_no_session_writes_nothing_and_exits_1`: `tests/test_aws_scan.py:438`. The test mocks `scan`; re-checked without the mock, see Live.
- PASS — `test_access_denied_is_recorded_and_exit_is_0`: `tests/test_aws_scan.py:411`.
- PASS — `test_other_failure_is_recorded_and_exit_is_1`: `tests/test_aws_scan.py:422`.
- PASS — `test_manifest_counts_match_the_raw_files`: `tests/test_aws_scan.py:399`.
- PASS — `test_a_scan_replaces_its_environment_as_a_whole`: `tests/test_aws_scan.py:444`; both halves present (stale file gone; a scan killed midway leaves `raw/default/` and `topology.yaml` as they were).
- PASS — `test_a_scan_leaves_other_environments_alone`: `tests/test_aws_scan.py:459`.
- PASS — `test_a_hand_written_topology_stops_the_scan_before_any_call`: `tests/test_aws_scan.py:473`; `stub.calls == []`.
- PASS — `test_header_values_in_rule_conditions_are_removed`: `tests/test_aws_scan.py:334`.
- PASS — `test_resources_are_placed_under_their_vpc`: `tests/test_aws_scan.py:278`; VPC id, subnets, subnet group, one case each.
- PASS — `test_rules_nest_under_listeners_under_load_balancers`: `tests/test_aws_scan.py:302`.
- PASS — `test_a_resource_without_a_vpc_is_listed_outside_vpcs`: `tests/test_aws_scan.py:310`.
- PASS — `test_default_vpc_is_marked`: `tests/test_aws_scan.py:321`.
- PASS — `test_no_state_in_the_tree`: `tests/test_aws_scan.py:325`; has a positive control on the raw files.
- PASS — `test_not_covered_lists_denied_failed_skipped_and_unmapped_types`: `tests/test_aws_scan.py:429`.
- PASS — `test_topology_yaml_has_every_environment_present`: `tests/test_aws_scan.py:466`.
- PASS — `test_yaml_writer_quotes_what_would_change_meaning`: `tests/test_aws_scan.py:238`; two-space nesting is in `test_nesting_is_by_two_spaces`, `:248`.
- PASS — `test_generated_file_starts_with_the_marker`: `tests/test_aws_scan.py:261`.
- PASS — `test_login_runs_the_scan_for_the_environment_it_opened`: `tests/test_aws_role.py`, class `LoginScans`.
- PASS — `test_login_with_scan_0_does_not_scan`: same class.
- PASS — `test_a_failed_scan_does_not_fail_login`: same class; exit code 1 and `OSError` both covered.
- PASS — `test_check_reports_map_age_and_never_fails_on_it`: `tests/test_aws_role.py:492`; fresh, old, never: exit 0 in all three.
- PASS — `test_skill_name_is_map`: `tests/test_map_skill.py:23`.
- PASS — `test_semantics_template_has_both_candidate_markers`: `tests/test_map_skill.py:28`.
- PASS — `test_template_carries_no_account_id_or_date`: `tests/test_map_skill.py:38`.

All 29 named tests were found by name in `unittest -v` output with `ok`.

### Live

- PASS — `make check TARGET=<target>`: exit 0; `OK assumes the role`, `OK can describe infrastructure`, `OK cannot read secrets`, `OK cannot read task definitions`.
- PASS — `make scan TARGET=<target>`: exit 0, twice; `OK    27 calls: 27 ok, 0 denied, 0 failed`.
- PASS — manifest: 27 calls, none without a status; 27 with status ok; 27 JSON files under the region directory; every `file` in the manifest exists.
- PASS — two consecutive scans: the command lists are equal; `diff` of the two `topology.yaml` shows one line, `collected_at`.
- PASS — VPC count: `topology.yaml` 1, `aws ec2 describe-vpcs --query 'length(Vpcs)'` through the agent's profile 1. Subnets of that VPC: map 1, `describe-subnets --filters Name=vpc-id,...` 1.
- PASS — three resources re-derived from their raw files: the subnet (`ec2.describe-subnets.json`: same `VpcId`, CIDR, zone), a security group (`ec2.describe-security-groups.json`: same `VpcId`, name, one ingress line from `IpPermissions[0]`), the route table (`ec2.describe-route-tables.json`: same `VpcId`, `Main: true`, two routes). All sit under the VPC the raw file names. Only network kinds exist in this account; see finding 4.
- PASS (vacuous) — `outside_vpcs` is `[]` in this account, so the property holds for zero items. The placement of an unplaceable resource is shown only by the unit test.
- PASS — the state `grep` on `topology.yaml` returns nothing (exit 1).
- CANNOT VERIFY — `make login` ends with the scan summary and renews `collected_at`; `SCAN=0` leaves it. Needs the operator's terminal. Checkable by the operator running both and comparing `collected_at` before and after. The unit tests for the three `login` behaviours pass.
- PASS — `make check` age line: before my scans the manifest was nine minutes old and the line read `OK    map scanned 9m ago`; after a scan, `OK    map scanned just now`.
- CANNOT VERIFY — without a session on a real target: the session on this machine was live, and I may not close it. Checkable once the window has expired: `make scan`, then `ls -lR` before and after. Supporting evidence, not the live item: the real `main()` with `SOURCE` pointed at a temporary directory holding a connected entry and no session file returned 1, made 0 AWS invocations, left the directory listing unchanged and printed `FAIL  no live session: run make login TARGET=northwind`.
- CANNOT VERIFY — a hand-added line outside the block survives a second `/map`. Running `/map` is the work under test and writes under `source/`; no before/after copy of a second run exists on disk. Checkable by the operator: add a line outside the markers, copy the file, run `/map <target>`, `diff` the text outside the markers. What the disk does show: `semantics.md` exists, and its text outside the markers equals `templates/map/semantics.md` except the title line; two `make scan` runs left it byte-identical (`cmp`).
- PASS — the one candidate present is labelled ASSUMPTION, cites two raw file and field references and has a `Confirmed by` line. Both references re-derive from the raw file: the name at `SecurityGroups[0].GroupName`, the contradiction at `SecurityGroups[0].IpPermissions[0]`. It fits the fourth class.

### Rules

- PASS — no AWS call outside describe, list, get: the table (`tools/aws-scan.py:132-181`) is the only source of commands; the `aws-role.py` diff adds no AWS call, only `subprocess.call` of the scan tool.
- PASS — no volatile state in `topology.yaml` (grep above; `build_region` copies no state field); `meta.collected_at` present in the live file.
- PASS — manifest counts, the tagging note (`tools/aws-scan.py:65-66`, present in the live file), `outside_vpcs` and `unmapped_types` all exist and work. Correction in finding 2: three types fall through all of them.
- PASS — five labels: `tests/test_map_skill.py:43` and a read of both files; the template uses all five, the skill no other.
- PASS — `.claude/skills/map/SKILL.md:28-30`: "No other profile, no AWS MCP server, no credentials in the environment".

### Invariants

- PASS — no account ID other than `123456789012`, no real ARN, hostname, domain, resource ID or target name in the change (pattern search over the diff and every untracked file in scope). Notes in findings 3 and 7.
- PASS — `git status --short` lists nothing under `source/`.
- PASS — the `/onboard` grep returns nothing; the untracked files in scope carry no `/onboard` either.
- NOT APPLICABLE — `hooks/pre-commit` is not in the tree, as the checklist prescribes to record.
- PASS — imports of `tools/aws-scan.py:40-50` are standard library only. The interpreter here is newer than 3.9; `ast.parse(..., feature_version=(3, 9))` accepts both tools and the three test files. Not run on a 3.9 interpreter.

### Docs

- PASS — `CLAUDE.md:27` (`make scan` under "Without asking"), `:18-20` (read `semantics.md` first), Layout rows for `/map`, `tools/aws-scan.py`, `templates/`.
- PASS — `docs/install.md:38` among the daily commands; Layout rows match `CLAUDE.md`.
- PASS — `make help` shows `scan` with `[TARGET=] [ENV=]` and `[SCAN=0]` on `login`.
- PASS — `docs/install.md:51-53`.
- PASS — `README.md` is not in `git status`.

## Expected result, line by line

- `make scan` output: the header line, the calls line, the VPC line, the NOTE line and the `written` line match in form; exit 0.
- `topology.yaml`: marker first, `target`, `environments.default.meta` with `collected_at`, `sources`, `not_covered`, then `regions.<region>.vpcs` and `outside_vpcs: []`. Two differences from the sketch: `not_covered` is a mapping, not a list; and a section with nothing in it is omitted, so the live VPC has `network` only, not the four keys the sketch shows (observation 6).
- `make login` block: CANNOT VERIFY live; unit tests pass.
- `make check` age line: matches. The never-scanned line is `NOTE  no map yet: run make scan TARGET=...`, the expected text plus the argument.
- Without a session: unit test and the supporting run above; live CANNOT VERIFY.
- Hand-written `topology.yaml`: unit test only (`stub.calls == []`, exit 1, message names the file). Not staged live: it would mean replacing a file under `source/` by hand.
- `/map` leaves the template sections and a candidates block: confirmed from the file on disk. Second-run invariance and the chat close-out: CANNOT VERIFY.
- `make test` passes; the `/onboard` grep is empty.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL.

1. **Two overlapping scans of one environment corrupt `raw/<env>/` and both report success.** FACT: `tools/aws-scan.py:682-683` gives every scan of an environment the same staging directory and deletes it on start; `:717` and `:730` recreate it on each write (`write_json`, `:638`); `:734-737` swap whatever is there. Reproduced with the test stub and two threads, the second started while the first was between its first and last level: both calls returned, and the manifest left in `raw/default/` listed 27 files of which 22 were missing, three runs out of three. Failure: the operator's `make login` scans at its end while an agent session, which may run `make scan` without asking (`CLAUDE.md:27`), scans the same environment. `topology.yaml` still renders, the exit codes are 0, and the evidence `/map` and a later critic are told to cite is gone. `specs/map/spec.md:83-84` says the swap means "two scans never mix"; that holds for consecutive scans only. No test covers it.

2. **Three resource types are marked covered and appear nowhere in the map.** FACT: `tools/aws-scan.py:162` (`ecs:cluster`), `:171` (`rds:subgrp`), `:174-175` (`elasticache:subnetgroup`) put the type in `covers`, so `unmapped_types` suppresses it; `build_region` uses subnet groups only as a lookup (`:495`, `:516`) and reads container clusters only through their services (`:435`). OBSERVED live: a covered call returned one item with a VPC id (manifest `items: 1`), and it is in neither the VPC, nor `outside_vpcs`, nor `unmapped_types`. Failure: a cluster with no services, or a subnet group with nothing in it, exists in the account and in `raw/`, and a reader of `topology.yaml` is told by omission that it does not. `specs/map/spec.md:97` is headed "Nothing is dropped silently"; its body covers only resources that cannot be placed, and D3 does not list these kinds, so this is a gap between the heading and the mechanism, not a broken checklist item.

3. **The spec narrates a finding from a real estate.** FACT: `specs/map/spec.md:120-121`, the parenthesis that begins "added after the first live run", describes what was found on a connected account. `rules/aws-safety.md` ("Nothing target-specific in the tree"): "Generalise the rule, discard the incident", and "the same holds for ... findings about a target's security posture". The line names nothing and matches none of the identifier patterns, so the Invariants item passes on its wording; the rule's own test, "whether a line could identify anyone", is the operator's call for a public repository. The generalised form of the same class is already in `.claude/skills/map/SKILL.md:62-63`.

4. **The live run exercised the network branch only.** OBSERVED: in the account used, of the 22 top-level calls only five network calls, one subnet-group call and the tagging call returned items; the five dependent calls ran with 0 invocations; there was no load balancer, instance, scaling group, container service, cluster, database or cache. So the first Risk in the spec (real response shapes, pagination to the end) is still open for `compute`, `routing`, `data_stores`, for every dependent call, and for the header scrub, which has never met a real rule. Not a defect in the code; a limit on what "checked live" means for this change. Checkable on an account that has those resources.

5. **A dependent call with no parents is recorded as answered.** FACT: `tools/aws-scan.py:691` starts every record as `ok`; with zero parent items it stays `ok` with `invocations: 0`, an empty file is written, and `:725` lists its command template under `sources`. OBSERVED live: five such entries in `meta.sources`, each a command with a `<each ...>` placeholder that was never run. Small: the manifest's `invocations` field tells the truth; `sources` in the map does not distinguish.

6. **An empty section is omitted, not shown empty.** FACT: `put` creates a section on first use (`tools/aws-scan.py:338`). A VPC with no compute has no `compute` key, where the Expected result shows all four. A reader cannot tell "nothing there" from "that call was denied" without going to `not_covered`.

7. **Test fixtures outside the placeholder table.** FACT: `tests/test_aws_scan.py:32-39` uses private ranges, not `192.0.2.0/24`, and `tests/test_aws_role.py:494` a second date, one month before the placeholder. Neither identifies anyone, and the spec's own Expected result uses a private range; noted because the checklist names the placeholder set.

8. **Environment inputs that still reach the CLI.** FACT: `tools/aws-scan.py:67-68` strips five variables; `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE` pass through (the first is asserted in `tests/test_aws_scan.py:230`), so what the agent's profile name resolves to is taken from the caller's environment. `:680` falls back to a fixed region when the entry has none, while `:775` prints an empty region list for the same entry. ASSUMPTION: neither occurs on a machine set up by `make onboard`; confirmed or killed by reading how `onboard` writes the entry and the profile.

9. **Classic and current load balancers share one key space.** FACT: `tools/aws-scan.py:472` and `:479` both write `routing.load_balancers[<name>]`; the two kinds have separate name spaces in a region, so two with one name would leave one entry. ASSUMPTION that this is rare; not seen live (no load balancers).

## Lenses

- **Blast radius** — finding 1. Otherwise contained: writes only under `source/<target>/map/`; a scan killed midway leaves the previous snapshot (unit test); a failed or refused scan does not change `login`'s result (unit tests). An environment that is disconnected later stays in `topology.yaml` until its `raw/<env>/` is removed by hand, as Rollback implies.
- **Reproducibility** — finding 8. No manual step outside the code for the scan; `/map` is prompt text and is not covered by `make test`, as the spec's last Risk says.
- **Safety** — nothing writes to the estate; no access is widened; the table is checked against the role's Allow and Deny lists; `raw/` and `topology.yaml` are written mode 0600 outside the tree. The header scrub covers header conditions only; query-string values in a rule condition are kept and rendered (`tools/aws-scan.py:288-290`), which the spec's Risks already name as "one known case, not the class".
- **Identifiers** — findings 3 and 7. No target name, account ID, ARN, hostname or resource ID in the change.
