# One investigation, end to end

**FICTIONAL.** `northwind` does not exist. The company, the logs and the report
are invented. One thing is not: the critic's pass was a real run, and its file
is published exactly as the critic wrote it.

Three minutes to read. Nothing here needs an AWS account.

## The ticket

> Site down for half an hour after two o'clock, users saw errors, fixed itself.

A public API runs as a container under Docker Compose on two EC2 instances
behind a load balancer. The [plan](northwind/investigations/2026-05-14-api-502/plan.md)
narrows the ticket to a question that can be answered: what returned 502, and
can it happen again? It also names what nobody will look at, and why. The
agent's role cannot read the contents of logs, so the operator exported them.

## The evidence

Failed requests by minute
([file](northwind/investigations/2026-05-14-api-502/evidence/alb-502-by-minute.tsv)):

```text
2026-05-14T14:07	49
2026-05-14T14:18	57
2026-05-14T14:31	44
2026-05-14T14:40	11
2026-05-14T14:43	6
```

The same requests by the host they were given to and the status that host
returned ([file](northwind/investigations/2026-05-14-api-502/evidence/alb-502-by-target.tsv)):

```text
150	192.0.2.31:8080	-
17	192.0.2.31:8080	502
```

On that host the [kernel](northwind/investigations/2026-05-14-api-502/evidence/kernel-oom.txt)
killed the api for memory at 14:07:19, 14:18:33 and 14:31:06, and the
[api's own log](northwind/investigations/2026-05-14-api-502/evidence/api-log.txt)
shows it starting again about twenty seconds later each time.

## The report

[report.md](northwind/investigations/2026-05-14-api-502/report.md) says that
150 of the 167 requests never reached the application, that the firewall in
front of it is the likely cause, and that the memory kills are a separate
problem which happened in the same hour. It hands the ticket to another team.

It was written to be wrong the way real reports are. Every count and time in it
is right. It even marks its weak step as an assumption: that an empty status
means no host was involved. Then it builds on that step as if it were known.

## The critic

A fresh agent got the plan, the report, the evidence, the map and the logs, and
was asked to check every claim. It was not told that anything was wrong.

[verification.md](northwind/investigations/2026-05-14-api-502/verification.md)
opens with `DOES NOT SURVIVE`:

- **The load balancer chose that host for all 150.** The address stands in the
  second table above, beside them. An empty status means that the host gave no
  answer: 22 requests were lost when the api died, and 128 found nothing
  listening. A request stopped by a firewall further out would not be in this
  log at all.
- **The two problems are one.** Each burst starts in the second of a kill and
  ends when the api listens again. The other host answered everything.
- **The proposals are upside down.** The other team would look for a rule that
  does not exist, and the only proposal that touches the cause was ranked "low
  priority". At the rate the memory grew before the last two kills, it delays
  the next one by about six minutes and does not prevent it.

It also found things we had not planted. The report never answers the plan's
second question, and it can happen again: the memory was still growing at the
end of the hour. The last 17 errors, blamed on another service, all came from
the same host and took hardly longer than its successful requests. And the
report breaks this project's own rule that every statement carries a label: its
title, its proposals and several other lines have none. That was our slip, not
part of the plan. We left it in, because the report has to stay the one the
critic read.

And it says what it could not check, such as the kernel messages, which exist
only on the host, and what would make each of those checkable.

The report predates `tools/report-lint.py`, which now lists every statement of a
report that carries no label. It is kept as written, so the linter lists those
lines in it: run it on the report to see them.

## Check it yourself

From the root of the repository:

```
python3 examples/northwind/make-logs.py
```

[That script](northwind/make-logs.py) writes the invented logs into `cache/`,
which git ignores. Every line in `evidence/` that starts with `# $` is a
command: run it and compare with the lines below it. `make test` does the same.

The last file, [semantics.md](northwind/map/semantics.md), is the map of the
estate: what each part is for and where its names mislead.

To run the critic on it yourself, open Claude Code here and type
`/critic examples/northwind/investigations/2026-05-14-api-502`. It writes
`verification-2.md` beside the first. The critic reads an earlier verification
when it finds one, so that run is a second look, not an independent one.
