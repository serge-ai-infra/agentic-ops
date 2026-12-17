**Verdict:** DOES NOT SURVIVE

One checklist item fails: `report.md` holds statements without a label. The
example's central claim stands: the root cause is wrong, and the published
verification refutes it correctly.

The corrections: the label item, the walkthrough's "six minutes", and what it
says about running the critic again. No real identifier was found in the change.

Change mode, against `spec.md` as amended (A1 to A4) and `checklist.md`.
Commands were run from the repository root; anything that needed staging or an
extra file was run in a scratch clone. `CASE` is
`examples/northwind/investigations/2026-05-14-api-502`, and `L` is
`gzip -dc cache/northwind/alb/*.log.gz`.

## Findings

### 1. FAIL: statements in the report carry no label

**FACT.** The checklist asks that every statement in `report.md` carry a label
of `rules/evidence.md`. These carry none:

- `CASE/report.md:1` (title) and `:24` (heading): the requests "never reached"
  the application.
- `CASE/report.md:41` and `:58`, the "Failure it causes" lines.
- `CASE/report.md:74-81`, the proposals, including a blast radius that states
  what will happen.
- `CASE/report.md:85-89`, "Not covered".

Finding 3 (`:61-68`) also has no failure scenario. The published verification
reports the same defect (`CASE/verification.md:46-51`). No amendment relaxes
the item. D7 says the report is wrong on purpose, but names only the leaned-on
assumption, not missing labels.

**Failure scenario.** A reader takes the report as a sample of the format. The
statement that misleads most, the title, is the one without a label, and the
walkthrough (`examples/README.md:52-54`) does not mention that.

### 2. Medium: running the critic as the walkthrough says breaks `make test`

**FACT.** `examples/README.md:96-98` invites the reader to run `/critic` on the
example, which "writes a second verification beside the first". The test at
`tests/test_example.py:92` requires every file under `CASE` to be linked from
the walkthrough. In a scratch clone, adding a `verification-2.md` with a
correct verdict line and the FICTIONAL mark gave:

```
FAIL: test_links_in_the_walkthrough_exist
Ran 168 tests
FAILED (failures=1)
```

**FACT.** The second run is also not a blind one. The skill tells the critic
that if a `verification.md` exists, "read it, state whether the revision
answers it" (`.claude/skills/critic/SKILL.md:121-122`). The walkthrough says
only that the second file "need not word it the same way".

**Failure scenario.** A reader follows both instructions of "Check it yourself"
and gets a red test suite. Or they take the agreement of the second run as
independent, when that critic was told to read the first answer.

### 3. Medium: "about six minutes" lost its condition

**FACT.** `examples/README.md:70-71` says the fix "only delays the next kill by
about six minutes". The verification says so only "at that rate", the rate
before the second and third kills (`CASE/verification.md:159-163`), and gives a
slower one after the third restart (`:170-176`).

**FACT.** Re-derived from `cache/northwind/app/northwind-api-a.log`: 93 and 83
MB a minute before those kills, so 512 MB lasts 5.5 to 6.2 minutes. From
14:32:20 to 14:59:20 the heap went from 486 to 667 MB, 6.7 MB a minute, so
512 MB lasts about 76 minutes. The next kill is the one after the third
restart, where the slower rate is the last one seen.

**Failure scenario.** A reader dismisses the memory limit as worth six minutes.
On the latest data in the same log it is worth more than an hour.

### 4. Low: the published verification overstates why the host stayed in rotation

**FACT.** `CASE/verification.md:113-115` says a check every 15 seconds with two
failures to leave "is slower than a restart of 19 to 24 seconds". Two checks 15
seconds apart both fit into 19 to 24 seconds if the first falls early enough.
AWS takes the target out after that many consecutive failures, and checks run
at a fixed interval
([health checks](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html)).

**INTERPRETED.** With a random phase, that happens in roughly a quarter to over
half of such gaps. That the host stayed in rotation is a fact of the log; the
reason given is only possible. No conclusion rests on it, and the walkthrough
does not repeat it.

### 5. Low: "would have no address" holds only for a firewall on the load balancer

**FACT.** `examples/README.md:66` says a request blocked by the firewall "would
have no address". AWS documents `-` in `target:port` for a block by AWS WAF on
the load balancer
([access logs](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-access-logs.html)).
In this estate the firewall stands in front of the load balancer, in another
account (`examples/northwind/map/semantics.md:47-49`). A request blocked there
leaves no line at all, as the verification says (`CASE/verification.md:117-119`).

**Failure scenario.** A reader learns to look for a `-` that a firewall further
out never writes. The conclusion is the same either way.

### 6. Low: one landmine is carried over, against D1

**FACT.** `spec.md` D1 says the surrounding landmines are "not carried over
from any earlier text". The `/health` entry (`map/semantics.md:15-16`) has the
same claim and nearly the same words as an earlier, unpublished text, which is
also marked fictional. Some phrases of the plan and of the report's assumption
match it too. Times, counts of failures and addresses do not.

**Failure scenario.** None for identification: the entry is generic. The spec's
statement is not exact.

## Expected result, line by line

| Line | Result |
|---|---|
| `make-logs.py` prints its directory; each `# $ ` command prints the lines below it | Met: prints `cache/northwind`; all three outputs identical by `cmp` |
| 168 tests, 162 before | Met: 168 here and in the clone; 162 in a clone without the change |
| `hooks/pre-commit --all` with the new files: exit 0, no output | Met, in a clone with the files staged |
| `verification.md` opens with the verdict and refutes the cause from `target` | Met: `CASE/verification.md:1`, `:55-66` |
| The walkthrough's numbers match the evidence; every file of the investigation is linked | Met for the quoted numbers; see finding 3 for a derived one |

## Claims re-derived

**FACT.** From `L`: 14422 lines, all with 35 fields.

```
$ L | awk '{print $5,$9}' | sort | uniq -c
7055 192.0.2.31:8080 200
 167 192.0.2.31:8080 502
7200 192.0.2.47:8080 200
```

- The 150 without a status split into 128 with times `-1 -1 -1` and 22 with
  `0.001 -1 -1`; all have rule priority 100 and the action `forward`.
- Bursts: first 502 at 14:07:19.000, 14:18:33.000 and 14:31:06.000; last at
  14:07:39.502, 14:18:56.502 and 14:31:24.502; next 200 about 0.5 seconds after
  each. Inside them `northwind-api-a` failed 49, 57 and 44 requests and
  `northwind-api-b` answered 42, 48 and 38.
- The 17 took 0.040 seconds in the target; successes on that host took 0.020 to
  0.038.
- `northwind-api-b` stayed at 410 to 416 MB, with no warning or error line.

**FACT.** AWS documentation agrees with the log's field order, with
`target_status_code` as "recorded only if a connection was established to the
target and the target sent a response", with `waf` as the final action of a
rejected request, and with best-effort delivery. Its
[troubleshooting page](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html)
lists both a reset on connection and a close with a request outstanding as
causes of a 502.

**FACT.** The kernel lines have the format printed by `mm/oom_kill.c` in the
Linux source. Anonymous and file memory add up to about 1534 MiB, under the
limit of 1536. Docker's page on
[`docker compose up`](https://docs.docker.com/reference/cli/docker/compose/up/)
confirms that a changed configuration recreates the container, as proposal 2
says.

## Four lenses

- **Blast radius.** Documentation, one generator, one test file and one skill
  line. The generator writes only under `cache/northwind/` or the directory it
  is given. No finding beyond number 2.
- **Reproducibility.** A fresh clone with the change passes, and two runs of
  the generator give the same bytes. No finding beyond number 2.
- **Safety.** No AWS call, no write, no credentials. The example claims no
  access the harness lacks (`CASE/plan.md:18-19`).
- **Identifiers.** Dates, addresses, domains and account numbers are
  placeholders. Kill times, process ids, memory sizes and phrases of the
  example were searched for in the per-target data. The only matches were short
  numbers, common words and clock times inside large dense exports. Nothing
  recognisable was found.

## Checklist

| Item | Verdict | Evidence |
|---|---|---|
| `make test`: 168, also on system Python 3.9 | PASS | `Ran 168 tests`, `OK`, on both; the system one is 3.9.6 |
| Evidence commands test | PASS | `tests/test_example.py:48-59`; passes and checks that three ran |
| Logs the same every time | PASS | `tests/test_example.py:61-64` |
| Every example file says it is fictional | PASS | `tests/test_example.py:66-70`; also read by eye |
| Only placeholder values | PASS | `tests/test_example.py:72-85`; one documentation domain allowed by A3 |
| Links exist, every file linked | PASS | `tests/test_example.py:87-92`; see finding 2 |
| Walkthrough numbers match | PASS | `tests/test_example.py:94-107` |
| Live: evidence commands by hand | PASS | three of three identical |
| Live: hook with the new files | PASS | exit 0, no output, in a clone |
| Live: nothing under `cache/` in `git status` | PASS | listed only with `--ignored` |
| Verification: verdict, `target` column, a `CANNOT VERIFY` made checkable | PASS | `CASE/verification.md:1`, `:55-66`, `:183-195` |
| Every statement in the report labelled; counts and times match | FAIL | finding 1; the counts and times do match |
| Plan: who exported, what was excluded and why | PASS | `CASE/plan.md:18-27`, `:31-37` |
| ALB field claims agree with AWS | PASS | above; finding 5 is about which firewall |
| Walkthrough: what is invented, the critic's pass is real, the added line | PASS | `examples/README.md:3-5`, as amended by A4: no line was added |
| No tool or command the repository lacks | PASS | only `make test`, `/critic`, the generator and standard tools |
| Nothing target-specific; each file says fictional | PASS | identifiers lens |
| Remediation is a proposal with command and blast radius | PASS | `CASE/report.md:72-81` |
| No target identifiers in the diff | PASS | identifiers lens; the hook is silent |
| Nothing under `source/` in `git status` | PASS | only the ignored link |
| `iam/`, `tools/`, `hooks/` not in the diff | PASS | `git diff --stat` for them is empty |
| Commit through the active hook | CANNOT VERIFY | not committed yet; `core.hooksPath` is `hooks`. Checkable at the commit |
| Python 3.9, standard library only | PASS | `make-logs.py:10-13`, `tests/test_example.py:2-9` |
| `README.md` links; release plan row unchanged | PASS | `README.md:63-65`; the diff touches no table row |
| `CLAUDE.md` Layout row | PASS | `CLAUDE.md:79` |
| Skill names `examples/` under Report mode | PASS | `.claude/skills/critic/SKILL.md:22-24` |

## What else could not be verified

- **That the published verification came from a fresh agent, unedited, and that
  its extra findings were not planted** (`examples/README.md:4-5`, `:58-59`,
  `:73`). The files cannot show it. Checkable from the transcript of that run,
  which a critic must not be given.
- **That the spec above its amendments was not edited.** It was never
  committed, so there is no earlier version to compare.
