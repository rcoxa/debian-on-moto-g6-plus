#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check an anonymous 48-frame composition sample offline. Read only stdin."""

import csv
import re
import sys

FIELDS = (
    "seq,hit,pack_us,pack_cpu_us,issue_us,read_us,ref_us,ref_cpu_us,"
    "wait_us,wait_cpu_us,compare_us,copy_us,panel_us,status,ready_us"
).split(",")
COUNT = 48
BUDGET_US = 80000


def analyze(rows):
    if len(rows) != COUNT:
        raise ValueError("expected one complete sample")
    groups = {name: [] for name in ("pack", "gpu", "wait", "compare", "copy",
                                    "decision", "ready", "panel")}
    hits = 0
    for expected, row in enumerate(rows, 1):
        if len(row) != len(FIELDS) or any(type(n) is not int or not 0 <= n < 2000000 for n in row):
            raise ValueError("unexpected field")
        (seq, hit, pack, pack_cpu, issue, read, ref, ref_cpu, wait, wait_cpu,
         compare, copy, panel, status, ready) = row
        if seq != expected or status != 1 or hit not in (0, 1):
            raise ValueError("sequence or frame status")
        if (hit and (ref or ref_cpu)) or (not hit and not ref):
            raise ValueError("inconsistent reference")
        if not (pack > 0 and read > 0 and compare > 0 and copy > 0 and
                max(issue + read, ref) <= wait and 0 < ready <= panel):
            raise ValueError("incomplete timing")
        # Reference and GPU work can overlap. Both are inside wait.
        decision = ready - pack
        if not wait + compare + copy <= decision <= BUDGET_US:
            raise ValueError("inconsistent or late decision")
        hits += hit
        for name, value in zip(groups, (pack, issue + read, wait, compare, copy,
                                        decision, ready, panel)):
            groups[name].append(value)
    totals = {"frames": COUNT, "reference_hits": hits}
    for name, values in groups.items():
        totals[name + "_mean_us"] = round(sum(values) / COUNT)
        totals[name + "_max_us"] = max(values)
    return totals


def main():
    try:
        data = csv.reader(sys.stdin, strict=True)
        if next(data, None) != FIELDS:
            raise ValueError("unexpected header")
        rows = []
        for row in data:
            if (len(rows) >= COUNT or len(row) != len(FIELDS) or
                    not all(re.fullmatch(r"[0-9]{1,7}", x) for x in row)):
                raise ValueError("unexpected fields")
            rows.append(list(map(int, row)))
        result = analyze(rows)
    except (ValueError, csv.Error, OSError):
        sys.exit("Rejected incomplete, inconsistent or late sample.")
    for key, value in result.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
