#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compare an anonymous Evert USB input trace with a 500 mA ceiling, offline."""

import csv
import re
import sys

FIELDS = "ms,request_ua,settled_ua,measured_ua".split(",")
CEILING = 500000


def analyze(rows):
    if len(rows) < 2 or any(len(r) != len(FIELDS) for r in rows):
        raise ValueError("incomplete recording")
    if any(not 0 < b[0] - a[0] <= 3000 for a, b in zip(rows, rows[1:])):
        raise ValueError("gap or invalid sample order")
    first = None
    request = None
    for i, (ms, vote, settled, measured) in enumerate(rows):
        if (ms < 0 or not 0 < settled <= 3000000 or not 0 <= measured <= 3000000
                or vote not in (0, 400000, 500000)):
            raise ValueError("unsupported observation")
        if first is None and vote:
            first, request = i, vote
        if first is not None and request != vote:
            raise ValueError("request changed or disappeared")
    if first is None or rows[-1][0] - rows[first][0] < 60000:
        raise ValueError("need one minute under a single request")
    active = rows[first:]
    return {
        "samples": len(rows),
        "requested_ua": request,
        "peak_ua": max(r[3] for r in rows),
        "peak_after_request_ua": max(r[3] for r in active),
        "before_above_500ma": sum(r[3] > CEILING for r in rows[:first]),
        "after_above_500ma": sum(r[3] > CEILING for r in active),
        "settled_above_500ma": sum(r[2] > CEILING for r in rows),
        "settled_above_request": sum(r[2] > request for r in active),
    }


def main():
    reader = csv.reader(sys.stdin, strict=True)
    try:
        if next(reader, None) != FIELDS:
            raise ValueError("unexpected header")
        rows = []
        for row in reader:
            if len(row) != 4 or not all(re.fullmatch("[0-9]{1,9}", v) for v in row):
                raise ValueError("expected four unsigned integers")
            rows.append(list(map(int, row)))
        summary = analyze(rows)
    except (ValueError, csv.Error):
        print("Invalid USB recording", file=sys.stderr)
        return 2
    for key, value in summary.items():
        print(key, value)
    return int(any(summary[k] for k in ("before_above_500ma", "after_above_500ma",
                                       "settled_above_500ma", "settled_above_request")))


if __name__ == "__main__":
    sys.exit(main())
