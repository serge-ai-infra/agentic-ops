**Verdict:** SURVIVES WITH CORRECTIONS

Worst load-bearing finding: the generated header, the skill and the install guide say that what the scan never collects "is under `not_covered`", while `kinds_not_collected` is a fixed list of six known kinds; the spec's first Risk says the wording must not claim the full complement, and the only place that says "not a full complement" is a comment in the script (finding 1).

Corrections: no checklist item fails; `kinds_not_collected` must be read as "known gaps", not "all gaps"; `not_answered` also matters for a section that is not empty; and in a target with several environments an environment not yet rescanned carries neither key under the new header.

Change mode, fresh context, artifacts only. First verification of this spec. Scope: the uncommitted diff of five tracked files (`.claude/skills/map/SKILL.md`, `docs/install.md`, `tests/test_aws_scan.py`, `tests/test_map_skill.py`, `tools/aws-scan.py`) plus the untracked `specs/map-gaps/`. Two other untracked paths were left out as instructed. Three targets exist under `source/`: `<target>` (one environment, two regions, session live for the whole run), `<target-2>` (one environment, one region, session expired), `<target-3>` (not connected). The profile was verified with one trivial read before anything was derived through it: `make check TARGET=<target>` gave `OK    assumes the role`, `OK    can describe infrastructure`, `OK    cannot read secrets`, `OK    cannot read task definitions`, exit 0.

## Checklist

### Tests

- PASS — `make test` passes: `Ran 126 tests in 0.320s`, `OK`, exit 0. FACT: `grep -c "def test_"` over the test files at `HEAD` gives 122, in the working tree 126. Also run under the system interpreter, Python 3.9.6: `Ran 126 tests`, `OK`.
- PASS — `test_the_map_names_the_kinds_it_never_collects`: `tests/test_aws_scan.py:520-530`; the six kinds of D1 in D1's order, asserted on a full scan and on one with the stub's answers cleared; `unittest -v` shows `ok`. Removing one kind from the constant in a scratch copy makes it fail.
- PASS — `test_a_region_names_the_calls_that_gave_no_answer`: `tests/test_aws_scan.py:540-554`; exit 0, `raw/default/` present, `not_answered` equals the three database call ids, the key sits before `vpcs`, the `NOTE` line names the region, the key is in the rendered file. Reproduced independently through the real `main()` with the stub in a temporary directory (Expected result, below). Note: this test produces only `denied` calls; the `skipped` half of the item is exercised by the changed assertion at `tests/test_aws_scan.py:513-515` (a region that refuses everything: 22 denied and 5 skipped, 27 ids). Dropping `skipped` from the status filter in a scratch copy fails that test and not this one.
- PASS — `test_a_region_where_every_call_answered_has_no_such_key`: `tests/test_aws_scan.py:556-562`; the other region of the refused scan, every region of an all-ok scan, the rendered text, and no summary line.
- PASS — `test_skill_reads_not_answered_and_kinds_not_collected`: `tests/test_map_skill.py:66-74`.
- PASS — no existing test deleted, no assertion removed. FACT: `git diff HEAD -- tests` has one removed line, the expected value at `tests/test_aws_scan.py:513`, replaced by the same dictionary plus `not_answered`; one added line at `:585` adds `kinds_not_collected` to an expected dictionary. No existing test compared header text. The item says "the new key" in the singular; the two changed expectations are the two keys of D1 and D3, which is what the spec's third Risk allows.

### Live

- PASS — `make check TARGET=<target>`: exit 0, four `OK` lines and the map line. `<target-2>`: `FAIL  no live session`, exit 1 from the tool. `<target-3>`: `not connected`.
- PASS — `make scan TARGET=<target>`: exit 0; `OK    54 calls: 54 ok, 0 denied, 0 failed`, `OK    5 VPCs in 2 regions; 0 resources outside any VPC`, `NOTE  47 resource types seen by tagging are not mapped`, `OK    source/<target>/map/topology.yaml written`.
- PASS — `diff` before and after, same account, shown two ways. (a) The author's copy of the earlier map against the map this run's scan wrote: the `collected_at` line, the old third header line replaced by two, and one `kinds_not_collected:` line with six items; nothing else. That copy is the author's claim, so: (b) independently, `tools/aws-scan.py` and `tools/aws-role.py` extracted from `HEAD` into a temporary directory outside the tree, and the map rendered by that old code from the same raw answers and manifest this run's scan wrote. `diff` of the two renderings: `3c3,4` (the header) and `59a61,67` (`kinds_not_collected` with its six items), 1371 lines against 1379, nothing else. One environment, so one block.
- PASS — `grep -c not_answered source/<target>/map/topology.yaml` is `0`; the summary shows `0 denied`; the manifest has 54 records, all `ok`.
- PASS — the first four lines of the generated file are the marker, the unchanged second line, and the two lines of D2 (`tools/aws-scan.py:66-69`).

### Rules

- PASS — `rules/evidence.md`: the skill text presents no empty section under such a region as a zero: `.claude/skills/map/SKILL.md:50-51` says the opposite, and a search of the file for "zero", "empty" and "nothing" finds no other statement about sections. The limit of that sentence is finding 3.
- PASS — `rules/aws-safety.md`: the diff of `tools/aws-scan.py` touches `HEADER`, adds `NOT_COLLECTED`, one line in `not_covered()`, the new `with_unanswered()`, four lines in `summary()` and the caller in `_scan()`; no hunk inside `CALLS` (`:142-191`). `git diff HEAD --stat -- iam` is empty.
- PASS — no volatile state: `kinds_not_collected` is `list(NOT_COLLECTED)` (`tools/aws-scan.py:577`), a constant at `:73-74`; `not_answered` is a sorted set of `r["id"]` (`:584`). Live: the state `grep` aside, the two renderings above differ only in the constant.

### Invariants

- PASS — identifiers: the diff and both spec files searched by value for 334 strings taken from the connected targets' state files and maps (target names, account IDs, resource ids, names, addresses): no hit as a word. By pattern: the only 12-digit number is `123456789012`; no date, no address, no domain, no ARN; the one region added is `eu-central-1`, already used by the fixtures.
- PASS — `git status --short` lists nothing under `source/`.
- PASS — `README.md` is not among the five files of `git diff --name-only`.
- PASS — `hooks/pre-commit` not applicable: `ls hooks`: no such directory.
- PASS — no added `import` line in the diff; `ast.parse(..., feature_version=(3, 9))` accepts the three changed Python files; the suite passes on a 3.9.6 interpreter.

### Docs

- PASS — `.claude/skills/map/SKILL.md:50-51` (step 3, `not_answered`), `:53-55` (step 3, `kinds_not_collected`), `:79-81` (step 4, network ACLs and functions), `:118-119` (step 6, both).
- PASS — `docs/install.md:65-68`, in "The map": one sentence, both keys named.

## Expected result, line by line

- `make test` passes with four more tests (126): holds, 122 at `HEAD`.
- `make scan` on a connected account, same exit code and summary lines: holds. Exit 0. FACT: the old and the new `summary()` applied to this run's manifest and branch return the same three lines; the fourth is printed by `main()`, unchanged. `topology.yaml` differs only in `collected_at`, the two header lines and `kinds_not_collected`: holds, by (a) and (b) above. No `not_answered` with no denied or skipped call: holds.
- Stub, one region's database calls denied: holds. FACT, reproduced through the real `main()` in a temporary directory, a clean scan first and then the refused one: exit 0; `NOTE  54 calls: 51 ok, 3 denied, 0 failed`; `NOTE  denied: rds.describe-db-clusters, rds.describe-db-instances, rds.describe-db-subnet-groups`; `NOTE  some calls gave no answer, so an empty section may not be a zero, in: eu-central-1`; `topology.yaml written`, 371 lines before and 362 after; the refused region's keys start `not_answered`, `vpcs` with exactly those three ids; the other region has `vpcs`, `outside_vpcs` only. With the second region refusing every call: keys `vpcs_listed`, `not_answered`, `vpcs`, `outside_vpcs`, and 27 ids for a table of 27 calls.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL.

1. **Medium. The generated file reads as if `kinds_not_collected` were everything the scan leaves out of a VPC.** FACT: `tools/aws-scan.py:68-69` writes into every map "inside a VPC only the kinds its four sections list. What is never collected, or was refused, is under not_covered."; `.claude/skills/map/SKILL.md:53-55`: "`kinds_not_collected` names what no scan lists inside a VPC"; `docs/install.md:65-67`: "what the scan never collects there (...) is named under `not_covered` as `kinds_not_collected`". FACT: the list at `tools/aws-scan.py:73-74` has six entries, and `specs/map-gaps/spec.md:93-95` says it is incomplete and that "the header wording must not claim that". FACT: the statement that it is "not a full complement" exists at `tools/aws-scan.py:71-72`, a comment a reader of `topology.yaml` or of the skill never sees. FACT: the list omits kinds the spec's own source names: `specs/map/verification-5.md:115` lists file systems and search domains among the kinds with no call, and neither is among the six. FACT: security group egress is not collected either (`:268-280`, `:427` write `ingress` only). OBSERVED on `<target>` during this run, in the `unmapped_types` of the map the scan wrote: 2 Kubernetes node groups and 2 elastic addresses, kinds that sit in a VPC's subnets, have no call in the table and are not among the six. INTERPRETED: a reader given "what is never collected is under `not_covered`" and a list of six takes the six as the complement. Failure: a later session asked what can reach a database reads the VPC node, adds the six caveats, and reports the answer as complete apart from those; a mount target, a search domain or an egress rule in the same subnets is never considered, and the map told it nothing was missing. The step 4 sentence (`SKILL.md:79-81`) names two of the six and is correct as far as it goes. Alternative reading tried: "under not_covered" taken together with `unmapped_types`; that list is a lower bound from the tagging API by the file's own `note`, so it does not close the gap either.

2. **Low to medium. The header is written for the whole file, the two keys per environment at the time each was scanned.** FACT: `render()` (`tools/aws-scan.py:632-635`) puts the new `HEADER` over every `raw/<env>/topology.json` present (`branches()`, `:735-742`), and only a new scan of an environment adds the keys to its branch. Reproduced with the stub in a temporary directory: environment `a` scanned by the script from `HEAD` with one region's database calls denied, then environment `b` scanned by the new script: exit 0, the new four-line header, `kinds_not_collected:` once (under `b`), `not_answered` zero times, while `a` still lists three denied calls under `not_covered.denied`. Failure: a session following `SKILL.md:50-51` sees no `not_answered` under `a`'s region, reads its empty `data_stores` as a zero, and the header above it says refusals are accounted for. It ends when every environment has been rescanned; `specs/map-gaps/spec.md:84-89` covers the old skill reading a new map and not this direction. Neither connected target has more than one environment, so this rests on the stub. A target not rescanned at all (here `<target-2>`) keeps its old header and is consistent.

3. **Low. "An empty section" is narrower than what a refused call leaves behind.** FACT: the summary line (`tools/aws-scan.py:659`), the skill (`SKILL.md:50-51`) and D3 speak of an empty section. Reproduced with the stub: with only `rds.describe-db-instances` denied, `data_stores` is not empty (subnet groups and caches are listed) and has no `databases` group; with only `elbv2.describe-rules` denied, the load balancer is listed with its listener carrying `default` and no `rules`, which is also how a listener without rules is written. In both, `not_answered` names the call. Failure: a reader who applies the sentence as written checks empty sections only and takes a present section, or a listener without rules, as complete. The call ids are there for a reader who maps them to groups; nothing tells them to.

4. **Low. Three things the new tests would not notice.** Tried as mutations on a scratch copy of the tree: restoring the old text of the fourth header line leaves all 126 tests passing (`tests/test_aws_scan.py:528` checks the third line only, so the half of D2 that points at `not_covered` is untested); adding `failed` to the statuses in `with_unanswered()` leaves all 126 passing (D3 says denied or skipped); the test named for "denied and skipped" produces no skipped call, as noted under Tests. Five other mutations (region ignored, key after `vpcs`, no `NOTE` line, one kind fewer, unsorted) each fail at least one test.

5. **Low. The spec's second Risk stands: `not_answered` has never met a real refusal.** OBSERVED: the one account with a live session answered all 54 calls; the other could not be scanned. Everything about D3 and D4 above is the stub.

6. **Cosmetic.** `docs/install.md:68` is one unwrapped line of about 100 characters in a file wrapped at 80, and says "refused" for a list that also holds skipped calls. `tools/aws-scan.py:332` still comments "an empty section says "nothing found"", which D3 now qualifies. The module docstring (`:11-35`) describes the map without the two new keys.

Nothing found, having looked: the order and placement of `not_answered` (both shapes of region), sorting and de-duplication, the old skill and `foreign_topology()` against the new header (only the marker line is compared, `:710-716`), `make check` after the scan (`OK    map scanned 2m ago`), and the D6 claim about `README.md`.

## Lenses

- **Blast radius** — findings 2 and 3. Otherwise contained: the change adds one key to `meta.not_covered`, one optional key to a region and one header line; `tools/aws-role.py` is identical to `HEAD`. During this run's scan every file under `source/<target>/map/` other than `topology.yaml` and `raw/` kept its checksum, `semantics.md` included. A scan that replaces nothing (failed call, no VPC answer) still writes the new keys into `raw/.<env>.failed/topology.json`, which is not rendered.
- **Reproducibility** — no manual step, no new input, no environment default. The independent "before" needed nothing but `git show` and the raw files of one scan.
- **Safety** — nothing writes to an estate, no call added, `iam/` untouched. This run's AWS activity: `make check` on three targets and one `make scan` on `<target>`, through the harness; no direct CLI call, no other profile, no credentials in the environment.
- **Identifiers** — no FAIL in the diff or in the two spec files. This file names kinds and counts from a connected account (54 calls, 5 VPCs, 47 unmapped types, 2 node groups, 2 elastic addresses) and nothing else; none can identify an estate.

## CANNOT VERIFY

No checklist item. Outside the checklist: the Live items on `<target-2>` (session expired; checkable after the operator runs `make login` for it, then `make scan` and the same two `diff`s), and `not_answered` on a real denied call (needs an account or a role in which one of the table's calls is refused).
