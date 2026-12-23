#!/usr/bin/env python3
"""Connect a target's AWS account to the harness through a read-only role.

Operator, in a terminal:

    make onboard                                                   # once per account; asks for the rest
    make login      TARGET=northwind [ENV=sandbox] [DURATION=1h]   # daily; LOGS=1 opens logs too
    make logs       TARGET=northwind [ENV=sandbox]                 # choose which logs may be read
    make disconnect TARGET=northwind [ENV=sandbox]

Anyone, the agent included:

    make check [TARGET=northwind]

`onboard` (macOS only) asks for the target name and environment (or takes
TARGET= / ENV=), installs Homebrew and the AWS CLI if missing, signs the
operator in with `aws login` (console credentials in the browser, no access
keys), finds or creates the role `agentic-ops-readonly` from
iam/readonly-role.yaml, asks which regions to use, and writes the profiles:

    agentic-ops-northwind-sandbox-admin      a new sign-in made by onboard (aws login)
    agentic-ops-northwind-sandbox-operator   the operator user's sign-in, when the admin is root
    agentic-ops-northwind-sandbox            the agent's: credential_process only

An existing profile picked as the sign-in is used as is and never removed.
Run again, `onboard` reconnects: it checks each piece and asks only where one
is broken; REGIONS=a,b changes the regions.

When the only sign-in is the root user (which AWS never lets take a role),
`onboard` offers to create the IAM user `agentic-ops-operator` from
iam/operator-user.yaml: no keys, rights only to `aws login` and to take the
role. Its first console password is temporary and printed once.

`login` opens a session window of DURATION (15m..12h, default 1h). AWS caps
a role taken from an `aws login` sign-in at 1h, so the role is taken for at
most 1h at a time; inside the window the agent's profile (`creds`) renews it
through the operator's sign-in, without a browser. At the deadline `creds`
refuses with "run make login"; so does a renewal whose sign-in has lapsed.
Window and credentials: source/northwind/session-sandbox.json (mode 0600).
With the session open, `login` runs the scan of that environment
(tools/aws-scan.py, the same as `make scan`); SCAN=0 skips it. A scan that
fails is reported and leaves the session open. `check` says when each
environment was last scanned.

`logs` turns on log access, which is off until then. It lists the load
balancers' access logs and the CloudWatch log groups, the operator picks, and a
second role, `agentic-ops-logs` (iam/logs-role.yaml), is created that reads
those and nothing else. `login LOGS=1` takes it until the same deadline, for the
profile agentic-ops-northwind-sandbox-logs; a login without LOGS=1 closes it.
The first role never reads logs.

`onboard`, `login`, `logs` and `disconnect` refuse to run without a terminal.
That keeps an agent that follows CLAUDE.md from signing itself in, extending its
session or widening what it reads. It is not a boundary: a process that fakes a
terminal passes it, and session deadlines are files the agent's user can write.
What AWS enforces is the roles' policies: what can be read, not until when.

Account IDs, ARNs and profiles stay on this machine: ~/.aws/config and
source/<target>/aws.json. `source` is a symlink to ~/.agentic-ops/source
(override with AGENTIC_OPS_HOME).
"""

import argparse
import concurrent.futures
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(REPO, "source")
SCAN_TOOL = os.path.join(REPO, "tools", "aws-scan.py")
MAP_DEFAULT_ENV = "default"  # the directory of an environment without a name, under map/raw/
TEMPLATE = os.path.join(REPO, "iam", "readonly-role.yaml")
OPERATOR_TEMPLATE = os.path.join(REPO, "iam", "operator-user.yaml")
DATA_HOME = os.environ.get("AGENTIC_OPS_HOME", os.path.expanduser("~/.agentic-ops"))
AWS_CONFIG = os.environ.get("AWS_CONFIG_FILE", os.path.expanduser("~/.aws/config"))
LOGS_TEMPLATE = os.path.join(REPO, "iam", "logs-role.yaml")
STACK = ROLE = "agentic-ops-readonly"
LOGS_STACK = LOGS_ROLE = "agentic-ops-logs"
OPERATOR_STACK = OPERATOR_USER = "agentic-ops-operator"
ROLE_SESSION = "agentic-ops"
PROBE = "agentic-ops-probe-does-not-exist"
BREW_INSTALL = 'curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh'
MIN_DURATION, MAX_DURATION, DEFAULT_DURATION = 15 * 60, 12 * 3600, "1h"
# AWS caps a role taken from an `aws login` or federated sign-in at 1h (role chaining),
# so the role is taken for at most 1h at a time and renewed until the operator's deadline.
MIN_ASSUME, MAX_ASSUME, RENEW_MARGIN = 15 * 60, 3600, 5 * 60
NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")


# --- pure helpers (unit-tested) ------------------------------------------------------

def profile_name(target, env=None):
    """agentic-ops-<target>[-<env>]: the agent's profile."""
    for value in (target, env):
        if value is not None and not NAME.match(value):
            raise ValueError("'%s': use lowercase letters, digits and '-'" % value)
    if env == MAP_DEFAULT_ENV:
        raise ValueError("'%s' is taken: it is how the map calls an environment without a name" % env)
    for value in (target, env):
        if value and (value.endswith("-logs") or (value == "logs" and value is env)):
            raise ValueError("'%s' is taken: a name ending in 'logs' would clash with the profile for log access"
                             % value)
    return "agentic-ops-%s%s" % (target, "-" + env if env else "")


def logs_profile_name(target, env=None):
    """The agent's second profile, for the logs the operator named."""
    return profile_name(target, env) + "-logs"


def operator_profile_name(target, env=None):
    return profile_name(target, env) + "-operator"


def admin_profile_name(target, env=None):
    """A new sign-in; separate from the operator's, since a root sign-in needs both."""
    return profile_name(target, env) + "-admin"


def label(target, env=None):
    return target + ("/" + env if env else "")


def make_args(target, env=None, logs=False):
    return "TARGET=%s%s%s" % (target, " ENV=" + env if env else "", " LOGS=1" if logs else "")


def parse_duration(text):
    """'30m', '1h', '90m', '12h' -> seconds. Raises ValueError outside 15m..12h."""
    m = re.match(r"^\s*(\d+)\s*([mh])\s*$", text or "")
    if not m:
        raise ValueError("DURATION '%s': use minutes or hours, e.g. 30m, 2h" % text)
    seconds = int(m.group(1)) * (60 if m.group(2) == "m" else 3600)
    if not MIN_DURATION <= seconds <= MAX_DURATION:
        raise ValueError("DURATION '%s': must be between 15m and 12h" % text)
    return seconds


def valid_account(text):
    return bool(re.match(r"^\d{12}$", text or ""))


def merge_entry(state, entry):
    """Replace the entry for the same env, or add it. Returns the new state."""
    accounts = [a for a in state.get("accounts", []) if a.get("env") != entry.get("env")]
    accounts.append(entry)
    accounts.sort(key=lambda a: a.get("env") or "")
    return dict(state, accounts=accounts)


def find_entry(state, env):
    for a in state.get("accounts", []):
        if a.get("env") == env:
            return a
    return None


def parse_time(text):
    t = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


def seconds_left(cache, now):
    """Seconds until the session window (the operator's deadline) ends; <= 0 when it has."""
    return int((parse_time(cache["deadline"]) - now).total_seconds())


def session_plan(cache, now):
    """What credential_process should do: 'none', 'ended', 'serve', or ('renew', seconds)."""
    if not cache or "deadline" not in cache:
        return "none"
    left = seconds_left(cache, now)
    if left <= 0:
        return "ended"
    creds = cache.get("credentials")
    if creds and (parse_time(creds["Expiration"]) - now).total_seconds() > RENEW_MARGIN:
        return "serve"
    return ("renew", max(MIN_ASSUME, min(MAX_ASSUME, left)))


def session_opened_message(target, env, deadline, seconds):
    """Hourly renewal is worth a word only when the window outlives one set of credentials."""
    return "OK  session for %s until %s (%s)%s" % (
        label(target, env), deadline.isoformat(), human(seconds),
        "; credentials renew hourly until then" if seconds > MAX_ASSUME else "")


def renew_failed_message(target, env, why, logs=False):
    return "cannot renew the %ssession for %s (%s): run make login %s" % (
        "log " if logs else "", label(target, env), why, make_args(target, env, logs))


def credential_output(cache, now, target, env=None, logs=False):
    """JSON for credential_process from a servable cache, or ValueError naming make login.
    Expiration is the earlier of the credentials' own and the deadline, so the CLI asks again
    at the deadline and gets a refusal."""
    plan = session_plan(cache, now)
    what, args = "log session" if logs else "session", make_args(target, env, logs)
    if plan == "none":
        raise ValueError("no %s for %s: run make login %s" % (what, label(target, env), args))
    if plan == "ended":
        raise ValueError("%s for %s ended at %s: run make login %s"
                         % (what, label(target, env), cache["deadline"], args))
    if plan != "serve":
        raise ValueError(renew_failed_message(target, env, "credentials not renewed", logs))
    creds = cache["credentials"]
    expiration = min(parse_time(creds["Expiration"]), parse_time(cache["deadline"]))
    return json.dumps({"Version": 1, "AccessKeyId": creds["AccessKeyId"],
                       "SecretAccessKey": creds["SecretAccessKey"], "SessionToken": creds["SessionToken"],
                       "Expiration": expiration.isoformat()})


def human(seconds):
    if seconds <= 0:
        return "expired"
    h, m = divmod(seconds // 60, 60)
    return "%dh%02dm" % (h, m) if h else "%dm" % m


def ago(seconds):
    if seconds < 60:
        return "just now"
    if seconds >= 86400:
        return "%dd ago" % (seconds // 86400)
    return human(seconds) + " ago"


def map_line(manifest, target, env, at):
    """What check says about the map of one environment. Never a failure: age is not an error."""
    try:
        age = int((at - parse_time(manifest["collected_at"])).total_seconds())
    except (TypeError, KeyError, ValueError):
        return "    NOTE  no map yet: run make scan %s" % make_args(target, env)
    return "    OK    map scanned %s" % ago(max(age, 0))


def profile_section(text, name):
    """Lines of the [profile <name>] section, without the header; '' when absent."""
    out, inside = [], False
    for line in text.splitlines():
        header = re.match(r"^\s*\[([^\]]+)\]", line)
        if header:
            inside = header.group(1).strip() in ("profile " + name, name)
        elif inside and line.strip():
            out.append(line.strip())
    return "\n".join(out)


def remove_profile_text(text, name):
    """~/.aws/config without the [profile <name>] section."""
    out, skip = [], False
    for line in text.splitlines(True):
        header = re.match(r"^\s*\[([^\]]+)\]", line)
        if header:
            skip = header.group(1).strip() in ("profile " + name, name)
        if not skip:
            out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "".join(out))


def same_template(deployed, local):
    """A deployed TemplateBody (string, or parsed if the CLI returned JSON) equals the local file,
    ignoring trailing whitespace."""
    if not isinstance(deployed, str):
        return False  # a parsed body means a different format than our YAML: treat as changed
    norm = lambda t: "\n".join(l.rstrip() for l in t.strip().splitlines())
    return norm(deployed) == norm(local)


def is_root(arn):
    """The root user signs in fine but AWS never lets it take a role."""
    return arn.endswith(":root")


def temp_password(length=24):
    """Satisfies the default IAM password policy and most custom ones: every character class."""
    import secrets
    import string
    classes = (string.ascii_uppercase, string.ascii_lowercase, string.digits, "!@#$%^&*()-_=+")
    while True:
        pw = "".join(secrets.choice("".join(classes)) for _ in range(length))
        if all(any(c in cls for c in pw) for cls in classes):
            return pw


def denied(err):
    return any(s in str(err) for s in ("AccessDenied", "UnauthorizedOperation", "not authorized",
                                       "explicit deny"))


def parse_picks(text, count):
    """'1,3-5' -> [0, 2, 3, 4]; 'none' -> []. Raises ValueError on anything else."""
    if text.strip().lower() == "none":
        return []
    picks = set()
    for part in text.replace(" ", ",").split(","):
        if not part:
            continue
        m = re.match(r"^(\d{1,4})(?:-(\d{1,4}))?$", part)
        first, last = (int(m.group(1)), int(m.group(2) or m.group(1))) if m else (0, 0)
        if not 1 <= first <= last <= count:
            raise ValueError("'%s': use numbers from 1 to %d, e.g. 1,3-5, or none" % (part, count))
        picks.update(range(first - 1, last))
    if not picks:
        raise ValueError("pick at least one number, or type none")
    return sorted(picks)


def log_key(source):
    return (source["kind"], source["region"], source.get("name") or source["bucket"] + "/" + source["path"])


def log_params(sources, partition="aws"):
    """Parameters of iam/logs-role.yaml for these sources, each list sorted and without repeats."""
    objects = [s for s in sources if s["kind"] == "alb"]
    s3 = "arn:%s:s3:::" % partition
    lists = {
        "LogGroupArns": [s["arn"] for s in sources if s["kind"] == "group"],
        "ObjectArns": [s3 + "%s/%s*" % (s["bucket"], s["path"]) for s in objects],
        "BucketArns": [s3 + s["bucket"] for s in objects],
        "KeyPrefixes": [s["path"] + "*" for s in objects]}
    return {name: sorted(set(v)) for name, v in lists.items()}


def log_params_problem(params):
    """AWS limits: 4096 bytes for a parameter, 10240 characters for a role's inline policies.
    Every name is in the policy twice, once allowed and once as the exception to the denial."""
    sizes = {name: len(",".join(v)) for name, v in params.items()}
    if max(sizes.values()) > 4000 or 2 * sum(sizes.values()) + 2000 > 10000:
        return "too many sources for one role; choose fewer"
    return None


def alb_source(region, name, account, attributes):
    """The access-log source of one load balancer; None when it writes none; a string when it
    cannot be used."""
    if attributes.get("access_logs.s3.enabled") != "true" or not attributes.get("access_logs.s3.bucket"):
        return None
    bucket, prefix = attributes["access_logs.s3.bucket"], attributes.get("access_logs.s3.prefix") or ""
    if not re.match(r"^[A-Za-z0-9!_.'()/=@:+-]*$", prefix):
        return "%s (%s): its log prefix has characters that a policy would read as a pattern" % (name, region)
    path = "%sAWSLogs/%s/elasticloadbalancing/" % (prefix.strip("/") + "/" if prefix.strip("/") else "", account)
    return {"kind": "alb", "region": region, "balancer": name, "bucket": bucket, "path": path}


def source_line(source):
    if source["kind"] == "alb":
        return "load balancer %s  (%s)  s3://%s/%s" % (source["balancer"], source["region"], source["bucket"],
                                                       source["path"])
    return "log group %s  (%s)%s" % (source["name"], source["region"],
                                     "  encrypted with your own key: will not be readable" if source.get("kms") else "")


# --- I/O -----------------------------------------------------------------------------

def die(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def say(msg=""):
    print(msg, flush=True)


BACK = -1


def select(prompt, options, default=0, back=False):
    """Arrow-key menu (up/down or j/k, Enter; digits jump; q, Ctrl-C, Ctrl-D stop). Returns the chosen index,
    or BACK on Esc / left arrow / Backspace when back=True."""
    import termios
    import tty
    fd, n, i = sys.stdin.fileno(), len(options), default

    def draw(first):
        if not first:
            sys.stdout.write("\x1b[%dA" % n)
        for k, text in enumerate(options):
            mark = "\x1b[1m> " if k == i else "  "
            sys.stdout.write("\r\x1b[K%s%s\x1b[0m\n" % (mark, text))
        sys.stdout.flush()

    say(prompt + ("  (arrows, Enter; Esc or \u2190 back)" if back else "  (arrows, Enter)"))
    drop_typeahead()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        sys.stdout.write("\x1b[?25l")
        draw(True)
        while True:
            key = os.read(fd, 3).decode(errors="ignore")
            if key in ("\r", "\n"):
                return i
            if key in ("\x1b[A", "k"):
                i = (i - 1) % n
            elif key in ("\x1b[B", "j"):
                i = (i + 1) % n
            elif key.isdigit() and 1 <= int(key) <= n:
                i = int(key) - 1
            elif key in ("q", "\x03"):
                raise KeyboardInterrupt
            elif key == "\x04":  # Ctrl-D: same as at a typed question
                raise EOFError
            elif back and key in ("\x1b", "\x1b[D", "h", "\x7f"):
                return BACK
            draw(False)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        sys.stdout.write("\x1b[?25h")
        sys.stdout.flush()


def profile_kinds():
    """profile -> 'aws login' / 'sso' / 'role' / 'keys' / '', read from the local config files."""
    import configparser
    kinds = {}
    cfg = configparser.RawConfigParser()
    cfg.read([AWS_CONFIG])
    for section in cfg.sections():
        name = section[len("profile "):] if section.startswith("profile ") else section
        keys = cfg[section]
        kinds[name] = ("aws login" if "login_session" in keys else
                       "sso" if "sso_session" in keys or "sso_start_url" in keys else
                       "role" if "role_arn" in keys else
                       "credential_process" if "credential_process" in keys else "")
    creds = configparser.RawConfigParser()
    creds.read([os.environ.get("AWS_SHARED_CREDENTIALS_FILE", os.path.expanduser("~/.aws/credentials"))])
    for name in creds.sections():
        if "aws_access_key_id" in creds[name] and not kinds.get(name):
            kinds[name] = "keys"
    return kinds


def drop_typeahead():
    """Forget keys pressed while a check ran: a stray Enter must not answer the next question."""
    try:
        import termios
        termios.tcflush(sys.stdin.fileno(), termios.TCIFLUSH)
    except (ImportError, OSError, ValueError):
        pass  # not a terminal (tests, pipes)


def ask(prompt, default=""):
    drop_typeahead()
    answer = input("%s%s: " % (prompt, " [%s]" % default if default else "")).strip()
    return answer or default


def plain(answer):
    """The answer without escape sequences (arrow keys) and invisible characters."""
    answer = re.sub(r"\x1b(\[[0-9;?]*[ -/]*[@-~]|O[A-Z])", "", answer)
    return "".join(c for c in answer if unicodedata.category(c)[0] != "C").strip().lower()


def confirm(prompt):
    """Only 'yes' is a yes; 'no', 'n' and Enter are a no. Anything else is asked again: an
    unreadable answer must not pass for a decision."""
    while True:
        raw = ask(prompt + " Type 'yes' to go on, Enter for no")
        answer = plain(raw)
        if answer == "yes":
            return True
        if not raw or answer in ("no", "n"):
            return False
        say("  Got %s, which is neither yes nor no; try again." % ascii(raw))


def ask_until(prompt, default, problem):
    """Ask again until problem(answer) is None; a typo never ends the run."""
    while True:
        answer = ask(prompt, default)
        why = problem(answer)
        if why is None:
            return answer
        say("  %s; try again (Ctrl-C to stop)." % why)


def name_problem(value, required=True):
    if not value:
        return "a name is needed" if required else None
    try:
        profile_name(value)
        return None
    except ValueError as e:
        return str(e)


def need_tty(command):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        die("'make %s' signs in or changes the account, so it runs only in a terminal, "
            "by the operator." % command)


def aws(*args, capture=True):
    env = dict(os.environ, AWS_PAGER="")
    if not capture:
        return subprocess.call(["aws"] + list(args), env=env)
    out = subprocess.run(["aws"] + list(args), capture_output=True, text=True, env=env)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "aws %s failed" % args[0])
    return out.stdout.strip()


def last_line(err):
    lines = [l for l in str(err).splitlines() if l.strip()]
    return lines[-1].strip() if lines else str(err)


def target_dir(target):
    return os.path.join(SOURCE, target)


def state_path(target):
    return os.path.join(target_dir(target), "aws.json")


def cache_path(target, env=None, logs=False):
    return os.path.join(target_dir(target), "session%s%s.json" % ("-" + env if env else "", "-logs" if logs else ""))


def raw_logs_dir(target, env=None):
    """Where the log tools keep what they download: outside git, like everything under source/."""
    return os.path.join(target_dir(target), "logs", env or MAP_DEFAULT_ENV)


def raw_logs_size(target, env=None):
    files = [os.path.join(b, n) for b, _, names in os.walk(raw_logs_dir(target, env)) for n in names]
    return len(files), sum(os.path.getsize(f) for f in files)


def remove_file(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def manifest_path(target, env=None):
    return os.path.join(target_dir(target), "map", "raw", env or MAP_DEFAULT_ENV, "manifest.json")


def load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def save_state(target, state):
    os.makedirs(target_dir(target), exist_ok=True)
    with open(state_path(target), "w") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def write_private(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def ensure_source():
    if os.path.lexists(SOURCE):
        return
    real = os.path.join(DATA_HOME, "source")
    os.makedirs(real, exist_ok=True)
    os.symlink(real, SOURCE)
    say("OK: source -> %s (per-target data lives outside the repo)" % real)


def remove_profile(name):
    try:
        with open(AWS_CONFIG) as f:
            text = f.read()
    except FileNotFoundError:
        return
    new = remove_profile_text(text, name)
    if new != text:
        with open(AWS_CONFIG, "w") as f:
            f.write(new)


def orphan_profiles(profiles, entries):
    """Our profiles (agentic-ops-*) that no saved entry names: left by an interrupted onboard."""
    used = {e.get(k) for e in entries for k in ("profile", "operator_profile", "admin_profile")}
    used |= {(e.get("logs") or {}).get("profile") for e in entries}
    return sorted(p for p in profiles if p.startswith("agentic-ops-") and p not in used)


def clean_orphans():
    """Offer to remove profiles an interrupted onboard left behind. Reads the config files,
    so it works before the AWS CLI is installed."""
    if not os.path.isdir(SOURCE):
        # Fresh clone or moved repo: the entries are not linked yet, so "unused" means nothing.
        return
    entries = [e for t in all_targets() for e in (load_json(state_path(t)) or {}).get("accounts", [])]
    orphans = orphan_profiles(profile_kinds(), entries)
    if not orphans:
        return
    say("Profiles from an unfinished onboard (no connection uses them):")
    for name in orphans:
        say("  " + name)
    if not confirm("Sign them out and remove them from %s?" % AWS_CONFIG):
        say("Kept.")
        return
    for name in orphans:
        if shutil.which("aws"):
            try:
                aws("logout", "--profile", name)
            except RuntimeError:
                pass  # not an aws login profile, or already signed out
        remove_profile(name)
    say("OK  removed %d profile%s" % (len(orphans), "" if len(orphans) == 1 else "s"))


def list_profiles():
    try:
        return [p for p in aws("configure", "list-profiles").splitlines() if p]
    except RuntimeError:
        return []


def identity(profile):
    return json.loads(aws("sts", "get-caller-identity", "--profile", profile, "--output", "json"))


def all_targets():
    if not os.path.isdir(SOURCE):
        return []
    return sorted(t for t in os.listdir(SOURCE) if os.path.isfile(state_path(t)))


def require_entry(target, env):
    entry = find_entry(load_json(state_path(target)) or {}, env)
    if not entry:
        die("%s is not connected: run make onboard %s" % (label(target, env), make_args(target, env)))
    return entry


# --- onboard steps -------------------------------------------------------------------

def check_platform():
    if sys.platform != "darwin":
        die("make onboard supports macOS only for now.")
    if sys.version_info < (3, 9):
        die("Python 3.9+ is needed (found %s)." % sys.version.split()[0])
    say("OK  macOS, Python %s" % sys.version.split()[0])


def brew_path():
    return shutil.which("brew") or next((p for p in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew")
                                         if os.path.exists(p)), None)


def supports_login():
    out = subprocess.run(["aws", "login", "help"], capture_output=True, text=True,
                         env=dict(os.environ, AWS_PAGER="", PAGER="cat", MANPAGER="cat"))
    return out.returncode == 0


def ensure_tools():
    brew = brew_path()
    if not brew:
        if not confirm("Homebrew is missing; it installs the AWS CLI. Install Homebrew now?"):
            die("stopped. Install Homebrew (https://brew.sh) and run make onboard again.")
        if subprocess.call(["/bin/bash", "-c", "$(%s)" % BREW_INSTALL]) != 0:
            die("Homebrew install failed; see the output above.")
        brew = brew_path() or die("Homebrew installed but not found; open a new terminal and rerun.")
    os.environ["PATH"] = os.path.dirname(brew) + os.pathsep + os.environ.get("PATH", "")
    say("OK  Homebrew %s" % brew)

    if not shutil.which("aws"):
        if not confirm("AWS CLI is missing. Install it with 'brew install awscli'?"):
            die("stopped, AWS CLI is needed.")
        if subprocess.call([brew, "install", "awscli"]) != 0:
            die("brew install awscli failed.")
    if not supports_login():
        from_brew = subprocess.call([brew, "list", "awscli"], stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL) == 0
        if not from_brew:
            die("this AWS CLI (%s, %s) has no 'aws login'. Upgrade it the way it was installed, "
                "or remove it and rerun." % (aws("--version"), shutil.which("aws")))
        if not confirm("AWS CLI is too old for 'aws login'. Upgrade with 'brew upgrade awscli'?"):
            die("stopped, 'aws login' is needed.")
        if subprocess.call([brew, "upgrade", "awscli"]) != 0 or not supports_login():
            die("upgrade did not bring 'aws login'.")
    say("OK  %s" % aws("--version").split()[0])


REFRESH = {"sso": ["sso", "login"], "aws login": ["login"]}


def probe_status(returncode, stdout, stderr):
    """Result of `aws sts get-caller-identity` -> (ok, short text for the menu)."""
    if returncode == 0:
        try:
            who = json.loads(stdout)
            return True, "%s  %s" % (who["Account"], who["Arn"].split(":", 5)[-1])
        except (ValueError, KeyError):
            return False, "unreadable answer"
    for needle, text in (("InvalidClientTokenId", "invalid keys"),
                         ("SignatureDoesNotMatch", "invalid keys"),
                         ("ExpiredToken", "signed out"), ("expired", "signed out"),
                         ("Token has expired", "signed out"), ("sso", "signed out"),
                         ("login", "signed out"),
                         ("Unable to locate credentials", "no credentials"),
                         ("MFA", "needs MFA")):
        if needle in stderr:
            return False, text
    return False, "error"


def probe(profile):
    """Harmless sign-in test: GetCallerIdentity needs no permission and reads nothing.
    No stdin, so a profile that would prompt (MFA, keychain) fails instead of waiting."""
    try:
        out = subprocess.run(["aws", "sts", "get-caller-identity", "--profile", profile, "--output", "json"],
                             capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=20,
                             # STS answers the same in any region; a profile without one still probes.
                             env=dict(os.environ, AWS_PAGER="",
                                      AWS_DEFAULT_REGION=os.environ.get("AWS_DEFAULT_REGION", "us-east-1")))
        return probe_status(out.returncode, out.stdout, out.stderr)
    except subprocess.TimeoutExpired:
        return False, "no answer"


def pick_profile(others, previous):
    """Existing profile chosen from a probed list; None = back. Returns (profile, identity)."""
    kinds = profile_kinds()
    say("\nChecking %d profiles (sts get-caller-identity, reads nothing)..." % len(others))
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        status = dict(zip(others, pool.map(probe, others)))
    width = max(len(p) for p in others)
    cursor = others.index(previous) if previous in others else 0
    while True:
        rows = ["%-*s  %-9s %s %s" % (width, p, kinds.get(p, ""),
                                      "\u2713" if status[p][0] else "\u2717", status[p][1]) for p in others]
        say()
        i = select("Profile:", rows, cursor, back=True)
        if i == BACK:
            return None, None
        cursor, profile = i, others[i]
        if status[profile][0]:
            return profile, identity(profile)
        refresh = REFRESH.get(kinds.get(profile))
        if refresh and confirm("%s is %s. Run 'aws %s --profile %s'?"
                               % (profile, status[profile][1], " ".join(refresh), profile)):
            aws(*refresh, "--profile", profile, capture=False)
            status[profile] = probe(profile)
            if status[profile][0]:
                return profile, identity(profile)
        say("%s cannot sign in (%s). Fix it outside (e.g. aws configure --profile %s) or pick another."
            % (profile, status[profile][1], profile))


def sign_in(target, env, previous):
    """Returns (operator_profile, created_by_us, account, region)."""
    ours = admin_profile_name(target, env)
    others = [p for p in list_profiles() if p != ours and not p.startswith("agentic-ops-")]
    last = (previous or {}).get("admin_profile") or (previous or {}).get("operator_profile")
    how = 1 if last in others else 0
    typed = dict(previous or {})  # a retry offers what was typed last
    while True:
        if others:
            say()
            how = select("How do you sign in to %s's AWS account?" % label(target, env),
                         ["New sign-in: enter account ID and region, approve in the browser",
                          "Existing AWS CLI profile on this Mac (%d found)" % len(others)], how)
        if how == 0:
            got = new_sign_in(ours, typed)
            if got:
                return got
            say("Try again (Ctrl-C to stop).")
            continue
        profile, who = pick_profile(others, last)
        if profile:
            region = ""
            try:
                region = aws("configure", "get", "region", "--profile", profile)
            except RuntimeError:
                pass
            region = region or ask("Home region", "us-east-1")
            say("OK  signed in as %s" % who["Arn"])
            return profile, False, who["Account"], region


def new_sign_in(ours, previous):
    """aws login into a fresh profile; records what was typed in previous for a retry.
    Returns (profile, True, account, region), or None after a
    failure, with the half-made profile removed so nothing is left behind."""
    account = ask_until("Account ID (12 digits)", (previous or {}).get("account", ""),
                        lambda v: None if valid_account(v) else "'%s' is not a 12-digit account ID" % v)
    region = ask("Home region", (previous or {}).get("region", "us-east-1"))
    previous.update(account=account, region=region)
    say("\nSign in to the console first if you are not already:")
    say("  https://%s.signin.aws.amazon.com/console" % account)
    say("A browser opens next; approve the CLI sign-in there.\n")
    aws("configure", "set", "region", region, "--profile", ours)
    problem = None
    if aws("login", "--profile", ours, capture=False) != 0:
        problem = "aws login failed"
    else:
        try:
            who = identity(ours)
            if who["Account"] != account:
                problem = ("the browser is signed in to account %s, not %s; sign out there "
                           "(or use a private window) and try again" % (who["Account"], account))
        except RuntimeError as e:
            problem = "signed in, but the CLI cannot use it: %s" % last_line(e)
    if problem:
        say("%s." % problem)
        try:
            aws("logout", "--profile", ours)
        except RuntimeError:
            pass
        remove_profile(ours)
        return None
    say("OK  signed in as %s" % who["Arn"])
    return ours, True, account, region


def ensure_role(operator, account, region):
    arn = "arn:aws:iam::%s:role/%s" % (account, ROLE)
    while True:
        try:
            aws("iam", "get-role", "--role-name", ROLE, "--profile", operator)
            say("OK  role %s exists" % ROLE)
            return arn
        except RuntimeError as e:
            missing = "NoSuchEntity" in str(e)
            if not missing and not denied(e):
                die("cannot look up the role: %s" % last_line(e))
        if missing:
            say("\nRole %s is not in account %s. It would be created from %s:" % (ROLE, account, TEMPLATE))
            say("  allows Describe/List/Get of infrastructure metadata, denies data reads;")
            say("  any principal in this account allowed sts:AssumeRole on it may take it; sessions up to 12h.")
            if confirm("Create it (CloudFormation stack %s in %s)?" % (STACK, region)):
                if aws("cloudformation", "deploy", "--stack-name", STACK, "--template-file", TEMPLATE,
                       "--capabilities", "CAPABILITY_NAMED_IAM", "--no-fail-on-empty-changeset",
                       "--profile", operator, "--region", region, capture=False) == 0:
                    continue
                say("Deploy failed (likely no IAM rights).")
        else:
            say("\nThis sign-in may not read IAM, so whether the role exists is unknown.")
        say("Ask the account's admin to run, then press Enter here:")
        say("  aws cloudformation deploy --stack-name %s --template-file iam/readonly-role.yaml \\" % STACK)
        say("      --capabilities CAPABILITY_NAMED_IAM --region %s" % region)
        if ask("Enter when done, 'q' to stop") == "q":
            die("stopped; rerun make onboard when the role exists.")
        if not missing:
            # Cannot see IAM: trust that the role is there; login proves it.
            return arn


def region_has_resources(operator, region):
    try:
        return int(aws("ec2", "describe-vpcs", "--filters", "Name=is-default,Values=false",
                       "--query", "length(Vpcs)", "--output", "text",
                       "--profile", operator, "--region", region)) > 0
    except (RuntimeError, ValueError):
        return False


def split_regions(text):
    return [r.strip() for r in text.split(",") if r.strip()]


def regions_problem(text, enabled):
    regions = split_regions(text)
    if not regions:
        return "give at least one region"
    unknown = [r for r in regions if r not in enabled]
    return "not enabled in this account: %s" % ", ".join(unknown) if unknown else None


def choose_regions(operator, home, previous, wanted=None):
    try:
        enabled = aws("ec2", "describe-regions", "--query", "Regions[].RegionName", "--output", "text",
                      "--profile", operator, "--region", home).split()
    except RuntimeError as e:
        say("Cannot list regions (%s); using %s." % (last_line(e), home))
        enabled = [home]
    say("\nLooking for non-default VPCs in %d regions..." % len(enabled))
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        found = [r for r, hit in zip(enabled, pool.map(lambda r: region_has_resources(operator, r), enabled))
                 if hit]
    proposed = split_regions(wanted or "") or (previous or {}).get("regions") or found or [home]
    regions = split_regions(ask_until("Regions to work in (comma-separated)", ",".join(proposed),
                                      lambda v: regions_problem(v, enabled)))
    say("OK  regions %s" % ", ".join(regions))
    return regions


def write_agent_profile(target, env, region, quiet=False, logs=False):
    name = logs_profile_name(target, env) if logs else profile_name(target, env)
    # The PATH entry (e.g. /opt/homebrew/bin/python3) survives a Python upgrade; sys.executable may not.
    python = shutil.which("python3") or sys.executable
    command = '"%s" "%s" creds --target %s%s%s' % (python, os.path.abspath(__file__), target,
                                                    " --env " + env if env else "", " --logs" if logs else "")
    remove_profile(name)  # nothing else may stay in it: no source_profile, no keys
    aws("configure", "set", "credential_process", command, "--profile", name)
    aws("configure", "set", "region", region, "--profile", name)
    if not quiet:
        say("OK  profile %s (credential_process only)" % name)


# --- commands ------------------------------------------------------------------------

def set_password(admin, user):
    """Temporary console password; passed through a 0600 file, never on a command line."""
    import tempfile
    exists = True
    try:
        aws("iam", "get-login-profile", "--user-name", user, "--profile", admin)
    except RuntimeError as e:
        if "NoSuchEntity" not in str(e):
            raise
        exists = False
    if exists and not confirm("%s already has a console password. Replace it with a new temporary one?" % user):
        return None
    pw = temp_password()
    fd, path = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump({"UserName": user, "Password": pw, "PasswordResetRequired": True}, f)
        aws("iam", "update-login-profile" if exists else "create-login-profile",
            "--cli-input-json", "file://" + path, "--profile", admin)
    finally:
        os.remove(path)
    return pw


def ensure_operator(admin, account, region, target, env):
    """Root cannot take roles: create a narrow IAM user and sign in as it.
    Returns its profile, or None when the operator declines."""
    name = operator_profile_name(target, env)
    say("\nYou are signed in as the root user. AWS never lets root take a role, so the agent's")
    state = stack_state(admin, OPERATOR_STACK, OPERATOR_TEMPLATE, region)
    if state == "same" and iam_exists(admin, "user", OPERATOR_USER):
        say("session needs another sign-in: the IAM user %s, already in this account." % OPERATOR_USER)
        return operator_sign_in(name, account, region, set_password(admin, OPERATOR_USER))
    verb = "updated" if state == "changed" else "created"
    say("session needs another sign-in. An IAM user %s would be %s from %s:"
        % (OPERATOR_USER, verb, os.path.relpath(OPERATOR_TEMPLATE, REPO)))
    say("  rights: sign in with aws login, take %s, and %s if you create it;" % (ROLE, LOGS_ROLE))
    say("  no access keys; console password you set.")
    if not confirm("%s it (CloudFormation stack %s in %s)?"
                   % ("Update" if state == "changed" else "Create", OPERATOR_STACK, region)):
        return None
    if aws("cloudformation", "deploy", "--stack-name", OPERATOR_STACK, "--template-file", OPERATOR_TEMPLATE,
           "--capabilities", "CAPABILITY_NAMED_IAM", "--no-fail-on-empty-changeset",
           "--profile", admin, "--region", region, capture=False) != 0:
        die("deploy failed; see the stack events in the CloudFormation console.")
    return operator_sign_in(name, account, region, set_password(admin, OPERATOR_USER))


def operator_sign_in(name, account, region, pw=None):
    """Bind the operator profile to the operator user through aws login. Returns the profile."""
    say("\nSign in to the console as %s:" % OPERATOR_USER)
    say("  URL:       https://%s.signin.aws.amazon.com/console" % account)
    say("  User:      %s" % OPERATOR_USER)
    if pw:
        say("  Password:  %s   (temporary, shown once; you choose your own at first sign-in)" % pw)
    say("Sign out of the root session in the browser first, otherwise aws login picks root again.")
    aws("configure", "set", "region", region, "--profile", name)
    while True:
        ask("Enter when signed in to the console as %s" % OPERATOR_USER)
        if aws("login", "--profile", name, capture=False) == 0:
            try:
                arn = identity(name)["Arn"]
            except RuntimeError as e:
                arn = last_line(e)
            if arn.endswith(":user/" + OPERATOR_USER):
                say("OK  signed in as %s" % arn)
                return name
            say("Signed in as %s, not %s. Sign out in the browser and try again." % (arn, OPERATOR_USER))
            aws("logout", "--profile", name, capture=False)
        if ask("Try again? (Enter = yes, q = stop)") == "q":
            die("stopped; rerun make onboard to continue.")


def stack_regions(entry):
    """Where the stacks may be, most likely first: entries made before stack_region was saved
    only know their working regions."""
    seen = []
    for r in [entry.get("stack_region"), entry.get("region")] + (entry.get("regions") or []) + ["us-east-1"]:
        if r and r not in seen:
            seen.append(r)
    return seen


def find_stack(admin, stack, regions):
    """Region holding a live stack, or None when none of them does."""
    for region in regions:
        try:
            status = aws("cloudformation", "describe-stacks", "--stack-name", stack, "--query",
                         "Stacks[0].StackStatus", "--output", "text", "--profile", admin, "--region", region)
        except RuntimeError as e:
            if "does not exist" in str(e):
                continue
            raise
        if status != "DELETE_COMPLETE":
            return region
    return None


def iam_exists(admin, kind, name):
    """True / False for an IAM role or user; IAM is global, so this is the real answer."""
    try:
        aws("iam", "get-" + kind, "--%s-name" % kind, name, "--profile", admin)
        return True
    except RuntimeError as e:
        if "NoSuchEntity" in str(e):
            return False
        raise


def stack_state(admin, stack, template, region):
    """'same' / 'changed' / 'absent' / 'unknown' for a stack against its local template."""
    try:
        body = json.loads(aws("cloudformation", "get-template", "--stack-name", stack, "--output", "json",
                              "--profile", admin, "--region", region))["TemplateBody"]
    except RuntimeError as e:
        return "absent" if "does not exist" in str(e) else "unknown"
    with open(template) as f:
        return "same" if same_template(body, f.read()) else "changed"


def update_stack(admin, stack, template, region, what):
    """Show the change and redeploy on 'yes'. Returns the mark for the line."""
    say("  %s: the deployed template differs from %s." % (what, os.path.relpath(template, REPO)))
    if not confirm("  Update it (CloudFormation stack %s in %s)?" % (stack, region)):
        return "\u2717", "outdated, kept"
    if aws("cloudformation", "deploy", "--stack-name", stack, "--template-file", template,
           "--capabilities", "CAPABILITY_NAMED_IAM", "--no-fail-on-empty-changeset",
           "--profile", admin, "--region", region, capture=False) != 0:
        die("update failed; see the stack events in the CloudFormation console.")
    return "\u21bb", "updated"


def mark(ok, what, detail=""):
    say("  %s %-34s %s" % (ok, what, detail))


def reconnect(a, entry):
    """Check each piece of an existing connection; ask only where one is broken.
    Always returns True; a lost admin sign-in is replaced by another existing profile."""
    account = entry["account"]
    # Stacks live in the home region; entries from before stack_region was saved used regions[0].
    guess = stack_regions(entry)
    home = guess[0]
    admin = entry.get("admin_profile") or entry["operator_profile"]
    say("\nReconnect %s (account %s):" % (label(a.target, a.env), account))

    ok, text = probe(admin)
    if not ok:
        refresh = REFRESH.get(profile_kinds().get(admin))
        if refresh and entry.get("operator_user"):
            say("In the browser, be signed in as the admin, not as %s: aws login binds the profile\n"
                "to whoever the browser is signed in as (if it asks to overwrite, answer n)." % OPERATOR_USER)
        if refresh and confirm("Admin profile %s is %s. Run 'aws %s --profile %s'?"
                               % (admin, text, " ".join(refresh), admin)):
            rc = aws(*refresh, "--profile", admin, capture=False)
            ok, text = probe(admin)
            if not ok:
                text += " after 'aws %s' (exit %d)" % (" ".join(refresh), rc)
    if ok and text.endswith("user/" + OPERATOR_USER):
        ok, text = False, ("now signed in as the operator user, which cannot manage the stacks; "
                           "sign out in the browser, sign in as the admin, run 'aws login --profile %s' "
                           "and answer y to overwrite" % admin)
    if not ok or not text.startswith(account):
        # Keep the connection; only the admin sign-in changes, to an existing profile
        # (a new one would need the whole sign-in flow; rerun after 'aws login' instead).
        mark("\u2717", "admin profile " + admin, text)
        others = [p for p in list_profiles() if not p.startswith("agentic-ops-")]
        admin, who = pick_profile(others, admin) if others else (None, None)
        if not admin:
            die("no admin sign-in to %s; sign in outside (aws login --profile <name>) and rerun." % account)
        if who["Account"] != account:
            die("%s is account %s, not %s." % (admin, who["Account"], account))
        if who["Arn"].endswith(":user/" + OPERATOR_USER):
            die("%s is the operator user, which cannot manage the stacks; pick an admin sign-in." % admin)
        # Someone else's profile now: disconnect must never sign it out or remove it.
        entry = dict(entry, admin_profile=admin, admin_profile_created=False)
    mark("\u2713", "admin profile " + admin, "signed in")
    try:
        home = find_stack(admin, STACK, guess) or home
    except RuntimeError:
        pass  # cannot read CloudFormation: keep the saved region

    try:
        aws("iam", "get-role", "--role-name", ROLE, "--profile", admin)
        state = stack_state(admin, STACK, TEMPLATE, home)
        if state == "changed":
            m, d = update_stack(admin, STACK, TEMPLATE, home, "role")
            mark(m, "role " + ROLE, d)
        elif state == "same":
            mark("\u2713", "role " + ROLE, "exists, template current")
        else:
            mark("?", "role " + ROLE, "exists; stack %s not readable, template not compared" % STACK)
    except RuntimeError as e:
        if "NoSuchEntity" in str(e):
            mark("\u2717", "role " + ROLE, "missing")
            ensure_role(admin, account, home)
            mark("\u21bb", "role " + ROLE, "created")
        else:
            mark("?", "role " + ROLE, "cannot read IAM; make login will tell")

    operator = entry["operator_profile"]
    if entry.get("operator_user"):
        if stack_state(admin, OPERATOR_STACK, OPERATOR_TEMPLATE, home) == "changed":
            m, d = update_stack(admin, OPERATOR_STACK, OPERATOR_TEMPLATE, home, "operator user")
            mark(m, "operator user rights", d)
        ok, text = probe(operator)
        if ok and text.endswith("user/" + OPERATOR_USER):
            mark("\u2713", "operator " + OPERATOR_USER, "signed in")
        else:
            try:
                aws("iam", "get-user", "--user-name", OPERATOR_USER, "--profile", admin)
                exists = True
            except RuntimeError as e:
                # Cannot read IAM: assume the user is there; signing in proves it.
                exists = "NoSuchEntity" not in str(e)
            if not exists:
                mark("\u2717", "operator " + OPERATOR_USER, "missing")
                operator = ensure_operator(admin, account, home, a.target, a.env)
            else:
                mark("\u2717", "operator " + OPERATOR_USER, text)
                forgot = select("Sign the operator in again:", [
                    "With my password (browser)",
                    "I forgot the password: set a new temporary one"]) == 1
                pw = set_password(admin, OPERATOR_USER) if forgot else None
                operator = operator_sign_in(operator, account, home, pw)
            mark("\u21bb", "operator " + OPERATOR_USER, "signed in")
    elif operator != admin:
        ok, text = probe(operator)
        if not ok:
            mark("\u2717", "operator profile " + operator, text)
            refresh = REFRESH.get(profile_kinds().get(operator))
            if not refresh:
                die("fix %s outside (e.g. aws configure --profile %s) and rerun." % (operator, operator))
            aws(*refresh, "--profile", operator, capture=False)
        mark("\u2713", "operator profile " + operator, "signed in")

    saved = entry.get("regions") or [home]
    try:
        enabled = aws("ec2", "describe-regions", "--query", "Regions[].RegionName", "--output", "text",
                      "--profile", admin, "--region", home).split()
    except RuntimeError:
        enabled = None  # cannot list: accept what is given
    problem = (lambda v: regions_problem(v, enabled)) if enabled else \
        (lambda v: None if split_regions(v) else "give at least one region")
    wanted = getattr(a, "regions", None)
    if wanted and not problem(wanted):
        regions = split_regions(wanted)
        mark("\u21bb" if regions != saved else "\u2713", "regions", ",".join(regions))
    elif wanted or problem(",".join(saved)):
        # REGIONS= has a typo, or a saved region is no longer enabled: only then ask.
        mark("\u2717", "regions", problem(wanted or ",".join(saved)))
        regions = split_regions(ask_until("  Regions (comma-separated)", ",".join(saved), problem))
        mark("\u21bb", "regions", ",".join(regions))
    else:
        regions = saved
        mark("\u2713", "regions", "%s  (to change: make onboard %s REGIONS=a,b)"
             % (",".join(regions), make_args(a.target, a.env)))

    try:
        with open(AWS_CONFIG) as f:
            before = f.read()
    except FileNotFoundError:
        before = ""
    write_agent_profile(a.target, a.env, regions[0], quiet=True)
    with open(AWS_CONFIG) as f:
        name = profile_name(a.target, a.env)
        changed = profile_section(f.read(), name) != profile_section(before, name)
    mark("\u21bb" if changed else "\u2713", "agent profile " + profile_name(a.target, a.env),
         "updated" if changed else "unchanged")

    entry = dict(entry, operator_profile=operator, regions=regions, region=regions[0], stack_region=home)
    save_state(a.target, merge_entry(load_json(state_path(a.target)) or {}, entry))
    return True


def ask_new_name(taken=()):
    def problem(v):
        if v in taken:
            return "%s exists; to extend it pick 'Add an environment to %s'" % (v, v)
        return name_problem(v)
    return ask_until("Short name for your project, lowercase (e.g. northwind)", "", problem)


def ask_env(target, taken, required=False):
    hint = "e.g. sandbox, stage, prod" + ("" if required else "; Enter to skip")
    def problem(v):
        if v and v in taken:
            return "%s is already connected; reconnect it from the list" % label(target, v)
        return name_problem(v, required)
    return ask_until("Environment of %s, if it has several AWS accounts (%s)" % (target, hint),
                     "", problem) or None


def ask_names(a):
    """TARGET and ENV from the operator when not given on the command line."""
    if a.target:
        return
    connected = [(t, e.get("env"), e.get("account", "")) for t in all_targets()
                 for e in (load_json(state_path(t)) or {}).get("accounts", [])]
    if not connected:
        a.target = ask_new_name()
        a.env = ask_env(a.target, [])
        return
    targets = sorted({t for t, _, _ in connected})
    options = (["Reconnect %-16s check and repair (account %s)" % (label(t, e), acc)
                for t, e, acc in connected]
               + ["Add an environment to %s" % t for t in targets]
               + ["New project"])
    i = select("What to connect?", options, len(options) - 1)
    if i < len(connected):
        a.target, a.env = connected[i][0], connected[i][1]
    elif i < len(connected) + len(targets):
        a.target = targets[i - len(connected)]
        a.env = ask_env(a.target, [e for t, e, _ in connected if t == a.target], required=True)
    else:
        a.target = ask_new_name(targets)
        a.env = ask_env(a.target, [])


def cmd_onboard(a):
    need_tty("onboard")
    clean_orphans()
    ask_names(a)
    check_platform()
    ensure_tools()
    ensure_source()
    previous = find_entry(load_json(state_path(a.target)) or {}, a.env)
    if previous and reconnect(a, previous):
        return finish_onboard(a)
    while True:
        admin, admin_created, account, home = sign_in(a.target, a.env, previous)
        role_arn = ensure_role(admin, account, home)
        regions = choose_regions(admin, home, previous, a.regions)
        if not is_root(identity(admin)["Arn"]):
            operator, created, operator_user = admin, admin_created, False
            break
        operator = ensure_operator(admin, account, home, a.target, a.env)
        if operator:
            created, operator_user = True, True
            break
        say("\nThe agent cannot work through root. Pick a non-root sign-in (the role stays).")
    write_agent_profile(a.target, a.env, regions[0])
    entry = {"env": a.env, "account": account, "region": regions[0], "regions": regions, "stack_region": home,
             "role_arn": role_arn, "profile": profile_name(a.target, a.env),
             "operator_profile": operator, "operator_profile_created": created,
             "operator_user": operator_user, "admin_profile": admin,
             "admin_profile_created": admin_created and admin != operator}
    save_state(a.target, merge_entry(load_json(state_path(a.target)) or {}, entry))
    say("OK  saved %s" % state_path(a.target))
    return finish_onboard(a)


def finish_onboard(a):
    a.duration = a.duration or DEFAULT_DURATION
    a.exact = True  # check only what was just connected
    cmd_login(a)
    rc = cmd_check(a)
    args = make_args(a.target, a.env)
    say("\nNext:")
    say("  make login %s DURATION=8h   daily; the agent works until the deadline (15m..12h)" % args)
    say("  make check                    the agent may run it")
    say("  make disconnect %s        remove this connection" % args)
    return rc


def cmd_login(a):
    need_tty("login")
    try:
        seconds = parse_duration(a.duration or DEFAULT_DURATION)
    except ValueError as e:
        die(str(e))
    entry = require_entry(a.target, a.env)
    operator = entry["operator_profile"]
    try:
        who = identity(operator)
    except RuntimeError:
        if not entry.get("operator_profile_created"):
            die("profile %s is signed out; refresh it the way you usually do and rerun." % operator)
        say("Sign-in expired; a browser opens for aws login.")
        if aws("login", "--profile", operator, capture=False) != 0:
            die("aws login failed.")
        who = identity(operator)
    if is_root(who["Arn"]):
        die("%s is the root user, which AWS never lets take a role. Run make onboard again: "
            "it offers to create an operator user." % operator)
    if who["Account"] != entry["account"]:
        die("%s is signed in to account %s, expected %s." % (operator, who["Account"], entry["account"]))
    deadline = now() + datetime.timedelta(seconds=seconds)
    try:
        creds = assume(operator, entry["role_arn"], min(MAX_ASSUME, max(MIN_ASSUME, seconds)))
    except RuntimeError as e:
        die("cannot take the role %s: %s" % (entry["role_arn"], last_line(e)))
    write_private(cache_path(a.target, a.env), {
        "deadline": deadline.replace(microsecond=0).isoformat(), "operator_profile": operator,
        "role_arn": entry["role_arn"], "credentials": creds})
    say(session_opened_message(a.target, a.env, deadline.replace(microsecond=0), seconds))
    logs_ok = open_logs(a, entry, deadline, seconds)
    if not getattr(a, "no_scan", False):
        scan_after_login(a.target, a.env)
    return 0 if logs_ok else 1


def open_logs(a, entry, deadline, seconds):
    """With LOGS=1 take the logs role until the same deadline; without it close an open log session."""
    path = cache_path(a.target, a.env, logs=True)
    if not getattr(a, "logs", False):
        if os.path.exists(path):
            remove_file(path)
            say("OK  log session closed (LOGS=1 opens it)")
        return True
    logs = entry.get("logs")
    if not logs:
        say("FAIL  logs stay closed: none chosen yet, run make logs %s" % make_args(a.target, a.env))
        return False
    try:
        creds = assume(entry["operator_profile"], logs["role_arn"], min(MAX_ASSUME, max(MIN_ASSUME, seconds)))
    except RuntimeError as e:
        remove_file(path)
        say("FAIL  logs stay closed, cannot take the role %s: %s" % (LOGS_ROLE, last_line(e)))
        return False
    write_private(path, {"deadline": deadline.replace(microsecond=0).isoformat(),
                         "operator_profile": entry["operator_profile"], "role_arn": logs["role_arn"],
                         "credentials": creds})
    say("OK  logs open until the same time: %d source%s, profile %s"
        % (len(logs["sources"]), "" if len(logs["sources"]) == 1 else "s", logs["profile"]))
    return True


def find_log_sources(entry):
    """What could be read, through the read-only role: (sources, remarks)."""
    profile, sources, remarks = entry["profile"], [], []
    for region in entry.get("regions") or [entry["region"]]:
        tail = ("--profile", profile, "--region", region, "--output", "json")
        try:
            for lb in json.loads(aws("elbv2", "describe-load-balancers", *tail) or "{}").get("LoadBalancers", []):
                if lb.get("Type") != "application":
                    continue  # the other kinds write another format
                found = json.loads(aws("elbv2", "describe-load-balancer-attributes", "--load-balancer-arn",
                                       lb["LoadBalancerArn"], *tail))["Attributes"]
                source = alb_source(region, lb["LoadBalancerName"], entry["account"],
                                    {x["Key"]: x.get("Value") for x in found})
                if isinstance(source, dict):
                    sources.append(source)
                else:
                    remarks.append(source or "load balancer %s (%s) writes no access log"
                                   % (lb["LoadBalancerName"], region))
        except RuntimeError as e:
            remarks.append("load balancers in %s not listed: %s" % (region, last_line(e)))
        try:
            for g in json.loads(aws("logs", "describe-log-groups", *tail) or "{}").get("logGroups", []):
                sources.append({"kind": "group", "region": region, "name": g["logGroupName"], "arn": g["arn"],
                                "kms": bool(g.get("kmsKeyId"))})
        except RuntimeError as e:
            remarks.append("log groups in %s not listed: %s" % (region, last_line(e)))
    return sorted(sources, key=log_key), remarks


def other_log_sources(entry, target, env):
    """Sources chosen for other connections to the same account: they share its one logs role."""
    return [s for t in all_targets() for e in (load_json(state_path(t)) or {}).get("accounts", [])
            if e.get("account") == entry["account"] and (t, e.get("env")) != (target, env)
            for s in (e.get("logs") or {}).get("sources", [])]


def account_connections(entry):
    """Every connection to the same AWS account, this one included."""
    return [e for t in all_targets() for e in (load_json(state_path(t)) or {}).get("accounts", [])
            if e.get("account") == entry["account"]] or [entry]


def account_regions(entry):
    """The home regions of every connection to this account, this connection's first."""
    regions = list(stack_regions(entry))
    for e in account_connections(entry):
        regions += [r for r in stack_regions(e) if r not in regions]
    return regions


def logs_home(entry, target=None, env=None, admin=None):
    """The region of the account's one logs stack: where it was first created. Kept in the state
    of every connection that uses it. Log access chosen before that was kept has no record of
    it: then, given an admin profile, look for the stack in every connection's home region."""
    mine = (entry.get("logs") or {}).get("stack_region")
    if mine:
        return mine
    for t in all_targets():
        for e in (load_json(state_path(t)) or {}).get("accounts", []):
            if e.get("account") == entry["account"] and (t, e.get("env")) != (target, env) \
                    and (e.get("logs") or {}).get("stack_region"):
                return e["logs"]["stack_region"]
    if admin:
        found = find_stack(admin, LOGS_STACK, account_regions(entry))
        if found:
            return found
    return stack_regions(entry)[0]


def logs_regions(entry):
    """Where to look for the logs stack when deleting it: its own region first, then every
    region a connection to this account calls home."""
    home = logs_home(entry)
    return [home] + [r for r in account_regions(entry) if r != home]


def choose_log_sources(sources, current):
    """The operator's pick; Enter keeps the current one."""
    chosen = [i for i, s in enumerate(sources) if log_key(s) in current]
    for i, source in enumerate(sources):
        say("  %s %3d  %s" % ("*" if i in chosen else " ", i + 1, source_line(source)))
    default = ",".join(str(i + 1) for i in chosen) or "none"

    def problem(text):
        try:
            parse_picks(text, len(sources))
        except ValueError as e:
            return str(e)
    return [sources[i] for i in parse_picks(
        ask_until("Which may the agent read? Numbers, e.g. 1,3-5, or none", default, problem), len(sources))]


def deploy_logs_role(admin, home, params):
    return aws("cloudformation", "deploy", "--stack-name", LOGS_STACK, "--template-file", LOGS_TEMPLATE,
               "--capabilities", "CAPABILITY_NAMED_IAM", "--no-fail-on-empty-changeset",
               "--profile", admin, "--region", home,
               "--parameter-overrides", *["%s=%s" % (k, ",".join(v)) for k, v in sorted(params.items())],
               capture=False) == 0


def cmd_logs(a):
    """Choose what the agent may read; create, change or delete the logs role to match."""
    need_tty("logs")
    entry = require_entry(a.target, a.env)
    if session_left(a.target, entry) <= 0:
        die("the list is read through the agent's role, and its session has ended. Run make login %s,"
            " then make logs %s again, then make login %s to open the new choice."
            % (make_args(a.target, a.env), make_args(a.target, a.env), make_args(a.target, a.env, logs=True)))
    admin = entry.get("admin_profile") or entry["operator_profile"]
    ok, text = probe(admin)
    if not ok or not text.startswith(entry["account"]):
        die("admin profile %s: %s. Repair it with make onboard %s, then rerun."
            % (admin, text, make_args(a.target, a.env)))
    home, old = logs_home(entry, a.target, a.env, admin), entry.get("logs") or {}
    say("Looking for logs in %s..." % ", ".join(entry.get("regions") or [entry["region"]]))
    sources, remarks = find_log_sources(entry)
    for remark in remarks:
        say("  -      " + remark)
    current = {log_key(s) for s in old.get("sources", [])}
    for gone in (s for s in old.get("sources", []) if log_key(s) not in {log_key(x) for x in sources}):
        say("  NOTE   chosen before, not found now: %s" % source_line(gone))
    if not sources and not old:
        say("Nothing to read: no load balancer writes an access log and there are no log groups.")
        return 0
    picked = choose_log_sources(sources, current) if sources else []
    others = other_log_sources(entry, a.target, a.env)
    if not picked:
        return turn_logs_off(a, entry, admin, home, others)
    params = log_params(picked + others, entry["role_arn"].split(":")[1])
    problem = log_params_problem(params)
    if problem:
        die(problem)
    say("\nRole %s in account %s would read exactly this, and be denied everything else:"
        % (LOGS_ROLE, entry["account"]))
    for arn in params["LogGroupArns"] + params["ObjectArns"]:
        say("  " + arn)
    if others:
        say("  (including what other connections to this account chose: they share the role)")
    say("Logs can hold personal data and secrets an application printed. What the agent reads")
    say("is sent to the model provider. Anyone in this account allowed sts:AssumeRole on the role")
    say("may take it. The agent gets it after make login LOGS=1; the end of that session is kept")
    say("on this machine, and keys already issued stay valid up to an hour after it.")
    if not confirm("Create or update it (CloudFormation stack %s in %s)?" % (LOGS_STACK, home)):
        say("Nothing changed.")
        return 1
    if entry.get("operator_user") and stack_state(admin, OPERATOR_STACK, OPERATOR_TEMPLATE, home) == "changed":
        say("The operator user %s needs the right to take this role." % OPERATOR_USER)
        if update_stack(admin, OPERATOR_STACK, OPERATOR_TEMPLATE, home, "operator user")[1] != "updated":
            die("without it make login LOGS=1 cannot take the role. Nothing else changed.")
    if not deploy_logs_role(admin, home, params):
        die("deploy failed; see the stack events in the CloudFormation console.")
    logs = {"role_arn": entry["role_arn"].rsplit("/", 1)[0] + "/" + LOGS_ROLE,
            "profile": logs_profile_name(a.target, a.env), "sources": picked, "stack_region": home}
    write_agent_profile(a.target, a.env, entry["region"], logs=True)
    save_state(a.target, merge_entry(load_json(state_path(a.target)) or {}, dict(entry, logs=logs)))
    say("OK  %d source%s. To open them: make login %s"
        % (len(picked), "" if len(picked) == 1 else "s", make_args(a.target, a.env, logs=True)))
    return 0


def turn_logs_off(a, entry, admin, home, others):
    if not entry.get("logs"):
        say("None chosen; log access stays off.")
        return 0
    if others:
        what = "Remove this connection's sources from role %s (other connections keep theirs)?" % LOGS_ROLE
    else:
        what = "Turn log access off and delete role %s (stack %s)?" % (LOGS_ROLE, LOGS_STACK)
    if not confirm(what):
        say("Nothing changed.")
        return 1
    if others:
        if not deploy_logs_role(admin, home, log_params(others, entry["role_arn"].split(":")[1])):
            die("update failed; see the stack events in the CloudFormation console.")
    else:
        left = delete_stacks([(LOGS_STACK, "role", LOGS_ROLE)], admin, logs_regions(entry))
        if left:
            die("still in account %s: %s. Nothing local was removed; fix it and rerun."
                % (entry["account"], "; ".join(left)))
    forget_logs(a.target, a.env, entry)
    save_state(a.target, merge_entry(load_json(state_path(a.target)) or {},
                                     {k: v for k, v in entry.items() if k != "logs"}))
    say("OK  log access is off")
    offer_raw_logs_removal(a.target, a.env)
    return 0


def forget_logs(target, env, entry):
    if entry.get("logs"):
        remove_profile(entry["logs"]["profile"])
    for path in (cache_path(target, env, logs=True), cache_path(target, env, logs=True) + ".lock"):
        remove_file(path)


def offer_raw_logs_removal(target, env):
    files, size = raw_logs_size(target, env)
    if files and confirm("Delete the %d downloaded log files (%.1f MB) in %s?"
                         % (files, size / 1e6, raw_logs_dir(target, env))):
        shutil.rmtree(raw_logs_dir(target, env))
        say("OK  downloaded logs deleted")
    elif files:
        say("Kept: %s" % raw_logs_dir(target, env))


def scan_after_login(target, env):
    """Refresh the map now that the session is open. Its outcome never changes login's."""
    args = ["--target", target] + (["--env", env] if env else [])
    try:
        code = subprocess.call([sys.executable, SCAN_TOOL] + args)
    except OSError as e:
        code = "could not start: %s" % e
    if code != 0:
        say("NOTE  the scan did not finish cleanly; the session is open. Again: make scan %s"
            % make_args(target, env))


def assume(operator, role_arn, seconds):
    """Role credentials via the operator's sign-in. No stdin: an expired sign-in fails, never prompts."""
    out = subprocess.run(["aws", "sts", "assume-role", "--role-arn", role_arn, "--role-session-name",
                          ROLE_SESSION, "--duration-seconds", str(seconds), "--profile", operator,
                          "--output", "json"], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                         timeout=60, env=dict(os.environ, AWS_PAGER=""))
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "assume-role failed")
    return json.loads(out.stdout)["Credentials"]


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def cmd_creds(a):
    """credential_process: serve, or renew inside the window, or refuse. Never signs in."""
    import fcntl
    logs = getattr(a, "logs", False)
    path = cache_path(a.target, a.env, logs)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)  # parallel CLI calls renew once
            cache = load_json(path)
            plan = session_plan(cache, now())
            if isinstance(plan, tuple):
                try:
                    cache["credentials"] = assume(cache["operator_profile"], cache["role_arn"], plan[1])
                except (RuntimeError, subprocess.TimeoutExpired) as e:
                    raise ValueError(renew_failed_message(a.target, a.env, last_line(e), logs))
                write_private(path, cache)
            print(credential_output(cache, now(), a.target, a.env, logs))
        return 0
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1


def session_left(target, entry, logs=False):
    cache = load_json(cache_path(target, entry.get("env"), logs))
    return seconds_left(cache, now()) if cache and "deadline" in cache else 0


def check_entry(target, entry, closed_ok=False):
    """Returns 1 when a check failed. closed_ok: no live session is reported, not failed."""
    env, profile = entry.get("env"), entry["profile"]
    left = session_left(target, entry)
    say("%s (%s), session %s, regions %s:" % (label(target, env), profile,
                                              human(left) + (" left" if left > 0 else ""),
                                              ",".join(entry.get("regions", []))))
    if left <= 0:
        say("    %s  no live session: run make login %s" % ("SKIP" if closed_ok else "FAIL",
                                                           make_args(target, env)))
        say(map_line(load_json(manifest_path(target, env)), target, env, now()))
        return 0 if closed_ok else 1
    failed = 0

    def report(ok, what, detail=""):
        nonlocal failed
        failed += not ok
        say("    %s  %s%s" % ("OK  " if ok else "FAIL", what, ("  " + detail) if detail else ""))

    try:
        arn = aws("sts", "get-caller-identity", "--profile", profile, "--query", "Arn", "--output", "text")
        report(":assumed-role/%s/" % ROLE in arn, "assumes the role", arn)
    except RuntimeError as e:
        report(False, "assumes the role", last_line(e))
        return 1
    region = entry.get("region") or "us-east-1"
    try:
        aws("ec2", "describe-vpcs", "--max-items", "1", "--profile", profile, "--region", region)
        report(True, "can describe infrastructure")
    except RuntimeError as e:
        report(False, "can describe infrastructure", last_line(e))
    # The explicit Deny is evaluated before the resource is looked up, so a name that does
    # not exist still answers AccessDenied. Anything else means the guard is missing.
    for what, call in (("cannot read secrets", ("secretsmanager", "get-secret-value", "--secret-id", PROBE)),
                       ("cannot read task definitions",
                        ("ecs", "describe-task-definition", "--task-definition", PROBE))):
        try:
            aws(*call, "--profile", profile, "--region", region)
            report(False, what, "the call succeeded")
        except RuntimeError as e:
            report(denied(e), what, "" if denied(e) else last_line(e))
    check_logs(target, entry, report)  # counts its failures through report()
    say(map_line(load_json(manifest_path(target, env)), target, env, now()))
    return 1 if failed else 0


def check_logs(target, entry, report):
    """The log session: chosen sources answer, anything else is refused. Failures are counted
    by report(). No log session is not a failure."""
    env, logs = entry.get("env"), entry.get("logs")
    files, size = raw_logs_size(target, env)
    if files:
        say("    NOTE  downloaded logs kept: %d files, %.1f MB in %s" % (files, size / 1e6, raw_logs_dir(target, env)))
    if not logs:
        say("    NOTE  logs: off (the operator turns them on with make logs %s)" % make_args(target, env))
        return
    if session_left(target, entry, logs=True) <= 0:
        say("    SKIP  logs: closed (make login %s opens them)" % make_args(target, env, logs=True))
        return
    tail, region = ("--profile", logs["profile"], "--output", "json"), entry.get("region") or "us-east-1"
    try:
        arn = aws("sts", "get-caller-identity", "--profile", logs["profile"], "--query", "Arn", "--output", "text")
        report(":assumed-role/%s/" % LOGS_ROLE in arn, "assumes the logs role", arn)
    except RuntimeError as e:
        report(False, "assumes the logs role", last_line(e))
        return
    minute_ago = str(int((now().timestamp() - 60) * 1000))
    for source in logs["sources"]:
        call = (("s3api", "list-objects-v2", "--bucket", source["bucket"], "--prefix", source["path"],
                 "--max-items", "1") if source["kind"] == "alb" else
                ("logs", "filter-log-events", "--log-group-name", source["name"], "--start-time", minute_ago,
                 "--max-items", "1"))
        try:
            aws(*call, *tail, "--region", source["region"])
            report(True, "can read " + source_line(source))
        except RuntimeError as e:
            report(False, "can read " + source_line(source), last_line(e))
    refused = [("another log group", ("logs", "filter-log-events", "--log-group-name", PROBE, "--start-time",
                                      minute_ago, "--max-items", "1"), region),
               ("secrets", ("secretsmanager", "get-secret-value", "--secret-id", PROBE), region)]
    buckets = {s["bucket"]: s["region"] for s in logs["sources"] if s["kind"] == "alb"}
    for bucket, where in sorted(buckets.items()):
        refused.append(("the rest of its bucket", ("s3api", "list-objects-v2", "--bucket", bucket, "--max-items", "1"),
                        where))
    other, why = other_bucket(entry, buckets)
    if other:
        refused.append(("another bucket", ("s3api", "list-objects-v2", "--bucket", other, "--max-items", "1"), region))
    else:
        say("    NOTE  logs role and another bucket: not tried, %s" % why)
    for what, call, where in refused:
        try:
            aws(*call, *tail, "--region", where)
            report(False, "logs role cannot read " + what, "the call succeeded")
        except RuntimeError as e:
            report(denied(e), "logs role cannot read " + what, "" if denied(e) else last_line(e))


def other_bucket(entry, chosen):
    """(a bucket of the account that was not chosen, None) or (None, why there is none to try).
    A made-up name would not do: S3 answers that it does not exist before it looks at the policy."""
    try:
        names = json.loads(aws("s3api", "list-buckets", "--query", "Buckets[].Name", "--output", "json",
                               "--profile", entry["profile"]) or "[]") or []
    except (RuntimeError, ValueError) as e:
        return None, "the buckets could not be listed: %s" % last_line(e)
    other = next((n for n in names if n not in chosen), None)
    return (other, None) if other else (None, "the account has no bucket besides the chosen ones")


def hook_active():
    """Whether git runs hooks/pre-commit here: core.hooksPath is local, a clone does not carry it."""
    try:
        out = subprocess.run(["git", "-C", REPO, "config", "core.hooksPath"], capture_output=True, text=True)
    except OSError:
        return False
    # The setting alone is not the hook: on a branch without hooks/, or with the file not
    # executable, git commits without running anything.
    return out.stdout.strip().rstrip("/") == "hooks" and os.access(os.path.join(REPO, "hooks", "pre-commit"), os.X_OK)


def cmd_check(a):
    if not shutil.which("aws"):
        die("AWS CLI not found: run make onboard.")
    targets = [a.target] if a.target else all_targets()
    if not targets:
        die("no target connected yet: run make onboard TARGET=<name>.")
    failed = 0
    for t in targets:
        entries = (load_json(state_path(t)) or {}).get("accounts", [])
        if a.target and (a.env is not None or getattr(a, "exact", False)):
            entries = [e for e in entries if e.get("env") == a.env]
        if not entries:
            say("%s: not connected (run make onboard %s)" % (t, make_args(t, a.env)))
            failed += 1
        # TARGET without ENV names several environments; the operator opens the ones needed,
        # so a closed one fails the check only when none of them is open.
        closed_ok = bool(a.target) and any(session_left(t, e) > 0 for e in entries)
        for e in entries:
            failed += check_entry(t, e, closed_ok)
    if not hook_active():
        say("NOTE  pre-commit hook is not active: run make hooks")
    return 1 if failed else 0


def profiles_to_remove(entry):
    """Sign-in profiles disconnect removes: only ones onboard made, and only agentic-ops-* names,
    so a flag gone stale can never take the operator's own profile."""
    names = []
    for key, made in (("operator_profile", "operator_profile_created"), ("admin_profile", "admin_profile_created")):
        name = entry.get(key)
        if entry.get(made) and name and name.startswith("agentic-ops-") and name not in names:
            names.append(name)
    return names


def delete_from_account(entry, admin):
    """Delete the stacks where they really are, then ask IAM. Returns what is still there."""
    stacks = ([(OPERATOR_STACK, "user", OPERATOR_USER)] if entry.get("operator_user") else []) \
        + ([(LOGS_STACK, "role", LOGS_ROLE)] if entry.get("logs") else []) + [(STACK, "role", ROLE)]
    if entry.get("operator_user"):
        try:  # created outside the stack, so the stack cannot delete the user while it exists
            aws("iam", "delete-login-profile", "--user-name", OPERATOR_USER, "--profile", admin)
        except RuntimeError as e:
            if "NoSuchEntity" not in str(e):
                return ["unknown, the deletion stopped: %s" % last_line(e)]
    regions = logs_regions(entry) if entry.get("logs") else stack_regions(entry)
    return delete_stacks(stacks, admin, regions + [r for r in stack_regions(entry) if r not in regions])


def delete_stacks(stacks, admin, regions):
    left = []
    try:
        for stack, kind, name in stacks:
            region = find_stack(admin, stack, regions)
            if region:
                aws("cloudformation", "delete-stack", "--stack-name", stack, "--profile", admin, "--region", region)
                aws("cloudformation", "wait", "stack-delete-complete", "--stack-name", stack,
                    "--profile", admin, "--region", region)
            if iam_exists(admin, kind, name):
                left.append("%s %s (stack %s %s)" % (kind, name, stack,
                            "in " + region if region else "not found in " + ", ".join(regions)))
    except RuntimeError as e:
        left.append("unknown, the deletion stopped: %s" % last_line(e))
    return left


def delete_later(entry, admin, sharing):
    """What to tell an operator who keeps the role: once the entry is gone, disconnect cannot delete it."""
    if sharing:
        return ["  It can be deleted when the last connection goes: %s." % ", ".join(sharing)]
    # A sign-in made by onboard is removed below, so its name would be a dead profile.
    profile = "<admin profile>" if admin in profiles_to_remove(entry) else admin
    tail = " --profile %s --region %s" % (profile, stack_regions(entry)[0])
    lines = ["  This connection is forgotten now, so to delete them later run:"]
    if entry.get("operator_user"):
        lines += ["    aws iam delete-login-profile --user-name %s --profile %s" % (OPERATOR_USER, profile),
                  "    aws cloudformation delete-stack --stack-name %s%s" % (OPERATOR_STACK, tail)]
    if entry.get("logs"):
        lines.append("    aws cloudformation delete-stack --stack-name %s --profile %s --region %s"
                     % (LOGS_STACK, profile, logs_home(entry)))
    return lines + ["    aws cloudformation delete-stack --stack-name %s%s" % (STACK, tail)]


def cmd_disconnect(a):
    need_tty("disconnect")
    entry = require_entry(a.target, a.env)
    operator, account = entry["operator_profile"], entry["account"]
    sharing = [label(t, e.get("env")) for t in all_targets()
               for e in (load_json(state_path(t)) or {}).get("accounts", [])
               if e.get("account") == account and (t, e.get("env")) != (a.target, a.env)]
    say("Disconnecting %s (account %s)." % (label(a.target, a.env), account))
    if sharing:
        say("Also using this account's role: %s. Deleting the role cuts them off." % ", ".join(sharing))
    admin = entry.get("admin_profile") or operator
    what = "role %s" % ROLE + (", role %s" % LOGS_ROLE if entry.get("logs") else "") \
        + (" and user %s" % OPERATOR_USER if entry.get("operator_user") else "")
    if confirm("Delete %s from the account (with profile %s)?" % (what, admin)):
        left = delete_from_account(entry, admin)
        if left:
            # Keep profiles and the entry: rerunning disconnect must still be possible.
            die("still in account %s: %s. Nothing local was removed; fix it and rerun make disconnect %s."
                % (account, "; ".join(left), make_args(a.target, a.env)))
        say("OK  %s deleted (checked in IAM)" % what)
    else:
        say("Kept: %s." % what)
        for line in delete_later(entry, admin, sharing):
            say(line)
    for name in profiles_to_remove(entry):
        try:
            aws("logout", "--profile", name)
        except RuntimeError:
            pass
        remove_profile(name)
    remove_profile(entry["profile"])
    remove_file(cache_path(a.target, a.env))
    forget_logs(a.target, a.env, entry)
    offer_raw_logs_removal(a.target, a.env)
    state = load_json(state_path(a.target)) or {}
    state["accounts"] = [e for e in state.get("accounts", []) if e.get("env") != a.env]
    if state["accounts"]:
        save_state(a.target, state)
    else:
        os.remove(state_path(a.target))
    say("OK  profiles, session and entry removed; %s keeps everything else." % target_dir(a.target))
    return 0


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    for name, func, need_target in (("onboard", cmd_onboard, False), ("login", cmd_login, True),
                                    ("creds", cmd_creds, True), ("check", cmd_check, False),
                                    ("logs", cmd_logs, True), ("disconnect", cmd_disconnect, True)):
        s = sub.add_parser(name)
        s.add_argument("--target", required=need_target, default=None)
        s.add_argument("--env", default=None)
        s.add_argument("--duration", default=None)
        s.add_argument("--regions", default=None)
        s.add_argument("--no-scan", action="store_true")
        s.add_argument("--logs", action="store_true")
        s.set_defaults(func=func)
    a = p.parse_args(argv)
    a.target = a.target or None
    a.env = a.env or None
    try:
        if a.target:
            profile_name(a.target, a.env)
        return a.func(a)
    except ValueError as e:
        die(str(e))
    except (KeyboardInterrupt, EOFError):
        print("\nstopped." + (" To go on, run make onboard %s again; what was created is reused."
                              % make_args(a.target, a.env) if a.command == "onboard" and a.target else ""))
        return 130
    except RuntimeError as e:
        die(last_line(e))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
