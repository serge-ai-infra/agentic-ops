"""The logs role reads the sources it was given and nothing else.

There is no YAML parser in the standard library, so the template is resolved here by a small
reader of the subset it uses, and the result is evaluated the way IAM does: a matching Deny
wins, otherwise a matching Allow is needed.
"""
import fnmatch
import os
import re
import unittest

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "iam", "logs-role.yaml")
READS = ["logs:FilterLogEvents", "logs:GetLogEvents", "s3:GetObject", "s3:ListBucket"]
PATH = "lb/AWSLogs/123456789012/elasticloadbalancing/"
GROUP = "arn:aws:logs:eu-west-1:123456789012:log-group:/northwind/api:*"
CHOSEN = {"LogGroupArns": [GROUP], "ObjectArns": ["arn:aws:s3:::northwind-logs/%s*" % PATH],
          "BucketArns": ["arn:aws:s3:::northwind-logs"], "KeyPrefixes": [PATH + "*"]}
NONE = {name: [] for name in CHOSEN}


def statements(text, params):
    """The role's policy statements, with !If and !Ref resolved for these parameters."""
    body = text.split("- PolicyName: named-logs", 1)[1].split("\nOutputs:", 1)[0].split("Statement:\n", 1)[1]
    body = re.sub(r"\s+#.*", "", body)
    has = {"HasLogGroups": bool(params["LogGroupArns"]), "HasObjects": bool(params["ObjectArns"])}
    out = []
    for item in re.split(r"^ {14}- ", body, flags=re.M)[1:]:
        if item.startswith("!If"):
            condition, yes, no = re.split(r"^ {16}- ", item, flags=re.M)[1:]
            item = yes if has[condition.strip()] else no
        if "NoValue" not in item:
            out.append(statement(item, params))
    return out


def statement(item, params):
    def value(key):
        one = re.search(r"^\s*%s: (.+)$" % re.escape(key), item, re.M)
        if one:
            ref = re.match(r"!Ref (\w+)", one.group(1))
            return params[ref.group(1)] if ref else [one.group(1).strip('"')]
        many = re.search(r"^\s*%s:\n((?:\s+- \S+\n?)+)" % re.escape(key), item, re.M)
        return re.findall(r"- (\S+)", many.group(1)) if many else None
    return {"Sid": value("Sid")[0], "Effect": value("Effect")[0], "Action": value("Action"),
            "NotAction": value("NotAction"), "Resource": value("Resource"), "NotResource": value("NotResource"),
            "StringLike": value("s3:prefix") if "StringLike:" in item else None,
            "StringNotLike": value("s3:prefix") if "StringNotLike:" in item else None}


def any_match(patterns, text):
    return any(fnmatch.fnmatchcase(text, p) for p in patterns)


def allowed(policy, action, resource, prefix=None):
    verdict = False
    for s in policy:
        if not (any_match(s["Action"], action) if s["Action"] else not any_match(s["NotAction"], action)):
            continue
        if not (any_match(s["Resource"], resource) if s["Resource"] else not any_match(s["NotResource"], resource)):
            continue
        if s["StringLike"] and (prefix is None or not any_match(s["StringLike"], prefix)):
            continue
        if s["StringNotLike"] and prefix is not None and any_match(s["StringNotLike"], prefix):
            continue
        if s["Effect"] == "Deny":
            return False
        verdict = True
    return verdict


class LogsRole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(TEMPLATE) as f:
            cls.text = f.read()

    def policy(self, **change):
        return statements(self.text, dict(CHOSEN, **change))

    def test_exactly_four_actions_are_allowed_and_none_on_everything(self):
        allow = [s for s in self.policy() if s["Effect"] == "Allow"]
        self.assertEqual(sorted(a for s in allow for a in s["Action"]), READS)
        for s in allow:
            self.assertTrue(s["Resource"])
            self.assertNotIn("*", s["Resource"])

    def test_chosen_sources_can_be_read(self):
        p = self.policy()
        stream = GROUP[:-1] + "log-stream:one"
        self.assertTrue(allowed(p, "logs:FilterLogEvents", GROUP[:-1]))
        self.assertTrue(allowed(p, "logs:GetLogEvents", stream))
        self.assertTrue(allowed(p, "s3:GetObject", "arn:aws:s3:::northwind-logs/%seu-west-1/a.log.gz" % PATH))
        self.assertTrue(allowed(p, "s3:ListBucket", "arn:aws:s3:::northwind-logs", PATH + "eu-west-1/"))

    def test_everything_else_is_denied_even_under_a_broader_policy(self):
        broad = [{"Sid": "Later", "Effect": "Allow", "Action": ["*"], "NotAction": None, "Resource": ["*"],
                  "NotResource": None, "StringLike": None, "StringNotLike": None}]
        for p in (self.policy(), self.policy() + broad):
            for action, resource, prefix in (
                    ("logs:FilterLogEvents", "arn:aws:logs:eu-west-1:123456789012:log-group:/northwind/api-2:", None),
                    ("logs:GetLogEvents", "arn:aws:logs:us-east-1:123456789012:log-group:/northwind/api:x", None),
                    ("s3:GetObject", "arn:aws:s3:::northwind-logs/lb/backup.sql", None),
                    ("s3:GetObject", "arn:aws:s3:::northwind-data/" + PATH + "a", None),
                    ("s3:ListBucket", "arn:aws:s3:::northwind-data", PATH),
                    ("s3:ListBucket", "arn:aws:s3:::northwind-logs", None),
                    ("s3:ListBucket", "arn:aws:s3:::northwind-logs", ""),
                    ("s3:ListBucket", "arn:aws:s3:::northwind-logs", "lb/")):
                self.assertFalse(allowed(p, action, resource, prefix), (action, resource, prefix))
            for action in ("logs:StartQuery", "logs:StartLiveTail", "logs:Unmask", "logs:DeleteLogGroup",
                           "s3:PutObject", "s3:DeleteObject", "s3:GetObjectVersion", "kms:Decrypt",
                           "secretsmanager:GetSecretValue", "ssm:SendCommand", "sts:AssumeRole", "iam:PassRole",
                           "ec2:DescribeInstances"):
                for resource in ("*", GROUP, CHOSEN["ObjectArns"][0]):
                    self.assertFalse(allowed(p, action, resource), (action, resource))

    def test_only_buckets_or_only_log_groups(self):
        none = dict(ObjectArns=[], BucketArns=[], KeyPrefixes=[])
        for p, reads in ((self.policy(**none), READS[:2]), (self.policy(LogGroupArns=[]), READS[2:]),
                         (statements(self.text, NONE), [])):
            self.assertEqual(sorted(a for s in p if s["Effect"] == "Allow" for a in s["Action"]), reads)
            for s in p:  # IAM rejects a statement with an empty list
                self.assertTrue((s["Action"] or s["NotAction"]) and (s["Resource"] or s["NotResource"]), s)
        self.assertFalse(allowed(self.policy(**none), "s3:GetObject", CHOSEN["ObjectArns"][0]))
        self.assertFalse(allowed(self.policy(LogGroupArns=[]), "logs:FilterLogEvents", GROUP))

    def test_no_kms_and_no_managed_policy(self):
        self.assertNotIn("kms:", self.text)
        self.assertNotIn("ManagedPolicyArns", self.text)

    def test_the_trust_is_the_one_of_the_read_only_role(self):
        with open(os.path.join(os.path.dirname(TEMPLATE), "readonly-role.yaml")) as f:
            readonly = f.read()
        trust = re.compile(r"AssumeRolePolicyDocument:.*?Action: sts:AssumeRole", re.S)
        self.assertEqual(trust.search(self.text).group(0), trust.search(readonly).group(0))


if __name__ == "__main__":
    unittest.main()
