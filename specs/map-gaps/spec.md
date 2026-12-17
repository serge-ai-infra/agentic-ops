# Spec: map-gaps

Follow-up to `specs/map/`, answering findings 1 and 3 of
`specs/map/verification-5.md`.

## Goal

A reader of `topology.yaml` can tell an empty section that means "nothing
there" from one that means "not looked at": the map names the kinds of
VPC-attached resources it never collects, and a region whose calls were denied
or skipped says which.

## Non-goals

- New AWS calls. Network interfaces, network ACLs and functions stay
  uncollected; mapping them is a later spec.
- Any change to `iam/readonly-role.yaml`.
- Changing when a scan replaces the map (`specs/map/spec.md` D7 stands: a
  denied call is an answer and the map is replaced).
- Findings 2 and 5 of `verification-5.md`: they need operator runs and a
  different account, not code.

## Affected

- `tools/aws-scan.py`: `HEADER`, a new constant `NOT_COLLECTED`,
  `not_covered()`, `build_region()` or its caller, `summary()`.
- `tests/test_aws_scan.py`: three new tests.
- `tests/test_map_skill.py`: one new test.
- `.claude/skills/map/SKILL.md`: steps 3, 4 and 6.
- `docs/install.md`: the section "The map".
- `specs/map-gaps/`: this spec, its checklist, its verification.

## Decisions

- **D1. The map names what it never collects.** `meta.not_covered` of every
  environment gains `kinds_not_collected`: a fixed list written in the script,
  `functions`, `network_interfaces`, `network_acls`,
  `transit_gateway_and_vpn_attachments`, `flow_logs`, `dhcp_options`. It is the
  same in every scan and does not depend on what the account holds.
- **D2. The header says a VPC node is not a full inventory.** The third header
  line becomes two: only what is attached to a VPC is mapped, and within a VPC
  only the kinds its four sections list; the rest is named in `not_covered`.
- **D3. A region says which of its calls gave no answer.** A region node gains
  `not_answered`: the ids of that region's calls whose status is `denied` or
  `skipped`, sorted. Absent when every call answered. It sits next to
  `vpcs_listed` and before `vpcs`. An empty section under a region that has
  `not_answered` is not a zero.
- **D4. The summary says so once.** When any region has `not_answered`, the
  summary adds one `NOTE` line: sections under those regions may be empty
  because a call was refused, with the region names. The existing
  `denied: ...` line stays.
- **D5. The skill reads both.** Step 3 of `/map` names `not_answered` beside
  `vpcs_listed`. Step 4 says a candidate about reachability is stated with
  network ACLs and functions unseen. Step 6 lists `kinds_not_collected` among
  what was not covered.
- **D6. `README.md` keeps the v0.2 row as released:** "what is in an
  account's VPCs". This spec does not touch `README.md`.

## Expected result

- `make test` passes, with four more tests than before (126).
- `make scan TARGET=<target>` on a connected account: same exit code and same
  summary lines as before; `topology.yaml` differs from the previous scan only
  in `collected_at`, the two header lines, and `kinds_not_collected` under each
  environment's `not_covered`. No `not_answered` appears when no call is
  denied or skipped.
- With a stub where one region's database calls are denied: exit 0, the map is
  replaced, that region carries `not_answered` with exactly those call ids, the
  other region has no such key, and the summary has the new `NOTE` line.

## Steps

1. `tools/aws-scan.py`: D1, D2. Tests
   `test_the_map_names_the_kinds_it_never_collects`.
2. `tools/aws-scan.py`: D3, D4. Tests
   `test_a_region_names_the_calls_that_gave_no_answer`,
   `test_a_region_where_every_call_answered_has_no_such_key`.
3. `.claude/skills/map/SKILL.md`, `docs/install.md`: D5. Test
   `test_skill_reads_not_answered_and_kinds_not_collected`.
4. Live: `make scan` on a connected target, compare with the previous
   `topology.yaml`.
5. `/critic map-gaps`. Commit only with zero FAIL; tag nothing.

## Rollback

Each step is one file group: `git checkout -- <path>` before the commit,
`git revert <commit>` after. A map written by the new scan is read by the old
skill without harm: the two new keys are additions. The next `make scan` with
the old script removes them.

## Risks

- The `kinds_not_collected` list is itself incomplete: it names the kinds seen
  so far, and a reader may take it as the full complement. The header wording
  must not claim that.
- `not_answered` on a real denied call has no live account to show it: both
  connected accounts answer every call. It rests on the stub.
- A test that compares a whole rendered `topology.yaml` will change; the
  change must be the two additions and nothing else.

## Amendments after verification.md

Added after sign-off, with the operator's approval, in answer to findings 1 to
4 and 6 of `verification.md`. Nothing above is edited.

- **A1 (finding 1).** The header's fourth line says `not_covered` names some
  of what is left out, never all of it. The skill and `docs/install.md` say
  the list is not complete. D2's "the rest is named in `not_covered`" is
  superseded by this.
- **A2 (finding 3).** D3 and D4 said "an empty section is not a zero". The
  wording everywhere is now: what an unanswered call feeds is missing, not
  absent, whether the section is empty or only shorter. The summary line is
  `NOTE  some calls gave no answer, so what they feed is missing, not absent, in: <regions>`.
- **A3 (finding 2).** The skill says an environment scanned before these keys
  existed has neither, and points at `not_covered.denied` for it.
- **A4 (finding 4).** The tests also check the header's fourth line, a skipped
  call in `not_answered`, and that a failed call is not in it.
- **A5 (finding 6).** Docstring, one comment and the wrapped paragraph in
  `docs/install.md`.

Expected result is unchanged except the header's fourth line and the summary
line's text, as given in A1 and A2. Test count stays 126.
