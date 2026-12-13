**Verdict:** DOES NOT SURVIVE
Worst load-bearing finding: Invariant D3 FAIL. The last failure shape in `rules/evidence.md` (lines 80-91) still carries the observed values of the incident it came from.

Correction needed: one failure shape in `rules/evidence.md` keeps the instance (observed counts, timing) instead of only the mechanism. Everything else in the checklist passes.

Scope checked: the working tree (`git diff` on `CLAUDE.md`, `README.md`, `rules/aws-safety.md`; untracked `rules/evidence.md`, `specs/port-rules/`) plus commit 278d675, with `rules/aws-safety.md` read in full as a new file. No AWS calls were made.

## Findings by severity

### FAIL: D3, `rules/evidence.md:80-91`, counts and timing from one incident

The shape is written as a past-tense account of one event, not as a mechanism:

- `:81-82` "[incident detail removed before publication]" gives the timing of one specific event.
- `:85-86` "[incident detail removed before publication]" gives two observed counts from that event.

The checklist item reads "name no service, count or date from a real estate", and these are counts. The mechanism ([incident detail removed before publication], so reconcile against an independent total) stands without them. Failure scenario: someone who worked the original incident recognises the exact observation ([incident detail removed before publication]) in a public repo. This is the "thin recolouring" that `rules/aws-safety.md:80-83` and spec Risks warn about, and it keeps the instance that `rules/aws-safety.md:65-67` says to discard.

### Borderline, not FAIL: D3, `rules/evidence.md:61-69`

This shape is also narrated as one event ("[incident detail removed before publication]"). It names no product, count or date. The rule/instance vocabulary is generic to alerting systems. It is recognisable mainly by its story, not by any value, so I did not fail it. A rewrite in the general voice the other shapes use would remove the question.

### Minor, not FAIL: `rules/evidence.md:115-116` vs `rules/aws-safety.md:11-13`

evidence.md says "Do not propose applying a fix inside a report". aws-safety.md says every state change is a proposal: "write it into the report, name the command". Read literally, evidence.md forbids what aws-safety.md requires. The next clause ("Proposing and executing are different steps") shows the intent is "do not apply". Failure scenario: an agent leaves the proposed command out of a report. This is outside the checklist, but it bears on the spec's Goal ("consistent with each other").

### What was checked for D3

For each of the eight shapes at `rules/evidence.md:49-91`, I checked three things:

1. Does it name a product, service or AWS resource type from an estate?
2. Does it carry a number, duration or date that describes an observation rather than illustrates one?
3. Is it told as "we saw X" (one incident) or as "a tool of kind K does X" (a mechanism)?

Shapes 1-5 (`:49-60`) are generic tool or grouping mechanisms. "Three times" at `:51` is illustrative. Shape 7 (`:70-79`) is told generically, with no names or values. Shape 6 is borderline (above). Shape 8 fails on test 2.

## Lenses

- **Blast radius:** prose only, no code. `make test` is unchanged.
- **Reproducibility:** n/a.
- **Safety:** nothing writes or widens access. `rules/aws-safety.md` keeps writes as proposals and treats production as a separate category.
- **Identifiers:** I ran `grep -rnE '[0-9]{12}|arn:|IPv4|YYYY-MM|https?://|[A-Z]{2,}-[0-9]+'` over `rules/`, `specs/port-rules/`, `CLAUDE.md` and `README.md`. The only hits are the placeholder table at `CLAUDE.md:50-53`.

## Checklist

- PASS: `make test` passes ("Ran 46 tests ... OK").
- PASS: evidence.md defines all five labels, each with what it must carry (`:11-23`). The heading at `:7` says "Five kinds". No sentence says there are fewer.
- PASS: every label used by the critic SKILL (FACT, OBSERVED, INTERPRETED, ASSUMPTION, UNKNOWN, plus `CANNOT VERIFY`) is defined in evidence.md (`:11-23`, `:120`).
- PASS: `grep -rn 'skills/\|tools/\|templates/' rules/` returns nothing. `grep -rn 'skills/' rules/` returns nothing.
- PASS: `examples/` (`aws-safety.md:77`) is the only cited path that is absent. `evidence.md` and `aws-safety.md` both exist. README Status lists "A fictional estate with a full worked investigation" as next, though without naming the path.
- PASS: aws-safety.md and CLAUDE.md agree on what needs a "yes". Writes are a proposal and a human decides (`aws-safety.md:11-15`, `CLAUDE.md:28`).
- PASS: no identifiers in `rules/`, `CLAUDE.md`, `README.md` or `specs/port-rules/` (grep above).
- FAIL: failure shapes carry no service, count or date (D3). `rules/evidence.md:81-86` has [incident detail removed before publication].
- PASS: CLAUDE.md Access item 4 names both files (`:15-17`). Layout lists `rules/` (`:62`).
- PASS: README Status has "Rules: AWS safety, evidence | here" and "Rules: Terraform | next". Layout lists `rules/`.

---

> Redacted by the operator before publication: quotes of incident details that this
> review asked to remove from `rules/evidence.md` are replaced with
> `[incident detail removed before publication]`. Nothing else is changed.
