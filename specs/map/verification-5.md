**Verdict:** SURVIVES WITH CORRECTIONS

Worst load-bearing finding: the map of a VPC is complete only for the kinds the call table lists; on a real account, functions with network interfaces in two VPCs and every network ACL are absent from the VPC they belong to, and nothing at the VPC says so (finding 1).

Corrections: no checklist item fails and the code findings of `verification-4.md` are answered, but "what lives in the VPC" must be read as "the listed kinds", two Live items still need the operator's terminal, and the release was committed and tagged on a revision no earlier verification had seen.

Change mode, fresh context, artifacts only. Fifth verification: `verification.md` to `verification-4.md` exist and the work was revised after each. Scope: `git diff e2ba12c..HEAD`, two commits, tree clean apart from the untracked `specs/port-terraform-rule/`. Checked on a machine with two connected accounts: `<target>` (environment `default`, two regions, session live for the whole run) and `<target-2>` (environment `default`, one region, session expired). `<target>` is not the account the earlier verifications used and holds far more: 5 VPCs, load balancers with listeners and rules, instances, scaling groups, a Kubernetes cluster, databases. The profile was verified with one trivial read before anything was re-derived through it (`make check TARGET=<target>`: `OK    assumes the role`, `OK    can describe infrastructure`, `OK    cannot read secrets`, `OK    cannot read task definitions`, exit 0).

## `verification-4.md`, finding by finding

1. **Two Live outcomes rest on unit tests and prompt text** — NOT ANSWERED, and not answerable by a revision. Both are CANNOT VERIFY again (Live, below; finding 2).
2. **A scan in which the VPC call answers and most others are refused still replaces the map** — NOT CHANGED; it is D7 as written. FACT, reproduced through the real `main()` with the test stub in a temporary directory: clean scan, then every call but `ec2.describe-vpcs` refused: `NOTE  27 calls: 1 ok, 21 denied, 0 failed, 5 skipped`, `OK    2 VPCs in 1 region`, `topology.yaml written`, exit 0; `topology.yaml` 190 lines → 62, `raw/default/` 29 files → 3. Finding 3.
3. **The live run covers only part of the tree** — LARGELY ANSWERED, by this run and not by a revision: see Live and finding 5 for what a real answer has now passed through and what it has not.
4. **A region that refuses everything is rendered like an empty one** — ANSWERED at the region level. FACT: `tools/aws-scan.py:562-564` adds `vpcs_listed: false` when the VPC call is not among the region's answers; `:636-638` adds `NOTE  VPCs were not listed in: ...` to the summary; `tests/test_aws_scan.py:503-516`; `.claude/skills/map/SKILL.md:49-50`; D9 in `specs/map/spec.md`. Reproduced with two regions, the second refusing every call: exit 0, the note line present, and under the second region `vpcs_listed: false`, `vpcs: {}`, `outside_vpcs: []`. The same blindness one level down is not covered: finding 3.
5. **One named test no longer exercised what its name says** — ANSWERED. FACT: `tests/test_aws_scan.py:594-602` now runs a clean scan of the second environment, asserts its manifest exists and the first environment's files are byte-identical, then repeats with a failing scan.
6. **The checklist keeps growing after sign-off** — NOT CHANGED: four marked additions (`specs/map/checklist.md:23`, `:25`, `:32`, `:42`) under `:3` "Fixed at sign-off". No new one since.
7. **Cosmetic** — PARTLY: the paragraph about `describe-vpcs` still sits inside the status legend (`tools/aws-scan.py:18-25`).

## Checklist

### Tests

- PASS — `make test` passes: `Ran 122 tests in 0.282s`, `OK`, exit 0.
- PASS — `test_every_call_is_allowed_by_the_role`: `tests/test_aws_scan.py:166`.
- PASS — `test_every_call_is_a_read`: `tests/test_aws_scan.py:182`.
- PASS — `test_every_call_is_regional`: `tests/test_aws_scan.py:188`.
- PASS — `test_no_call_reads_target_health`: `tests/test_aws_scan.py:193`.
- PASS — `test_every_command_uses_the_agent_profile`: `tests/test_aws_scan.py:413`; one `--profile` per invocation, none of the six `CREDENTIAL_ENV` names in the child environment.
- PASS — `test_no_session_writes_nothing_and_exits_1`: `tests/test_aws_scan.py:542`. The test mocks `scan`; the same was checked on a real target, below.
- PASS — `test_access_denied_is_recorded_and_exit_is_0`: `tests/test_aws_scan.py:447`.
- PASS — `test_other_failure_is_recorded_and_exit_is_1`: `tests/test_aws_scan.py:458`.
- PASS — `test_a_scan_with_failed_calls_replaces_nothing`: `tests/test_aws_scan.py:466`.
- PASS — `test_a_scan_that_cannot_list_vpcs_replaces_nothing`: `tests/test_aws_scan.py:481`.
- PASS — `test_manifest_counts_match_the_raw_files`: `tests/test_aws_scan.py:435`.
- PASS — `test_a_scan_replaces_its_environment_as_a_whole`: `tests/test_aws_scan.py:548`; both halves present.
- PASS — `test_a_scan_leaves_other_environments_alone`: `tests/test_aws_scan.py:594`; now with a scan that does replace.
- PASS — `test_a_second_scan_at_the_same_time_is_refused`: `tests/test_aws_scan.py:563`; lock at `tools/aws-scan.py:735-743`.
- PASS — `test_a_hand_written_topology_stops_the_scan_before_any_call`: `tests/test_aws_scan.py:611`. Reproduced through the real `main()` in a temporary directory: exit 1, 0 CLI invocations, the file alone in the directory, a `FAIL` line naming it. An existing empty `topology.yaml` is refused the same way.
- PASS — `test_header_values_in_rule_conditions_are_removed`: `tests/test_aws_scan.py:370`.
- PASS — `test_resources_are_placed_under_their_vpc`: `tests/test_aws_scan.py:282`.
- PASS — `test_rules_nest_under_listeners_under_load_balancers`: `tests/test_aws_scan.py:334`.
- PASS — `test_a_resource_without_a_vpc_is_listed_outside_vpcs`: `tests/test_aws_scan.py:342`.
- PASS — `test_default_vpc_is_marked`: `tests/test_aws_scan.py:356`.
- PASS — `test_what_only_places_other_things_is_in_the_map_itself`: `tests/test_aws_scan.py:293`.
- PASS — `test_no_state_in_the_tree`: `tests/test_aws_scan.py:361`; with its positive control.
- PASS — `test_not_covered_lists_denied_failed_skipped_and_unmapped_types`: `tests/test_aws_scan.py:533`.
- PASS — `test_topology_yaml_has_every_environment_present`: `tests/test_aws_scan.py:604`.
- PASS — `test_yaml_writer_quotes_what_would_change_meaning`: `tests/test_aws_scan.py:242`; nesting at `:252`. Checked beyond the test on real data: both targets' `topology.yaml`, parsed by an independent YAML parser (the system Ruby's), equal `raw/<env>/topology.json` exactly.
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

- PASS — `make check TARGET=<target>`: exit 0, four `OK` lines and the map line.
- PASS — `make scan TARGET=<target>`: exit 0, twice; `OK    54 calls: 54 ok, 0 denied, 0 failed`, `OK    5 VPCs in 2 regions; 0 resources outside any VPC`, `NOTE  47 resource types seen by tagging are not mapped`, `OK    source/<target>/map/topology.yaml written`.
- PASS — manifest: 54 calls, none without a status; 54 with status ok; 54 JSON files under the two region directories, each record's `file` exists.
- PASS — two consecutive scans: the command lists are equal (54); `diff` of the two `topology.yaml` shows one line, `collected_at`.
- PASS — VPC count per region: map 3 and 2; `aws ec2 describe-vpcs --query 'length(Vpcs)'` through the agent's profile 3 and 2. Subnets, for every VPC and not one: map 6, 6, 10, 10, 5; `describe-subnets --filters Name=vpc-id,...` the same five numbers.
- PASS — resources re-derived from the raw file their call wrote, in both regions: one instance per VPC that has any (same `VpcId`, same type); one load balancer per VPC that has any (same `VpcId`, same scheme, listener count equal, and per listener the number of non-default rules in `elbv2.describe-rules.json` equals the map's: 0/3, 0, 6/0); both databases (`DBSubnetGroup.VpcId` is the VPC they sit under); all 29 security groups, all 19 target groups and all 6 scaling groups sit under the VPC their raw record or subnets name. All 37 subnets: `route_table` and `routes_to_internet_gateway` recomputed independently from `ec2.describe-route-tables.json`, 0 mismatches. Closure: per call, raw item count equals the sum over VPCs in the map for subnets, route tables, security groups, gateways, endpoints, load balancers, target groups, scaling groups; instances 19 in raw = 11 placed + 8 carrying a scaling-group tag; raw counts equal a fresh live count for security groups, target groups, instances and route tables in both regions. The tagging call returned 685 items in one region with no pagination token left in the file.
- PASS (vacuous) — `outside_vpcs` is `[]` in both regions of `<target>` and in `<target-2>`. Placement of an unplaceable resource is shown only by the unit test.
- PASS — the state `grep` on `topology.yaml` returns nothing; neither does a wider pattern (available, active, desired) on the branch.
- CANNOT VERIFY — `make login` ends with the scan summary and renews `collected_at`; `SCAN=0` leaves it. Needs the operator's terminal. Nothing on disk settles it: on `<target>` the manifest found at the start was about five minutes younger than the session file, on `<target-2>` about three minutes older, so neither is the scan a `login` would have run in the same seconds. Checkable by the operator: note `collected_at`, run `make login TARGET=<target>`, compare; then `make login TARGET=<target> SCAN=0`, compare again. The three unit tests pass and `Makefile:15` turns `SCAN=0` into `--no-scan`.
- PASS — `make check` age line: `OK    map scanned just now` four seconds after the second scan; `OK    map scanned 3m ago` three minutes and one second after it.
- PASS — without a session, on `<target-2>`: `make scan` printed `FAIL  no live session: run make login TARGET=<target-2>`, `make: *** [scan] Error 1`; `ls -lR source/<target-2>/map` and the checksums of every file identical before and after two attempts.
- CANNOT VERIFY — a hand-added line outside the block survives a second `/map`; `diff` outside the markers empty. Running `/map` is the work under test and writes `semantics.md`, which this run may not touch; no before/after copy of a second run exists on disk. Checkable by the operator: add a line outside the markers, copy the file, run `/map <target-2>`, `diff` the text outside the markers. What the disk shows: on `<target-2>`, both markers once, all five template headings, and outside the markers one line differing from the template (the title). On `<target>`, `semantics.md` is a large curated file with no markers, the case `.claude/skills/map/SKILL.md:101-102` answers by not editing; its checksum is the same before and after this run's scans.
- PASS — on `<target-2>`, the one candidate present is labelled ASSUMPTION and no other label, has `Name:`, `Contradiction:` and `Confirmed by:` lines, cites two raw files that exist, and the resource id cited on each side is found in the file cited. `<target>` has no block to check.

### Rules

- PASS — no AWS call outside describe, list, get: `tools/aws-scan.py:137-186` is the only source of commands (`:659`); the `aws-role.py` diff adds `subprocess.call` of the scan tool and no AWS call.
- PASS — no volatile state in `topology.yaml` (grep above, `build_region` copies no state field); `meta.collected_at` present live.
- PASS — manifest counts (above); the tagging limit is in the generated file (`tools/aws-scan.py:70-71`, live as `not_covered.note`); closure through `outside_vpcs` and `unmapped_types`, both present live. Finding 1 is where this stops.
- PASS — five labels: `tests/test_map_skill.py:43` and a read of both files.
- PASS — `.claude/skills/map/SKILL.md:28-30`.

### Invariants

- PASS — every changed file searched by value for 547 strings taken from the connected targets' state files and maps (target names, account IDs, resource ids, names): no target name, account ID or resource id anywhere. By pattern over the 2847 added lines: the only 12-digit number is `123456789012`; dates `2026-05-14` and the invented `2026-04-14`; domains `example.com` only; resource ids are short invented ones (`vpc-1`, `subnet-pub`); regions `eu-west-1`, `eu-central-1`. Notes under Identifiers.
- PASS — `git status --short` lists nothing under `source/` (a symlink out of the tree, ignored by `.gitignore:2`).
- PASS — the `/onboard` grep returns nothing (exit 1).
- NOT APPLICABLE — `hooks/pre-commit` is not in the tree (`ls hooks`: no such directory).
- PASS — `tools/aws-scan.py:44-55`: standard library only. `ast.parse(..., feature_version=(3, 9))` accepts both tools and the three test files. Not run on a 3.9 interpreter: the one here is newer.

### Docs

- PASS — `CLAUDE.md:27`, `:18-20`, `:69`, `:71`, `:72`.
- PASS — `docs/install.md:38`; `:99`, `:101`, `:102` carry the same three rows.
- PASS — `make help`: `make scan        [TARGET=] [ENV=]  Scan the account's VPCs ...`, `make login       TARGET= [ENV=] [DURATION=1h] [SCAN=0] ...`.
- PASS — `docs/install.md:51-52`.
- PASS, with a reservation — the commit that implements the spec does not touch `README.md` (`git show --stat` of it: no `README.md`). The second commit in the scope, the release one, marks the v0.2 row as the item's parenthesis foresees, and also rewords it from "in the account" to "in an account's VPCs". Read across the whole range, the release plan is not literally unchanged; finding 4.

## Expected result, line by line

- `make scan` output: header, calls line, VPC line, NOTE line, `written` line match in form; exit 0.
- `topology.yaml`: marker first, `target`, `environments.default.meta` with `collected_at`, `sources`, `not_covered`; `regions.<region>.vpcs.<id>` with `cidrs`, `default` and all four sections; `outside_vpcs: []`. Differences from the sketch, as before: `name` is absent without a Name tag; `not_covered` carries only the keys that have content (live: `unmapped_types` and `note`).
- `make login` block and `SCAN=0`: CANNOT VERIFY live; unit tests pass.
- `make check` age line: matches. The never-scanned line: unit test only; no connected target here lacks a map.
- Without a session: holds on a real target.
- Hand-written `topology.yaml`: unit test and the real `main()` in a temporary directory. Not staged on a real target.
- `/map` leaves the template sections and a candidates block: confirmed from the file on `<target-2>`. Second-run invariance and the chat close-out: CANNOT VERIFY.
- `make test` passes; the `/onboard` grep is empty.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL.

1. **A VPC's node is complete only for the kinds in the table, and does not say so.** FACT: the table (`tools/aws-scan.py:137-186`) has no call for functions, network ACLs, network interfaces, file systems, search domains, transit or VPN attachments. The generated header says "Only what is attached to a VPC is mapped; see each environment's not_covered" (`:65-69`), and the only list of what is missing comes from the tagging API (`:70-71`, `:226-230`). OBSERVED on `<target>`, through the agent's profile, during this run: `describe-network-interfaces` returns three interfaces of type `lambda` in two VPCs, each of which also holds a database; `describe-network-acls` returns 5. In the map those two VPCs show `compute` with instances and scaling groups only, and no VPC has an ACL; functions appear once, as `lambda:function` with an account-wide count among 47 unmapped types, with nothing tying them to a VPC; network ACLs appear nowhere, because none carries a tag. The role denies listing functions (`iam/readonly-role.yaml:98`; live: explicit deny), so the table cannot reach them as it is, and Non-goals rule out widening the role. Failure: a later session asked "what can reach the database in this VPC" reads `compute`, lists instances and scaling groups, and misses the functions that sit in the same subnets; a `/map` candidate about a subnet "routed to an internet gateway" is judged from routes and security groups with the ACLs unseen. INTERPRETED: not a deviation from D3, which enumerates the kinds; it is the spec's Goal ("what lives in the VPC"), the Non-goals wording ("anything not attached to a VPC") and the header that promise more than D3 delivers. Not raised by the four earlier verifications: the account they ran on had nothing of the kind.

2. **Two Live outcomes still rest on unit tests and on prompt text.** As `verification-4.md` finding 1; CANNOT VERIFY above with what would settle each. D12's byte-identity outside the block is the behaviour the spec's last Risk assigns to "the live run and the critic", and a critic may not run the skill. New in this run: on the larger account `semantics.md` predates the markers, so there the skill's no-marker branch is the one that matters, and it too is prompt text only. Failure if either does not hold: an operator's curated entries, in the file `CLAUDE.md:18` tells every session to read first, are rewritten by a rerun and nothing reports it.

3. **Denied calls still empty the map below the region level.** FACT: `not_replacing` (`tools/aws-scan.py:697-705`) looks at failed calls and at the VPC call only; the reproduction under `verification-4.md` item 2 above still gives exit 0 and a map cut from 190 lines to 62. And the answer to its finding 4 stops at the region: with the VPC call answered and, say, the database calls refused, every VPC shows `data_stores: {}`, which D9 defines as "empty when nothing was found"; the refusal is in `meta.not_covered.denied` only. Failure: an organisation policy or a narrowed role denies one service while the window is open; a rescan the agent may run without asking replaces a full snapshot, exit 0, and a reader of one VPC sees no databases. Disclosed in the summary and in `meta`, so nothing is hidden; D7 as written. Neither connected account produced a denied call, so this is shown by the stub only.

4. **The release was committed and tagged on a revision no verification had seen.** FACT: `verification-4.md` cites `not_replacing` at `tools/aws-scan.py:692-700` and reproduces a refused region without `vpcs_listed`; the committed file has it at `:697-705` with `vpcs_listed` at `:562-564`, so the code changed after that verification. Both commits of the scope and the tag `v0.2.0` (on the second) precede this file. `CLAUDE.md` "Changing the harness" step 4 ties the commit to a critic pass with zero FAIL; the pass that existed was on an earlier tree. The same release commit rewords the README row beyond marking it. Failure scenario: a defect introduced by the last revision ships in a tagged release. It did not happen here: this run finds no FAIL in what changed.

5. **Some branches have still never met a real answer.** OBSERVED across both connected accounts: 0 container clusters and services, 0 caches, 0 classic load balancers, 0 peering connections, 0 rule conditions on a request header among 36 real rules (so the scrub of D11 has run on fixtures only), 0 items in `outside_vpcs`, 0 denied and 0 failed calls. Now exercised live and re-derived: listeners and rules per load balancer, a Kubernetes cluster, instances and the scaling-group exclusion, target groups, databases by subnet group, two regions in one scan. Not a defect in the code.

6. **The checklist keeps growing after sign-off.** Unchanged since `verification-4.md`: four marked additions, all tightening.

## Lenses

- **Blast radius** — findings 1 and 3. Otherwise contained: writes only under `source/<target>/map/`; during this run `semantics.md` of `<target>` kept its checksum across two scans, and a refused scan left `<target-2>` byte-identical. A scan killed midway leaves the previous snapshot; a scan with failed calls or no VPC answer replaces nothing; a concurrent scan is refused before any call; a failed scan does not change `login`'s result (unit tests). `tools/aws-role.py:90-91` refuses `default` as an environment name in every command, `disconnect` included; ASSUMPTION that no account was connected under that name before, confirmed or killed by listing `aws.json` on machines that used the earlier version.
- **Reproducibility** — the scan needs no manual step. `AWS_CONFIG_FILE` stays on purpose (`tools/aws-scan.py:235`); other CLI settings of the caller's environment (endpoint, CA bundle, retry mode) still reach the CLI. Two scans thirteen seconds apart gave identical text apart from `collected_at`. `/map` is prompt text and outside `make test`.
- **Safety** — nothing writes to the estate; `iam/` is not in the diff; the table ran live with 54 ok and 0 denied. Throttling, an expired token and a refused credential process are classed `failed`, not `denied` (`tools/aws-role.py:269-271`, tried with six error texts), so they cannot replace a map. Header values are removed; query-string values in a rule condition are kept (`tools/aws-scan.py:293-296`), named in the spec's Risks. Beyond `make check` and `make scan`, this run made only read-only calls through the agent's profile: `describe-vpcs`, `describe-subnets`, `describe-security-groups`, `describe-target-groups`, `describe-instances`, `describe-route-tables`, `describe-network-interfaces`, `describe-network-acls`, `describe-transit-gateway-vpc-attachments`, `describe-vpn-gateways`, and three list calls that the role refused (functions, file systems, search domains), taken as answers.
- **Identifiers** — no FAIL. Notes for the operator under `rules/aws-safety.md`, "Nothing target-specific in the tree": the five verification files, this one included, say by kind and count what the connected accounts hold; the test fixtures use common private address ranges and a second invented date outside the placeholder table (`tests/test_aws_scan.py:32-39`, `tests/test_aws_role.py:500`), as the spec's own Expected result does. None can identify an estate.
