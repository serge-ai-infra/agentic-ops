# Spec: hook-escapes

Follow-up to `specs/port-pre-commit/`, answering findings 1 to 4 of
`specs/port-pre-commit/verification-3.md`.

## Goal

`hooks/pre-commit` judges an escaped line as it reads once unescaped: an
identifier or a credential inside a pasted JSON answer, an encoded link or
coloured terminal output is refused like the same value in plain text.

## Non-goals

- New kinds of identifier or credential. The lists of D3 to D5 and A5 to A7 in
  `specs/port-pre-commit/spec.md` stay as they are.
- Base64, compressed or encrypted content, and a value split over two lines.
- Resource ids in upper-case hex: AWS writes them in lower case.
- Editing the specs and verifications already published.

## Affected

- `hooks/pre-commit`: a pure function `unescaped()`, `text_findings()`,
  `connected_accounts()`, `tracked()`, the docstring.
- `tests/test_pre_commit.py`: five new tests.
- `docs/install.md`: the map paragraphs, the sentence after `make hooks`, one
  sentence under "Before a commit".
- `specs/hook-escapes/`: this spec, its checklist, its verifications.

## Decisions

- **D1. Judge the line twice.** Every rule runs on the line as written and,
  when it holds an escape, on the line unescaped. Both, because unescaping can
  also destroy a match: a percent sign before two digits may be plain text.
- **D2. What is unescaped.** Percent-encoding; JSON and shell backslash
  escapes (`n`, `r`, `t`, `b`, `f`, `v`, `0`, `e`, a quote, a slash, a
  backslash); `u` plus four hex digits; `x` plus two. Terminal colour and
  cursor sequences are removed. It repeats until nothing changes, at most
  three times, for an escape inside an escape.
- **D3. One finding per value.** What the second reading finds is reported
  only if the first did not report the same detail, with ` (escaped)` after
  it, because the operator will not find the plain value by searching. A
  credential is still never echoed.
- **D4. Path names** go through the same function, so they get the same rule.
- **D5. The path of the clone is not a pattern.** `connected_accounts()`
  escapes it before globbing.
- **D6. `--all` judges a symbolic link by its target text,** as the hook does.
  It does not follow the link.
- **D7. Docs.** The two map paragraphs of `docs/install.md` are wrapped at 80.
  "It asks for a short project name" names `make onboard`. The guide says that
  escaped forms are read and encoded or compressed ones are not.
- **D8. A correction on record.** Amendment A10 of
  `specs/port-pre-commit/spec.md` says two paragraphs were rewrapped; one was.
  That file is published and stays as it is; this line is the correction.

## Expected result

- `make test` passes with 162 tests (157 before).
- `hooks/pre-commit --all` on this repository: exit 0, no output.
- With an invented value, each of these is refused, and passes today: a
  resource id after a JSON newline escape, after a percent-encoded slash,
  after a doubly encoded slash, after a terminal colour code, and with its
  hyphen percent-encoded; a 12-digit number after a percent-encoded quote and
  after a `u0022` escape; a secret access key and a session token in JSON
  nested in a JSON string.
- The same values in plain text give the same output as today.
- The placeholders `123456789012`, `vpc-1` and `subnet-pub` pass in every
  escaped form.

## Steps

1. `hooks/pre-commit` D1 to D4, with tests.
2. `hooks/pre-commit` D5 and D6, with tests.
3. `docs/install.md` D7.
4. Live: `--all` here; scratch-repository commits.
5. `/critic hook-escapes`. Commit only with zero FAIL, through the active hook.

## Rollback

Before the commit: `git checkout -- <path>`. After: `git revert <commit>`.
Nothing outside the repository changes.

## Risks

- **False positives grow a little.** Unescaping may join characters into
  something that looks like an identifier. The whole tree passing `--all` is
  the only measure of that here.
- **The list of escapes is a list.** HTML entities written as digits happen to
  work today because they end in a semicolon; other encodings pass.
- A change to `text_findings()` touches every rule: the existing tests must
  pass without an edited expectation.

## Amendments during implementation

Nothing above is edited.

- **A1, to D2.** The `0` escape takes up to two more octal digits, because the
  usual shell spelling of a terminal colour starts with `033`. A decoded NUL
  becomes a space.
- **A2, to D3.** "The same detail" is compared by value, so an encoded ARN
  whose account number the first reading already reported is not listed twice.
