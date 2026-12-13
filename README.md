# agentic-ops

An investigation harness for infrastructure you did not build, driven from
Claude Code. The agent proposes **how** it intends to investigate, a human
approves the scope, the agent collects evidence read-only, and then a second,
independent agent tries to **refute** the conclusion before anyone acts on it.

Built for AWS and Terraform estates.

## Why

The expensive part of operating someone else's infrastructure is not fixing
things. It is knowing where to look, and knowing whether the explanation you
arrived at is true. An agent with shell access is very fast at the first and
dangerously confident at the second. A confidently wrong root cause is worse
than no answer, because it gets acted on.

So the harness is built around three boundaries:

- **Read-only by construction.** The agent reads what an investigation needs
  (structure, configuration, logs) and can neither write nor reach secrets.
  That is not a promise in a prompt; it is an IAM role, with a test that
  fails if a write or a secret read is no longer denied.
- **An approval gate in front of anything that writes.** Reads are
  pre-authorised so the gate stays meaningful; every state-changing action is
  a proposal a human accepts or rejects. An agent that has to ask about every
  `describe-*` call trains its operator to click through, which is worse than
  no gate at all.
- **An independent verifier.** A fresh agent that never saw the reasoning
  re-derives each claim from the raw evidence, and either finds an
  alternative explanation the evidence fails to exclude, or says why it
  cannot. Silence is not approval.

The same verifier gates changes to the harness itself: every change is a
written spec with an acceptance checklist, and is committed only after an
independent pass finds no FAIL.

## Status

This repository is being rebuilt in public from a private harness in daily
use, one piece at a time, each through the spec and verification loop above.

| Piece                                              | State     |
|----------------------------------------------------|-----------|
| Read-only AWS access (`make onboard / login / check / disconnect`) | here |
| `/spec` and `/critic` for changes to the harness   | here      |
| Log access for the role (CloudWatch Logs, load balancer logs) | next |
| Rules: AWS safety, evidence                        | here      |
| Rules: Terraform                                   | next      |
| `/map`: inventory and semantics of a target        | next      |
| `/investigate`: plan, evidence, report, and `/critic` on it | next |
| A fictional estate with a full worked investigation | next     |
| Pre-commit hook, CI                                | next      |

`specs/aws-readonly-access/` is the first change, kept as it went: four
verifications, of which the first three did not survive.

## Connect an account

macOS, from a fresh clone:

```
make onboard
```

It asks for a short project name (e.g. `northwind`) and, if the project spans
several accounts, an environment (`sandbox`, `prod`). Then it installs
Homebrew and the AWS CLI if missing, signs you in (an existing AWS CLI
profile, or `aws login` in the browser, no access keys), creates the role
`agentic-ops-readonly` from `iam/readonly-role.yaml` on "yes", and writes the
agent's profile `agentic-ops-<project>[-<env>]`. That profile holds no
credentials, only a `credential_process` that hands out the role's.

When the sign-in is root, which AWS never lets take a role, it creates a narrow
IAM user `agentic-ops-operator` (`iam/operator-user.yaml`) and signs you in as
it. Running `make onboard` again reconnects: each piece is checked, and you are
asked only about what is broken.

Daily:

```
make login TARGET=northwind DURATION=8h     # operator: 15m..12h
make check                                  # anyone, the agent included
make disconnect TARGET=northwind            # profiles, session, the role on "yes"
```

AWS gives a role taken from a console sign-in at most one hour. `make login`
opens a window instead: inside it the agent's profile renews the role hourly
without a browser; after it, every call fails with "run make login".

The role today covers the first stage, the map of an account. Log access
comes with `/investigate`.

| The role can                                              | The role cannot                                            |
|-----------------------------------------------------------|------------------------------------------------------------|
| describe EC2, VPC, load balancers, Auto Scaling, ECS, EKS | read S3 objects, secrets, SSM parameters, decrypt with KMS |
| describe RDS, ElastiCache; list buckets, queues, topics   | read log events (yet), task definitions, Lambda functions  |
| list DNS records, certificates, CloudFront, WAF, alarms   | read instance user data, password data, console output     |
| list log groups, stacks, tagged resources                 | start sessions, run commands, write anything               |

## Layout

| Path                | What                                                          |
|---------------------|---------------------------------------------------------------|
| `CLAUDE.md`         | the agent's contract, loaded by Claude Code                   |
| `rules/`            | portable norms: AWS safety, evidence                          |
| `.claude/skills/`   | `/spec`, `/critic`                                            |
| `tools/aws-role.py` | `make onboard / login / check / disconnect`                   |
| `iam/`              | the read-only role and the operator user (CloudFormation)     |
| `tests/`            | stdlib `unittest`, `make test`                                |
| `specs/`            | one directory per harness change: spec, checklist, verifications |
| `source/`           | per-target data: a symlink outside the repo, never committed  |

The split matters: everything in the tree is generic; everything that
describes a real estate (topology, semantics, past investigations) lives under
`source/` and stays private by construction rather than by remembering to
redact.

Python 3.9+, standard library only: a tool reached for during an incident
should not be able to fail on dependency resolution.

## License

MIT, see `LICENSE`.
