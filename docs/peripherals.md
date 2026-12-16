# Peripheral experiments on the XT1926-8

These tests followed the [three Debian Mobile baseline sessions](validation.md). The results describe one phone on 15 December 2026. No image from this work is offered for installation.

## Integrated Debian Mobile

The updated temporary boot combined the managed watchdog, Wi-Fi, time synchronization and Phosh with the SLIMbus fix. The early RAM filesystem staged the ALSA profile and WirePlumber rule before the graphical session started. The playback check compared both files and the card profile with the expected contents. It did not install a profile or restart the audio session.

| Measurement | Integrated run |
| --- | --- |
| Headphone PCM | Two independent three-second streams of zeros, stereo S16_LE at 48 kHz over PipeWire, using `RW_INTERLEAVED` |
| Position in frames | 1,920 to 143,520 over 13 observations, then 5,760 to 142,080 over 12 observations |
| DSP over the whole session at the second close | Four starts, four stops, four acknowledged removals and four reconfigurations. No failed commands. The PCM closed after playback |
| Network and time | Wi-Fi reconnected. DNS, certificate verification and NTP passed. The RTC alarm was unchanged. The return timer drifted by 412 µs |
| Stability | 17 of 17 health checks passed. Minimum sampled available memory was 1,069,184 KiB. Highest sampled temperature was 42.4 °C. No out-of-memory kill or ADSP crash was observed |
| Return | The observed eMMC and microSD write and discard counters stayed at zero. The installed system returned and both boot partition digests matched the prior reference |

The phone used the existing read-only base with applications and [five additional packages](../mobile/peripheral-packages.tsv) in RAM. The resulting 951-package inventory passed the package audit. A separate full SquashFS with the same inventory and audio files passed offline checks only.

On a running lab system, `sh mobile/check-peripherals.sh` reports service states, profile presence and device counts. It requires no elevated privileges, requests no sensor readings and prints no device addresses. A file or node count cannot prove playback, pairing or image capture.

## Wired headset playback

### Diagnosing silent playback

During a listening test the external speaker produced no audible tones. A later test used digital silence with the screen in portrait and no sensor registry session. The headset PCM advanced from 1,440 to 142,560 frames while all ten checked Dynamic Audio Power Management (DAPM) widgets stayed off. A second silent stream reproduced the break. The codec's `Slim2 Playback` widget had one input and no connected output. Both `SLIMRX5` and `SLIMRX6` had no connected input.

The codec declares a maximum of two playback channels on Slim2. Linux checks the channel index against the stream's channel count in `dapm_update_dai_chan()`. Indices 4 and 5 fail that test for stereo. The [Slim2 playback change](../kernel/import-evert-slim2-playback.py) assigns indices 0 and 1 within the interface. It retains the physical receive ports, their enable bits, the capture path and the existing gain. The optional build check applies the change to a disposable copy of the pinned source.

We booted the patched kernel in RAM with the same device tree, kernel configuration, root filesystem and gain. With the display locked in portrait, a three-second stereo stream of zeros advanced from 11,040 to 140,160 frames across 12 observations. A separate five-second stream confirmed that both receive ports had an input from Slim2 and the left and right headphone paths were active.

| DAPM checks | Before playback | During playback | After the PCM closed |
| --- | --- | --- | --- |
| Original channel indices | 0 of 10 on | 0 of 10 on | 0 of 10 on |
| Corrected channel indices | 0 of 10 on | 10 of 10 on | 0 of 10 on |

PipeWire selected the headphone sink at 40% with mute off. The session recorded six successful SLIMbus starts and six matching removals, with no observed audio driver errors. All 12 health checks passed. Both USB and Wi-Fi responded in 137 paired samples before the controlled reboot. The observed storage write and discard counts stayed at zero and the boot partition digests matched after the installed OS returned.

**Listening test on 16 December.** Neither of the two Debian test tones was audible through a powered speaker connected to the jack. The accessory detection device had no bound driver and ALSA exposed no jack control. An active DAPM path cannot establish physical output.

In the installed comparison system, inserting and removing the plug paused media playback. The listener reported quieter audio with the plug inserted and clearer, louder audio after removal. The observed output remained on the internal speaker. This suggests a response to the plug but leaves the physical route unresolved.

### Earlier playback experiments

The standard mobile image registers a Cirrus Logic CS47L35 card and two PCMs. PipeWire initially offers a dummy output. A temporary ALSA UCM profile and a WirePlumber rule disabling memory-mapped access exposed a wired headphone sink. The DSP then rejected `DEVICE_START` on `SLIMBUS_5_RX` with error `-22`. Detection alone was insufficient.

The [experimental SLIMbus change](../kernel/import-evert-slim-ngd-teardown.py) asks the Qualcomm NGD manager to remove the channel and commit the reconfiguration on stream teardown. The change checks the Evert board and codec identity. Earlier A/B work showed that a generic close left the next PCM open failing. The comparison below used a separate RAM-boot kernel based on the earlier graphics test profile. It also differs from the mobile kernel in radio and watchdog setup.

| Test | Result on the separate audio kernel |
| --- | --- |
| PipeWire playback | Two separate three-second WAV streams of silence, stereo S16_LE at 48 kHz, using `RW_INTERLEAVED` |
| Hardware position | 13 running observations per stream. The first advanced from 1,920 to 141,600 frames and the second from 2,400 to 142,080 |
| DSP and channel teardown | Six successful device starts and stops, six acknowledged channel removals and six acknowledged reconfigurations. No failed start or DSP crash was observed |
| Return | 16 successful health checks, controlled reboot, unchanged boot partition digests |

This verifies digital delivery to the headset PCM. A silent stream cannot establish audible sound, jack behavior, speaker operation or microphone quality. No microphone recording was made. The integrated run above repeated the test with the mobile kernel and the audio configuration together.

The [ALSA UCM files](../mobile/audio/ucm2/conf.d/Moto_G6_Plus_He/) describe the two-channel playback route. The [WirePlumber rule](../mobile/audio/99-evert-headphones-rw-probe.conf) changes access mode only for the matching sink. These are lab inputs for review. Applying the UCM verb can unmute the analog path. Do not install the files as system defaults or wear headphones during initial tests.

The combined Bluetooth and media test kernel also completed a three-second silent playback. The PCM position advanced from 2,400 to 141,120 frames over 13 observations. The DSP acknowledged three starts, stops, channel removals and reconfigurations. The PCM closed and the test removed its temporary files.

## Sensors

The mobile kernel initially looks for a missing Qualcomm sensor registry. The auxiliary device number varies by kernel. A diagnostic located the single matching device, checked block protections, copied the phone's own calibration into RAM from a read-only mount with journal replay disabled, verified it and unmounted the source before starting the registry service. Calibration and raw readings stay private.

The DSP acknowledged subscriptions and cancellation. The first test collected 12 samples each from the accelerometer, gyroscope and magnetometer, plus one proximity and one light report. **Both this test and a control run subsequently failed.**

| Registry test | Time from first unmapped group request to fatal ADSP exception |
| --- | --- |
| Read five sensors and cancel subscriptions | 31.65 seconds |
| Keep the registry driver bound without requesting samples | 31.53 seconds |

Both runs reported the same five unmapped groups, a fatal `SNS_USAM` event and an RCU stall about 21 seconds later. The installed OS recovered both times. The control rules out sampling and driver removal as necessary triggers. The original registry experiment remains disabled.

### Corrected registry test

The [Evert lookup changes](../kernel/import-evert-sns-layout.py) handle five missing groups and four size differences for the tested layout. The last group ends exactly at the end of the file. The previous bounds check would reject that valid range. A host C test exercised all 65,536 possible IDs, including mismatched board and file-size conditions. The test uses no calibration bytes.

The next Mobile build changed only the registry driver source. The driver reported nine successful responses for eight distinct corrected IDs, including all five previously missing groups. No unmapped request was observed. The test waited 79 seconds before sampling. The manager delivered 12 observations each for acceleration, angular velocity and magnetic field, and one each for proximity and light. All five subscriptions were cancelled successfully.

Another silent headphone stream then advanced from 2,400 to 142,080 frames. The registry remained bound with Phosh, Wi-Fi and NTP active 263 seconds after the recorded start. No ADSP failure or RCU stall was observed. All 12 health checks passed and the device returned to the installed OS with its boot partition digests unchanged. The layout mismatch is a likely contributor to the earlier failure. The experiment does not isolate a single field or establish long-term stability.

These readings used the Qualcomm sensor manager. In this test the only Linux IIO device was the PMIC ADC. The sensor proxy exited normally and desktop rotation was unavailable.

### Accelerometer through Linux IIO

The next build added the SMGR core and accelerometer options. The [accelerometer change](../kernel/import-evert-smgr-accel.py) packs a full XYZ scan and a 64-bit timestamp. The pinned tree also builds the gyroscope object under the accelerometer option. Both devices exposed three buffered channels. The gyroscope buffer was idle, and only the accelerometer data path was tested through IIO.

The Debian sensor proxy detected the accelerometer, enabled its buffer and reported `HasAccelerometer=true`. A batch of 12 scans had valid padding, increasing timestamps and plausible gravity. Another silent playback advanced the PCM from 2,400 to 142,560 frames. Phosh, Wi-Fi and NTP remained active with no observed ADSP crash or RCU stall 260 seconds after registry startup.

**Automatic rotation is unstable.** In the first test, none of 137 D-Bus queries over 100 seconds returned a defined orientation while the phone appeared to be flat. Light and proximity remained unavailable through the desktop proxy.

The session returned a partial result because of this check. All 14 periodic health checks passed. The installed system returned and both boot partition digests matched the reference.

During a later supervised test the interface visibly turned, then went black. The kernel logged eight display frame event queue overflows. A separate turn with Wi-Fi and USB monitoring also ended in a freeze. Both network paths stopped responding in the same polling round before the host recorded USB disconnection. The last kernel messages showed timeouts while adjusting GPU memory bandwidth. The two sessions ended in unexpected restarts. The trigger remains unresolved. Keep the display in portrait and avoid rotation tests.

## Bluetooth

The baseline kernel disabled Bluetooth and loadable modules. The updated Mobile build includes the HCI stack and BlueZ 5.82 with automatic power-on disabled. The Bluetooth service and the D-Bus manager responded, with zero registered controllers. The temporary system did not include the device firmware pair.

The combined kernel registered the HCI UART H4 and Qualcomm protocols. The [interface probe](../kernel/evert-read-graph.c) opened an HCI control socket and received a valid response to Read Controller Index List. Both that response and sysfs reported **zero controllers**. The physical UART remained disabled. The IO supply routing and the PM660L pin-controlled power request need confirmation before enabling it. Firmware loading, radio operation and pairing remain untested.

## Cameras

The installed vendor kernel identified the [three image sensors](hardware.md). The baseline kernel disabled the media subsystem. Its live device tree disabled both the camera subsystem and the camera control interface (CCI).

The combined kernel enabled CAMSS without camera endpoints and kept CCI disabled. The read-only media query enumerated all 19 entities, 61 links, 19 interfaces and 44 pads. Linux exposed one media device, 13 subdevices and six video outputs. **Zero entities were image sensors.** The kernel substituted dummy regulators for missing `vdda` and `vdd_sec` supplies. No camera was opened for streaming and no image was captured.

The integrated build returned the same graph before and after audio playback. All six V4L2 nodes answered capability and format queries. Four factory slot descriptions share three CSI paths. An offline comparison traced the two CSI decoder supplies to PM660 L1 and PM660L L1. Other devices share both regulators. A disabled test tree resolved both references. It was never booted.

The pinned community tree provides an OV5675 driver. Its clock check requires 19.2 MHz, while all four factory slot descriptions request 24 MHz. Supply sequencing, clock configuration and endpoint wiring still need verification. No matching S5K2L7SA or S5K4H7 driver was found in the pinned tree's media I²C directory.

## Combined kernel boot test

The first transfer completed but the phone returned to fastboot before USB networking appeared. There was no fresh crash record. The kernel footprint plus its load offset exceeded 64 MiB by 128 KiB. A second build kept the same device tree and changed only one configuration option, disabling `CONFIG_KALLSYMS_ALL` while retaining function symbols. Its footprint plus offset was 2,228,224 bytes below 64 MiB. It reached native Debian, SSH and Phosh and provided the Bluetooth, media and third playback results above. A single successful boot cannot establish a bootloader size limit.

## Scope of the build check

The [optional host check](build.md#6-optional-peripheral-build) validates 17 ARM64 objects covering the [read-only PM660 observer](server.md#power-and-remaining-risks), SLIMbus, Q6 AFE, CS47L35, CS35L35, Qualcomm Bluetooth, CAMSS, OV5675, the sensor registry, SMGR and four IIO sensor drivers. It uses a fresh community kernel with a compile-only configuration. It does not reproduce the full device tree, lab kernel, user session, firmware or calibration. The speaker amplifier and camera sensors are never powered by the check.
