#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Host-only smoke test. Build a DTB and two ARM64 objects in a temporary copy.
set -euo pipefail
export LC_ALL=C
umask 077

fail() { printf 'evert: %s\n' "$*" >&2; exit 1; }
[[ $# == 1 || $# == 2 ]] || fail 'Usage: bash kernel/check-build.sh KERNEL_CHECKOUT_OR_TAR_GZ [NEW_OUTPUT_DIR]'
[[ $EUID != 0 ]] || fail 'Use an unprivileged account for this build.'
[[ ${JOBS:-4} =~ ^[1-9][0-9]*$ ]] || fail 'JOBS must be a positive integer.'
if [[ $# == 2 ]]; then
    [[ -n $2 && ! -e $2 && ! -L $2 ]] || fail 'Choose a new output directory.'
fi
export KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=evert KBUILD_BUILD_TIMESTAMP='1970-01-01 00:00:00 UTC'
kernel=$(realpath -e -- "$1")
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
rev=0118400a8373373d698f86f4a123f190d423a7ca
archive_sha=b7f3dffed22bff1a801d38901c61bc8943d6e5a6564ff299a7df97ef839fed6e
if [[ -f $kernel ]]; then
    [[ $(sha256sum < "$kernel" | cut -d' ' -f1) == "$archive_sha" ]] || fail 'Kernel archive SHA-256 mismatch.'
elif [[ -e $kernel/.git ]]; then
    [[ $(git -C "$kernel" rev-parse HEAD) == "$rev" ]] || fail "Expected Linux commit $rev"
    [[ -z $(git -C "$kernel" status --porcelain --untracked-files=normal) ]] || fail 'Use a clean checkout.'
else
    fail 'Expected a pinned Git checkout or a verified source archive.'
fi
[[ ! -e $kernel/.config ]] || fail 'Use an unconfigured source tree.'
export ARCH=arm64 CROSS_COMPILE=${CROSS_COMPILE:-aarch64-linux-gnu-}
for tool in python3 make fdtget "${CROSS_COMPILE}gcc" "${CROSS_COMPILE}readelf" flex bison bc gcc; do
    command -v "$tool" >/dev/null || fail "Missing $tool"
done
tmp=$(realpath -e -- "${TMPDIR:-/tmp}")
[[ $tmp/ != "$kernel/"* ]] || fail 'TMPDIR must be outside the Linux source tree.'
job=$(mktemp -d "$tmp/evert-build.XXXXXXXX")
trap 'rm -rf -- "$job"' EXIT
src=$job/linux
out=$job/obj
mkdir "$src" "$out"
if [[ -f $kernel ]]; then
    tar -xzf "$kernel" --strip-components=1 --no-same-owner -C "$src"
else
    git -C "$kernel" archive "$rev" | tar -xf - -C "$src"
fi
board=sdm630-motorola-evert
qcom=$src/arch/arm64/boot/dts/qcom
python3 -B "$here/install-evert-tianma-panel.py" "$src"
python3 -B "$here/import-evert-lcdb.py" "$src"
cp "$here/$board.dts" "$qcom/"
for part in lcdb panel touch gpu wlan sdhc2; do
    filename=$board-$part-probe.dtsi
    cp "$here/$filename" "$qcom/"
    printf '\n#include "%s"\n' "$filename" >> "$qcom/$board.dts"
done
printf '\ndtb-$(CONFIG_ARCH_QCOM) += %s.dtb\n' "$board" >> "$qcom/Makefile"
build=(make -s -C "$src" O="$out" -j"${JOBS:-4}")
"${build[@]}" defconfig
"$src/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" \
    "$here/boot.config" "$here/panel-probe.config" "$here/touch-probe.config" \
    "$here/gpu-probe.config" "$here/wlan-probe.config" >"$job/config.log"
"$src/scripts/config" --file "$out/.config" --enable REGULATOR_EVERT_PM660L_LCDB
"${build[@]}" olddefconfig
for name in ARCH_QCOM DRM_PANEL_MOTOROLA_EVERT_TIANMA REGULATOR_EVERT_PM660L_LCDB TOUCHSCREEN_GOODIX ATH10K_SNOC; do
    grep -Fxq "CONFIG_$name=y" "$out/.config" || fail "Missing CONFIG_$name"
done
panel=drivers/gpu/drm/panel/panel-motorola-evert-tianma.o
bias=drivers/regulator/evert-pm660l-lcdb.o
"${build[@]}" "qcom/$board.dtb" "$panel" "$bias"
blob=$out/arch/arm64/boot/dts/qcom/$board.dtb
[[ $(fdtget "$blob" / compatible) == 'motorola,evert qcom,sdm630' ]] || fail 'Unexpected compatible'
for object in "$panel" "$bias"; do
    "${CROSS_COMPILE}readelf" -h "$out/$object" | grep -Eq 'Machine: +AArch64' || fail "Invalid $object"
done
printf 'Board: %s\n' "$(fdtget "$blob" / model)"
printf 'OK: device tree, Tianma HX8399 panel and PM660L display bias objects.\n'
if [[ $# == 2 ]]; then
    mkdir -- "$2"
    cp -- "$blob" "$out/$panel" "$out/$bias" "$2/"
    (cd -- "$2" && sha256sum -- *.dtb *.o > SHA256SUMS && sha256sum -c SHA256SUMS)
    printf 'Saved three development files and their checksums. Keep these files local.\n'
fi
