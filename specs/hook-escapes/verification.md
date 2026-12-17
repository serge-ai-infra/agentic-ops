**Verdict:** SURVIVES

Worst remaining finding: an id that follows an encoded backslash is still accepted for 16 of the 29 prefixes, because a later unescaping round eats the letter the prefix starts with (finding 1, low).

Corrections: none to the result; every checklist item that can be checked passes and every line of the Expected result holds. What remains is low or cosmetic.

Change mode, fresh context, artifacts only. Scope: the uncommitted diff of `docs/install.md`, `hooks/pre-commit` and `tests/test_pre_commit.py`, plus `specs/hook-escapes/`. `specs/port-terraform-rule/` was left out as instructed. This file is the only one written in the repository. Every refused value was invented, lived only in throwaway repositories outside the tree, and is described here instead of quoted. "HEAD" is the committed hook, extracted outside the tree.

## Checklist

### Tests

- PASS: `make test`: `Ran 162 tests`, `OK`; the same under the system interpreter, Python 3.9.6.
- PASS: `test_escaped_values_are_refused`, `tests/test_pre_commit.py:91-111`: all forms of the Expected result, the ` (escaped)` ending, no secret or token in the report. Removing the colour rule or the octal digits on a scratch copy fails it.
- PASS: `test_unescaping_keeps_plain_findings_and_placeholders`, `:113-124`: one finding for a plain value, one for both forms, placeholders in six forms, two values found only before unescaping. Removing the comparison with the first reading fails it.
- PASS: `test_unescaping_stops_after_three_rounds`, `:126-131`. Two rounds instead of three fails it.
- PASS: `test_a_clone_path_with_glob_characters_still_reads_accounts`, `:184-190`. Removing the escape fails it.
- PASS: `test_all_mode_judges_link_targets`, `:423-431`, with a dangling link. Skipping the link branch fails it.
- PASS: no existing test removed or changed: `git diff --numstat` gives 60 added, 0 deleted for the test file; HEAD's own test file passes against the new hook (30 tests, `OK`).

### Live

- PASS: `hooks/pre-commit --all` here: exit 0, no output.
- PASS: real `git commit`, one new repository per case, hook active: an invented resource id after a JSON newline escape, refused, exit 1, `note.md:3  identifier: ... (escaped)`; after a percent-encoded slash, refused, exit 1, `note.md:2`. HEAD accepts both, exit 0.
- PASS: placeholders only, in JSON, percent-encoded, doubly encoded and coloured forms: accepted, exit 0.

### Rules

- PASS: placeholder exceptions unchanged: `hooks/pre-commit:42`, `:78-80`, not in the diff.
- PASS: `hooks/pre-commit:233` is the only process started, and it is `git`; no AWS call.

### Invariants

- PASS: identifiers. By pattern, the only 12-digit number in the added lines is `123456789012`; no date, address, ARN with an account or real domain. By value, no target name and no connected account id under `source/` occurs in them; tokens shared with the maps and state files are ordinary words and this repository's own file and role names. Refused values in the tests are built from parts.
- PASS: `git status --short` shows nothing under `source/`.
- PASS: `specs/port-pre-commit/` is not in the diff.
- CANNOT VERIFY: "passes on this commit, without `--no-verify`": the commit does not exist yet. The whole change committed in a scratch clone with the hook active: exit 0; `--all` there afterwards: exit 0, no output.
- PASS: Python 3.9.6 runs the suite; imports at `hooks/pre-commit:35-40` are standard library.

### Docs

- PASS: `docs/install.md:54-85` and `:106-130`: no prose line over 80, no short line left inside a paragraph; `:25` names `make onboard`; `:121-123` says escaped lines are read both ways and base64 and compressed content is not.

## Expected result, line by line, as amended

- 162 tests pass: holds.
- `--all`, exit 0 and no output: holds.
- The nine escaped forms are refused and pass today: holds for all nine. HEAD gives 0 findings for each, the new hook 1 each, ending in ` (escaped)`; neither credential is echoed.
- Plain values give the same output as today: holds. 300000 random lines mixing ids, numbers, ARNs, credentials and escapes, with and without a connected account: the new findings always begin with HEAD's findings, unchanged and in order; everything added ends in ` (escaped)`.
- Placeholders pass in every escaped form: holds. The three, plus the placeholder in groups of four and a repeated digit, with 15 escapes before, after and on both sides: no finding.
- A1, the `0` escape with octal digits and NUL to a space: holds, `hooks/pre-commit:68`, `:118`.
- A2, compared by value: holds, `:157-159`.
- D5, D6 live: in a clone under a directory with square brackets an account id inside a longer run of digits is refused (HEAD accepts it); a link whose target holds a number is refused by `--all` (HEAD exits 0).
- D7, D8: hold; `specs/port-pre-commit/spec.md` is untouched.

## Findings beyond the checklist

Ordered by consequence. None is a checklist FAIL, and none is a regression: HEAD accepts the same text in 1 and 2.

1. **Low. A later round can hide what an earlier round showed.** FACT: `hooks/pre-commit:120-124` unescapes up to three times and only the last text is judged (`:155-159`). After an encoded backslash (percent `5C`, or `u005c`) round one gives a backslash and the id, which would be refused; round two reads the backslash with the first letter of the prefix as one escape, and the id is gone. Tried with an invented id for each prefix: 16 of 29 pass, those starting with `v`, `r`, `n`, `e`, `t` or `f`, so `vpc`, `nat`, `eni`, `vol` and `rtb` among them; `i`, `sg` and `subnet` are refused. Failure: a percent-encoded path or domain-style name with a backslash before the id, pasted from a link, is committed. D1 gives the reason for judging twice as "unescaping can also destroy a match"; the same holds between rounds, and the spec does not list it.
2. **Low. Only one family of terminal sequences is removed.** FACT: `hooks/pre-commit:70` matches the bracket form. D2 says "terminal colour and cursor sequences". `tput sgr0` for `xterm` and `xterm-256color` also emits a character-set sequence, ESC, an open parenthesis and a capital B; the B stays next to the id and the id passes. The same result for a colour written as `cat -v` shows it, for one whose ESC byte was lost in copying, and for the capital `E` and two-digit octal spellings of ESC. Failure: output of a script that resets colours with `tput` directly before printing an id, pasted into a note, carries the id through. The spec's "the list of escapes is a list" covers the spellings, not the `tput` case.
3. **Cosmetic.**
   - `hooks/pre-commit:25` is 103 characters in a docstring wrapped at about 92, and it is a line this change wrote.
   - A `0` escape directly before an account number takes its first digits when they are octal, so that number passes; HEAD passes it too. This is the ambiguity A1 accepts.
   - The NUL-to-space half of A1 has no test: removing it leaves the suite green.
   - For a link whose target contains a newline, the hook reports the line inside the target and `--all` always reports line 1 (`:271`). Both refuse it.

Observation, not a finding: a new kind of false positive exists. A percent sign directly before a 14-digit timestamp, as in an SQL `LIKE` pattern, is now refused, because two digits are read as an escape and twelve remain. The spec's Risks accept a little growth. Measured on about 4.6 million lines of text installed on this machine (the Python library, system share files, Node modules): no line is refused only by the second reading.

Nothing found, having looked: a path name with an escape (refused); a match highlighted by `grep` inside an id (refused); surrogate pairs and encoded non-ASCII letters before an id (refused, no crash); hyperlink and title sequences (refused); JSON nested three deep (refused); one line of 2 to 6 MB made only of escapes (under 2 seconds).

Not covered: what the spec lists as non-goals; Windows.

## Lenses

- **Blast radius**: every commit in a clone with the hook active, through one extra pass per line that holds an escape. No new way to fail: no new I/O in the hook, and the exit codes are unchanged. `--all` reads link targets and does not follow them.
- **Reproducibility**: no new setting, input or manual step.
- **Safety**: no AWS call, no write, no access widened; credentials are still not echoed in either reading. This run made no AWS call.
- **Identifiers**: no FAIL, by pattern and by value.

## CANNOT VERIFY

- The commit made through the active hook without `--no-verify`: checkable once the commit exists, from the terminal output of that commit.
