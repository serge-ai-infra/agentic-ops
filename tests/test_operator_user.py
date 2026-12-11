"""The operator user may sign in and take the read-only role, nothing else."""

import os
import re
import unittest

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "iam", "operator-user.yaml")


class OperatorUser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(TEMPLATE) as f:
            cls.text = f.read()

    def test_only_two_actions_on_the_role(self):
        actions = re.findall(r"^\s*- ([a-z0-9-]+:[A-Za-z*]+)\s*$", self.text, re.M)
        self.assertEqual(sorted(actions), ["iam:GetRole", "sts:AssumeRole"])
        self.assertIn(":role/${RoleName}", self.text)
        self.assertNotRegex(self.text, r'Resource:\s*"\*"')

    def test_managed_policies_are_sign_in_only(self):
        managed = re.findall(r"iam::aws:policy/([A-Za-z]+)", self.text)
        self.assertEqual(sorted(managed), ["IAMUserChangePassword", "SignInLocalDevelopmentAccess"])

    def test_no_keys_and_no_password_in_template(self):
        self.assertNotIn("AccessKey", self.text)
        self.assertNotIn("LoginProfile", self.text)


if __name__ == "__main__":
    unittest.main()
