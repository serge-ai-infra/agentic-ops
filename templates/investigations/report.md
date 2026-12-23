# <The consequence, not the mechanism; only what the FACTs show>

**Title rests on:** <FACT, with the findings it comes from. If any part of the
title is INTERPRETED or an ASSUMPTION, say which part.>

**Investigated:** <YYYY-MM-DD>, <HH:MM> to <HH:MM> UTC.
**Window:** <HH:MM> to <HH:MM> UTC, <YYYY-MM-DD>.
**Evidence:** `evidence/`, each file starting with the command that produced it.
**Scope:** `plan.md`.

<Every statement below carries one label: FACT (with its provenance inline),
OBSERVED (with when it was seen), INTERPRETED (resting on the statements it
names), ASSUMPTION (with what would confirm or kill it), UNKNOWN (with who or
what could answer it). See `rules/evidence.md`. Delete this paragraph.>

## Root cause

**UNKNOWN**, or the label of what it rests on. <Present even when it is not
established; say so then, and what is missing. Name the statements it rests on.>

## Findings

### 1. <What happened, stated as the consequence>

**FACT.** <A count or value> (`evidence/<file>`).
<An empty result is a finding only with its window: the first and last moment
the source actually holds, and whether the tool said "all of them" or
TRUNCATED.>

**INTERPRETED.** <What it means, and which statements it rests on.>

**Failure it causes.** <Label, then who or what breaks, and how. If it rests
on an ASSUMPTION, say so. Without this line it is an observation: move it
under the finding it supports.>

## Proposals

Nothing here has been done. FACT: the agent's roles allow no write
(`iam/readonly-role.yaml`, `iam/logs-role.yaml`).

1. **<Action>**: `<exact command or change>`. Blast radius (INTERPRETED, or
   FACT with its provenance): <what else is affected, for how long, and what
   is lost>. <Who would run it.>

## Proposed map changes

<What this investigation found about `map/semantics.md`: an entry it
contradicts, confirms with a date, or that is missing. The operator makes the
change; this report does not. If there is none, write "None: INTERPRETED,
no finding above contradicts, confirms or adds to an entry.">

- **<entry or name>** — <what the map says now>, the evidence shows <what>
  (FACT, `evidence/<file>`). Proposed: <the line to add, strike or date>.

## Not covered

- **<source or question>** — FACT: <why: from `plan.md`, or found unreachable
  during the run, with the call that showed it>. INTERPRETED: <what it would
  change in the conclusion.>

## Open questions

- <Question>? **UNKNOWN.** <Who or what can answer.>
- ~~<Answered question>?~~ Answered: FACT, <how, with provenance>.
- **Dropped** (FACT, <evidence>; or the label it rests on): <hypothesis>.
  <What exactly it rules out, and what it leaves open.>

*Not yet verified.*
