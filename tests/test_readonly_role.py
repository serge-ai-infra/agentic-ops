"""The discovery role must stay narrow: nothing it allows may read data."""

import fnmatch
import os
import re
import unittest

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "iam", "readonly-role.yaml")


def actions(text, policy):
    """Action list of one inline policy, read from the template text (no YAML parser in stdlib)."""
    block = text.split("PolicyName: %s" % policy, 1)[1]
    block = re.split(r"\n\s*- PolicyName:|\nOutputs:", block, maxsplit=1)[0]
    return [m.group(1) for m in re.finditer(r"^\s*- ([a-z0-9-]+:[A-Za-z*]+)", block, re.M)]


class ReadOnlyRole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(TEMPLATE) as f:
            text = f.read()
        cls.text = text
        cls.allow = actions(text, "discovery")
        cls.deny = actions(text, "no-data")

    def test_lists_are_read(self):
        self.assertGreater(len(self.allow), 10)
        self.assertGreater(len(self.deny), 5)

    def test_no_service_wide_wildcard(self):
        self.assertEqual([a for a in self.allow if a.endswith(":*")], [])

    def test_allow_uses_only_read_verbs(self):
        bad = [a for a in self.allow if not re.match(r"[a-z0-9-]+:(Describe|List|Get)", a)]
        self.assertEqual(bad, [])

    def test_nothing_allowed_is_also_denied(self):
        # An Allow that a Deny covers is dead text and hides what the role really does.
        overlap = [a for a in self.allow if any(fnmatch.fnmatchcase(a, d) for d in self.deny)]
        self.assertEqual(overlap, [])

    def test_data_reads_are_denied(self):
        for must in ("s3:GetObject", "secretsmanager:GetSecretValue", "ssm:GetParameter",
                     "kms:Decrypt", "ssm:StartSession",
                     "ecs:DescribeTaskDefinition",      # container environment variables
                     "ec2:DescribeInstanceAttribute",   # user data
                     "lambda:ListFunctions",            # function environment variables
                     "lambda:GetFunctionConfiguration",
                     "ecs:DescribeTasks",               # environment overrides
                     "autoscaling:DescribeLaunchConfigurations",  # user data
                     "ec2:DescribeSpotInstanceRequests",          # user data
                     "ec2:DescribeSpotFleetRequests",             # user data
                     "logs:StartLiveTail", "ssm:GetCommandInvocation"):
            self.assertTrue(any(fnmatch.fnmatchcase(must, d) for d in self.deny), must)

    def test_session_can_last_twelve_hours(self):
        # `make login DURATION=12h` needs the role to allow it; shorter sessions are chosen at login.
        block = self.text.split("MaxSessionSeconds:", 1)[1].split("\n\n", 1)[0]
        self.assertRegex(block, r"Default: 43200\b")


if __name__ == "__main__":
    unittest.main()
