#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Host-only build. Apply the audio and sensor changes to a disposable tree.
set -euo pipefail
umask 077
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- LC_ALL=C
[[ $EUID != 0 && $# == 1 ]] || { echo 'Run as a normal user with the pinned Linux tarball.' >&2; exit 2; }
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
archive=$(realpath -e -- "$1")
expected=$(sed -n 's/^archive_sha=//p' "$here/check-build.sh")
[[ $expected =~ ^[0-9a-f]{64}$ && -f $archive && $(sha256sum < "$archive" | cut -d' ' -f1) == "$expected" ]] ||
    { echo 'Unrecognized Linux archive.' >&2; exit 2; }
work=$(mktemp -d "${TMPDIR:-/tmp}/evert-drivers.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
cp -- "$here/import-evert-slim-ngd-teardown.py" "$here/import-evert-sns-layout.py" "$here/peripheral-compile.config" .
cp -- "$here/import-evert-smgr-accel.py" "$here/import-evert-slim2-playback.py" .
export KBUILD_BUILD_USER=builder KBUILD_BUILD_HOST=evert
mkdir source objects
cp -- "$here/import-evert-pm660-input.py" "$here/evert-pm660-input.inc" .
cp -- "$here/evert-live.inc" "$here/evert-decisions.inc" .
python3 -B import-evert-pm660-input.py --test-source | cc -std=c11 -O2 -Wall -Wextra -Werror -x c - -o check-input
./check-input
tar --strip-components=1 --no-same-owner -xzf "$archive" -C source
gauge=source/drivers/power/supply/pmi8998_fg.c
python3 -B import-evert-pm660-input.py --live "$gauge" review-gauge.c
cp -- review-gauge.c "$gauge"
cp -- evert-live.inc evert-decisions.inc source/drivers/power/supply/
printf '%s\n' 0118400a8373373d698f86f4a123f190d423a7ca >source/.evert-commit
python3 -B import-evert-slim-ngd-teardown.py source --manager-remove --check > audio-patch.log
python3 -B import-evert-slim-ngd-teardown.py source --manager-remove >> audio-patch.log
python3 -B import-evert-slim2-playback.py source >> audio-patch.log
registry=source/drivers/soc/qcom/qcom_sns_reg.c
python3 -B import-evert-sns-layout.py "$registry" --output review-registry.c
cp -- review-registry.c "$registry"
python3 -B import-evert-smgr-accel.py source review-iio
cp -- review-iio/qcom_smgr.c source/drivers/iio/common/qcom_smgr/
cp -- review-iio/qcom_smgr_accel.c source/drivers/iio/accel/
src=$PWD/source
out=$PWD/objects
build=(make -s -C "$src" O="$out" -j4)
"${build[@]}" defconfig
"$src/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" peripheral-compile.config > merge.log
"${build[@]}" olddefconfig
grep -E '^CONFIG_[A-Z0-9_]+=y$' peripheral-compile.config | while read -r option;do
    grep -qxF "$option" "$out/.config" || { echo "missing $option"; exit 2; }
done
targets=(
  drivers/power/supply/pmi8998_fg.o
  drivers/slimbus/stream.o drivers/slimbus/qcom-ngd-ctrl.o sound/soc/qcom/qdsp6/q6afe.o
  drivers/media/platform/qcom/camss/ drivers/media/i2c/ov5675.o
  drivers/bluetooth/ net/bluetooth/
  drivers/iio/common/qcom_smgr/ drivers/iio/accel/qcom_smgr_accel.o
  drivers/iio/gyro/qcom_smgr_gyro.o drivers/iio/magnetometer/qcom_smgr_mag.o
  drivers/iio/proximity/qcom_smgr_prox.o drivers/soc/qcom/qcom_sns_reg.o
  sound/soc/codecs/cs35l35.o sound/soc/codecs/cs47l35.o
)
"${build[@]}" "${targets[@]}" >compile.log 2>&1 || { tail -n 16 compile.log >&2; exit 1; }
objects=(
  drivers/power/supply/pmi8998_fg.o
  drivers/slimbus/stream.o drivers/slimbus/qcom-ngd-ctrl.o sound/soc/qcom/qdsp6/q6afe.o
  drivers/media/platform/qcom/camss/camss.o drivers/media/i2c/ov5675.o
  drivers/bluetooth/hci_qca.o drivers/bluetooth/btqca.o net/bluetooth/hci_core.o
  drivers/iio/common/qcom_smgr/qcom_smgr.o drivers/iio/accel/qcom_smgr_accel.o
  drivers/iio/gyro/qcom_smgr_gyro.o drivers/iio/magnetometer/qcom_smgr_mag.o
  drivers/iio/proximity/qcom_smgr_prox.o drivers/soc/qcom/qcom_sns_reg.o
  sound/soc/codecs/cs35l35.o sound/soc/codecs/cs47l35.o
)
cd "$out"
grep -aFq 'evert-ngd: remove commit' drivers/slimbus/qcom-ngd-ctrl.o
grep -aFq 'evert-sns-v1 id=' drivers/soc/qcom/qcom_sns_reg.o
grep -qx '# CONFIG_CHARGER_QCOM_SMB2 is not set' .config
grep -aFq 'estimate_khz=' drivers/power/supply/pmi8998_fg.o
grep -aFq 'evert_observation_show' drivers/power/supply/pmi8998_fg.o
for object in "${objects[@]}"; do
    "${CROSS_COMPILE}readelf" -h "$object" | grep -Eq 'Machine: +AArch64'
    echo "AArch64 $object"
done
sha256sum -- "${objects[@]}" > ../objects.sha256
sha256sum -c ../objects.sha256 >/dev/null
echo 'ARM64 object validation passed.'
