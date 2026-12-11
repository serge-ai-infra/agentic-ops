---
name: spec
description: Start a change with a spec and an acceptance checklist BEFORE any code. Use for a change to this harness (a tool, a skill, the IAM role) or a change proposed for a target's infrastructure code (a Terraform layer, a module, an import).
argument-hint: "[short task description] [--target <slug>]"
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Bash, Write, AskUserQuestion
---

You are writing a SPEC. In this mode **write no code, run no plan or apply**.
The output is exactly two files: a spec and an acceptance checklist.

Where they go:

- **Harness change** (no `--target`): `specs/<slug>/` in this repo. Tracked by
  git, so the no-identifiers rule in `CLAUDE.md` binds every line.
- **Target change** (`--target <slug>`): `source/<target>/specs/<slug>/`.
  Never inside the tree.

`<slug>` is kebab-case. `/critic <slug>` finds the spec by it.

## Step 1 — Understand

Task: `$ARGUMENTS` (empty: ask what we are doing).

Investigate before asking anything:

- Harness: the files the change touches, their tests, `CLAUDE.md`, the
  `rules/` they must satisfy, earlier `specs/*/` on the same area.
- Target: `source/targets.yaml` entry, `source/<target>/map/semantics.md`
  first, then `topology.yaml`, the target repo's layout and its documented
  wrapper. Live state read-only only (`describe/list/get`, `plan` through the
  wrapper), per `rules/aws-safety.md`.

Ask only what code, state and documents cannot answer.

## Step 2 — Clarify

At most 2–4 questions via AskUserQuestion, about what only the operator
decides: scope (what we do NOT do), environment of the first apply (non-prod
unless stated), acceptable downtime, create anew vs. import.

## Step 3 — Spec (`spec.md`)

- **Goal** — 1–2 sentences.
- **Non-goals** — what we deliberately leave out.
- **Affected** — files (harness) or directories, modules and state addresses (target).
- **Expected result** — harness: the behaviour change, as commands and their
  output. Target: per directory `N to add, M to change, K to destroy` and what
  is destroyed. This is a contract: a mismatch later = stop and investigate.
- **Steps** — atomic. Target: one directory per step, plan → apply → commit,
  destructive last; the operator runs every apply.
- **Rollback** — per step.
- **Risks** — including what tests or a plan will not show.

A spec ends in something checkable from outside — a passing command, a
resource in AWS, an empty plan — not in a document about future work.

## Step 4 — Acceptance checklist (`checklist.md`)

Fixed NOW. `/critic` checks against it without this conversation, so every
item is concrete and verifiable by a command or a line of the diff.

Harness:

- **Tests** — new or changed tests by name; `make test` passes.
- **Live** — exact commands and the expected output (e.g. `make check`).
- **Rules** — the specific items of `rules/*.md` that apply, not "all".
- **Invariants** — no target identifiers in the diff; `hooks/pre-commit` passes.
- **Docs** — README / skill text matches the new behaviour.

Target:

- **Plan** — expected counters per directory; the repeat plan after apply is empty.
- **Live** — `aws ...` read commands and the expected output after apply.
- **Rules** — applicable items of `rules/terraform.md` and `rules/aws-safety.md`.
- **Reproducibility** — a fresh clone + the wrapper's plan gives the same plan; no secrets in code.
- **Rollback** — written per step (not rehearsed).

## Step 5 — Sign-off

Show a short summary — goal, steps, expected result, contentious decisions —
and the paths to both files. Wait for a "yes". Write code only after it.
