# Debian on the Moto G6 Plus

Run **Debian 13 (Trixie) arm64** on the **Motorola Moto G6 Plus** with a mainline-based Linux kernel, Phosh and a touchscreen. The goal is a phone that boots straight into Debian, keeps its own data and can double as a small Linux server.

> [!CAUTION]
> **One exact test device only. Proceed entirely at your own risk.**
>
> The only tested unit is a Motorola Moto G6 Plus **XT1926-8, evert, retbr, PVT1, 0xC100, Tianma HX8399 and Goodix GT917D**. Stop if any detail differs or is unknown. Even a second XT1926-8 can contain different parts. No other G6 model, regional SKU, replacement screen or similar Snapdragon phone is covered. There is no guarantee this will work on another unit, even with matching specifications.
>
> **Unlocking wipes user data. Experimental software can corrupt storage, disable charging or recovery, damage hardware or permanently brick the phone.** A temporary boot can still run code with full access to storage. A return to Android or another installed system is never guaranteed. Keep verified backups off the phone and a working recovery plan. Do not use a phone you depend on.

## Start here

1. **To build on your computer**, leave the phone disconnected. Follow the [Linux and Windows instructions](docs/build.md). The [Linux script](build.sh) and [Windows launcher](build.bat) compile the board description and two drivers. No phone, unlocking, ADB or firmware is required.
2. **To compare hardware**, read the [component inventory](docs/hardware.md) and [USB and bootloader checklist](docs/prerequisites.md). These checks never require unlocking. The lab's custom boot requires an already unlocked bootloader. Do not unlock a phone just to try this repository.
3. **To understand the experiment**, read [how the lab boots Debian](docs/architecture.md) and [what was measured](docs/validation.md). The lab phone ran from RAM with a separate recovery OS and previously staged files. There is no installer, bootable image or complete phone build here. **Never flash the outputs.**

## Which phone?

| Component | Tested hardware |
| --- | --- |
| Model | Motorola Moto G6 Plus **XT1926-8** |
| Codename and market | `evert`, Brazilian retail channel `retbr` |
| Board | PVT1, hardware revision `0xC100` |
| SoC and GPU | Qualcomm Snapdragon 630 (SDM630), ARM64, Adreno 508 |
| Memory and storage | 4 GB RAM class, Samsung DH6DMB 64 GB eMMC. Linux reported 3,662,104 KiB usable RAM and 58.2 GiB of eMMC. |
| Display | Tianma HX8399, 5.93 inches, 1080 × 2160, MIPI DSI |
| Touch | Goodix GT917D, ten touch slots |
| Wireless | Qualcomm WCN3990, `ath10k_snoc` |
| Audio | Cirrus Logic CS47L35 codec and CS35L35 speaker amplifier |
| Sensors | Bosch BMI160, AKM AK09918 and Eminent EPL259x |
| Power | Qualcomm PM660 and PM660L |

The Moto G6 and G6 Play are different targets. Some Android properties on this handset say `sdm660`. The board device tree identifies SDM630. The [detailed inventory](docs/hardware.md) distinguishes observed chips from family specifications and unconfirmed parts.

If Android is running and ADB is already authorized, these read-only queries help identify the phone. Compare the values with the table above.

```sh
adb shell getprop ro.product.device
adb shell getprop ro.boot.hardware.sku
adb shell getprop ro.boot.carrier
adb shell getprop ro.boot.hwrev
```

These properties cannot identify a replacement panel. Stop if the screen or touch part is unknown. Never post a full property dump, USB device list, unlock string or log.

## What works on the phone?

On **16 December 2026** the [full Debian root](docs/server.md#full-debian-root) booted on one phone over USB. Phosh, Wi-Fi, SSH and time synchronization worked with 951 packages on Linux 7.3.6. A [separate test on a rebuilt Motorola kernel](docs/server.md#charging-with-the-desktop-running) showed charging from 92% to 94%, CPU scaling, Phosh framebuffer updates and authenticated USB SSH. Two radio trials caused kernel panics. Keep a working recovery system.

Two subsequent [desktop tests with the modem off](docs/server.md#desktop-and-usb-input-with-the-modem-off) each ran for just over six minutes. Both completed the planned return with unchanged boot slots. USB SSH worked throughout the observation windows. Wi-Fi remains unavailable in this configuration. A 500 mA input request still allowed higher sensor readings during startup. A 400 mA request kept all recorded samples below 500 mA in one full-battery trial. Permanent installation remains untested.

[Partial-charge testing](docs/server.md#partial-charge-and-cpu-performance) confirmed net battery gain with a 400 mA USB input request. One boot briefly exceeded 500 mA before the request took effect. Starting the checks earlier kept all samples below 500 mA in two further trials. [Both CPU groups scaled to their stock targets](docs/server.md#faster-software-display-path) and the software display bridge delivered more updates.

**17 December 2026.** The [Motorola kernel tests](docs/server.md#desktop-and-network-in-the-same-boot) combined automatic Wi-Fi, DNS, HTTPS, time sync and SSH over Wi-Fi and USB. The Adreno 508 scaled 48 live Phosh frames that matched the CPU reference. Phoc still used Pixman for composition. Thermal checks stopped a two-core load after 2.74 seconds and a lighter single-core load after 29.75 seconds.

**18 December 2026.** The [Adreno 508 composed 48 Phosh frames in each of two temporary boots](docs/server.md#composing-a-phosh-scene-on-the-adreno-508) with the rebuilt Motorola kernel. The second sample included a moving test marker. Both boots completed a minute of light single-core work with Wi-Fi and SSH active. The display path still uses CPU copies and returns to Pixman after the sample. Continuous acceleration, sustained peak performance and unattended operation remain unverified. Keep the tests temporary.

Results from **15 December 2026** with kernel `7.3.6-evert-probe`, Phosh 0.46.0 and Phoc 0.46.0. The project uses a [community Linux tree](https://github.com/sdm660-mainline/linux/commit/0118400a8373373d698f86f4a123f190d423a7ca) with additional device patches.

| Area | Evidence | Current limit |
| --- | --- | --- |
| Native boot | The full root reached the physical display and returned to the installed system by software | A Linux USB host still supplies the temporary boot and root filesystem |
| Display and input | Physical DSI output, hardware-accelerated Phosh on FD508, touch used to select a Wi-Fi network | Other display and touch variants need testing |
| Networking | In two [power tests](docs/server.md), Wi-Fi and SSH started without opening the installed system image | The profile must be provisioned separately. One run briefly lost the wireless carrier |
| Time | The server synchronized time over Wi-Fi before loading additional applications. HTTPS certificate checks passed | Requires a working network and reachable NTP servers |
| Desktop apps | Web, Text Editor, Files and Calculator opened windows. Web ran JavaScript and drew a test frame | Web uses an app-specific rendering workaround. Most other apps await interactive testing |
| Development | The final 20-minute observation passed all 104 health checks. One wireless SSH session lasted over 18 minutes | Long-term server operation and additional CPU cores need validation |
| Audio | After the [Slim2 fix](docs/peripherals.md#diagnosing-silent-playback), both headphone paths powered up and returned to idle | Neither test tone was audible through the wired speaker. Jack routing, built-in speaker and microphone remain unverified in Debian |
| Sensors | Five types delivered samples through Qualcomm SMGR. The desktop detected the accelerometer and a screen turn was visible once | Turning the phone was followed by display loss and unexpected restarts. Keep automatic rotation disabled |
| Bluetooth | BlueZ and its D-Bus interface ran. The kernel answered an HCI management query | Zero controllers. Physical UART disabled. Firmware loading and pairing remain unverified |
| Camera | CAMSS enumerated 19 entities. Six video nodes answered V4L2 capability and format queries | Zero connected image sensors. No capture |
| Power | [Debian with the Motorola power drivers](docs/server.md#debian-with-the-motorola-power-drivers) charged the battery, stopped charging at full and scaled both CPU groups in RAM | The [mainline build](docs/server.md#on-device-power-comparison) still lacks these controls. Suspend, resume and long-term charging remain unverified |
| Other hardware | Read-only microSD detection worked | GPS and cellular service remain incomplete |

See the [hardware test report](docs/validation.md) for the baseline runs and the [peripheral report](docs/peripherals.md) for the integrated Mobile test and earlier driver experiments.

## Try the code without a phone

Start with Python 3.10 or newer. The local check uses the standard library and reads only repository files.

```sh
python3 tests/check.py
```

The [build guide](docs/build.md) covers the tested Debian 13 x86-64 host and Windows 11 with Ubuntu 24.04 on WSL2. Both compile ARM64 code in Linux. Windows can also run the offline Python checks directly.

| Directory | Contents |
| --- | --- |
| [kernel](kernel/) | Board description, display and LCD bias drivers, device tree fragments, SLIMbus and sensor changes, host compile checks |
| [mobile](mobile/) | Debian package selection, exact package inventory, GNOME Web launcher and experimental headphone profiles |
| [docs](docs/) | [Boot architecture](docs/architecture.md), [build instructions](docs/build.md) and [validation results](docs/validation.md) |
| [tests](tests/) | Offline consistency checks |

## What's next?

1. Reproduce the whole temporary boot from published source and user-supplied firmware.
2. Give Debian its own persistent files and network settings with a tested recovery procedure.
3. Bring up audio routing, Bluetooth, cameras, sensors, modem and power management.
4. Validate a standalone boot before offering an installation path.

**Forks are welcome.** Only the owner updates this repository. Pull requests are disabled. For a hardware report, read the [privacy checklist](CONTRIBUTING.md) before opening an issue. Share only a short summary and omit any identifying data.

## Credits and licensing

Original project files are licensed under [GPL-2.0-only](LICENSE). Existing per-file licenses are preserved.

This independent community project builds on [Debian](https://www.debian.org/), [Phosh](https://phosh.mobi/), [Linux for SDM660 devices](https://github.com/sdm660-mainline/linux), [U-Boot for SDM660 devices](https://github.com/sdm660-mainline/u-boot) and [Motorola kernel sources maintained by LineageOS](https://github.com/LineageOS/android_kernel_motorola_msm8998). See [licensing and provenance](LICENSING.md) for file-specific terms.
