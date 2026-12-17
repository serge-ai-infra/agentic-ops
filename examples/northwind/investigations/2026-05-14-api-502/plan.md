# Plan — the public API returned 502 in short bursts

**FICTIONAL.** `northwind` does not exist; everything here is invented.

Approved by the operator 2026-05-14 14:58 UTC, extended once at 15:18.

## Question

The ticket says: "Site down for half an hour after two o'clock, users saw
errors, fixed itself."

The question answered here is narrower: **what returned 502 to clients between
14:00 and 15:00 UTC on 2026-05-14, and can it happen again?** "Site down" is
the ticket's reading, not a finding; whether it was down is part of the answer.

## Sources

The agent's role describes infrastructure and cannot read the contents of logs.
The operator exported these, and the agent read the files:

- **Load balancer access log**, 14:00 to 15:00 — how many failures, when, and
  what the log says about each. In `cache/northwind/alb/`.
- **Output of the `api` containers**, both hosts, the same hour. In
  `cache/northwind/app/`.
- **Added 15:18: kernel messages on `northwind-api-a`**, because its container
  started three times inside the window and its own log does not say why it had
  stopped. Run on the host by the operator.

`map/semantics.md` is reference, not evidence.

## Not looked at, and why

- **The CDN and the web application firewall.** Another team's account; no role
  there. Named because a conclusion that points at them cannot be closed here.
- **The database and the catalogue service** — out of scope until something
  points at them.
- **Any write,** including restarting the container to see what happens.

## Budget

One hour of logs, about 14,400 requests; one command on one host; 45 minutes.
