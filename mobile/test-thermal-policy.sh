#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Offline decision table from the temporary two-core experiment.
# This script has no access to a charger, display controller or CPU settings.
set -euo pipefail
level() {
    # Input: previous level, hottest zone (mC), battery (tenths of a degree C).
    local prev=$1 peak=$2 cell=$3
    if (( peak >= 70000 || cell >= 430 || peak < 0 || cell < 0 )); then echo 3
    elif (( peak >= 62000 || cell >= 395 )); then echo 2
    elif (( prev == 2 && (peak >= 56000 || cell >= 375) )); then echo 2
    elif (( peak >= 55000 || cell >= 375 )); then echo 1
    elif (( prev >= 1 && (peak >= 50000 || cell >= 360) )); then echo 1
    else echo 0
    fi
}
if [[ $# == 1 && $1 == --self-test ]]; then
    cases=('0 43000 320 0' '0 54999 374 0' '0 55000 310 1' '0 50000 375 1'
        '1 50000 330 1' '1 49999 360 1' '1 49999 359 0' '1 62000 370 2'
        '0 40000 395 2' '2 55000 375 2' '2 56000 365 2' '2 55900 360 1'
        '2 44900 330 0' '1 70000 300 3' '0 40000 430 3' '0 31000 -1 3')
    for c in "${cases[@]}"; do
        read -r last hot t expected <<<"$c"
        [[ $(level "$last" "$hot" "$t") == "$expected" ]]
    done
    echo "thermal_cases=${#cases[@]}"
    exit 0
fi
echo 'Use --self-test to run the synthetic transitions.' >&2
exit 2
