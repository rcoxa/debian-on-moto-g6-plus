# Licensing and provenance

The original code, scripts, documentation and configuration in this repository are licensed under the [GNU General Public License, version 2 only](LICENSE) (`GPL-2.0-only`).

Existing file-specific terms and copyright notices take precedence. The device tree and driver files retain their original SPDX identifiers. The display binding offers `GPL-2.0-only OR BSD-2-Clause`. See the [Linux kernel licensing rules](https://docs.kernel.org/process/license-rules.html).

- The board description draws on Motorola's Evert PVT1 device tree and the running hardware description. It targets the [SDM660 community Linux tree](https://github.com/sdm660-mainline/linux/commit/0118400a8373373d698f86f4a123f190d423a7ca).
- The Tianma driver credits the original panel timing and command data in `dsi-panel-mot-tianma-593-1080p-vid-common.dtsi`. The [Motorola kernel tree](https://github.com/LineageOS/android_kernel_motorola_msm8998) is a reference for downstream hardware support.
- Debian packages are identified by name and version. The package binaries, firmware, calibration data and device-specific credentials are excluded.

The optional [diagnostic calculations](kernel/evert-decisions.inc) adapt parts of the [interactive governor](https://github.com/LineageOS/android_kernel_motorola_msm8998/blob/lineage-20/drivers/cpufreq/cpufreq_interactive.c) and the [Motorola charging policy](https://github.com/LineageOS/android_kernel_motorola_msm8998/blob/lineage-20/drivers/power/supply/qcom/smb-lib.c). Both carry GPL version 2 notices. Changes dated 16 December 2026 replace live governor inputs with a bounded lookup and start the charging state machine from an independent snapshot. The diagnostic build omits all hardware votes and register writes from these routines.

The project license covers the original work in this repository. Upstream software and device firmware remain subject to their own licenses.

## Host utilities

Obtain ADB and fastboot from [Debian](https://packages.debian.org/trixie/adb) or [Google](https://developer.android.com/tools/releases/platform-tools). The [Android SDK terms](https://developer.android.com/studio/terms) distinguish the distributed SDK from components under their own open-source licenses in sections 3.4 and 3.5. This project does not mirror the SDK archives or executables. No redistribution permission has been established here for Motorola's Windows installer. Use the [official driver page](https://en-us.support.motorola.com/app/answers/detail/a_id/88481) when needed.
