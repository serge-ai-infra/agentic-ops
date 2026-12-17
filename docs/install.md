# Install and use

## Requirements

- macOS. `make onboard` refuses to run elsewhere.
- Python 3.9 or later. Standard library only, nothing to install.
- Claude Code, for the agent itself.
- An AWS sign-in that may create an IAM role. Without one, `make onboard`
  prints the command for the account's admin to run.

Homebrew and the AWS CLI are installed on "yes" if they are missing.

## Connect an account

```
git clone https://github.com/serge-ai-infra/agentic-ops.git && cd agentic-ops
make hooks
make onboard
```

`make hooks` turns on `hooks/pre-commit` for this clone; git does not do that
on its own, and `make check` reminds you while it is off. See
[Before a commit](#before-a-commit).

`make onboard` asks for a short project name (e.g. `northwind`) and, if the
project spans several accounts, an environment (`sandbox`, `prod`). Then it
installs Homebrew and the AWS CLI if missing, signs you in (an existing AWS CLI
profile, or `aws login` in the browser, no access keys), creates the role
`agentic-ops-readonly` from `iam/readonly-role.yaml` on "yes", and writes the
agent's profile `agentic-ops-<project>[-<env>]`. That profile holds no
credentials, only a `credential_process` that hands out the role's.

When the sign-in is root, which AWS never lets take a role, it creates a narrow
IAM user `agentic-ops-operator` (`iam/operator-user.yaml`) and signs you in as
it. Running `make onboard` again reconnects: each piece is checked, and you are
asked only about what is broken.

## Every day

```
make login TARGET=northwind DURATION=8h     # operator: 15m..12h; then scans
make check                                  # anyone, the agent included
make scan TARGET=northwind                  # anyone: rescan the account's VPCs
make disconnect TARGET=northwind            # profiles, session, the role on "yes"
```

AWS gives a role taken from a console sign-in at most one hour. `make login`
opens a window instead: inside it the agent's profile renews the role hourly
without a browser; after it, every call fails with "run make login".

Then start `claude` in this directory. It reads `CLAUDE.md`, runs `make check`
first, and works only through the agent's profile.

## The map

`make login` ends with a scan of the environment it opened; `SCAN=0` skips
it. `make scan` is the same scan on demand, and `make check` says when each
environment was last scanned.

```
source/northwind/map/
  topology.yaml      generated: environment -> region -> VPC -> what lives in it
  semantics.md       yours: what names really mean; /map owns one block
  raw/<env>/         the answers of the last scan, with manifest.json
```

The scan maps what is attached to a VPC: subnets, routes, gateways, endpoints,
peering, security groups, instances, scaling groups, container services,
Kubernetes clusters, load balancers with their rules, target groups,
databases, caches and their subnet groups. It keeps structure and leaves out
state, and lists what it did not cover. A VPC's sections hold only these
kinds. Some of what the scan never collects there (functions, network
interfaces, network ACLs) is named under `not_covered` as
`kinds_not_collected`; that list is not complete. A region whose calls were
denied or skipped lists them as `not_answered`: what they feed is missing
there, not absent.

A `topology.yaml` you wrote by hand is never overwritten: the scan stops and
names it. A scan in which a call failed, or which could not list VPCs at all,
replaces nothing either: the last clean map stays, and the incomplete one is
kept in `raw/.<env>.failed/`.

In Claude Code, `/map northwind` runs the scan and fills the candidates block
of `semantics.md`: names that disagree with what the API shows, each an
assumption for you to confirm or drop.

## What the role can see

The role today covers the first stage, the map of an account. Log access
comes with `/investigate`.

| The role can                                              | The role cannot                                            |
|-----------------------------------------------------------|------------------------------------------------------------|
| describe EC2, VPC, load balancers, Auto Scaling, ECS, EKS | read S3 objects, secrets, SSM parameters, decrypt with KMS |
| describe RDS, ElastiCache; list buckets, queues, topics   | read log events (yet), task definitions, Lambda functions  |
| list DNS records, certificates, CloudFront, WAF, alarms   | read instance user data, password data, console output     |
| list log groups, stacks, tagged resources                 | start sessions, run commands, write anything               |

## Limits

- The session window stops an agent that follows its contract, not an attacker
  already on your machine: the operator's own profiles are still there.
- The agent's profile stores the absolute path of this clone. If you move it,
  run `make onboard` again.

## Before a commit

`hooks/pre-commit` refuses a commit that stages:

- anything under `source/`, `cache/`, `evidence/` or `workdir/`, an archive,
  dump, database or key file, a `.env` file, a private key by its usual name;
- a credential in one of the forms it knows: an AWS access key, secret key or
  session token, a private key block, a GitHub, GitLab or Grafana token, a
  JWT;
- an AWS identifier that looks real: a 12-digit number other than
  `123456789012` or one digit repeated (also written in groups of four), an
  ARN carrying one, a resource id of real length, or the account id of a
  project you have connected.

It judges added lines only and lists every finding with its file and line.
`hooks/pre-commit --all` applies the same rules to every tracked file. A line
with escapes in it (JSON, percent-encoding, terminal colours) is read both as
written and unescaped; base64 and compressed content is not read.

It does not read hostnames, domains, names of people or resources, addresses
or dates, and it knows only the forms listed above: a secret in another
format, or a document it cannot read as text, passes. A clean run is not proof
that a diff is clean. It runs on `git commit` only, not on a merge or a pull.
Per-project data stays under `source/`; the hook catches the slip, not the
sentence. For a false positive, check by hand and commit with `--no-verify`.

## Layout

| Path                | What                                                          |
|---------------------|---------------------------------------------------------------|
| `CLAUDE.md`         | the agent's contract, loaded by Claude Code                   |
| `rules/`            | portable norms: AWS safety, evidence                          |
| `.claude/skills/`   | `/spec`, `/critic`, `/map`                                    |
| `tools/aws-role.py` | `make onboard / login / check / disconnect`                   |
| `tools/aws-scan.py` | `make scan`: a connected account's VPCs into the map          |
| `templates/`        | skeletons the skills fill in: `map/semantics.md`              |
| `hooks/`            | `pre-commit`, turned on by `make hooks`                       |
| `iam/`              | the read-only role and the operator user (CloudFormation)     |
| `tests/`            | stdlib `unittest`, `make test`                                |
| `specs/`            | one directory per harness change: spec, checklist, verifications |
| `docs/`             | this page                                                     |
| `source/`           | per-target data: a symlink outside the repo, never committed  |

The split matters: everything in the tree is generic; everything that
describes a real estate (topology, semantics, past investigations) lives under
`source/` and stays private by construction rather than by remembering to
redact.

Python 3.9+, standard library only: a tool reached for during an incident
should not be able to fail on dependency resolution.
