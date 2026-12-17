#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline charge checks for Evert's Motorola kernel. Input is an anonymous CSV."""

import csv
import sys


FIELDS = "ms,charging,enabled,ua,uah,temp_decic,usb_present,healthy".split(",")


def validate(rows):
    if len(rows) < 10 or any(len(row) != len(FIELDS) for row in rows):
        raise ValueError("incomplete data")
    if any(b[0] - a[0] not in range(1, 3001) for a, b in zip(rows, rows[1:])):
        raise ValueError("sample order or gap")
    for timestamp, charging, enabled, ua, uah, temp, usb, healthy in rows:
        if (timestamp < 0 or charging not in (0, 1) or enabled != charging or
                usb != 1 or healthy != 1 or not 120 <= temp < 375 or
                not 0 < uah < 5000000 or abs(ua) > 3000000):
            raise ValueError("unsupported observation")


def gain_during(rows):
    gain = rows[-1][4] - rows[0][4]
    integral = -sum((a[3] + b[3]) * (b[0] - a[0])
                    for a, b in zip(rows, rows[1:])) / 7200000
    if gain <= 0 or abs(integral - gain) > 0.04 * integral:
        raise ValueError("counter and current disagree")
    return rows[-1][0] - rows[0][0], gain, integral


def check_interval(rows):
    """Check one already selected interval of steady charging on this board."""
    validate(rows)
    if rows[-1][0] - rows[0][0] < 60000:
        raise ValueError("interval too short")
    if any(not row[1] or row[3] >= 0 for row in rows):
        raise ValueError("expected continuous charging")
    if any(a[4] > b[4] for a, b in zip(rows, rows[1:])):
        raise ValueError("counter stepped backwards")
    return gain_during(rows)


def check_net(rows):
    """Include transient loads while the charger stays enabled throughout."""
    validate(rows)
    if rows[-1][0] - rows[0][0] < 60000 or not all(row[1] for row in rows):
        raise ValueError("need one minute with charging enabled throughout")
    drops = 0
    for a, b in zip(rows, rows[1:]):
        delta = b[4] - a[4]
        # Same 3 A magnitude bound as validate(), plus one unit of rounding.
        if abs(delta) > 3000000 * (b[0] - a[0]) / 3600000 + 1:
            raise ValueError("counter jump")
        drops += int(delta < 0)
    duration, gain, integrated = gain_during(rows)
    return duration, gain, integrated, sum(row[3] > 0 for row in rows), drops


def check(rows):
    """Use only the uninterrupted charging interval before the gauge resets."""
    validate(rows)
    end = next((i for i, row in enumerate(rows) if row[1] == 0), len(rows))
    if end < 6 or len(rows) - end < 4:
        raise ValueError("need sustained charging followed by full")
    before, after = rows[:end], rows[end:]
    if any(row[3] >= 0 for row in before) or any(row[1] for row in after):
        raise ValueError("inconsistent charge phase")
    if any(row[3] < 0 for row in after[1:]):
        raise ValueError("current persisted after full")
    return *gain_during(before), after[0][0]


def main(stream, interval=False, net=False):
    reader = csv.reader(stream)
    if next(reader, None) != FIELDS:
        raise ValueError("unexpected header")
    rows = [list(map(int, row)) for row in reader]
    if net:
        duration, gain, integrated, discharging, drops = check_net(rows)
        print(f"window_ms={duration} counter_uah={gain} integrated_uah={integrated:.2f} "
              f"discharge_samples={discharging} counter_drops={drops}")
        return
    if interval:
        duration, gain, integrated = check_interval(rows)
        print(f"charging_ms={duration} counter_uah={gain} integrated_uah={integrated:.2f}")
        return
    duration, gain, integrated, cutoff = check(rows)
    print(f"charging_ms={duration} counter_uah={gain} integrated_uah={integrated:.2f} full_ms={cutoff}")


if __name__ == "__main__":
    try:
        if sys.argv[1:] not in ([], ["--interval"], ["--net"]):
            sys.exit("Usage: check-charge-tail.py [--interval | --net] < samples.csv")
        main(sys.stdin, interval=sys.argv[1:] == ["--interval"], net=sys.argv[1:] == ["--net"])
    except (ValueError, csv.Error):
        sys.exit("Inconclusive. Check the sampling interval, signs, state and units.")
