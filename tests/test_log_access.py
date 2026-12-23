"""Log access in tools/aws-role.py: the operator's choice, the second session, check, removal."""
import argparse
import contextlib
import datetime
import io
import json
import os
import shutil
import stat
import tempfile
import unittest
from unittest import mock

from test_aws_role import CREDS, NOW, r

ACCOUNT = "123456789012"
ROLES = "arn:aws:iam::%s:role/" % ACCOUNT
ALB = {"kind": "alb", "region": "eu-west-1", "balancer": "web", "bucket": "northwind-logs",
       "path": "lb/AWSLogs/%s/elasticloadbalancing/" % ACCOUNT}
GROUP = {"kind": "group", "region": "eu-west-1", "name": "/northwind/api", "kms": False,
         "arn": "arn:aws:logs:eu-west-1:%s:log-group:/northwind/api:*" % ACCOUNT}
OTHER = dict(GROUP, name="/northwind/db", arn=GROUP["arn"].replace("/api", "/db"))
ENTRY = {"env": None, "account": ACCOUNT, "region": "eu-west-1", "regions": ["eu-west-1"], "stack_region": "eu-west-1",
         "role_arn": ROLES + r.ROLE, "profile": "agentic-ops-northwind", "operator_profile": "work",
         "operator_profile_created": False, "operator_user": False, "admin_profile": "work",
         "admin_profile_created": False}
CHOSEN = dict(ENTRY, logs={"role_arn": ROLES + r.LOGS_ROLE, "profile": "agentic-ops-northwind-logs",
                           "sources": [ALB, GROUP]})


class Pure(unittest.TestCase):
    def test_names_cannot_clash_with_the_logs_profile(self):
        self.assertEqual(r.logs_profile_name("northwind", "prod"), "agentic-ops-northwind-prod-logs")
        for target, env in (("northwind", "logs"), ("northwind", "prod-logs"), ("northwind-logs", None)):
            with self.assertRaises(ValueError, msg=(target, env)):
                r.profile_name(target, env)

    def test_picks(self):
        self.assertEqual(r.parse_picks("1, 3-5", 6), [0, 2, 3, 4])
        self.assertEqual(r.parse_picks("none", 6), [])
        for bad in ("", "0", "7", "5-3", "all", "1;2"):
            with self.assertRaises(ValueError, msg=bad):
                r.parse_picks(bad, 6)

    def test_parameters_name_exactly_the_chosen_sources(self):
        self.assertEqual(r.log_params([ALB, GROUP, GROUP]), {
            "LogGroupArns": [GROUP["arn"]], "BucketArns": ["arn:aws:s3:::northwind-logs"],
            "ObjectArns": ["arn:aws:s3:::northwind-logs/%s*" % ALB["path"]], "KeyPrefixes": [ALB["path"] + "*"]})
        self.assertIsNone(r.log_params_problem(r.log_params([ALB, GROUP])))
        many = [dict(GROUP, arn=GROUP["arn"].replace("api", "api-%03d" % i)) for i in range(60)]
        self.assertIn("too many", r.log_params_problem(r.log_params(many)))

    def test_access_log_source_is_the_load_balancers_own_path(self):
        on = {"access_logs.s3.enabled": "true", "access_logs.s3.bucket": "northwind-logs"}
        self.assertEqual(r.alb_source("eu-west-1", "web", ACCOUNT, dict(on, **{"access_logs.s3.prefix": "lb"})), ALB)
        self.assertEqual(r.alb_source("eu-west-1", "web", ACCOUNT, on)["path"], ALB["path"][3:])
        self.assertIsNone(r.alb_source("eu-west-1", "web", ACCOUNT, {"access_logs.s3.enabled": "false"}))
        for pattern in ("*", "a?", "${aws:username}", "a,b"):
            got = r.alb_source("eu-west-1", "web", ACCOUNT, dict(on, **{"access_logs.s3.prefix": pattern}))
            self.assertIsInstance(got, str, pattern)

    def test_the_logs_profile_is_not_an_orphan(self):
        self.assertEqual(r.orphan_profiles(["agentic-ops-northwind", "agentic-ops-northwind-logs"], [CHOSEN]), [])


class Local(unittest.TestCase):
    """Commands against a temporary source/, with the AWS CLI replaced."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.calls, self.answers = [], {}
        for patch in (mock.patch.object(r, "SOURCE", os.path.join(self.tmp, "source")),
                      mock.patch.object(r, "AWS_CONFIG", os.path.join(self.tmp, "config")),
                      mock.patch.object(r, "aws", self.aws), mock.patch.object(r, "now", lambda: NOW),
                      mock.patch.object(r, "need_tty", lambda command: None),
                      mock.patch.object(r, "identity", lambda p: {"Account": ACCOUNT, "Arn": "arn:x:user/me"}),
                      mock.patch.object(r, "probe", lambda p: (True, ACCOUNT + " user/me")),
                      mock.patch.object(r, "hook_active", lambda: True)):
            patch.start()
            self.addCleanup(patch.stop)

    def aws(self, *args, capture=True):
        self.calls.append(args)
        answer = self.answers.get(args[:2], "" if capture else 0)
        answer = answer(args) if callable(answer) else answer
        if isinstance(answer, Exception):
            raise answer
        return answer

    def save(self, entry, target="northwind"):
        r.save_state(target, {"accounts": [entry]})

    def entry(self):
        return r.load_json(r.state_path("northwind"))["accounts"][0]

    def run_tool(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = r.main(list(argv))
            except SystemExit as e:
                code = e.code
        return code, out.getvalue() + err.getvalue()

    def login(self, *flags):
        taken = []

        def assume(operator, role_arn, seconds):
            taken.append(role_arn)
            return CREDS
        with mock.patch.object(r, "assume", assume):
            code, out = self.run_tool("login", "--target", "northwind", "--no-scan", "--duration", "8h", *flags)
        return code, out, taken

    def test_login_opens_logs_only_when_asked_and_closes_them_otherwise(self):
        self.save(CHOSEN)
        main, logs = r.cache_path("northwind"), r.cache_path("northwind", logs=True)
        self.assertNotEqual(main, logs)
        code, _, taken = self.login()
        self.assertEqual((code, taken, os.path.exists(logs)), (0, [ROLES + r.ROLE], False))
        code, _, taken = self.login("--logs")
        self.assertEqual((code, taken), (0, [ROLES + r.ROLE, ROLES + r.LOGS_ROLE]))
        self.assertEqual(r.load_json(logs)["deadline"], r.load_json(main)["deadline"])
        self.assertEqual(stat.S_IMODE(os.stat(logs).st_mode), 0o600)
        code, out, _ = self.login()
        self.assertFalse(os.path.exists(logs))
        self.assertIn("log session closed", out)

    def test_login_with_logs_but_nothing_chosen_names_make_logs(self):
        self.save(ENTRY)
        code, out, taken = self.login("--logs")
        self.assertEqual((code, taken), (1, [ROLES + r.ROLE]))
        self.assertIn("make logs TARGET=northwind", out)

    def test_log_credentials_end_at_the_deadline(self):
        self.save(CHOSEN)
        code, out = self.run_tool("creds", "--target", "northwind", "--logs")
        self.assertEqual(code, 1)
        self.assertIn("make login TARGET=northwind LOGS=1", out)
        self.login("--logs")
        code, out = self.run_tool("creds", "--target", "northwind", "--logs")
        self.assertEqual((code, json.loads(out)["AccessKeyId"]), (0, CREDS["AccessKeyId"]))
        with mock.patch.object(r, "now", lambda: NOW + datetime.timedelta(hours=8)):
            code, out = self.run_tool("creds", "--target", "northwind", "--logs")
        self.assertEqual(code, 1)
        self.assertIn("ended at", out)

    def check(self, broken=None, buckets=("northwind-logs", "northwind-data")):
        def role(args):
            logs = args[args.index("--profile") + 1].endswith("-logs")
            return "arn:aws:sts::%s:assumed-role/%s/agentic-ops" % (ACCOUNT, r.LOGS_ROLE if logs else r.ROLE)

        def read(args):
            chosen = GROUP["name"] in args or (ALB["bucket"] in args and "--prefix" in args)
            if chosen != (broken in args):
                return "{}"
            return RuntimeError("An error occurred (AccessDeniedException)")
        no = RuntimeError("An error occurred (AccessDeniedException)")
        self.answers = {("sts", "get-caller-identity"): role, ("secretsmanager", "get-secret-value"): no,
                        ("ecs", "describe-task-definition"): no, ("logs", "filter-log-events"): read,
                        ("s3api", "list-objects-v2"): read,
                        ("s3api", "list-buckets"): json.dumps(list(buckets))}
        with mock.patch.object(r.shutil, "which", lambda name: "/usr/bin/" + name):
            return self.run_tool("check", "--target", "northwind")

    def test_check_proves_what_is_read_and_what_is_not(self):
        self.save(CHOSEN)
        self.login("--logs")
        code, out = self.check()
        self.assertEqual(code, 0, out)
        for line in ("OK    assumes the logs role", "OK    can read load balancer web", "OK    can read log group /nor",
                     "OK    logs role cannot read another log group", "OK    logs role cannot read another bucket",
                     "OK    logs role cannot read the rest of its bucket", "OK    logs role cannot read secrets"):
            self.assertIn(line, out)
        # Each of these answering the other way fails the check.
        for broken in (GROUP["name"], ALB["bucket"], r.PROBE, "northwind-data"):
            code, out = self.check(broken)
            self.assertEqual(code, 1, broken)
            self.assertIn("FAIL  ", out)

    def test_check_says_when_there_is_no_other_bucket_to_try(self):
        self.save(CHOSEN)
        self.login("--logs")
        code, out = self.check(buckets=("northwind-logs",))
        self.assertEqual(code, 0, out)
        self.assertNotIn("cannot read another bucket", out)
        self.assertIn("NOTE  logs role and another bucket: not tried, the account has no bucket", out)

    def test_check_without_a_log_session_does_not_fail(self):
        for entry, said in ((ENTRY, "logs: off"), (CHOSEN, "logs: closed")):
            self.save(entry)
            self.login()
            code, out = self.check()
            self.assertEqual(code, 0, out)
            self.assertIn(said, out)
            self.assertNotIn("logs role", out)

    def choose(self, answer, yes=True, entry=ENTRY, describe=lambda args: "CREATE_COMPLETE"):
        self.save(entry)
        self.login()
        self.calls, asked = [], []
        self.answers = {
            ("elbv2", "describe-load-balancers"): json.dumps({"LoadBalancers": [
                {"Type": "application", "LoadBalancerName": "web", "LoadBalancerArn": "web"},
                {"Type": "network", "LoadBalancerName": "tcp", "LoadBalancerArn": "tcp"}]}),
            ("elbv2", "describe-load-balancer-attributes"): json.dumps({"Attributes": [
                {"Key": "access_logs.s3.enabled", "Value": "true"},
                {"Key": "access_logs.s3.bucket", "Value": "northwind-logs"},
                {"Key": "access_logs.s3.prefix", "Value": "lb"}]}),
            ("logs", "describe-log-groups"): json.dumps({"logGroups": [
                {"logGroupName": g["name"], "arn": g["arn"]} for g in (GROUP, OTHER)]}),
            ("cloudformation", "describe-stacks"): describe,
            ("iam", "get-role"): RuntimeError("An error occurred (NoSuchEntity)")}
        with mock.patch.object(r, "ask", lambda prompt, default="": default if answer is None else answer), \
                mock.patch.object(r, "confirm", lambda q: asked.append(q) or yes):
            code, out = self.run_tool("logs", "--target", "northwind")
        return code, out, asked, [c for c in self.calls if c[:2] == ("cloudformation", "deploy")]

    def test_logs_creates_the_role_for_the_picked_sources_after_yes(self):
        code, out, asked, deploys = self.choose("1,2")
        self.assertEqual((code, len(asked), len(deploys)), (0, 1, 1))
        overrides = deploys[0][deploys[0].index("--parameter-overrides") + 1:]
        self.assertIn("LogGroupArns=" + GROUP["arn"], overrides)
        self.assertNotIn("/northwind/db", " ".join(overrides))
        self.assertIn("sent to the model provider", out)
        self.assertLess(out.index(GROUP["arn"]), out.index("OK  2 sources"))
        self.assertEqual(self.entry()["logs"]["sources"], [ALB, GROUP])
        self.assertIn(("configure", "set", "region", "eu-west-1", "--profile", "agentic-ops-northwind-logs"),
                      self.calls)

    def test_logs_after_the_session_ended_names_all_three_steps(self):
        self.save(ENTRY)
        err = io.StringIO()
        with mock.patch.object(r, "need_tty", lambda c: None), mock.patch.object(r, "session_left", lambda *a, **k: 0), \
                contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            r.cmd_logs(argparse.Namespace(target="northwind", env=None))
        text = err.getvalue()
        self.assertLess(text.index("make login TARGET=northwind,"), text.index("make logs TARGET=northwind"))
        self.assertLess(text.index("make logs TARGET=northwind"), text.index("make login TARGET=northwind LOGS=1"))

    def test_logs_without_yes_changes_nothing(self):
        code, _, _, deploys = self.choose("1,2", yes=False)
        self.assertEqual((code, deploys), (1, []))
        self.assertNotIn("logs", self.entry())

    def test_logs_keeps_the_current_choice_on_enter(self):
        self.choose(None, entry=CHOSEN)
        self.assertEqual(self.entry()["logs"]["sources"], [ALB, GROUP])

    def test_choosing_none_deletes_the_role(self):
        code, out, asked, deploys = self.choose("none", entry=CHOSEN)
        self.assertEqual((code, deploys), (0, []), out)
        self.assertIn("delete role " + r.LOGS_ROLE, asked[0])
        self.assertTrue(any(c[:2] == ("cloudformation", "delete-stack") and r.LOGS_STACK in c for c in self.calls))
        self.assertFalse(any(c[:2] == ("cloudformation", "delete-stack") and r.STACK in c for c in self.calls))
        self.assertNotIn("logs", self.entry())

    def test_connections_to_one_account_share_the_role(self):
        self.save(dict(CHOSEN, logs=dict(CHOSEN["logs"], sources=[OTHER])), target="southwind")
        _, out, _, deploys = self.choose("2")
        self.assertIn("LogGroupArns=%s,%s" % (GROUP["arn"], OTHER["arn"]), deploys[0])
        self.assertIn("they share the role", out)
        # Turning one off leaves the other's sources in place.
        _, _, _, deploys = self.choose("none", entry=CHOSEN)
        self.assertIn("LogGroupArns=" + OTHER["arn"], deploys[0])
        self.assertFalse(any(c[:2] == ("cloudformation", "delete-stack") for c in self.calls))

    def test_the_logs_stack_stays_in_the_region_it_was_created_in(self):
        away = dict(CHOSEN, region="eu-central-1", regions=["eu-central-1"], stack_region="eu-central-1",
                    logs=dict(CHOSEN["logs"], sources=[OTHER], stack_region="eu-central-1"))
        self.save(away, target="southwind")
        _, _, _, deploys = self.choose("2")
        self.assertEqual(deploys[0][deploys[0].index("--region") + 1], "eu-central-1")
        self.assertEqual(self.entry()["logs"]["stack_region"], "eu-central-1")
        # The last connection to turn it off deletes it there.
        r.save_state("southwind", {"accounts": []})
        _, out, _, _ = self.choose("none", entry=dict(CHOSEN, logs=dict(CHOSEN["logs"], stack_region="eu-central-1")))
        gone = [c[c.index("--region") + 1] for c in self.calls if c[:2] == ("cloudformation", "delete-stack")]
        self.assertEqual(gone, ["eu-central-1"], out)

    def test_a_logs_stack_made_before_its_region_was_kept_is_found(self):
        old = dict(CHOSEN, region="eu-central-1", regions=["eu-central-1"], stack_region="eu-central-1",
                   logs=dict(CHOSEN["logs"], sources=[OTHER]))  # no stack_region: chosen before it was kept
        self.save(old, target="southwind")

        def where(args):
            region = args[args.index("--region") + 1]
            if region != "eu-central-1":
                raise RuntimeError("An error occurred (ValidationError): Stack with id agentic-ops-logs does not exist")
            return "UPDATE_COMPLETE"
        _, _, _, deploys = self.choose("2", describe=where)
        self.assertEqual(deploys[0][deploys[0].index("--region") + 1], "eu-central-1")
        self.assertEqual(self.entry()["logs"]["stack_region"], "eu-central-1")

    def test_disconnect_removes_everything_of_log_access(self):
        self.save(CHOSEN)
        self.login("--logs")
        raw = os.path.join(r.raw_logs_dir("northwind"), "alb")
        os.makedirs(raw)
        with open(os.path.join(raw, "a.log.gz"), "w") as f:
            f.write("x")
        with open(r.AWS_CONFIG, "w") as f:
            f.write("[profile agentic-ops-northwind-logs]\nregion = eu-west-1\n\n[profile work]\nregion = eu-west-1\n")
        self.answers = {("cloudformation", "describe-stacks"): "CREATE_COMPLETE",
                        ("iam", "get-role"): RuntimeError("An error occurred (NoSuchEntity)")}
        asked = []
        with mock.patch.object(r, "confirm", lambda q: asked.append(q) or True):
            code, out = self.run_tool("disconnect", "--target", "northwind")
        self.assertEqual(code, 0, out)
        self.assertIn(r.LOGS_ROLE, asked[0])
        self.assertIn("Delete the 1 downloaded log files", asked[1])
        gone = [c[c.index("--stack-name") + 1] for c in self.calls if c[:2] == ("cloudformation", "delete-stack")]
        self.assertEqual(gone, [r.LOGS_STACK, r.STACK])
        self.assertFalse(os.path.exists(r.cache_path("northwind", logs=True)) or os.path.exists(raw))
        with open(r.AWS_CONFIG) as f:
            self.assertEqual(f.read().strip(), "[profile work]\nregion = eu-west-1")


class OperatorOnly(unittest.TestCase):
    def test_logs_refuses_without_a_terminal(self):
        err = io.StringIO()
        with mock.patch.object(r.sys, "stdin", io.StringIO()), contextlib.redirect_stderr(err), \
                self.assertRaises(SystemExit) as stopped:
            r.cmd_logs(argparse.Namespace(target="northwind", env=None))
        self.assertEqual(stopped.exception.code, 1)
        self.assertIn("by the operator", err.getvalue())


if __name__ == "__main__":
    unittest.main()
