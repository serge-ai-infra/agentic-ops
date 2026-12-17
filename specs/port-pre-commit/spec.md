# Spec: port-pre-commit

## Goal

A commit that carries per-target data, a credential or a real-looking AWS
identifier is refused before it exists, by a hook the repository ships and a
test suite covers. Today that check is a manual search before each commit.

## Non-goals

- Reading a hostname, a personal name or a naming scheme out of prose. The hook
  catches mechanical mistakes; keeping target data under `source/` stays the
  control, and `/critic` stays the reader.
- Matching target names (the directory names under `source/`) as words: a short
  name collides with ordinary text. Operator's decision.
- Enforcing "commit only with zero FAIL": the hook cannot know which revision a
  verification saw. It stays a rule in `CLAUDE.md`. Operator's decision.
- Scanning history, or rewriting it. The hook reads what is staged.
- Server-side enforcement, CI, a `commit-msg` or `pre-push` hook.
- Installing the hook without the operator: `core.hooksPath` is local git
  configuration and changing it is the operator's command.

## Affected

- `hooks/pre-commit` (new): Python 3.9, standard library, executable, no
  extension.
- `tests/test_pre_commit.py` (new).
- `Makefile`: target `hooks`.
- `tools/aws-role.py`: one `NOTE` line in `make check` when the hook is not
  active.
- `tests/test_aws_role.py`: a test for that line.
- `CLAUDE.md`: Layout row, a line under "Only after the operator's yes".
- `docs/install.md`: the install step and what the hook refuses.
- `.claude/skills/map/SKILL.md`, `docs/install.md`: two wording leftovers from
  `specs/map-gaps/verification-2.md` (step 5).
- `specs/port-pre-commit/`: this spec, its checklist, its verification.

## Decisions

- **D1. Python, not shell.** The legacy hook is a shell script and has no
  tests. The repository's convention is Python 3.9 and stdlib `unittest`; the
  hook's rules are pure functions over a list of staged paths and a list of
  added lines, and are tested as such.
- **D2. What is read.** Staged paths from `git diff --cached --name-only -z`
  (`-z`: git quotes non-ASCII paths, and a quoted path does not match a
  prefix), and added lines from `git diff --cached -U0`. Removed and unchanged
  lines are not judged: old content is not this commit's fault, and deleting an
  identifier must be possible.
- **D3. Paths refused** (ported): anything at or under `source`; anything under
  `cache/`, `evidence/`, `workdir/`; any file whose name ends in an archive,
  dump, database or key extension (`gz tgz zip tar bz2 xz 7z db sqlite sqlite3
  sql dump pem p12 pfx jks keystore key`). The diff of such a file is "Binary
  files differ", so the line rules below cannot read it.
- **D4. Credentials refused** (ported): AWS access key ids (`AKIA`, `ASIA`),
  an assignment to `aws_secret_access_key`, a PEM private key header, GitHub and GitLab
  tokens, Grafana service tokens, a JWT.
- **D5. Identifiers refused** (new), in added lines and in staged path names:
  - a 12-digit number bounded by non-digits, other than `123456789012` and a
    single digit repeated twelve times (test fixtures use those);
  - an ARN whose account field is such a number;
  - an AWS resource id of real length: a known prefix (`i`, `sg`, `vpc`,
    `subnet`, `rtb`, `igw`, `nat`, `eni`, `vpce`, `ami`, `vol`, `snap`, `acl`,
    `eipalloc`, `tgw`, `pl`) followed by `-` and exactly 8 or 17 hex digits;
  - the account id of any connected target, read from `source/*/aws.json`,
    anywhere in a line, also inside a longer string. No `source/` → this rule
    has nothing to match and says nothing.
- **D6. The message names the place, not the secret.** Each refusal prints the
  rule, the path and, for line rules, the line number in the new file. A
  matched credential is not echoed. A matched identifier is: it is already on
  the operator's screen and they have to find it.
- **D7. Every finding is reported, then exit 1.** The hook does not stop at the
  first rule: one run lists everything.
- **D8. `--all`.** `hooks/pre-commit --all` applies the same rules to every
  tracked file as it is in the working tree, for a check outside a commit.
  Without arguments it is the hook.
- **D9. The way out is `--no-verify`, and it is the operator's.** No inline
  allow marker, no allowlist file: a false positive is rare enough to be
  handled by hand, and a marker would be the first thing copied next to a real
  value. `CLAUDE.md` says the agent uses `--no-verify` only after a "yes".
- **D10. Installation is one command, and its absence is visible.**
  `make hooks` runs `git config core.hooksPath hooks` and prints the result.
  `make check` adds `NOTE  pre-commit hook is not active: run make hooks` when
  `core.hooksPath` is not `hooks`; it never fails on it.
- **D12. The tree passes its own hook.** No tracked file, this spec and the
  tests included, holds a literal the hook refuses: the tests assemble refused
  values at run time from parts, and prose describes them instead of quoting
  them.
- **D11. Not a git repository, or git missing** (`--all` outside a clone): the
  script exits 2 with one line. It never passes silently.

## Expected result

- `make test` passes; the count grows from 126 by the tests in the checklist.
- `make hooks` prints `OK    pre-commit hook active (core.hooksPath = hooks)`.
- `hooks/pre-commit --all` on the current tree: exit 0, no output.
- In a scratch clone with the hook active:
  - a staged file with a line containing an invented 12-digit number that is
    not a placeholder → refused, exit 1, the line names the file and line
    number;
  - a staged `source/northwind/aws.json` (forced with `git add -f`) → refused;
  - a staged `dump.sql.gz` → refused;
  - a staged line `AKIA` plus 16 capitals → refused, and the output does not
    contain those 16 characters;
  - a staged line with `123456789012`, `vpc-1`, `subnet-pub` → accepted;
  - removing a line that holds such a number → accepted.
- `make check` with `core.hooksPath` unset shows the `NOTE` line and exits as
  it did before.

## Steps

1. `hooks/pre-commit`: D2 to D9, D11. `tests/test_pre_commit.py`.
2. `Makefile` target `hooks`; `tools/aws-role.py` note in `make check`;
   its test.
3. `CLAUDE.md`, `docs/install.md`.
4. Live: `hooks/pre-commit --all` on the tree; the scratch-clone cases of
   Expected result. The operator runs `make hooks`.
5. Leftovers of `specs/map-gaps/verification-2.md`: finding 1 (the skill names
   `not_covered.skipped` beside `denied` for an environment scanned before the
   keys existed) and the second cosmetic item (the guide's list of mapped kinds
   names endpoints, peering, target groups, Kubernetes clusters and subnet
   groups). Wording only.
6. `/critic port-pre-commit`. Commit only with zero FAIL, with the hook active.

## Rollback

- Before the commit: `git checkout -- <path>` and remove the new files.
- After: `git revert <commit>`.
- The operator's machine: `git config --unset core.hooksPath`. With the path
  set and `hooks/` removed, git runs no hook; nothing breaks.

## Risks

- **False positives.** Any 12-digit number is refused: an epoch in
  milliseconds is 13 digits and passes, a phone-like number or a long counter
  does not. The only way out is `--no-verify`, which skips every rule at once.
- **False negatives are the larger risk.** A hostname, a domain, a personal
  name, a resource name, an IP address and a date pass. The hook must not be
  read as "the diff is clean"; `docs/install.md` says so in those words.
- **An inactive hook is silent.** A fresh clone has no `core.hooksPath`. The
  `make check` note appears only when someone runs `make check`.
- **The rule for connected accounts reads `source/`.** A broken `aws.json`
  must not crash the hook into exit 0 or block every commit: it is reported as
  a `NOTE` and the other rules still run.
- **The hook judges added lines only.** An identifier already in a tracked
  file stays until someone edits that line; `--all` is the tool for that.

## Amendments after verification.md

Added after sign-off, with the operator's approval, in answer to findings 1 to
8 of `verification.md`. Nothing above is edited.

- **A1 (findings 1, 2).** D2 is tightened. A line ends at a newline and
  nowhere else. Added lines are found by the hunk header's counts, never by
  how a line looks, and one diff is taken per staged path, so no path is read
  out of a header. NUL bytes are dropped from a line before it is judged.
- **A2 (findings 7, 8).** The diff is taken with its format pinned
  (`--text`, `--no-textconv`, `--no-ext-diff`, `--no-renames`,
  `--inter-hunk-context=0`, a literal pathspec), so what git would call
  binary is read and the operator's git configuration does not change the
  result. `--all` reads every tracked file the same way; a file with a NUL
  byte is no longer skipped.
- **A3 (finding 3).** The tests remove every `GIT_*` variable and the
  operator's git configuration before they touch git. The hook itself keeps
  its environment: git hands it the index to judge through it.
- **A4 (finding 4).** `make check` calls the hook active only when
  `core.hooksPath` is `hooks` and `hooks/pre-commit` is an executable file.
- **A5 (finding 5), extends D4.** Also refused: the secret access key and the
  session token in environment, YAML and JSON forms when a value of 16 or
  more characters follows; a fine-grained GitHub token; a PGP private key
  block. Naming the variable without a value passes.
- **A6 (finding 6), extends D5.** A 12-digit number in three groups of four
  joined by hyphens or spaces is judged as the number. A resource id is
  refused also after a hyphen (inside a name, or as the tail of a compound
  id). More prefixes: `pcx`, `lt`, `sgr`, `dopt`, `vgw`, `cgw`, `vpn`, `fs`,
  `eipassoc`, `rtbassoc`, `tgw-attach`, `vpce-svc`, `eni-attach`; 29 in all.
- **A7 (finding 7), extends D3.** Refused by name: `.env`, `.env.<anything>`,
  and `id_rsa`, `id_dsa`, `id_ecdsa`, `id_ed25519`.

Not done, and added to Risks:

- Other secret formats, other private key file names, infrastructure state and
  variable files, document and spreadsheet exports, further archive formats:
  the lists stay lists, and something outside them passes.
- Content that arrives by merge, pull, cherry-pick or rebase is not judged,
  nor is a commit message.
- `core.hooksPath` set on a branch where `hooks/pre-commit` differs: the hook
  that runs is the checked-out one.

Expected result is unchanged, except that the test count is 153.

## Amendments after verification-2.md

Added after sign-off, with the operator's approval, in answer to findings 1 to
5 of `verification-2.md`. Nothing above is edited.

- **A8 (findings 1, 2), replaces the per-path diff of A1 and A2.** Staged
  content is read by blob id, taken from `git diff --cached --raw`: an added
  file whole, a changed one as the diff of its two blobs. No path is passed
  back to git, so pathspec settings and the encoding of a name cannot hide a
  file. A changed file for which git shows no diff stops the hook with exit 2.
  Mode-only changes and submodule commit ids carry no content.
- **A9 (finding 3).** The path rules of D3 and A7 ignore case.
- **A10 (finding 5).** Two paragraphs of `docs/install.md` are rewrapped. The
  other cosmetic items stand.

Added to Risks (finding 4): a linked worktree has no `source/`, so there the
connected-account rule has nothing to match. A 12-digit number standing on its
own is still refused; one embedded in a longer run of digits is not.

Expected result is unchanged, except that the test count is 157.
