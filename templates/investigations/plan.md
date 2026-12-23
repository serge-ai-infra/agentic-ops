# Plan — <one-line symptom, in the operator's words>

Approved by the operator <YYYY-MM-DD HH:MM> UTC.
<Each extension on its own line: "Extended <HH:MM> UTC: <what, and what
triggered it>". Nothing is added below without a line here.>

## Question

The ticket or the operator says: "<the original, quoted as given>"

The question answered here: **<the question in your own words, with a time
window in UTC and what would count as an answer>**. <If this is narrower or
wider than the original, say how, and why.>

## Sources

<Only what the harness reaches: the map, describe calls through the agent's
profile, `tools/alb-logs.py`, `tools/cloudwatch-logs.py` on the sources the
operator chose. One line each.>

- **<source>**, <window> — <what it is expected to answer>.

`map/semantics.md` is reference, not evidence.

## Not looked at, and why

- **<source>** — <why: no access, a write, out of budget, out of scope>.
  <What would bring it in.>
- **Any write** to the estate, including a restart to see what happens.

## Budget

<Sized before fetching, per source: objects and MB that `alb-logs.py fetch`
reported, a window and `--limit` for each log group, wall-clock. A number, not
"to be safe". An extension adds its own line.>
