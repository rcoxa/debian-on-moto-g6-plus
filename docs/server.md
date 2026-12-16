# Server tests on the Moto G6 Plus

We tested one XT1926-8 on 16 December 2026. The phone ran Debian in RAM with Phosh in portrait, the GPU active and two CPU cores online. The installed system remained available for recovery.

## What survives a reboot?

The same boot image can bring up Wi-Fi, key-based SSH and network time without a desktop login or an application upload. At every start, the phone reads one existing Wi-Fi profile from the installed system in a private, read-only mount and copies it into temporary memory. The mount is detached before the connection starts. Changes to this copy disappear on reboot. Removing the installed system would also remove a dependency of this test.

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

The battery reported 100% with USB power present. Active charging, runtime on battery, CPU thermal throttling and suspend with resume remain unverified. The tested image disables the charger driver and lacks the battery reference that the driver requires. The original board configuration uses a separate current limit and a Motorola temperature table. The native driver does not read this table directly. Keep the installed recovery path intact.

## Read the current state

On the compatible temporary RAM system, run the [read-only health report](../mobile/check-ram-health.sh) from the project directory.

```sh
sh mobile/check-ram-health.sh
```

The report prints memory, CPU, battery and temperature measurements, Wi-Fi carrier, service states, clock synchronization and storage checks. It refuses a different board or root layout. A missing reading is unknown. A storage check passes only if both expected disks are read-only and their write and discard counters are zero. This point-in-time check cannot establish long-term stability or physical charging.
