"""Pure helpers of tools/aws-role.py: naming, state, durations, the session cache."""

import argparse
import datetime
import importlib.util
import json
import os
import unittest
from unittest import mock

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "aws-role.py")
spec = importlib.util.spec_from_file_location("aws_role", PATH)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

NOW = datetime.datetime(2026, 5, 14, 9, 0, tzinfo=datetime.timezone.utc)
CREDS = {"AccessKeyId": "ASIAEXAMPLE", "SecretAccessKey": "secret", "SessionToken": "token",
         "Expiration": "2026-05-14T10:00:00+00:00"}
CACHE = {"deadline": "2026-05-14T17:00:00+00:00", "operator_profile": "agentic-ops-northwind-operator",
         "role_arn": "arn:aws:iam::123456789012:role/agentic-ops-readonly", "credentials": CREDS}


class Naming(unittest.TestCase):
    def test_profiles_with_and_without_env(self):
        self.assertEqual(r.profile_name("northwind"), "agentic-ops-northwind")
        self.assertEqual(r.profile_name("northwind", "sandbox"), "agentic-ops-northwind-sandbox")
        self.assertEqual(r.operator_profile_name("northwind", "sandbox"),
                         "agentic-ops-northwind-sandbox-operator")

    def test_names_are_restricted(self):
        for bad in ("Northwind", "north wind", "-x", "a/b", ""):
            with self.assertRaises(ValueError, msg=bad):
                r.profile_name(bad)

    def test_default_is_not_an_environment_name(self):
        # map/raw/default/ is the environment without a name; a second one under that name would share it.
        with self.assertRaises(ValueError):
            r.profile_name("northwind", "default")
        self.assertEqual(r.profile_name("default"), "agentic-ops-default")

    def test_make_args(self):
        self.assertEqual(r.make_args("northwind"), "TARGET=northwind")
        self.assertEqual(r.make_args("northwind", "sandbox"), "TARGET=northwind ENV=sandbox")

    def test_account_id_is_twelve_digits(self):
        self.assertTrue(r.valid_account("123456789012"))
        for bad in ("12345678901", "1234567890123", "12345678901a", "", None):
            self.assertFalse(r.valid_account(bad), bad)


class State(unittest.TestCase):
    def test_same_env_replaces(self):
        state = r.merge_entry({}, {"env": "sandbox", "account": "111111111111"})
        state = r.merge_entry(state, {"env": "sandbox", "account": "222222222222"})
        self.assertEqual(state["accounts"], [{"env": "sandbox", "account": "222222222222"}])

    def test_new_env_adds(self):
        state = r.merge_entry({}, {"env": "sandbox", "account": "111111111111"})
        state = r.merge_entry(state, {"env": None, "account": "222222222222"})
        self.assertEqual(len(state["accounts"]), 2)
        self.assertEqual(r.find_entry(state, None)["account"], "222222222222")
        self.assertIsNone(r.find_entry(state, "prod"))


class Duration(unittest.TestCase):
    def test_accepted(self):
        self.assertEqual(r.parse_duration("30m"), 1800)
        self.assertEqual(r.parse_duration("1h"), 3600)
        self.assertEqual(r.parse_duration("90m"), 5400)
        self.assertEqual(r.parse_duration("12h"), 43200)

    def test_refused(self):
        for bad in ("0", "0h", "10m", "13h", "721m", "abc", "1d", "", None):
            with self.assertRaises(ValueError, msg=bad):
                r.parse_duration(bad)


class Credentials(unittest.TestCase):
    def at(self, hhmm):
        h, m = map(int, hhmm.split(":"))
        return datetime.datetime(2026, 5, 14, h, m, tzinfo=datetime.timezone.utc)

    def test_live_credentials_are_served(self):
        self.assertEqual(r.session_plan(CACHE, NOW), "serve")
        out = json.loads(r.credential_output(CACHE, NOW, "northwind", "sandbox"))
        self.assertEqual(out["Version"], 1)
        self.assertEqual(out["SessionToken"], "token")
        self.assertEqual(r.parse_time(out["Expiration"]), self.at("10:00"))

    def test_renew_inside_the_window(self):
        # credentials end 10:00; at 09:56 they are within the margin -> renew for 1h
        self.assertEqual(r.session_plan(CACHE, self.at("09:56")), ("renew", 3600))
        # near the deadline the renewal is shorter, but never under AWS's 15m minimum
        late = dict(CACHE, credentials=dict(CREDS, Expiration="2026-05-14T16:30:00+00:00"))
        self.assertEqual(r.session_plan(late, self.at("16:30")), ("renew", 1800))
        self.assertEqual(r.session_plan(late, self.at("16:55")), ("renew", 900))

    def test_served_expiration_never_passes_the_deadline(self):
        cache = dict(CACHE, deadline="2026-05-14T09:30:00+00:00")
        out = json.loads(r.credential_output(cache, NOW, "northwind"))
        self.assertEqual(r.parse_time(out["Expiration"]), self.at("09:30"))

    def test_after_the_deadline_names_make_login(self):
        with self.assertRaisesRegex(ValueError, "ended.*make login TARGET=northwind ENV=sandbox"):
            r.credential_output(CACHE, self.at("17:00"), "northwind", "sandbox")

    def test_missing_session_names_make_login(self):
        with self.assertRaisesRegex(ValueError, "make login TARGET=northwind$"):
            r.credential_output(None, NOW, "northwind")
        old_format = dict(CREDS)  # before the window existed: no deadline -> log in again
        self.assertEqual(r.session_plan(old_format, NOW), "none")

    def test_unrenewed_cache_is_not_served(self):
        with self.assertRaisesRegex(ValueError, "cannot renew.*make login"):
            r.credential_output(CACHE, self.at("09:58"), "northwind")

    def test_time_left(self):
        self.assertEqual(r.seconds_left(CACHE, NOW), 8 * 3600)
        self.assertEqual(r.human(3540), "59m")
        self.assertEqual(r.human(7200), "2h00m")
        self.assertEqual(r.human(0), "expired")


class Config(unittest.TestCase):
    TEXT = ("[default]\nregion = eu-west-1\n\n"
            "[profile agentic-ops-northwind-sandbox]\ncredential_process = x\nregion = eu-west-1\n\n"
            "[profile other]\nregion = us-east-1\n")

    def test_removes_only_that_profile(self):
        out = r.remove_profile_text(self.TEXT, "agentic-ops-northwind-sandbox")
        self.assertNotIn("agentic-ops-northwind-sandbox", out)
        self.assertIn("[default]", out)
        self.assertIn("[profile other]\nregion = us-east-1", out)

    def test_section_ignores_position(self):
        moved = r.remove_profile_text(self.TEXT, "agentic-ops-northwind-sandbox") + \
            "\n[profile agentic-ops-northwind-sandbox]\ncredential_process = x\nregion = eu-west-1\n"
        name = "agentic-ops-northwind-sandbox"
        self.assertEqual(r.profile_section(self.TEXT, name), r.profile_section(moved, name))
        self.assertEqual(r.profile_section(self.TEXT, name), "credential_process = x\nregion = eu-west-1")
        self.assertEqual(r.profile_section(self.TEXT, "absent"), "")

    def test_prefix_is_not_a_match(self):
        out = r.remove_profile_text(self.TEXT, "agentic-ops-northwind")
        self.assertEqual(out, self.TEXT)


class ProfileKinds(unittest.TestCase):
    def test_kinds_from_config_files(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            cfg, cred = os.path.join(d, "config"), os.path.join(d, "credentials")
            with open(cfg, "w") as f:
                f.write("[default]\nregion = eu-west-1\n"
                        "[profile a]\nlogin_session = x\n[profile b]\nsso_session = x\n"
                        "[profile c]\nrole_arn = x\nsource_profile = a\n")
            with open(cred, "w") as f:
                f.write("[default]\naws_access_key_id = AKIAEXAMPLE\n")
            old, os.environ["AWS_SHARED_CREDENTIALS_FILE"] = os.environ.get("AWS_SHARED_CREDENTIALS_FILE"), cred
            saved, r.AWS_CONFIG = r.AWS_CONFIG, cfg
            try:
                kinds = r.profile_kinds()
            finally:
                r.AWS_CONFIG = saved
                if old is None:
                    del os.environ["AWS_SHARED_CREDENTIALS_FILE"]
                else:
                    os.environ["AWS_SHARED_CREDENTIALS_FILE"] = old
        self.assertEqual(kinds, {"default": "keys", "a": "aws login", "b": "sso", "c": "role"})


class Probe(unittest.TestCase):
    def test_ok_shows_account_and_identity(self):
        out = json.dumps({"Account": "123456789012", "Arn": "arn:aws:iam::123456789012:user/ops"})
        self.assertEqual(r.probe_status(0, out, ""), (True, "123456789012  user/ops"))

    def test_failures_are_named(self):
        cases = {
            "An error occurred (InvalidClientTokenId) when calling GetCallerIdentity": "invalid keys",
            "An error occurred (ExpiredToken) when calling GetCallerIdentity": "signed out",
            "Error when retrieving token from sso: Token has expired and refresh failed": "signed out",
            "Unable to locate credentials. You can configure credentials by running": "no credentials",
            "something else entirely": "error",
        }
        for err, text in cases.items():
            self.assertEqual(r.probe_status(255, "", err), (False, text), err)


class Template(unittest.TestCase):
    def test_same_template_ignores_trailing_whitespace(self):
        local = "a: 1\nb:\n  - c\n"
        self.assertTrue(r.same_template("a: 1  \nb:\n  - c", local))
        self.assertFalse(r.same_template("a: 1\nb:\n  - d\n", local))
        self.assertFalse(r.same_template({"a": 1}, local))


class Root(unittest.TestCase):
    def test_root_is_detected(self):
        self.assertTrue(r.is_root("arn:aws:iam::123456789012:root"))
        self.assertFalse(r.is_root("arn:aws:iam::123456789012:user/agentic-ops-operator"))
        self.assertFalse(r.is_root("arn:aws:sts::123456789012:assumed-role/admin/ops"))

    def test_temp_password_has_every_class(self):
        for _ in range(50):
            pw = r.temp_password()
            self.assertEqual(len(pw), 24)
            self.assertTrue(any(c.isupper() for c in pw) and any(c.islower() for c in pw))
            self.assertTrue(any(c.isdigit() for c in pw) and any(not c.isalnum() for c in pw))


class Denied(unittest.TestCase):
    def test_access_denied_shapes(self):
        self.assertTrue(r.denied("An error occurred (AccessDeniedException) when calling ..."))
        self.assertTrue(r.denied("... with an explicit deny in an identity-based policy"))
        self.assertFalse(r.denied("An error occurred (ResourceNotFoundException)"))


class Answers(unittest.TestCase):
    """A typo is answered with a reason and asked again, never an exit."""

    def test_admin_profile_differs_from_operator(self):
        self.assertEqual(r.admin_profile_name("northwind", "sandbox"), "agentic-ops-northwind-sandbox-admin")
        self.assertNotEqual(r.admin_profile_name("northwind"), r.operator_profile_name("northwind"))

    def test_name_problem(self):
        self.assertIsNone(r.name_problem("northwind"))
        self.assertIsNotNone(r.name_problem("North Wind"))
        self.assertIsNotNone(r.name_problem(""))
        self.assertIsNone(r.name_problem("", required=False))

    def test_regions_problem(self):
        enabled = ["us-east-1", "eu-west-1"]
        self.assertIsNone(r.regions_problem("us-east-1, eu-west-1", enabled))
        self.assertIn("eu-west-9", r.regions_problem("us-east-1,eu-west-9", enabled))
        self.assertIsNotNone(r.regions_problem(" , ", enabled))
        self.assertEqual(r.split_regions(" us-east-1 ,,eu-west-1"), ["us-east-1", "eu-west-1"])

    def test_ask_until_asks_again(self):
        answers, said = iter(["12345", "123456789012"]), []
        ask, say = r.ask, r.say
        r.ask, r.say = (lambda prompt, default="": next(answers)), said.append
        try:
            got = r.ask_until("Account ID", "", lambda v: None if r.valid_account(v) else "bad")
        finally:
            r.ask, r.say = ask, say
        self.assertEqual(got, "123456789012")
        self.assertEqual(len(said), 1)

    def test_failed_new_sign_in_on_a_clean_mac_asks_again(self):
        """No other profiles: a failed sign-in comes back, with what was typed as the default."""
        seen, saved = [], (r.list_profiles, r.new_sign_in, r.say)

        def fake(ours, typed):
            seen.append(dict(typed))
            if len(seen) == 1:
                typed.update(account="123456789012", region="us-east-1")
                return None
            return ours, True, typed["account"], typed["region"]

        r.list_profiles, r.new_sign_in, r.say = (lambda: []), fake, (lambda *a: None)
        try:
            got = r.sign_in("northwind", None, None)
        finally:
            r.list_profiles, r.new_sign_in, r.say = saved
        self.assertEqual(got, ("agentic-ops-northwind-admin", True, "123456789012", "us-east-1"))
        self.assertEqual(seen[1]["account"], "123456789012")


class Disconnect(unittest.TestCase):
    """Stacks are deleted where they are, and IAM has the last word."""

    def run_with(self, entry, stacks, iam):
        """stacks: {(stack, region)} that exist; iam: names IAM still reports after deletion."""
        calls, saved = [], r.aws

        def fake(*args, capture=True):
            calls.append(args)
            if args[:2] == ("cloudformation", "describe-stacks"):
                if (args[3], args[-1]) in stacks:
                    return "CREATE_COMPLETE"
                raise RuntimeError("Stack with id %s does not exist" % args[3])
            if args[0] == "iam" and args[1].startswith("get-"):
                if args[3] in iam:
                    return "{}"
                raise RuntimeError("An error occurred (NoSuchEntity)")
            return ""

        r.aws = fake
        try:
            return r.delete_from_account(entry, "admin"), calls
        finally:
            r.aws = saved

    def test_only_own_sign_in_profiles_are_removed(self):
        made = {"operator_profile": "agentic-ops-northwind-operator", "operator_profile_created": True,
                "admin_profile": "agentic-ops-northwind-admin", "admin_profile_created": True}
        self.assertEqual(r.profiles_to_remove(made),
                         ["agentic-ops-northwind-operator", "agentic-ops-northwind-admin"])
        # Reconnect switched the admin to the operator's own profile, the flag went stale.
        stale = dict(made, admin_profile="default")
        self.assertEqual(r.profiles_to_remove(stale), ["agentic-ops-northwind-operator"])
        self.assertEqual(r.profiles_to_remove({"operator_profile": "work", "operator_profile_created": False}), [])

    def test_regions_most_likely_first(self):
        self.assertEqual(r.stack_regions({"region": "eu-west-1", "regions": ["eu-west-1", "us-west-2"]}),
                         ["eu-west-1", "us-west-2", "us-east-1"])
        self.assertEqual(r.stack_regions({"stack_region": "us-east-1", "region": "eu-west-1"}),
                         ["us-east-1", "eu-west-1"])

    def test_old_entry_finds_the_stack_in_another_region(self):
        entry = {"region": "eu-west-1", "regions": ["eu-west-1"]}
        left, calls = self.run_with(entry, {(r.STACK, "us-east-1")}, set())
        self.assertEqual(left, [])
        deleted = [c for c in calls if c[:2] == ("cloudformation", "delete-stack")]
        self.assertEqual(deleted[0][-1], "us-east-1")

    def test_role_still_in_iam_is_reported(self):
        entry = {"stack_region": "us-east-1", "operator_user": True}
        left, _ = self.run_with(entry, set(), {r.ROLE})
        self.assertEqual(len(left), 1)
        self.assertIn("role " + r.ROLE, left[0])
        self.assertIn("not found", left[0])


    def test_kept_role_says_how_to_delete_it_later(self):
        entry = {"region": "eu-west-1", "stack_region": "us-east-1", "operator_user": True,
                 "operator_profile": "agentic-ops-northwind-operator", "operator_profile_created": True,
                 "admin_profile": "work"}
        text = "\n".join(r.delete_later(entry, "work", []))
        for stack in (r.STACK, r.OPERATOR_STACK):
            self.assertIn("delete-stack --stack-name %s --profile work --region us-east-1" % stack, text)
        self.assertLess(text.index("delete-login-profile"), text.index("delete-stack"))
        # Shared with another connection: no command that would cut it off.
        self.assertNotIn("delete-stack", "\n".join(r.delete_later(entry, "work", ["northwind/prod"])))
        # disconnect removes this sign-in, so it is not offered as the profile to use.
        own = dict(entry, admin_profile="agentic-ops-northwind-admin", admin_profile_created=True)
        self.assertNotIn("northwind-admin", "\n".join(r.delete_later(own, "agentic-ops-northwind-admin", [])))


class Operator(unittest.TestCase):
    def ensure(self, state, exists, answer=True):
        said, asked, calls = [], [], []
        with mock.patch.multiple(r, stack_state=lambda *a: state, iam_exists=lambda *a: exists, say=said.append,
                                 confirm=lambda q: asked.append(q) or answer, set_password=lambda *a: None,
                                 aws=lambda *a, **k: calls.append(a) or 0,
                                 operator_sign_in=lambda name, *a: name):
            got = r.ensure_operator("admin", "123456789012", "us-east-1", "northwind", None)
        return got, "\n".join(said), asked, calls

    def test_existing_user_is_reused_without_a_deploy(self):
        got, said, asked, calls = self.ensure("same", True)
        self.assertEqual((got, asked, calls), ("agentic-ops-northwind-operator", [], []))
        self.assertIn("already in this account", said)
        self.assertNotIn("would be created", said)

    def test_missing_or_changed_user_is_deployed_on_yes(self):
        for state, word in (("absent", "Create"), ("changed", "Update")):
            got, _, asked, calls = self.ensure(state, state == "changed")
            self.assertTrue(asked[0].startswith(word), asked)
            self.assertEqual(calls[0][:2], ("cloudformation", "deploy"))
        self.assertEqual(self.ensure("absent", False, answer=False)[0], None)


class Confirm(unittest.TestCase):
    def confirm(self, *answers):
        left, said = list(answers), []
        with mock.patch.multiple(r, ask=lambda q: left.pop(0), say=said.append):
            return r.confirm("Delete it?"), said, left

    def test_yes_survives_invisible_characters(self):
        for answer in ("yes", "YES", "yes\x1b[C", "\u200byes", "yes\x00"):
            self.assertEqual(self.confirm(answer), (True, [], []), ascii(answer))

    def test_no_and_enter_are_no(self):
        for answer in ("no", "n", "No", ""):
            self.assertEqual(self.confirm(answer), (False, [], []), answer)

    def test_unclear_answer_is_asked_again_and_shown(self):
        # The first letter is Cyrillic: it looks like yes and is not.
        got, said, left = self.confirm("\u0443es", "y", "yes")
        self.assertEqual((got, left), (True, []))
        self.assertIn("\\u0443es", said[0])
        self.assertEqual(len(said), 2)


class Stopped(unittest.TestCase):
    def test_interrupted_onboard_says_how_to_go_on(self):
        for command, hint in (("onboard", True), ("login", False)):
            with mock.patch.object(r, "cmd_" + command, side_effect=KeyboardInterrupt), \
                    mock.patch("builtins.print") as out:
                self.assertEqual(r.main([command, "--target", "northwind"]), 130)
            text = out.call_args[0][0]
            self.assertIn("stopped.", text)
            self.assertEqual("make onboard TARGET=northwind" in text, hint)


class Orphans(unittest.TestCase):
    def test_only_unused_agentic_ops_profiles(self):
        entries = [{"profile": "agentic-ops-northwind", "operator_profile": "agentic-ops-northwind-operator",
                    "admin_profile": "default"}]
        profiles = ["default", "work", "agentic-ops-northwind", "agentic-ops-northwind-operator",
                    "agentic-ops-northwind-sandbox-admin", "agentic-ops-old-operator"]
        self.assertEqual(r.orphan_profiles(profiles, entries),
                         ["agentic-ops-northwind-sandbox-admin", "agentic-ops-old-operator"])

    def test_no_source_lists_nothing(self):
        """Fresh clone or moved repo: entries are not linked yet, so no profile is called unused."""
        said, saved = [], (r.SOURCE, r.say, r.profile_kinds)
        r.SOURCE, r.say, r.profile_kinds = "/nonexistent/source", said.append, (lambda: {"agentic-ops-x": ""})
        try:
            r.clean_orphans()
        finally:
            r.SOURCE, r.say, r.profile_kinds = saved
        self.assertEqual(said, [])

    def test_nothing_connected_means_every_own_profile_is_left_over(self):
        self.assertEqual(r.orphan_profiles(["default", "agentic-ops-x-admin"], []), ["agentic-ops-x-admin"])


class Check(unittest.TestCase):
    """A closed environment fails the check only when nothing that was asked for is open."""

    def run_check(self, open_envs, target="northwind", env=None, broken=()):
        """Targets: northwind with no env and prod, other with no env. Returns (exit code, output)."""
        entries = {"northwind": [None, "prod"], "other": [None]}
        said = []

        def fake_load(path):
            t, name = path.split(os.sep)[-2:]
            if name == "aws.json":
                return {"accounts": [{"env": e, "profile": r.profile_name(t, e)} for e in entries[t]]}
            is_open = any(path == r.cache_path(t, e) for t2, e in open_envs if t2 == t)
            return dict(CACHE, deadline=("2026-05-14T17:00:00+00:00" if is_open
                                         else "2026-05-14T08:00:00+00:00"))

        def fake_aws(*args, capture=True):
            if args[:2] in (("secretsmanager", "get-secret-value"), ("ecs", "describe-task-definition")):
                raise RuntimeError("An error occurred (AccessDeniedException)")
            if args[0] == "ec2" and args[args.index("--profile") + 1] in broken:
                raise RuntimeError("An error occurred (UnauthorizedOperation)")
            return "arn:aws:sts::123456789012:assumed-role/agentic-ops-readonly/agentic-ops"

        with mock.patch.multiple(r, load_json=fake_load, aws=fake_aws, say=said.append, now=lambda: NOW,
                                 all_targets=lambda: sorted(entries)), \
                mock.patch.object(r.shutil, "which", return_value="aws"):
            rc = r.cmd_check(argparse.Namespace(target=target, env=env))
        return rc, "\n".join(said)

    def test_closed_environment_is_skipped_when_another_is_open(self):
        rc, out = self.run_check([("northwind", None)])
        self.assertEqual(rc, 0)
        self.assertIn("SKIP  no live session: run make login TARGET=northwind ENV=prod", out)
        self.assertNotIn("FAIL", out)

    def test_nothing_open_fails(self):
        rc, out = self.run_check([])
        self.assertEqual(rc, 1)
        self.assertEqual(out.count("FAIL  no live session"), 2)

    def test_named_closed_environment_fails(self):
        rc, out = self.run_check([("northwind", None)], env="prod")
        self.assertEqual(rc, 1)
        self.assertIn("FAIL  no live session: run make login TARGET=northwind ENV=prod", out)

    def test_open_environment_with_a_problem_still_fails(self):
        rc, out = self.run_check([("northwind", None)], broken=["agentic-ops-northwind"])
        self.assertEqual(rc, 1)
        self.assertIn("FAIL  can describe infrastructure", out)

    def test_without_target_every_closed_session_fails(self):
        rc, out = self.run_check([("northwind", None), ("other", None)], target=None)
        self.assertEqual(rc, 1)
        self.assertNotIn("SKIP", out)


class MapAge(unittest.TestCase):
    def check(self, manifest):
        """northwind with an open session and the given scan manifest. Returns (exit code, output)."""
        said = []

        def fake_load(path):
            if path == r.manifest_path("northwind"):
                return manifest
            if path.endswith("aws.json"):
                return {"accounts": [{"env": None, "profile": "agentic-ops-northwind"}]}
            return dict(CACHE)

        def fake_aws(*args, capture=True):
            if args[:2] in (("secretsmanager", "get-secret-value"), ("ecs", "describe-task-definition")):
                raise RuntimeError("An error occurred (AccessDeniedException)")
            return "arn:aws:sts::123456789012:assumed-role/agentic-ops-readonly/agentic-ops"

        with mock.patch.multiple(r, load_json=fake_load, aws=fake_aws, say=said.append, now=lambda: NOW), \
                mock.patch.object(r.shutil, "which", return_value="aws"):
            rc = r.cmd_check(argparse.Namespace(target="northwind", env=None))
        return rc, "\n".join(said)

    def test_check_notes_an_inactive_hook_and_never_fails_on_it(self):
        note = "NOTE  pre-commit hook is not active: run make hooks"
        manifest = {"collected_at": "2026-05-14T08:58:00+00:00"}
        with mock.patch.object(r, "hook_active", return_value=False):
            off = self.check(manifest)
        with mock.patch.object(r, "hook_active", return_value=True):
            on = self.check(manifest)
        self.assertEqual(off[1].splitlines()[-1], note)
        self.assertNotIn(note, on[1])
        self.assertEqual((off[0], on[0]), (0, 0))
        done = mock.Mock(stdout="hooks/\n")
        with mock.patch.object(r.subprocess, "run", return_value=done) as run, \
                mock.patch.object(r.os, "access", return_value=True) as access:
            self.assertTrue(r.hook_active())
        self.assertEqual(access.call_args[0], (os.path.join(r.REPO, "hooks", "pre-commit"), os.X_OK))
        with mock.patch.object(r.subprocess, "run", return_value=done), \
                mock.patch.object(r.os, "access", return_value=False):
            self.assertFalse(r.hook_active())  # set, but no executable hook behind it
        self.assertEqual(run.call_args[0][0][:4], ["git", "-C", r.REPO, "config"])
        with mock.patch.object(r.subprocess, "run", return_value=mock.Mock(stdout="\n")):
            self.assertFalse(r.hook_active())
        with mock.patch.object(r.subprocess, "run", side_effect=OSError):
            self.assertFalse(r.hook_active())

    def test_check_reports_map_age_and_never_fails_on_it(self):
        fresh = self.check({"collected_at": "2026-05-14T08:58:00+00:00"})
        old = self.check({"collected_at": "2026-04-14T09:00:00+00:00"})
        never = self.check(None)
        self.assertIn("OK    map scanned 2m ago", fresh[1])
        self.assertIn("OK    map scanned 30d ago", old[1])
        self.assertIn("NOTE  no map yet: run make scan TARGET=northwind", never[1])
        self.assertEqual((fresh[0], old[0], never[0]), (0, 0, 0))

    def test_ages(self):
        self.assertEqual([r.ago(n) for n in (0, 59, 60, 3600 + 120, 86400 * 2 + 5)],
                         ["just now", "just now", "1m ago", "1h02m ago", "2d ago"])
        self.assertIn("no map yet", r.map_line({"calls": []}, "northwind", "prod", NOW))
        self.assertIn("TARGET=northwind ENV=prod", r.map_line(None, "northwind", "prod", NOW))

    def test_the_manifest_is_where_the_scan_writes_it(self):
        self.assertTrue(r.manifest_path("northwind").endswith(
            os.path.join("northwind", "map", "raw", "default", "manifest.json")))
        self.assertTrue(r.manifest_path("northwind", "prod").endswith(os.path.join("raw", "prod", "manifest.json")))


class LoginScans(unittest.TestCase):
    def login(self, scan_code=0, no_scan=False, env=None):
        """cmd_login with AWS stubbed. Returns (exit code, scan invocations, output)."""
        said, entry = [], {"env": env, "account": "123456789012", "operator_profile": "agentic-ops-northwind-operator",
                           "role_arn": CACHE["role_arn"]}
        who = {"Arn": "arn:aws:iam::123456789012:user/agentic-ops-operator", "Account": "123456789012"}
        with mock.patch.multiple(r, need_tty=lambda c: None, require_entry=lambda t, e: entry,
                                 identity=lambda p: who, assume=lambda *a: CREDS, write_private=lambda *a: None,
                                 say=said.append, now=lambda: NOW), \
                mock.patch.object(r.subprocess, "call", side_effect=scan_code if isinstance(scan_code, Exception)
                                  else None, return_value=scan_code) as call:
            rc = r.cmd_login(argparse.Namespace(target="northwind", env=env, duration="1h", no_scan=no_scan))
        return rc, [c.args[0] for c in call.call_args_list], "\n".join(said)

    def test_login_runs_the_scan_for_the_environment_it_opened(self):
        rc, calls, _ = self.login(env="prod")
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [[r.sys.executable, r.SCAN_TOOL, "--target", "northwind", "--env", "prod"]])
        self.assertTrue(os.path.isfile(r.SCAN_TOOL))
        self.assertEqual(self.login()[1][0][2:], ["--target", "northwind"])

    def test_login_with_scan_0_does_not_scan(self):
        rc, calls, out = self.login(no_scan=True)
        self.assertEqual((rc, calls), (0, []))
        self.assertNotIn("scan", out)

    def test_a_failed_scan_does_not_fail_login(self):
        for failure in (1, OSError("no such file")):
            rc, calls, out = self.login(scan_code=failure)
            self.assertEqual((rc, len(calls)), (0, 1))
            self.assertIn("the session is open. Again: make scan TARGET=northwind", out)

    def test_scan_0_reaches_the_tool_as_a_flag(self):
        with open(os.path.join(os.path.dirname(PATH), "..", "Makefile")) as f:
            self.assertIn("login $(ARGS) $(if $(filter 0,$(SCAN)),--no-scan)", f.read())


class SessionOpened(unittest.TestCase):
    def test_renewal_is_mentioned_only_past_one_hour(self):
        for seconds, renews in ((15 * 60, False), (3600, False), (2 * 3600, True)):
            text = r.session_opened_message("northwind", None, NOW, seconds)
            self.assertEqual("renew hourly" in text, renews, seconds)


if __name__ == "__main__":
    unittest.main()
