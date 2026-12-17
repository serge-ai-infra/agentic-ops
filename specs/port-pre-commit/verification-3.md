**Verdict:** SURVIVES

Worst remaining finding: a resource id written straight after an escape sequence (a JSON newline or tab escape, a percent-encoded slash) passes the hook, because the letter or digit that ends the escape counts as part of a word (finding 1, low).

Corrections: none to the result; every checklist item that can be checked passes, findings 1 to 3 of `verification-2.md` are fixed and finding 4 is recorded as a risk; what remains is low or cosmetic, and one of the cosmetic items is that amendment A10 describes a rewrap that was only half done.

Change mode, fresh context, artifacts only. Third verification of this spec; the work was revised after each of the first two. Scope: the uncommitted diff of six tracked files (`.claude/skills/map/SKILL.md`, `CLAUDE.md`, `Makefile`, `docs/install.md`, `tests/test_aws_role.py`, `tools/aws-role.py`) plus the untracked `hooks/`, `tests/test_pre_commit.py` and `specs/port-pre-commit/`. One other untracked spec directory was left out as instructed. Nothing here was staged, committed or reconfigured (`git status --short` identical before and after the runs); this file is the only one written. Every refused value was invented, lived only in throwaway repositories outside the tree, and is described here instead of quoted.

## Does the revision answer verification-2.md

- **Finding 1 (medium: literal-pathspecs mode hides all content): answered.** FACT: `hooks/pre-commit:215-230` takes blob ids from `git diff --cached --raw` and reads by id; no path goes back to git. Reproduced through real commits, hook active: `git --literal-pathspecs commit` of an added file, and `git --literal-pathspecs commit -am` of a changed one, each with an invented 12-digit number: exit 1, the right path and line. All four pathspec variables are tested (`tests/test_pre_commit.py:265-277`). A changed file with no diff now stops with exit 2 (`hooks/pre-commit:228-229`); removing that check on a scratch copy fails its test.
- **Finding 2 (low: a name that is not UTF-8): answered for the hook.** Reproduced through the index with a one-byte Latin-1 name: commit refused, exit 1, the name printed with a replacement character. Test at `:279-287`.
- **Finding 3 (low: path rules compare case exactly): answered.** `hooks/pre-commit:87-88`. Reproduced: a file forced in under the upper-case spelling of `source/` is refused. Undoing either lowering on a scratch copy fails `test_a_path_under_source_is_refused`.
- **Finding 4 (low: linked worktree): accepted as a risk**, stated at `spec.md:206-208`. Reproduced: in a linked worktree a bounded number is still refused.
- **Finding 5 (cosmetic): half answered.** The "Before a commit" paragraph is wrapped (`docs/install.md:122-127`); the map paragraph is not (finding 4 below). The other items stand, as A10 says.

## Checklist

### Tests

- PASS — `make test`: `Ran 157 tests`, `OK`; the same under the system interpreter, Python 3.9.6.
- PASS — `test_a_path_under_source_is_refused`: `tests/test_pre_commit.py:53-58`.
- PASS — `test_tool_output_directories_are_refused`: `:60-63`.
- PASS — `test_archives_dumps_and_keys_are_refused_by_name`: `:65-70`; every extension, both cases, the list pinned at 18.
- PASS — `test_credentials_are_refused_and_not_echoed`: `:79-89`; the sample table must cover every pattern (`:80`).
- PASS — `test_a_twelve_digit_number_is_refused`: `:100-104`.
- PASS — `test_the_placeholder_account_and_repeated_digits_pass`: `:106-109`.
- PASS — `test_an_arn_with_another_account_is_refused`: `:111-113`.
- PASS — `test_resource_ids_of_real_length_are_refused`: `:115-126`; every prefix, 8 and 17 digits, 29 prefixes pinned.
- PASS — `test_a_connected_account_id_is_refused_inside_a_longer_string`: `:128-140`.
- PASS — `test_no_source_directory_is_not_an_error`: `:142-144`.
- PASS — `test_a_broken_state_file_is_a_note_and_other_rules_still_run`: `:146-158`.
- PASS — `test_identifiers_in_path_names_are_refused`: `:160-163`.
- PASS — `test_only_added_lines_are_judged`: `:218-229`.
- PASS — `test_every_finding_is_reported_before_exit_1`: `:343-356`.
- PASS — `test_a_finding_names_path_and_line`: `:165-173`.
- PASS — `test_all_mode_reads_every_tracked_file`: `:358-371`.
- PASS — `test_outside_a_repository_exits_2`: `:373-381`.
- PASS — `test_the_hook_file_is_executable_and_starts_with_python3`: `:383-391`.
- PASS — `test_check_notes_an_inactive_hook_and_never_fails_on_it`: `tests/test_aws_role.py:498-520`.

### Live

- PASS — `hooks/pre-commit --all` here: exit 0, no output.
- PASS, with a limit — `make hooks`: not run, by instruction. `git config core.hooksPath` here prints `hooks`. In a scratch clone `make -n hooks` prints the recipe of `Makefile:27`; that line run there printed `OK    pre-commit hook active (core.hooksPath = hooks)` and the setting then read `hooks`.
- PASS — scratch cases, each a real `git commit` in its own new repository: the number, exit 1, `note.md:3  identifier`; `source/northwind/aws.json` forced in, exit 1; `dump.sql.gz`, exit 1; the access-key shape, exit 1, `k.md:2  credential`, its 16 characters occur 0 times in the output; the placeholder line, exit 0; removing the line, exit 0.
- PASS — `make check`: with the setting, no hook line; with it overridden to empty for one process, the only difference is one added line, `NOTE  pre-commit hook is not active: run make hooks`. Exit code the same in both, non-zero because both connected targets have expired sessions. `tools/aws-role.py:1346-1347` leaves the return value alone.
- PASS — `make help` lists `make hooks       Operator, once per clone: ...`.

### Rules

- PASS — placeholders: `hooks/pre-commit:72-74` is the only exception; no marker, no allowlist.
- PASS — the `grep` gives `:38` (the import) and `:202` (`git`); no AWS call. Of `source/*/aws.json` only the `account` field is used (`:164-165`).
- PASS — `CLAUDE.md:37-38` lists `--no-verify`.
- PASS — `CLAUDE.md:14-15` and the help at `Makefile:26` name `make hooks` as the operator's.

### Invariants

- PASS — identifiers. By pattern, over the files of the change: the only 12-digit numbers are `123456789012` and repeated digits; the only date is the placeholder; the only domain is `example.com`; no address. By value: about 7000 tokens from 99 state and map files of the three targets against the added lines: the three target names occur zero times, the two connected account ids zero times, and the shared tokens holding a digit, a hyphen or a dot are ordinary words, command flags, file names of this repository and one region already used as a fixture.
- PASS — `git status --short` lists nothing under `source/`.
- CANNOT VERIFY — "the commit is made with the hook active and without `--no-verify`": the commit does not exist yet. The whole change committed in a scratch clone with the hook active: exit 0.
- PASS — Python 3.9.6 runs the suite; standard library only.
- PASS — D12: in that clone, with the change tracked, `--all` over 49 files: exit 0, no output.
- PASS — `git diff --stat -- iam tools/aws-scan.py` is empty.

### Docs

- PASS — `CLAUDE.md:76`, the `hooks/` row.
- PASS — `docs/install.md:17`, `:107-127`: the install step, what is refused, what is not read, "A clean run is not proof that a diff is clean."
- PASS — `.claude/skills/spec/SKILL.md:68` names `hooks/pre-commit`; not in the diff.
- PASS — step 5: `.claude/skills/map/SKILL.md:54-55` names `not_covered.skipped` beside `denied` (finding 1 of `specs/map-gaps/verification-2.md`); `docs/install.md:67-71` lists endpoints, peering, target groups, Kubernetes clusters and subnet groups. The suite passes on the new wording.

### Added after verification.md

- PASS — the test count: 153 there, superseded by 157.
- PASS — `test_a_line_ends_only_at_a_newline`: `tests/test_pre_commit.py:244-254`.
- PASS — `test_content_that_looks_like_a_header_is_content` (`:256-263`) and `test_content_is_told_from_headers_by_the_hunk_counts` (`:175-184`).
- PASS — `test_what_git_calls_binary_is_still_read`: `:313-325`.
- PASS — `test_the_operators_git_configuration_does_not_change_the_result`: `:327-341`.
- PASS — `test_the_tests_do_not_follow_git_environment`: `:231-242`; also run with the repository, index and literal-pathspecs variables naming a victim repository: 30 tests, `OK`, the victim has no commit and no changed identity.
- PASS — `test_an_account_id_in_groups_of_four_is_refused`: `:91-98`.
- PASS — `test_env_and_private_key_files_are_refused_by_name`: `:72-75`.
- PASS — `test_credentials_are_refused_and_not_echoed` covers A5 (`:34-41`) and naming without a value (`:86-89`).
- PASS — `test_check_notes_an_inactive_hook_and_never_fails_on_it` covers a setting with no executable hook: `tests/test_aws_role.py:513-515`; `hook_active()` in the clone gave true, then false with the file not executable, then false with the setting absent.
- PASS — `docs/install.md:123-125`: "it knows only the forms listed above", "It runs on `git commit` only".

### Added after verification-2.md

- PASS — `make test`: 157 tests.
- PASS — `test_git_pathspec_settings_do_not_hide_content`: `tests/test_pre_commit.py:265-277`; four variables, a changed and an added file, a name with glob characters.
- PASS — `test_a_name_that_is_not_utf8_does_not_hide_content`: `:279-287`.
- PASS — `test_a_changed_file_git_shows_no_diff_for_is_refused`: `:289-299`, exit 2.
- PASS — `test_mode_changes_links_and_submodules`: `:301-311`; dropping the submodule case on a scratch copy fails it.
- PASS — `test_a_path_under_source_is_refused` covers other letter cases: `:56-57`.
- PASS — `git --literal-pathspecs commit` of a file with an invented number: refused, exit 1.

## Expected result, line by line, as amended

- `make test` passes, count 157: holds.
- `make hooks` prints the `OK` line: holds for the recipe; not run here.
- `--all` on the current tree, exit 0 and no output: holds, also with the change tracked.
- The six scratch cases: hold, four refusals and two acceptances.
- `make check` with the setting absent shows the `NOTE` and exits as before: holds.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL.

1. **Low. A resource id directly after an escape sequence passes.** FACT: `hooks/pre-commit:64` requires that no letter or digit precede the prefix. Tried on the pure rule with an invented id of real length: after a backslash-n or backslash-t inside a JSON string, and after a percent-encoded slash: no finding, with or without a connected account; after an equals sign or an underscore: refused. The same family for a number: after a percent-encoded quote or space, or a JSON `u0022` escape, the escape's digits join the run and `TWELVE` (`:60`) does not match; a connected target's id is still caught there (`:116-119`), another account's is not. Failure: a tool answer pasted into a note as one escaped JSON string, or an encoded console link, carries real ids through a hook that refuses the same ids in plain text. The spec does not list this among what passes; `docs/install.md:124-125` does say a clean run proves nothing.
2. **Low. In a clone whose path holds glob characters the connected-account rule is silently off.** FACT: `hooks/pre-commit:161` passes the unescaped path to `glob`. Reproduced: in a repository under a directory with square brackets in its name, with a state file holding an invented account, the id embedded in a longer run of digits is committed, exit 0, no note; the same content under a plain name is refused. A bounded number is still refused. Same cost as the worktree risk of `spec.md:206-208`, different cause. The operator's clone is not affected: both connected accounts are read there, no note.
3. **Low. `--all` does not judge the target of a symbolic link; the hook does.** FACT: `hooks/pre-commit:239-240` skips links, while `staged()` reads the link's blob. Reproduced: a link whose target holds an invented number is refused by the hook and, once committed past it, `--all` exits 0 with no output. D8 and `docs/install.md:120` say "the same rules". No link is tracked here today, so nothing is hidden now.
4. **Cosmetic.**
   - `spec.md:203` says two paragraphs of `docs/install.md` were rewrapped. One was. In the map paragraph `:74` is 107 characters, a line this change wrote, and `:78` is still the ragged short line `verification-2.md` named.
   - `docs/install.md:25`, "It asks for a short project name", now follows the new paragraph about `make hooks` (`:21-23`), so "It" reads as `make hooks` instead of `make onboard`.

Observation, not a finding: a file named with an access-key-shaped string is accepted, because only identifiers are looked for in names (`hooks/pre-commit:176`); that is D5 as written. `spec.md` and `checklist.md` are untracked, so "nothing above is edited" cannot be checked from history.

Nothing found, having looked: 14 git settings given on the command line (forced colour, relative, an external diff, prefixes, algorithm, moved-line colour, abbreviation, whitespace highlighting, submodule format, line endings, order file and others) and 4 environment variables (git's diff options, an external diff program, tracing, the C locale), each refused on the right line; a `-diff` attribute over every file with a changed binary; a file turned into a link; an empty file given content; names with a newline and with pathspec magic; a commit from a subdirectory; a rename; `git commit <path>` with a clean and a dirty path; the commit that concludes a conflicted merge (refused). 300 changed files took under 5 seconds.

Not covered: what the spec lists as not done (merge, pull, cherry-pick, rebase, commit messages, other secret and file formats, prose); Windows.

## Lenses

- **Blast radius** — every commit in a clone where `make hooks` was run starts one git process per staged file. A failing git call ends in exit 2 and a line, not in a pass (`hooks/pre-commit:205-206`, `:256-259`). `make check` gains one local `git config` read and one possible line. Nothing persistent is written.
- **Reproducibility** — one manual step, `make hooks`, by design, made visible by `make check`. Neither the git configuration nor the git environment tried here changes the result.
- **Safety** — no AWS call in the hook, no credential read, no write to an estate, `iam/` untouched. This run's AWS activity: `make check` twice through the harness, sessions expired.
- **Identifiers** — no FAIL: nothing target-specific in the change, by pattern and by value.

## CANNOT VERIFY

- The commit made with the hook active and without `--no-verify`: checkable once the commit exists, from the operator's terminal output for it.
- Outside the items, as a limit: `make hooks` as run by the operator in this clone; not run by instruction. Checkable by running it once more and reading the line.
