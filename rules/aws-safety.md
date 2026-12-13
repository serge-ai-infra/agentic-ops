# Operating rules — AWS and infrastructure

The behavioural contract. Read before any work on an estate.

## Reads are free, writes are proposals

Reads that describe, list, get, show, tail or query need no approval: a gate
that asks about every read trains its operator to click through.

Anything that changes state is a **proposal**: the command, its expected
effect and its blast radius, written down; then stop. A human decides, every
time. An approval covers that change, not the next similar one.

If the work cannot go on without a write, that is a finding: report it as a
blocker, do not work around it.

## Production is a different category

- No apply without a plan a human has read in this session.
- No auto-approve, including one hidden in a wrapper; a project's tooling
  that auto-approves production is itself a finding.
- A change to a database or a load balancer needs a verified recovery point
  first, not the belief that one exists.
- Expected downtime is announced before, not after.

## Terraform

- Only through the project's documented wrapper. A bare invocation falls back
  to default variables and plans an environment nobody targets.
- Confirm which state the directory is initialised against before planning.
- `plan` and `apply` are separate steps; one command doing both has no
  decision point.
- Never break a state lock without checking for a live process holding it.
- A plan that destroys or replaces anything in production stops the run.

## Evidence and budget

Quote raw output; never reason from a paraphrase. Full contract in
`evidence.md`.

The plan names the sources it will touch, the rough cost, and what it will
not look at. Growing the plan mid-run needs agreement.

## Nothing target-specific in the tree

Account IDs, hostnames, domains, ARNs, instance IDs, IPs, resource names,
ticket keys and personal names belong under `source/`. This repository is
public. Generalise the rule, discard the incident.

An identifier need not be a name: a naming scheme, a path with one segment
changed, an alert title, a variable name, a slug and a date reconstruct an
estate for anyone who has seen it. The same holds for commit messages and for
findings about a target's security posture.

The test is whether a line could identify anyone. Placeholders and invented
values cannot, unless they are a thin recolouring of a real incident: new
names on a real story still tell it. A fictional estate lives in `examples/`
and says so in each file's first lines.
