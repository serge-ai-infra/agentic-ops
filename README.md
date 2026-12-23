# agentic-ops

Let Claude Code investigate AWS infrastructure you did not build: read-only by
IAM role, not by prompt, with a second agent that tries to break every
conclusion before anyone acts on it.

![License: MIT](https://img.shields.io/badge/license-MIT-blue)
![Python 3.9+, standard library only](https://img.shields.io/badge/python-3.9%2B%20stdlib%20only-3776ab)
![No MCP server](https://img.shields.io/badge/MCP%20server-none-lightgrey)

The agent is Claude Code, off the shelf. This repository is the harness around
it: the access it gets, the rules it reads, and the check its work has to pass.

## The problem

With infrastructure you did not build, the fix is rarely the expensive part.
Knowing where to look is, and so is knowing whether the explanation you arrived
at is true. An agent with shell access is very fast at the first and dangerously
confident at the second. A confidently wrong root cause is worse than no answer,
because it gets acted on.

## What this does about it

- **Read-only by construction.** The agent gets an IAM role that can describe
  infrastructure and is explicitly denied secrets. Tests fail if that changes.
- **Logs are off until you turn them on.** A second role reads only the log
  sources you named. The agent gets it in sessions where you ask for it; that
  part rests on its contract, not on AWS (see the install guide's Limits).
- **No keys, no MCP server.** Nothing extra to install, update or trust with a
  token.
- **Access that ends.** The operator opens a session of 15 minutes to 12 hours.
  An agent that keeps its contract cannot extend it; AWS does not enforce the
  deadline (see the install guide's Limits).
- **Writes are proposals.** The agent writes down the command and its blast
  radius; a human decides.
- **Investigations with a plan.** `/investigate` proposes the question,
  sources and size of each read, and reads logs only after your yes; like the
  session deadline, that rests on the agent's contract, not on AWS. Every
  statement in its report carries a label: fact, observation, interpretation,
  assumption or unknown. Before handing a report over, the agent
  runs a script that lists every paragraph without one; whether a sentence
  is covered, or its label is right, is the critic's to check. No live report
  has yet come through the critic without an unlabelled statement.
- **An independent critic.** A fresh agent gets the artifacts, not the
  reasoning, and re-derives each claim.

## How it works

```mermaid
flowchart LR
    op([Operator]) -->|make onboard, once| role[IAM role<br/>describe / list only]
    op -.->|make logs, optional| logs[second IAM role<br/>named logs only]
    logs -.-> profile
    op -->|make login, daily| window[session window<br/>15m to 12h]
    window --> profile[agent profile<br/>no stored keys]
    role --> profile
    profile --> agent[Claude Code]
    rules[rules/] --> agent
    agent -->|reads| aws[(AWS account)]
    agent -->|/investigate: plan, yes, evidence| report[report<br/>under source/]
    report -->|artifacts, not reasoning| critic["/critic<br/>fresh agent"]
    agent -->|any write| proposal[proposal] --> op
    critic -->|verdict| op
```

## Example: what the critic is for

The first thing it checked was this project's own AWS role. The role was meant
to be read-only with no access to secrets, and every test passed.

The critic found a way around it. Startup scripts of EC2 servers often contain
passwords, and the role could still read those scripts through a few AWS calls
the tests did not cover. Those calls are now denied, and tests cover them.

It took four rounds before the critic had no objections left to block the
change. [All four reports](specs/aws-readonly-access/) are in the repository.

For a whole investigation, from ticket to verdict, read
[the example](examples/README.md). The company is fictional; the critic's run
is real.

## Release plan

| Release  | What it adds                                                            |
|----------|-------------------------------------------------------------------------|
| **v0.1** | Read-only AWS access, safety and evidence rules, `/spec` and `/critic`  |
| **v0.2** | `/map`: what is in an account's VPCs, and which names mislead           |
| **v0.3** | A complete example investigation on a fictional company                 |
| **v0.4** | Log access and `/investigate`: plan, evidence, report, critic           |

## Install

macOS, one command after cloning: [docs/install.md](docs/install.md).

## License

MIT
