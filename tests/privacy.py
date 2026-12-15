#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Inspect Git blobs, paths and commit headers. Do not print matched content."""

import argparse
import hashlib
import ipaddress
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 1024 * 1024
# Public upstream revisions, public source archive and tracked package list.
# No private artifact digest is permitted, including in test fixtures.
PUBLIC_DIGESTS = {
    "0118400a8373373d698f86f4a123f190d423a7ca",
    "608a227567373f0274617e8829398fb0c1f1c1a5",
    "b7f3dffed22bff1a801d38901c61bc8943d6e5a6564ff299a7df97ef839fed6e",
    "cde45cac486080839d7e7e0aeb5b71e7f4904f1d640b3d60808a222c945a959d",
}
DIGEST = re.compile(r"(?i)(?<![a-f0-9])[a-f0-9]{12,}(?![a-f0-9])")
RULES = {
    "device identifier": r"(?<![\w])(?:\d{14,16}|\d{18,22})(?![\w])",
    "hardware address": r"(?<![0-9a-f])(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}(?![0-9a-f])"
                        r"|\b[0-9a-f]{4}(?:\.[0-9a-f]{4}){2}\b",
    "unique identifier": r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b",
    "account path": r"(?:[a-z]:[\\/](?:users|documents and settings)[\\/]|/(?:home|Users)/)[^/\s$<>]+",
    "credentials in URL": r"\b[a-z][a-z0-9+.-]*://[^\s/]+@",
    "private material": r"-----BEGIN [^-\n]*PRIVATE KEY-----|(?:ssh-ed25519|ssh-rsa)\s+[a-z0-9+/]{24,}"
                        r"|(?:github_pat_|gh[pousr]_)[a-z0-9_]{18,}"
                        r"|\b(?:authorization\s*:\s*(?:basic|bearer))\s+\S{8,}",
    "sensitive field": r"""(?<![\w-])(?:user(?:name)?|password|passwd|passphrase|psk|pwd|ssid|bssid|"""
                       r"""serial(?:no|number)?|imei\d*|imsi|iccid|mac(?:addr(?:ess)?)?|"""
                       r"""(?:api|access|secret)[_-]?key|(?:[a-z0-9]+[_-])*token)["'\]]{0,2}\s*[:=]\s*\S""",
    "ADB device list": r"(?m)^[a-z0-9_-]{6,}\s+(?:device|fastboot|unauthorized|offline)(?:\s|$)",
}
SENSITIVE_PATH = re.compile(
    r"(?i)(^|/)(?:\.env(?:\..*)?|private|\.ssh|credentials?|secrets?|dump(?:-root)?|"
    r"backups?|userdata|firmware|persist|logs?|out|known_hosts|authorized_keys|id_ed25519|id_rsa)(?:/|$)"
    r"|\.(?:private|pem|key|pub|p12|pfx|ppk|log|img|bin|zip|ovpn|nmconnection|squashfs|cpio|ext4|dtb|tar|gz)$"
)
EMAIL = re.compile(r"(?i)(?<![\w.+-])[\w.+-]+@[\w.-]+(?:\.[a-z]{2,}|localhost)\b")
PUBLIC_CONTACTS = {"dri-devel@lists.freedesktop.org", "evert@localhost"}
IP_CANDIDATE = re.compile(
    r"(?i)(?<![\w.])(?:\d{1,3}(?:\.\d{1,3}){3}|(?:[a-f0-9]{0,4}:){2,7}[a-f0-9]{0,4})(?![\w.])"
)


def findings(text):
    hits = set()
    if any(d.lower() not in PUBLIC_DIGESTS for d in DIGEST.findall(text)):
        hits.add("unreviewed digest or identifier")
    for name, pattern in RULES.items():
        if re.search(pattern, text, re.IGNORECASE):
            hits.add(name)
    if any(address not in PUBLIC_CONTACTS for address in EMAIL.findall(text)):
        hits.add("email address")
    for value in IP_CANDIDATE.findall(text):
        try:
            addr = ipaddress.ip_address(value)
        except ValueError:
            continue
        if not addr.is_unspecified:
            hits.add("network address")
    return hits


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL)


def entries(revision):
    if revision is None:
        raw = git("ls-files", "--stage", "-z")
    else:
        raw = git("ls-tree", "-r", "-z", revision)
    for item in raw.split(b"\0"):
        if not item:
            continue
        meta, path = item.split(b"\t", 1)
        a, b, c = meta.decode("ascii").split()
        yield a, (b if revision is None else c), path.decode("utf-8")


def audit(ref):
    problems = set()
    seen = set()
    commits = [None]
    if ref is not None:
        tip = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
        commits = git("rev-list", tip).decode().splitlines()
    for commit in commits:
        if commit:
            # Exclude only structural Git IDs in the headers, never message lines.
            headers, message = git("cat-file", "commit", commit).decode().split("\n\n", 1)
            body = "\n".join(l for l in headers.splitlines()
                             if not re.fullmatch(r"(?:tree|parent) [a-f0-9]{40,64}", l))
            body += "\n" + message
            for kind in findings(body):
                problems.add(("commit", kind))
        for mode, oid, name in entries(commit):
            label = "file"
            if mode not in ("100644", "100755") or SENSITIVE_PATH.search(name) or findings(name):
                problems.add((label, "sensitive path or special entry"))
            if oid in seen:
                continue
            seen.add(oid)
            if int(git("cat-file", "-s", oid)) > MAX_BYTES:
                problems.add((label, "large file requires review"))
                continue
            data = git("cat-file", "blob", oid)
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                problems.add((label, "non-text data"))
                continue
            if b"\0" in data:
                problems.add((label, "binary data"))
            # Resolve version number collisions only for this exact inventory.
            hits = findings(text)
            if name == "mobile/packages-2026-12-15.tsv" and hashlib.sha256(data).hexdigest() == (
                    "cde45cac486080839d7e7e0aeb5b71e7f4904f1d640b3d60808a222c945a959d"):
                hits.discard("network address")
            for kind in hits:
                problems.add((label, kind))
    for label, reason in sorted(problems):
        print(f"Review {label} ({reason})", file=sys.stderr)
    print(f"Checked {len(seen)} unique files across {len(commits)} snapshots. Findings: {len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--history", metavar="REF")
    mode.add_argument("--staged", action="store_true")
    try:
        sys.exit(audit(parser.parse_args().history))
    except (OSError, UnicodeError, ValueError, subprocess.CalledProcessError):
        sys.exit("Audit incomplete. Check the Git checkout and file formats.")
