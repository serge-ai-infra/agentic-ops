**Verdict:** DOES NOT SURVIVE
Worst load-bearing finding: Identifiers / D3 FAIL. `specs/port-rules/verification.md:14-17,21,53` quotes the incident details that this revision removed from `rules/evidence.md`, and spec Step 4 commits that file.

Correction needed: the rules now pass every checklist item, apart from the spec gaps noted under "Should fix". The incident instance removed from `rules/evidence.md` still sits verbatim in `specs/port-rules/verification.md`, which is scheduled for commit to the public tree. Nothing else fails.

Scope checked: the working tree (`git diff` on `CLAUDE.md`, `README.md`, `rules/aws-safety.md`; untracked `rules/evidence.md`, `specs/port-rules/`) plus commit 278d675, with `rules/aws-safety.md` read in full as a new file. No AWS calls were made.

`rules/aws-safety.md` (83 lines condensed to 56) and `spec.md` (D4 extended to cover it) changed on disk during this review. Everything below is against the state re-read after that change. `rules/evidence.md` was unchanged.

## Findings by severity

### FAIL: `specs/port-rules/verification.md:14-17, 21, 53`, the incident's instance is kept in a tracked file

`verification.md` quotes the removed text word for word ([incident detail removed before publication], at `:14-15` and again at `:53`). It restates the mechanism in the incident's own terms (`:17`). It also quotes the second narrated shape (`:21`).

Spec Step 4 commits `specs/port-rules/`, and `git check-ignore` does not exclude this file (rc=1). The previous verification judged these exact strings to be counts and timing from a real estate (its own D3 FAIL). The same standard applies wherever they appear. `rules/aws-safety.md:48` says "discard the incident", and the checklist's Invariants cover `specs/port-rules/`.

Failure scenario: someone who worked the original incident reads the public repo and recognises it in the spec history, not in the rule. D3 is defeated by the audit trail.

Note for the operator: `/critic` says a verification is never edited. Resolving this therefore needs an operator decision (for example, redact the quotes in `verification.md` before committing, or keep it out of the commit). This verification proposes no specific fix.

### Should fix, not FAIL: D4 says "every rule kept"; the condensed `rules/aws-safety.md` drops some

Compared with 278d675, every rule is still present except these:

- The `examples/` exception lost its test, "could this identify anyone — invented values cannot, provided they are not a thin recolouring of a real incident". `:55-56` now reads only "with no shape copied from a real one". Spec Risks and D3 still invoke "thin recolouring", but no rule now states it. Failure scenario: a fictional estate in `examples/` retells a real incident under invented names. Every value is invented and no naming shape is copied, so it passes the remaining text.
- "Redacting the company name and keeping the rest is not anonymisation" is gone. `:50-52` largely covers it.
- Rationale is gone throughout (why bare Terraform misleads, why state confusion is silent, why not to fan out "to be safe"). These are reasons, not rules, so this alone is acceptable.

Production, proposals, blocker-as-finding, Terraform (all five bullets), evidence and budget, and the identifier list and its shapes are all kept (`:7-53`).

### Should fix, not FAIL: spec is internally out of date, and Step 4 omits `rules/aws-safety.md`

- `spec.md:18-20` (Affected) still says D2 changes "one sentence" to "never anywhere else in the tree". That sentence no longer exists. The file was rewritten under D4 (`:49-51`).
- `spec.md` Step 4 commits `rules/evidence.md, CLAUDE.md, README.md, specs/port-rules/`, but not `rules/aws-safety.md`. With per-path `git add` (CLAUDE.md), following the spec literally leaves the condensed `aws-safety.md` and the D2 change uncommitted. `evidence.md:83` would then point at the old wording.

### Minor, not FAIL: `rules/aws-safety.md:55` vs `CLAUDE.md:44-53`

"The exception is `examples/`" reads as the only place invented values may appear. CLAUDE.md, however, puts placeholders (`northwind`, `123456789012`) in tracked files anywhere. The old "could this identify anyone" test reconciled the two; the condensed text no longer does. Failure scenario: a strict reader flags the README's `northwind`.

### Observation, outside this checklist

`.claude/skills/spec/SKILL.md:75` (and conditionally `critic/SKILL.md`, Report mode) cite `rules/terraform.md`, which is absent. This is pre-existing and not in this diff. D2 and the checklist grep are scoped to `rules/`. The spec lists `rules/terraform.md` as the next spec.

## Earlier `verification.md`: is each finding answered?

- FAIL, D3, counts and timing in the last shape (old `:80-91`). **Answered.** The eight shapes are now four families (`rules/evidence.md:49-62`). The blind-instrument family keeps the mechanism and its check, with no counts, timing, container or counter.
- Borderline, the episode-pairing shape (old `:61-69`). **Answered.** It is absorbed into "Wrong key" (`:53-55`, "a grouping finer or coarser than the thing being counted"), stated in the general voice.
- Minor, "do not propose a fix" vs aws-safety. **Answered.** `:82-83` now reads "A report proposes; it never applies. A fix is written as a proposal with its command and blast radius", which matches `aws-safety.md:10-12`.

## D3: what was checked

For each of the four families (`rules/evidence.md:49-62`) and the surrounding prose (`:42-71`), I checked four things:

1. Does it name a product, service or resource type? `grep -iE 'ecs|eks|ec2|rds|lambda|cgroup|container|redis|postgres|prometheus|alertmanager|cloudwatch|s3|sqs|kubernetes|pod|alb|elb'` found nothing.
2. Does it carry a number, duration or date describing an observation? The number-word grep finds only illustrative uses: "three months" `:4`, "within hours" `:39`, and "a zero" as a generic value `:60,65`.
3. Is it told as one event or as a class? All four are in the present tense and name a class of tool behaviour ("an output cap", "a filter on a field", "a setting accepted", "a listing that excludes"). Each is broad enough to match many unrelated tools, and none is recognisable by a story.
4. Did a mechanism lose its check? I found no loss:
   - Partial collection checks count plus first/last timestamps against the source total. This catches all three listed causes.
   - Wrong key: "what the system emits one of", backed by closure (`:69-71`).
   - Configured is not effective: read back from the evaluator, then look for a visible transition.
   - Blind instrument: state what a blind instrument would return, then compare with an independent total. The "may not kill a hypothesis" gate is kept.
   - Liveness timestamps and source retention and coverage (`:66-67`) remain.

## Lenses

- **Blast radius:** prose only. `make test` is unchanged.
- **Reproducibility:** n/a.
- **Safety:** nothing writes or widens access. Writes stay proposals (`aws-safety.md:10-15`). Production is a separate category (`:17-24`).
- **Identifiers:** `grep -rnE '[0-9]{12}|arn:|https?://|[A-Z]{2,}-[0-9]+|[0-9]{4}-[0-9]{2}|IPv4 pattern'` over `rules/`, `specs/port-rules/`, `CLAUDE.md` and `README.md` hits only the placeholder table at `CLAUDE.md:50-53` and a quoted grep at `verification.md:42`. The FAIL above concerns real observed values, not identifier patterns.

## Checklist

- PASS: `make test` passes ("Ran 46 tests ... OK").
- PASS: five labels are defined, each with what it carries (`rules/evidence.md:11-23`). The heading at `:7` reads "Five kinds". No sentence says there are fewer.
- PASS: every label in `critic/SKILL.md` (FACT, OBSERVED, INTERPRETED, ASSUMPTION, UNKNOWN; `CANNOT VERIFY` at `:87`) is defined in `rules/evidence.md`.
- PASS: `grep -rn 'skills/\|tools/\|templates/' rules/` returns nothing.
- PASS: the cited paths in `rules/` are `evidence.md`, `aws-safety.md`, `source/` and `examples/`. Only `examples/` is absent. README `:52` lists "A fictional estate ..." as next, though without naming the path.
- PASS: aws-safety.md (`:10-12`) and CLAUDE.md (`:26-30`) agree. A write is a proposal with its command, then stop, and a human decides.
- FAIL: no identifiers or real values in `specs/port-rules/`. `verification.md:14-15,17,21,53` carries the incident's observed counts and timing (see above). `rules/`, `CLAUDE.md` and `README.md` are clean.
- PASS: the failure shapes in `rules/evidence.md` name no service, count or date (D3); see "D3: what was checked".
- PASS: CLAUDE.md Access item 4 names both files (`:15-17`). Layout lists `rules/` (`:62`).
- PASS: README Status has "Rules: AWS safety, evidence | here" (`:48`) and "Rules: Terraform | next" (`:49`). Layout lists `rules/` (`:106`).

---

> Redacted by the operator before publication: quotes of incident details that this
> review asked to remove from `rules/evidence.md` are replaced with
> `[incident detail removed before publication]`. Nothing else is changed.
