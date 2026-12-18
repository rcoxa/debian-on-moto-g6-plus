#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Summarize 60 complete one-second intervals from the pinned Evert worker."""

import csv
import itertools
import re
import sys


FIELDS = ["second", "active_mhz", "cpu_ms", "batches"]
PAIRED_FIELDS = FIELDS + ["frames"]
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


def paired(rows):
    """Keep frame and CPU counts together when comparing ten-second windows."""
    if len(rows) != COUNT or any(len(row) != len(PAIRED_FIELDS) for row in rows):
        raise ValueError("expected a full paired minute")
    frames = [r[4] for r in rows]
    if any(type(v) is not int or not 0 <= v <= 120 for v in frames):
        raise ValueError("invalid frame count")
    if not 1 <= sum(frames) <= 1536:
        raise ValueError("outside the scene capacity")
    totals = analyze([r[:4] for r in rows])
    windows = [(sum(frames[i:i+10]), sum(r[3] for r in rows[i:i+10]), i+1)
               for i in range(COUNT - 9)]
    # Use the first occurrence of each minimum. The other count must
    # describe that very same window, even when its minimum lies elsewhere.
    low_frames = min(windows, key=lambda w: w[0])
    low_work = min(windows, key=lambda w: w[1])
    totals.update(total_frames=sum(frames), last_40s_frames=sum(frames[-40:]),
                  zero_frame_seconds=frames.count(0),
                  slowest_10s_frames=low_frames[0], batches_in_slowest_frame_window=low_frames[1],
                  slowest_frame_window_start=low_frames[2],
                  frames_in_slowest_cpu_window=low_work[0], slowest_cpu_window_start=low_work[2])
    return totals


def main():
    with_frames = sys.argv[1:] == ["--paired"]
    header = PAIRED_FIELDS if with_frames else FIELDS
    try:
        if sys.argv[1:] and not with_frames:
            raise ValueError("unexpected option")
        reader = csv.reader(sys.stdin, strict=True)
        if next(reader, None) != header:
            raise ValueError("invalid header")
        rows = []
        for fields in reader:
            if (len(rows) >= COUNT or len(fields) != len(header) or
                    not all(re.fullmatch(r"[0-9]{1,5}", x) for x in fields)):
                raise ValueError("unexpected fields")
            rows.append(list(map(int, fields)))
        result = paired(rows) if with_frames else analyze(rows)
    except (ValueError, csv.Error, OSError):
        sys.exit("Rejected incomplete or inconsistent CPU sample.")
    for key, value in result.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
