# port-rules — acceptance checklist

Fixed at sign-off. Each item is checked by a command or a line of the diff.

## Tests

- [ ] `make test` passes (no code changes; nothing new to test).

## Content

- [ ] `rules/evidence.md` defines FACT, OBSERVED, INTERPRETED, ASSUMPTION,
      UNKNOWN, each with what it must carry; no sentence says there are fewer.
- [ ] Every label `.claude/skills/critic/SKILL.md` uses is defined in
      `rules/evidence.md`.
- [ ] `grep -rn 'skills/\|tools/\|templates/' rules/` returns nothing that
      points at a path absent from the tree.
- [ ] `examples/` is the only cited path that does not exist yet, and the
      README lists it as next.
- [ ] `rules/aws-safety.md` and `CLAUDE.md` do not contradict each other on
      what needs the operator's "yes".

## Invariants

- [ ] No account IDs, ARNs, hostnames, domains, IPs, resource names, ticket
      keys, personal names or real dates in `rules/`, `CLAUDE.md`, `README.md`,
      `specs/port-rules/` (CLAUDE.md, Identifiers).
- [ ] The failure shapes in `rules/evidence.md` name no service, count or date
      from a real estate (D3).

## Docs

- [ ] `CLAUDE.md` Access item 4 names both rule files; Layout lists `rules/`.
- [ ] `README.md` Status shows AWS safety and evidence as here, Terraform as
      next; Layout lists `rules/`.
