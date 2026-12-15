# Peripheral experiments on the XT1926-8

These tests ran separately from the [three Debian Mobile baseline sessions](validation.md). The results describe one phone on 15 December 2026. No image from this work is offered for installation.

## Wired headset playback

The standard mobile image registers a Cirrus Logic CS47L35 card and two PCMs. PipeWire initially offers a dummy output. A temporary ALSA UCM profile and a WirePlumber rule disabling memory-mapped access exposed a wired headphone sink. The DSP then rejected `DEVICE_START` on `SLIMBUS_5_RX` with error `-22`. Detection alone was insufficient.

The [experimental SLIMbus change](../kernel/import-evert-slim-ngd-teardown.py) asks the Qualcomm NGD manager to remove the channel and commit the reconfiguration on stream teardown. The change checks the Evert board and codec identity. Earlier A/B work showed that a generic close left the next PCM open failing. The comparison below used a separate RAM-boot kernel based on the earlier graphics test profile. It also differs from the mobile kernel in radio and watchdog setup.

| Test | Result on the separate audio kernel |
| --- | --- |
| PipeWire playback | Two separate three-second WAV streams of silence, stereo S16_LE at 48 kHz, using `RW_INTERLEAVED` |
| Hardware position | 13 running observations per stream. The first advanced from 1,920 to 141,600 frames and the second from 2,400 to 142,080 |
| DSP and channel teardown | Six successful device starts and stops, six acknowledged channel removals and six acknowledged reconfigurations. No failed start or DSP crash was observed |
| Return | 16 successful health checks, controlled reboot, unchanged boot partition digests |

This verifies digital delivery to the headset PCM. A silent stream cannot establish audible sound, jack behavior, speaker operation or microphone quality. No microphone recording was made. The mobile image still needs the kernel change and the audio session configuration together.

The [ALSA UCM files](../mobile/audio/ucm2/conf.d/Moto_G6_Plus_He/) describe the two-channel playback route. The [WirePlumber rule](../mobile/audio/99-evert-headphones-rw-probe.conf) changes access mode only for the matching sink. These are lab inputs for review. Applying the UCM verb can unmute the analog path. Do not install the files as system defaults or wear headphones during initial tests.

The combined Bluetooth and media test kernel also completed a three-second silent playback. The PCM position advanced from 2,400 to 141,120 frames over 13 observations. The DSP acknowledged three starts, stops, channel removals and reconfigurations. The PCM closed and the test removed its temporary files.

## Sensors

The mobile kernel initially looks for a missing Qualcomm sensor registry. The auxiliary device number varies by kernel. A diagnostic located the single matching device, checked block protections, copied the phone's own calibration into RAM from a read-only mount with journal replay disabled, verified it and unmounted the source before starting the registry service. Calibration and raw readings stay private.

The DSP acknowledged subscriptions and cancellation. The first test collected 12 samples each from the accelerometer, gyroscope and magnetometer, plus one proximity and one light report. **Both this test and a control run subsequently failed.**

| Registry test | Time from first unmapped group request to fatal ADSP exception |
| --- | --- |
| Read five sensors and cancel subscriptions | 31.65 seconds |
| Keep the registry driver bound without requesting samples | 31.53 seconds |

Both runs reported the same five unmapped groups, a fatal `SNS_USAM` event and an RCU stall about 21 seconds later. The installed OS recovered both times. The control rules out sampling and driver removal as necessary triggers. It does not prove that an unmapped group caused the crash. The lab has suspended these tests pending a review of registry requests and response formats. Automatic rotation and proximity behavior are unsafe to rely on.

## Bluetooth

The standard mobile kernel has Bluetooth and loadable kernel modules disabled. The test filesystem also lacks BlueZ utilities and the expected Qualcomm firmware pair.

The combined kernel registered the HCI UART H4 and Qualcomm protocols. The [interface probe](../kernel/evert-read-graph.c) opened an HCI control socket and received a valid response to Read Controller Index List. Both that response and sysfs reported **zero controllers**. The physical UART remained disabled. The IO supply routing and the PM660L pin-controlled power request need confirmation before enabling it. Firmware loading, radio operation and pairing remain untested.

## Cameras

The installed vendor kernel successfully identified the [three image sensors](hardware.md). The standard mobile kernel disables the media subsystem. Its live device tree disables both the camera subsystem and the camera control interface (CCI).

The combined kernel enabled CAMSS without camera endpoints and kept CCI disabled. The read-only media query enumerated all 19 entities, 61 links, 19 interfaces and 44 pads. Linux exposed one media device, 13 subdevices and six video outputs. **Zero entities were image sensors.** The kernel substituted dummy regulators for missing `vdda` and `vdd_sec` supplies. No camera was opened for streaming and no image was captured.

The pinned community tree provides an OV5675 driver. Its current clock check requires 19.2 MHz, while the factory camera slot descriptions request 24 MHz. The power supply mapping, clock configuration and endpoint wiring must be resolved before attempting sensor activation. No matching S5K2L7SA or S5K4H7 driver was found in the pinned tree's media I²C directory.

## Combined kernel boot test

The first transfer completed but the phone returned to fastboot before USB networking appeared. There was no fresh crash record. The kernel footprint plus its load offset exceeded 64 MiB by 128 KiB. A second build kept the same device tree and changed only one configuration option, disabling `CONFIG_KALLSYMS_ALL` while retaining function symbols. Its footprint plus offset was 2,228,224 bytes below 64 MiB. It reached native Debian, SSH and Phosh and provided the Bluetooth, media and third playback results above. A single successful boot cannot establish a bootloader size limit.

## Scope of the build check

The [optional host check](build.md#6-optional-peripheral-build) validates 15 ARM64 objects covering SLIMbus, Q6 AFE, CS35L35, Qualcomm Bluetooth, CAMSS, OV5675, the sensor registry, SMGR and four IIO sensor drivers. It uses a fresh community kernel with a compile-only configuration. It does not reproduce the full device tree, lab kernel, user session, firmware or calibration. The speaker amplifier and camera sensors are never powered by the check.
