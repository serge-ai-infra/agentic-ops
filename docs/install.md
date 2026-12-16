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

## Every day

```
make login TARGET=northwind DURATION=8h     # operator: 15m..12h
make check                                  # anyone, the agent included
make disconnect TARGET=northwind            # profiles, session, the role on "yes"
```

AWS gives a role taken from a console sign-in at most one hour. `make login`
opens a window instead: inside it the agent's profile renews the role hourly
without a browser; after it, every call fails with "run make login".

Then start `claude` in this directory. It reads `CLAUDE.md`, runs `make check`
first, and works only through the agent's profile.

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
| `docs/`             | this page                                                     |
| `source/`           | per-target data: a symlink outside the repo, never committed  |

The split matters: everything in the tree is generic; everything that
describes a real estate (topology, semantics, past investigations) lives under
`source/` and stays private by construction rather than by remembering to
redact.

Python 3.9+, standard library only: a tool reached for during an incident
should not be able to fail on dependency resolution.
