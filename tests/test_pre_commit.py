"""hooks/pre-commit: the rules as pure functions, and the hook against temporary repositories.

Every value the hook refuses is assembled here from parts at run time, so this file, like
the rest of the tree, passes the hook it tests. All such values are invented.
"""
import importlib.machinery
import importlib.util
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(os.path.dirname(HERE), "hooks", "pre-commit")
_loader = importlib.machinery.SourceFileLoader("pre_commit", HOOK)
_spec = importlib.util.spec_from_loader("pre_commit", _loader)
h = importlib.util.module_from_spec(_spec)
sys.dont_write_bytecode, _saved = True, sys.dont_write_bytecode
_loader.exec_module(h)
sys.dont_write_bytecode = _saved

ACCOUNT = "9876" + "5432" + "1098"       # twelve digits, not a placeholder
OTHER = "4444" + "5555" + "6666"
HEX8, HEX17 = "0a1b" + "2c3d", "0a1b2c3d" + "4e5f6a7b8"
GROUPED = "9876-" + "5432-" + "1098"
SECRET, TOKEN = "w" * 40, "t" * 60
SECRETS = {  # the hook's name for the rule -> forms it must refuse
    "an AWS access key id": ["AK" + "IA" + "ABCDEFGHIJKLMNOP", "AS" + "IA" + "ABCDEFGHIJKLMNOP"],
    "an AWS secret access key": ["aws_secret_access_key" + " = abc",
                                 "AWS_SECRET_ACCESS_KEY" + "=" + SECRET,
                                 "aws_secret_access_key" + ": '%s'" % SECRET,
                                 '"SecretAccessKey"' + ': "%s"' % SECRET],
    "an AWS session token": ["AWS_SESSION_TOKEN" + "=" + TOKEN, '"SessionToken"' + ': "%s"' % TOKEN,
                             "aws_session_token" + " = " + TOKEN],
    "a private key": ["-----BEGIN RSA " + "PRIVATE KEY-----", "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----"],
    "a GitHub token": ["gh" + "p_" + "a" * 36, "github" + "_pat_" + "a" * 22],
    "a GitLab token": ["gl" + "pat-" + "b" * 20],
    "a Grafana token": ["gl" + "sa_" + "c" * 16],
    "a JWT": ["ey" + "J" + "d" * 10 + "." + "ey" + "J" + "e" * 10],
}


def details(found):
    return [f[3] for f in found]


class Paths(unittest.TestCase):
    def test_a_path_under_source_is_refused(self):
        paths = ["source", "source/northwind/aws.json", "source/ф.txt"]
        self.assertEqual([f[0] for f in h.path_findings(paths)], ["per-target data"] * 3)
        self.assertEqual([f[0] for f in h.path_findings(["SOURCE/x", "Cache/x", "app/.ENV", "ID_RSA"])],
                         ["per-target data", "tool output", "secrets file", "secrets file"])
        self.assertEqual(h.path_findings(["sources/x.md", "docs/source/x.md", "resource.md"]), [])

    def test_tool_output_directories_are_refused(self):
        found = h.path_findings(["cache/a", "evidence/b/c.tsv", "workdir/d", "cache", "docs/cache/x"])
        self.assertEqual([(f[0], f[1]) for f in found],
                         [("tool output", "cache/a"), ("tool output", "evidence/b/c.tsv"), ("tool output", "workdir/d")])

    def test_archives_dumps_and_keys_are_refused_by_name(self):
        for ext in h.CARRIERS:
            for name in ("docs/x." + ext, "X." + ext.upper()):
                self.assertEqual([f[0] for f in h.path_findings([name])], ["archive, dump or key file"], name)
        self.assertEqual(len(h.CARRIERS), 18)
        self.assertEqual(h.path_findings(["Makefile", "docs/keys.md", "tools/db", "a.sqlx"]), [])

    def test_env_and_private_key_files_are_refused_by_name(self):
        refused = [".env", "app/.env.production", "keys/id_rsa", "id_ed25519", "x/id_ecdsa", "id_dsa"]
        self.assertEqual([f[0] for f in h.path_findings(refused)], ["secrets file"] * len(refused))
        self.assertEqual(h.path_findings(["docs/env.md", ".envrc", "id_rsa.pub", "docs/id_rsa.md"]), [])


class Lines(unittest.TestCase):
    def test_credentials_are_refused_and_not_echoed(self):
        self.assertEqual(sorted(SECRETS), sorted(name for name, _ in h.CREDENTIALS))
        for name, forms in SECRETS.items():
            for secret in forms:
                found = h.text_findings("a.md", 3, "key: %s end" % secret)
                self.assertEqual([(f[0], f[3]) for f in found], [("credential", name)], secret[:12])
                self.assertNotIn(secret, "\n".join(h.report(found, [], "this commit")))
        # Naming the variable is not holding its value: the tools here do both.
        for text in ('env.pop("AWS_SECRET_ACCESS_KEY", None)', 'creds["SecretAccessKey"]', '"AWS_SESSION_TOKEN",',
                     '{"SecretAccessKey": creds, "SessionToken": token}', "AWS_SESSION_TOKEN=$TOKEN"):
            self.assertEqual(h.text_findings("a.py", 1, text), [], text)

    def test_escaped_values_are_refused(self):
        rid = "vpc-" + HEX8
        forms = {
            r'{"a": "x\n%s"}' % rid: rid, r"x\t%s" % rid: rid, "x%2F" + rid: rid, "x%252F" + rid: rid,
            "\x1b[1;32m" + rid + "\x1b[0m": rid, r"\u001b[32m" + rid: rid, r"\x1b[32m" + rid: rid,
            r"\e[32m" + rid: rid, r"\033[32m" + rid: rid, rid.replace("-", "%2D"): rid,
            "%22" + ACCOUNT: ACCOUNT, r"\u0022" + ACCOUNT: ACCOUNT, "acct%20" + GROUPED: GROUPED,
        }
        for text, value in forms.items():
            found = h.text_findings("a", 1, text)
            self.assertEqual(len(found), 1, text)
            self.assertTrue(found[0][3].endswith(value + " (escaped)"), found[0][3])
        nested = {r"{\"SecretAccessKey\": \"%s\"}" % SECRET: "an AWS secret access key",
                  r"{\"SessionToken\":\"%s\"}" % TOKEN: "an AWS session token",
                  r"{\\\"SessionToken\\\":\\\"%s\\\"}" % TOKEN: "an AWS session token"}
        for text, name in nested.items():
            found = h.text_findings("a", 1, text)
            self.assertEqual([(f[0], f[3]) for f in found], [("credential", name + " (escaped)")], text)
            for secret in (SECRET, TOKEN):
                self.assertNotIn(secret, "\n".join(h.report(found, [], "this commit")))
        self.assertEqual(details(h.judge(["docs/x%2F" + rid], [], set())), ["resource id %s (escaped)" % rid])

    def test_unescaping_keeps_plain_findings_and_placeholders(self):
        rid = "vpc-" + HEX8
        self.assertEqual(details(h.text_findings("a", 1, rid)), ["resource id " + rid])
        self.assertEqual(details(h.text_findings("a", 1, r"%s and \n%s" % (rid, rid))), ["resource id " + rid])
        # Decoding spoils these (a thirteenth digit, a letter at the end): found as written.
        self.assertEqual(details(h.text_findings("a", 1, ACCOUNT + "%37")), ["12-digit number " + ACCOUNT])
        self.assertEqual(details(h.text_findings("a", 1, rid + "%41")), ["resource id " + rid])
        self.assertEqual(details(h.text_findings("a", 1, "arn%3Aaws%3Aiam%3A%3A" + ACCOUNT + "%3Arole")),
                         ["12-digit number " + ACCOUNT])
        for value in ("123456789012", "vpc-1", "subnet-pub"):
            for form in (r"\n%s", "%%2F%s", "%%252F%s", r"\u0022%s", "\x1b[32m%s", r"\033[32m%s"):
                self.assertEqual(h.text_findings("a", 1, form % value), [], form % value)

    def test_unescaping_stops_after_three_rounds(self):
        rid = "vpc-" + HEX8
        self.assertEqual(h.ROUNDS, 3)
        self.assertEqual(details(h.text_findings("a", 1, "%25252F" + rid)), ["resource id %s (escaped)" % rid])
        self.assertEqual(h.unescaped("%2525252F"), "%2F")
        self.assertEqual(h.unescaped(r"50% of a\q C:\dir"), r"50% of a\q C:\dir")

    def test_an_account_id_in_groups_of_four_is_refused(self):
        spaced = GROUPED.replace("-", " ")
        for text in (GROUPED, "acct %s." % spaced):
            self.assertEqual([f[0] for f in h.text_findings("a", 1, text)], ["identifier"], text)
        self.assertEqual(details(h.text_findings("a", 1, GROUPED, {ACCOUNT})),
                         ["account id of a connected target: " + GROUPED])
        for text in ("1234-5678-9012", "1111 1111 1111", "2026-05-14 0900", "1234-5678 9012", GROUPED + "0"):
            self.assertEqual(h.text_findings("a", 1, text), [], text)

    def test_a_twelve_digit_number_is_refused(self):
        for text in (ACCOUNT, "id=%s;" % ACCOUNT, "x-%s-y" % ACCOUNT, "(%s)" % ACCOUNT):
            self.assertEqual(details(h.text_findings("a", 1, text)), ["12-digit number " + ACCOUNT], text)
        for text in (ACCOUNT + "7", ACCOUNT[:11], "v" + ACCOUNT[:11] + "x"):
            self.assertEqual(h.text_findings("a", 1, text), [], text)

    def test_the_placeholder_account_and_repeated_digits_pass(self):
        text = "123456789012 111111111111 000000000000 arn:aws:iam::123456789012:role/x"
        self.assertEqual(h.text_findings("a", 1, text), [])
        self.assertEqual(h.text_findings("a", 1, text, accounts={"123456789012"}), [])

    def test_an_arn_with_another_account_is_refused(self):
        found = h.text_findings("a", 1, "arn:aws:iam::%s:role/x and arn:aws-us-gov:s3:eu-west-1:%s:y" % (ACCOUNT, OTHER))
        self.assertEqual(details(found), ["ARN with account " + ACCOUNT, "ARN with account " + OTHER])

    def test_resource_ids_of_real_length_are_refused(self):
        for prefix in h.ID_PREFIXES:
            for tail in (HEX8, HEX17):
                rid = "%s-%s" % (prefix, tail)
                self.assertEqual(details(h.text_findings("a", 1, "see %s." % rid)), ["resource id " + rid], rid)
        self.assertEqual(len(h.ID_PREFIXES), 29)
        passing = "vpc-1 subnet-pub sg-web i-1 api-%s vpc-%s9 xvpc-%s vpc-%s result-%s" % (
            HEX8, HEX8, HEX8, HEX8.upper(), HEX8)
        self.assertEqual(h.text_findings("a", 1, passing), [])
        # Inside a name, or as the tail of a compound id, it is still an id.
        self.assertEqual(details(h.text_findings("a", 1, "my-sg-%s-rule" % HEX8)), ["resource id sg-" + HEX8])
        self.assertEqual(details(h.text_findings("a", 1, "tgw-rtb-" + HEX17)), ["resource id rtb-" + HEX17])

    def test_a_connected_account_id_is_refused_inside_a_longer_string(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "northwind"))
            with open(os.path.join(tmp, "northwind", "aws.json"), "w") as f:
                json.dump({"accounts": [{"account": ACCOUNT, "env": None}, {"account": "123456789012"}]}, f)
            accounts, notes = h.connected_accounts(tmp)
        self.assertEqual((accounts, notes), ({ACCOUNT, "123456789012"}, []))
        inside = "bucket-00%s00-logs" % ACCOUNT
        self.assertEqual(h.text_findings("a", 1, inside), [])  # not bounded: only the connected rule sees it
        self.assertEqual(details(h.text_findings("a", 1, inside, accounts)),
                         ["account id of a connected target: " + ACCOUNT])
        self.assertEqual(details(h.text_findings("a", 1, "id %s" % ACCOUNT, accounts)),
                         ["account id of a connected target: " + ACCOUNT])  # reported once, not twice

    def test_a_clone_path_with_glob_characters_still_reads_accounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "clone [1]*?", "source")
            os.makedirs(os.path.join(source, "northwind"))
            with open(os.path.join(source, "northwind", "aws.json"), "w") as f:
                json.dump({"accounts": [{"account": ACCOUNT}]}, f)
            self.assertEqual(h.connected_accounts(source), ({ACCOUNT}, []))

    def test_no_source_directory_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(h.connected_accounts(os.path.join(tmp, "source")), (set(), []))

    def test_a_broken_state_file_is_a_note_and_other_rules_still_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, body in (("broken", "{not json"), ("listy", "[1]"), ("good", json.dumps({"accounts": [{"account": OTHER}]}))):
                os.makedirs(os.path.join(tmp, name))
                with open(os.path.join(tmp, name, "aws.json"), "w") as f:
                    f.write(body)
            accounts, notes = h.connected_accounts(tmp)
        self.assertEqual(accounts, {OTHER})
        self.assertEqual(len(notes), 2)
        self.assertIn("source/broken/aws.json", notes[0])
        found = h.judge([], [("a", 1, ACCOUNT)], accounts)
        self.assertEqual(details(found), ["12-digit number " + ACCOUNT])
        self.assertIn("pre-commit: NOTE  could not read", h.report(found, notes, "this commit")[0])

    def test_identifiers_in_path_names_are_refused(self):
        found = h.judge(["docs/%s.md" % ACCOUNT, "docs/vpc-%s/x.md" % HEX17, "docs/ok.md"], [], set())
        self.assertEqual([(f[2], f[3]) for f in found],
                         [(None, "12-digit number " + ACCOUNT), (None, "resource id vpc-" + HEX17)])

    def test_a_finding_names_path_and_line(self):
        diff = ("diff --git a/docs/a b.md b/docs/a b.md\n--- a/docs/a b.md\n+++ b/docs/a b.md\n"
                "@@ -4,0 +5,2 @@ heading\n+fine\n+id %s\n@@ -9 +11 @@\n-old %s\n+new\n" % (ACCOUNT, OTHER))
        lines = [("docs/a b.md", number, text) for number, text in h.added_lines(diff)]
        self.assertEqual(lines, [("docs/a b.md", 5, "fine"), ("docs/a b.md", 6, "id " + ACCOUNT), ("docs/a b.md", 11, "new")])
        text = "\n".join(h.report(h.judge([], lines, set()), [], "this commit"))
        self.assertIn("  docs/a b.md:6  identifier: 12-digit number " + ACCOUNT, text)
        self.assertNotIn(OTHER, text)
        self.assertEqual(h.report([], [], "this commit"), [])

    def test_content_is_told_from_headers_by_the_hunk_counts(self):
        # Added lines whose own text starts with "++ ", "@@" or "\": in the diff they look like headers.
        diff = ("--- a/a.md\n+++ b/a.md\n@@ -2,2 +2,5 @@\n-++ old %s\n-gone\n+++ /dev/null\n+id %s\n"
                "+@@ -1 +1 @@\n+++ b/other.md %s\n+\\ last\n\\ No newline at end of file\n"
                "@@ -9,0 +13 @@\n+tail\n" % (OTHER, ACCOUNT, ACCOUNT))
        self.assertEqual(list(h.added_lines(diff)),
                         [(2, "++ /dev/null"), (3, "id " + ACCOUNT), (4, "@@ -1 +1 @@"),
                          (5, "++ b/other.md " + ACCOUNT), (6, "\\ last"), (13, "tail")])
        with_context = "@@ -1,3 +1,4 @@\n same\n+new %s\n same\n same\n" % ACCOUNT
        self.assertEqual(list(h.added_lines(with_context)), [(2, "new " + ACCOUNT)])


class Repo(unittest.TestCase):
    """The hook as git runs it, in a repository made for the test."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.top = os.path.realpath(self.tmp.name)
        # Git's own variables name a repository and an index. Run from a hook or a rebase they
        # name the real one: these tests must never follow them, nor the operator's settings.
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        clean.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        patch = unittest.mock.patch.dict(os.environ, clean, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "test")

    def git(self, *args):
        return subprocess.run(("git",) + args, cwd=self.top, capture_output=True, text=True, check=True).stdout

    def write(self, path, text):
        full = os.path.join(self.top, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(text)

    def run_hook(self, *argv):
        out = io.StringIO()
        return h.main(list(argv), cwd=self.top, out=out), out.getvalue()

    def test_only_added_lines_are_judged(self):
        self.write("a.md", "one\nid %s\nthree\n" % ACCOUNT)
        self.git("add", "a.md")
        code, out = self.run_hook()
        self.assertEqual(code, 1)
        self.assertIn("  a.md:2  identifier: 12-digit number " + ACCOUNT, out)
        self.git("commit", "-q", "--no-verify", "-m", "seed")
        self.write("a.md", "one\nthree\nfour 123456789012 vpc-1 subnet-pub\n")
        self.git("add", "a.md")
        self.assertEqual(self.run_hook(), (0, ""))
        self.git("rm", "-q", "--cached", "a.md")
        self.assertEqual(self.run_hook(), (0, ""))  # deleting a file that held one is fine too

    def test_the_tests_do_not_follow_git_environment(self):
        self.assertEqual(sorted(k for k in os.environ if k.startswith("GIT_")), ["GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"])
        with tempfile.TemporaryDirectory() as victim:
            subprocess.run(["git", "init", "-q", victim], check=True, capture_output=True)
            with unittest.mock.patch.dict(os.environ, {"GIT_DIR": os.path.join(victim, ".git")}):
                Repo.setUp(self)  # what a run under such a variable does first
                self.write("a.md", "x\n")
                self.git("add", "a.md")
                self.git("commit", "-q", "--no-verify", "-m", "seed")
            log = subprocess.run(["git", "-C", victim, "log", "--oneline"], capture_output=True, text=True)
            self.assertEqual(log.stdout, "")
        self.assertEqual(self.git("log", "--oneline").count("seed"), 1)

    def test_a_line_ends_only_at_a_newline(self):
        breaks = ["\f", "a\r", "x\v", "\u2028", "\u2029", "\x1c", "\x85"]
        self.write("a.md", "".join("%s%s\n" % (b, ACCOUNT) for b in breaks))
        self.git("add", "a.md")
        code, out = self.run_hook()
        self.assertEqual(code, 1)
        staged = [line for line in out.splitlines() if "identifier" in line]
        self.assertEqual([line.split()[0] for line in staged], ["a.md:%d" % n for n in range(1, len(breaks) + 1)])
        self.git("commit", "-q", "--no-verify", "-m", "seed")
        everything = [line for line in self.run_hook("--all")[1].splitlines() if "identifier" in line]
        self.assertEqual(everything, staged)  # the two modes agree, line for line

    def test_content_that_looks_like_a_header_is_content(self):
        self.write("a.md", "++ /dev/null\nid %s\n@@ -1 +1 @@\n++ b/other.md %s\n" % (ACCOUNT, OTHER))
        self.git("add", "a.md")
        code, out = self.run_hook()
        self.assertEqual(code, 1)
        self.assertIn("  a.md:2  identifier: 12-digit number " + ACCOUNT, out)
        self.assertIn("  a.md:4  identifier: 12-digit number " + OTHER, out)
        self.assertNotIn("other.md:", out)

    def test_git_pathspec_settings_do_not_hide_content(self):
        self.write("a.md", "one\n")
        self.git("add", "a.md")
        self.git("commit", "-q", "--no-verify", "-m", "seed")
        self.write("a.md", "one\nid %s\n" % ACCOUNT)
        self.write("new [x]*.md", "id %s\n" % OTHER)
        self.git("add", "a.md", "new [x]*.md")
        for name in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
            with unittest.mock.patch.dict(os.environ, {name: "1"}):
                code, out = self.run_hook()
            self.assertEqual(code, 1, name)
            self.assertIn("  a.md:2  identifier", out, name)
            self.assertIn("  new [x]*.md:1  identifier", out, name)

    def test_a_name_that_is_not_utf8_does_not_hide_content(self):
        self.write("x", "id %s\n" % ACCOUNT)
        blob = self.git("hash-object", "-w", "x").strip()
        entry = ("100644 %s\t" % blob).encode() + b"caf\xe9.md\0"
        subprocess.run(["git", "update-index", "-z", "--index-info"], cwd=self.top, input=entry, check=True)
        code, out = self.run_hook()
        self.assertEqual(code, 1)
        self.assertIn("  caf\ufffd.md:1  identifier", out)
        out.encode("utf-8")  # printable: no stray bytes left in the message

    def test_a_changed_file_git_shows_no_diff_for_is_refused(self):
        self.write("a.md", "one\n")
        self.git("add", "a.md")
        self.git("commit", "-q", "--no-verify", "-m", "seed")
        self.write("a.md", "two\n")
        self.git("add", "a.md")
        real = h.git
        with unittest.mock.patch.object(h, "git", lambda cwd, *a, **k: "" if "--text" in a else real(cwd, *a, **k)):
            code, out = self.run_hook()
        self.assertEqual(code, 2)
        self.assertIn("nothing was verified: git showed no diff for a changed file: a.md", out)

    def test_mode_changes_links_and_submodules(self):
        self.write("a.md", "id %s\n" % ACCOUNT)
        self.git("add", "a.md")
        self.git("commit", "-q", "--no-verify", "-m", "seed")
        head = self.git("rev-parse", "HEAD").strip()
        self.git("update-index", "--chmod=+x", "a.md")
        self.git("update-index", "--add", "--cacheinfo", "160000,%s,sub" % head)
        self.assertEqual(self.run_hook(), (0, ""))  # no content was added by either
        os.symlink("../%s/x" % ACCOUNT, os.path.join(self.top, "link"))
        self.git("add", "link")
        self.assertIn("  link:1  identifier", self.run_hook()[1])

    def test_what_git_calls_binary_is_still_read(self):
        with open(os.path.join(self.top, "nul.md"), "wb") as f:
            f.write(b"one\0\nid " + ACCOUNT.encode() + b"\n")
        with open(os.path.join(self.top, "wide.txt"), "wb") as f:
            f.write(("id %s\n" % OTHER).encode("utf-16"))
        self.write(".gitattributes", "plain.md -diff\n")
        self.write("plain.md", "id %s\n" % ACCOUNT)
        self.git("add", "nul.md", "wide.txt", ".gitattributes", "plain.md")
        code, out = self.run_hook()
        self.assertEqual(code, 1)
        for expected in ("  nul.md:2  identifier", "  wide.txt:1  identifier: 12-digit number " + OTHER,
                         "  plain.md:1  identifier"):
            self.assertIn(expected, out)

    def test_the_operators_git_configuration_does_not_change_the_result(self):
        name = "a\tb \u0444.md"
        self.write(name, "".join("line %d\n" % n for n in range(1, 10)))
        self.git("add", name)
        self.git("commit", "-q", "--no-verify", "-m", "seed")
        body = ["line %d\n" % n for n in range(1, 10)]
        body[2], body[5] = "changed\n", "id %s\n" % ACCOUNT
        self.write(name, "".join(body))
        self.git("add", name)
        expected = "  %s:6  identifier: 12-digit number %s" % (name, ACCOUNT)
        self.assertIn(expected, self.run_hook()[1])
        for key, value in (("diff.mnemonicPrefix", "true"), ("diff.noprefix", "true"), ("diff.interHunkContext", "5"),
                           ("diff.context", "3"), ("diff.renames", "copies"), ("core.quotePath", "true")):
            self.git("config", key, value)
            self.assertIn(expected, self.run_hook()[1], key)

    def test_every_finding_is_reported_before_exit_1(self):
        self.write("source/northwind/aws.json", json.dumps({"accounts": [{"account": OTHER}]}))
        self.write("dump.sql.gz", "x")
        self.write("notes.md", "key %s\nacct %s\n" % (SECRETS["an AWS access key id"][0], OTHER))
        self.git("add", "-f", "source/northwind/aws.json", "dump.sql.gz", "notes.md")
        code, out = self.run_hook()
        self.assertEqual(code, 1)
        for expected in ("  source/northwind/aws.json  per-target data: under source/",
                         "  dump.sql.gz  archive, dump or key file",
                         "  notes.md:1  credential: an AWS access key id",
                         "  notes.md:2  identifier: account id of a connected target: " + OTHER):
            self.assertIn(expected, out)
        self.assertNotIn(SECRETS["an AWS access key id"][0], out)
        self.assertIn("--no-verify", out)

    def test_all_mode_reads_every_tracked_file(self):
        self.write("clean.md", "nothing here\n")
        self.write("old.md", "id %s\n" % ACCOUNT)
        self.write("blob.bin", "\0%s" % ACCOUNT)
        self.write("untracked.md", "id %s\n" % OTHER)
        self.git("add", "clean.md", "old.md", "blob.bin")
        self.git("commit", "-q", "--no-verify", "-m", "seed")
        self.assertEqual(self.run_hook(), (0, ""))  # nothing staged: the hook itself is quiet
        code, out = self.run_hook("--all")
        self.assertEqual(code, 1)
        self.assertIn("  old.md:1  identifier", out)
        self.assertIn("  blob.bin:1  identifier", out)  # a NUL byte does not excuse a file
        self.assertNotIn(OTHER, out)
        self.assertEqual(self.run_hook("--everything")[0], 2)

    def test_all_mode_judges_link_targets(self):
        os.symlink("missing/%s" % ACCOUNT, os.path.join(self.top, "bad"))
        os.symlink("missing/file", os.path.join(self.top, "dangling"))
        self.git("add", "bad", "dangling")
        hook, everything = self.run_hook(), self.run_hook("--all")
        line = "  bad:1  identifier: 12-digit number " + ACCOUNT
        for code, out in (hook, everything):
            self.assertEqual(code, 1)
            self.assertEqual([x for x in out.splitlines() if "identifier" in x], [line])

    def test_outside_a_repository_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            env = dict(os.environ, GIT_CEILING_DIRECTORIES=os.path.dirname(os.path.realpath(tmp)))
            with unittest.mock.patch.dict(os.environ, env):
                code = h.main([], cwd=tmp, out=out)
        self.assertEqual(code, 2)
        self.assertIn("nothing was verified", out.getvalue())
        self.assertEqual(len(out.getvalue().splitlines()), 1)

    def test_the_hook_file_is_executable_and_starts_with_python3(self):
        self.assertTrue(os.stat(HOOK).st_mode & stat.S_IXUSR)
        with open(HOOK) as f:
            self.assertEqual(f.readline(), "#!/usr/bin/env python3\n")
        self.write("a.md", "id %s\n" % ACCOUNT)
        self.git("add", "a.md")
        ran = subprocess.run([HOOK], cwd=self.top, capture_output=True, text=True)
        self.assertEqual(ran.returncode, 1)
        self.assertIn("a.md:1", ran.stderr)


if __name__ == "__main__":
    unittest.main()
