# Checklist: hook-escapes

Fixed at sign-off. `/critic hook-escapes` checks against this without the
conversation.

## Tests

- [ ] `make test` passes: 162 tests, also under the system Python 3.9.
- [ ] `test_escaped_values_are_refused` — every form in the spec's Expected
      result, each with ` (escaped)` in its detail; the secret and the token
      never appear in the report.
- [ ] `test_unescaping_keeps_plain_findings_and_placeholders` — a plain value
      is reported once, without ` (escaped)`; a line holding both forms of one
      value gives one finding; the placeholders pass in every escaped form; a
      value found only before unescaping is still found.
- [ ] `test_unescaping_stops_after_three_rounds`.
- [ ] `test_a_clone_path_with_glob_characters_still_reads_accounts`.
- [ ] `test_all_mode_judges_link_targets` — the hook and `--all` report the
      same finding for a link; a link to a missing file is not an error.
- [ ] No existing test was removed and no existing expectation was changed.

## Live

- [ ] `hooks/pre-commit --all` in this repository: exit 0, no output.
- [ ] In scratch repositories with the hook active, real `git commit` of an
      invented resource id after a JSON newline escape and after a
      percent-encoded slash: refused, with the right file and line.
- [ ] The same commit with placeholders only: accepted.

## Rules

- [ ] `CLAUDE.md`, Identifiers: the placeholder exceptions are unchanged.
- [ ] `rules/aws-safety.md`: the hook still runs only `git` and makes no AWS
      call.

## Invariants

- [ ] No target identifiers in the diff; refused values in tests are
      assembled from parts, and no tracked file holds one literally.
- [ ] `git status` shows nothing under `source/`.
- [ ] `specs/port-pre-commit/` is not in the diff.
- [ ] `hooks/pre-commit` passes on this commit, without `--no-verify`.
- [ ] Python 3.9, standard library only.

## Docs

- [ ] `docs/install.md`: no prose line of "The map" or "Before a commit" is
      over 80 characters and no short ragged line is left in them; the
      sentence about the project name names `make onboard`; "Before a commit"
      says escaped forms are read and base64 or compressed ones are not.
