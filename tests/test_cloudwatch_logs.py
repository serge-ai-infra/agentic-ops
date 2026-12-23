"""tools/cloudwatch-logs.py: pages are followed and an incomplete answer says so."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from test_aws_role import NOW
from test_log_access import CHOSEN, GROUP, r

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "cloudwatch-logs.py")
spec = importlib.util.spec_from_file_location("cloudwatch_logs", PATH)
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)


def event(i, text="line"):
    return {"timestamp": int(NOW.timestamp() * 1000) + i, "logStreamName": "one", "message": "%s %d\n" % (text, i)}


class CloudWatch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.calls = []
        self.pages = [{"events": [event(1), event(2)], "nextToken": "a"}, {"events": [], "nextToken": "b"},
                      {"events": [event(3)]}]

    def run_tool(self, *argv, left=60):
        def aws(*args, **kw):
            self.calls.append(args)
            return json.dumps(self.pages[len(self.calls) - 1])
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(r, "SOURCE", self.tmp), mock.patch.object(t, "access", lambda: r), \
                mock.patch.object(r, "aws", aws), mock.patch.object(r, "session_left", lambda *a, **k: left), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            r.save_state("northwind", {"accounts": [CHOSEN]})
            try:
                code = t.main(list(argv), NOW)
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def filter(self, *extra, **kw):
        return self.run_tool("filter", "--target", "northwind", "--group", GROUP["name"], "--start", "2h", *extra, **kw)

    def test_every_page_is_read_also_after_an_empty_one(self):
        code, out, err = self.filter()
        self.assertEqual((code, len(out.splitlines()), len(self.calls)), (0, 3, 3))
        self.assertIn("all of them", err)
        self.assertIn("agentic-ops-northwind-logs", self.calls[0])
        self.assertEqual(self.calls[2][-2:], ("--next-token", "b"))

    def test_truncated_is_said_exactly_when_more_remains(self):
        _, out, _ = self.filter("--limit", "3")
        self.assertNotIn("TRUNCATED", out)
        self.calls = []
        _, out, _ = self.filter("--limit", "2")
        self.assertEqual(len(out.splitlines()), 3)
        self.assertIn("# TRUNCATED: more than 2", out)

    def test_a_group_that_was_not_chosen_is_refused_before_any_call(self):
        code, _, err = self.run_tool("filter", "--target", "northwind", "--group", "/other", "--start", "2h")
        self.assertEqual((code, self.calls), (1, []))
        self.assertIn("make logs", err)

    def test_a_pattern_that_starts_with_a_minus_reaches_aws_whole(self):
        code, _, _ = self.filter("--pattern", '-"MY-015116"')
        self.assertEqual(code, 0)
        self.assertIn('--filter-pattern=-"MY-015116"', self.calls[0])
        self.calls = []
        self.filter("--pattern", "?ERROR ?WARN")
        self.assertIn("--filter-pattern=?ERROR ?WARN", self.calls[0])

    def test_a_closed_session_names_the_command(self):
        code, _, err = self.filter(left=0)
        self.assertEqual((code, self.calls), (1, []))
        self.assertIn("make login TARGET=northwind LOGS=1", err)

    def test_one_event_is_one_line_without_control_characters(self):
        line = t.event_line(dict(event(1), message="a\nb\x1b[31m\tc\r"))
        self.assertEqual(line.split("\t")[2], r"a\nb\x1b[31m\tc\x0d")
        self.assertIn("more characters", t.event_line(dict(event(1), message="x" * 5000)))

    def test_times_are_utc(self):
        self.assertEqual(t.moment("2026-05-14T09:00:00", NOW), t.moment("2026-05-14T09:00:00Z", NOW))
        self.assertEqual(t.utc(t.moment("2h", NOW)), "2026-05-14T07:00:00.000Z")
        with self.assertRaises(ValueError):
            t.moment("yesterday", NOW)


if __name__ == "__main__":
    unittest.main()
