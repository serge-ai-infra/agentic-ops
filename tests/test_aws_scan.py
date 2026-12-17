"""tools/aws-scan.py: the call table against the role, a scan with the AWS CLI stubbed, the tree."""

import datetime
import fnmatch
import importlib.util
import io
import json
import os
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from unittest import mock

from test_readonly_role import TEMPLATE, actions

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "aws-scan.py")
spec = importlib.util.spec_from_file_location("aws_scan", PATH)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

PROFILE = "agentic-ops-northwind"
REGION = "eu-west-1"
ENTRY = {"env": None, "profile": PROFILE, "region": REGION, "regions": [REGION]}
ACCOUNT = "123456789012"
NOW = datetime.datetime(2026, 5, 14, 9, 0, tzinfo=datetime.timezone.utc)
ELB = "arn:aws:elasticloadbalancing:%s:%s:" % (REGION, ACCOUNT)
LB, LISTENER, TG = ELB + "loadbalancer/app/web/1", ELB + "listener/app/web/1/2", ELB + "targetgroup/api/3"
CLUSTER = "arn:aws:ecs:%s:%s:cluster/main" % (REGION, ACCOUNT)
ANSWERS = {
    "ec2.describe-vpcs": {"Vpcs": [
        {"VpcId": "vpc-1", "CidrBlock": "10.0.0.0/16", "IsDefault": False, "State": "available",
         "CidrBlockAssociationSet": [{"CidrBlock": "10.0.0.0/16"}, {"CidrBlock": "10.1.0.0/16"}],
         "Tags": [{"Key": "Name", "Value": "main"}]},
        {"VpcId": "vpc-2", "CidrBlock": "172.31.0.0/16", "IsDefault": True, "State": "available"}]},
    "ec2.describe-subnets": {"Subnets": [
        {"SubnetId": "subnet-pub", "VpcId": "vpc-1", "CidrBlock": "10.0.0.0/24", "AvailabilityZone": "eu-west-1a",
         "State": "available", "AvailableIpAddressCount": 250, "Tags": [{"Key": "Name", "Value": "private-a"}]},
        {"SubnetId": "subnet-priv", "VpcId": "vpc-1", "CidrBlock": "10.0.1.0/24", "AvailabilityZone": "eu-west-1b"}]},
    "ec2.describe-route-tables": {"RouteTables": [
        {"RouteTableId": "rtb-main", "VpcId": "vpc-1", "Associations": [{"Main": True}],
         "Routes": [{"DestinationCidrBlock": "10.0.0.0/16", "GatewayId": "local", "State": "active"}]},
        {"RouteTableId": "rtb-pub", "VpcId": "vpc-1", "Associations": [{"Main": False, "SubnetId": "subnet-pub"}],
         "Routes": [{"DestinationCidrBlock": "0.0.0.0/0", "GatewayId": "igw-1", "State": "active"}]}]},
    "ec2.describe-internet-gateways": {"InternetGateways": [
        {"InternetGatewayId": "igw-1", "Attachments": [{"VpcId": "vpc-1", "State": "available"}]}]},
    "ec2.describe-nat-gateways": {"NatGateways": [
        {"NatGatewayId": "nat-1", "VpcId": "vpc-1", "SubnetId": "subnet-pub", "State": "available",
         "ConnectivityType": "public"},
        {"NatGatewayId": "nat-gone", "VpcId": "vpc-1", "SubnetId": "subnet-pub", "State": "deleted"}]},
    "ec2.describe-security-groups": {"SecurityGroups": [
        {"GroupId": "sg-web", "GroupName": "web", "VpcId": "vpc-1", "IpPermissions": [
            {"IpProtocol": "tcp", "FromPort": 443, "ToPort": 443, "IpRanges": [{"CidrIp": "0.0.0.0/0"}]},
            {"IpProtocol": "-1", "UserIdGroupPairs": [{"GroupId": "sg-web"}]}]}]},
    "ec2.describe-instances": {"Reservations": [{"Instances": [
        {"InstanceId": "i-bastion", "VpcId": "vpc-1", "SubnetId": "subnet-pub", "InstanceType": "t3.micro",
         "State": {"Name": "running"}, "SecurityGroups": [{"GroupId": "sg-web"}],
         "Tags": [{"Key": "Name", "Value": "bastion"}]},
        {"InstanceId": "i-scaled", "VpcId": "vpc-1", "SubnetId": "subnet-priv", "State": {"Name": "running"},
         "Tags": [{"Key": "aws:autoscaling:groupName", "Value": "web-asg"}]},
        {"InstanceId": "i-dead", "State": {"Name": "terminated"}}]}]},
    "autoscaling.describe-auto-scaling-groups": {"AutoScalingGroups": [
        {"AutoScalingGroupName": "web-asg", "VPCZoneIdentifier": "subnet-priv,subnet-pub", "MinSize": 2,
         "MaxSize": 6, "DesiredCapacity": 4, "TargetGroupARNs": [TG], "LaunchTemplate": {"LaunchTemplateName": "web"},
         "Instances": [{"InstanceId": "i-scaled", "HealthStatus": "Healthy", "LifecycleState": "InService"}]}]},
    "elbv2.describe-load-balancers": {"LoadBalancers": [
        {"LoadBalancerArn": LB, "LoadBalancerName": "web", "VpcId": "vpc-1", "Type": "application",
         "Scheme": "internet-facing", "State": {"Code": "active"}, "SecurityGroups": ["sg-web"],
         "AvailabilityZones": [{"SubnetId": "subnet-pub"}]}]},
    "elbv2.describe-target-groups": {"TargetGroups": [
        {"TargetGroupArn": TG, "TargetGroupName": "api", "VpcId": "vpc-1", "Protocol": "HTTP", "Port": 8080,
         "TargetType": "instance", "HealthCheckProtocol": "HTTP", "HealthCheckPath": "/health"},
        {"TargetGroupArn": ELB + "targetgroup/fn/4", "TargetGroupName": "fn", "TargetType": "lambda"}]},
    "elbv2.describe-listeners": {"Listeners": [
        {"ListenerArn": LISTENER, "Protocol": "HTTPS", "Port": 443,
         "DefaultActions": [{"Type": "fixed-response", "FixedResponseConfig": {"StatusCode": "404"}}]}]},
    "elbv2.describe-rules": {"Rules": [
        {"Priority": "default", "IsDefault": True, "Conditions": [],
         "Actions": [{"Type": "fixed-response", "FixedResponseConfig": {"StatusCode": "404"}}]},
        {"Priority": "20", "Conditions": [
            {"Field": "http-header", "Values": [], "HttpHeaderConfig": {"HttpHeaderName": "X-Origin",
                                                                        "Values": ["shared-secret"]}}],
         "Actions": [{"Type": "forward", "TargetGroupArn": TG}]},
        {"Priority": "3", "Conditions": [
            {"Field": "host-header", "Values": ["api.example.com"]},
            {"Field": "path-pattern", "Values": ["/v1/*"]}],
         "Actions": [{"Type": "forward", "TargetGroupArn": TG}]}]},
    "ecs.list-clusters": {"clusterArns": [CLUSTER]},
    "ecs.list-services": {"serviceArns": ["svc-a", "svc-b"]},
    "ecs.describe-services": {"services": [
        {"serviceName": "api", "launchType": "FARGATE", "runningCount": 3, "status": "ACTIVE",
         "networkConfiguration": {"awsvpcConfiguration": {"subnets": ["subnet-priv"], "securityGroups": ["sg-web"]}},
         "loadBalancers": [{"targetGroupArn": TG}]},
        {"serviceName": "legacy", "launchType": "EC2", "runningCount": 1}]},
    "rds.describe-db-subnet-groups": {"DBSubnetGroups": [
        {"DBSubnetGroupName": "db", "VpcId": "vpc-1", "Subnets": [{"SubnetIdentifier": "subnet-priv"},
                                                                  {"SubnetIdentifier": "subnet-gone"}]},
        {"DBSubnetGroupName": "unused", "VpcId": "vpc-1", "Subnets": []}]},
    "rds.describe-db-instances": {"DBInstances": [
        {"DBInstanceIdentifier": "main-db", "Engine": "mysql", "EngineVersion": "8.0", "DBInstanceClass": "db.t3.medium",
         "MultiAZ": True, "PubliclyAccessible": False, "DBInstanceStatus": "available",
         "DBSubnetGroup": {"DBSubnetGroupName": "db"}}]},
    "elasticache.describe-cache-subnet-groups": {"CacheSubnetGroups": [
        {"CacheSubnetGroupName": "cache", "VpcId": "vpc-1"}]},
    "elasticache.describe-cache-clusters": {"CacheClusters": [
        {"CacheClusterId": "sessions-001", "Engine": "redis", "EngineVersion": "7.0", "CacheNodeType": "cache.t3.micro",
         "CacheSubnetGroupName": "cache", "ReplicationGroupId": "sessions", "CacheClusterStatus": "available"}]},
    "elasticache.describe-replication-groups": {"ReplicationGroups": [
        {"ReplicationGroupId": "sessions", "MemberClusters": ["sessions-001"], "Status": "available"}]},
    "resourcegroupstaggingapi.get-resources": {"ResourceTagMappingList": [
        {"ResourceARN": "arn:aws:ec2:%s:%s:instance/i-bastion" % (REGION, ACCOUNT)},
        {"ResourceARN": "arn:aws:s3:::northwind-logs"},
        {"ResourceARN": "arn:aws:dynamodb:%s:%s:table/orders" % (REGION, ACCOUNT)},
        {"ResourceARN": "arn:aws:dynamodb:%s:%s:table/carts" % (REGION, ACCOUNT)}]},
}
STATE_WORDS = ("running", "terminated", "Healthy", "InService", "available", "active", "ACTIVE", "runningCount",
               "DesiredCapacity", "i-scaled", "i-dead", "nat-gone", "AvailableIpAddressCount")
BY_COMMAND = {(c["service"], c["command"]): c for c in s.CALLS}


class Stub:
    """Stands in for the AWS CLI: answers from ANSWERS, records every invocation."""

    def __init__(self, errors=None, die_after=None):
        self.calls, self.envs, self.errors, self.die_after = [], [], errors or {}, die_after
        self.lock = threading.Lock()

    def __call__(self, args, env):
        with self.lock:
            self.calls.append(args)
            self.envs.append(env)
            if self.die_after is not None and len(self.calls) > self.die_after:
                raise RuntimeError("killed")
        key = "%s.%s" % (args[0], args[1])
        if key in self.errors:
            return 254, "", self.errors[key]
        return 0, json.dumps(ANSWERS.get(key, {})), ""


def by_id(manifest, call_id):
    return [c for c in manifest["calls"] if c["id"] == call_id]


def files(root):
    found = []
    for base, _, names in os.walk(root):
        found += [os.path.relpath(os.path.join(base, n), root) for n in names]
    return sorted(found)


def read(path):
    with open(path) as f:
        return f.read()


class CallTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = read(TEMPLATE)
        cls.allow, cls.deny = actions(text, "discovery"), actions(text, "no-data")

    def test_table_is_read(self):
        self.assertGreater(len(s.CALLS), 20)
        self.assertEqual(len({c["id"] for c in s.CALLS}), len(s.CALLS))

    def test_every_call_is_allowed_by_the_role(self):
        for c in s.CALLS:
            with self.subTest(call=c["id"]):
                self.assertTrue(any(fnmatch.fnmatchcase(c["action"], a) for a in self.allow), c["action"])
                self.assertFalse(any(fnmatch.fnmatchcase(c["action"], d) for d in self.deny), c["action"])

    def test_the_action_names_the_command(self):
        # The action is typed by hand next to the command; one that drifts would test the wrong thing.
        irregular = {"resourcegroupstaggingapi.get-resources": "tag:GetResources"}
        for c in s.CALLS:
            with self.subTest(call=c["id"]):
                if c["id"] in irregular:
                    self.assertEqual(c["action"], irregular[c["id"]])
                else:
                    self.assertEqual(c["action"].split(":")[1].lower(), c["command"].replace("-", ""))

    def test_every_call_is_a_read(self):
        for c in s.CALLS:
            with self.subTest(call=c["id"]):
                self.assertRegex(c["command"], r"^(describe|list|get)-")
                self.assertRegex(c["action"], r"^[a-z0-9-]+:(Describe|List|Get)")

    def test_every_call_is_regional(self):
        global_services = {"s3api", "s3", "route53", "cloudfront", "iam", "organizations", "wafv2"}
        self.assertEqual([c["id"] for c in s.CALLS if c["service"] in global_services], [])
        self.assertFalse(hasattr(s, "GLOBAL_REGION"))

    def test_no_call_reads_target_health(self):
        self.assertEqual([c["id"] for c in s.CALLS if "health" in c["command"]], [])

    def test_a_parent_comes_first_and_has_an_expansion(self):
        seen = set()
        for c in s.CALLS:
            if c["parent"]:
                self.assertIn(c["parent"], seen, c["id"])
                self.assertTrue(callable(c["expand"]) and c["hint"], c["id"])
            seen.add(c["id"])


class Helpers(unittest.TestCase):
    def test_dig_flattens_lists_and_tolerates_gaps(self):
        self.assertEqual(len(s.dig(ANSWERS["ec2.describe-instances"], "Reservations.Instances")), 3)
        self.assertEqual(s.dig({}, "Reservations.Instances"), [])
        self.assertEqual(s.dig({"cluster": {"name": "a"}}, "cluster"), [{"name": "a"}])

    def test_services_go_ten_at_a_time(self):
        arns = ["svc-%d" % i for i in range(23)]
        jobs = s.services_by_cluster([{"parent": "cluster-a", "response": {"serviceArns": arns}}])
        self.assertEqual([len(extra) - 3 for _, extra in jobs], [10, 10, 3])
        self.assertEqual(jobs[0][1][:3], ["--cluster", "cluster-a", "--services"])

    def test_arn_type(self):
        for arn, want in (
                ("arn:aws:ec2:eu-west-1:%s:instance/i-1" % ACCOUNT, "ec2:instance"),
                ("arn:aws:rds:eu-west-1:%s:db:main" % ACCOUNT, "rds:db"),
                ("arn:aws:s3:::northwind-logs", "s3:bucket"),
                ("arn:aws:sqs:eu-west-1:%s:jobs" % ACCOUNT, "sqs:queue"),
                ("arn:aws:logs:eu-west-1:%s:log-group:/app/web" % ACCOUNT, "logs:log-group"),
                ("arn:aws:autoscaling:eu-west-1:%s:autoScalingGroup:1:autoScalingGroupName/web" % ACCOUNT,
                 "autoscaling:autoScalingGroup"),
                (LB, "elasticloadbalancing:loadbalancer"),
                ("not-an-arn", None)):
            self.assertEqual(s.arn_type(arn), want, arn)

    def test_credentials_do_not_arrive_through_the_environment(self):
        env = s.clean_env({"AWS_ACCESS_KEY_ID": "x", "AWS_SECRET_ACCESS_KEY": "x", "AWS_SESSION_TOKEN": "x",
                           "AWS_PROFILE": "other", "AWS_SHARED_CREDENTIALS_FILE": "/tmp/credentials",
                           "AWS_CONFIG_FILE": "/tmp/config", "PATH": "/bin"})
        self.assertEqual(env, {"AWS_CONFIG_FILE": "/tmp/config", "PATH": "/bin", "AWS_PAGER": ""})

    def test_security_group_ingress_lines(self):
        group = ANSWERS["ec2.describe-security-groups"]["SecurityGroups"][0]
        self.assertEqual(s.ingress(group), ["all from sg-web", "tcp 443 from 0.0.0.0/0"])


class Yaml(unittest.TestCase):
    def test_yaml_writer_quotes_what_would_change_meaning(self):
        for value, want in (("main", "main"), ("eu-west-1a", "eu-west-1a"), ("tcp 443 from sg-1", "tcp 443 from sg-1"),
                            ("/health", "/health"), ("443", '"443"'), ("1e3", '"1e3"'), ("8.0", '"8.0"'),
                            ("true", '"true"'), ("No", '"No"'), ("null", '"null"'), ("", '""'),
                            ("a: b", '"a: b"'), ("a #b", '"a #b"'), ("- a", '"- a"'), ("*anchor", '"*anchor"'),
                            ("10.0.0.0/16", '"10.0.0.0/16"'), ("2026-05-14", '"2026-05-14"'),
                            ("trailing ", '"trailing "'), ('say "hi"', '"say \\"hi\\""'), ("a\nb", '"a\\nb"'),
                            (True, "true"), (False, "false"), (None, "null"), (443, "443")):
            self.assertEqual(s.scalar(value), want, repr(value))

    def test_nesting_is_by_two_spaces(self):
        tree = {"a": {"b": [1, {"c": "x", "d": ["z"]}], "e": {}, "f": []}, "g": False}
        self.assertEqual(list(s.yaml_lines(tree)), [
            "a:",
            "  b:",
            "    - 1",
            "    - c: x",
            "      d:",
            "        - z",
            "  e: {}",
            "  f: []",
            "g: false"])

    def test_generated_file_starts_with_the_marker(self):
        text = s.render("northwind", {"default": {"meta": {}, "regions": {}}})
        self.assertEqual(text.splitlines()[0], s.MARKER)
        self.assertIn("\ntarget: northwind\nenvironments:\n  default:\n", text)
        self.assertTrue(text.endswith("\n"))


class Tree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out = os.path.join(cls.tmp.name, "map")
        cls.manifest, cls.branch = s.scan("northwind", ENTRY, cls.out, runner=Stub(), now=NOW)
        cls.region = cls.branch["regions"][REGION]
        cls.vpc = cls.region["vpcs"]["vpc-1"]

    def test_resources_are_placed_under_their_vpc(self):
        self.assertEqual(self.vpc["routing"]["load_balancers"]["web"]["scheme"], "internet-facing")  # VPC id
        self.assertEqual(self.vpc["compute"]["scaling_groups"]["web-asg"],                         # subnets
                         {"subnets": ["subnet-priv", "subnet-pub"], "min": 2, "max": 6, "launch": "web",
                          "target_groups": ["api"]})
        self.assertEqual(self.vpc["compute"]["container_services"]["main/api"]["launch_type"], "FARGATE")
        self.assertEqual(self.vpc["data_stores"]["databases"]["main-db"]["engine"], "mysql 8.0")   # subnet group
        self.assertEqual(self.vpc["data_stores"]["caches"]["sessions-001"]["replication_group"], "sessions")
        self.assertEqual(self.vpc["data_stores"]["cache_replication_groups"]["sessions"], {"members": ["sessions-001"]})
        self.assertEqual(list(self.vpc["compute"]["instances"]), ["i-bastion"])

    def test_what_only_places_other_things_is_in_the_map_itself(self):
        # A subnet group or a cluster with nothing in it would otherwise vanish without a trace.
        self.assertEqual(self.vpc["data_stores"]["database_subnet_groups"],
                         {"db": {"subnets": ["subnet-priv"], "subnets_not_collected": ["subnet-gone"]}, "unused": {}})
        self.assertEqual(list(self.vpc["data_stores"]["cache_subnet_groups"]), ["cache"])
        covered = {t for c in s.CALLS for t in c["covers"]}
        self.assertLessEqual({"rds:subgrp", "elasticache:subnetgroup", "ecs:cluster"}, covered)

    def test_classic_and_other_load_balancers_do_not_share_a_key(self):
        def part(response):
            return [{"parent": None, "response": response}]
        tree = s.build_region({
            "elbv2.describe-load-balancers": part({"LoadBalancers": [
                {"LoadBalancerArn": LB, "LoadBalancerName": "web", "VpcId": "vpc-1", "Type": "application"}]}),
            "elb.describe-load-balancers": part({"LoadBalancerDescriptions": [
                {"LoadBalancerName": "web", "VPCId": "vpc-1", "ListenerDescriptions": [{"Listener": {
                    "Protocol": "HTTP", "LoadBalancerPort": 80, "InstanceProtocol": "HTTP", "InstancePort": 8080}}]}]})})
        routing = tree["vpcs"]["vpc-1"]["routing"]
        self.assertEqual(routing["load_balancers"]["web"], {"type": "application"})
        self.assertEqual(routing["classic_load_balancers"]["web"], {"listeners": {"HTTP:80": {"to": "HTTP:8080"}}})

    def test_sources_list_only_commands_that_ran(self):
        ran = " ".join(self.branch["meta"]["sources"])
        self.assertIn("aws elbv2 describe-listeners --load-balancer-arn", ran)
        self.assertNotIn("aws eks describe-cluster", ran)  # no cluster to describe: ok, and no command
        record = by_id(self.manifest, "eks.describe-cluster")[0]
        self.assertEqual((record["status"], record["invocations"]), ("ok", 0))

    def test_network_of_a_vpc(self):
        net = self.vpc["network"]
        self.assertEqual(net["subnets"]["subnet-pub"],
                         {"name": "private-a", "cidr": "10.0.0.0/24", "zone": "eu-west-1a", "route_table": "rtb-pub",
                          "routes_to_internet_gateway": True})
        self.assertEqual(net["subnets"]["subnet-priv"]["route_table"], "rtb-main")
        self.assertIs(net["subnets"]["subnet-priv"]["routes_to_internet_gateway"], False)
        self.assertEqual(net["route_tables"]["rtb-pub"]["routes"], [{"to": "0.0.0.0/0", "via": "igw-1"}])
        self.assertEqual(list(net["nat_gateways"]), ["nat-1"])
        self.assertEqual(list(net["internet_gateways"]), ["igw-1"])
        self.assertEqual(self.vpc["cidrs"], ["10.0.0.0/16", "10.1.0.0/16"])
        self.assertEqual(list(self.vpc)[:3], ["name", "cidrs", "default"])

    def test_rules_nest_under_listeners_under_load_balancers(self):
        listener = self.vpc["routing"]["load_balancers"]["web"]["listeners"]["HTTPS:443"]
        self.assertEqual(listener["default"], ["fixed 404"])
        self.assertEqual(listener["rules"], [
            {"priority": "3", "when": ["host api.example.com", "path /v1/*"], "then": ["forward api"]},
            {"priority": "20", "when": ["header X-Origin"], "then": ["forward api"]}])
        self.assertEqual(self.vpc["routing"]["target_groups"]["api"]["health_check"], "HTTP /health")

    def test_a_resource_without_a_vpc_is_listed_outside_vpcs(self):
        self.assertEqual(self.region["outside_vpcs"], [
            {"kind": "container cluster", "id": "main",
             "why": "a cluster has no network of its own; its services are placed by their subnets"},
            {"kind": "container service", "id": "main/legacy", "why": "no VPC id or subnet in the answer"},
            {"kind": "target group", "id": "fn", "why": "no VPC id or subnet in the answer"}])

    def test_a_vpc_known_only_by_reference_is_kept_and_flagged(self):
        data = {"ec2.describe-security-groups": [{"parent": None, "response": {"SecurityGroups": [
            {"GroupId": "sg-1", "GroupName": "shared", "VpcId": "vpc-shared"}]}}]}
        self.assertEqual(s.build_region(data)["vpcs"]["vpc-shared"],
                         {"described": False, "network": {"security_groups": {"sg-1": {"name": "shared"}}},
                          "compute": {}, "routing": {}, "data_stores": {}})

    def test_default_vpc_is_marked(self):
        self.assertIs(self.vpc["default"], False)
        self.assertEqual(self.region["vpcs"]["vpc-2"], {"cidrs": ["172.31.0.0/16"], "default": True, "network": {},
                                                         "compute": {}, "routing": {}, "data_stores": {}})

    def test_no_state_in_the_tree(self):
        for text in (json.dumps(self.branch["regions"]), read(os.path.join(self.out, "topology.yaml"))):
            for word in STATE_WORDS:
                self.assertNotIn(word, text)
        raw = "".join(read(os.path.join(self.out, "raw", "default", f))
                      for f in files(os.path.join(self.out, "raw", "default")) if f.startswith(REGION))
        for word in STATE_WORDS:  # positive control: the stubbed answers do carry them
            self.assertIn(word, raw)

    def test_header_values_in_rule_conditions_are_removed(self):
        everything = "".join(read(os.path.join(self.out, f)) for f in files(self.out))
        self.assertNotIn("shared-secret", everything)
        self.assertIn("X-Origin", everything)
        self.assertIn(s.REMOVED, read(os.path.join(self.out, "raw", "default", REGION, "elbv2.describe-rules.json")))

    def test_meta_has_time_sources_and_unmapped_types(self):
        meta = self.branch["meta"]
        self.assertEqual(meta["collected_at"], "2026-05-14T09:00:00+00:00")
        self.assertIn("aws ec2 describe-vpcs --profile %s --region %s --output json" % (PROFILE, REGION),
                      meta["sources"])
        self.assertEqual(meta["not_covered"]["unmapped_types"],
                         [{"type": "dynamodb:table", "count": 2}, {"type": "s3:bucket", "count": 1}])
        self.assertIn("lower bound", meta["not_covered"]["note"])
        self.assertIn("NOTE  2 resource types seen by tagging are not mapped", s.summary(self.manifest, self.branch))
        self.assertIn("OK    2 VPCs in 1 region; 3 resources outside any VPC", s.summary(self.manifest, self.branch))

    def test_topology_json_and_yaml_agree(self):
        saved = json.loads(read(os.path.join(self.out, "raw", "default", "topology.json")))
        self.assertEqual(saved, self.branch)
        self.assertEqual(read(os.path.join(self.out, "topology.yaml")), s.render("northwind", {"default": saved}))


class Scan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = os.path.join(self.tmp.name, "map")
        self.env_dir = os.path.join(self.out, "raw", "default")

    def scan(self, stub=None, entry=ENTRY):
        return s.scan("northwind", entry, self.out, runner=stub or Stub(), now=NOW)

    def exit_code(self, result, session=3600):
        out = io.StringIO()
        with mock.patch.object(s, "scan", side_effect=result if isinstance(result, Exception) else None,
                               return_value=result) as scan, \
                mock.patch.object(s, "pick_entry", return_value=ENTRY), \
                mock.patch.object(s.role, "session_left", return_value=session), \
                mock.patch.object(s.shutil, "which", return_value="/usr/bin/aws"), \
                redirect_stdout(out):
            return s.main(["--target", "northwind"]), out.getvalue(), scan

    def test_every_command_uses_the_agent_profile(self):
        stub = Stub()
        with mock.patch.dict(os.environ, {"AWS_ACCESS_KEY_ID": "x", "AWS_PROFILE": "other"}):
            self.scan(stub, dict(ENTRY, regions=[REGION, "eu-central-1"]))
        self.assertGreater(len(stub.calls), len(s.CALLS))
        for args in stub.calls:
            self.assertEqual(args[args.index("--profile") + 1], PROFILE, args)
            self.assertEqual(args.count("--profile"), 1, args)
            self.assertIn(args[args.index("--region") + 1], [REGION, "eu-central-1"], args)
            self.assertIn((args[0], args[1]), BY_COMMAND, args)
        for env in stub.envs:
            self.assertEqual([k for k in s.CREDENTIAL_ENV if k in env], [])

    def test_dependent_calls_iterate_the_parent(self):
        stub = Stub()
        manifest, _ = self.scan(stub)
        listeners = [a for a in stub.calls if a[:2] == ["elbv2", "describe-listeners"]]
        self.assertEqual([a[a.index("--load-balancer-arn") + 1] for a in listeners], [LB])
        services = [a for a in stub.calls if a[:2] == ["ecs", "describe-services"]]
        self.assertEqual(services[0][2:7], ["--cluster", CLUSTER, "--services", "svc-a", "svc-b"])
        self.assertEqual(by_id(manifest, "elbv2.describe-rules")[0]["items"], 3)

    def test_manifest_counts_match_the_raw_files(self):
        manifest, _ = self.scan()
        ok = [c for c in manifest["calls"] if c["status"] == "ok"]
        self.assertEqual(len(ok), len(s.CALLS))
        self.assertEqual(sorted(c["file"] for c in ok) + ["manifest.json", "topology.json"], files(self.env_dir))
        for c in ok:
            parts = json.loads(read(os.path.join(self.env_dir, c["file"])))
            self.assertEqual(c["items"], s.count_items(BY_COMMAND[tuple(c["id"].split("."))], parts), c["id"])
        self.assertEqual(by_id(manifest, "ec2.describe-instances")[0]["items"], 3)
        self.assertEqual(json.loads(read(os.path.join(self.env_dir, "manifest.json"))), manifest)
        self.assertEqual(manifest["collected_at"], "2026-05-14T09:00:00+00:00")

    def test_access_denied_is_recorded_and_exit_is_0(self):
        denied = "An error occurred (AccessDeniedException) when calling the ListClusters operation: no"
        manifest, branch = self.scan(Stub({"ecs.list-clusters": denied}))
        record = by_id(manifest, "ecs.list-clusters")[0]
        self.assertEqual((record["status"], record["file"]), ("denied", None))
        self.assertIn("AccessDenied", record["error"])
        self.assertNotIn(os.path.join(REGION, "ecs.list-clusters.json"), files(self.env_dir))
        code, out, _ = self.exit_code((manifest, branch))
        self.assertEqual(code, 0)
        self.assertIn("1 denied, 0 failed, 2 skipped", out)

    def test_other_failure_is_recorded_and_exit_is_1(self):
        manifest, branch = self.scan(Stub({"rds.describe-db-instances": "Could not connect to the endpoint URL"}))
        record = by_id(manifest, "rds.describe-db-instances")[0]
        self.assertEqual((record["status"], record["error"]), ("failed", "Could not connect to the endpoint URL"))
        code, out, _ = self.exit_code((manifest, branch))
        self.assertEqual(code, 1)
        self.assertIn("FAIL  the map was not replaced", out)

    def test_a_scan_with_failed_calls_replaces_nothing(self):
        self.scan()
        before = {f: read(os.path.join(self.out, f)) for f in files(self.out)}
        manifest, _ = self.scan(Stub({c["id"]: "Could not connect to the endpoint URL" for c in s.CALLS}))
        self.assertEqual({c["status"] for c in manifest["calls"]}, {"failed", "skipped"})
        aside = s.failed_dir(self.out)
        kept = json.loads(read(os.path.join(aside, "manifest.json")))
        self.assertEqual(kept, manifest)
        self.assertEqual({f: read(os.path.join(self.out, f)) for f in files(self.out)
                          if not f.startswith(os.path.join("raw", ".default.failed"))}, before)
        self.assertNotIn(".default.failed", read(os.path.join(self.out, "topology.yaml")))
        self.scan()  # a clean scan clears what the failed one left
        self.assertFalse(os.path.exists(aside))
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, "raw"))), ["default"])

    def test_a_scan_that_cannot_list_vpcs_replaces_nothing(self):
        self.scan()
        before = {f: read(os.path.join(self.out, f)) for f in files(self.out)}
        denied = {c["id"]: "An error occurred (AccessDenied) when calling the operation" for c in s.CALLS}
        manifest, branch = self.scan(Stub(denied))
        self.assertEqual({c["status"] for c in manifest["calls"]}, {"denied", "skipped"})
        self.assertEqual(s.not_replacing(manifest["calls"]), "ec2.describe-vpcs answered in no region")
        self.assertEqual({f: read(os.path.join(self.out, f)) for f in files(self.out)
                          if not f.startswith(os.path.join("raw", ".default.failed"))}, before)
        self.assertTrue(os.path.isfile(os.path.join(s.failed_dir(self.out), "manifest.json")))
        code, out, _ = self.exit_code((manifest, branch))
        self.assertEqual(code, 1)
        self.assertIn("FAIL  the map was not replaced (ec2.describe-vpcs answered in no region)", out)
        self.assertNotIn("OK ", out.split("\n", 1)[1])

    def test_vpcs_denied_in_one_region_of_two_still_replaces(self):
        records = [{"id": "ec2.describe-vpcs", "status": "denied"}, {"id": "ec2.describe-vpcs", "status": "ok"},
                   {"id": "ecs.list-clusters", "status": "denied"}]
        self.assertEqual(s.not_replacing(records), "")
        self.assertEqual(s.not_replacing(records + [{"id": "rds.describe-db-instances", "status": "failed"}]),
                         "1 call failed")

    def test_a_region_that_did_not_list_vpcs_is_not_shown_as_empty(self):
        class OneRegionRefuses(Stub):
            def __call__(self, args, env):
                if args[args.index("--region") + 1] == "eu-central-1":
                    return 254, "", "An error occurred (AccessDenied) when calling the operation"
                return super().__call__(args, env)

        manifest, branch = self.scan(OneRegionRefuses(), dict(ENTRY, regions=[REGION, "eu-central-1"]))
        self.assertEqual(s.not_replacing(manifest["calls"]), "")
        self.assertNotIn("vpcs_listed", branch["regions"][REGION])
        self.assertEqual(branch["regions"]["eu-central-1"],
                         {"vpcs_listed": False, "not_answered": sorted(c["id"] for c in s.CALLS),
                          "vpcs": {}, "outside_vpcs": []})
        lines = s.summary(manifest, branch)
        self.assertIn("NOTE  VPCs were not listed in: eu-central-1", lines)
        self.assertIn("        vpcs_listed: false", read(os.path.join(self.out, "topology.yaml")).splitlines())

    def test_the_map_names_the_kinds_it_never_collects(self):
        kinds = ["functions", "network_interfaces", "network_acls",
                 "transit_gateway_and_vpn_attachments", "flow_logs", "dhcp_options"]
        _, full = self.scan()
        self.assertEqual(full["meta"]["not_covered"]["kinds_not_collected"], kinds)
        with mock.patch.dict(ANSWERS, clear=True):
            _, empty = self.scan()
        self.assertEqual(empty["meta"]["not_covered"]["kinds_not_collected"], kinds)
        text = read(os.path.join(self.out, "topology.yaml"))
        self.assertIn("only the kinds its four", text.splitlines()[2])
        self.assertIn("some of what is left out, never all of it", text.splitlines()[3])
        self.assertEqual(text.splitlines()[4], "target: northwind")
        self.assertIn("        kinds_not_collected:", text.splitlines())

    def refused_databases(self):
        class OneRegionRefusesDatabases(Stub):
            def __call__(self, args, env):
                refused = args[0] == "rds" or args[:2] == ["ecs", "list-clusters"]
                if refused and args[args.index("--region") + 1] == "eu-central-1":
                    return 254, "", "An error occurred (AccessDenied) when calling the operation"
                return super().__call__(args, env)
        return self.scan(OneRegionRefusesDatabases(), dict(ENTRY, regions=[REGION, "eu-central-1"]))

    def test_a_region_names_the_calls_that_gave_no_answer(self):
        result = self.refused_databases()
        manifest, branch = result
        self.assertEqual(self.exit_code(result)[0], 0)
        self.assertTrue(os.path.isdir(self.env_dir))
        silent = sorted(c["id"] for c in manifest["calls"]
                        if c["region"] == "eu-central-1" and c["status"] in ("denied", "skipped"))
        self.assertEqual(silent, ["ecs.describe-services", "ecs.list-clusters", "ecs.list-services",
                                  "rds.describe-db-clusters", "rds.describe-db-instances",
                                  "rds.describe-db-subnet-groups"])
        self.assertEqual({c["status"] for c in manifest["calls"] if c["id"] in silent and c["region"] != REGION},
                         {"denied", "skipped"})
        records = [{"id": "a", "region": "r", "status": "failed"}, {"id": "b", "region": "r", "status": "ok"},
                   {"id": "c", "region": "r", "status": "skipped"}, {"id": "d", "region": "other", "status": "denied"}]
        self.assertEqual(s.with_unanswered({"vpcs": {}}, records, "r"), {"not_answered": ["c"], "vpcs": {}})
        region = branch["regions"]["eu-central-1"]
        self.assertEqual(region["not_answered"], silent)
        self.assertEqual(list(region)[:2], ["not_answered", "vpcs"])
        self.assertIn("NOTE  some calls gave no answer, so what they feed is missing, not absent, in: eu-central-1",
                      s.summary(manifest, branch))
        self.assertIn("        not_answered:", read(os.path.join(self.out, "topology.yaml")).splitlines())

    def test_a_region_where_every_call_answered_has_no_such_key(self):
        manifest, branch = self.refused_databases()
        self.assertNotIn("not_answered", branch["regions"][REGION])
        manifest, branch = self.scan()
        self.assertEqual([r for r in branch["regions"].values() if "not_answered" in r], [])
        self.assertNotIn("not_answered", read(os.path.join(self.out, "topology.yaml")))
        self.assertFalse([line for line in s.summary(manifest, branch) if "gave no answer" in line])

    def test_the_summary_says_ok_only_when_every_call_answered(self):
        def first(statuses):
            calls = [{"id": "x", "status": st} for st in statuses]
            branch = {"regions": {}, "meta": {"not_covered": {}}}
            return s.summary({"calls": calls}, branch)[0][:5].strip()
        self.assertEqual([first(["ok"]), first(["ok", "denied"]), first(["ok", "skipped"]),
                          first(["ok", "denied", "failed"])], ["OK", "NOTE", "NOTE", "FAIL"])

    def test_a_first_scan_with_failed_calls_leaves_no_map(self):
        self.scan(Stub({"rds.describe-db-instances": "boom"}))
        self.assertFalse(os.path.exists(os.path.join(self.out, "topology.yaml")))
        self.assertFalse(os.path.exists(self.env_dir))
        self.assertTrue(os.path.isfile(os.path.join(s.failed_dir(self.out), "topology.json")))
        self.assertEqual(s.branches(self.out), {})

    def test_not_covered_lists_denied_failed_skipped_and_unmapped_types(self):
        _, branch = self.scan(Stub({"ecs.list-clusters": "AccessDenied", "rds.describe-db-clusters": "boom"}))
        self.assertEqual({k: v for k, v in branch["meta"]["not_covered"].items() if k != "note"}, {
            "denied": ["ecs.list-clusters in " + REGION],
            "failed": ["rds.describe-db-clusters in " + REGION],
            "skipped": ["ecs.describe-services in " + REGION, "ecs.list-services in " + REGION],
            "kinds_not_collected": s.NOT_COLLECTED,
            "unmapped_types": [{"type": "dynamodb:table", "count": 2}, {"type": "s3:bucket", "count": 1}]})
        self.assertNotIn("aws ecs list-clusters", " ".join(branch["meta"]["sources"]))

    def test_no_session_writes_nothing_and_exits_1(self):
        code, out, scan = self.exit_code(None, session=0)
        self.assertEqual(code, 1)
        scan.assert_not_called()
        self.assertIn("no live session: run make login TARGET=northwind", out)

    def test_a_scan_replaces_its_environment_as_a_whole(self):
        self.scan()
        stale = os.path.join(self.env_dir, REGION, "from-an-earlier-scan.json")
        with open(stale, "w") as f:
            f.write("[]")
        before = files(self.out), read(os.path.join(self.out, "topology.yaml"))
        with self.assertRaises(RuntimeError):
            s.scan("northwind", ENTRY, self.out, runner=Stub(die_after=5))
        self.assertEqual(files(self.env_dir), [f[len("raw/default/"):] for f in before[0] if f.startswith("raw/default/")])
        self.assertEqual(read(os.path.join(self.out, "topology.yaml")), before[1])
        self.scan()
        self.assertFalse(os.path.exists(stale))
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, "raw"))), ["default"])
        self.assertEqual(sorted(os.listdir(self.out)), ["raw", "topology.yaml"])

    def test_a_second_scan_at_the_same_time_is_refused(self):
        started, release, second = threading.Event(), threading.Event(), {}

        def slow(args, env):
            started.set()
            release.wait(5)
            return Stub()(args, env)

        first = threading.Thread(target=lambda: second.update(first=s.scan("northwind", ENTRY, self.out,
                                                                          runner=slow, now=NOW)))
        first.start()
        self.assertTrue(started.wait(5))
        stub = Stub()
        with self.assertRaises(s.Refused) as refused:
            self.scan(stub)
        release.set()
        first.join(10)
        self.assertIn("another scan of northwind is running", str(refused.exception))
        self.assertEqual(stub.calls, [])
        manifest = second["first"][0]
        for c in manifest["calls"]:  # the scan that ran is whole
            self.assertTrue(os.path.isfile(os.path.join(self.env_dir, c["file"])), c["id"])
        self.scan()  # and the lock is gone with it

    def test_an_entry_without_regions_is_refused(self):
        stub = Stub()
        with self.assertRaises(s.Refused) as refused:
            self.scan(stub, {"env": None, "profile": PROFILE})
        self.assertIn("run make onboard TARGET=northwind", str(refused.exception))
        self.assertEqual(stub.calls, [])

    def test_a_scan_leaves_other_environments_alone(self):
        self.scan(entry=dict(ENTRY, env="sandbox"))
        sandbox = os.path.join(self.out, "raw", "sandbox")
        before = {f: read(os.path.join(sandbox, f)) for f in files(sandbox)}
        self.scan(entry=dict(ENTRY, env="prod"))  # a scan that does replace: its own branch only
        self.assertTrue(os.path.isfile(os.path.join(self.out, "raw", "prod", "manifest.json")))
        self.assertEqual({f: read(os.path.join(sandbox, f)) for f in files(sandbox)}, before)
        self.scan(Stub({"rds.describe-db-instances": "boom"}), dict(ENTRY, env="prod"))  # and one that does not
        self.assertEqual({f: read(os.path.join(sandbox, f)) for f in files(sandbox)}, before)

    def test_topology_yaml_has_every_environment_present(self):
        self.scan(entry=dict(ENTRY, env="sandbox"))
        self.scan(entry=dict(ENTRY, env="prod"))
        lines = read(os.path.join(self.out, "topology.yaml")).splitlines()
        self.assertEqual([l for l in lines if l.startswith("  ") and not l.startswith("   ")], ["  prod:", "  sandbox:"])
        self.assertEqual(lines.count("          vpc-1:"), 2)

    def test_a_hand_written_topology_stops_the_scan_before_any_call(self):
        os.makedirs(self.out)
        path = os.path.join(self.out, "topology.yaml")
        with open(path, "w") as f:
            f.write("# curated by hand\nenvironments: {}\n")
        stub = Stub()
        with self.assertRaises(s.Refused):
            self.scan(stub)
        self.assertEqual(stub.calls, [])
        self.assertEqual(files(self.out), ["topology.yaml"])
        self.assertEqual(read(path), "# curated by hand\nenvironments: {}\n")
        code, out, _ = self.exit_code(s.Refused("topology.yaml was not generated by make scan"))
        self.assertEqual(code, 1)
        self.assertIn("FAIL  topology.yaml was not generated", out)


if __name__ == "__main__":
    unittest.main()
