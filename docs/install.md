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
make login TARGET=northwind LOGS=1          # operator: the same, with the chosen logs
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

## Investigate

In Claude Code, `/investigate northwind <symptom>`, or with the ticket's text
pasted after it. The agent reads the map and earlier investigations, then
proposes a plan: the question in its own words, the sources, what it will not
look at, and how much it will read. It reads no log until you say yes, and asks
again if it needs more.

```
source/northwind/investigations/<date>-<slug>/
  plan.md            what you agreed to, with the time of each yes
  evidence/          derived tables, each starting with its command
  report.md          every statement labelled; proposals, never actions
```

Raw logs stay in `source/northwind/logs/`. The report proposes changes to
`semantics.md`; you make them. A report is not to be acted on until you type
`/critic <directory>`, which writes `verification.md` next to it. Only you can
start the critic.

It reads what this harness reaches: the map, describe calls, the load balancer
logs and log groups you chose. A tracker, a database, logs on an instance and
Logs Insights are not reachable; the report says so under "Not covered".

## What the role can see

This is `agentic-ops-readonly`, the role every session gets. It never reads
logs; that is a second role, described below.

| The role can                                              | The role cannot                                            |
|-----------------------------------------------------------|------------------------------------------------------------|
| describe EC2, VPC, load balancers, Auto Scaling, ECS, EKS | read S3 objects, secrets, SSM parameters, decrypt with KMS |
| describe RDS, ElastiCache; list buckets, queues, topics   | read log events, task definitions, Lambda functions        |
| list DNS records, certificates, CloudFront, WAF, alarms   | read instance user data, password data, console output     |
| list log groups, stacks, tagged resources                 | start sessions, run commands, write anything               |

## Logs

Log access is off until you turn it on:

```
make login TARGET=northwind                 # the list is read through the first role
make logs  TARGET=northwind                 # choose the sources; creates the second role on "yes"
make login TARGET=northwind LOGS=1          # open them, until the same deadline
```

`make logs` lists the access logs of your Application Load Balancers and the
CloudWatch log groups, and you pick by number. It shows the exact resources and
creates the role `agentic-ops-logs` from `iam/logs-role.yaml`. The role reads
those and is explicitly denied everything else, so a broader policy attached
later adds nothing. For a load balancer it reaches only the path where AWS
writes its logs, not the rest of the bucket; another load balancer that logs to
the same path is readable too.

A login without `LOGS=1` closes the logs for an agent that keeps its
contract: it stops handing out the role's keys. Keys already handed out stay
valid until AWS expires them, up to an hour later. Run `make logs` again to change the
choice; choosing `none` deletes the role, or, when another connection to the
same account still has sources, narrows it to theirs. `make check` tries each source, and
tries sources you did not choose to see that they are refused. Connections to
the same AWS account share the role, so it holds what all of them chose.

Before you turn it on:

- **What the agent reads is sent to the model provider.** Logs can hold
  personal data, and sometimes secrets an application printed. The role limits
  which logs are read, not what is in them.
- **Downloaded logs stay on this machine,** in `source/<target>/logs/`,
  outside git, readable by you only. `make check` says how much is there;
  nothing deletes it for you, but `make disconnect` and choosing `none` offer
  to. `tools/alb-logs.py` hides query strings when it prints; the files keep
  them.
- **Not readable:** logs encrypted with your own KMS key, Logs Insights, logs
  that exist only on an instance.

The agent reads them with two tools:

```
tools/alb-logs.py fetch --target northwind --date 2026-05-14
tools/alb-logs.py query --dir <printed by fetch> --elb-status 502 --count-by target,target_status
tools/cloudwatch-logs.py filter --target northwind --group /northwind/api --start 2h --pattern ERROR
```

`fetch` counts the day first and stops above 500 MB. Both say `TRUNCATED` when
they show less than they found.

## Limits

- The session window stops an agent that follows its contract, not an attacker
  already on your machine: the operator's own profiles are still there.
- The same holds for logs. The session's end is kept in a file under
  `source/`, which the agent's user can write, and your sign-in is what renews
  it. What IAM enforces is which logs can be read, not until when. To end log
  access for certain, choose `none` in `make logs` for every connection to the
  account: the role is deleted when the last one does. Until then it reads
  what the others chose.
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
| `.claude/skills/`   | `/spec`, `/critic`, `/map`, `/investigate`                    |
| `tools/aws-role.py` | `make onboard / login / logs / check / disconnect`            |
| `tools/aws-scan.py` | `make scan`: a connected account's VPCs into the map          |
| `tools/*-logs.py`   | read the logs you chose: load balancer and CloudWatch         |
| `templates/`        | skeletons the skills fill in: map, investigation plan, report |
| `hooks/`            | `pre-commit`, turned on by `make hooks`                       |
| `iam/`              | the read-only role, the logs role, the operator user          |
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
