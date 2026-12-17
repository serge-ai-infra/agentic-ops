**Verdict:** SURVIVES

No checklist item fails. The corrections touch supporting statements only: what
the spec says about the generator's comments, one unlabelled line in the map,
and how much was carried over from the earlier example.

Change mode, second check, against `spec.md` as amended (A1 to A9) and
`checklist.md` with its added section. Commands were run from the repository
root; anything that needed staging, an extra file or a deliberate error was run
in a scratch clone. `CASE` is
`examples/northwind/investigations/2026-05-14-api-502`, and `L` is
`gzip -dc cache/northwind/alb/*.log.gz`.

## Findings

### 1. Medium: the generator's comments and code hand over the answer, against D4

**FACT.** `spec.md:59-62` (D4) says of `make-logs.py`: "Its comments do not
explain the incident, so a critic who opens it is not handed the answer."
`examples/northwind/make-logs.py:18` reads "(container stops, container listens
again, requests in flight when it stopped)", and `:47-48` writes a 502 with an
empty target status for every request given to that host between the two times.
That is the root cause in three lines. Line 1 of each of the three evidence
files that can be regenerated points to this script.

**FACT.** The published verification does not list the script among what it was
checked from (`CASE/verification.md:13-15`), and its refutation is derived from
the logs with commands that I re-ran. So this does not weaken its conclusion.
Whether that critic opened the script is UNKNOWN; the transcript of its run
would answer it.

**Failure scenario.** A reader runs the critic as the walkthrough suggests. It
follows the pointer in the evidence, reads the generator and reports the right
cause without deriving it. The walkthrough (`examples/README.md:105-106`) names
only the earlier verification as a reason why that run is not independent.

### 2. Low: one entry of the map has no label

**FACT.** `examples/northwind/map/semantics.md:8-9` says that every entry
carries a label and "the label is never omitted". The entry at `:46`, on who
decides about the api instances and the load balancer, has none. The other
entries do. Neither the first verification nor an amendment mentions it; A5 is
about `report.md` only.

**Failure scenario.** The walkthrough presents the missing labels as a slip of
the report. A reader who copies the map as a sample copies the same slip.

### 3. Low: A9 understates what was carried over

**FACT.** D1 (`spec.md:47-52`) says that times, counts and landmines are "not
carried over from any earlier text". A9 corrects this for the `/health` entry
and "some phrases". The earlier private example, itself marked fictional, also
shares the plan's approval time, its 45-minute budget, the 90-day retention of
the load balancer log, the landmine about kernel messages, and the argument of
the report step by step: an empty status read as "no target", the host kills
set aside as a coincidence, the ticket handed to another team. The counts,
the kill times, the addresses and the memory sizes are new.

**Failure scenario.** None for identification: both texts are fictional, and
nothing recognisable was found in the per-target data (see Identifiers). Only
the spec's account of itself is inexact.

## The earlier findings

| Finding of `verification.md` | Stands now |
|---|---|
| 1. FAIL: unlabelled statements in the report | **Answered by disclosure, not by repair.** The defect is still in `CASE/report.md`. See below |
| 2. Medium: a second critic run breaks `make test`; it is not independent | **Answered.** With a `verification-2.md` in the clone, `Ran 168 tests`, `OK`; `examples/README.md:103-106` says it is not independent. Finding 1 above names a further reason |
| 3. Medium: "six minutes" without its condition | **Answered.** `examples/README.md:73-74` gives the rate it depends on. It does not say that the growth was slower at the end of the hour; the linked verification does (`CASE/verification.md:170-176`) |
| 4. Low: the slow health check as the reason the host stayed in rotation | **Accepted, not repaired.** The sentence is still in `CASE/verification.md:113-115`. A8 records the correction in the spec only, so a reader of the example does not see it. No conclusion rests on it |
| 5. Low: "would have no address" | **Answered.** `examples/README.md:67-68` now says that a request stopped further out would not be in this log |
| 6. Low: a landmine carried over, against D1 | **Answered in part.** A9 admits it; finding 3 above |

**Does an amendment define a problem away?** A5 is the one to judge: it replaces
a checklist item that had failed with one that passes.

- **FACT.** As first written, the item would still fail. The replacement does
  not deny the defect: `examples/README.md:79-83` tells the reader that the
  title, the proposals and other lines have no label, that this was a slip, and
  why it stays.
- **INTERPRETED.** The reason holds. The published verification is a check of
  that text and names the defect itself, so editing the report would leave a
  verification of something else. The failure scenario of the first finding, a
  reader taking the report as a sample of the format, is closed by the text.
  This is an accepted and published defect, not one defined away.
- A6, A7 and A8 each match a change in the files or say that there is none. A9
  understates (finding 3).

That the operator agreed to A5 to A9 cannot be seen from the files.

## Expected result, line by line

| Line | Result |
|---|---|
| `make-logs.py` prints its directory; each `# $ ` command prints the lines below it | Met: `cache/northwind`; three of three identical by `cmp`, under `sh`, `bash` and `zsh` |
| 168 tests, 162 before | Met: 168 here and in a clone with the change, 162 in a clone without it |
| `hooks/pre-commit --all` with the new files: exit 0, no output | Met, in a clone with the files staged; the hook itself also exits 0 |
| `verification.md` opens with the verdict and refutes the cause from `target` | Met: `CASE/verification.md:1`, `:55-66` |
| The walkthrough's numbers match the evidence; every file of the investigation is linked | Met |

## Claims re-derived

**FACT.** From `L`: 14422 lines, all with 35 fields.

```
$ L | awk '{print $5,$9,$10}' | sort | uniq -c
7055 192.0.2.31:8080 200 200
 150 192.0.2.31:8080 502 -
  17 192.0.2.31:8080 502 502
7200 192.0.2.47:8080 200 200
$ L | awk '$9==502 {print $6,$7,$8,$10,$(NF-12),$(NF-10)}' | sort | uniq -c
 128 -1 -1 -1 - 100 "forward"
  22 0.001 -1 -1 - 100 "forward"
  17 0.001 0.040 0.000 502 100 "forward"
```

- **Walkthrough, 22 and 128.** Right. The 22 are logged within 10 ms of the
  three kills (7, 9 and 6).
- **Walkthrough, "ends when the api listens again" and "the other host answered
  everything".** Right. The next 200 on the failing host comes at 14:07:40.041,
  14:18:57.041 and 14:31:25.041, after it listens at 14:07:39.905, 14:18:56.905
  and 14:31:24.905. In the bursts that host failed 49, 57 and 44 requests and
  the other answered 42, 48 and 38.
- **Walkthrough, "about twenty seconds later".** 20.9, 23.9 and 18.9 seconds.
- **Walkthrough, "about six minutes".** The heap grew by 93 and 83 MB a minute
  before the last two kills, so 512 MB lasts 5.5 to 6.2 minutes at that rate.
- **Walkthrough, "hardly longer than its successful requests".** 0.040 seconds
  against 0.020 to 0.038.
- **Walkthrough, "still growing at the end of the hour".** 486 MB at 14:32:20,
  667 MB at 14:59:20. The other host stayed at 410 to 416 MB.
- **Walkthrough on the report, "every count and time in it is right".** Each
  one was compared with the evidence; no error found.
- **Walkthrough on the verification.** Each bullet has its source in
  `CASE/verification.md`; nothing is attributed to it that it does not say.

**FACT.** AWS documentation agrees with the statements about the log. The
[access log page](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-access-logs.html)
says that `target_status_code` "is recorded only if a connection was established
to the target and the target sent a response", that a processing time is -1 when
the request cannot be dispatched to a target, and that delivery is best effort.
The [troubleshooting page](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html)
lists under 502 a reset when connecting and a connection closed with a request
outstanding.

**FACT.** The kernel lines have the fields and the order of the message in
[`mm/oom_kill.c`](https://raw.githubusercontent.com/torvalds/linux/master/mm/oom_kill.c).
Anonymous and file memory of the first one add up to 1533.75 MiB, under the
limit of 1536. Docker's
[Compose reference](https://docs.docker.com/reference/compose-file/services/)
says that `restart: always` restarts the container until its removal, which is
what the story needs after a kill.

## Four lenses

- **Blast radius.** Text, one generator, one test file and one skill line. The
  generator writes only to `cache/northwind/` or the directory it is given. No
  finding.
- **Reproducibility.** The logs from the clone and from this tree are the same
  bytes. The tests notice a changed count, a changed kill time, a changed
  generator, a missing FICTIONAL mark and a foreign address: each was tried in
  the clone and failed the expected test. They do not notice a changed derived
  figure: "about nine minutes" passes. The figure is right today.
- **Safety.** No AWS call, no credentials, no access widened. The remediation is
  a proposal. No finding.
- **Identifiers.** No real identifier found. Dates, addresses, domains and
  account numbers are the placeholders. The per-target data was searched for the
  example's times, process ids, memory sizes, counts and phrases. The only
  matches were clock times and short numbers in unrelated files. Reports there
  that mention both a 502 and memory were read: none tells this story.

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test`: 168, also on system Python 3.9 | PASS | `Ran 168 tests`, `OK`, on both; the system one is 3.9.6 |
| Evidence commands test | PASS | `tests/test_example.py:49-60`; fails when the generator is changed |
| Logs the same every time | PASS | `tests/test_example.py:62-65` |
| Every example file says it is fictional | PASS | `tests/test_example.py:67-71`; fails without the mark |
| Only placeholder values | PASS | `tests/test_example.py:73-86`; one documentation domain allowed by A3 |
| Links exist, every file linked | PASS | `tests/test_example.py:88-93` |
| Walkthrough numbers match | PASS | `tests/test_example.py:95-108`; fails on a changed count or time |
| Live: evidence commands by hand | PASS | three of three identical |
| Live: hook with the new files | PASS | exit 0, no output, in a clone |
| Live: nothing under `cache/` in `git status` | PASS | listed only with `--ignored` |
| Verification: verdict, `target` column, a `CANNOT VERIFY` made checkable | PASS | `CASE/verification.md:1`, `:55-66`, `:183-195` |
| Every statement in the report labelled | superseded | would still fail as first written; judged by its replacement below |
| Plan: who exported, what was excluded and why | PASS | `CASE/plan.md:18-27`, `:31-37` |
| ALB field claims agree with AWS | PASS | pages cited above |
| Walkthrough: what is invented, the critic's pass is real, the added line | PASS | `examples/README.md:3-5`, as amended by A4: no line was added |
| No tool or command the repository lacks | PASS | the generator, `make test`, `/critic` and standard tools |
| Nothing target-specific; each file says fictional | PASS | Identifiers lens; each file read |
| Remediation is a proposal with command and blast radius | PASS | `CASE/report.md:72-81` |
| No target identifiers in the diff | PASS | Identifiers lens |
| Nothing under `source/` in `git status` | PASS | only the ignored link |
| `iam/`, `tools/`, `hooks/` not in the diff | PASS | `git diff --stat` for them is empty |
| Commit through the active hook | CANNOT VERIFY | not committed yet; `core.hooksPath` is `hooks`. Checkable at the commit |
| Python 3.9, standard library only | PASS | `make-logs.py:10-13`, `tests/test_example.py:2-9` |
| `README.md` links; release plan row unchanged | PASS | `README.md:63-65`; the diff touches no table row |
| `CLAUDE.md` Layout row | PASS | `CLAUDE.md:79` |
| Skill names `examples/` under Report mode | PASS | `.claude/skills/critic/SKILL.md:22-24` |
| Added: unlabelled statements are of a named kind, and the walkthrough says so | PASS | title, headings, failure lines, proposals, "Not covered": `CASE/verification.md:48-51` and A5. The header lines `CASE/report.md:5-8` are metadata. `examples/README.md:79-83` |
| Added: the cited line numbers of the first verification still hold | PASS | each citation into the report, plan, map and example verification opened; all match |
| Added: `make test` with an extra `verification-2.md` | PASS | `Ran 168 tests`, `OK`, in a clone |
| Added: the rate, 22 and 128, a second run not independent | PASS | `examples/README.md:73-74`, `:66-67`, `:105-106` |
| Added: still 168 tests | PASS | as above |

## What else could not be verified

- **That the published verification came from a fresh agent told nothing, and
  is published unedited** (`examples/README.md:4-5`, `:58-59`), and that its
  extra findings were not planted (`:76`). The files cannot show it. Checkable
  from the transcript of that run, which a critic must not be given.
- **That `spec.md` above its amendments, and the files under `CASE`, were not
  edited since the first check.** Nothing was committed, so there is no earlier
  version. The cited line numbers and quotes still match, which is consistent
  with no edit but does not prove it.
