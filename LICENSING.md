# Licensing and provenance

The device tree and driver files retain their original SPDX identifiers and copyright notices. Most of these files specify `GPL-2.0-only`. The display binding offers `GPL-2.0-only OR BSD-2-Clause`. See the [GPL version 2 text](kernel/COPYING) and the [Linux kernel licensing rules](https://docs.kernel.org/process/license-rules.html).

- The board description draws on Motorola's Evert PVT1 device tree and the running hardware description. It targets the [SDM660 community Linux tree](https://github.com/sdm660-mainline/linux/commit/0118400a8373373d698f86f4a123f190d423a7ca).
- The Tianma driver credits the original panel timing and command data in `dsi-panel-mot-tianma-593-1080p-vid-common.dtsi`. The [Motorola kernel tree](https://github.com/LineageOS/android_kernel_motorola_msm8998) is a reference for downstream hardware support.
- Debian packages are identified by name and version. The package binaries, firmware, calibration data and device-specific credentials are excluded.

No blanket license has been selected for the original documentation and helper scripts. Existing per-file terms remain in place. See [GitHub's repository licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).
