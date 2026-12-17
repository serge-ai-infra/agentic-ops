# Semantics — northwind

**FICTIONAL.** `northwind` does not exist; everything below is invented.

What a scan cannot produce: what things are for, where names say one thing and
the estate is another, and which landmines have already been stepped on.

Every entry is FACT, OBSERVED, INTERPRETED, ASSUMPTION or UNKNOWN, and the
label is never omitted. See `rules/evidence.md`.

*Last reviewed: 2026-05-14, by the operator*

## Names that lie

- **`/health`** — says `the service is healthy`, actually `the process is
  listening`. It calls neither the database nor the catalogue service.
  FACT, operator statement, 2026-05-14.

## How it runs

- **The api** — one container, `api`, on each of two EC2 instances, started by
  Docker Compose with `mem_limit: 1536m` and `restart: always`. The load
  balancer takes the instances in turn. FACT, operator statement, 2026-05-14.
- **Addresses** — `northwind-api-a` is `192.0.2.31`, `northwind-api-b` is
  `192.0.2.47`; the container listens on 8080 on both. FACT, operator
  statement, 2026-05-14.
- **Health check** — `GET /health` every 15 seconds, two failures to leave
  rotation. FACT, operator statement, 2026-05-14.
- **Listener** — one rule, priority 100, forwards `api.example.com` to the api
  target group. FACT, operator statement, 2026-05-14.

## Landmines

- **Kernel messages on the api hosts** — `copy them out before the instance is
  replaced`, because `nothing ships them anywhere and they go with it`.
  FACT, operator statement, 2026-05-14.

## Retention

- **Load balancer access logs** — 90 days. FACT, operator statement, 2026-05-14.
- **Container output** — kept by Docker on the host until the container is
  recreated; a restart keeps it. FACT, operator statement, 2026-05-14.

## Intent and ownership

- **api instances and the load balancer** — the operator's own team decides.
- **CDN and web application firewall in front of the load balancer** — another
  team, the edge team, in an account this harness has no role in. FACT,
  operator statement, 2026-05-14.
