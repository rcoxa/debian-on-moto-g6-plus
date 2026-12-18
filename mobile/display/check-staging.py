#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check aggregate timing for six texture layers without reading pixels."""

import csv
import re
import sys

FIELDS = "layer,acquire_us,compare_us,copy_us,release_us,frames,matches,copied_rows,scaled".split(",")
LAYERS = 6


def analyze(rows):
    if len(rows) != LAYERS:
        raise ValueError("incomplete scene")
    for layer, row in enumerate(rows, 1):
        if len(row) != len(FIELDS) or any(type(n) is not int or not 0 <= n < 2**32 for n in row):
            raise ValueError("invalid field")
        index, acquire, compare, copy, release, frames, hits, lines, scaled = row
        if index != layer or not 48 <= frames <= 1536 or frames != rows[0][5]:
            raise ValueError("inconsistent scene")
        if hits > frames or scaled > frames or not frames - hits <= lines <= (frames - hits) * 1440:
            raise ValueError("inconsistent counters")
        if (copy and not lines) or not (acquire + compare + copy + release):
            raise ValueError("inconsistent timing")
    a, b, c, d, samples, hits, lines, scaled = map(sum, zip(*(row[1:] for row in rows)))
    return dict(frames=frames, samples=samples, matches=hits, copied_rows=lines, scaled=scaled,
                acquire_mean_us=round(a / frames), compare_mean_us=round(b / frames),
                copy_mean_us=round(c / frames), release_mean_us=round(d / frames),
                layer_total_mean_us=round((a + b + c + d) / frames),
                compare_basis_points=round(10000 * b / (a + b + c + d)))


def main():
    try:
        if len(sys.argv) != 1:
            raise ValueError
        data = csv.reader(sys.stdin, strict=True)
        if next(data, None) != FIELDS:
            raise ValueError
        rows = []
        for row in data:
            if len(rows) == LAYERS or len(row) != len(FIELDS):
                raise ValueError
            if any(not re.fullmatch(r"0|[1-9][0-9]{0,9}", value) for value in row):
                raise ValueError
            rows.append(list(map(int, row)))
        result = analyze(rows)
    except (ValueError, csv.Error):
        print("Invalid texture timing sample", file=sys.stderr)
        return 1
    for name, value in result.items():
        print(f"{name}={value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
