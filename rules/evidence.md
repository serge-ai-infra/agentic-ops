# Evidence contract

Applies to every report, map entry, runbook and investigation this harness
produces. It exists so that a second agent — or the same person in three months
— can check a claim without redoing the work.

## Five kinds of statement, and nothing else

Every statement is exactly one of these, and the kind is never omitted:

- **FACT** — carries its provenance inline: `file:line`, the command that
  produced it together with the relevant slice of output, or a query with its
  value. A fact without provenance is an assumption that lost its label.
- **OBSERVED** — something seen directly at a point in time (log lines, a
  metric, a status), with its source and the time of observation. It says
  what was seen, not why; the reason is a separate statement.
- **INTERPRETED** — what one or more observations are believed to mean. It
  names the statements it rests on and stays open to an alternative
  explanation; it is where a verifier looks first.
- **ASSUMPTION** — carries what would confirm or kill it. "Probably X" with no
  test attached is not usable by anyone downstream.
- **UNKNOWN** — carries who or what could answer it. An honest gap is a
  deliverable; a guess dressed as a finding is a defect.

Promoting an assumption to a fact without new evidence is the single most
damaging thing an agent can do here, because everything downstream inherits it
silently. If the evidence did not change, the label does not change.

## Liveness has a timestamp or it is not a claim

Anything about current state — healthy, running, reachable, empty, passing —
is only true as of an observation time, so it carries one. Without it, a reader
cannot tell a fresh check from a month-old one, and will assume whichever is
convenient.

Corollary: **volatile state never goes into a persistent file.** Health,
uptime, memory use, connection counts, queue depth and "all green" belong in an
investigation report dated to the moment they were taken, never in a map. A map
that carries them becomes wrong within hours and poisons trust in the parts of
it that were still correct.

## A result that looks complete is the default failure mode

An empty, small or plausible result is a claim about the **collection** until
it is shown to be a claim about the estate. The costly errors are not tools
that fail; they are tools that return something that reads as an answer.
Four families, each with the check that catches it:

- **Partial collection.** An output cap that drops the oldest lines without a
  marker, a repeated argument that keeps only the last value, a reader that
  loses the final record. *Check:* compare the count and the first and last
  timestamps with the source's own total.
- **Wrong key.** A filter on a field that is populated but not the one meant;
  a grouping finer or coarser than the thing being counted. *Check:* ask what
  the system emits one of, and filter and group by exactly that.
- **Configured is not effective.** A setting accepted, stored and reported
  healthy that the consumer ignores. *Check:* read the value back from what
  evaluates it, not from the file; if it causes a visible transition, find one.
- **A blind instrument.** A listing that excludes, by design, the objects in
  question, so a zero describes the instrument. *Check:* before a result is
  allowed to kill a hypothesis, say what it would return if the hypothesis
  were true and the instrument blind, and compare with an independent total.

The rule, before any number goes into a report: **state what it would look
like if the collection were wrong, and check that.** A zero, a near-zero and a
round total need this first. For logs it starts with the source: how long it
keeps data, and whether it covers the hosts and the window asked about.

The cheapest general check is **closure**: the parts must add up to an
independently measured whole. A decomposition that does not sum is a grouping
error, not a discovery.

## Reports

- Findings first, ordered by consequence, not by the order they were discovered.
- Each finding: what is wrong, the evidence, and the failure it causes or caused.
  A finding with no failure scenario is an observation — say so and move it down.
- Separate what was observed from what it is believed to mean. These get
  conflated under time pressure, and that is precisely when it costs the most.
- State what was **not** covered and why. A report that is silent about its own
  blind spots reads as exhaustive and is the main way an investigation misleads.
- A report proposes; it never applies. A fix is written as a proposal with
  its command and blast radius, and a human decides; see `aws-safety.md`.

## Verification

`CANNOT VERIFY` is a first-class verdict, expected to appear, and never a
failure of effort. The alternatives — guessing, or quietly dropping the item —
are both worse, and the second is undetectable.

A verifier that cannot find anything wrong says so plainly. Manufacturing a
finding to look diligent trains everyone to ignore the verifier.
