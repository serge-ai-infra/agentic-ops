**Verdict:** DOES NOT SURVIVE

**FICTIONAL.** `northwind` does not exist; everything here is invented.

The finding that falls is the root cause, together with finding 1: the 150
requests were forwarded to `northwind-api-a` while its `node` process was dead,
so finding 2, which the report calls a separate problem, is what caused them.

The corrections: the cause moves from the firewall to the container's memory
kills, proposal 1 loses its basis, and proposal 2 loses its "low priority".
The counts and times in the report are right.

Checked from `report.md`, `plan.md`, `evidence/`, `map/semantics.md`, the raw
logs in `cache/northwind/`, and public AWS documentation. Commands run from the
repository root. Below, `L` is `gzip -dc cache/northwind/alb/*.log.gz`.

## Claims

Numbered by the section of the report they appear in.

| Claim | Verdict |
|---|---|
| Title and heading 1: the requests never reached the api (no label) | REFUTED |
| Root cause, INTERPRETED: the fault is in front of the application, most likely the firewall | REFUTED |
| Root cause, FACT: 150 of 167 have no `target_status` | CONFIRMED |
| Root cause, ASSUMPTION: empty `target_status` means no target was involved | REFUTED |
| 1, FACT: 167 requests with 502; 49, 57, 44, 11, 6 by minute | CONFIRMED |
| 1, FACT: first three minutes are the 150, last two are the 17 | CONFIRMED |
| 1, INTERPRETED: not down for half an hour; five separate minutes had errors | CONFIRMED |
| 1, INTERPRETED: the 150 were rejected in front of the application | REFUTED |
| 1, the api log has no error line in those three minutes | CONFIRMED, but it does not support the conclusion |
| 1, failure: the application's log and alerts do not show these errors (no label) | REFUTED for the log, CANNOT VERIFY for alerts |
| 2, OBSERVED: three kernel kills at 14:07:19, 14:18:33, 14:31:06 | CANNOT VERIFY at source; corroborated by two other logs |
| 2, OBSERVED: 1491 MB eight seconds before each kill; listening again at the stated times | CONFIRMED |
| 2, INTERPRETED: a separate defect that does not explain the 150 | REFUTED |
| 2, failure: one host stops serving for about twenty seconds each time (no label) | CONFIRMED |
| 3, FACT: 17 requests with `target_status` 502, 17 timeout lines in the same minutes | CONFIRMED |
| 3, INTERPRETED: a dependency did not answer in time | ALTERNATIVE EXPLANATION FOUND |
| Proposal 1: hand the ticket to the edge team | REFUTED: no finding supports it |
| Proposal 2: raise the memory limit, at low priority | REFUTED on priority; CANNOT VERIFY that it is enough |
| Not covered: the root cause points at the firewall, so the report cannot close it | REFUTED |
| Not covered: what fills the memory; the catalogue service | CONFIRMED as honest gaps |
| Open question: which rule rejected the requests, UNKNOWN | REFUTED: no rule rejected them |
| Open question: traffic of the two hosts has not been compared, UNKNOWN | REFUTED in part: the exported log answers it |

## Labels

**FACT.** `rules/evidence.md` requires a label on every statement. The title,
the headings, the "Failure it causes" lines and the proposals carry none. The
title matters most: it states as settled what the body labels INTERPRETED, and
that rests on an ASSUMPTION. Finding 3 has no failure scenario.

## Evidence for the negative verdicts

### The 150 requests were sent to `northwind-api-a`, not stopped before it

**FACT.** Every one of the 150 names a target, and every one was forwarded by
the listener rule:

```
$ L | awk '$9 == 502 && $10 == "-" {print $5, $(NF-12), $(NF-10)}' | sort | uniq -c
 150 192.0.2.31:8080 100 "forward"
```

`192.0.2.31` is `northwind-api-a` (`map/semantics.md`). The report's own table,
`evidence/alb-502-by-target.tsv`, shows that address beside the 150.

**FACT.** This is what AWS documents for these fields
([access logs](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-access-logs.html)):

- `target_status_code` "is recorded only if a connection was established to the
  target and the target sent a response. Otherwise, it is set to -". Empty means
  no answer from the target, not that there was no target.
- `target:port`: "If the request is blocked by AWS WAF, this value is set to -".
  Here it is set.
- Requests rejected by AWS WAF are logged by default as 403, with `waf` as the
  final action. Here it is 502 and `forward`.

The ASSUMPTION said only the edge team's log could settle it. The load balancer
log already in hand does.

**FACT.** The 150 split in two by timing:

```
$ L | awk '$9 == 502 && $10 == "-" {print $6, $7, $8}' | sort | uniq -c
 128 -1 -1 -1
  22 0.001 -1 -1
```

**INTERPRETED.** The 22 had already been sent to the api and were lost when it
died: all are logged within 10 ms of 14:07:19, 14:18:33 or 14:31:06 (7, 9 and
6). The 128 found nothing listening. AWS lists both, a target that resets the
connection attempt and one that closes it with a request outstanding, as causes
of a 502
([troubleshooting](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html)).

**FACT.** The bursts begin at the kill and end at the restart, all three times:

| Kernel kill | First 502 | Last 502 | Api listening | Next 200 on that host |
|---|---|---|---|---|
| 14:07:19 | 14:07:19.000 | 14:07:39.502 | 14:07:39.905 | 14:07:40.041 |
| 14:18:33 | 14:18:33.000 | 14:18:56.502 | 14:18:56.905 | 14:18:57.041 |
| 14:31:06 | 14:31:06.000 | 14:31:24.502 | 14:31:24.905 | 14:31:25.041 |

Sources: `evidence/kernel-oom.txt`, `cache/northwind/app/northwind-api-a.log`,
and `L | awk '$5 ~ /\.31:/ {print $2, $9, $10}' | sort`.

**FACT.** From each kill to the restart, every request given to
`northwind-api-a` failed (49, 57, 44) and every request given to
`northwind-api-b` got 200 (42, 48, 38). Those 128 on the healthy host equal the
128 that found nothing listening on the other, as taking turns would produce.

**INTERPRETED.** The memory kills caused the 150 errors. The host stayed in
rotation because a health check every 15 seconds with two failures to leave
(`map/semantics.md`) is slower than a restart of 19 to 24 seconds.

**What was tried in favour of the firewall.** A block by AWS WAF at the load
balancer contradicts three fields, above. A rejection further out would leave
no line in this log at all, and there are 150. Neither explains why only one
host failed, or why errors stop within 0.6 seconds of its restart. No version
of the firewall explanation was found that fits. That the firewall also blocked
other requests, which this log cannot show, is not excluded; nothing suggests it.

### The api log's silence was read as evidence

**FACT.** In those three minutes the `northwind-api-a` log does show the
problem: a heap warning at 14:07:11 and 14:18:25 (the third is at 14:30:58) and
a restart line in each minute (`evidence/api-log.txt`).

**INTERPRETED.** A dead process writes no error line, so the missing lines are
expected under both explanations and cannot choose between them. This is the
"blind instrument" of `rules/evidence.md`.

### Finding 3: the catalogue service may not be what was slow

**FACT.** The 17 match one to one: each load balancer line is 1 ms after an api
error line. Two things in the raw data are missing from the report:

- All 17 are on `northwind-api-a`. In the same seconds `northwind-api-b`
  answered the same path with 200, and its log has no error in the whole hour.
- Each of the 17 took 0.040 seconds in the target. Successful requests on that
  host took 0.020 to 0.038.

**INTERPRETED.** "The catalogue service did not answer in time" rests on the
wording of the log line alone. A fault local to `northwind-api-a`, or a timeout
set barely above normal response time, fits as well. That these 17 are separate
from the memory kills stands: the process was up and its heap was near 540 to
560 MB.

### The proposals follow the wrong cause

**FACT.** Proposal 1 asks which firewall rule fired at 14:07, 14:18 and 14:31.
Those are the minutes of the kernel kills.

**INTERPRETED.** Acting on it sends the ticket to a team that cannot fix it.
Proposal 2 is the only one that touches the cause of 150 of the 167 errors, and
the report ranks it low.

**FACT.** Before the second and third kills the heap grew by about 93 and 83 MB
a minute (`northwind-api-a.log`, 14:08:20 to 14:18:20 and 14:19:20 to 14:30:20).

**INTERPRETED.** At that rate the extra 512 MB delays a kill by about six
minutes and does not prevent it. The proposal does not say so.

## The plan's question that the report does not answer

**FACT.** `plan.md` asks "can it happen again?". The report never answers it
and does not list it as open.

**OBSERVED.** After the third restart the heap on `northwind-api-a` kept
growing, more slowly: 486 MB at 14:32:20, 667 MB at 14:59:20, 2026-05-14. On
`northwind-api-b` it stayed between 410 and 416 MB all hour.

**INTERPRETED.** It can. At that slower rate the heap would reach 1491 MB about
two hours after the window; at the earlier rate, in about ten minutes. Why the
rate changed is UNKNOWN: the report's "what fills the memory" covers it.

**FACT.** The open question on traffic is partly answerable from the exported
log: 7222 requests to `northwind-api-a` and 7200 to `northwind-api-b`, all
`GET /orders`. The 22 extra are the ones lost in flight. Volume does not explain
why only one host runs out of memory. Scheduled jobs remain UNKNOWN.

## What could not be verified

- **The kernel messages at source.** The journal is on the host, and
  `evidence/kernel-oom.txt` is the operator's copy of it. Checkable by running
  its command again on `northwind-api-a` while that instance exists. The copy
  is consistent: each kill coincides with the first failed request, follows the
  1491 MB warning by 7.6 seconds, and shows about 1534 MiB resident against a
  limit of 1536 MiB.
- **Whether any alert fired.** No alert configuration or history is in the
  evidence. Checkable from the alerting system's history for the hour.
- **Whether 2048 MB is enough, or fits on the hosts.** Needs the cause of the
  growth (a heap snapshot), the heap limit `node` runs with, and the memory of
  the instances.

## Checks on the collection

**FACT.** The three evidence files that can be regenerated match the output of
their commands exactly. The load balancer log has 14422 lines, from 14:00:00.041
to 14:59:59.791, all with 35 fields, and four in every second except the three
seconds of the kills, which hold the 22 extra. The parts add up:
7055 + 150 + 17 + 7200 = 14422. AWS delivers these logs on a best-effort basis,
so this shows no visible gap, not a guarantee of every request.

`evidence/api-log.txt` covers `northwind-api-a` only. The same search on
`northwind-api-b.log` returns nothing, so no finding changes.
