# Debian on the Moto G6 Plus

Run **Debian 13 (Trixie) arm64** on the **Motorola Moto G6 Plus** with a mainline-based Linux kernel, Phosh and a touchscreen. The goal is a phone that boots straight into Debian, keeps its own data and can double as a small Linux server.

> **Experimental · One tested handset · No installer yet**
>
> The lab phone runs Debian from RAM during a temporary USB boot. It returns to its installed OS on reboot. This repository contains source components, a host-side build check and test results. It has no ready-to-flash image. Keep your current operating system and recovery path intact.

## Which phone?

| Component | Tested hardware |
| --- | --- |
| Model | Motorola Moto G6 Plus **XT1926-8** |
| Codename and market | `evert`, Brazilian retail channel `retbr` |
| Board | PVT1, hardware revision `0xC100` |
| SoC and GPU | Qualcomm Snapdragon 630 (SDM630), ARM64, Adreno 508 |
| Memory and storage | 4 GB RAM class, 64 GB eMMC class. Linux reported 3,662,104 KiB usable RAM and 58.2 GiB of eMMC. |
| Display | Tianma HX8399, 5.93 inches, 1080 × 2160, MIPI DSI |
| Touch | Goodix GT917D at I²C address `0x5d` |
| Wireless | Qualcomm WCN3990, `ath10k_snoc` |

**Only this combination has been tested.** Other XT1926 variants and alternative touch or panel assemblies are unverified. The Moto G6 and G6 Play are different targets. Some Android properties on this handset say `sdm660`. The board device tree identifies SDM630.

If Android is running and ADB is already authorized, these read-only queries help identify the phone. Compare the values with the table above.

```sh
adb shell getprop ro.product.device
adb shell getprop ro.boot.hardware.sku
adb shell getprop ro.boot.carrier
adb shell getprop ro.boot.hwrev
```

## What works on the phone?

Results from **15 December 2026** with kernel `7.3.6-evert-probe`, Phosh 0.46.0 and Phoc 0.46.0. The project uses a [community Linux tree](https://github.com/sdm660-mainline/linux/commit/0118400a8373373d698f86f4a123f190d423a7ca) with additional device patches.

| Area | Evidence | Current limit |
| --- | --- | --- |
| Native boot | Three temporary boots into Debian arm64, all followed by a controlled return | A Linux USB host still supplies the boot selection and application layer |
| Display and input | Physical DSI output, hardware-accelerated Phosh on FD508, touch used to select a Wi-Fi network | Other display and touch variants need testing |
| Networking | Wi-Fi reconnected in 4, 4 and 6 seconds after loading the profile. DHCP, DNS and HTTPS worked | Reuses one existing WPA-PSK profile on the phone. New profiles disappear on reboot |
| Time | Two boots corrected a months-old date over Wi-Fi using `systemd-timesyncd` alone | An internet connection and reachable NTP server are needed |
| Desktop apps | Web, Text Editor, Files and Calculator opened windows. Web ran JavaScript and drew a test frame | Web uses an app-specific rendering workaround. Most other apps await interactive testing |
| Development | USB networking, SSH and the systemd watchdog worked with two CPU cores online | Other cores, power management and suspend need validation |
| Audio | ALSA detected the headset card and playback/capture endpoints | PipeWire exposed only a dummy output. Speaker and microphone remain unverified |
| Other hardware | Battery telemetry and read-only microSD detection worked | Camera, Bluetooth, sensors, GPS and cellular service remain incomplete |

See the [hardware test report](docs/validation.md) for the full results, including failed checks and fixes.

## Try the code without a phone

Start with Python 3.10 or newer. The local check uses the standard library and reads only repository files.

```sh
python3 tests/check.py
```

On a Linux build host, [compile the board device tree and display drivers](docs/build.md) against the pinned kernel revision. The test uses an isolated copy of the kernel. It does not connect to a handset.

| Directory | Contents |
| --- | --- |
| [kernel](kernel/) | Board description, display and LCD bias drivers, device tree fragments and a compile check |
| [mobile](mobile/) | Debian package selection, exact package inventory and a GNOME Web launcher |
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
