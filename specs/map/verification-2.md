**Verdict:** SURVIVES WITH CORRECTIONS

Worst load-bearing finding: a scan in which calls fail replaces a complete snapshot with a partial or empty one, and `make check` then reports `OK    map scanned just now` (finding 1).

Corrections: no checklist item fails and the earlier verification's code findings are answered, but a failed scan overwrites the last good map by design, the live run still exercised only the network branch plus one subnet group, and three Live items need the operator's terminal.

Change mode, fresh context, artifacts only. Second verification: `verification.md` exists and the work was revised after it. Scope: `git diff` plus untracked files, without `specs/port-terraform-rule/`. Checked on a machine with one connected account, referred to as `<target>` (environment `default`, one region `<region>`), with a live session. The profile was verified with one trivial read (`make check`: `OK    assumes the role`, `OK    can describe infrastructure`) before anything was re-derived through it.

## The earlier verification, finding by finding

Each was checked in the code and, where possible, by running it; nobody's word was taken.

1. **Overlapping scans corrupt `raw/<env>/`** — ANSWERED. FACT: `tools/aws-scan.py:700-709` takes an exclusive non-blocking `flock` on the map directory before `_scan` touches the staging directory, and raises `Refused` when it is held. Reproduced with two processes against a temporary directory and the test stub, the second started while the first was mid-scan, three runs out of three: `second refused: another scan of northwind is running: wait for it, then run make scan again. | calls 0`; the first finished and every file its manifest lists was on disk. Unit test: `tests/test_aws_scan.py:494`. The lock is per target, not per environment, which is what `specs/map/spec.md:84-85` now says.
2. **Three covered types appear nowhere** — ANSWERED. FACT: database subnet groups are placed at `tools/aws-scan.py:504-508`, cache subnet groups at `:530-534`, and every container cluster is listed under `outside_vpcs` at `:439-441`. OBSERVED live: the covered call that returned one item in the earlier run now has that item under its VPC in `data_stores`, with the same members as the raw file. Unit test: `tests/test_aws_scan.py:292`.
3. **The spec narrates a finding from a real estate** — ANSWERED for `spec.md`: the parenthesis is gone (`grep -n 'first live run' specs/map/spec.md` returns nothing; D13 at `specs/map/spec.md:118-126` states the class only). The same question now applies to `specs/map/verification.md` itself, which is part of this change; see Identifiers below.
4. **The live run exercised the network branch only** — NOT ANSWERED, and not answerable by a revision: it is a property of the account. OBSERVED in this run: of 22 top-level calls, five network calls, one subnet-group call and the tagging call returned items; all five dependent calls had `invocations: 0`. Still open; see finding 2.
5. **A dependent call with no parents is listed as a source** — ANSWERED. FACT: `tools/aws-scan.py:760` lists a command only when `invocations` is non-zero. OBSERVED live: `meta.sources` has 22 entries, none with a `<each ...>` placeholder. Unit test: `tests/test_aws_scan.py:313`.
6. **An empty section is omitted** — ANSWERED. FACT: `tools/aws-scan.py:322`. OBSERVED live: the VPC shows `compute: {}` and `routing: {}`.
7. **Test fixtures outside the placeholder table** — NOT CHANGED. `tests/test_aws_scan.py:32-39` still uses private ranges and `tests/test_aws_role.py:494` a second invented date. Neither identifies anyone and the spec's Expected result uses a private range itself; remains a note, not a FAIL.
8. **Environment inputs that reach the CLI** — ANSWERED IN PART. FACT: `AWS_SHARED_CREDENTIALS_FILE` is now stripped (`tools/aws-scan.py:68-69`, asserted at `tests/test_aws_scan.py:229-233`); `AWS_CONFIG_FILE` stays on purpose with the reason at `:230`; the fixed-region fallback is gone, an entry with no region is refused (`:696-699`, `tests/test_aws_scan.py:518`). The earlier ASSUMPTION is confirmed: the connected entry on disk carries both `region` and `regions`. Residue: for an entry with `region` only, the scan runs there (`:696`) while the header line prints an empty region list (`:810`).
9. **Classic and current load balancers share a key** — ANSWERED. FACT: `tools/aws-scan.py:486` writes `classic_load_balancers`. Unit test: `tests/test_aws_scan.py:300`.

## Checklist

### Tests

- PASS — `make test` passes: `Ran 114 tests in 0.229s`, `OK`.
- PASS — `test_every_call_is_allowed_by_the_role`: `tests/test_aws_scan.py:165`; ok.
- PASS — `test_every_call_is_a_read`: `tests/test_aws_scan.py:181`; ok.
- PASS — `test_every_call_is_regional`: `tests/test_aws_scan.py:187`; ok.
- PASS — `test_no_call_reads_target_health`: `tests/test_aws_scan.py:192`; ok.
- PASS — `test_every_command_uses_the_agent_profile`: `tests/test_aws_scan.py:412`; one `--profile` per invocation, none of the six `CREDENTIAL_ENV` names in the child environment.
- PASS — `test_no_session_writes_nothing_and_exits_1`: `tests/test_aws_scan.py:473`. The test mocks `scan`; re-checked without the mock, see Live.
- PASS — `test_access_denied_is_recorded_and_exit_is_0`: `tests/test_aws_scan.py:446`.
- PASS — `test_other_failure_is_recorded_and_exit_is_1`: `tests/test_aws_scan.py:457`.
- PASS — `test_manifest_counts_match_the_raw_files`: `tests/test_aws_scan.py:434`.
- PASS — `test_a_scan_replaces_its_environment_as_a_whole`: `tests/test_aws_scan.py:479`; both halves present. "Dies midway" means the process dies; a scan whose calls fail is another case, finding 1.
- PASS — `test_a_scan_leaves_other_environments_alone`: `tests/test_aws_scan.py:525`.
- PASS — `test_a_second_scan_at_the_same_time_is_refused`: `tests/test_aws_scan.py:494`; also reproduced across two processes, above.
- PASS — `test_a_hand_written_topology_stops_the_scan_before_any_call`: `tests/test_aws_scan.py:539`; `stub.calls == []`, file byte-identical.
- PASS — `test_header_values_in_rule_conditions_are_removed`: `tests/test_aws_scan.py:369`.
- PASS — `test_resources_are_placed_under_their_vpc`: `tests/test_aws_scan.py:281`; VPC id, subnets, subnet group.
- PASS — `test_rules_nest_under_listeners_under_load_balancers`: `tests/test_aws_scan.py:333`.
- PASS — `test_a_resource_without_a_vpc_is_listed_outside_vpcs`: `tests/test_aws_scan.py:341`.
- PASS — `test_default_vpc_is_marked`: `tests/test_aws_scan.py:355`.
- PASS — `test_what_only_places_other_things_is_in_the_map_itself`: `tests/test_aws_scan.py:292`.
- PASS — `test_no_state_in_the_tree`: `tests/test_aws_scan.py:360`; positive control on the raw files.
- PASS — `test_not_covered_lists_denied_failed_skipped_and_unmapped_types`: `tests/test_aws_scan.py:464`.
- PASS — `test_topology_yaml_has_every_environment_present`: `tests/test_aws_scan.py:532`.
- PASS — `test_yaml_writer_quotes_what_would_change_meaning`: `tests/test_aws_scan.py:241`; two-space nesting at `:251`.
- PASS — `test_generated_file_starts_with_the_marker`: `tests/test_aws_scan.py:264`.
- PASS — `test_login_runs_the_scan_for_the_environment_it_opened`: `tests/test_aws_role.py:527`.
- PASS — `test_login_with_scan_0_does_not_scan`: `tests/test_aws_role.py:534`.
- PASS — `test_a_failed_scan_does_not_fail_login`: `tests/test_aws_role.py:539`; exit code 1 and `OSError`.
- PASS — `test_check_reports_map_age_and_never_fails_on_it`: `tests/test_aws_role.py:492`; fresh, old, never: exit 0 in all three.
- PASS — `test_skill_name_is_map`: `tests/test_map_skill.py:23`.
- PASS — `test_semantics_template_has_both_candidate_markers`: `tests/test_map_skill.py:28`.
- PASS — `test_template_carries_no_account_id_or_date`: `tests/test_map_skill.py:38`.

All 31 named tests appear exactly once in `unittest -v` output with `ok`.

### Live

- PASS — `make check TARGET=<target>`: exit 0; `OK    assumes the role`, `OK    can describe infrastructure`, `OK    cannot read secrets`, `OK    cannot read task definitions`.
- PASS — `make scan TARGET=<target>`: exit 0, twice; `OK    27 calls: 27 ok, 0 denied, 0 failed`.
- PASS — manifest: 27 calls, none without a status; 27 with status ok; 27 JSON files under the region directory; every `file` in the manifest exists, and the number of parts in each equals its `invocations`.
- PASS — two consecutive scans: the command lists are equal; `diff` of the two `topology.yaml` shows one line, `collected_at`.
- PASS — VPC count: `topology.yaml` 1, `aws ec2 describe-vpcs --query 'length(Vpcs)'` through the agent's profile 1. Subnets of that VPC: map 1, `describe-subnets --filters Name=vpc-id,...` 1.
- PASS — three resources re-derived from their raw files: the subnet (`ec2.describe-subnets.json`: same `VpcId`, CIDR, zone), both security groups (`ec2.describe-security-groups.json`: same `VpcId`, name, one ingress line per `IpPermissions` entry), the route table (`ec2.describe-route-tables.json`: same `VpcId`, main, both routes). A fourth, outside the network branch: the database subnet group (`rds.describe-db-subnet-groups.json`: same `VpcId`, same member list). All sit under the VPC the raw file names.
- PASS (vacuous) — `outside_vpcs` is `[]` in this account. The placement of an unplaceable resource is shown only by the unit test.
- PASS — the state `grep` on `topology.yaml` returns nothing (exit 1).
- CANNOT VERIFY — `make login` ends with the scan summary and renews `collected_at`; `SCAN=0` leaves it. Needs the operator's terminal, and nothing on disk records it: the manifest present before this run was newer than the session file, so a later scan had already replaced whatever `login` wrote. Checkable by the operator: note `collected_at`, run `make login TARGET=<target>`, compare; then `make login TARGET=<target> SCAN=0`, compare again. The three unit tests pass.
- PASS — `make check` age line: `OK    map scanned 2m ago` before this run's scans, `OK    map scanned just now` four seconds after the second one (`collected_at` against the clock).
- CANNOT VERIFY — without a session on a real target: the session was live and may not be closed by the checker. Checkable once the window has expired: `ls -lR source/<target>/map`, `make scan`, `ls -lR` again. Supporting evidence, not the live item: the real `main()` with `SOURCE` pointed at a temporary directory holding a connected entry and no session file returned 1, made 0 CLI invocations, left the directory listing unchanged and printed `FAIL  no live session: run make login TARGET=northwind`.
- CANNOT VERIFY — a hand-added line outside the block survives a second `/map`. Running `/map` is the work under test, and no before/after copy of a second run exists on disk. Checkable by the operator: add a line outside the markers, copy the file, run `/map <target>`, `diff` the text outside the markers. What the disk shows: `semantics.md` exists; outside the markers it differs from `templates/map/semantics.md` in the title line only; two `make scan` runs left it byte-identical (`cmp`) and it is older than `topology.yaml` and `raw/`, which only the scans rewrote.
- PASS — the one candidate present is labelled ASSUMPTION, cites two raw file and field references and has a `Confirmed by` line. Both references re-derive from the raw file as it is after this run's scans. See observation 5 on citing by array index.

### Rules

- PASS — no AWS call outside describe, list, get: the table (`tools/aws-scan.py:133-182`) is the only source of commands (`:641`); the `aws-role.py` diff adds no AWS call, only `subprocess.call` of the scan tool (`tools/aws-role.py:1218`).
- PASS — no volatile state in `topology.yaml` (grep above; `build_region` copies no state field and drops scaling-group members and gone resources); `meta.collected_at` is in the live file.
- PASS — manifest counts (above); the tagging limit is stated in the generated file (`tools/aws-scan.py:66-67`, present live as `not_covered.note`); closure through `outside_vpcs` and `unmapped_types`, both present live.
- PASS — five labels: `tests/test_map_skill.py:43` and a read of both files; the template uses all five, the skill no other.
- PASS — `.claude/skills/map/SKILL.md:28-30`: "No other profile, no AWS MCP server, no credentials in the environment, even when one of them is at hand."

### Invariants

- PASS — the change contains no account ID other than `123456789012`, no resource ID, hostname, domain other than `example.com`, and no connected target's name or account ID (searched for by value in every file in scope). ARNs are built from the placeholder account. Notes: the fixtures of earlier finding 7, and Identifiers below.
- PASS — `git status --short` lists nothing under `source/`.
- PASS — the `/onboard` grep returns nothing (exit 1); the untracked files in scope carry none outside `specs/map/` and the guarding test.
- NOT APPLICABLE — `hooks/pre-commit` is not in the tree (`ls hooks`: no such directory), recorded as the checklist prescribes.
- PASS — `tools/aws-scan.py:40-51`: `argparse`, `collections`, `concurrent.futures`, `datetime`, `fcntl`, `importlib.util`, `json`, `os`, `re`, `shutil`, `subprocess`, `sys`. `ast.parse(..., feature_version=(3, 9))` accepts both tools and the three test files. Not run on a 3.9 interpreter: none is installed here.

### Docs

- PASS — `CLAUDE.md:27` (`make scan` under "Without asking"), `:18-20` (read `semantics.md` first), `:69`, `:71`, `:72` (Layout).
- PASS — `docs/install.md:38` among the daily commands; `:97`, `:99`, `:100` carry the same three rows as `CLAUDE.md`.
- PASS — `make help`: `make scan        [TARGET=] [ENV=]  Scan the account's VPCs ...` and `make login       TARGET= [ENV=] [DURATION=1h] [SCAN=0] ...`.
- PASS — `docs/install.md:51-53`: "`make login` ends with a scan of the environment it opened; `SCAN=0` skips it."
- PASS — `README.md` is not in `git status --short`.

## Expected result, line by line

- `make scan` output: header, calls line, VPC line, NOTE line and `written` line match in form; `echo $?` is 0.
- `topology.yaml`: marker first, `target`, `environments.default.meta` with `collected_at`, `sources`, `not_covered`; `regions.<region>.vpcs.<id>` with `cidrs`, `default`, and all four sections, two of them `{}`; `outside_vpcs: []`. Differences from the sketch: `name` is absent when the VPC has no Name tag, and `not_covered` carries only the keys that have content (`unmapped_types`, `note` in the live file), so an absent `failed` key is how "nothing failed" reads.
- `make login` block: CANNOT VERIFY live; unit tests pass.
- `make check` age line: matches. The never-scanned line is the expected text plus the arguments, `NOTE  no map yet: run make scan TARGET=...`; shown by the unit test only, no connected target here is unscanned.
- `make login SCAN=0`: unit test and the Makefile flag (`Makefile:15`); live CANNOT VERIFY.
- Without a session: unit test and the supporting run; live CANNOT VERIFY.
- Hand-written `topology.yaml`: unit test only (message names the file, exit 1, no call). Not staged live: it would mean replacing a file under `source/` by hand.
- `/map` leaves the template sections and a candidates block: confirmed from the file on disk. Second-run invariance and the chat close-out: CANNOT VERIFY.
- `make test` passes; the `/onboard` grep is empty.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL.

1. **A scan whose calls fail replaces the last good snapshot, and `make check` calls the result OK.** FACT: `tools/aws-scan.py:765-773` swaps `raw/<env>/` and rewrites `topology.yaml` whatever the statuses are; `tools/aws-role.py:209-215` (`map_line`) looks only at `collected_at`. Reproduced with the test stub: a full scan (188 lines of `topology.yaml`), then a scan in which every call returns an error: `Counter({'failed': 22, 'skipped': 5})`, `topology.yaml` 44 lines with `vpcs: {}`, the earlier raw files gone, and `map_line` on that manifest prints `OK    map scanned just now`. Failure: the network drops, or the session window ends between the check at `tools/aws-scan.py:811` and the calls, during the scan `make login` now runs every day; the evidence of the previous scan is deleted, and the next session, told by `CLAUDE.md:18-20` to rescan when `make check` shows an old map, sees a fresh OK. The scan itself exits 1 and the file lists the failures under `not_covered.failed`, so the map does not lie; the loss of the good snapshot and the unqualified OK are the cost. This is what D7 prescribes (`specs/map/spec.md:87-89`, "the map is built from what was collected"), so it is a consequence of the design, not a deviation from it; the checklist's "a scan that dies midway leaves the previous `raw/<env>/` and `topology.yaml` intact" covers a dead process only.

2. **The live run still covers only part of the tree.** OBSERVED: no load balancer, listener, rule, target group, instance, scaling group, container cluster or service, Kubernetes cluster, database, cache or peering exists in the account used; every dependent call ran zero invocations. So the spec's first Risk (`specs/map/spec.md:222-224`: real response shapes, pagination to the end) is open for `compute`, `routing`, most of `data_stores`, every `expand` function and the header scrub, which has never met a real rule. Not a defect in the code. Checkable by scanning an account that has those resources and repeating the three-resource re-derivation there.

3. **Two Live outcomes the checklist asks for rest on unit tests alone.** `login` scanning and `SCAN=0`, and `/map` leaving the operator's text alone. Both are CANNOT VERIFY above with what would settle them; the second is the one the spec's last Risk names as not covered by `make test`.

4. **`default` is both a directory name and a possible environment name.** FACT: `tools/aws-role.py:66` and `:439-440` map an entry without an environment to `raw/default/`. ASSUMPTION: a target connected once without `ENV` and once with `ENV=default` would share one directory and one branch of `topology.yaml`; confirmed or killed by whether `make onboard` accepts `default` as an environment name, which was not traced here.

5. **A candidate cites its evidence by array index.** OBSERVED: the live candidate points at `SecurityGroups[0]` of a raw file that every scan rewrites. The index held across this run's two scans. ASSUMPTION: the API does not promise an order, so a later scan can leave the citation pointing at another item until `/map` regenerates the block; the skill's shape (`.claude/skills/map/SKILL.md:77-78`) says `<field>` and does not ask for an identifier.

6. **The checklist was amended after sign-off.** FACT: `specs/map/checklist.md:28-29` and `:38-39` add two tests "after `verification.md`", under a first line that says "Fixed at sign-off". Both additions are marked and both tighten the list; noted so that the amendment is visible.

## Lenses

- **Blast radius** — finding 1. Otherwise contained: writes only under `source/<target>/map/`; a scan killed midway leaves the previous snapshot and a `raw/.<env>.tmp` that the next scan removes; a concurrent scan is refused before any call; a failed or refused scan does not change `login`'s result (unit tests), and an interrupt is caught at `tools/aws-role.py:1454`. An environment disconnected later stays in `topology.yaml` until its `raw/<env>/` is removed by hand, as Rollback implies.
- **Reproducibility** — earlier finding 8, mostly closed. `AWS_CONFIG_FILE` and non-credential CLI settings of the caller's environment still reach the CLI; the first is deliberate and commented. `/map` is prompt text and is not covered by `make test`.
- **Safety** — nothing writes to the estate; no access is widened; `iam/` is untouched; the table is checked against the role's Allow and Deny lists and ran live with 0 denied. Files under `raw/` and `topology.yaml` are created mode 0600, outside the tree. The header scrub covers header conditions only; query-string values in a rule condition are kept and rendered (`tools/aws-scan.py:288-291`), which the spec's Risks name as "one known case, not the class".
- **Identifiers** — no FAIL. Two notes for the operator's judgement under `rules/aws-safety.md`, "Nothing target-specific in the tree": `specs/map/verification.md`, which this change adds to a public tree, describes what the connected account does and does not contain and the class of the candidate found in it, without naming anything (finding 2 of this file does the same, to the extent the evidence needs it); and the fixtures of earlier finding 7. The rule's own test is whether a line could identify anyone; neither does by any pattern searched.
