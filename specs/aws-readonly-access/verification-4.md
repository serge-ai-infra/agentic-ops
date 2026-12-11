**Verdict:** SURVIVES
No FAIL and no High finding. The three items `verification-3.md` raised as load-bearing (admin swap removing a foreign profile, orphan listing without `source`, Ctrl-D at a menu) are answered in code; two are also covered by tests. Five live items remain CANNOT VERIFY because they need the operator's terminal. What would make each checkable is listed at the end.

Scope: `git status --porcelain`. One tracked change, `.gitignore` (`SPEC.md` -> `/SPEC.md`). Untracked: `.claude/skills/{critic,spec}/SKILL.md`, `CLAUDE.md`, `Makefile`, `iam/{readonly-role,operator-user}.yaml`, `tools/aws-role.py`, `tests/test_*.py`, `specs/aws-readonly-access/*`. `.idea/` and `__pycache__/` are present but ignored (`.gitignore:28-29`).

There is no `rules/` directory (`ls rules`: "No such file or directory"), although `.claude/skills/critic/SKILL.md` names `rules/evidence.md` and `rules/aws-safety.md`. This check therefore uses `CLAUDE.md`, the spec and the checklist only.

Live calls:
- Only through the agent profile of the operator's test target (`agentic-ops-<target>`, read-only role), plus `make check TARGET=<target>`.
- Describe/list/get calls only. No write was attempted, not even one expected to be denied.
- `onboard`, `login` and `disconnect` were not run, and no TTY was faked. `~/.aws/config` was read for section and key names only.
- Statements marked **operator-reported** come from runs the operator made. The critic did not observe them.

## Previous findings (`verification-3.md`): answered?

1. **High: `disconnect` deletes the operator's own profile after an admin swap.** **Answered.** There are two independent guards:
   - Reconnect now rewrites the entry with `admin_profile_created=False` when it swaps in an existing profile (`tools/aws-role.py:930-931`).
   - `profiles_to_remove` (`:1255-1263`) removes only profiles that are flagged as created **and** named `agentic-ops-*`. `pick_profile` is only ever offered non-`agentic-ops-` profiles (`:922`), so a swapped-in profile can never match.
   - `test_only_own_sign_in_profiles_are_removed` (`tests/test_aws_role.py:286-294`) covers a stale flag with `admin_profile="default"`.
   - Gap: no test drives `reconnect` itself through the swap. The `:931` rewrite is checked by reading the code only.
2. **Medium: orphan cleanup lists connected targets' profiles when `source` is missing.** **Answered.**
   - `clean_orphans` returns before listing anything when `SOURCE` is not a directory (`:448-450`). This also covers a dangling symlink, because `isdir` follows the link.
   - `test_no_source_lists_nothing` (`tests/test_aws_role.py:326-334`) covers it.
3. **Low: Deny guard gaps.** **Not answered, by operator decision.** Live, `lambda list-versions-by-function`, `ec2 get-launch-template-data` and `ssm list-command-invocations --details` each answer "no identity-based policy allows" (refused because nothing allows them), not "explicit deny". The residual risk stays as `verification-3.md` stated it: a broader policy attached later would open these three.
4. **Low: stale comment and docstring.** **Answered.**
   - The docstring at `:20-24` describes `-admin` as a new sign-in, `-operator` as the operator user's sign-in when the admin is root, and says that an existing profile is never removed.
   - The comment at `:919-920` matches the code.
5. **Low: `README.md` is missing.** **Not answered, by operator decision** (a separate later item). `CLAUDE.md:4` still points to it.

Also still open from `verification.md`:
- Absolute paths in `credential_process` (`:752-754`): operator decision.
- The missing `rules/*.md`: unchanged.

Ctrl-D at a menu (`verification-3.md`, FAIL): **answered.**
- `select` maps `\x04` to `EOFError` (`:289-290`). In cbreak mode the terminal passes Ctrl-D through as a plain byte, because `ICANON` is cleared.
- `main` prints "stopped." (`:1356-1358`), and `finally` restores the terminal (`:294-297`).
- Operator-reported: Ctrl-D at the first arrow-key menu printed "stopped." and exited.

## Findings

### Low

1. **After an admin swap, the harness's own `-admin` profile is no longer removed by `disconnect`.**
   - Once Reconnect replaces `admin_profile` (`:931`), no entry names the old `agentic-ops-<target>[-<env>]-admin` profile.
   - `disconnect` removes only the profiles that are named in the entry (`:1314-1319`).
   - Failure scenario:
     - A root onboard is made through New sign-in, and later the root sign-in lapses.
     - At Reconnect the operator picks another profile.
     - `make disconnect` then leaves the root-bound `-admin` section in `~/.aws/config`.
     - It is removed only when the next `make onboard` offers it as an orphan (`:445-468`).
   - The harm is small: the profile is signed out, so its root session is no longer live. But for that path, D8's "removes the profiles" holds only up to that next onboard.
2. **In the same swap path, the operator profile is refreshed without asking.**
   - Applies to a non-root New-sign-in entry, where `operator == admin == ...-admin`.
   - If the admin probe fails and the operator declines the refresh, the swap makes `operator != admin`. The branch at `:982-989` then runs `aws login` on the old profile without a confirm.
   - This is a sign-in, not a write or an install, so no Rules item is violated. Noted only because the operator has just declined the same refresh.

No identifier findings. A grep of every untracked file and `.gitignore` found:
- 12-digit numbers: only `123456789012`, `111111111111` and `222222222222`;
- ARNs: only the format string at `:678`;
- IPs: only `192.0.2.0/24`;
- dates: only `2026-05-14` and the policy/template version strings;
- domains: only `example.com`, `signin.aws.amazon.com` and `raw.githubusercontent.com`;
- the operator's real target name: not present.

## Checklist

### Tests
- PASS. `make test`: `Ran 46 tests ... OK`.
- PASS. `tests/test_readonly_role.py`:
  - `:31-36`: read verbs only, no service-wide `*`.
  - `:43-55`: all 15 names in the checklist.
  - `:57-60`: 43200, which matches `iam/readonly-role.yaml:18`.
- PASS. `tests/test_aws_role.py`:
  - names: `:22-41`;
  - replace vs add: `:44-55`;
  - durations: `:58-68`;
  - session plan and deadline cap: `:75-112`;
  - "make login" in the messages: `:95-107`;
  - 12-digit account ID: `:37-41`.

### Live
- CANNOT VERIFY. `make onboard` with no arguments on a clean Mac. Code: `ask_names` `:1049-1072`, `finish_onboard` `:1108-1118`.
- PASS (code and test; not run live). Bad name, 11-digit ID and unknown region are each asked again through `ask_until` (`:1036,1045`, `:646-647`, `:743-744`, `:1007`; test `:230-239`).
- PASS (code and test; not run live). Wrong account:
  - the message is printed (`:660-662`);
  - `-admin` is signed out and removed (`:665-672`);
  - the menu comes back, including on a clean Mac (`:624-629`, test `:241-258`).
- PASS (code; not run live). Root, "no" to the operator user: `ensure_operator` returns `None` (`:795-796`), and onboard loops back to `sign_in` (`:1092-1096`).
- PASS (code and test; live operator-reported). Orphan cleanup:
  - only `agentic-ops-*` profiles that no entry names are listed (`:439-442`, test `:318-324`);
  - nothing is listed without `source` (`:448-450`, test `:326-334`);
  - removal comes after "yes" (`:458`);
  - operator-reported: three orphans were listed and removed on "yes".
  - Consistent with that: `~/.aws/config` holds four `agentic-ops-*` sections, and every one of them is named by an entry.
- PASS (code; live operator-reported). Ctrl-D: typed prompts raise `EOFError` (via `input`), and menus raise it from `:289-290`. Both reach `:1356-1358`.
- PASS (live). `make check TARGET=<target>` printed `<target> (agentic-ops-<target>), session 3m left, regions us-east-1:`, then four `OK` lines: assumes the role `arn:aws:sts::<account>:assumed-role/agentic-ops-readonly/agentic-ops`, can describe infrastructure, cannot read secrets, cannot read task definitions.
- PASS (code and tests; earlier live run). The messages at `:166-170` name `make login`. Live, the expired `prod` entry shows `FAIL no live session: run make login TARGET=<target> ENV=prod`. The profile itself was not exercised past its deadline, because the wrapper is pinned to the live profile.
- CANNOT VERIFY. Root onboard creates the user and `make check` passes. What can be seen:
  - both live entries have `operator_user: true`;
  - each operator profile is an `aws login` profile;
  - `make check` passes.
  
  The onboard run itself was not observed.
- PASS (code). `make login` with a root operator profile names `make onboard` (`:1138-1140`).
- PASS (code; earlier live run). `echo | make login` refuses: `need_tty` runs first (`:1122`, `:360-363`), then `die` exits 1. Not re-run here (operator-only command).
- CANNOT VERIFY. `DURATION=20m` renewal. Code: `:1171-1191`, plan `:143-153`.
- CANNOT VERIFY. Reconnect with the admin signed out. Code: `:918-931` offers existing profiles, refuses another account or the operator user (`:926-929`), and recreates nothing. Low 1 and Low 2 apply to this path.
- PASS (code; not run live). Browser signed in as the operator user:
  - the warning comes before the refresh (`:905-907`);
  - an admin bound to the operator user is marked ✗ with the repair steps (`:914-921`).
- PASS (code; live operator-reported). Healthy Reconnect:
  - Code: no deploy on `same` (`:944-945`), no password path while the operator probes OK (`:962-963`), and regions are not asked (`:1009-1012`). The entry is replaced through `merge_entry` (`:1027`).
  - Operator-reported: every line ✓, with no question.
  - Observed: `aws.json` holds one entry per env.
- PASS (code; not run live). `REGIONS=`:
  - a valid list is marked ↻ and saved (`:1000-1003,1026`);
  - the agent profile region follows `regions[0]` (`:1019`);
  - a typo or a region that is not enabled is asked again (`:1004-1008`).
- PASS (code; live operator-reported). Template drift:
  - Code: "template differs", then an update after "yes", or "template current" (`:940-945`, `:876-885`).
  - Operator-reported: drift was shown and updated on "yes", and a later Reconnect was all ✓.
  - Observed: the role stack is `UPDATE_COMPLETE`. The deployed template could not be compared, because the role has no `cloudformation:GetTemplate` and answers "no identity-based policy allows".
- PASS (code; not run live). Operator signed out: the menu's first option is the existing password (`:976-978`). A reset happens only on "I forgot", and replacing an existing password needs "yes" (`:774`).
- CANNOT VERIFY. `make disconnect`. Code: `:1293-1332`.
- PASS (code and tests). An entry without `stack_region`:
  - the stack is found in another region (`:829-851`, test `:302-307`);
  - a role still in IAM is reported, the run exits non-zero, and everything local is kept (`:1285-1287,1307-1310`, test `:309-314`).

### Rules
- PASS. The agent profile holds only `credential_process` and `region` (live key names; `:755-757`).
- PASS. `tests/test_operator_user.py:16-31` and `iam/operator-user.yaml:22-35`.
- PASS. The temporary password goes through a `mkstemp` file and `--cli-input-json file://` (`:776-784`).
- PASS. No `CreateAccessKey` anywhere. `aws_access_key_id` is only read (`:316`).
- PASS. Every write and install comes after a typed "yes":
  - brew `:519,528,538`
  - role deploy `:692`
  - operator deploy `:795`
  - stack update `:879`
  - password replace `:774`
  - delete `:1305`
  - orphan removal `:458`
- PASS. `need_tty` guards onboard, login and disconnect (`:1076,1122,1294`). `make check` ran here without a TTY.

### Invariants
- PASS. No target identifiers (grep above).
- PASS. `source` is a gitignored symlink (`.gitignore:2`), and `git status` shows nothing beyond the change.
- PASS. `session.json` and `session-prod.json` are `-rw-------`, and `write_private` uses 0600 (`:408-415`). The `.lock` files next to them are 0644 and empty; they hold no credentials.

### Docs
- PASS. The docstring (`:1-46`) and `make help` (`Makefile:7-24`) describe onboard, login, check, disconnect, test, `TARGET`, `ENV`, `DURATION` and `REGIONS`.
- PASS. `CLAUDE.md:9` says `make onboard`.

## Expected result, line by line
- `make test`: matches.
- `make onboard`: not observed.
- `make check`: matches (live).
- After DURATION: matches (code and tests; earlier live run).
- `echo | make login`: matches (code; earlier live run).
- Reconnect: matches per code and the operator's report.
- `make disconnect`: not observed. The verification-3 High is closed; Low 1 applies after an admin swap.
- `git status`: matches.

## What would make each CANNOT VERIFY checkable
Operator transcripts, with account IDs redacted and kept under `source/`:
1. `make onboard` with no arguments, on a Mac with no AWS profiles.
2. A root onboard through New sign-in, ending in `make check`.
3. `make login DURATION=20m`, plus an agent call at about 16m (cache `Expiration` before and after) and another after 20m.
4. Reconnect with the admin signed out, then picking another existing profile, then the resulting `aws.json` entry (flags only).
5. `make disconnect`, followed by an admin's read-only `iam get-role` / `iam get-user`, and the `agentic-ops-*` section names left in `~/.aws/config`.
