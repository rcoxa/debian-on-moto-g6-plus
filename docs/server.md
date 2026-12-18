# Server tests on the Moto G6 Plus

We tested one XT1926-8 on 16 December 2026. The phone ran Debian in RAM with Phosh in portrait, the GPU active and two CPU cores online. The installed system remained available for recovery.

## What survives a reboot?

Earlier server runs loaded a Wi-Fi profile by mounting the installed system image read-only. Two subsequent RAM boots connected using an encrypted native profile without mounting the Droidian image. The phone opened the profile in temporary memory and accepted a wireless SSH login before loading the extra desktop applications. A separate native record and the base filesystem still live on internal storage. Network changes disappear on reboot.

A Linux host still sends the temporary boot image. The earlier tests loaded applications separately. The [full root](#full-debian-root) includes them in a single transfer. The private boot image contains device-specific authentication material. The public repository omits this image, the profile importer, network credentials and host configuration.

## Stability and recovery

In a 20-minute observation, all 91 USB health checks succeeded on the first attempt. The compositor process stayed the same and the same systemd watchdog owner was observed for over 21 minutes. Neither protected block device recorded a write or discard. The highest temperature sampled was 42.7 °C, the battery ranged from 32.5 to 33.5 °C, and available memory stayed above 1.4 GiB.

Two deliberate software disconnects accounted for all nine checks without a Wi-Fi carrier. Re-enabling automatic connection alone did not restore service within 55 seconds after an explicit disconnect. A recovery timer can request the existing profile at most twice per boot. It checks that Wi-Fi and automatic connection are enabled first. The controlled test with this timer recovered in five seconds after automatic connection was re-enabled.

The first integration started Wi-Fi but stopped on a stale service filename. After correcting the filename, we tested the same revised image three times. The Wi-Fi listener used a single SSH daemon with key authentication, limited to the designated test host and bound to the wireless interface. Each test verified the SSH host key and compared the live boot identities over USB and Wi-Fi.

| Check | Startup | Recovery | Stability |
| --- | ---: | ---: | ---: |
| Wi-Fi ready by phone uptime | 109.54 s | 110.20 s | 107.44 s |
| Wireless SSH service started by | 115.44 s | 118.35 s | 117.97 s |
| Network time synchronized by | 120.93 s | 123.90 s | 124.02 s |
| Authenticated wireless login before and after application transfer | Yes | Yes | Yes |
| Successful HTTPS certificate check | Yes | Yes | Yes |
| Successful health checks during observation | 12 of 12 | 31 of 31 | 104 of 104 |
| Peak sampled temperature | 42.4 °C | 43.7 °C | 41.8 °C |
| Battery temperature | 33.0–33.3 °C | 32.8–33.5 °C | 32.3–32.8 °C |

The second boot included a deliberate Wi-Fi disconnect before the application transfer. It took 21 seconds to reconnect after re-enabling automatic connection, 25 seconds for the complete cycle. A fresh login succeeded through the same listening socket. This experiment did not interrupt the access point or simulate a cable fault.

The final 20-minute run kept the display on with no deliberate disconnects. One wireless SSH session collected 37 samples across 1,092.75 seconds, with no daemon restart or reconnect request. Two fresh logins succeeded afterwards. The CPU averaged 11.43% busy across the two online cores. No writes or discards were observed on either protected disk. The installed system returned after all three runs and both boot partitions matched the original digests.

## Power and remaining risks

The backlight returned to its initial level after four minutes at a lower setting. A single wireless SSH session delivered nine samples across this transition over 82 seconds of phone uptime. Both CPU cores accumulated time in three idle states. We found twelve thermal zones, one GPU cooling device and no CPU frequency policy. CPU idle counters cannot establish system suspend or wake reliability.

The early tests began with a full battery. We repeated the measurements below full charge. The battery gauge reported 91% in one session and 94% in a second session. All 62 readings across those sessions, including a retry, showed valid USB input, a disabled charge stage and no positive current into the battery. The installed system reported charging on the same cable. The difference in reported percentages across boots cannot establish how much energy was stored.

The [read-only PM660 observer](../kernel/evert-pm660-input.inc) adds USB presence, USB power availability and battery status to the native kernel. The state decoder checks the charge stage, input path, enable flags and measured current. A later test with the gauge at 100% showed USB online and the battery reporting `Not charging`. UPower saw external power and reported discharging. This observer cannot enable charging or change current limits.

The mainline kernel lacks a configured charging path. Its generic charger driver requires a battery reference and does not interpret the board's Motorola temperature table. The original software also uses a separate board current limit. A [separate RAM experiment](#debian-with-the-motorola-power-drivers) used the original controllers under Debian. **Keep a working recovery and charging path.** The current RAM system cannot safely replace the installed system.

### CPU and temperature

Short per-thread cycle counts showed active rates close to 1.67 GHz on both online cores. Both cores used three idle states. There was no CPU frequency policy or CPU cooling link. The hardware performance controller used by the original system has a different register layout from the generic kernel driver.

A temporary service watched twelve thermal zones and the battery gauge. Synthetic temperature transitions exercised the real application CPU budget at 120% and 60% of one core. The display dimmed in two steps and both settings returned to their initial values. SSH stayed outside the application budget. This test did not heat the battery deliberately or validate physical thermal throttling.

### Native profile follow-up

The first native profile run accepted four wireless logins. One of 25 primary health checks found a lost carrier. The immediate retry and the next scheduled check passed. This run failed the uninterrupted connectivity requirement.

The next boot added the battery observer. All 32 scheduled checks succeeded on the first attempt during a seven-minute window. Seven wireless SSH logins reached the same boot. The carrier loss counter did not increase during sampling. The thermal service recorded a peak of 41.8 °C and battery readings stayed between 30.3 and 30.8 °C. Both protected disks recorded zero write and discard operations. The installed system returned by software with both boot partitions unchanged. These short runs do not establish continuous server availability.

### Full Debian root

The first three temporary boots reached Phosh on the phone. The first run stopped because the return deadline moved during startup. The second used a deadline relative to boot. The observer rejected the exact-minute representation of that deadline. A corrected observer accepted the same image on the third run and measured zero drift across clock synchronization.

On the third boot, transfer and verification over USB took about 103 seconds. The package inventory matched all 951 entries. GNOME Web, Text Editor and the NetworkManager client answered version queries from the full root. Their interactive behavior on this build still needs testing. The phone accepted two Wi-Fi SSH logins and verified an HTTPS certificate after network time synchronization.

All 16 health checks passed over 228 seconds. The same compositor stayed active, both disks remained read-only and write and discard counters stayed at zero. The highest sampled sensor reading was 42.1 °C. The battery stayed between 31.0 and 31.3 °C at a reported full charge. The system returned by software with both boot partitions unchanged. This short run cannot establish sustained uptime or charging below full capacity.

### What the original drivers tell us

The installed Droidian system and the LineageOS 20 source share the relevant Motorola kernel code. We compared the fuel gauge, charger, clock and CPU frequency drivers and replayed selected decision logic on a host and under ARM64 emulation. The two sets of frequencies reproduced the installed system's nine and seven options. The installed governor also uses device-specific load targets. The native kernel still exposed zero CPU frequency policies.

An initial offline ARM64 build linked the older drivers with SquashFS support. The original watchdog and CPU quota interfaces differ from those used by the mainline Debian services. Charger decisions depend on the battery profile, thermal limits and several independent inputs. The first tests exercised the decision logic offline.

### On-device power comparison

On 16 December 2026 a fourth temporary boot ran the [read-only observer](../kernel/evert-live.inc) in the native kernel. Transfer and verification took 103.6 seconds. The same 951 packages, Phosh, two Wi-Fi SSH logins and network time checks passed. All 17 periodic checks passed over 227.7 seconds. Both disks stayed read-only with zero writes and discards. The phone rebooted by software into the installed system. Both boot partition hashes matched the pre-test values.

| Measurement on this handset | Native Debian kernel | Installed Motorola kernel under Droidian |
| --- | --- | --- |
| CPU load response | The estimate rose from 787 to 2,150 MHz and fell back. Active cycles on the two online cores stayed around 1,670 MHz. No CPUFreq policies appeared. | The same selector, evaluated ahead of time, limited the existing governor through temporary CPUFreq ceilings. Active cycles tracked 787, 1,113, 1,344 and 787 MHz on one group and 614, 883, 1,094 and 614 MHz on the other. Both original limits were restored. |
| Battery | USB online, charging disabled at all 17 checks. The gauge read 100%. The cell supplied current. | The first minute showed a loss of 3.93 mAh despite a charging indication. In a later 150-second interval, 30 consecutive increases in the gauge counter added up to 8.57 mAh. The cell temperature was 32 °C. |

The initial battery percentage alone could not distinguish these phases. The drivers also use opposite current signs. On this RAM kernel, positive battery current indicates charging. The installed gauge uses negative current for charging. Measurements from the two boots must be normalized before comparison. A 500 mA USB input limit does not measure the current entering the cell.

The [peripheral build check](../kernel/check-peripheral-build.sh) compiles the optional observer into the gauge object. The added battery attribute is read-only. It estimates a CPU target using the busier of the two online cores, the measured boot plateau and this handset's frequency table. The first sample, stale intervals and inconsistent idle accounting can yield an unknown estimate. The step classifier starts fresh for each sample and cannot decide when to terminate charging. Both estimates are for diagnostics only.

The native tree lacks the CPU clock and performance domain setup for this board. The [SDM630 OSM patch series](https://lists.openwall.net/linux-kernel/2021/07/01/312) explains how the operating system must initialize the hardware. Other variants can use different clock tables. Never apply a table from these measurements to another handset. The PM660 charger remains disabled pending independent validation of profile selection, temperature handling, watchdog behavior, input limits and end-of-charge protection. Keep the installed system available for recovery and charging.

### Debian with the Motorola power drivers

On 16 December 2026 the XT1926-8 PVT1 ran a separate ARM64 Linux 4.4.302 test kernel built from the Motorola branch. The kernel included the PM660 SMB2 charger, Gen 3 fuel gauge, OSM clock driver, CPRh regulators and MSM CPUFreq. The test image excluded internal storage drivers. A custom RAM init started Debian 13 programs without Android or Droidian services. These results apply only to that test kernel and board. The mainline build above still uses read-only observation.

The first image started with the interactive governor selected at build time. It produced no USB samples and the installed system returned after about eight minutes. A likely explanation is initialization order. MSM registers CPU policies before this tree initializes the interactive governor's lock and worker. There was no crash trace to prove where execution stopped. Keeping the original startup governor and selecting interactive from userspace after checking both policies worked twice. The tests used standard CPUFreq ceilings from the phone's tables. They left voltage selection and charger safety decisions to the drivers.

| Observation | Minimal Debian | Debian with the full root mounted |
| --- | --- | --- |
| Battery counter gain before termination | 3.526 mAh in 81.6 s | 3.255 mAh in 81.5 s |
| Charge from integrating battery current | 3.487 mAh | 3.205 mAh |
| First sample reporting full with a zero charge-current vote | 87.3 s | 87.0 s |
| Active cycles per microsecond on CPU 1, three short loads | 787, 1084, 1284 | 787, 1082, 1284 |
| Active cycles per microsecond on CPU 5, three short loads | 614, 859, 1032 | 614, 859, 1032 |

The gauge already displayed 100% at the beginning of each test. This driver reports negative battery current during charging. Both the measured current and the charge counter showed energy entering the cell. We excluded the gauge's counter reset at the first full sample. The following sample showed a small discharge, with USB still connected. This covers only the end of a charge cycle. It provides no evidence about charging a depleted cell, reconnecting power, sustained heat or unattended use.

The OSM driver reports a requested performance state. A separate hardware cycle counter measured the active rate during each load. The requested rates returned to about 787 and 614 MHz at idle. The first run lost three periodic fields for the second group because the reader applied the group offset twice. The per-phase measurements used the correct core throughout. The full-root run fixed the periodic reader.

The host sent the full SquashFS over a dedicated USB bulk interface in 22.2 seconds. The phone verified its checksum, mounted it read-only in RAM and ran programs inside that root. The package manager counted 951 installed packages. Python read both governors and the battery state. Version checks ran for systemd, the SSH client, NetworkManager and OpenSSL. The RAM supervisor remained PID 1. The older kernel is a hardware reference. It is unsuitable for a production server.

#### Charging with the desktop running

A later temporary boot started at 92% after a supervised discharge on the installed system. The artificial load had stopped and the phone had resumed charging before reboot. The host sent the root and a separate, per-session payload in 25.04 seconds. A read-only lower layer and a writable RAM overlay let selected Debian services run under the same supervisor. We validated key-based SSH logins over USB networking. The client verified the server key, kernel, distribution and account. The keys were specific to the session.

| Window | Readings | Elapsed | Charge counter gain | Integrated battery current |
| --- | ---: | ---: | ---: | ---: |
| While the display gauge read 92% | 53 | 105.906 s | 14.781 mAh | 14.506 mAh |
| Entire measured session, 92% to 94% | 187 | 379.674 s | 45.785 mAh | 44.966 mAh |

The shorter window is part of the longer one. The battery sensor stayed at 33 °C. The charger sensor peaked at 41.3 °C. The two measurements come from the phone and share the same gauge. No external meter was used. This test did not cover the rest of the 85–92% range or a full charge cycle.

Phoc rendered Phosh in software. A local Wayland client copied the 540 × 1080 output to the 1080 × 2160 Motorola framebuffer. The display driver accepted 1,832 updates, including 1,804 with nonuniform pixels. The bridge detected the Goodix input device. No physical taps were recorded. Visual quality, touch interaction, unlocking and wake from sleep still need hands-on checks.

The USB supply reported a maximum of 500 mA while its input sensor peaked at 923 mA. The vendor driver caps the value returned by the maximum-current property for USB. It reports the sensor and settled current separately. Two follow-up runs requested a lower input ceiling through the existing driver. Each produced 21 readings after the change. The settled limit was 500 mA and the input sensor ranged from 446 to 475 mA. Both runs ended early with a modem crash. These numbers do not establish a safe cable rating or a long-term power budget.

The radio trials used the phone's own firmware and selected vendor programs in an isolated filesystem. The storage drivers were excluded. The modem service used disposable copies in RAM. A direct firmware path let the audio DSP and modem report readiness. The modem storage service returned an error while opening the factory configuration, followed by a modem crash and a kernel panic at 50.11 seconds. Restoring the vendor path and slot properties and verifying the compressed file in two processes still led to the same error and a panic at 50.42 seconds. Both boots returned to the installed system and both boot slots matched their pre-test digests. Wi-Fi remains unresolved on this kernel. The precise cause is under investigation. Keep the installed recovery path intact. The repository excludes device-specific data, radio binaries, credentials, raw logs and boot images.

#### Desktop and USB input with the modem off

On 16 December 2026 we repeated the Motorola kernel test twice on the same XT1926-8. The phone booted a temporary kernel with no storage drivers for its internal flash. A small init loaded a read-only Debian 13 ARM64 filesystem with a writable overlay in RAM. It launched selected services directly. A full systemd boot and persistent SSH access remain untested on this kernel.

| Measurement | First run | Second run |
| --- | ---: | ---: |
| Requested USB input limit | 500 mA | 400 mA |
| Time from first to last reading | 379.453 s | 379.503 s |
| Input sensor peak before the request | 515.3 mA | 492.5 mA |
| Input sensor peak after the request | 533.6 mA | 428.9 mA |
| Settled limits after the request | 450–500 mA | 350–400 mA |
| Readings above 500 mA before / after the request | 1 / 14 | 0 / 0 |
| Battery / charger sensor peaks | 31.0 / 39.1 °C | 32.0 / 39.5 °C |
| Nonuniform frames out of 1,848 panel updates | 1,826 | 1,824 |

Each run produced 187 samples about two seconds apart. The monitor applied a lower USB input request through the Motorola driver after three valid health checks, around 7.8 seconds into the boot. The first two readings predate the request. The last reading above 500 mA in the first run occurred at 38.3 seconds. Instantaneous readings can differ from the driver's settled setting. Neither trace covers the first seconds of power-up or peaks between samples. No external meter was used. The gauge stayed at 100% and the charger reached Full in both runs. The earlier 92–94% gain was measured under different input conditions. The next section covers two later partial-charge tests.

Each run passed eight independent key-based USB logins and a separate continuous session of about 220 seconds. That session checked the same boot and the same Phosh, Phoc and display bridge processes 45 times. GNOME Calculator and Text Editor both submitted Wayland buffers. The first Calculator launch emitted a file-open warning. On the second run the warning disappeared on reopening. Frame counters do not confirm that the screen looked correct or responded to touch. Both runs finished all 12 CPU policy phases and rebooted on schedule. The installed system came back with matching boot slot digests.

The second run recorded all 187 ICNSS snapshots. The platform driver registered, but no WLAN firmware service arrived, no firmware-ready event fired and no wireless interface appeared. On the installed Droidian system the sole route to that firmware service used the modem transport. The registration and firmware-ready events both completed there. This locates the failure before Wi-Fi authentication. The result applies to this kernel and firmware combination. The separate Linux 7.3.6 Wi-Fi result still stands.

#### Partial charge and CPU performance

Two further USB boots started with the gauge below full. The same 400 mA request remained active after three health checks. In the second test the monitor shortened the delays between the first checks, while retaining the same eligibility checks and stop conditions.

| Measurement | RAM9 | RAM10 |
| --- | ---: | ---: |
| Gauge during observation | 92 to 93% | 94 to 94% |
| Time of first sample with the request | 7.787 s | 4.999 s |
| Input peak before the request | 887.4 mA | 474.3 mA |
| Input peak after the request | 397.0 mA | 392.4 mA |
| Time under the request | 375.579 s | 379.560 s |
| Net increase in battery charge | 15.469 mAh | 15.340 mAh |
| Signed current integral | 15.383 mAh | 14.949 mAh |
| Battery and charger temperature peaks | 32 and 40 °C | 33 and 40 °C |

The first boot exceeded 500 mA once before the request. The second stayed below 500 mA at every sample. The initial seconds and the gaps between readings remain unobserved. Neither run establishes a guaranteed current ceiling or continuous operation on a PC port.

The second boot briefly drew from the battery when the desktop came up. The counter fell by 1 µAh during that interval. Its subsequent gain illustrates why a whole percentage is a poor measure over six minutes. From 100 seconds onward both traces passed the uninterrupted charging check. Each run also completed eight SSH logins, a continuous 220-second session, 1,856 accepted panel updates and the scheduled return with both boot slots unchanged.

The second run restored the standard dynamic CPU range after the initial checks. The two groups reached driver targets of 2.208 and 1.8432 GHz and scaled back down. Hardware counters averaged 1,759 and 1,523 MHz across separate short pulses, including the ramp. A single-thread copy test used nine 16 MiB copies per batch. The medians across three batches were 1,479 and 1,497 MiB/s for RAM9 and RAM10. These results overlap. Peak DRAM bandwidth remains unmeasured.

The modem-off tests kept Wi-Fi offline on the Motorola kernel. A new offline test reproduced a possible cause of the earlier modem crash. When the simulated service dropped privileges, it lost read access to a compressed file that a privileged preflight had successfully opened. Granting read access only to the service identity and directory search permission fixed the fixture and kept other processes out. The actual modem error is still unconfirmed.

#### Faster software display path

A third temporary boot (RAM11) used the same CPU range. Across the last 216 ms of separate 432 ms pulses, hardware counters measured 2,208 and 1,826 MHz. Both groups returned to lower frequencies. The later [load tests](#adreno-508-and-cpu-load-tests) measured how long the CPU groups held their clocks.

The display bridge now duplicates each source pixel into a 2 by 2 block for the 540 by 1080 desktop. It can wake on touch input. The optimized path matched the reference in 28 synthetic cases. Between the first reading after 100 seconds and the final sample, accepted display updates increased from 5.47 per second on RAM10 to 7.46 on RAM11. These counts include repeated content. They do not measure game frame rates or touch latency. Calculator and Text Editor submitted Wayland buffers. Calculator reported a file-open warning on its first launch only.

The Adreno 508 reported seven clock levels from 160 to 700 MHz. The session used Pixman. The graphics device remained restricted to the system, and the test root lacked the corresponding firmware. That session did not test hardware rendering. The battery rose from 97 to 98% with a net gain of 15.483 mAh. Two readings hit 401.5 mA under a 400 mA input request. The monitor reported a maximum of 474.3 mA before that request. All eight SSH logins and a continuous 220-second session succeeded. The phone rebooted on schedule with both boot slot digests unchanged.

The [scaler](../mobile/display/evert-scale.h) and [reference test](../mobile/display/test-evert-scale.c) operate on synthetic buffers. To run the comparison from the repository root on a Linux build host with a C compiler, use the following commands. The result covers color order, vertical inversion, source and destination padding, and fallback sizes. Timings measure the host running this loop only.

```sh
(
    set -eu
    d=$(mktemp -d)
    trap 'rm -f -- "$d/check" && rmdir -- "$d"' EXIT
    cc -std=gnu11 -O3 -Wall -Wextra -Werror mobile/display/test-evert-scale.c -o "$d/check"
    "$d/check"
)
```

#### Adreno 508 and CPU load tests

On 17 December 2026 three temporary sessions used Debian 13 with the Motorola kernel and the modem off. The Debian desktop used Pixman throughout. On the same board an **isolated client rendered with the Adreno 508** through KGSL, EGL and OpenGL ES 2.0. It used Bionic, the vendor graphics libraries and the allocator from this handset. A successful offscreen test does not accelerate Phoc or prove that a browser uses the GPU.

The first client failed to initialize EGL. The next opened KGSL and could read the firmware, but EGL returned `EGL_BAD_ALLOC`. Adding the board-specific `gralloc.sdm660.so` module under the hardware library path with its dependencies allowed the third client to finish. It checked the renderer name, compared eight 64 by 64 RGBA patterns, compiled and linked shaders, drew a triangle and checked all 4,096 pixels again.

The [graphics probe](../mobile/display/evert-a508.c) contains the rendering part of the test. It omits the private runtime setup. On an ARM64 cross-build host, set `BIONIC_LIB` to a local directory with compatible 64-bit Bionic libraries. This build command only produces the client.

```sh
aarch64-linux-gnu-gcc -Os -Wall -Wextra -Werror -std=gnu11 -nostdlib \
  -fno-stack-protector -fPIE -pie -fno-builtin \
  -Wl,--allow-shlib-undefined,-e,_start,--dynamic-linker=/apex/com.android.runtime/bin/linker64 \
  -s -o evert-a508 mobile/display/evert-a508.c \
  "${BIONIC_LIB:?}/libc.so" "${BIONIC_LIB:?}/libdl.so"
```

It requires an isolated, unprivileged Android-compatible runtime, read-only board firmware under `/fw`, access to KGSL and ION, the matching allocator and the vendor EGL and GLES libraries. It prints `K` after opening KGSL, `A` after checking the renderer, one `P` per verified pattern and `S` after shader verification. Require all markers and exit status zero. Avoid granting device access to every process. The repository includes no proprietary binaries or device configuration.

Each CPU worker ran the same integer loop pinned to one core. The table reports completed one-second intervals and average active clock rates from hardware cycle counters. A guard stopped work at a sampled SoC temperature of 44.3 °C. This is a conservative test threshold. It does not establish the silicon's thermal limit.

| Active cores | Complete seconds | Mean active clock | Hottest SoC sample | Result |
| --- | ---: | --- | ---: | --- |
| One per group | 59 | 2,205 and 1,841 MHz | 43.4 °C | Completed |
| Two from the faster group | 19 | 2,201 and 2,200 MHz | 44.3 °C | Guard stopped work |
| Two per group | 3 | 2,152–2,153 and 1,798–1,799 MHz | 44.6 °C | Guard stopped work |
| All eight | 1 | 2,060–2,073 and 1,749–1,771 MHz | 44.6 °C | Guard stopped work |

The measurements do not establish a continuous all-core operating point. The battery was full. One boot sampled 501.7 mA at the USB input before the 400 mA request took effect. That request does not guarantee an instantaneous current ceiling. In each session a continuous USB SSH connection delivered 45 samples over approximately 220 seconds.

#### DSP, modem and Wi-Fi

These separate tests kept lower CPU limits and the 400 mA USB input request. Each ran entirely in volatile memory with storage drivers excluded. The lab used local vendor components, fresh temporary credentials and private in-memory copies of the radio state. No files from a device are included here.

- **RAM15** reached the next modem file request after the point where two earlier runs had panicked. Testing access after the storage service changed identity exposed missing permissions on two resources, the Bionic property directory and a compressed vendor file. Both became readable under a narrow access policy. The modem remained online for 238.6 seconds through the final reading. A later modem write went to a volatile copy. Wi-Fi received no firmware service.
- **RAM16** allowed the file transfer service and the system process inside the isolated runtime to read the required board firmware. The WLAN firmware service appeared over QMI. The shared-memory and firmware-ready indications never arrived. The modem stayed online for 239.1 seconds through the final reading.
- **RAM17** introduced board properties and ran the connectivity daemon under the system account and its network groups. The daemon exited. The supervisor detected only three of the four required services and left both subsystems offline.
- **RAM18** added the connectivity daemon's network administration capability. It still exited before radio activation, this time with an abort signal after an access error. The test kept the device storage and both radio subsystems offline.
- **RAM19** provided separate Binder device nodes inside the private runtime. The connectivity daemon could open them under its restricted identity and stayed alive. A message about waiting for the service manager on vendor Binder appeared in all four snapshots, before and after modem startup. The modem came online and the driver connected to the Wi-Fi firmware service over QMI. Neither the shared-memory indication nor the firmware-ready indication arrived. The wait for `wlan0` timed out. USB SSH delivered all 45 samples over 220 seconds.

#### Wi-Fi on the Motorola kernel

On 17 December 2026, **RAM23 connected to Wi-Fi and accepted SSH over both Wi-Fi and USB** on the tested XT1926-8. The temporary Debian root used the rebuilt Motorola kernel. The build host supplied the root filesystem and private, per-device inputs. The boot partitions matched their pre-test state after the phone returned to its installed system.

The sequence matters for reproducing the result.

1. RAM20 and RAM21 reached the WLAN firmware service. The vendor service manager aborted while opening the SELinux status interface.
2. RAM22 made the kernel status available to the isolated service and protected the controls. The vendor Binder manager and the connectivity daemon established contact. The WLAN firmware reported ready. Driver initialization then returned `-EINVAL`.
3. A relative symlink to `wlan/qca_cld/WCNSS_qcom_cfg.ini` crossed the boundary of the firmware bind mount. RAM23 placed a regular copy in volatile memory and checked the bytes from the initial root, Debian and the vendor runtime. File access was observed, the driver initialized and the wireless interface appeared. The peripheral manager was left out of the activation sequence.
4. The phone acquired an IPv4 lease by 167 seconds. The monitor saw the configured state for the remaining 216 seconds. Three independent SSH checks reached the same boot over both links. A separate continuous USB connection produced 45 samples over 220 seconds. The initial DHCP hook left DNS unconfigured and the phone clock had no time source.

The modem reached its online state. Cellular registration, mobile data, calls and messages remain untested. The short test did not cover roaming, renewal after lease expiry, suspend or recovery from lost coverage. The lab setup still needs private vendor files from the test device. Keep a working recovery system.

#### Desktop and network in the same boot

RAM24 stopped during service startup. A host test reproduced the descriptor failure with standard streams closed. RAM25 recovered the desktop and USB SSH. The battery temperature check prevented a radio start. RAM26 delayed the single radio attempt and left the thermal limits in place.

In RAM26 the phone joined Wi-Fi automatically, obtained DNS settings through DHCP and returned two HTTPS 200 responses with certificate verification enabled. The phone first received time from the synchronized build host over the authenticated USB link. An SSH session over Wi-Fi delivered 18 samples in 85 seconds. A separate USB session delivered 45 samples in 220 seconds. Neither test covered a full day or a suspend cycle.

For the display experiment, Phoc composed the desktop with Pixman. A separate Adreno 508 client scaled the live Phosh output from 540 × 1080 to 1080 × 2160. The bridge compared GPU output with a CPU reference before copying each frame. The worker finished 48 frames. The bridge counter showed 47 copies at the instant it was sampled. The incomplete acknowledgment kept the CPU load test disabled. No speedup or browser acceleration has been established.

RAM27 moved the acknowledgment after the framebuffer driver accepted the update. **All 48 live desktop frames matched the CPU reference and received an acknowledgment.** The longest measured response was 58.8 ms before copying to the framebuffer. The CPU reference ran in parallel throughout the comparison. This was a correctness check. Phoc still used Pixman, and the experimental GPU stage ended after the sample.

In the same boot the wireless SSH session returned 20 samples in 95 seconds and the USB session returned 45 in 220 seconds. The phone completed DNS lookups and HTTPS certificate checks over Wi-Fi. One worker on each CPU group reached 2,208 and 1,843 MHz for the second complete interval. After 2.74 seconds a SoC sensor reached 44.6 °C and the workload guard stopped the workers. The battery was at 33 °C. The desktop and wireless SSH remained available. The earlier 59-second test had the modem off. **Sustained peak performance with Wi-Fi remains unproven.**

RAM28 ran a lighter workload on one core with the same desktop and wireless services. The worker started with a 60% duty cycle and dropped to 40% when a SoC sensor reached 40.2 °C. After 29.75 seconds the charger sensor read 41.3 °C, above the test's 40.8 °C stop threshold. The guard ended the workload early. The battery stayed at 33 °C during that interval. Both SSH sessions continued, and the phone returned to the installed system on schedule. The two runs used different workloads and stop conditions, so their durations cannot be used to estimate a speedup.

All 48 display updates passed the same comparison in RAM28. The CPU reference took 10.36 ms per frame on average. The GPU path took 26.01 ms through readback, including synchronization with the reference. The final copy to the framebuffer took another 6.29 ms. Keeping Pixman as the default avoids the extra transfer. Measuring full GPU composition will require a different display path.

#### Composing a Phosh scene on the Adreno 508

On 18 December 2026, RAM33 completed a sample of **48 composite frames** on the XT1926-8. The test used a rebuilt Motorola kernel and six Phosh textures. The GPU composed a 540 × 1080 image. The CPU still handled staging, comparison, scaling and the framebuffer copy. A successful presentation required a matching Wayland readback and an accepted framebuffer pan. This measures software acknowledgement. It cannot measure the instant a pixel changed on the glass.

The previous run, RAM32, fell back to Pixman on frame 40 after 91.74 ms. RAM33 kept a private Pixman reference. Reuse required an exact match of the drawing commands and visible texture bytes. All 48 frames reused the unchanged background and passed a full RGB comparison. The largest difference was two levels per channel against a tolerance of three.

The mean preparation time was 32.22 ms. GPU submission and readback averaged 12.94 ms. The decision took at most 30.67 ms from submission through validation and copy. The 80 ms deadline applies to that decision. The longest interval from the start of preparation to the display driver's acknowledgement was 82.02 ms. The timed sample ended after 48 frames and the desktop continued with Pixman.

RAM34 checked motion by adding a 16 × 16 test square over the same six live layers. The display bridge verified all 47 marker positions and a final frame without the marker. Each frame matched the CPU reference within two levels per RGB channel. The decision peaked at 30.88 ms. End-to-end acknowledgement took 76.67 ms on average and up to 82.07 ms. The underlying textures remained unchanged. Application redraws, video playback and continuous GPU acceleration still need testing.

Both temporary boots completed a one-minute single-core workload with the desktop, wireless networking and SSH active. The GPU sample finished before the workload began. Each boot provided 45 authenticated USB samples over 220 seconds and 21 wireless samples over 100 seconds. Both sessions passed DNS and HTTPS checks and adjusted the clock. Both boot partitions matched their pre-test state on return.

| Run | Requested duty | Worker CPU time | Mean active frequency | Peak SoC | Peak battery | Peak charger |
| --- | --- | --- | --- | --- | --- | --- |
| RAM33 | 25% | 15.29 s | 836 MHz | 31.2 °C | 25 °C | 30.9 °C |
| RAM34 | 40% | 24.07 s | 834 MHz | 34.1 °C | 27 °C | 35.5 °C |

Peaks in the table cover the workload interval. Frequency is the mean of 60 one-second hardware counter estimates while the worker was scheduled. Both runs requested a 400 mA USB input limit and began with a full battery. The gauge stayed at 100% while the charge counter fell slightly during each workload. A partial-charge test with this software, a longer thermal run and testing with changing application textures are still required. Earlier trials with a warmer device crossed the workload stop threshold even at low load. Keep the thermal guards enabled.

#### Continuous composition with a changing texture

Starting with RAM35, the test adds a 96 × 48 texture to the six live Phosh layers. Both the position and the pixels change. The display bridge checks the complete RGB output received over Wayland against the GPU result, verifies the moving texture and waits for the framebuffer driver to accept the update. The first 48 frames qualify the renderer to continue. The last frame and frame 48 show the desktop without the overlay.

RAM35 stopped before the graphics test. The connectivity service exited after a Netlink connection error. The guard kept the modem, GPU workload and CPU task off. Subsequent builds staggered the service starts. This does not establish why the socket failed.

RAM36 presented 615 frames in 100.15 seconds. A 1,466 ms pause after frame 48 exceeded the continuity limit. The CPU worker also stopped after one complete second of measurements. Two processes queried slow power sensors concurrently. The longest observed sampling interval reached 1,178 ms and the worker required fresh authorization every second. The exit status of that worker was unavailable, so the timing remains a possible explanation.

RAM37 shared timestamped power readings between both processes, rejected stale readings and recorded the worker's exit status. The separate monitor retained its thermal limits. The CPU task could request up to a full duty cycle on one core. The kernel still selected the clock speed.

The 521 acknowledged frames in RAM37 spanned 82.90 seconds. The longest gap fell to 250 ms at the transition between frames 48 and 49. This trace passed the timing check. The supervisor rejected a power sample before the scheduled end, bringing the CPU workload to a stop. All recorded voltages, currents and temperatures during that interval were within the stop limits. The exact age of the rejected sample was unavailable. The worker recorded 50 full seconds at 60% duty, with a mean active frequency of 873 MHz. The charger reached 40.4 °C and prevented the step to full duty.

| RAM37 measurement | Result |
| --- | --- |
| Acknowledged rate over the timed interval | 6.27 frames/s |
| Mean CPU preparation per frame | 30.67 ms |
| Mean GPU submission and readback | 13.07 ms |
| Decision time, 95th percentile and maximum | 23.80 ms and 42.77 ms |
| Peak difference from Pixman | Two levels per RGB channel |
| Single-core CPU time across 50 complete seconds | 29.747 s |
| Peak SoC and battery temperatures during CPU work | 38.6 °C and 31 °C |

RAM38 stopped at startup. The USB source was reporting 75 mA when the monitor required 500 mA before requesting a reduction to 400 mA. RAM39 can wait for that specific low-current state to clear during the first ten seconds. The physical run started at 500 mA and accepted the 400 mA request at 4.46 seconds. The wait branch was exercised in emulation only. RAM39 also published the battery and USB measurements separately so the renderer could check each timestamp as soon as it was available.

RAM39 stopped after just six confirmed frames. The last completed USB reading was 973 ms old, beyond the 900 ms freshness limit. The battery reading was 440 ms old. The monitor kept CPU stress disabled. Wireless SSH remained available for all 21 samples over 100 seconds. Each of the five test boots returned to the installed system with both boot partition checks intact.

RAM40 recorded 395 consecutive frames over 62.83 seconds. The CPU worker ran for 30 complete seconds, including six consecutive one-second intervals at 2,208 MHz on one core. The thermal policy reduced its duty cycle at 38.9 °C. The supervisor then stopped both tests when the latest USB measurement reached 1,282 ms from the start of acquisition. The next reading arrived 9 ms later. This was a freshness failure, even though the last reported current was within limits.

RAM41 dropped a diagnostic USB voltage read during the active window and reused the sampler's timestamped readings at GPU startup. Both changes aimed to reduce contention for the shared converter. The monitor kept its separate checks on battery voltage, USB current and temperatures. The age limits and the 80 ms decision deadline stayed in place.

RAM41 stopped after one acknowledged frame. The battery group had taken 688 ms to acquire and was 565 ms old at the check, giving a total of 1,253 ms against a 1,250 ms limit. The next battery measurement completed 74 ms later. The monitor kept the CPU workload off.

RAM42 uses one power monitor to collect both groups and publish a single snapshot in RAM. During the trial the monitor schedules a new sample every 400 ms. The GPU supervisor and the CPU worker controller each check the original timestamps and values. The monitor also enforces its own limits. To test frame pacing, the display bridge keeps the original 84 ms wait for the first 48 frames and requests 40 ms after qualification while composition is active. The idle and input paths stay unchanged.

RAM42 finished the scheduled run with 872 of 872 frames acknowledged in 100.283 seconds. The first 48 averaged 6.18 frames/s. The remaining 824 averaged 8.90 frames/s. The worst ten-second window contained 66 acknowledgements. All 316 power snapshots read by the controller matched the values collected over USB. The peak age measured by the graphics supervisor was 982 ms from acquisition start.

The CPU worker stepped up from 60% to 100% and returned to 60% after about four seconds at full duty when the SoC reached 38.6 °C. It completed the full minute. The 400 mA input request was a controller setting. The highest measured USB sample during CPU work was 424 mA. The charge counter fell by 476 µAh while the gauge still reported 100%. This trial cannot establish net charging.

RAM43 finished 870 frames in 100.500 seconds, with a peak gap of 266 ms. At the one decision point a SoC reading of 37.6 °C prevented the step to 80% duty. The test stayed at 60% for the full minute. RAM44 moved that single decision from ten to sixteen seconds and kept the same temperature limits. The last twelve readings still had to be below 37.5 °C on the SoC, with additional checks on the battery, charger, power input, network and display.

RAM44 reached 80% duty for 4.82 seconds. The SoC reached 39.2 °C and the controller reduced the request to 60%. The 875 acknowledged frames spanned 100.5 seconds. The largest gap was 350 ms after frame 48. The graphics supervisor recorded no GPU or SMMU faults in the three completed trials.

| One temporary run per profile | RAM42 | RAM43 | RAM44 |
| --- | ---: | ---: | ---: |
| Acknowledged frames/s, whole run | 8.69 | 8.65 | 8.70 |
| Acknowledged frames/s after qualification | 8.90 | 8.86 | 8.93 |
| Fewest acknowledgements in ten seconds | 66 | 66 | 65 |
| Actual requested duty sequence (%) | 60 → 100 → 60 | 60 | 60 → 80 → 60 |
| Mean active frequency across 60 intervals (MHz) | 1,005 | 903 | 1,003 |
| Peak one-second active frequency (MHz) | 2,208 | 1,408 | 2,058 |
| CPU time during the minute (s) | 37.330 | 35.713 | 36.598 |
| Total batches completed | 204,628 | 167,401 | 194,663 |
| Fewest batches in ten seconds | 26,226 | 26,281 | 26,216 |
| Charge counter change during CPU work (µAh) | −476 | −449 | −454 |

RAM42 completed the most batches, with three consecutive intervals at 2,208 MHz. All three runs had similar throughput in their slowest ten seconds. These short tests do not determine the highest sustainable throughput. All five boots from RAM40 through RAM44 returned to the installed system with both boot partition checks intact.

The GLES worker requires the renderer string to identify an Adreno 508. Per-frame validation also requires a successful draw, readback, color comparison and acknowledgement. A single reading of `gpubusy` after the worker exits cannot establish continuous GPU load. The driver exposes past intervals and may clear that value when idle.

In RAM44 the driver's cumulative time increased in each of seven sampling intervals covering the composition run and remained unchanged in the intervals immediately before and after it. KGSL attributed 7.16 seconds of busy time to 370 MHz. The highest listed level was 700 MHz. The driver's `reset_count` also increases during ordinary GPU starts, so its value alone cannot identify a fault. CPU preparation averaged 29.53 ms per frame, compared with 12.86 ms for GPU submission and readback.

The experiment still uses CPU preparation, a Pixman reference, GPU readback, a CPU copy and display scaling. The changing texture is synthetic. This measures one timed composition path on the test phone. It does not establish application or video acceleration, an all-core operating point or safe unattended charging. The repository includes offline checkers for composition timings and CPU samples. The board-specific runtime, session data and boot images remain private.

#### Texture preparation and frame pacing

RAM45 measured six Phosh layers before the GPU composed the scene. Two of 5,250 layer comparisons required a copy. Checking the source against the saved pixels took 29.29 ms per frame, over 99% of the measured time inside the six layers. A reused buffer can contain new pixels, so a matching address alone cannot establish that the texture is unchanged.

In RAM46, the renderer compares tightly packed, unscaled pixels with ARM NEON. For buffers of at least 512 KiB, one helper can check half the bytes while the caller checks the rest. Both finish before the renderer releases the read mapping. A difference takes the existing row path, which copies from the first changed row onward. Padded or downscaled inputs keep the row path. Each frame still needs a full output check and a framebuffer acknowledgement. The [comparison code](../mobile/display/evert-equal.h) is an isolated component for one long-lived renderer. Its helper lasts until process exit. Keep the mappings readable and stable during comparison, and do not unload the code while the helper exists.

To run the [boundary test](../mobile/display/test-evert-equal.c) on a Debian host with an ARM64 cross compiler, static libc and QEMU user mode, run `python3 -B tests/check.py` at the repository root and check that `test_packed_texture_boundaries_on_arm64` ran. It exercises unaligned ends at a protected page, mutations in each half and the serial fallback. It does not access a phone.

RAM47 used the last acknowledged rendering time to choose the next wait after qualification. It targeted 75 ms from the start of a frame, with a minimum wait of 12 ms. Touch, idle and stop handling stayed in place. The previous wait was 40 ms on top of rendering. Each variant ran once on the same handset. The CPU job ran on one core for a minute with automatic thermal limits.

| Measured quantity | RAM45 | RAM46 | RAM47 |
|---|---:|---:|---:|
| Acknowledged frames | 875 | 942 | 1,207 |
| First to last acknowledgement (s) | 100.23 | 100.42 | 100.73 |
| Frames/s across the run | 8.72 | 9.37 | 11.97 |
| Frames/s during CPU work | 9.00 | 9.57 | 12.38 |
| Mean preparation (ms) | 29.55 | 20.53 | 19.92 |
| Mean layer comparison (ms) | 29.29 | 20.25 | 19.66 |
| Median / 95th percentile gap (ms) | 117 / 150 | 100 / 134 | 83 / 100 |
| Longest gap (ms) | 250 | 234 | 167 |
| Longest validation decision (ms) | 67.38 | 62.81 | 77.27 |
| CPU batches in one minute | 193,497 | 184,789 | 127,881 |

GPU activity continued across the measured intervals. KGSL attributed 13.52 s of busy time to 160, 240 and 370 MHz on RAM47. Its fastest sustained graphics result came with lower CPU throughput. At 17.28 s into the job, a 39.8 °C SoC reading reduced the requested CPU duty from 60% to 40%. Initial temperatures varied across runs. The results cannot isolate the cause of the CPU difference. The slowest complete decision had only 2.73 ms left within the 80 ms limit. The measurement excludes preparation and display transfer.

A follow-up targeting 90 ms (RAM48) stopped when the charger sensor reached 40.9 °C, above the lab cutoff of 40.8 °C. The driver had acknowledged 228 frames over 23.72 s. The CPU job never started. This partial trace is excluded from the table. All four temporary sessions returned to the installed OS with both boot images unchanged.

The changing test tile is synthetic. Only one or two updates to the six underlying layers required copying in each complete run. These results do not establish video, browser or touch performance, sustained maximum clocks or safe unattended charging.

For an offline review, feed six rows of cumulative layer counters to [check-staging.py](../mobile/display/check-staging.py). Use layers 1 through 6 in order, all covering the same 48 to 1,536 frames. The limit of 1,440 copied lines per changed sample is specific to this scene. Timing columns contain totals in microseconds. `matches` counts unchanged layer samples. `scaled` counts half-size conversions. Times in the output are sums across the six layers divided by the frame count. The layer total excludes the rest of frame preparation. Each basis point is 0.01% of measured layer time.

```sh
python3 -IB mobile/display/check-staging.py <<'CSV'
layer,acquire_us,compare_us,copy_us,release_us,frames,matches,copied_rows,scaled
1,240,180000,0,480,48,48,0,0
2,240,180000,0,480,48,48,0,0
3,240,180000,0,480,48,48,0,0
4,240,180000,0,480,48,48,0,0
5,240,180000,0,480,48,48,0,0
6,240,180000,0,480,48,48,0,0
CSV
```

These illustrative counters give 288 matches and 22,500 µs of comparison per frame. The checker validates accounting only. It cannot verify pixels or prove the GPU was used.

#### Checking a minute of CPU work offline

Use `python3 mobile/check-worker.py < worker.csv` with the header `second,active_mhz,cpu_ms,batches` and exactly 60 integer rows in order. Number the intervals from one. Each row records the active frequency derived from the worker's hardware cycle counter, the CPU time it received in milliseconds and the number of batches completed in that nominal second. The script reads standard input, runs no workload and prints only aggregate values. Keep the input local.

`mean_active_mhz` weights each interval equally. `longest_2208_run` counts adjacent intervals whose rounded active frequency equals 2,208 MHz. A frequency sample covers only time scheduled on the CPU. `slowest_10s_batches` reports the smallest sum across all ten-row windows. Compare batch totals only for identical work on the same core. One batch here is 32,000 dependent unsigned multiply-add updates in a volatile loop. The checker cannot establish the origin of counters, thermal safety or the speed of other applications.

#### Comparing CPU and graphics in the same ten seconds

Run `python3 mobile/check-worker.py --paired < paired.csv` with the header `second,active_mhz,cpu_ms,batches,frames`. Supply the same 60 complete worker rows and count framebuffer acknowledgements in each nominal second. Keep only sessions where a single increasing stream covers the entire minute. For the measurements below, time zero is the first start signal to the worker. Count acknowledgements strictly after the start of a bin and through its end. This approximates the worker intervals. The signal and the first hardware counter read occur at slightly different times. The checker sees aggregate counts and cannot verify the alignment.

| Trial | Frames in the minute | Fewest frames in 10 s | CPU batches in those 10 s | Fewest CPU batches in 10 s | Frames in those 10 s |
|---|---:|---:|---:|---:|---:|
| RAM45 | 540 | 88 | 27,829 | 27,106 | 91 |
| RAM46 | 575 | 94 | 43,557 | 26,419 | 94 |
| RAM47 | 743 | 121 | 17,679 | 17,420 | 122 |

The tool scans all 51 overlapping windows and reports the first occurrence of each minimum. In RAM46 the slowest graphics window started at second 12 and the slowest CPU window started at second 33. The identical counts of 94 frames in those windows hide a large difference in CPU throughput.

RAM49 repeated the 90 ms target after cooling. The charger sensor reached 40.9 °C about six seconds into CPU work. The guard stopped the scene after 394 acknowledged frames in 38.85 s. One more rendered frame lacked a display acknowledgement. Neither this run nor RAM48 supplies a full minute for comparison.

RAM50 introduced a thermal controller with frame targets of 90, 105, 130 and 165 ms. Its graphics test required a working Wi-Fi connection at 245 s. The first sample with an assigned address began at 246.496 s. The launcher declined to start the scene and the CPU job. SSH over USB and Wi-Fi worked. All five GPU activity readings stayed at zero. The reported 370 MHz clock alone would have given a misleading impression of GPU use. The two temporary boots returned to the installed system with both boot images unchanged.

RAM51 allows up to eight seconds for association and DHCP before running the same checks. The final deadline stays fixed. Replaying the RAM50 samples allowed the next check at 247 s. This verifies the timing logic offline. Frame rates and CPU throughput under adaptive pacing still need measurement on the handset.

#### Checking a composition timing sample offline

Run `python3 mobile/display/check-scene.py < timings.csv` with this header and exactly 48 numeric rows in sequence.

```csv
seq,hit,pack_us,pack_cpu_us,issue_us,read_us,ref_us,ref_cpu_us,wait_us,wait_cpu_us,compare_us,copy_us,panel_us,status,ready_us
```

Number frames from 1. Use 1 for a reference hit and 0 for a fresh reference. A successful frame has status 1. All durations are in microseconds. The CPU columns are thread time. GPU work and reference rendering can overlap inside the wait interval. Both `ready_us` and `panel_us` start at the beginning of preparation. The checker subtracts `pack_us` from `ready_us` to test the decision deadline. It validates timing consistency only. It has no access to pixels, device logs or hardware. Keep recordings private.

To check a longer run, use `python3 mobile/display/check-scene.py --stream < timings.csv`. Append the column `elapsed_ms` to the header above. For each row, append the time of the display acknowledgement in milliseconds relative to the first acknowledgement. Start at zero, then increase strictly. Use between 49 and 1,536 rows with a total span of at least 60 seconds and less than 2,000 seconds. A gap of 1,250 ms or more fails the check. The original decision deadline still applies to every row.

The reported rate uses the number of intervals divided by their total duration. Divide `rate_millihz` by 1,000 for acknowledged frames per second. The checker reports which frame preceded the longest gap and the nearest-rank 95th percentile for each timed step. `gap_p95_ms` gives the same percentile for the gaps between acknowledgements.

For each acknowledged frame with at least ten seconds of data remaining, the checker counts subsequent acknowledgements through the next ten seconds, including the right endpoint. `min_frames_10s` is the smallest count. Divide it by ten to get the lowest rate over these complete windows. A valid trace can still be slow. The check cannot identify the renderer, detect omitted frames with renumbered rows or prove the absence of visual errors.

#### Check net battery gain during a workload

Use `python3 mobile/check-charge-tail.py --net < samples.csv` with the battery fields below. Include every consecutive sample over the selected window, including any brief discharge. The checker requires at least one minute with the charger enabled, valid health and USB readings, a positive net gain and agreement within four percent between the counter and the signed current integral. It rejects counter jumps beyond the existing 3 A test bound plus one unit of rounding. It reports the number of positive battery-current samples and decreases in the counter. The stricter `--interval` check still rejects either event.

#### Check an anonymous USB input recording

Run `python3 mobile/check-usb-input.py < input.csv` offline. The exact header is `ms,request_ua,settled_ua,measured_ua`. Use elapsed milliseconds and microamps. Enter zero for a verified pre-request sample, then 400000 or 500000 for a fixed request. Use the USB input sensor for the final column. Battery current has a different meaning. Omit identifiers and any other fields.

The checker requires at least one minute under one request, with gaps no longer than three seconds. It reports startup and later readings above 500 mA separately. Exit code 1 flags a measured or settled value over 500 mA or a settled limit above the request. Exit code 2 indicates invalid data. Exit code 0 applies only to the sampled interval. The checker never contacts a phone.

#### Check an anonymous recording

For a continuous charging interval, run `python3 mobile/check-charge-tail.py --interval < samples.csv` with the same fields below. Select at least one minute of consecutive samples. The checker rejects changes in charging state, a backwards counter, nonnegative current, gaps over three seconds and disagreement above four percent. A pass measures net charge gain over that interval only. Use the default mode for a trace that includes a transition to Full.

Run `python3 mobile/check-charge-tail.py < samples.csv` offline. Use the exact header `ms,charging,enabled,ua,uah,temp_decic,usb_present,healthy`. Record elapsed milliseconds, state (1 for Charging and 0 for Full), charge permission, signed battery current in microamps, counter in microamp-hours, battery temperature in tenths of a degree, USB presence and good health. Use 1 for true and 0 for false. Exclude any other state or unknown measurement by rejecting that recording.

The check requires a continuous interval sampled at most three seconds apart. It compares the change in the counter with trapezoidal integration of the current. It ignores the first current reading at Full to allow one delayed conversion. Its four percent tolerance and temperature window describe this experiment only. A passing trace cannot establish battery safety. The tool has no hardware access and never changes a setting.

## Read the current state

On the compatible temporary RAM system, run the [read-only health report](../mobile/check-ram-health.sh) from the project directory.

```sh
sh mobile/check-ram-health.sh
```

The report prints memory, CPU, battery and temperature measurements, Wi-Fi carrier, service states, clock synchronization and storage checks. It refuses a different board or root layout. With the optional observer, it also reports the charger command, enable state, hardware stage and estimated CPU target. Stage 7 means disabled. A missing or invalid sample is unknown. A storage check passes only if both expected disks are read-only and their write and discard counters are zero. This point-in-time check cannot establish long-term stability or physical charging.

The [cycle sampler](../mobile/measure-evert-cycles.py) requires Python 3 on the two-core ARM64 test boot and access to hardware performance counters. It measures its own short bursts of computation, restores task affinity and leaves clock settings unchanged. Each sample is an estimate of an active rate. The idle and boost limits cannot be inferred from it.

Run the [temperature decision tests](../mobile/test-thermal-policy.sh) on a Linux build host with Bash. The test uses synthetic inputs and never changes device settings. Its thresholds are experimental workload limits for this test setup. They are unsuitable for charging control.

```sh
bash mobile/test-thermal-policy.sh --self-test
```
