# Hardware validation · 15 December 2026

One Motorola Moto G6 Plus XT1926-8, Brazilian retail, PVT1. Linux `7.3.6-evert-probe`, Debian 13.8 arm64, Phosh 0.46.0, Phoc 0.46.0, NetworkManager 1.52.1. All three temporary sessions used two online CPU cores. The [architecture notes](architecture.md) explain the lab-only parts of the setup.

## Measured results

This table covers the three baseline sessions only. The later [audio, sensor, Bluetooth and camera experiments](peripherals.md) include a failed session and a different diagnostic kernel. They are excluded from the baseline counts.

| Observation | Run 1 | Run 2 | Run 3 |
| --- | ---: | ---: | ---: |
| Observation window after setup | 360 s | 255 s | 155 s |
| Approximate wait for Wi-Fi IPv4 after profile load | 4 s | 4 s | 6 s |
| Time source | USB, then NTP | NTP only | NTP only |
| Successful periodic health checks | 33 / 33 | 22 / 22 | 13 / 13 |
| Lowest sampled available memory, KiB | 1,089,264 | 1,045,204 | 1,294,720 |
| Highest sampled thermal reading | 41.4 °C | 41.8 °C | 43.0 °C |
| Out-of-memory kills observed | 0 | 0 | 0 |
| Final eMMC and microSD write and discard counters | 0 | 0 | 0 |
| Both boot partition hashes unchanged | Yes | Yes | Yes |
| Returned to installed system | Yes | Yes | Yes |

The one-second Wi-Fi polls start after loading the profile. They exclude kernel and radio startup. In runs 2 and 3 the system date jumped from April to December over Wi-Fi. The RTC counter advanced normally, the wake alarm stayed unchanged and DNS, TLS 1.3 and an HTTPS request to Debian succeeded. The raw clock still starts with the wrong date. Newly entered networks and files on the overlay disappear at reboot.

The first run used the host to set the clock before NTP took over. A detailed time-service query timed out. Subsequent checks used the synchronization marker, the kernel state and service events. In run 2 a literal comparison of the return timer failed after a 410 µs change. A revised check allowed at most 50 ms of drift while still checking the RTC and alarm. It passed three times in that session. Run 3 passed the integrated check with 1,033 µs of drift.

## User experience

- A separate hands-on test confirmed Goodix touch input while joining a network through Phosh.
- GNOME Web 48.5, Text Editor 48.3, Nautilus 48.3 and Calculator 48.1 opened windows. Calculator evaluated 12 × 12 as 144. UTF-8 file creation and reading passed on the RAM overlay.
- A local browser test observed HTML loading, JavaScript, layout, visibility, focus and a frame callback. The system separately reached the Debian website with HTTP 200 and certificate verification. Long browsing sessions and on-screen typing across applications remain to be tested.
- The Debian environment contained 946 installed packages. It included Evince, Loupe, Totem, Geary, Maps, Weather, Clocks, Sound Recorder, File Roller, System Monitor, Contacts, Calendar, Calls and Chatty. Most applications only passed presence checks.

## Baseline hardware issues

This table records the **original baseline**. The [integrated Mobile results](peripherals.md#integrated-debian-mobile) supersede its audio, Bluetooth and camera observations. See the [sensor tests](peripherals.md#sensors) before working on sensor support.

| Area | Observed | Next useful test |
| --- | --- | --- |
| Audio | ADSP running, one ALSA card and two PCMs. UCM import failed. PipeWire listed a dummy output and no source. | Check the card identifier and profile search path, then test playback and capture at low gain. |
| Bluetooth | No HCI device | Verify controller enumeration and firmware loading. |
| Cameras | No V4L2 video device | Validate sensor identification and the media graph. |
| Sensors | Only the PMIC ADC appeared in IIO. Sensor registry loading failed. | Check the sensor service and registry provenance. |
| Cellular and GNSS | ModemManager inactive. No cellular or GPS fix demonstrated. | Separate modem detection, SIM status, network registration and position tests. |
| Power and CPU | Battery telemetry and two cores online | Measure charging, suspend, resume, thermals and additional cores. |
| Storage | eMMC and microSD protected during native sessions | Develop a recoverable persistence design before permanent installation. |

## Public build record

The application bundle was replayed on a fresh base before hardware testing. The full SquashFS later passed both an offline inventory check and a [separate physical test](server.md#full-debian-root). The newer runs are outside the baseline counts above. Private artifacts and their digests are omitted.

| Public file | Bytes | SHA-256 |
| --- | ---: | --- |
| [Package inventory](../mobile/packages-2026-12-15.tsv) | 38234 | `cde45cac486080839d7e7e0aeb5b71e7f4904f1d640b3d60808a222c945a959d` |
