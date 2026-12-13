**Verdict:** SURVIVES
No checklist item fails. Two minor points concern only the redacted earlier verifications: the Verdict line is no longer on line 1, and some line references are offset. Neither changes scope, rules or the commit list.

Scope checked: the working tree. That is `git diff` on `CLAUDE.md`, `README.md` and `rules/aws-safety.md`, plus the untracked `rules/evidence.md` and `specs/port-rules/` (`spec.md`, `checklist.md`, `verification.md`, `verification-2.md`). I read `rules/aws-safety.md` in full as a new file and compared it with `git show 278d675:rules/aws-safety.md`. I made no AWS calls and no git writes.

## Findings by severity

No FAIL.

### Minor, not FAIL: the redaction notes move the Verdict line off line 1

The operator's redaction note now fills lines 1-3 of `specs/port-rules/verification.md:1-3` and `specs/port-rules/verification-2.md:1-3`. The Verdict line has moved to `:5` in both. `.claude/skills/critic/SKILL.md` (Output) requires the first line to be `**Verdict:**` and calls it "machine-readable on purpose".

Failure scenario: a future check reads the first line of each `verification*.md`, for example a pre-commit hook enforcing "commit only with zero FAIL". It finds no verdict in these two files, then either errors or skips them. Today nothing in the tree parses the line: `grep -rl Verdict` finds only `specs/` and the critic skill. So this is latent.

### Minor, not FAIL: line references in `verification-2.md` into `verification.md` are off by four

`verification-2.md:6`, `:16`, `:18` and `:84` cite `verification.md:14-17, 21, 53`. Those numbers predate the four-line header. The quoted lines are now at `verification.md:18-19`, `:21`, `:25` and `:57`.

Failure scenario: a reader following the provenance lands on a heading or a blank line instead of the redaction placeholder. The header notes "Nothing else is changed", which explains the offset, but the numbers are no longer literally correct.

### Observation: README does not name `examples/`

`README.md:52` lists "A fictional estate with a full worked investigation" as next but does not give the path that `rules/aws-safety.md:57` cites. Both earlier verifications accepted this, and I accept it too (see the checklist).

## Earlier verifications: is each finding answered?

`verification.md`:

- FAIL, D3, counts and timing in the last shape. **Answered.** `rules/evidence.md:42-71` has four families in the present tense. `grep -nE '[0-9]' rules/*.md` returns nothing.
- Borderline, a shape narrated as one event. **Answered.** It is absorbed into "Wrong key" (`rules/evidence.md:53-55`), written in the general voice.
- Minor, "do not propose a fix" against aws-safety. **Answered.** `rules/evidence.md:82-83` matches `rules/aws-safety.md:10-12`.

`verification-2.md`:

- FAIL, incident quotes kept in `verification.md`, which is to be committed. **Answered by the redaction.** Every place `verification-2.md:18` names (verbatim values, the mechanism in the incident's own terms, the second narrated shape) now reads as the placeholder: `verification.md:18`, `:19`, `:21` (twice), `:25` and `:57`. The same placeholder replaces the quote inside `verification-2.md:18` itself.
  - I checked the redacted files for leftovers by grepping for digits, service and product names, and dates. No count, timing, date or service name remains.
  - What remains is mechanism-class wording at `verification.md:25` and `verification-2.md:51-52`. It is no more specific than the families that `rules/evidence.md` publishes on purpose. I judge it inside D3.
  - `git log --all -- rules/evidence.md specs/port-rules` is empty, so the unredacted text was never committed. The redacted files are not git-ignored (`git check-ignore` rc=1), and spec Step 5 commits them redacted, as `spec.md:71-73` records.
  - CANNOT VERIFY the notes' claim "Nothing else is changed": the files were never tracked, so no earlier version exists to diff against.
- Should fix, D4 drops the "thin recolouring" test. **Answered.** `rules/aws-safety.md:55-57` restates "could identify anyone" and the recolouring caveat.
- Should fix, the dropped "redacting the company name is not anonymisation" sentence. **Answered** in substance by `rules/aws-safety.md:50-53` and `:56-57` ("new names on a real story still tell it").
- Should fix, the spec was out of date and Step 4 left out `aws-safety.md`. **Answered.** `spec.md:18-21` now describes the D4 condensation. `spec.md:71` (Step 5) lists `rules/aws-safety.md`.
- Minor, `examples/` read as the only place invented values may appear. **Answered.** `rules/aws-safety.md:56` reads "Placeholders and invented values cannot [identify anyone]", which agrees with the `CLAUDE.md:47-53` table.
- Observation, `rules/terraform.md` cited by `.claude/skills/spec/SKILL.md:75`. Unchanged. It is outside this diff, and the spec defers it as a non-goal (`spec.md:11`).

## `rules/aws-safety.md` against 278d675

Every rule in the old file is still present:

- Proposals and the scope of an approval: `:10-15`.
- Production, all four bullets: `:19-24`.
- Terraform, all five bullets: `:28-34`.
- Quote raw output: `:38-39`.
- Budget declared, growth needs agreement: `:41-42`.
- Identifier list, non-name identifiers, commit messages and security-posture findings: `:46-53`.
- The `examples/` exception, with first-line labelling: `:55-58`.

Only rationale was dropped. Nothing in the file authorises a write or widens access.

## Expected result

```
grep -n '^- \*\*[A-Z]*\*\* —' rules/evidence.md  -> 5 lines (:11 FACT, :14 OBSERVED, :17 INTERPRETED, :20 ASSUMPTION, :22 UNKNOWN)
grep -rn 'skills/' rules/                         -> nothing (rc=1)
make test                                         -> "Ran 46 tests in 0.015s / OK"
```

`CLAUDE.md:15-17` (Access item 4) names both rule files. This agrees with the Expected result.

## Lenses

- **Blast radius:** the change is prose only. No code changed, and `make test` passes as before. A partial commit is the one risk, for example `rules/evidence.md` without `CLAUDE.md`, and per-path `git add` of the spec Step 5 list covers it. `rules/aws-safety.md:39` and `rules/evidence.md:83` cite each other, so they belong in the same commit, which Step 5 does.
- **Reproducibility:** no manual steps, environment defaults or secrets are involved.
- **Safety:** writes stay proposals and a human decides (`rules/aws-safety.md:10-15`). Production is its own category (`:17-24`). Nothing here reads data or widens the role.
- **Identifiers:** I ran `grep -rnE '[0-9]{12}|arn:|https?://|\b[A-Z]{2,}-[0-9]+\b|[0-9]{4}-[0-9]{2}-[0-9]{2}|IPv4|\.(com|net|org|io|internal)\b|(i|vol|sg|subnet|vpc)-hex'` over `rules/`, `specs/port-rules/`, `CLAUDE.md` and `README.md`. It hits only the placeholder table at `CLAUDE.md:50-53` and grep patterns quoted in `verification.md:46` and `verification-2.md:43,74`. A service and product word grep over `rules/` and `specs/port-rules/` hits only a generic term list inside a quoted grep (`verification-2.md:59`) and the mechanism wording at `verification-2.md:51` discussed above. Commit 278d675's message carries no identifier.

## Checklist

- PASS: `make test` passes ("Ran 46 tests ... OK").
- PASS: `rules/evidence.md` defines all five labels, each with what it must carry (`:11-23`). `:7` reads "Five kinds of statement", and no sentence says there are fewer.
- PASS: every label `.claude/skills/critic/SKILL.md` uses (FACT, OBSERVED, INTERPRETED, ASSUMPTION, UNKNOWN) is defined in `rules/evidence.md:11-23`. `CANNOT VERIFY` is covered at `:87`.
- PASS: `grep -rn 'skills/\|tools/\|templates/' rules/` returns nothing (rc=1).
- PASS: the paths cited in `rules/` are `evidence.md`, `aws-safety.md`, `source/` and `examples/`. Only `examples/` is absent (`ls examples`: no such file). `README.md:52` lists the fictional estate as next, though without the path (observation above).
- PASS: `rules/aws-safety.md:10-15` and `CLAUDE.md:26-30` agree: a write is a proposal with its command, then stop, and a human decides. The aws-safety requirements to agree a plan's growth and to read a production plan are stricter than CLAUDE.md but do not contradict it.
- PASS: no account IDs, ARNs, hostnames, domains, IPs, resource names, ticket keys, personal names or real dates in `rules/`, `CLAUDE.md`, `README.md` or `specs/port-rules/`. The only hits are the placeholders at `CLAUDE.md:50-53`.
- PASS: the failure shapes in `rules/evidence.md:49-62` name no service, count or date. They are four classes of tool behaviour in the present tense. As the spec's Risks say, a recolouring is recognisable only to someone who knows the incident. I checked shape and found no narrated event.
- PASS: `CLAUDE.md:15-17` (Access item 4) names both files, and the Layout lists `rules/` (`:62`).
- PASS: `README.md:48` reads "Rules: AWS safety, evidence | here", `:49` reads "Rules: Terraform | next", and Layout `:106` lists `rules/`.
