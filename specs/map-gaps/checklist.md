# Checklist: map-gaps

Fixed at sign-off. `/critic map-gaps` checks against this without the
conversation.

## Tests

- [ ] `make test` passes: 126 tests, OK.
- [ ] `tests/test_aws_scan.py`: `test_the_map_names_the_kinds_it_never_collects`
      — `meta.not_covered.kinds_not_collected` holds the six kinds of D1, with
      an empty account and with a full one.
- [ ] `test_a_region_names_the_calls_that_gave_no_answer` — one region's calls
      denied: exit 0, map replaced, that region's `not_answered` equals the
      denied and skipped call ids, sorted; the summary has the `NOTE` line
      naming the region.
- [ ] `test_a_region_where_every_call_answered_has_no_such_key` — the other
      region of the same scan, and every region of an all-ok scan.
- [ ] `tests/test_map_skill.py`:
      `test_skill_reads_not_answered_and_kinds_not_collected`.
- [ ] No existing test was deleted or had an assertion removed; changed
      expectations are limited to the two header lines and the new key.

## Live

- [ ] `make check TARGET=<target>` passes on a connected target.
- [ ] `make scan TARGET=<target>` exits 0 with `0 failed`.
- [ ] `diff` of `topology.yaml` before and after the change, same account:
      only `collected_at`, the header lines, and one `kinds_not_collected`
      block per environment.
- [ ] `grep -c not_answered source/<target>/map/topology.yaml` is 0 when the
      summary shows `0 denied`.
- [ ] The first four lines of `topology.yaml` are the marker and the three
      header comment lines of D2.

## Rules

- [ ] `rules/evidence.md`: an empty result is a claim about the collection.
      An empty section under a region with `not_answered` is not presented as
      a zero anywhere in the skill text.
- [ ] `rules/aws-safety.md`: the call table is unchanged; `git diff` shows no
      new entry in `CALLS` and no change under `iam/`.
- [ ] No volatile state added: `kinds_not_collected` is a constant, and
      `not_answered` holds call ids only.

## Invariants

- [ ] No target identifiers in the diff: no account ID other than
      `123456789012`, no real resource name or id, no real date.
- [ ] `git status` shows nothing under `source/`.
- [ ] `README.md` is not in the diff.
- [ ] `hooks/pre-commit`: not applicable, no `hooks/` directory in the tree.
- [ ] Python 3.9, standard library only: no new import outside the stdlib.

## Docs

- [ ] `.claude/skills/map/SKILL.md` step 3 names `not_answered`, step 4 states
      the ACL and function caveat for reachability candidates, step 6 lists
      `kinds_not_collected`.
- [ ] `docs/install.md`, "The map": one sentence that a VPC's sections list
      only the kinds the scan collects, and where the rest is named.

## Added after verification.md

Marked additions, with the operator's approval; nothing above is edited.

- [ ] The fourth line of a generated `topology.yaml` says `not_covered` names
      some of what is left out, never all of it; a test asserts that line.
- [ ] `.claude/skills/map/SKILL.md` and `docs/install.md` say
      `kinds_not_collected` is not complete, and neither says "an empty
      section" as the only sign of an unanswered call.
- [ ] `test_a_region_names_the_calls_that_gave_no_answer` produces at least
      one `skipped` call and asserts a `failed` call is not in `not_answered`.
- [ ] `.claude/skills/map/SKILL.md` says what to read for an environment
      scanned before the two keys existed.
