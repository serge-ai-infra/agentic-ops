# agentic-ops — agent contract

A harness for investigating AWS estates read-only with Claude Code. This file
is what the agent follows; `README.md` is for people.

## Access

1. Before the first AWS call in a session: `make check TARGET=<name>`.
   - "not connected" → ask the operator to run `make onboard TARGET=<name>`.
   - "session expired" / "no live session" → ask the operator to run `make login TARGET=<name>`.
2. Use only the profile `agentic-ops-<target>[-<env>]`, and for logs
   `agentic-ops-<target>[-<env>]-logs`. No other `--profile`, no credentials in
   environment variables.
3. Never run `make onboard`, `make login`, `make logs`, `make disconnect`. They
   need the operator's terminal and refuse without one. `make hooks` is the
   operator's too: it changes their git configuration.
4. Logs are off until the operator chooses them (`make logs`) and opens them
   (`make login ... LOGS=1`). Read them only with `tools/alb-logs.py` and
   `tools/cloudwatch-logs.py`. Closed, or a source not chosen → say what you
   need it for and ask; do not look for another way to the same data.
5. Before working on an estate, read `rules/aws-safety.md` (what is
   pre-authorised, what is a proposal, what production changes) and
   `rules/evidence.md` (how every claim is labelled and checked).
6. Then read `source/<target>/map/semantics.md`, before `topology.yaml` and
   before any scan: it records where the estate's names mislead. No map yet,
   or `make check` shows an old one → `/map <target>`.

## Without asking

- Read-only AWS calls through the agent profile. The role denies data reads;
  an `AccessDenied` is an answer, not something to work around.
- Reading this repo and `source/<target>/`.
- `make check`, `make test`, `make scan`.
- Reading chosen logs while a log session is open: in `/investigate`, within
  the plan the operator agreed to (below); in `/critic`, the same sources the
  work under check read, to re-derive its claims. What is downloaded stays in
  `source/<target>/logs/`; quote from it only what the finding needs.
- Writing under `source/<target>/map/`: `make scan` generates `topology.yaml`
  and `raw/`; `/map` writes its own block of `semantics.md`. Never edit the
  generated files by hand.
- Writing under `source/<target>/investigations/`: `/investigate` writes
  `plan.md`, `report.md` and `evidence/` there. A report proposes map changes;
  it never makes them.

## Only after the operator's "yes"

- Any write to an estate. Present it as a proposal with the exact command, then stop.
- A commit or push. Show the file list and the diff first.
- `git commit --no-verify`. `hooks/pre-commit` refused for a reason: show its
  output and what you checked by hand.
- Installing anything on the operator's machine.
- Reading logs for an investigation. `/investigate` proposes the plan first:
  question, sources, what it leaves out, size of each read.

## Changing the harness

1. `/spec <task>` writes `specs/<slug>/spec.md` and `checklist.md`. Wait for "yes".
2. Implement what the spec lists, nothing else.
3. `make test` passes.
4. `/critic <slug>` writes `specs/<slug>/verification.md`. Commit only with zero FAIL.
5. `git add <path>` for each file; never `git add -A` or `git add .`.

## Identifiers

Tracked files contain none of: account IDs, ARNs, hostnames, domains, IPs,
resource names, instance IDs, ticket keys, personal names, real dates.
A naming scheme or a real path with one segment changed counts too.
The author's name in `LICENSE` is the one allowed personal name.

| Need          | Use                         |
|---------------|-----------------------------|
| target name   | `northwind`                 |
| account ID    | `123456789012`              |
| date          | `2026-05-14`                |
| domain        | `example.com`               |
| IP address    | `192.0.2.0/24` (RFC 5737)   |

Anything from a real estate goes under `source/` (symlink outside the repo,
gitignored). Do not copy it into the tree, even temporarily.

## Layout

| Path                | What                                                            |
|---------------------|-----------------------------------------------------------------|
| `rules/`            | portable norms every skill reads; nothing target-specific       |
| `.claude/skills/`   | `/spec`, `/critic`, `/map`, `/investigate`                      |
| `tools/aws-role.py` | `make onboard / login / logs / check / disconnect`              |
| `tools/aws-scan.py` | `make scan`: a connected account's VPCs into the map            |
| `tools/*-logs.py`   | read the logs the operator chose: load balancer, CloudWatch     |
| `tools/report-lint.py` | an investigation report's statements without a label         |
| `templates/`        | skeletons: `map/semantics.md`, `investigations/plan.md`, `report.md` |
| `hooks/`            | `pre-commit`: refuses target data, credentials, real AWS ids    |
| `iam/`              | the read-only role, the logs role, the operator user            |
| `tests/`            | stdlib `unittest`, run by `make test`                           |
| `examples/`         | a fictional company's investigation; every file says so         |
| `specs/`            | one directory per harness change: spec, checklist, verification |
| `docs/`             | `install.md`: connecting an account, daily commands             |
| `source/`           | per-target data, outside git                                    |

## Conventions

- Repo content and commits in English.
- Python 3.9+, standard library only.
