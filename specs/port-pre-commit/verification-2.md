**Verdict:** SURVIVES WITH CORRECTIONS

Worst finding: when git is started with its literal-pathspecs switch (`git --literal-pathspecs commit`, or the environment variable that switch exports), the hook reads no added line of any staged file and accepts the commit with exit 0 and no output (finding 1, medium).

Corrections: no checklist item fails, every line of Expected result holds as amended, and findings 1 to 8 of `verification.md` are answered; but the per-path diff introduced by the revision takes an empty answer for "no added lines", and two conditions that produce an empty answer (findings 1 and 2) let a whole file through unjudged, which changes what has to be fixed before the hook is relied on.

Change mode, fresh context, artifacts only. Second verification of this spec; `verification.md` is the first, and the work was revised after it. Scope: the uncommitted diff of six tracked files (`.claude/skills/map/SKILL.md`, `CLAUDE.md`, `Makefile`, `docs/install.md`, `tests/test_aws_role.py`, `tools/aws-role.py`) plus the untracked `hooks/`, `tests/test_pre_commit.py` and `specs/port-pre-commit/`. One other untracked spec directory was left out as instructed. Nothing in the repository was staged, committed or reconfigured (`git status --short` identical before and after, `core.hooksPath` still `hooks`); this file is the only one written. Every refused value used below was invented, lived only in throwaway repositories outside the tree, and is described here instead of quoted.

## Does the revision answer verification.md

- **Finding 1 (medium: a line cut at a form feed, a lone carriage return and similar): answered.** FACT: `hooks/pre-commit:132` splits at the newline only. Reproduced through a real commit, hook active, new repository: nine lines, each opening with a different one of those characters before an invented 12-digit number: exit 1, nine `identifier` lines. `tests/test_pre_commit.py:242-252` pins seven of them and that `--all` reports the same lines.
- **Finding 2 (medium to low: content read as a header): answered.** FACT: `hooks/pre-commit:125-148` decides what is content by the hunk counts, and `:209-212` takes one diff per path, so no path is read from a header. Reproduced through a commit: a file whose lines look like a new-file header, a hunk header, an old-file header and the no-newline marker, with the number on three lines, the last without a final newline: exit 1, lines 2, 4 and 7 named, all under the right path.
- **Finding 3 (low to medium: the tests follow git's environment): answered.** Reproduced on a throwaway victim repository: `python3 -m unittest tests.test_pre_commit` with the repository variable naming the victim: 26 tests, `OK`, the victim has no commit, its `user.email` and its index are unchanged; the same with the index, work-tree and literal-pathspecs variables added; the same run from a commit hook of another repository during `git commit -a`: `OK`, and that commit went through intact. FACT: `tests/test_pre_commit.py:194-198`, and `:229-240` tests it.
- **Finding 4 (low: `make check` reports the setting, not the hook): answered.** FACT: `tools/aws-role.py:1324`. In a scratch clone, `hook_active()` gave: setting absent, false; `hooks`, true; `hooks/`, true; the file not executable, false; the directory absent, false. Residue, cosmetic: the setting written as `./hooks` or as an absolute path gives false although git runs the hook; the error is a reminder too many, never one too few.
- **Finding 5 (low: credential forms that pass): answered as amended by A5.** Tried on the pure rule (`hooks/pre-commit:46-56`): the secret key in upper-case environment form, with `export` and quotes, YAML, JSON with spaces round the colon, and a mixed-case key name; the session token in three forms; a fine-grained GitHub token; a PGP private key block; an OpenSSH and a plain private key header: each refused. Naming the variable without a value, a shell variable as the value, and a value of 15 characters pass. Still passing, each tried, all within what the spec lists as not done: the secret after a space (the CLI's `configure set` form), in an XML element, under the key name infrastructure tools use, a chat-service token, a password assignment.
- **Finding 6 (low: identifier forms that pass): answered as amended by A6.** Tried: the number in groups of four with hyphens and with spaces, refused, also as a connected account; a listed prefix inside a name and as the tail of a compound id, refused; 29 prefixes, pinned at `tests/test_pre_commit.py:118`. Still passing, each tried: groups joined by dots, underscores, mixed separators or two spaces, and groups of three; ids of kinds outside the list (an egress-only gateway, a flow log, a network ACL association, a CIDR association, an address-management pool); upper-case hex. Measured against the real maps, in memory, values never printed: 12 files, 289 of 1380 lines of the largest refused, and on all the lines the hook lets through only two id-shaped tokens, both of a kind the list does not hold and both parts of names.
- **Finding 7 (low: content the hook cannot read): answered as amended by A2 and A7.** Reproduced through one commit: a file with a NUL byte, UTF-16 with and without a byte-order mark, UTF-32, a `-diff` attribute, a `binary` attribute, a `textconv` driver marked binary together with an external diff program configured, and a document-shaped binary with an extension outside D3: exit 1, eight files, each named with its line. `.env`, `.env.<anything>` and the four key names are refused by name (`hooks/pre-commit:89`). The rest is listed as not done (`spec.md:180-182`) and said in `docs/install.md:123-126`.
- **Finding 8 (cosmetic): answered, except two wording items.** The label and line number were right under each of 21 git settings tried one at a time in a repository's configuration (prefixes, context, inter-hunk context, renames, quoting, forced colour, relative, algorithm, auto-CRLF, order file and others): exit 1 and the finding on line 8 of the right path every time. With an operator-style global configuration in a scratch home directory (mnemonic prefix, no prefix, an external diff, a hooks path, signing) the 26 tests pass. Left: `docs/install.md:72` is still a ragged short line and `:126` is 94 characters in a paragraph wrapped at 80; `spec.md:84-88` still lists D12 before D11 (the spec is not edited after sign-off, so this one cannot be answered).

## Checklist

### Tests

- PASS — `make test` passes: `Ran 153 tests`, `OK`, exit 0; the same under the system interpreter, Python 3.9.6. FACT: 26 `def test_` in `tests/test_pre_commit.py`, 59 in `tests/test_aws_role.py` against 58 at `HEAD`; 126 + 27 = 153.
- PASS — `test_a_path_under_source_is_refused`: `tests/test_pre_commit.py:53-56`; `source`, a file under it, a non-ASCII name under it; three look-alikes pass.
- PASS — `test_tool_output_directories_are_refused`: `:58-61`.
- PASS — `test_archives_dumps_and_keys_are_refused_by_name`: `:63-68`; every entry of `h.CARRIERS` in both cases, the list pinned at 18.
- PASS — `test_credentials_are_refused_and_not_echoed`: `:77-87`; the table at `:32-45` has a form for every pattern, compared with the hook's list at `:78`; the report never contains the sample.
- PASS — `test_a_twelve_digit_number_is_refused`: `:98-102`; four boundings, 13 and 11 digits pass.
- PASS — `test_the_placeholder_account_and_repeated_digits_pass`: `:104-107`.
- PASS — `test_an_arn_with_another_account_is_refused`: `:109-111`.
- PASS — `test_resource_ids_of_real_length_are_refused`: `:113-124`; every prefix with 8 and 17 hex digits; `vpc-1`, `subnet-pub`, `sg-web` pass.
- PASS — `test_a_connected_account_id_is_refused_inside_a_longer_string`: `:126-138`; ids from a temporary `northwind/aws.json`.
- PASS — `test_no_source_directory_is_not_an_error`: `:140-142`.
- PASS — `test_a_broken_state_file_is_a_note_and_other_rules_still_run`: `:144-156`.
- PASS — `test_identifiers_in_path_names_are_refused`: `:158-161`.
- PASS — `test_only_added_lines_are_judged`: `:216-227`; temporary repository, adding refused, removing accepted.
- PASS — `test_every_finding_is_reported_before_exit_1`: `:293-306`; four rules in one run.
- PASS — `test_a_finding_names_path_and_line`: `:163-171`.
- PASS — `test_all_mode_reads_every_tracked_file`: `:308-321`.
- PASS — `test_outside_a_repository_exits_2`: `:323-331`.
- PASS — `test_the_hook_file_is_executable_and_starts_with_python3`: `:333-341`.
- PASS — `test_check_notes_an_inactive_hook_and_never_fails_on_it`: `tests/test_aws_role.py:498`.
- PASS — "none touches this repository's index": `git status --short` identical before and after `make test`; and no longer limited by git's environment (finding 3 of `verification.md`, above).

### Live

- PASS — `hooks/pre-commit --all` here: exit 0, no output. The new files are untracked here, so the same in a scratch clone with the whole change staged (hook: exit 0, no output), then committed with the hook active (exit 0), then `--all` over the 48 tracked files: exit 0, no output.
- PASS, with a limit — `make hooks`: not run, by instruction. FACT: `git config core.hooksPath` here prints `hooks`; `make -n hooks` in the scratch clone prints the recipe of `Makefile:27`; that shell line run there printed `OK    pre-commit hook active (core.hooksPath = hooks)`, after which `git config core.hooksPath` printed `hooks` (empty before).
- PASS — scratch cases, each through a real `git commit` in its own new repository with the hook active:
  - a line with an invented 12-digit number: exit 1, `note.md:3  identifier: 12-digit number` and the number;
  - `source/northwind/aws.json` forced with `git add -f`: exit 1, `per-target data: under source/`;
  - `dump.sql.gz`: exit 1, `archive, dump or key file`;
  - an access-key-shaped line: exit 1, `k.md:2  credential: an AWS access key id`; the 16 characters do not occur in the output;
  - `123456789012 vpc-1 subnet-pub`: exit 0, committed;
  - removing a line that held the number: exit 0, committed.
  Also refused: `git commit -a`, `git commit <path>`, a commit from a subdirectory (path printed from the top), `--amend` with the line staged, a rename of a file holding the number (the new name is named), a symbolic link whose target holds an id.
- PASS — `make check` here: with the setting as it is, 7 lines and no hook line; with the setting overridden to empty for that one process through git's environment configuration (nothing written), the only difference is one more last line, `NOTE  pre-commit hook is not active: run make hooks`. Exit code the same in both, non-zero because both connected targets answer `FAIL  no live session`; `tools/aws-role.py:1346-1348` adds a `say` and leaves the return as it was.
- PASS — `make help` lists `make hooks       Operator, once per clone: ...`.

### Rules

- PASS — placeholders: `hooks/pre-commit:71-73` is the only exception, used at `:104-118`; no marker, no allowlist file, no environment switch in the file.
- PASS — `grep -n "aws \|boto\|subprocess" hooks/pre-commit` gives `:38` (the import) and `:194` (`git`). The only file read outside the index and the tracked files is `source/*/aws.json`, of which the `account` field alone is used (`:157-158`).
- PASS — `CLAUDE.md:37-38`: `git commit --no-verify` under "Only after the operator's yes".
- PASS — `CLAUDE.md:14-15` names `make hooks` as the operator's; `Makefile:26` help starts with "Operator".

### Invariants

- PASS — identifiers. By pattern, over the added lines of the diff and the five new files: the only 12-digit numbers are `123456789012` and two repeated digits; no IPv4-shaped value; the only domain is `example.com`; the only date is the placeholder, in a fixture timestamp; ARNs carry the placeholder or are assembled at run time. By value: about 122000 tokens from 1140 state, map and semantics files of the three targets, intersected with the words of the change: 1112 shared, every one an ordinary word, a file name of this repository or a fragment of a regular expression; the three target names occur zero times, the two connected account ids zero times. The refused test values are assembled at run time and declared invented (`tests/test_pre_commit.py:3-4`, `:27-45`).
- PASS — `git status --short` lists nothing under `source/`.
- CANNOT VERIFY — "the commit is made with the hook active and without `--no-verify`": the commit does not exist yet. The whole change, staged in a scratch clone with the hook active, committed with exit 0 and no output.
- PASS — Python 3.9.6 runs the suite; the hook imports `glob json os re subprocess sys`, the test standard-library modules only.
- PASS — D12: the hook and `--all` are silent over `tests/test_pre_commit.py` and `specs/port-pre-commit/` staged, and committed, in the scratch clone.
- PASS — `git diff --stat -- iam tools/aws-scan.py` is empty.

### Docs

- PASS — `CLAUDE.md:76`, the `hooks/` row.
- PASS — `docs/install.md:17` (install step), `:21-23`, `:106-128`: what is refused, and "It does not read hostnames, domains, names of people or resources, addresses or dates ... A clean run is not proof that a diff is clean."
- PASS — `.claude/skills/spec/SKILL.md:68` names `hooks/pre-commit`; the file is not in the diff.
- PASS — step 5: `.claude/skills/map/SKILL.md:54-55` names `not_covered.denied` and `not_covered.skipped`, which is finding 1 of `specs/map-gaps/verification-2.md`; `docs/install.md:67-70` lists endpoints, peering, Kubernetes clusters, target groups and subnet groups, its second cosmetic item. The one test reading that passage (`tests/test_map_skill.py:66`) passes on unchanged words.

### Added after verification.md

- PASS — `make test`: 153 tests.
- PASS — `test_a_line_ends_only_at_a_newline`: `tests/test_pre_commit.py:242-252`; seven characters, hook mode, and `--all` equal line for line.
- PASS — `test_content_that_looks_like_a_header_is_content` (`:254-261`) and `test_content_is_told_from_headers_by_the_hunk_counts` (`:173-182`).
- PASS — `test_what_git_calls_binary_is_still_read`: `:263-275`; a NUL byte, UTF-16, a `-diff` attribute.
- PASS — `test_the_operators_git_configuration_does_not_change_the_result`: `:277-291`; the six settings, a path with a tab and a non-ASCII letter. Its limit is finding 1: the setting that does change the result arrives by environment, which this test, by A3, removes.
- PASS — `test_the_tests_do_not_follow_git_environment`: `:229-240`.
- PASS — `test_an_account_id_in_groups_of_four_is_refused`: `:89-96`.
- PASS — `test_env_and_private_key_files_are_refused_by_name`: `:70-73`.
- PASS — `test_credentials_are_refused_and_not_echoed` covers A5 (`:34-41`) and naming without a value (`:85-87`).
- PASS — `test_check_notes_an_inactive_hook_and_never_fails_on_it` covers a setting with no executable hook behind it: `tests/test_aws_role.py:513-515` (`os.access` false gives inactive).
- PASS — `docs/install.md:124-126`: "it knows only the forms listed above", "It runs on `git commit` only, not on a merge or a pull."

## Expected result, line by line, as amended

- `make test` passes, count 153: holds.
- `make hooks` prints the `OK` line: holds for the recipe; not run here.
- `hooks/pre-commit --all` on the current tree, exit 0 and no output: holds, also with the change tracked.
- The six scratch cases: hold, four refusals and two acceptances.
- `make check` with `core.hooksPath` unset shows the `NOTE` and exits as before: holds.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL. Findings 1 and 2 share one cause and contradict D2 and D5 as amended by A1 (added lines are what is judged): `hooks/pre-commit:209-212` asks git for one diff per staged path and takes an empty answer as a file with no added lines. Nothing compares the paths that were listed with the paths that answered, so a path whose diff could not be selected is indistinguishable from a file that added nothing. This is the partial-collection family of `rules/evidence.md`. Both arrived with the revision: the per-path diff and its literal pathspec are A1 and A2.

1. **Medium. Under git's literal-pathspecs mode the hook judges no content at all.** FACT: `hooks/pre-commit:211` selects each path with the `:(literal)` pathspec magic. With `GIT_LITERAL_PATHSPECS=1` in the environment git reads that prefix as part of the file name, matches nothing, and returns an empty diff with exit 0 (reproduced with the hook's own diff call: exit 0, 0 bytes). `git --literal-pathspecs <command>` exports that variable to the hooks it runs, and the hook keeps its environment (A3, by design). Reproduced through real commits, hook active, new repositories: a file with an invented 12-digit number on one line and an access-key-shaped string on the next, committed with `git --literal-pathspecs commit`: exit 0, nothing printed, the commit is in the log; the same with the variable set and a plain `git commit`: exit 0. The path rules still run (in the same mode a file named with a resource id was refused by its name), and `--all` under the variable still refuses (it does not use a pathspec), so the two modes disagree. Of the three related variables (glob, noglob, icase) none has this effect: each tried, each refused. Failure: an operator who commits through a front end that passes this switch on every git call gets a hook that is active, is reported active by `make check`, and reads no line of any commit. ASSUMPTION: at least one widely used editor front end for git (Magit) passes `--literal-pathspecs` by default; written from memory, not checked here; its list of default global git arguments would confirm or kill it. Without that, the condition needs the variable in the shell, which is rare. No test can see this as written: the tests remove every `GIT_*` variable before the hook runs (`tests/test_pre_commit.py:194`).
2. **Low. A staged path whose name is not valid UTF-8 is not judged.** FACT: `hooks/pre-commit:199` decodes git's output with replacement, so such a name reaches `:211` with a replacement character in it, the literal pathspec matches nothing, and the diff is empty. Reproduced: a blob holding the number, entered in the index under a name with one Latin-1 byte: the hook exits 0 with no output, and `git commit` succeeds. `--all` skips the same file for the same reason (`:220-222`: the decoded name is not a file). This machine's file system refuses such names, so here it was reachable only through the index; on a file system that stores names as bytes it is an ordinary file, for example one unpacked from an archive made under a legacy encoding. The path rules do run on the damaged name, so a file under `source/` is still refused.
3. **Low. The path rules compare case exactly; the file system here does not.** FACT: `hooks/pre-commit:83`, `:85`, `:89`. Reproduced in a new repository with a real `source` directory and `source` ignored: `git add -f` with the directory name in upper case stores the path in upper case, and the commit of a semantics file under it goes through, exit 0, no output. The same holds by reading for the three output directories, `.env` and the key names in another case; extensions are lowered first and are not affected (`:82`). INTERPRETED: small in this repository, where `source` is a symbolic link and git refuses to add anything beyond it in either case (tried: "beyond a symbolic link"), and where `-f` already takes a deliberate act; it is the control for per-target data, so it is recorded. `verification.md` listed this as not covered.
4. **Low. In a linked worktree the connected-account rule is silently off.** FACT: `hooks/pre-commit:242` looks for `source` under the worktree's top; a linked worktree has no such entry, because `source` is untracked. Reproduced in the scratch clone with a temporary state file holding an invented account: the id embedded in a longer run of digits is refused in the main worktree ("account id of a connected target") and accepted in a linked worktree of the same repository, exit 0, no note; the same id bounded by non-digits is refused in both. D5 says a missing `source/` says nothing, so this is the spec as written; the cost is the embedded form only, and only in worktrees.
5. **Cosmetic.**
   - `hooks/pre-commit:108` removes a number in groups of four before the resource-id rule runs, also when the number is a placeholder: an 8-hex id whose last four characters are digits, followed by two more groups of four that complete the placeholder, passes whole. Tried; it needs that exact sequence.
   - `hooks/pre-commit:119`: a credential that itself holds twelve consecutive digits between letters is reported twice, once as a credential without the match and once as a 12-digit number with those twelve characters, so part of it is echoed, against the letter of D6. Tried with an access-key-shaped string built that way; real key ids and secrets almost never hold such a run.
   - `tools/aws-role.py:1324`: `./hooks` or an absolute path as the setting is reported inactive though git runs the hook; a directory named `pre-commit` would count as executable, where A4 says "an executable file".
   - `docs/install.md:72` and `:126`, and the order of D12 and D11 in `spec.md`, as said under finding 8 above.

Observation, not a finding: `spec.md` and `checklist.md` are untracked, so "nothing above is edited" and "with the operator's approval" (`spec.md:149-150`, `checklist.md` "Added after verification.md") cannot be checked from history. What can be checked agrees: the amendments sit in marked sections, and the decisions `verification.md` cites read as it quotes them.

Nothing found, having looked: file names with glob characters, a leading colon, a leading hyphen, pathspec magic in the name, a backslash, a space and a newline (eight files, eight findings); the first commit of a repository; a missing final newline; the no-newline marker in the middle of a hunk (by reading `hooks/pre-commit:140-141`); deleting a file whose name holds the number (accepted); a failing git call inside the hook (by reading `:197-198` and `:238-241`: exit 2, never a silent pass); a broken state file (covered by the test); the real state files (two connected accounts read, no note); the tests under a foreign repository, index and work tree, and from inside another repository's commit hook.

Not covered, and why: content that arrives by merge, pull, cherry-pick or rebase, and the commit message, because the spec lists them as not done (confirmed once: a merge bringing a file with the number completes without the hook running); hostnames, addresses, names and dates, because the spec excludes prose; Windows; the editor front end named in finding 1, which is not installed here.

## Lenses

- **Blast radius** — once `make hooks` has been run, every commit in that clone runs the script. Its failure modes refuse (exit 1 or 2), except the conditions of findings 1 and 2, where it runs and reads less than it reports; `make check` cannot show either, since the hook is active in both. `make check` gains one local `git config` call and one possible line; its exit code is untouched. Nothing persistent is written by the hook, the tests or `make check`.
- **Reproducibility** — one manual step, `make hooks`, by design, visible through `make check`. The operator's git configuration no longer reaches the result (21 settings tried). The environment still does, in one variable (finding 1). The interpreter is the first `python3` on the path of whoever runs git.
- **Safety** — no AWS call, no credential read, no write to an estate, `iam/` untouched. The hook prints a connected target's account id to the operator's terminal when it refuses one (D6, deliberate). This run's AWS activity: `make check` twice over all targets through the harness, sessions expired on both connected targets; no other profile, no credential variable, no MCP server.
- **Identifiers** — no FAIL: nothing target-specific in the diff or the new files, by pattern and by value. This file names kinds and counts from real maps and nothing that identifies an estate.

## CANNOT VERIFY

- The invariant that the commit is made with the hook active and without `--no-verify`: checkable once the commit exists, from the operator's terminal output for it; the content itself passes the hook in a scratch clone.
- `make hooks` as run by the operator in this clone: not run here by instruction; the setting it leaves is in place. Checkable by the operator running it once more and reading the line.
- The assumption inside finding 1 about which front end passes the switch: checkable by reading that tool's default git arguments, or by one commit made through it with an invented number staged.
