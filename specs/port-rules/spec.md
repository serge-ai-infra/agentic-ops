# port-rules — bring the portable rules into the public tree

## Goal

`rules/aws-safety.md` and `rules/evidence.md` are in the tree, read by the
agent before it works on an estate, consistent with each other and with the
skills that cite them, and free of anything that identifies a real estate.

## Non-goals

- `rules/terraform.md`: next spec, with the first skill that reads Terraform.
- `rules/autonomous-runs.md`: comes with `/alert-watch`, the only thing it governs.
- The role's log access (README "next"): its own spec.
- Rewriting the rules' substance beyond D1-D4.

## Affected

- `rules/aws-safety.md` — already committed (278d675) without a spec; this
  spec covers it after the fact, and `/critic` checks it like a new file.
  Condensed under D4; it states the identifier rule for the whole tree and
  the "could this identify anyone" test.
- `rules/evidence.md` — new, from the private harness.
- `CLAUDE.md` — Access item 4 names both files; Layout lists `rules/`.
- `README.md` — Status and Layout rows.

## Decisions

- **D1 Five labels, defined once.** The private `evidence.md` says "three
  kinds of statement, and nothing else" (FACT, ASSUMPTION, UNKNOWN), while
  `/critic` and the report template use five (adding OBSERVED and
  INTERPRETED). The public `evidence.md` defines all five, so the skill that
  checks labels and the rule that defines them agree:
  - **OBSERVED** — seen directly, with source and time, not yet explained.
  - **INTERPRETED** — what an observation is believed to mean; names the
    observation it rests on and stays open to an alternative.
- **D2 No reference to what is not in the tree.** A rule that cites a skill,
  tool or file that does not exist here is rewritten to state the rule
  itself. Exception: `examples/`, named in `aws-safety.md` as the place for
  the fictional estate; it is listed as "next" in the README.
- **D3 Generalised incidents stay generalised.** The failure shapes in
  `evidence.md` keep their mechanism and drop anything that could identify
  where they happened: no service names of a real estate, no counts, no dates.

- **D4 Fewer, general shapes** (after `verification.md`, at the operator's
  call: less but better). The eight failure shapes, several told as one
  incident, become four families (partial collection, wrong key, configured
  is not effective, blind instrument), each one sentence of mechanism and one
  check. "Do not propose a fix inside a report" becomes "a report proposes;
  it never applies", matching `aws-safety.md`. `aws-safety.md` is condensed
  the same way (83 to about 55 lines), every rule kept: proposals, production,
  Terraform, evidence and budget, identifiers.

## Expected result

```
grep -n '^- \*\*[A-Z]*\*\* —' rules/evidence.md   # five lines: the labels
grep -rn 'skills/' rules/                  # nothing
make test                                  # passes
```

The agent, told to start work on an estate, reads both rules first
(`CLAUDE.md` Access item 4).

## Steps

1. `rules/evidence.md`: five labels (D1), the `skills/app-logs` reference
   replaced by the rule (D2).
2. `CLAUDE.md`, `README.md` rows.
3. `/critic port-rules`, covering `rules/aws-safety.md` as well.
4. `rules/aws-safety.md` condensed (D4).
5. Commit `rules/aws-safety.md`, `rules/evidence.md`, `CLAUDE.md`, `README.md`,
   `specs/port-rules/` (the first two verifications with incident quotes
   redacted by the operator, noted at the top of each).

## Rollback

`git revert` of the commit; `aws-safety.md` by reverting 278d675.

## Risks

- Tests do not read prose: an identifier or a dangling reference is caught
  only by grep and by the critic.
- A rule that sounds general can still be a thin recolouring of one incident
  (D3); only a reader who knows the incident can tell, so the critic reads
  for shape, not only for names.
