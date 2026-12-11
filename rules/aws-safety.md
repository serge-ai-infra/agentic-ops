# Operating rules — AWS and infrastructure

The behavioural contract. Read by every skill, on every run.

## Read-only by default

Investigation is a read-only activity. Reads that describe, list, get, show,
tail or query are pre-authorised and need no approval — the gate has to stay
rare to stay meaningful.

Everything that changes state is a **proposal**, not an action: write it into
the report, name the command, name the expected effect and the blast radius, and
stop. A human decides. This holds even when the change is obviously correct,
trivially reversible, or the operator has already approved a similar one — that
approval covered that change, not the next one.

If continuing the investigation genuinely requires a write, that is a finding.
Stop and report it as a blocker rather than working around it.

## Production is a different category

Not "the same rules, more care" — a different category:

- Never apply to production without a plan a human has read in this session.
- Never use auto-approve against production, including via a wrapper that hides
  it. If the project's own tooling auto-approves production, say so as a finding.
- A change touching a database or a load balancer requires a verified recovery
  point beforehand, not the belief that one exists.
- Announce expected downtime before, not after.

## Terraform

- Run it only the way the target project documents (its `make` target or
  wrapper), never a bare invocation. Bare invocations resolve variables to their
  defaults and produce a plan describing an environment nobody is targeting —
  which reads as catastrophic drift and burns an hour before anyone notices.
- Confirm which state the working directory is initialised against before
  planning. Nothing warns you when a plan is computed against the wrong
  environment's state.
- Treat `plan` and `apply` as separately invoked steps. A single command that
  does both has no decision point in it.
- Never break a state lock without first checking for a live process holding it.
- A plan that destroys or replaces anything in production stops the run. Report
  it; do not apply it.

## Evidence, not narrative

Collect the raw output and quote it. Do not paraphrase a log line into a
conclusion and then reason from the paraphrase — the reasoning inherits the
paraphrase's errors and the original is gone. Full contract in `evidence.md`.

## Declare the budget before spending it

The investigation plan states which sources will be touched, roughly how much
work that is, and what will deliberately not be looked at. Fanning out across
every available source "to be safe" is how an investigation costs more than the
incident. If the plan needs to grow mid-run, say so and get agreement.

## Nothing target-specific leaves the target

Identifiers — account IDs, hostnames, domains, ARNs, instance IDs, IPs,
resource names, ticket keys, personal names — belong under `source/`, never in
`rules/`, `skills/`, `templates/` or `examples/`. This repository is public.

Generalise the rule, discard the instance: "never apply a database parameter
change immediately in production" is portable and publishable; the incident that
taught it is not.

Two things are easy to miss. First, the identifier does not have to be a name:
a resource naming scheme, a secret path with one segment swapped, an alert rule
title, a Terraform variable, an incident slug and a date will reconstruct an
estate for anyone who has seen it. Redacting the company name and keeping the
rest is not anonymisation. Second, this applies to commit messages and to
findings about the target's own security posture — "found an exposed credential
in their repository" is exactly the sentence that must never appear here.

The one exception is invented data: `examples/` carries a fictional estate,
because a harness whose output cannot be read by anyone without access to a
real one is not reviewable. Everything there is made up and every file says so
in its first lines. The test is not "does this look like an identifier" but
"could this identify anyone" — invented values cannot, provided they are not
a thin recolouring of a real incident, and provided nothing about their shape
(a secret path, a naming convention) is copied from one.
