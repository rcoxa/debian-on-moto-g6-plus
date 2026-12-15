#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Compile the public subset on Linux. No USB access or system changes.
set -euo pipefail
umask 077
fail() { printf 'evert: %s\n' "$*" >&2; exit 1; }
[[ $# -le 1 ]] || fail 'Usage: bash build.sh [LINUX_ARCHIVE_OR_CHECKOUT]'
[[ $EUID != 0 ]] || fail 'Use a normal Linux account. See docs/build.md.'
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
checker="$here/kernel/check-build.sh"
for cmd in bash python3 curl sha256sum tar make gcc flex bison bc fdtget "${CROSS_COMPILE:-aarch64-linux-gnu-}gcc"; do
    command -v "$cmd" >/dev/null || fail "Missing $cmd. Install the dependencies in docs/build.md."
done
printf '[1/3] Checking the public project files.\n'
python3 -B "$here/tests/check.py"
python3 -B "$here/tests/test_privacy.py"
source_path=${1:-}
if [[ -z $source_path ]]; then
    rev=$(sed -n 's/^rev=//p' "$checker")
    [[ $rev =~ ^[0-9a-f]{40}$ ]] || fail 'Invalid Linux revision.'
    scratch=$(mktemp -d "${TMPDIR:-/tmp}/evert-download.XXXXXXXX")
    trap 'rm -rf -- "$scratch"' EXIT
    source_path="$scratch/linux.tar.gz"
    printf '[2/3] Downloading the pinned community kernel source over HTTPS.\n'
    curl --proto '=https' --proto-redir '=https' --fail --location --silent --show-error \
        --connect-timeout 30 --max-time 1800 --retry 2 \
        "https://codeload.github.com/sdm660-mainline/linux/tar.gz/$rev" -o "$source_path"
else
    printf '[2/3] Using the supplied local Linux source.\n'
fi
args=("$source_path")
if [[ -n ${EVERT_OUT:-} ]]; then args+=("$EVERT_OUT"); fi
printf '[3/3] Verifying the source, then compiling three ARM64 targets.\n'
bash "$checker" "${args[@]}"
