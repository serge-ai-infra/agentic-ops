**Verdict:** SURVIVES

Worst remaining finding: for an environment scanned before the two keys existed, the skill points at `not_covered.denied` alone, while the calls skipped because of a denied parent sit under `not_covered.skipped` (finding 1, low).

Corrections: none to the change; every checklist item passes, the amended ones included, and the three remaining findings are low or cosmetic and touch wording only.

Change mode, fresh context, artifacts only. Second verification of this spec; `verification.md` is the first, and the work was revised after it. Scope: the uncommitted diff of five tracked files (`.claude/skills/map/SKILL.md`, `docs/install.md`, `tests/test_aws_scan.py`, `tests/test_map_skill.py`, `tools/aws-scan.py`) plus the untracked `specs/map-gaps/`. Two other untracked paths were left out as instructed. Three targets exist under `source/`: `<target>` (one environment, two regions, session live for the live items), `<target-2>` (one environment, one region, session expired), `<target-3>` (no connection, not listed by `make check`). The profile was verified with one trivial read before anything was derived through it: `make check TARGET=<target>` gave `OK    assumes the role`, `OK    can describe infrastructure`, `OK    cannot read secrets`, `OK    cannot read task definitions`, exit 0.

## Does the revision answer verification.md

- **Finding 1 (medium: the header, the skill and the guide read as if `kinds_not_collected` were the full complement): answered.** FACT: the fourth line of a generated file is now "# sections list. not_covered names some of what is left out, never all of it." (`tools/aws-scan.py:71`; first four lines of the map written by this run's scan). `.claude/skills/map/SKILL.md:56-58`: "names some kinds no scan lists inside a VPC, not all of them: a section is complete for the kinds it shows and silent about the rest"; `:82-85` repeats "that list is not complete" where reachability is stated; `docs/install.md:65-68`: "Some of what the scan never collects there (...); that list is not complete." The list itself is still six kinds, which the spec's first Risk allows as long as the wording does not claim more; it no longer does. OBSERVED in this run's map of `<target>`: the tagging lower bound still shows kinds outside the six that sit in a VPC's subnets (2 node groups, 2 elastic addresses), so "never all of it" is the true statement, not a hedge.
- **Finding 2 (low to medium: one header over environments scanned at different times): answered in the skill, as amendment A3 says, not in the file.** FACT: `.claude/skills/map/SKILL.md:53-54`: "An environment scanned before these keys existed has neither: check its `not_covered.denied` instead." Reproduced with the stub in a temporary directory: environment `a` scanned by the script from `HEAD` with one call denied, then environment `b` by the new script: exit 0 twice, the new four-line header, `kinds_not_collected:` once, `not_answered` zero times, `a` still carrying its `denied` and `skipped` lists under `not_covered`. The new fourth header line is true of `a` as well (it promises "some", and `a` has its denied list). Residue: finding 1 below.
- **Finding 3 (low: "an empty section" is narrower than what a refused call leaves): answered.** FACT: summary line `tools/aws-scan.py:662`, skill `:50-53`, guide `:68-69`, docstring `:36-37` and `:584-586` all say "what they feed is missing, not absent"; the skill adds "whether the section is empty or only shorter (a listener with no `rules`, a `data_stores` with no `databases`)". Both examples reproduced with the stub: only the rules call denied gives a listener with `default` and no `rules`; only the database-instances call denied gives a `data_stores` with four groups and no `databases`; in both `not_answered` names the call.
- **Finding 4 (low: three things the tests would not notice): answered.** Each of the three mutations of `verification.md` now fails a test, on a scratch copy: the old fourth header line fails `test_the_map_names_the_kinds_it_never_collects` (`tests/test_aws_scan.py:530`); `failed` added to the statuses fails `test_a_region_names_the_calls_that_gave_no_answer` (`:555-557`); and that test now produces skipped calls itself (`:537`, `:553-554`).
- **Finding 5 (low: `not_answered` has never met a real refusal): stands, as the spec's second Risk says it would.** OBSERVED during this run: the one account with a live session answered all 54 calls. See CANNOT VERIFY.
- **Finding 6 (cosmetic): answered.** The guide's paragraph is wrapped (no changed line over 80 characters) and says "denied or skipped" (`docs/install.md:68`); the comment at `tools/aws-scan.py:334` now carries "unless the region has not_answered"; the module docstring names both keys (`:35-37`). One ragged line remains, finding 3 below.

## Checklist

### Tests

- PASS — `make test` passes: `Ran 126 tests in 0.299s`, `OK`, exit 0. FACT: `grep -c "def test_"` over the test files at `HEAD` gives 122, in the working tree 126 (three more in `tests/test_aws_scan.py`, one more in `tests/test_map_skill.py`). Also under the system interpreter, Python 3.9.6: `Ran 126 tests`, `OK`.
- PASS — `test_the_map_names_the_kinds_it_never_collects`: `tests/test_aws_scan.py:520-532`; the six kinds of D1 in D1's order, on a full scan and on one with the stub's answers cleared (every call then returns an empty object). Mutations on a scratch copy: one kind fewer fails it; making the list depend on what the account holds fails it.
- PASS — `test_a_region_names_the_calls_that_gave_no_answer`: `tests/test_aws_scan.py:543-563`; exit 0 through `main()`, `raw/default/` present, `not_answered` equal to six explicit ids (three denied database calls, one denied and two skipped container calls), the key before `vpcs`, the `NOTE` line with the region, the key in the rendered file. Mutations that each fail it: region ignored, `denied` dropped, `skipped` dropped, key after `vpcs`, reverse order, no `NOTE` line, old `NOTE` wording.
- PASS — `test_a_region_where_every_call_answered_has_no_such_key`: `tests/test_aws_scan.py:565-571`; the other region of the refused scan, every region of an all-ok scan, the rendered text, no summary line. Writing an empty `not_answered` everywhere fails it.
- PASS — `test_skill_reads_not_answered_and_kinds_not_collected`: `tests/test_map_skill.py:66-77`. Removing from the skill, one at a time, the older-environment sentence, "not all of them", the step 4 paragraph, or the two keys of step 6 fails it each time.
- PASS — no existing test deleted, no assertion removed. FACT: `git diff HEAD -- tests` has one removed line, the expected value at `tests/test_aws_scan.py:513`, replaced by the same dictionary plus `not_answered` (`:513-515`); one added line at `:594` adds `kinds_not_collected` to an expected dictionary. No test at `HEAD` compared header text.

### Live

- PASS — `make check TARGET=<target>`: exit 0, four `OK` lines and the map line. `<target-2>`: `FAIL  no live session`.
- PASS — `make scan TARGET=<target>`: exit 0; `OK    54 calls: 54 ok, 0 denied, 0 failed`, `OK    5 VPCs in 2 regions; 0 resources outside any VPC`, `NOTE  47 resource types seen by tagging are not mapped`, `OK    source/<target>/map/topology.yaml written`.
- PASS — `diff` before and after, same account, three ways. (a) Independent: `tools/aws-scan.py` and `tools/aws-role.py` extracted with `git show HEAD:` into a temporary directory outside the tree, and the map rendered by that code from the raw answers and manifest this run's scan wrote; against the file `make scan` wrote: `3c3,4` (the old third header line replaced by two) and `59a61,67` (`kinds_not_collected:` and its six items), 1371 lines against 1379, nothing else. The same rendering done with the working-tree script is byte-identical to the file `make scan` wrote, so the method reproduces the tool. (b) The author's copy, as a claim: the same two hunks plus `8c9`, the `collected_at` line. (c) The map as it stood before this run's scan (already written by the new code) against the one after: `9c9`, `collected_at` only. One environment, so one block.
- PASS — `grep -c not_answered source/<target>/map/topology.yaml` is `0`; the summary shows `0 denied`; the manifest has 54 records, all `ok`.
- PASS — first four lines of the generated file: the marker, the unchanged second line, "# Only what is attached to a VPC is mapped, and inside a VPC only the kinds its four", "# sections list. not_covered names some of what is left out, never all of it." (`tools/aws-scan.py:67-72`; D2 as amended by A1).

### Rules

- PASS — `rules/evidence.md`: a search of the skill for "zero", "empty" and "nothing" finds, about sections, only `:49-53`, which says the opposite of a zero and covers the shorter section too.
- PASS — `rules/aws-safety.md`: the `CALLS` block (`tools/aws-scan.py:144-193`, 27 entries) is byte-identical to `HEAD`; `git diff HEAD --stat -- iam README.md` is empty.
- PASS — no volatile state: `kinds_not_collected` is `list(NOT_COLLECTED)` (`tools/aws-scan.py:579`), a constant at `:75-76`; `not_answered` is a sorted set of `r["id"]` (`:587`). Live: the old-code and new-code renderings of one scan differ only in the header and the constant.

### Invariants

- PASS — identifiers. By pattern, in the diff and in `spec.md`, `checklist.md`, `verification.md`: the only 12-digit number is `123456789012`; no date, address, domain, ARN or resource id; the one region named is `eu-central-1`, a fixture already in the tests. By value: about 8000 tokens taken from the state, map and semantics files of the three targets, intersected with the words of the diff and of the three spec files; every hit is an ordinary English word; the three target names occur zero times.
- PASS — `git status --short` lists nothing under `source/`.
- PASS — `README.md` is not among the five files of `git diff HEAD --name-only`.
- PASS — `hooks/pre-commit` not applicable: `ls hooks`: no such directory.
- PASS — no added `import` line in the diff; the suite passes under Python 3.9.6.

### Docs

- PASS — `.claude/skills/map/SKILL.md:50-54` (step 3, `not_answered`), `:56-58` (step 3, `kinds_not_collected`), `:82-85` (step 4, network ACLs and functions), `:122-123` (step 6, both).
- PASS — `docs/install.md:65-68`, in "The map". The statement is now two sentences ("A VPC's sections hold only these kinds." and where some of the rest is named), because the amended item below requires "not complete" beside it; the content the item asks for is all there.

### Added after verification.md

- PASS — fourth line as quoted under Live; asserted at `tests/test_aws_scan.py:530`, and the line after it is pinned as `target: northwind` (`:531`). The old text of that line fails the test.
- PASS — the skill (`:56-58`, `:83`) and the guide (`docs/install.md:67-68`) say the list is not complete; neither gives "an empty section" as the only sign (`SKILL.md:51-53`: "empty or only shorter"; the guide does not use the word about sections at all).
- PASS — the test produces skipped calls: the stub denies the cluster listing in one region (`tests/test_aws_scan.py:537`), the status set of the six ids there is asserted to be exactly `{"denied", "skipped"}` (`:553-554`); `:555-557` gives `with_unanswered` one failed, one ok, one skipped and one other-region denied record and expects the skipped one alone.
- PASS — `.claude/skills/map/SKILL.md:53-54`, quoted above; asserted at `tests/test_map_skill.py:74`. Its limit is finding 1.

## Expected result, line by line, as amended

- `make test` passes with four more tests (126): holds, 122 at `HEAD`.
- `make scan` on a connected account, same exit code and summary lines: holds. FACT: `summary()` from `HEAD` and from the working tree, applied to this run's manifest and branch, return the same three lines; the fourth is printed by `main()`, unchanged. `topology.yaml` differs only in `collected_at`, the header lines and `kinds_not_collected`: holds, by (a) to (c). No `not_answered` with no denied or skipped call: holds.
- Stub, one region's database calls denied: holds. Reproduced through the real `main()` in a temporary directory, a clean two-region scan first, then the refused one: exit 0; `NOTE  54 calls: 51 ok, 3 denied, 0 failed`; `NOTE  denied: rds.describe-db-clusters, rds.describe-db-instances, rds.describe-db-subnet-groups`; `NOTE  some calls gave no answer, so what they feed is missing, not absent, in: eu-central-1` (the text of A2); the map written, 371 lines before and 362 after; the refused region's keys `not_answered`, `vpcs`, `outside_vpcs` with exactly those three ids; the other region `vpcs`, `outside_vpcs`.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL.

1. **Low. For an older environment the skill names `not_covered.denied` only.** FACT: `.claude/skills/map/SKILL.md:53-54` says "check its `not_covered.denied` instead", while `not_answered` is denied and skipped together (`tools/aws-scan.py:587`). Reproduced with the stub: an environment scanned by the script from `HEAD` with the cluster listing denied has one id under `not_covered.denied` and two under `not_covered.skipped`; the call that feeds `container_services` is one of the skipped two. Failure: a session reading only `denied` for that environment sees a listing call refused and has to know that the services call hangs off it to read the missing `container_services` as missing. INTERPRETED: the consequence is small, because a skipped call in a rendered map always has a denied ancestor in the same region (a failed parent replaces nothing, `tools/aws-scan.py:722-730`), so `denied` does hold the cause; and it ends when the environment is rescanned.
2. **Low. Unchanged from the first verification: `not_answered` rests on the stub.** See CANNOT VERIFY.
3. **Cosmetic.** `docs/install.md:72` is a short line inside a wrapped paragraph ("names it. A scan in which a call failed, or"), left by splitting the paragraph; it renders the same. `docs/install.md:65`, "A VPC's sections hold only these kinds", points back at a sentence that summarises (`:62-64`) and does not name everything the four sections hold (endpoints, peering, target groups, Kubernetes clusters, subnet groups are written by `tools/aws-scan.py:410-476`, `:510-551`); a reader of the guide alone could take those as unmapped. `tools/aws-scan.py:334` is 123 characters; the file already has lines up to 157.

Observation, not a finding: `spec.md` and `checklist.md` are untracked, so "nothing above is edited" (`spec.md:104`, `checklist.md:64`) and "with the operator's approval" cannot be checked from history. What can be checked agrees: the two passages of `spec.md` that `verification.md` cites by line (`:84-89`, `:93-95`) are still at those lines with the quoted words, and both additions are in sections marked as added.

Nothing found, having looked: placement of `not_answered` in both shapes of region (with and without `vpcs_listed`); sorting and de-duplication; a region where only the subnet call is denied (dependants are listed in `outside_vpcs` with their reason, and the call is named); the tagging call denied alone (named in `not_answered`, `unmapped_types` absent, the tagging `note` kept); a scan that replaces nothing (keys only in `raw/.<env>.failed/topology.json`, which is not rendered); the script from `HEAD` against a file with the new header (`foreign_topology()` compares the marker line only: not foreign); `make check` after the scan (`OK    map scanned 2m ago`; `tools/aws-role.py` reads only `manifest.json`); other readers of the two keys in the tree (none outside the five changed files and `specs/`).

## Lenses

- **Blast radius** — contained: one key added to `meta.not_covered`, one optional key on a region, one header line, one optional summary line. `tools/aws-role.py` is identical to `HEAD`. During this run's scan every file under `source/` outside `raw/` and the scanned target's `topology.yaml` kept its checksum (2574 files, `semantics.md` included); the other targets' maps kept their modification times. A scan interrupted halfway behaves as before: the change adds no write and no step between collection and the swap (`tools/aws-scan.py:816-843`).
- **Reproducibility** — no manual step, no new input, no default taken from the environment. The independent "before" needed only `git show` and the raw files of one scan.
- **Safety** — nothing writes to an estate; no call added; `iam/` untouched. This run's AWS activity: `make check` (all targets, then `<target>` twice) and one `make scan` on `<target>`, through the harness; no direct CLI call, no other profile, no `AWS_*` variable in the environment, no MCP server.
- **Identifiers** — no FAIL in the diff or in the spec files. This file names kinds and counts from a connected account (54 calls, 5 VPCs, 2 regions, 47 unmapped types, 2 node groups, 2 elastic addresses) and nothing that identifies an estate.

## CANNOT VERIFY

No checklist item. Outside the checklist:

- The Live items on `<target-2>`: session expired. Checkable after the operator runs `make login` for it, then `make scan` and the same `diff`s.
- `not_answered` on a real denied call: both connected accounts answer every call of the table. Checkable with an account, or a copy of the role, in which one of the table's actions is refused.
- "With the operator's approval" for the amendments: the files are untracked and the conversation is not an artifact. Checkable by the operator.
