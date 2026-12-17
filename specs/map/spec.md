# map — scan an account's VPCs into a map

## Goal

`make scan` turns a connected AWS account into `source/<target>/map/`: the
raw answers and a generated `topology.yaml`, clustered project → environment
→ region → VPC → what lives in the VPC. `/map <target>` runs it and adds, in
`semantics.md`, candidate names that disagree with what the API shows.
Collection and clustering are done by a tested script, not by the prompt.

## Non-goals

- Anything not attached to a VPC: S3, DNS, CDN, WAF, queues, topics, log
  groups, alarms, stacks, certificates, registries. The scan names them in
  `not_covered`; mapping them is a later spec.
- Reading the target's Terraform repository, CI or any tool besides AWS;
  `rules/terraform.md` stays out (`specs/port-terraform-rule/`).
- Provisioning access. The private `/onboard` skill did it; here
  `make onboard` does, and the scan only requires a live session.
- `source/targets.yaml`: neither read nor written. The connection state is
  `source/<target>/aws.json`.
- The application layer (`application.yaml`), runbooks, `examples/` (v0.3).
- Widening the role. What it denies goes into `not_covered`.
- A `/critic` mode for maps. Tagging the release.

## Affected

- `tools/aws-scan.py` — new. `make scan`.
- `.claude/skills/map/SKILL.md` — new.
- `templates/map/semantics.md` — new, from the private harness. No topology
  template: the script generates that file.
- `tests/test_aws_scan.py`, `tests/test_map_skill.py` — new.
- `Makefile` — `scan` target; `SCAN=0` for `login`.
- `tools/aws-role.py` — `login` runs the scan after opening the session;
  `check` shows the age of the map.
- `CLAUDE.md` — "Without asking": `make scan`, writes under
  `source/<target>/map/`; Access: read `semantics.md` before working on an
  estate; Layout rows.
- `docs/install.md` — daily commands, Layout rows.
- `specs/aws-readonly-access/spec.md:12` — `/onboard` skill becomes `/map`.

## Decisions

- **D1 The name is `/map`.** `make onboard` connects an account; a skill
  called `/onboard` next to it would mean something else. Outside this
  spec and the test that guards the name, no tracked file mentions an
  `/onboard` skill after this change.
- **D2 Where it lives.** Everything the scan writes is under
  `source/<target>/map/`: outside the tree and gitignored.

  ```
  source/<target>/map/
    topology.yaml              generated, one per project
    semantics.md               curated; /map owns one block
    raw/<env>/                 one environment's last scan
      manifest.json
      topology.json            that environment's branch of the tree
      <region>/<call>.json
  ```

  `<env>` is `default` for a target connected without an environment;
  `default` is refused as an environment's name.
- **D3 The hierarchy.** Project → environment → region → VPC. An environment
  is one connected account with its own regions, and a VPC lives in a region,
  so the environment is above the region. Under a VPC: `network` (subnets,
  route tables, gateways, endpoints, peering, security groups), `compute`
  (instances outside a scaling group, scaling groups, container services,
  Kubernetes clusters), `routing` (load balancers → listeners → rules →
  target groups), `data_stores` (databases, caches). The default VPC is
  included and marked `default: true`.
- **D4 A fixed call table, VPC-scoped.** One table: CLI command, the IAM
  action it needs, and for dependent calls the parent whose items it iterates
  (listeners per load balancer, rules per listener, services per cluster).
  Regional calls only. A test checks every row against
  `iam/readonly-role.yaml`: allowed, not denied, read-only verb.
- **D5 Only the agent's profile.** Profile and regions come from the entry in
  `aws.json`; every call carries `--profile agentic-ops-<target>[-<env>]` and
  `--region`; credentials in the environment are not passed on. No session:
  the `make check` message, nothing written, exit 1. A target with several
  environments needs `ENV=`.
- **D6 Raw output is evidence, the map is derived.** One JSON file per call
  and region, plus `manifest.json`: collection time and, per call, the
  command, region, status, item count and error. A scan builds
  `raw/<env>/` aside and swaps it in whole, so two scans never mix and one
  environment's scan leaves the others alone. One scan of a target runs at a
  time: a second one started meanwhile is refused, exit 1. `raw/` is a dated snapshot and
  may hold state; `topology.yaml` may not (`rules/evidence.md`, liveness).
- **D7 Denied is an answer, failed is not.** `AccessDenied` is recorded and
  the scan goes on, exit 0. Any other failure is recorded, the remaining
  calls run, exit 1, and nothing is replaced: `raw/<env>/` and
  `topology.yaml` stay as the last clean scan left them, and the incomplete
  scan is kept in `raw/.<env>.failed/` for reading. A failed scan must not
  cost the last good map, nor make `make check` report a fresh one. The same
  holds, with exit 1, for a scan in which `describe-vpcs` answered in no
  region, refused or not: it says nothing about the estate. The summary's
  first line starts with `OK` only when every call answered, `NOTE` with
  denied or skipped calls, `FAIL` with failed ones. A dependent
  call whose parent was not collected is `skipped`.
- **D8 The script builds the tree.** Each resource is placed by its own VPC
  id, or by its subnets or subnet group when it has none. Placement is
  mechanical, so it is code with tests. The script writes the environment's
  branch to `raw/<env>/topology.json` and renders `topology.yaml` from all
  branches present, with a small YAML writer of its own (no YAML in the
  standard library). Durable structure only: no instance state, no health, no
  counts of running things, no members of a scaling group.
- **D9 Nothing is dropped silently.** A resource in an answer that cannot be
  placed in a VPC is listed under the region as `outside_vpcs`; a container
  cluster always is, having no network of its own. Every VPC shows all four
  sections, empty when nothing was found. A subnet group lists apart, as
  `subnets_not_collected`, the members the subnet call did not return. A
  region in which `describe-vpcs` did not answer is marked
  `vpcs_listed: false`, so its empty `vpcs` is not read as a zero. Each
  environment's `meta` carries the collection time, the commands, and
  `not_covered`: denied calls, failed calls, skipped calls, and resource
  types the tagging API reports that the table does not describe. The
  tagging API sees only resources that carry or carried a tag, so that list
  is a lower bound; the file says so.
- **D10 A hand-written map is not overwritten.** The generated file starts
  with a marker line. If `topology.yaml` exists without it, the scan stops
  before any AWS call and names the file; the operator moves it.
- **D11 Header values in rule conditions are removed.** A load balancer rule
  matching on a request header commonly holds a shared secret. The scan
  keeps the header name and replaces the values before writing anything.
- **D12 `/map` owns one block of `semantics.md`.** The file is created from
  the template when absent. Later runs rewrite only what is between
  `<!-- /map candidates: begin -->` and `<!-- /map candidates: end -->`;
  everything outside is the operator's and stays byte-identical. The skill
  never edits `topology.yaml` or `raw/`.
- **D13 A candidate is two facts that disagree.** Classes: a name that says
  internal or private on something internet-facing or in a subnet routed to
  an internet gateway; an environment word in a name that differs from the
  environment or VPC it sits in; a name that says old, temporary or unused on
  something still wired in; a name that states a protocol or a port on rules
  that allow more; one name on different things. Each is an
  ASSUMPTION, cites the raw file, the resource's id and the field for both
  sides, and says what would confirm it. Promotion to FACT is the operator's edit, outside the
  block.

- **D14 A rescan is the same command.** `make scan` replaces the
  environment's branch whole, so there is no separate rescan. `make login`
  runs it once the session is open, for the environment it opened; `SCAN=0`
  skips it. A scan that fails or is refused (D10) is reported and does not
  change the result of `login`: the session is open either way. `make check`
  prints when each environment was last scanned, or that it never was, and
  does not fail on age.

## Expected result

```
$ make scan TARGET=northwind
northwind (agentic-ops-northwind), session 52m left, regions eu-west-1:
    OK    <N> calls: <N> ok, <N> denied, 0 failed
    OK    <N> VPCs in 1 region; <N> resources outside any VPC
    NOTE  <N> resource types seen by tagging are not mapped
    OK    source/northwind/map/topology.yaml written
$ echo $?
0
```

```yaml
# GENERATED by make scan. Do not edit: the next scan rewrites this file.
target: northwind
environments:
  default:
    meta:
      collected_at: "2026-05-14T09:00:00+00:00"
      sources: [...]
      not_covered: {denied, failed, skipped, unmapped_types, note}
    regions:
      eu-west-1:
        vpcs:
          vpc-0example:
            name: main
            cidrs: ["10.0.0.0/16"]
            default: false
            network: {...}
            compute: {...}
            routing: {...}
            data_stores: {...}
        outside_vpcs: []
```

```
$ make login TARGET=northwind
...
OK  session open until 10:00 (1h)
northwind (agentic-ops-northwind), session 1h left, regions eu-west-1:
    OK    <N> calls: <N> ok, <N> denied, 0 failed
    ...
$ make check TARGET=northwind
northwind (agentic-ops-northwind), session 58m left, regions eu-west-1:
    ...
    OK    map scanned 2m ago
```

`make login SCAN=0` opens the session and scans nothing. On a target never
scanned, `make check` prints `NOTE  no map yet: run make scan`.

Without a session: the `make check` message, exit 1, nothing changed.
With a hand-written `topology.yaml`: a message naming it, exit 1, no AWS call.

`/map northwind` then leaves `semantics.md` with the template sections and a
candidates block, changes nothing outside the block on a second run, and
closes out in the chat: files written, what was not covered, questions only
the operator can answer.

`make test` passes.
`grep -rn '/onboard' $(git ls-files) | grep -v '^specs/map/\|^tests/test_map_skill.py'`
returns nothing.

## Steps

1. `tools/aws-scan.py`: call table, collection, tree, YAML writer;
   `make scan`; `tests/test_aws_scan.py`.
1a. `tools/aws-role.py`: scan at the end of `login`, map age in `check`;
   tests in `tests/test_aws_role.py`.
2. `templates/map/semantics.md`.
3. `.claude/skills/map/SKILL.md`, `tests/test_map_skill.py`.
4. `CLAUDE.md`, `docs/install.md`, the `/onboard` mention in the earlier spec.
5. Live: operator runs `make login`; `make scan`, then `/map`, on a connected
   account; run both twice.
6. `/critic map`.
7. Commit the files under Affected and `specs/map/`.

## Rollback

`git revert` of the commit. Generated files live under `source/<target>/map/`
and are removed by hand: `raw/`, `topology.yaml`, and the candidates block
(or the whole `semantics.md` if `/map` created it and nobody edited it).

## Risks

- Tests stub the AWS CLI. They do not show that a real response has the shape
  the tree builder expects, or that the CLI paginated to the end; only step 5
  does.
- Placement by subnet misses what has neither a VPC id nor a subnet in its
  answer (a container service without its own network interface). It lands
  in `outside_vpcs`, visible but not placed.
- A value the role may return can still be sensitive (a tag, a description).
  D11 covers one known case, not the class. `raw/` stays outside the tree
  for that reason.
- The call table and the role drift apart when either changes; the D4 test
  catches a call the role does not allow, not a service the table lacks.
- The YAML writer is ours. A value it quotes wrongly yields a file that reads
  differently from `topology.json`; tests pin the quoting rules, and
  `topology.json` stays as the unambiguous copy.
- `login` gets slower by the length of a scan, and the operator sees scan
  output every day. If that turns out to be noise, the default flips to
  `SCAN=1` to opt in; the mechanism stays.
- Candidates are pattern matches on names, noisy on an estate with its own
  vocabulary. The block is regenerated, so noise does not accumulate, but a
  reader may take an ASSUMPTION for a finding.
- Skill text is not executable: that `/map` leaves the operator's sections
  alone is checked by the live run and the critic, not by `make test`.
