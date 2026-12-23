#!/usr/bin/env python3
"""Find statements without a label in an investigation report. Read-only.

    report-lint.py source/<target>/investigations/<dir>/report.md

A statement is a paragraph, a list item (with its indented continuation) or a
table row. Each needs one of the five labels of rules/evidence.md: FACT,
OBSERVED, INTERPRETED, ASSUMPTION or UNKNOWN. A label does not count inside
struck-through text, a code span or a code block. Not statements: headings,
code blocks, a table's header, the Investigated / Window / Evidence / Scope
lines, and the closing line (`*Not yet verified.*`, or `*Checked by ...*`).

The line right under the title is `**Title rests on:**` with a label, and a
dropped hypothesis is written `**Dropped** (<label>, ...)`.

Prints each statement without a label with its line number; exit 1 if any.

What it does not do: it sees that a paragraph has a label, not that every
sentence in it is covered by one, and not that the label is the right one.
Both stay the critic's. Known limits, each a way past it or a false alarm:

- Headings are not checked: a finding's heading states its consequence
  without a label of its own; the paragraphs under it carry them.
- A label word anywhere in the text counts: in prose, in a link, negated
  ("not an ASSUMPTION"), or in an HTML comment.
- one prefix exempts a paragraph: one that starts with a header word
  (`**Evidence:**` and the others) or `**Title rests on:**` is skipped
  wherever it stands, and a header line not ending in "." takes the lines
  glued under it.
- The first row of a table is taken for its header, with or without a
  separator row; a one-line table is never checked.
- `*Checked by ...*` as the last line is exempt whatever follows "by".
- `#3` at the start of a line is read as a heading; a `~~~` fence is closed
  by a ``` one.
- False alarms: a `**Title rests on:**` line that wraps, with its label on
  the next line; a code block indented by four spaces.
"""
import re
import sys

LABELS = "FACT|OBSERVED|INTERPRETED|ASSUMPTION|UNKNOWN"
LABEL = re.compile(r"\b(%s)\b" % LABELS)
HIDDEN = re.compile(r"~~.*?~~|`[^`]*`", re.S)
META = re.compile(r"^\*\*(Investigated|Window|Evidence|Scope):\*\*")
ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s")
FENCE = re.compile(r"^\s*(```|~~~)")
RULE = re.compile(r"^\|?[\s:|-]+\|?$")
CLOSING = re.compile(r"^\*(Not yet verified\.|Checked by .*)\*$")


def statements(text):
    """(first line number, text, kind) of each statement, kind "para", "item" or "row"."""
    units, cur, kind, start = [], [], None, 0
    meta = fence = blank = False
    in_table = False

    def flush():
        nonlocal cur, kind
        if cur:
            units.append((start, " ".join(cur), kind))
        cur, kind = [], None

    for n, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            flush()
            fence = not fence
            continue
        if fence:
            continue
        if not line.strip():
            if kind != "item":
                flush()
            meta = in_table = False
            blank = True
            continue
        was_blank, blank = blank, False
        if line.startswith("#"):
            flush()
            continue
        if META.match(line):
            flush()
            meta = not line.rstrip().endswith(".")
            continue
        if meta:  # the wrapped end of a header line that did not finish
            meta = not line.rstrip().endswith(".")
            continue
        if line.lstrip().startswith("|"):
            flush()
            if not in_table:  # the header row
                in_table = True
            elif not RULE.match(line.strip()):
                cur, kind, start = [line.strip()], "row", n
                flush()
            continue
        if ITEM.match(line):
            flush()
            cur, kind, start = [line.strip()], "item", n
            continue
        if kind == "item" and (line[:1].isspace() or not was_blank):
            cur.append(line.strip())
            continue
        if kind == "item":
            flush()
        if not cur:
            start, kind = n, "para"
        cur.append(line.strip())
    flush()
    return units


def problems(text):
    found = []
    lines = text.splitlines()
    units = statements(text)
    if units and CLOSING.match(units[-1][1]):
        units = units[:-1]
    for n, unit, kind in units:
        body = ITEM.sub("", unit, count=1)
        if body.startswith("**Title rests on:**"):
            continue
        visible = HIDDEN.sub("", body)
        if body.startswith("**Dropped**") and not re.match(r"\*\*Dropped\*\* \((%s)\b" % LABELS, body):
            found.append((n, "a dropped hypothesis without its label: " + body))
        elif not LABEL.search(visible):
            found.append((n, body))
    title = next((i for i, l in enumerate(lines) if l.startswith("# ")), None)
    after = next((l for l in lines[title + 1:] if l.strip()), "") if title is not None else ""
    if not (after.startswith("**Title rests on:**") and LABEL.search(HIDDEN.sub("", after))):
        found.insert(0, ((title or 0) + 1, "the line under the title is not a labelled **Title rests on:**"))
    return found


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        found = problems(f.read())
    for n, unit in found:
        print("%s:%d: %s" % (argv[0], n, unit[:110] + ("..." if len(unit) > 110 else "")))
    print("report-lint: %d statement(s) without a label" % len(found), file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
