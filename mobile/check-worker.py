#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Summarize 60 complete one-second intervals from the pinned Evert worker."""

import csv
import itertools
import re
import sys


FIELDS = ["second", "active_mhz", "cpu_ms", "batches"]
COUNT = 60
STOCK_MHZ = 2208


def analyze(rows):
    if len(rows) != COUNT:
        raise ValueError("expected a full minute")
    for i, row in enumerate(rows, 1):
        if len(row) != len(FIELDS) or any(type(v) is not int for v in row):
            raise ValueError("invalid field")
        second, mhz, cpu_ms, batches = row
        # A scheduled interval may finish just past the nominal boundary.
        if not (second == i and 150 <= mhz <= 2250 and
                90 <= cpu_ms <= 1100 and 0 < batches < 100000):
            raise ValueError("invalid interval")
    rates = [r[1] for r in rows]
    work = [r[3] for r in rows]
    streak = max((len(list(group)) for value, group in itertools.groupby(rates)
                  if value == STOCK_MHZ), default=0)
    return {
        "mean_active_mhz": round(sum(rates) / COUNT),
        "peak_active_mhz": max(rates),
        "longest_2208_run": streak,
        "total_cpu_ms": sum(r[2] for r in rows),
        "total_batches": sum(work),
        "slowest_10s_batches": min(sum(work[i:i+10]) for i in range(COUNT - 9)),
        "last_40s_batches": sum(work[-40:]),
    }


def main():
    try:
        reader = csv.reader(sys.stdin, strict=True)
        if next(reader, None) != FIELDS:
            raise ValueError("invalid header")
        rows = []
        for fields in reader:
            if (len(rows) >= COUNT or len(fields) != len(FIELDS) or
                    not all(re.fullmatch(r"[0-9]{1,5}", x) for x in fields)):
                raise ValueError("unexpected fields")
            rows.append(list(map(int, fields)))
        result = analyze(rows)
    except (ValueError, csv.Error, OSError):
        sys.exit("Rejected incomplete or inconsistent CPU sample.")
    for key, value in result.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
