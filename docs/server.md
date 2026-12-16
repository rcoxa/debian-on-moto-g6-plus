# Server tests on the Moto G6 Plus

We tested one XT1926-8 on 16 December 2026. The phone ran Debian in RAM with Phosh in portrait, the GPU active and two CPU cores online. The installed system remained available for recovery.

## What survives a reboot?

Earlier server runs loaded a Wi-Fi profile by mounting the installed system image read-only. Two subsequent RAM boots connected using an encrypted native profile without mounting the Droidian image. The phone opened the profile in temporary memory and accepted a wireless SSH login before loading the extra desktop applications. A separate native record and the base filesystem still live on internal storage. Network changes disappear on reboot.

A Linux host still sends the temporary boot image and later supplies the extra desktop applications. The private image contains device-specific authentication material. The public repository omits this image, the profile importer, network credentials and host configuration.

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

The native kernel lacks a configured charging path. Its generic charger driver requires a battery reference and does not interpret the board's Motorola temperature table. The original software also uses a separate board current limit. **Keep a working recovery and charging path.** The current RAM system cannot safely replace the installed system.

### CPU and temperature

Short per-thread cycle counts showed active rates close to 1.67 GHz on both online cores. Both cores used three idle states. There was no CPU frequency policy or CPU cooling link. The hardware performance controller used by the original system has a different register layout from the generic kernel driver.

A temporary service watched twelve thermal zones and the battery gauge. Synthetic temperature transitions exercised the real application CPU budget at 120% and 60% of one core. The display dimmed in two steps and both settings returned to their initial values. SSH stayed outside the application budget. This test did not heat the battery deliberately or validate physical thermal throttling.

### Native profile follow-up

The first native profile run accepted four wireless logins. One of 25 primary health checks found a lost carrier. The immediate retry and the next scheduled check passed. This run failed the uninterrupted connectivity requirement.

The next boot added the battery observer. All 32 scheduled checks succeeded on the first attempt during a seven-minute window. Seven wireless SSH logins reached the same boot. The carrier loss counter did not increase during sampling. The thermal service recorded a peak of 41.8 °C and battery readings stayed between 30.3 and 30.8 °C. Both protected disks recorded zero write and discard operations. The installed system returned by software with both boot partitions unchanged. These short runs do not establish continuous server availability.

### Full Debian root

The phone still booted a small read-only base. A separate full root contains 951 installed packages. Under ARM64 emulation on the build host, the package versions matched the inventory and the dynamic loader resolved the dependencies of eleven programs. The browser, editor and network tools responded to version queries. We prepared an offline initramfs change for the preinstalled network, audio and time services. This full root has yet to boot on the phone. The installed system remains necessary for the tested recovery procedure.

## Read the current state

On the compatible temporary RAM system, run the [read-only health report](../mobile/check-ram-health.sh) from the project directory.

```sh
sh mobile/check-ram-health.sh
```

The report prints memory, CPU, battery and temperature measurements, Wi-Fi carrier, service states, clock synchronization and storage checks. It refuses a different board or root layout. A missing reading is unknown. A storage check passes only if both expected disks are read-only and their write and discard counters are zero. This point-in-time check cannot establish long-term stability or physical charging.

The [cycle sampler](../mobile/measure-evert-cycles.py) requires Python 3 on the two-core ARM64 test boot and access to hardware performance counters. It measures its own short bursts of computation, restores task affinity and leaves clock settings unchanged. Each sample is an estimate of an active rate. The idle and boost limits cannot be inferred from it.

Run the [temperature decision tests](../mobile/test-thermal-policy.sh) on a Linux build host with Bash. The test uses synthetic inputs and never changes device settings. Its thresholds are experimental workload limits for this test setup. They are unsuitable for charging control.

```sh
bash mobile/test-thermal-policy.sh --self-test
```
