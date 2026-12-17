**Verdict:** SURVIVES WITH CORRECTIONS

Worst finding: as the hook (not under `--all`), an added line is cut at a form feed, a lone carriage return or another of Python's line-boundary characters, and everything after the cut is never judged, so a commit carrying an identifier on such a line is accepted (finding 1, medium).

Corrections: no checklist item fails and every line of Expected result holds, but two defects in how the hook reads the staged diff (findings 1 and 2) let an added line through unjudged, against D2 and D5 as written, and that changes what has to be fixed before the hook is relied on; the remaining findings are low or cosmetic.

Change mode, fresh context, artifacts only. First verification of this spec. Scope: the uncommitted diff of six tracked files (`.claude/skills/map/SKILL.md`, `CLAUDE.md`, `Makefile`, `docs/install.md`, `tests/test_aws_role.py`, `tools/aws-role.py`) plus the untracked `hooks/`, `tests/test_pre_commit.py` and `specs/port-pre-commit/`. One other untracked spec directory was left out as instructed. Nothing in the repository was staged, committed or reconfigured; this file is the only one written. Every refused value used below was invented, lived only in throwaway repositories outside the tree, and is described here instead of quoted.

## Checklist

### Tests

- PASS — `make test` passes: `Ran 145 tests`, `OK`, exit 0; the same under the system interpreter, Python 3.9.6. FACT: 126 before (`specs/map-gaps/verification-2.md:22`), plus 18 `def test_` in `tests/test_pre_commit.py` and one more in `tests/test_aws_role.py` (58 at `HEAD`, 59 now).
- PASS — `test_a_path_under_source_is_refused`: `tests/test_pre_commit.py:47-50`; `source`, a file under it, a non-ASCII name under it; three look-alikes pass.
- PASS — `test_tool_output_directories_are_refused`: `:52-55`; the three directories, and a bare file of that name or the same name deeper passes.
- PASS — `test_archives_dumps_and_keys_are_refused_by_name`: `:57-62`; loops over `h.CARRIERS` in lower and upper case and pins its length at 18, the count of D3.
- PASS — `test_credentials_are_refused_and_not_echoed`: `:66-72`; eight samples over the seven patterns of D4 (both access-key prefixes); the rendered report never contains the sample.
- PASS — `test_a_twelve_digit_number_is_refused`: `:74-78`; four boundings refused, 13 and 11 digits pass.
- PASS — `test_the_placeholder_account_and_repeated_digits_pass`: `:80-83`, also when the placeholder is listed as a connected account.
- PASS — `test_an_arn_with_another_account_is_refused`: `:85-87`, two partitions.
- PASS — `test_resource_ids_of_real_length_are_refused`: `:89-97`; every prefix with 8 and with 17 hex digits, the list pinned at 16; `vpc-1`, `subnet-pub`, `sg-web` pass. It also pins that a listed prefix preceded by a hyphen passes (`:95`); see finding 6.
- PASS — `test_a_connected_account_id_is_refused_inside_a_longer_string`: `:99-111`; ids read from a temporary `northwind/aws.json`.
- PASS — `test_no_source_directory_is_not_an_error`: `:113-115`.
- PASS — `test_a_broken_state_file_is_a_note_and_other_rules_still_run`: `:117-129`; two broken files give two notes, the good one is still read, a finding is still produced.
- PASS — `test_identifiers_in_path_names_are_refused`: `:131-134`.
- PASS — `test_only_added_lines_are_judged`: `:172-183`; a temporary repository, adding refused, removing the line accepted, removing the file accepted.
- PASS — `test_every_finding_is_reported_before_exit_1`: `:185-198`; four rules in one run.
- PASS — `test_a_finding_names_path_and_line`: `:136-144`.
- PASS — `test_all_mode_reads_every_tracked_file`: `:200-213`.
- PASS — `test_outside_a_repository_exits_2`: `:215-223`; one line.
- PASS — `test_the_hook_file_is_executable_and_starts_with_python3`: `:225-233`; also runs the file as a program.
- PASS — `test_check_notes_an_inactive_hook_and_never_fails_on_it`: `tests/test_aws_role.py:498-515`.
- PASS, with a limit — "none touches this repository's index": true as `make test` is normally run (`git status --short` identical before and after). Not true when git has exported its own variables into the environment; finding 3.

### Live

- PASS — `hooks/pre-commit --all` here: exit 0, no output. The new files are untracked here, so the same was run in a scratch clone with the whole change staged, and again after committing it: exit 0, no output, both times.
- PASS, with a limit — `make hooks`: not run, by instruction. FACT: `git config core.hooksPath` here prints `hooks`; `make -n hooks` in a scratch clone prints the recipe of `Makefile:27`, and that shell line run verbatim there printed `OK    pre-commit hook active (core.hooksPath = hooks)`, after which `git config core.hooksPath` printed `hooks` (empty before).
- PASS — scratch cases, each through a real `git commit` in its own new repository with the hook active:
  - a line with an invented 12-digit number: exit 1, `note.md:3  identifier: 12-digit number` and the number;
  - `source/northwind/aws.json` forced with `git add -f`: exit 1, `per-target data: under source/`;
  - `dump.sql.gz`: exit 1, `archive, dump or key file`;
  - an access-key-shaped line: exit 1, `k.md:2  credential: an AWS access key id`; the 16 characters occur 0 times in the output;
  - `123456789012 vpc-1 subnet-pub`: exit 0, committed;
  - removing a line that held the number: exit 0, committed.
  Also: `git commit -a` and `git commit <path>` are both refused (the hook reads the index git hands it), and a commit from a subdirectory is refused with the path from the top.
- PASS — `make check` here: with `core.hooksPath` as set, no hook line; with the setting overridden to empty for that one process through git's environment configuration (nothing written), the last line of the script's output is `NOTE  pre-commit hook is not active: run make hooks`. The two outputs differ in that line only. Exit code identical in both, non-zero because both connected targets answer `FAIL  no live session`; `tools/aws-role.py:1344-1346` adds a `say` and leaves `return 1 if failed else 0` as it was.
- PASS — `make help` lists `make hooks       Operator, once per clone: ...`.

### Rules

- PASS — placeholders: `hooks/pre-commit:60-62` is the only exception, used at `:88`, `:92`, `:96`; no marker, no allowlist file, no environment switch anywhere in the file.
- PASS — `grep -n "aws \|boto\|subprocess" hooks/pre-commit` gives `:33` (the import) and `:161` (`git`). The only file read outside the index and the tracked files is `source/*/aws.json`, of which the `account` field alone is used (`:124-125`). FACT: the two state files present hold no secret, only profile names, regions and a role reference.
- PASS — `CLAUDE.md:37-38`: `git commit --no-verify` under "Only after the operator's yes".
- PASS — `CLAUDE.md:14-15` names `make hooks` as the operator's; `Makefile:26` help starts with "Operator".

### Invariants

- PASS — identifiers. By pattern, over the added lines of the diff and the four new files: the only 12-digit numbers are `123456789012` and two repeated digits; no IPv4-shaped value, no domain but `example.com`, no ARN with another account, the one date is the placeholder inside a fixture timestamp. By value: about 8200 tokens taken from the state, map and semantics files of the three targets, intersected with the words of the change: every shared token is an ordinary word or a file name of this repository; the three target names occur zero times. The refused test values are assembled at run time and declared invented (`tests/test_pre_commit.py:3-4`, `:27-39`); none equals a connected account id.
- PASS — `git status --short` lists nothing under `source/`.
- CANNOT VERIFY — "the commit is made with the hook active and without `--no-verify`": the commit does not exist yet. What can be said: the whole change, staged in a scratch clone with the hook active, committed with exit 0 and no output; this file was added there afterwards and passed as well.
- PASS — Python 3.9.6 runs the suite; imports are `glob json os re subprocess sys` in the hook and standard-library modules in the test.
- PASS — D12: the hook and `--all` are silent over `tests/test_pre_commit.py` and `specs/port-pre-commit/` staged, and committed, in the scratch clone.
- PASS — `git diff --stat -- iam tools/aws-scan.py` is empty.

### Docs

- PASS — `CLAUDE.md:76`, the `hooks/` row.
- PASS — `docs/install.md:17` (install step), `:21-23`, `:105-123`: what is refused, and "It does not read hostnames, domains, names of people or resources, addresses or dates, so a clean run is not proof that a diff is clean."
- PASS — `.claude/skills/spec/SKILL.md:68` names `hooks/pre-commit`; the file is not in the diff.
- PASS — step 5: `.claude/skills/map/SKILL.md:54-55` names `not_covered.denied` and `not_covered.skipped`; `docs/install.md:67-70` lists endpoints, peering, Kubernetes clusters, target groups and subnet groups. The one test that reads that passage (`tests/test_map_skill.py:74`) asserts words that are unchanged, and passes.

## Expected result, line by line

- `make test` passes, 126 plus the checklist's tests: holds, 145 = 126 + 19.
- `make hooks` prints the `OK` line: holds for the recipe; not run here (see Live).
- `hooks/pre-commit --all` on the tree, exit 0 and no output: holds, also with the change tracked.
- The six scratch cases: hold, four refusals and two acceptances, as listed under Live.
- `make check` with `core.hooksPath` unset shows the `NOTE` and exits as before: holds.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL. Findings 1 and 2 contradict D2 ("added lines" are what is read) and D5 (identifiers refused "in added lines") as the spec states them; no test covers either.

1. **Medium. An added line is cut at any character Python treats as a line boundary, and the rest is dropped.** FACT: `hooks/pre-commit:106` splits the diff with `str.splitlines()`, which also breaks at form feed, vertical tab, a lone carriage return, the three information separators, the next-line control character and the two Unicode line and paragraph separators; the piece after the break does not start with `+`, so `:113` skips it. Reproduced through real commits with the hook active, in new repositories: a text file whose second line is a form feed followed by an invented 12-digit number: commit exit 0, nothing printed; a line holding a carriage return in the middle and the number after it: commit exit 0. Through `main()` in temporary repositories the same for vertical tab and the two Unicode characters. `--all` on the first of those repositories does refuse it (`:186` judges every piece), with the line number shifted by one, so the two modes disagree about the same file. Failure: text extracted from a paged document (a form feed opens each page) or pasted terminal output with in-place progress (carriage returns) carries an account id on such a line into a commit the hook reports as clean. A file with ordinary CRLF endings is judged correctly.
2. **Medium to low. A content line that starts with two plus signs and a space is read as a file header.** FACT: such a line arrives as `+++ ` plus the text, `hooks/pre-commit:107-109` takes it for the new-file header at any point of the diff, so the line itself is never judged and later findings of that file are printed under the wrong path. If the text after the two plus signs is `/dev/null`, `:109` sets the path to none and `:113` skips every later added line of that file. Reproduced: a file with such a line holding the number: commit exit 0 with the hook active; the `/dev/null` form followed by an ordinary line with the number: exit 0 through `main()`; `--all` refuses both. Failure: rarer than finding 1 (the lines of a combined diff pasted into a note start this way), but it is a hole in the parser, not in a rule.
3. **Low to medium. The new tests write into whatever repository git's environment names.** FACT: `tests/test_pre_commit.py:158-160` passes `os.environ` through with only the global and system configuration blanked, and `hooks/pre-commit:161` passes it whole. Reproduced on throwaway repositories only: with `GIT_DIR` exported and pointing at a victim repository, `python3 -m unittest tests.test_pre_commit` left two commits named `seed` on the victim's branch, replaced its `user.email` with the test's, and staged the test's files in its index (2 tests failed, which is the only signal); run from a commit hook during `git commit -a`, where git exports an absolute `GIT_INDEX_FILE`, 3 tests failed, 1 errored and the commit aborted with `error: invalid object ... Error building trees`. OBSERVED with this git (2.54): `git rebase -x` in a linked worktree exports `GIT_DIR` to the command it runs; in the main worktree it does not. Failure: `git rebase -x 'make test'` in a linked worktree, or `make test` called from a hook later, puts `--no-verify` commits on the real branch. Under a plain `make test` nothing leaks; that is why the checklist's sentence passes with a limit.
4. **Low. `make check` reports the setting, not the hook.** FACT: `tools/aws-role.py:1316-1322` compares `core.hooksPath` with `hooks` and looks at nothing else. Reproduced in new repositories with the setting in place: with `hooks/pre-commit` not executable, a commit holding the number went through (git prints a hint and continues); with the `hooks` directory absent, as on any branch older than this change, it went through with no message at all. In both `hook_active()` is true, so no `NOTE`. This is the "configured is not effective" family of `rules/evidence.md`; the spec's Rollback mentions the second case as harmless, and for the commit it is, but the reminder D10 relies on is silent exactly then.
5. **Low. Credential forms that pass, each tried.** `hooks/pre-commit:42` is case-sensitive and wants an equals sign: the upper-case environment-variable form of the secret key, the YAML form with a colon and the JSON field of a credentials answer all pass; so does a session token assignment. `:44` does not know the fine-grained GitHub token prefix. A PGP private key block passes (`:43`). INTERPRETED: the first group is usually caught anyway because the key id sits beside it and `:41` matches; a secret pasted alone is not. The patterns match D4 literally, so this is a limit of the spec, recorded because `docs/install.md:111-112` reads broader ("an AWS access key", "a GitHub ... token").
6. **Low. Identifier forms that pass, each tried.** (a) An account id written in groups of four with hyphens or spaces passes both the 12-digit rule and the connected-account rule (`hooks/pre-commit:51`, `:89`). (b) `:53` forbids a hyphen before the prefix, which the spec does not ask for: compound ids in which a listed prefix follows another word (transit gateway route tables and attachments, endpoint services, interface attachments) pass, and `tests/test_pre_commit.py:95` pins a name-embedded security group id as passing. (c) Kinds outside D5's list pass: peering connections, launch templates, security group rules, DHCP option sets, route table and address associations, VPN and customer gateways, file systems. The scanner of this harness collects peering. Measured against the three real maps, in memory, values never printed: every id-shaped token of a listed kind was refused (ten kinds in the largest map, 301 tokens; 15 in the second), 289 of 1380 lines of the largest map are refused, and the only id-shaped tokens that passed were three that are parts of names. So for today's estates (b) and (c) are not yet observed; they are what the list would miss in an estate that has those kinds.
7. **Low. Content the hook cannot read passes without a word.** Reproduced: a text file saved as UTF-16 holding the number, a file with one NUL byte, and an office-document-shaped binary with an extension outside D3's list each commit with exit 0 and no output; so does any file matched by a `-diff` attribute or a configured `textconv` driver (through `main()`; `--all` reads the working file and refuses the last two). D3 says why the listed extensions are refused by name ("the line rules below cannot read it"); the same is true of every binary diff, and nothing notes it. Not refused by name either, each tried: a private key file with no extension, a dotenv file, state and variable files of infrastructure tools, document and spreadsheet exports, three further archive formats. Their text, where text, is still judged line by line.
8. **Cosmetic.**
   - Labels depend on the operator's git configuration (`hooks/pre-commit:109`, `:161`): with `diff.mnemonicPrefix` the path is printed with a leading `i/`; with `diff.noprefix` a file under a directory named `b` loses that segment; a path containing a tab is printed quoted with its prefix; with `diff.interHunkContext` the line number is wrong (3 printed for line 6), because `:113-115` counts only added lines. The finding is raised in every one of these cases; only where it points is off.
   - With `diff.mnemonicPrefix` in the global configuration, two tests of `tests/test_pre_commit.py` fail: the test blanks the global configuration for its own git calls (`:159`) but not for the hook's.
   - `docs/install.md:70` is 87 characters in a paragraph wrapped at 80; `spec.md` lists D12 before D11.

Nothing found, having looked: the first commit of a repository (no `HEAD`); renames (the new name is judged, deleting a file whose name holds an identifier is accepted); a missing final newline; Latin-1 bytes; names with spaces and non-ASCII names; forced colour in the configuration; a commit from a subdirectory; an identifier bounded by letters, underscores, quotes, slashes or a registry host name; a connected account id inside a longer digit run; an id followed by a dot, underscore or hyphen; a number or id reported twice; a broken state file (a note, other rules still run); the real state files (two connected accounts read, no note); a failing git call inside the hook (by reading `hooks/pre-commit:164-165` and `:199-202`: exit 2, so the commit is refused, never a silent pass; run only for the outside-a-repository case).

Not covered, and why: content that arrives by merge, pull, cherry-pick or rebase, and the commit message, because the spec's Non-goals exclude other hooks and history; hostnames, addresses, names and dates, because the spec excludes prose (in the largest real map 185 of the 1091 lines the hook lets through hold an address-shaped value and 29 a hostname-shaped one, which is the size of what "not a reader" leaves to the reviewer); Windows and case-insensitive path handling.

## Lenses

- **Blast radius** — once the operator has run `make hooks`, every commit in that clone runs the script; its failure modes refuse (exit 1 or 2) except the two of finding 4, which run nothing. `make check` gains one local `git config` call and one possible line; its exit code is untouched. Nothing persistent is written by the hook, the tests or `make check`. A change stopped halfway leaves at worst the setting with no hook file: no check, no error.
- **Reproducibility** — one manual step, `make hooks`, by design and visible through `make check` with the limit of finding 4. The interpreter is the first `python3` on the path of whoever runs git. The operator's git configuration reaches the hook's output (finding 8) and the tests (findings 3 and 8).
- **Safety** — no AWS call, no credential read, no write to an estate, `iam/` untouched. The hook prints a connected target's account id to the operator's terminal when it refuses one (D6, deliberate). This run's AWS activity: `make check` twice over all targets through the harness, sessions expired on both; no other profile, no `AWS_*` variable, no MCP server.
- **Identifiers** — no FAIL: nothing target-specific in the diff or the new files, by pattern and by value. This file names kinds and counts from real maps and nothing that identifies an estate.

## CANNOT VERIFY

- The invariant that the commit is made with the hook active and without `--no-verify`: checkable once the commit exists, from the operator's terminal output for it; the content itself passes the hook in a scratch clone.
- `make hooks` as run by the operator in this clone: not run here by instruction; the setting it leaves is in place. Checkable by the operator running it once more and reading the line.
