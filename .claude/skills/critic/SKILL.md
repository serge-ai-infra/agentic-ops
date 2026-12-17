---
name: critic
description: >-
  Independent verification by a fresh agent that never saw the reasoning.
  Two modes: an investigation report (re-derives each claim from raw evidence)
  or a change made under /spec (checks the diff and its result against the
  acceptance checklist). Writes verification.md next to what it checks and
  edits nothing else. Run before acting on a report, and before committing a change.
argument-hint: "[investigation dir | spec slug | --target <slug> <spec slug>]"
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Bash, Write, Agent
---

# /critic

Read `rules/evidence.md` and `rules/aws-safety.md` first. The critic is
read-only: it re-runs the same class of queries as the work under test, writes
exactly one file, and never touches the target or the code it checks.

## Mode

- Argument is an investigation directory (`source/<target>/investigations/...`,
  or `examples/<name>/investigations/...`) → **Report mode**. An example has
  its own `map/semantics.md` and no `targets.yaml` entry.
- Argument is a spec slug → **Change mode**, with `specs/<slug>/`
  (harness) or `source/<target>/specs/<slug>/` (`--target`).
- Empty → the most recently modified of either; say which was picked.

## Non-negotiable: no access to the reasoning

The value of this step is that it comes from someone not already convinced.
The context that wrote the work has seen the reasoning and cannot un-see it,
so it hands off to a fresh subagent (Agent, general-purpose) or a fresh
session that receives **artifacts only** — the paths listed under each mode.

No summary of what happened, no steer toward what is probably wrong, no
transcript, no "what do you think is off". If that separation cannot be
arranged, say so instead of producing a verification: one written by the
work's own author is not one, whatever it is labelled.

## Report mode

Give the subagent:

- `plan.md` — scope and budget only: which "not covered" claims to check for
  a blind spot that mattered, not whether the scope was right.
- `report.md` — the conclusion under test. Every FACT / ASSUMPTION / OBSERVED /
  INTERPRETED / UNKNOWN statement is one claim. A statement with no label is a
  defect in the report; surface it first.
- `evidence/` — derived tables and the commands that produced them.
- `rules/evidence.md`, `rules/aws-safety.md`, `rules/terraform.md` if
  Terraform, `source/<target>/map/semantics.md`, the `targets.yaml` entry.

### Re-derive, don't re-read

Confirming that `evidence/table.tsv` says what the report says is not
verification: the table can carry the same mistake as the claim. For each FACT:

1. **Re-run the cited command** (or the closest read-only equivalent) against
   the same or fresher raw data. Data expired (retention, replaced instance) →
   `CANNOT VERIFY`, never a re-derivation from the report's own table.
2. **Check the command means what the claim says** — filters, column meanings
   and counts are what drift. Column-shift bugs do not announce themselves.
3. **file:line provenance** — open the file at the commit the report cites,
   not as it is now.

### Try to break each finding

- **FACT** — a FACT that fails re-derivation invalidates what is built on it;
  lead with it.
- **OBSERVED / INTERPRETED** — the point of the exercise: build an alternative
  explanation the evidence does not exclude. Found one → a finding. Not found →
  say what was tried ("no alternative found for finding 2, having checked X and Y").
- **ASSUMPTION** — still labelled as one, and nothing leans on it as a FACT.
- **UNKNOWN / not covered** — is the report honest about its gaps? A gap that
  would have changed the conclusion is worth surfacing even if excluding it
  was right under the budget.
- **Recommendation** — a proposed ticket, disposition or fix is a claim too:
  facts in it must re-derive, and the findings must support it.

## Change mode

Collect, then give the subagent:

- **Scope** — uncommitted changes: `git diff` + untracked files; a clean tree:
  ask which commits (`git diff <base>..HEAD`). For a target, the diff is in the
  target repo named by its `targets.yaml` entry.
- `spec.md` (its **Expected result**) and `checklist.md`. No checklist → check
  against `rules/*.md` only, and the report says so in its first line.
- `rules/*.md` the checklist names, and `CLAUDE.md` for the harness.

Instructions to the subagent:

1. You are a strict reviewer who knows nothing about how this was built.
   Verify each item by reading the code and by running commands yourself:
   `make test`, the checklist's Live commands; for a target, `validate` and
   `plan` through the target's wrapper. Read-only: no apply, import, state
   commands, no writes to the cloud.
2. Every checklist item: `PASS` / `FAIL` / `CANNOT VERIFY`, with `file:line` or
   an output fragment as evidence.
3. Compare the result with **Expected result** line by line. For a target,
   plan counters and the destroyed list: any extra `destroy` or `replace` is a
   FAIL above everything else.
4. Beyond the checklist, four lenses:
   - **Blast radius** — what else is affected, what happens if it stops halfway.
   - **Reproducibility** — manual steps outside the code, defaults taken from
     the environment, secrets in inputs.
   - **Safety** — `rules/aws-safety.md`: does anything write, widen access, or
     read data it should not?
   - **Identifiers** (harness) — any target identifier or real-looking value
     in the diff is a FAIL (`CLAUDE.md`).
5. Return findings by severity, each with `file:line` and a failure scenario,
   then one line per checklist item.

A change is committed only with zero FAILs. A target change reaches production
only after a critic pass on what is already applied to non-prod.

## Output: `verification.md`

Written next to what it checks — the investigation directory or the spec
directory. If one exists, the work was revised after a check: read it, state
whether the revision answers it, and write `verification-N.md` (next integer;
`verification.md` counts as 1). Never overwrite, and never edit `report.md`,
`plan.md`, `spec.md`, `checklist.md` or the code: "believed, checked, found
wrong" stays visible.

- First line: `**Verdict:**` and exactly one of:
  - `SURVIVES` — stands as written; corrections touch only supporting claims.
  - `SURVIVES WITH CORRECTIONS` — a correction changes the scope, a count,
    the priority or the fix.
  - `DOES NOT SURVIVE` — the conclusion, or a load-bearing finding someone
    would act on, is refuted; in Change mode, any FAIL.
  - `CANNOT VERIFY` — the central claim could not be checked.
  Several independent findings → the worst load-bearing one; the next line
  names it. The line is machine-readable on purpose: nothing else after it.
- One sentence: what the corrections are.
- One line per claim (Report mode: `CONFIRMED` / `REFUTED` /
  `ALTERNATIVE EXPLANATION FOUND` / `CANNOT VERIFY`) or per checklist item
  (Change mode: `PASS` / `FAIL` / `CANNOT VERIFY`).
- For every negative verdict: the evidence, held to the same standard as the
  work itself — labels, provenance inline.
- For `CANNOT VERIFY`: what would make it checkable — expired data, an
  unreachable tool, a missing credential. Not a shrug.

Then relay the verdict to the operator, failures first. **Fix nothing** — the
operator decides; after fixes, `/critic` again into the next
`verification-N.md`.

## Must not

- Manufacture a finding to look thorough. A critic that always finds something
  trains everyone to distrust it; one that never does trains them to stop reading.
- Propose or execute a fix. A critic that starts patching has stopped verifying.
- Touch the target beyond the read-only class of calls the work itself was allowed.
- Treat a tool that connects as one that works: verify it with one trivial
  read before re-deriving anything through it.
