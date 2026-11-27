#!/usr/bin/env python3
"""Write this month's WAN usage from OPNsense's vnStat plugin as JSON.

Usage: opnsense-wan-usage.py <config.json>
The config names the OPNsense URL, the env file and variable names holding
the API key and secret, the cap (decimal TB, 0 for none) and the output path.
Prints nothing on success; the output is replaced atomically.
"""
import base64
import json
import os
import re
import ssl
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone

UNITS = {"B": 1, "KiB": 2**10, "MiB": 2**20, "GiB": 2**30, "TiB": 2**40, "PiB": 2**50}
AMOUNT = r"([\d.]+)\s+(B|KiB|MiB|GiB|TiB|PiB)"
ROW = re.compile(r"^\s*(\S.*?)\s+" + AMOUNT + r"\s*\|\s*" + AMOUNT + r"\s*\|\s*" + AMOUNT)


def load_env(path):
    env = {}
    with open(path) as f:
        for line in f:
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", line.rstrip("\n"))
            if m:
                v = m.group(2).strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
                    v = v[1:-1]
                env[m.group(1)] = v
    return env


def to_bytes(n, unit):
    return int(float(n) * UNITS[unit])


def parse(text):
    """Return (current month row, estimated row or None) as dicts of bytes."""
    rows = []
    for line in text.splitlines():
        m = ROW.match(line)
        if m:
            label = m.group(1).strip()
            rows.append({
                "label": label,
                "rx": to_bytes(m.group(2), m.group(3)),
                "tx": to_bytes(m.group(4), m.group(5)),
                "total": to_bytes(m.group(6), m.group(7)),
            })
    months = [r for r in rows if r["label"] != "estimated"]
    est = next((r for r in rows if r["label"] == "estimated"), None)
    if not months:
        raise ValueError("no month rows in vnStat output")
    return months[-1], est


def tib(b):
    return f"{b / 2**40:.2f} TiB"


def main():
    cfg = json.load(open(sys.argv[1]))
    env = load_env(cfg["env_file"])
    auth = base64.b64encode(
        f"{env[cfg['key_var']]}:{env[cfg['secret_var']]}".encode()).decode()
    req = urllib.request.Request(
        cfg["url"].rstrip("/") + "/api/vnstat/service/monthly",
        headers={"Authorization": "Basic " + auth})
    ctx = None if cfg["validate_certs"] else ssl._create_unverified_context()
    with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
        text = json.load(r)["response"]
    cur, est = parse(text)

    out = {
        "month": cur["label"],
        "rx_bytes": cur["rx"],
        "tx_bytes": cur["tx"],
        "total_bytes": cur["total"],
        "total": tib(cur["total"]),
        "estimated_bytes": est["total"] if est else None,
        "estimated": tib(est["total"]) if est else None,
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    cap = int(float(cfg["cap_tb"]) * 10**12)
    if cap:
        out["cap_bytes"] = cap
        out["cap"] = tib(cap)
        out["used_pct"] = f"{100 * cur['total'] / cap:.0f}%"
        if est:
            out["estimated_pct"] = f"{100 * est['total'] / cap:.0f}%"

    d = os.path.dirname(cfg["output"])
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".wan-usage.")
    with os.fdopen(fd, "w") as f:
        json.dump(out, f, indent=2)
    os.chmod(tmp, 0o644)
    os.replace(tmp, cfg["output"])


if __name__ == "__main__":
    main()
