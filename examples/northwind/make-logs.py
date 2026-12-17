#!/usr/bin/env python3
"""FICTIONAL: writes one invented hour of logs for the northwind example.

northwind does not exist and nothing here was measured. The logs stand in for what the
operator exported: the load balancer's access log and the output of the api containers.
They are generated because raw logs do not belong in git. Same output on every run.

    python3 examples/northwind/make-logs.py [directory]      default: cache/northwind
"""
import gzip
import io
import os
import sys

DAY = "2026-05-14"
HOSTS = {"northwind-api-a": "192.0.2.31:8080", "northwind-api-b": "192.0.2.47:8080"}
A, B = HOSTS
# (container stops, container listens again, requests in flight when it stopped), in seconds after 14:00
STOPS = [(439, 460, 7), (1113, 1137, 9), (1866, 1885, 6)]
# (first second, requests) answered with an error by the application itself
UPSTREAM = [(2405, 11), (2588, 6)]
GROUP = "arn:aws:elasticloadbalancing:eu-west-1:123456789012:targetgroup/northwind-api/0000000000000000"
CERT = "arn:aws:acm:eu-west-1:123456789012:certificate/00000000-0000-0000-0000-000000000000"


def stamp(ms):
    return "%sT14:%02d:%02d.%03d" % (DAY, ms // 60000, ms // 1000 % 60, ms % 1000)


def request(n, ms, host, status, target_status, times, took=40):
    """One access log line, in the field order AWS documents."""
    target = HOSTS[host]
    return (ms, 'https %s000Z app/northwind-alb/0000000000000000 192.0.2.%d:%d %s %s %s %s 412 %d '
            '"GET https://api.example.com:443/orders?page=%d HTTP/1.1" "example-client/1.0" '
            'ECDHE-RSA-AES128-GCM-SHA256 TLSv1.2 %s "Root=1-00000000-%024d" "api.example.com" "%s" 100 '
            '%s000Z "forward" "-" "-" "%s" "%s" "-" "-" TID_%016d "-" "-" "-"'
            % (stamp(ms), 100 + n % 100, 40000 + n % 20000, target, times, status, target_status,
               272 if target_status == "-" else 1840, n % 40, GROUP, n, CERT,
               stamp(max(0, ms - took)), target, target_status, n))


def access_log():
    """Four requests a second, taken in turn by the two hosts."""
    lines, upstream = [], {s * 1000 + i * 500 for s, count in UPSTREAM for i in range(count)}
    for n in range(4 * 3600):
        ms, host = n * 250, (A, B)[n % 2]
        if host == A and any(s * 1000 <= ms < e * 1000 for s, e, _ in STOPS):
            lines.append(request(n, ms + 2, host, 502, "-", "-1 -1 -1", took=2))
        elif ms in upstream:
            lines.append(request(n, ms + 41, host, 502, "502", "0.001 0.040 0.000"))
        else:
            lines.append(request(n, ms + 41, host, 200, "200", "0.001 0.0%d 0.000" % (20 + n % 20)))
    n = 4 * 3600
    for start, _, waiting in STOPS:
        for i in range(waiting):
            n += 1
            lines.append(request(n, start * 1000 + i, A, 502, "-", "0.001 -1 -1", took=900 + 130 * i))
    return sorted(lines)


def app_log(host):
    """What `docker compose logs --timestamps api` prints on one host."""
    lines = []
    for second in range(20, 3600, 60):
        if host == A and any(s <= second < e for s, e, _ in STOPS):
            continue
        used = 410 + second % 7
        if host == A:
            since = max([-210] + [e for _, e, _ in STOPS if e <= second])
            until = min([s for s, _, _ in STOPS if s > second] + [since + 9000])
            used = 480 + 1010 * (second - since) // (until - since)
        lines.append((second * 1000 + 113, "INFO heap used %d MB" % used))
    if host == A:
        for start, end, _ in STOPS:
            lines.append((start * 1000 - 8000 + 402, "WARN heap used 1491 MB, garbage collection took 2140 ms"))
            lines.append((end * 1000 - 95, "INFO api listening on 8080"))
        for start, count in UPSTREAM:
            lines += [(start * 1000 + i * 500 + 40, "ERROR orders: catalogue service timed out, answering 502")
                      for i in range(count)]
    return ["api-1  | %sZ %s" % (stamp(ms), text) for ms, text in sorted(lines)]


def main(argv):
    top = argv[0] if argv else os.path.join("cache", "northwind")
    for name in ("alb", "app"):
        os.makedirs(os.path.join(top, name), exist_ok=True)
    lines = access_log()
    for part in range(12):
        text = "".join(line + "\n" for ms, line in lines if part * 300000 <= ms < (part + 1) * 300000)
        out = io.BytesIO()
        with gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as f:
            f.write(text.encode())
        with open(os.path.join(top, "alb", "northwind-alb_%sT14%02dZ.log.gz" % (DAY, part * 5)), "wb") as f:
            f.write(out.getvalue())
    for host in HOSTS:
        with open(os.path.join(top, "app", host + ".log"), "w") as f:
            f.write("\n".join(app_log(host)) + "\n")
    print(top)


if __name__ == "__main__":
    main(sys.argv[1:])
