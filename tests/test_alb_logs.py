"""tools/alb-logs.py: parsing, querying, and a fetch that stops in time."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from test_log_access import ACCOUNT, ALB, CHOSEN, ENTRY, r

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("alb_logs", os.path.join(ROOT, "tools", "alb-logs.py"))
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)

LINE = ('https 2026-05-14T14:07:19.000000Z app/web/0 192.0.2.9:4000 192.0.2.31:8080 0.001 -1 -1 502 - 412 272 '
        '"GET https://api.example.com:443/orders?token=hidden HTTP/1.1" "agent \\"quoted\\" 1.0" - - arn '
        '"Root=1" "www.example.com" "cert" 100 2026-05-14T14:07:18.000000Z "forward" "-" "-" '
        '"192.0.2.31:8080" "-" "-" "-" TID_1 "new field"')


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = t.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Parse(unittest.TestCase):
    def test_an_escaped_quote_does_not_shift_columns(self):
        rec = t.parse_line(LINE)
        self.assertEqual(rec["user_agent"], 'agent "quoted" 1.0')
        self.assertEqual((rec["rule"], rec["actions"], rec["connection_id"], rec["extra_1"]),
                         ("100", "forward", "TID_1", "new field"))

    def test_host_and_sni_are_different_columns(self):
        rec = t.parse_line(LINE)
        self.assertEqual((rec["host"], rec["sni"]), ("api.example.com", "www.example.com"))

    def test_query_strings_are_shown_only_on_request(self):
        self.assertNotIn("hidden", json.dumps(t.parse_line(LINE)))
        self.assertEqual(t.parse_line(LINE)["path"], "/orders")
        self.assertEqual(t.parse_line(LINE, with_query=True)["path"], "/orders?token=hidden")
        moved = LINE.replace('"forward" "-"', '"redirect" "https://example.com/?code=hidden"').replace("token=", "a=")
        self.assertNotIn("code=hidden", json.dumps(t.parse_line(moved)))

    def test_malformed_request_keeps_its_place(self):
        rec = t.parse_line(LINE.replace("GET https://api.example.com:443/orders?token=hidden HTTP/1.1", "-"))
        self.assertEqual((rec["method"], rec["host"], rec["path"], rec["rule"]), ("", "", "-", "100"))


class Query(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        subprocess.run([sys.executable, os.path.join(ROOT, "examples", "northwind", "make-logs.py"), cls.tmp],
                       check=True, stdout=subprocess.DEVNULL)
        cls.dir = os.path.join(cls.tmp, "alb")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_the_example_gives_its_own_numbers(self):
        code, out, err = run("query", "--dir", self.dir, "--elb-status", "502", "--count-by", "target,target_status")
        self.assertEqual((code, out), (0, "count\ttarget\ttarget_status\n150\t192.0.2.31:8080\t-\n"
                                          "17\t192.0.2.31:8080\t502\n"))
        self.assertIn("167 of 14422 requests matched", err)

    def test_truncated_is_said_exactly_when_something_is_left_out(self):
        for limit, more in (("16", True), ("17", False)):
            _, out, _ = run("query", "--dir", self.dir, "--target-status", "502", "--limit", limit)
            self.assertEqual("# TRUNCATED" in out, more, limit)

    def test_the_end_of_the_window_is_not_included(self):
        _, out, _ = run("query", "--dir", self.dir, "--elb-status", "502", "--count-by", "elb_status",
                        "--time-from", "2026-05-14T14:07", "--time-to", "2026-05-14T14:18")
        self.assertIn("49\t502", out)

    def test_an_unknown_column_is_an_error_not_an_empty_one(self):
        code, out, err = run("query", "--dir", self.dir, "--count-by", "domain")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("no column domain", err)


class Fetch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.copied, self.size = [], 1000
        patch = mock.patch.object(r, "SOURCE", self.tmp)
        patch.start()
        self.addCleanup(patch.stop)

    def key(self, name, start=ACCOUNT):
        return "%seu-west-1/2026/05/14/%s_elasticloadbalancing_eu-west-1_app.%s.0_x.log.gz" % (ALB["path"], start, name)

    def fetch(self, *extra, entry=CHOSEN, left=60):
        r.save_state("northwind", {"accounts": [entry]})
        keys = [self.key("web"), self.key("web-2"), self.key("web", "conn_log." + ACCOUNT)]

        def copy(command, stdout=None):
            self.copied.append(command)
            with open(os.path.join(command[6], "a.log.gz"), "w") as f:
                f.write("x")
            return 0
        answer = json.dumps({"Contents": [{"Key": k, "Size": self.size} for k in keys]})
        with mock.patch.object(t, "access", lambda: r), mock.patch.object(r, "aws", lambda *a, **k: answer), \
                mock.patch.object(r, "session_left", lambda *a, **k: left), \
                mock.patch.object(t.subprocess, "call", copy):
            return run("fetch", "--target", "northwind", "--date", "2026-05-14", *extra)

    def test_only_the_chosen_balancer_is_counted_and_kept_private(self):
        code, out, err = self.fetch()
        self.assertEqual(code, 0, err)
        self.assertIn("1 objects", err)
        self.assertIn("agentic-ops-northwind-logs", self.copied[0])
        self.assertTrue(out.startswith(self.tmp))
        self.assertEqual(stat.S_IMODE(os.stat(os.path.join(out.strip(), "a.log.gz")).st_mode), 0o600)

    def test_a_day_above_the_limit_is_not_downloaded(self):
        self.size = 501 * 10 ** 6
        code, out, err = self.fetch()
        self.assertEqual((code, out, self.copied), (1, "", []))
        self.assertIn("nothing was downloaded", err)
        self.assertEqual(self.fetch("--max-mb", "600")[0], 0)

    def test_closed_or_unchosen_logs_name_the_command(self):
        self.assertIn("make login TARGET=northwind LOGS=1", self.fetch(left=0)[2])
        self.assertIn("make logs TARGET=northwind", self.fetch(entry=ENTRY)[2])
        self.assertIn("not among the chosen sources", self.fetch("--balancer", "other")[2])
        self.assertEqual(self.copied, [])


if __name__ == "__main__":
    unittest.main()
