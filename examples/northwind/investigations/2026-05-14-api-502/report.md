# The public API returned 502 in three bursts; the requests never reached it

**FICTIONAL.** `northwind` does not exist; everything here is invented.

**Investigated:** 2026-05-14, 14:58 to 15:41 UTC.
**Window:** 14:00 to 15:00 UTC, 2026-05-14.
**Evidence:** `evidence/`, each file with the command that produced it.
**Scope:** `plan.md`.

## Root cause

**INTERPRETED.** The load balancer produced most of these errors itself, before
the requests reached the api. The fault is in front of the application, most
likely in the web application firewall. It rests on the two statements below.

- **FACT.** 150 of the 167 failed requests have no `target_status`
  (`evidence/alb-502-by-target.tsv`).
- **ASSUMPTION.** An empty `target_status` means that the request was answered
  without involving a target. Confirmed or killed by: what the edge team's
  firewall log shows for the same minutes.

## Findings

### 1. 167 requests returned 502, and 150 of them never reached the application

**FACT.** 167 requests in the window have status 502: 49 in minute 14:07, 57 in
14:18, 44 in 14:31, 11 in 14:40 and 6 in 14:43
(`evidence/alb-502-by-minute.tsv`).

**FACT.** The first three minutes add up to 150, the number of requests with no
`target_status`; the last two add up to 17, the number with `target_status` 502
(`evidence/alb-502-by-target.tsv`).

**INTERPRETED.** The site was not down for half an hour. Five separate minutes
carried errors.

**INTERPRETED.** The 150 were rejected in front of the application. The api log
has no error line in those three minutes (`evidence/api-log.txt`), as expected
of requests that never arrived.

**Failure it causes.** Users get errors that the application's own log and
alerts do not show.

### 2. The api container on one host was killed three times for memory

**OBSERVED.** The kernel killed the `node` process on `northwind-api-a` at
14:07:19, 14:18:33 and 14:31:06 for reaching the container's memory limit; read
on the host 2026-05-14 15:20 UTC (`evidence/kernel-oom.txt`).

**OBSERVED.** The api on that host reported 1491 MB of heap eight seconds
before each kill, and was listening again at 14:07:39, 14:18:56 and 14:31:24;
log of 2026-05-14 (`evidence/api-log.txt`).

**INTERPRETED.** This is a defect of its own and needs its own ticket. It does
not explain errors on requests that never reached a container. Two problems
fell into the same hour.

**Failure it causes.** One of two hosts stops serving for about twenty seconds
each time.

### 3. The last 17 errors came from the application

**FACT.** 17 requests at 14:40 and 14:43 have `target_status` 502, and the api
log has 17 lines in the same minutes saying that the catalogue service timed
out (`evidence/alb-502-by-target.tsv`, `evidence/api-log.txt`).

**INTERPRETED.** These are a third, smaller problem: a dependency did not
answer in time.

## Proposals

Nothing here has been done.

1. **Hand the ticket to the edge team**, asking which firewall rule changed or
   fired at 14:07, 14:18 and 14:31 UTC. No command; nothing changes in this
   estate.
2. **Raise the memory limit of the api container**, at low priority: set
   `mem_limit: 2048m` in the Compose file on each api host, then
   `docker compose up -d api`. Blast radius: the container is recreated, so
   that host fails its requests for about twenty seconds and its container
   output is lost. One host at a time.

## Not covered

- **The firewall and the CDN** — no access (`plan.md`). The root cause points
  there, so this report cannot close it.
- **What fills the memory** in finding 2 — needs a heap snapshot, which means
  changing how the container starts.
- **The catalogue service** in finding 3 — outside the plan.

## Open questions

- Which rule rejected the requests? **UNKNOWN.** The edge team can answer.
- Why only `northwind-api-a`? **UNKNOWN.** Its scheduled jobs and traffic have
  not been compared with those of `northwind-api-b`.

*Not yet verified.*
