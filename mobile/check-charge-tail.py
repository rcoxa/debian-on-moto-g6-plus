#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline end-of-charge check for Evert's Motorola kernel. Input is an anonymous CSV."""

import csv
import sys


FIELDS = "ms,charging,enabled,ua,uah,temp_decic,usb_present,healthy".split(",")


def check(rows):
    """Use only the uninterrupted charging interval before the gauge resets."""
    if len(rows) < 10 or any(len(row) != len(FIELDS) for row in rows):
        raise ValueError("incomplete data")
    if any(b[0] - a[0] not in range(1, 3001) for a, b in zip(rows, rows[1:])):
        raise ValueError("sample order or gap")
    for timestamp, charging, enabled, ua, uah, temp, usb, healthy in rows:
        if (timestamp < 0 or charging not in (0, 1) or enabled != charging or
                usb != 1 or healthy != 1 or not 120 <= temp < 375 or
                not 0 < uah < 5000000 or abs(ua) > 3000000):
            raise ValueError("unsupported observation")
    end = next((i for i, row in enumerate(rows) if row[1] == 0), len(rows))
    if end < 6 or len(rows) - end < 4:
        raise ValueError("need sustained charging followed by full")
    before, after = rows[:end], rows[end:]
    if any(row[3] >= 0 for row in before) or any(row[1] for row in after):
        raise ValueError("inconsistent charge phase")
    if any(row[3] < 0 for row in after[1:]):
        raise ValueError("current persisted after full")
    gain = before[-1][4] - before[0][4]
    integral = -sum((a[3] + b[3]) * (b[0] - a[0])
                    for a, b in zip(before, before[1:])) / 7200000
    if gain <= 0 or abs(integral - gain) > 0.04 * integral:
        raise ValueError("counter and current disagree")
    return before[-1][0] - before[0][0], gain, integral, after[0][0]


def main(stream):
    reader = csv.reader(stream)
    if next(reader, None) != FIELDS:
        raise ValueError("unexpected header")
    duration, gain, integrated, cutoff = check([list(map(int, row)) for row in reader])
    print(f"charging_ms={duration} counter_uah={gain} integrated_uah={integrated:.2f} full_ms={cutoff}")


if __name__ == "__main__":
    try:
        main(sys.stdin)
    except (ValueError, csv.Error):
        sys.exit("Inconclusive. Check the sampling interval, signs, state and units.")
