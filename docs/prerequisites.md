# Before connecting the phone

**Build-only users can skip this entire page.** Leave the phone unplugged and follow the [host build](build.md). No driver, bootloader change, Android SDK or root access is necessary for compilation.

## 1. Decide whether to stop

- Only the [exact XT1926-8 configuration](hardware.md) has been tested. Check the SKU, region, board revision, panel and touch controller. Another G6 Plus can have different wiring. Stop if any check fails or is unknown.
- Use a spare phone you own and can afford to lose. Back up data and recovery codes off the phone, test that you can read the backups and verify that you have a recovery route for the exact variant. Charge the battery and keep the computer on stable power. Stop if the connector is loose or the phone overheats.
- **Proceed at your own risk.** Bootloader unlocking performs a factory reset and changes the security of the device. Experimental kernels can corrupt data, disable radios or charging, damage hardware or permanently brick the phone. RAM boot alone cannot guarantee safety.
- The test unit had an **already unlocked Motorola bootloader**. Android developer options, USB debugging, an authorized ADB session and the OEM unlocking switch are separate from the actual lock state. Never unlock to run these checks. If future hardware work requires it, first read [Motorola's official eligibility and risk information](https://en-us.support.motorola.com/app/standalone/bootloader/unlock-your-device-a) and [Android's lock-state documentation](https://source.android.com/docs/core/architecture/bootloader/locking_unlocking). If locked or ineligible, stop here. Keep all unlock data private.
- The lab used a separately prepared internal layout, verified recovery system and device-specific firmware. The Android inventory was taken on LineageOS 20 with Android 13. Installing that OS is not a prerequisite for the public build. Review the [lab boot sequence](architecture.md) before drawing conclusions from a successful compilation.

## 2. Choose the right host tools

| Environment | What was checked | Recommendation |
| --- | --- | --- |
| Native Debian 13 x86-64 | ADB protocol tool 1.0.41, Debian ADB and fastboot packages reporting `34.0.5-debian`. Temporary boots worked on this host. | Preferred for USB experiments. Keep one known pair of tools on the search path. |
| Windows 11 x64 | Google Platform-Tools `37.0.1-15733141`, ADB 1.0.41 and fastboot version checks. Windows ADB detection previously worked. Some Windows fastboot attempts stalled before transfer. | Use for read-only identification and host checks. No reliable Windows boot procedure has been established. |
| WSL2 Ubuntu 24.04 | Linux cross-compilation from Windows | No USB forwarding is required or tested by the launcher. |

These are observations, not a minimum-version guarantee. ADB 1.0.41 alone does not identify the Platform-Tools package. ADB talks to Android when its daemon is available. Fastboot talks to the bootloader. The native Debian session uses USB networking and does not have to appear in ADB.

### Debian

Use distribution packages for the tested route. A Motorola Windows driver is unnecessary on Linux. Debian supplies USB access rules through [android-sdk-platform-tools-common](https://packages.debian.org/trixie/android-sdk-platform-tools-common).

```sh
sudo apt-get update
sudo apt-get install adb fastboot android-sdk-platform-tools-common usbutils
adb version
fastboot --version
```

If USB access is denied, check the installed rules and your local group membership. On systems using `plugdev`, follow the [Android Linux setup guide](https://developer.android.com/studio/run/device) and sign out and back in after a membership change. Avoid granting all users write access to USB devices.

### Windows

1. Download the Windows ZIP from [Google SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools). Read the terms, extract the whole directory and open PowerShell there. Keep the DLLs beside the executables. Close other Android tool suites to avoid mixing versions.
2. Check Device Manager. If Windows does not recognize the Android interface, use [Motorola USB support](https://en-us.support.motorola.com/app/answers/detail/a_id/88481) and the [Android OEM driver guide](https://developer.android.com/studio/run/oem-usb). Use only the applicable signed manufacturer driver. ADB, bootloader and USB networking can appear as separate devices. Do not force an unrelated driver onto them.
3. Confirm which tools run in that directory.

```powershell
.\adb.exe version
.\fastboot.exe --version
```

For the ADB examples below, replace `adb` with `.\adb.exe` in PowerShell. The project links to official packages and ships no third-party installers. See [licensing](../LICENSING.md).

## 3. Use a reliable data cable

Use a short, undamaged **USB-A to USB-C data and charging cable** for a USB-A host or a compliant **USB-C to USB-C data cable** for a USB-C host. Verify file transfer support with a known-good device. Some cables [only carry power](https://support.google.com/android/answer/9064445?hl=en). Charging alone does not verify data continuity.

Prefer a direct rear motherboard port on a desktop. Avoid hubs, docks, front-panel extensions and adapters during diagnosis. USB 2.0 data is sufficient for the published board configuration. A USB 3 port can also work. Neither connector color nor a fast-charging rating guarantees reliable data. Keep the cable still. Never unplug, force a reset or interrupt an active transfer. If enumeration is unstable, stop before transferring anything.

## 4. Check the handset locally

On Android, enable Developer options and USB debugging only if you intend to use ADB. Connect one handset, unlock the screen and accept the RSA prompt only for your own trusted computer. Run these read-only checks locally.

```sh
adb get-state
adb shell getprop ro.product.device
adb shell getprop ro.boot.hardware.sku
adb shell getprop ro.boot.carrier
adb shell getprop ro.boot.hwrev
```

Expect `device`, `evert`, `XT1926-8`, `retbr` and `0xC100` in order, ignoring letter case. A ROM may omit properties. An empty result is inconclusive. These four properties cannot confirm the panel, touch assembly or bootloader lock status. Cross-check the [hardware table](hardware.md) against trusted repair records or local diagnostics.

If the phone is **already in the bootloader**, read the lock state on its display. On native Linux, a single `fastboot devices` query can confirm enumeration. Its output contains an identifier. Keep it private. If the command hangs, stop and diagnose the transport. Avoid chains of queries and repeated attempts with different binaries.

**End of the public procedure.** No boot command is provided because the public build produces no bootable phone image. The scripts do not change a boot slot, unlock, flash, erase or format anything. For reports, use the [privacy checklist](../CONTRIBUTING.md).
