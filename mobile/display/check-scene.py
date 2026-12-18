#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check a 48-frame sample or a longer anonymous composition trace offline."""

import argparse
import csv
import re
import sys

FIELDS = (
    "seq,hit,pack_us,pack_cpu_us,issue_us,read_us,ref_us,ref_cpu_us,"
    "wait_us,wait_cpu_us,compare_us,copy_us,panel_us,status,ready_us"
).split(",")
STREAM_FIELDS = FIELDS + ["elapsed_ms"]
COUNT = 48
MAX_FRAMES = 1536
BUDGET_US = 80000


def analyze(rows, *, stream=False):
    if stream:
        if not COUNT < len(rows) <= MAX_FRAMES:
            raise ValueError("unexpected stream length")
        if any(len(row) != len(STREAM_FIELDS) or type(row[-1]) is not int for row in rows):
            raise ValueError("unexpected stream fields")
        stamps = [row[-1] for row in rows]
        gaps = [b - a for a, b in zip(stamps, stamps[1:])]
        if stamps[0] != 0 or not 60000 <= stamps[-1] < 2000000 or min(gaps) < 1 or max(gaps) >= 1250:
            raise ValueError("invalid presentation timeline")
        rows = [row[:-1] for row in rows]
    elif len(rows) != COUNT:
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
    totals = {"frames": len(rows), "reference_hits": hits}
    if stream:
        # Count later acknowledgements in (t, t + 10 s] at every frame.
        # Skip the partial windows at the end. The right edge only advances.
        right = 0
        slowest = len(stamps)
        for left, start in enumerate(stamps):
            if start + 10000 > stamps[-1]:
                break
            while right + 1 < len(stamps) and stamps[right + 1] <= start + 10000:
                right += 1
            slowest = min(slowest, right - left)
        totals.update(elapsed_ms=stamps[-1], max_gap_ms=max(gaps),
                      max_gap_after_seq=gaps.index(max(gaps)) + 1,
                      gap_p95_ms=sorted(gaps)[(95 * len(gaps) - 1) // 100],
                      min_frames_10s=slowest,
                      rate_millihz=round(1000000 * len(gaps) / stamps[-1]))
    for name, values in groups.items():
        totals[name + "_mean_us"] = round(sum(values) / len(rows))
        if stream:
            totals[name + "_p95_us"] = sorted(values)[(95 * len(values) - 1) // 100]
        totals[name + "_max_us"] = max(values)
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stream", action="store_true", help="require a continuous minute of acknowledgements")
    stream = parser.parse_args().stream
    fields = STREAM_FIELDS if stream else FIELDS
    limit = MAX_FRAMES if stream else COUNT
    try:
        data = csv.reader(sys.stdin, strict=True)
        if next(data, None) != fields:
            raise ValueError("unexpected header")
        rows = []
        for row in data:
            if (len(rows) >= limit or len(row) != len(fields) or
                    not all(re.fullmatch(r"[0-9]{1,7}", x) for x in row)):
                raise ValueError("unexpected fields")
            rows.append(list(map(int, row)))
        result = analyze(rows, stream=stream)
    except (ValueError, csv.Error, OSError):
        sys.exit("Rejected incomplete, inconsistent or late sample.")
    for key, value in result.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
