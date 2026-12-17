# map — acceptance checklist

Fixed at sign-off. Each item is checked by a command or a line of the diff.
`<target>` is an account connected on the checking machine; `<env>` is its
environment, or `default`.

## Tests

- [ ] `make test` passes.
- [ ] `tests/test_aws_scan.py`, the call table:
  - [ ] `test_every_call_is_allowed_by_the_role` — each row's IAM action
        matches an Allow in `iam/readonly-role.yaml` and no Deny.
  - [ ] `test_every_call_is_a_read` — verbs are describe, list or get only.
  - [ ] `test_every_call_is_regional` — no global service in the table.
  - [ ] `test_no_call_reads_target_health`.
- [ ] `tests/test_aws_scan.py`, collection (AWS CLI stubbed):
  - [ ] `test_every_command_uses_the_agent_profile` — each invocation carries
        `--profile agentic-ops-<target>[-<env>]`; no credential variable is
        passed through the environment.
  - [ ] `test_no_session_writes_nothing_and_exits_1`.
  - [ ] `test_access_denied_is_recorded_and_exit_is_0`.
  - [ ] `test_other_failure_is_recorded_and_exit_is_1`.
  - [ ] `test_a_scan_with_failed_calls_replaces_nothing` (added after
        `verification-2.md`, finding 1).
  - [ ] `test_a_scan_that_cannot_list_vpcs_replaces_nothing` (added after
        `verification-3.md`, finding 1).
  - [ ] `test_manifest_counts_match_the_raw_files`.
  - [ ] `test_a_scan_replaces_its_environment_as_a_whole` — no file of the
        previous scan survives; a scan that dies midway leaves the previous
        `raw/<env>/` and `topology.yaml` intact.
  - [ ] `test_a_scan_leaves_other_environments_alone`.
  - [ ] `test_a_second_scan_at_the_same_time_is_refused` (added after
        `verification.md`, finding 1).
  - [ ] `test_a_hand_written_topology_stops_the_scan_before_any_call`.
  - [ ] `test_header_values_in_rule_conditions_are_removed`.
- [ ] `tests/test_aws_scan.py`, the tree:
  - [ ] `test_resources_are_placed_under_their_vpc` — by VPC id, by subnet, by
        subnet group; one case each.
  - [ ] `test_rules_nest_under_listeners_under_load_balancers`.
  - [ ] `test_a_resource_without_a_vpc_is_listed_outside_vpcs`.
  - [ ] `test_default_vpc_is_marked`.
  - [ ] `test_what_only_places_other_things_is_in_the_map_itself` (added after
        `verification.md`, finding 2).
  - [ ] `test_no_state_in_the_tree` — instance state, health, capacity counts
        and scaling group members present in the stubbed answers are absent
        from the tree.
  - [ ] `test_not_covered_lists_denied_failed_skipped_and_unmapped_types`.
  - [ ] `test_topology_yaml_has_every_environment_present`.
  - [ ] `test_yaml_writer_quotes_what_would_change_meaning` — strings that
        read as numbers, booleans, null, or contain `: `, `#` or leading
        symbols come out quoted; nesting is by two spaces.
  - [ ] `test_generated_file_starts_with_the_marker`.
- [ ] `tests/test_aws_role.py`:
  - [ ] `test_login_runs_the_scan_for_the_environment_it_opened`.
  - [ ] `test_login_with_scan_0_does_not_scan`.
  - [ ] `test_a_failed_scan_does_not_fail_login`.
  - [ ] `test_check_reports_map_age_and_never_fails_on_it` — scanned, never
        scanned; the exit code is the same in both.
- [ ] `tests/test_map_skill.py`:
  - [ ] `test_skill_name_is_map` — frontmatter `name: map`.
  - [ ] `test_semantics_template_has_both_candidate_markers`.
  - [ ] `test_template_carries_no_account_id_or_date`.

## Live

Operator first: `make login TARGET=<target>`.

- [ ] `make check TARGET=<target>` passes.
- [ ] `make scan TARGET=<target>` exits 0; the summary shows `0 failed`.
- [ ] `source/<target>/map/raw/<env>/manifest.json`: every call has a status;
      the number of calls with status ok equals the number of JSON files
      under the region directories.
- [ ] Two consecutive scans give the same list of commands in the manifest
      and, apart from `collected_at`, the same `topology.yaml` (`diff`).
- [ ] The number of VPCs in `topology.yaml` per region equals
      `aws ec2 describe-vpcs --query 'length(Vpcs)'` through the agent's
      profile; the same for subnets of one VPC picked by the checker.
- [ ] Three resources picked by the checker from `topology.yaml` re-derive
      from the raw file their call wrote, and sit under the VPC that file
      names.
- [ ] Every item of `outside_vpcs` has no VPC id, subnet or subnet group in
      its raw answer.
- [ ] `grep -niE 'healthy|in-?service|running|stopped|uptime|"?state"?:' source/<target>/map/topology.yaml`
      returns nothing.
- [ ] `make login TARGET=<target>` (operator) ends with the scan summary;
      `manifest.json` has a new `collected_at`. `make login TARGET=<target> SCAN=0`
      leaves `collected_at` as it was.
- [ ] `make check TARGET=<target>` shows a `map scanned ... ago` line whose age
      matches `collected_at`.
- [ ] Without a session (`make scan` on a target whose session expired):
      exit 1, `ls -lR source/<target>/map` unchanged.
- [ ] After `/map <target>`: a line added by hand outside the candidates block
      of `semantics.md` survives a second `/map <target>`; `diff` of the text
      outside the markers is empty; `topology.yaml` and `raw/` are unchanged
      by the skill itself (only by the scan it runs).
- [ ] Every candidate is labelled ASSUMPTION, cites two raw file and field
      references, and states what would confirm it.

## Rules

- [ ] `rules/aws-safety.md`, "Reads are free, writes are proposals": the diff
      contains no AWS call outside describe, list, get.
- [ ] `rules/evidence.md`, "Liveness has a timestamp": no volatile state in
      `topology.yaml`; each environment's `meta` carries the collection time.
- [ ] `rules/evidence.md`, "A result that looks complete": partial collection
      (manifest counts), blind instrument (the generated file states the
      tagging API's limit), closure (`outside_vpcs`, unmapped types).
- [ ] `rules/evidence.md`, five labels: the skill and the template use only
      FACT, OBSERVED, INTERPRETED, ASSUMPTION, UNKNOWN.
- [ ] `CLAUDE.md`, Access 2: the skill forbids any AWS access other than the
      agent's profile, MCP servers included.

## Invariants

- [ ] No account IDs, ARNs, hostnames, domains, IPs, resource names, ticket
      keys, personal names or real dates in the diff; examples use `northwind`,
      `123456789012`, `2026-05-14`, `example.com`, `192.0.2.0/24`.
- [ ] `git status --short` lists nothing under `source/`.
- [ ] `grep -rn '/onboard' $(git ls-files) | grep -v '^specs/map/\|^tests/test_map_skill.py'`
      returns nothing: outside this spec and the test that guards the name,
      no tracked file mentions an `/onboard` skill; `make onboard` keeps its name.
- [ ] `hooks/pre-commit` is not in the tree yet: recorded as not applicable,
      not as PASS.
- [ ] Python 3.9, standard library only: `grep -n '^import\|^from' tools/aws-scan.py`
      shows no third-party module.

## Docs

- [ ] `CLAUDE.md`: `make scan` under "Without asking"; Layout lists `/map`,
      `tools/aws-scan.py`, `templates/`; reading `semantics.md` before work on
      an estate is stated.
- [ ] `docs/install.md`: `make scan` among the daily commands; Layout rows match
      `CLAUDE.md`.
- [ ] `make help` shows `scan` with its arguments and `SCAN=0` on `login`.
- [ ] `docs/install.md` says that `login` scans and how to skip it.
- [ ] `README.md` release plan is unchanged (the v0.2 row is marked at release).
