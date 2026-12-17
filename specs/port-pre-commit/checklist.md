# Checklist: port-pre-commit

Fixed at sign-off. `/critic port-pre-commit` checks against this without the
conversation.

## Tests

`tests/test_pre_commit.py`, all on pure functions or on a temporary git
repository created by the test; none touches this repository's index.

- [ ] `make test` passes.
- [ ] `test_a_path_under_source_is_refused` — `source`, `source/x`, and a
      non-ASCII name under it.
- [ ] `test_tool_output_directories_are_refused` — `cache/`, `evidence/`,
      `workdir/`.
- [ ] `test_archives_dumps_and_keys_are_refused_by_name` — every extension of
      D3, upper and lower case.
- [ ] `test_credentials_are_refused_and_not_echoed` — each pattern of D4; the
      output never contains the matched secret.
- [ ] `test_a_twelve_digit_number_is_refused` — bounded by non-digits; a
      13-digit number and an 11-digit one pass.
- [ ] `test_the_placeholder_account_and_repeated_digits_pass`.
- [ ] `test_an_arn_with_another_account_is_refused`.
- [ ] `test_resource_ids_of_real_length_are_refused` — each prefix of D5 with 8
      and with 17 hex digits; `vpc-1`, `subnet-pub`, `sg-web` pass.
- [ ] `test_a_connected_account_id_is_refused_inside_a_longer_string` — ids
      come from a temporary `source/*/aws.json`.
- [ ] `test_no_source_directory_is_not_an_error`.
- [ ] `test_a_broken_state_file_is_a_note_and_other_rules_still_run`.
- [ ] `test_identifiers_in_path_names_are_refused`.
- [ ] `test_only_added_lines_are_judged` — in a temporary repository: removing
      a line with an identifier is accepted, adding one is refused.
- [ ] `test_every_finding_is_reported_before_exit_1` — two rules broken, both
      printed.
- [ ] `test_a_finding_names_path_and_line`.
- [ ] `test_all_mode_reads_every_tracked_file`.
- [ ] `test_outside_a_repository_exits_2`.
- [ ] `test_the_hook_file_is_executable_and_starts_with_python3`.
- [ ] `tests/test_aws_role.py`:
      `test_check_notes_an_inactive_hook_and_never_fails_on_it`.

## Live

- [ ] `hooks/pre-commit --all` in this repository: exit 0, no output.
- [ ] `make hooks` prints `OK    pre-commit hook active (core.hooksPath = hooks)`;
      `git config core.hooksPath` then prints `hooks`. (Operator's command.)
- [ ] In a scratch clone under a temporary directory, hook active, each case of
      the spec's Expected result gives the stated outcome: four refusals, two
      acceptances.
- [ ] `make check` with `core.hooksPath` unset (scratch clone, or
      `GIT_CONFIG` pointing elsewhere) shows
      `NOTE  pre-commit hook is not active: run make hooks`; with it set, no
      such line. Exit code unchanged in both.
- [ ] `make help` lists `hooks`.

## Rules

- [ ] `CLAUDE.md`, Identifiers: the hook's placeholder exceptions are exactly
      `123456789012` and one digit repeated; nothing else is allowlisted.
- [ ] `rules/aws-safety.md`: the hook makes no AWS call and reads no
      credential; `grep -n "aws \|boto\|subprocess" hooks/pre-commit` shows
      only `git` invocations.
- [ ] `CLAUDE.md`, "Only after the operator's yes": `--no-verify` is listed.
- [ ] The agent does not run `make hooks`: `CLAUDE.md` names it among the
      operator's commands, or the Makefile help says "Operator".

## Invariants

- [ ] No target identifiers in the diff: no account ID other than
      `123456789012` and repeated digits, no real resource id, name or date.
      Test values for "refused" cases are invented and stated as such.
- [ ] `git status` shows nothing under `source/`.
- [ ] `hooks/pre-commit` passes on this commit: the commit is made with the
      hook active and without `--no-verify`.
- [ ] Python 3.9, standard library only.
- [ ] D12: `tests/test_pre_commit.py` and `specs/port-pre-commit/` contain no
      literal the hook refuses; `hooks/pre-commit --all` passes with them
      tracked or staged.
- [ ] `iam/` and the `CALLS` table of `tools/aws-scan.py` are not in the diff.

## Docs

- [ ] `CLAUDE.md` Layout has a `hooks/` row.
- [ ] `docs/install.md`: `make hooks` as an install step; what the hook
      refuses; one sentence that it does not read hostnames, names, addresses
      or dates and is not proof that a diff is clean.
- [ ] `.claude/skills/spec/SKILL.md` needs no change: its Invariants line
      already names `hooks/pre-commit`.
- [ ] Step 5 leftovers: `.claude/skills/map/SKILL.md` names
      `not_covered.skipped` beside `denied` for an older environment;
      `docs/install.md` lists endpoints, peering, target groups, Kubernetes
      clusters and subnet groups among what the scan maps. No test asserts
      the old wording.

## Added after verification.md

Marked additions, with the operator's approval; nothing above is edited.
`make test`: 153 tests.

- [ ] `test_a_line_ends_only_at_a_newline` — a form feed, a lone carriage
      return, a vertical tab, the Unicode line and paragraph separators and
      two more control characters before an invented number: each refused in
      hook mode, and `--all` reports the same lines.
- [ ] `test_content_that_looks_like_a_header_is_content` and
      `test_content_is_told_from_headers_by_the_hunk_counts`.
- [ ] `test_what_git_calls_binary_is_still_read` — a NUL byte, UTF-16, and a
      `-diff` attribute.
- [ ] `test_the_operators_git_configuration_does_not_change_the_result` —
      mnemonic prefix, no prefix, inter-hunk context, context, renames,
      quoted paths; a path with a tab and a non-ASCII letter.
- [ ] `test_the_tests_do_not_follow_git_environment` — with `GIT_DIR` naming
      another repository, nothing is committed there.
- [ ] `test_an_account_id_in_groups_of_four_is_refused`.
- [ ] `test_env_and_private_key_files_are_refused_by_name`.
- [ ] `test_credentials_are_refused_and_not_echoed` covers the forms of A5,
      and that naming a variable without a value passes.
- [ ] `test_check_notes_an_inactive_hook_and_never_fails_on_it` covers a
      setting with no executable hook behind it.
- [ ] `docs/install.md` says the hook knows only the listed forms and runs on
      `git commit` only.

## Added after verification-2.md

Marked additions, with the operator's approval; nothing above is edited.
`make test`: 157 tests.

- [ ] `test_git_pathspec_settings_do_not_hide_content` — each of git's four
      pathspec variables, a changed and an added file, a name with glob
      characters.
- [ ] `test_a_name_that_is_not_utf8_does_not_hide_content`.
- [ ] `test_a_changed_file_git_shows_no_diff_for_is_refused` — exit 2.
- [ ] `test_mode_changes_links_and_submodules`.
- [ ] `test_a_path_under_source_is_refused` covers other letter cases.
- [ ] In a scratch repository with the hook active,
      `git --literal-pathspecs commit` of a file with an invented 12-digit
      number is refused.
