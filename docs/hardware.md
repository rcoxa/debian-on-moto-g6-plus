# Exact test unit and component inventory

Only one **Motorola Moto G6 Plus XT1926-8** was tested. Use this list to rule out a mismatch. A complete match still cannot establish compatibility or guarantee recovery. **Stop on a mismatch or an unknown part.** This includes other phones called `evert`, repair-shop replacement assemblies and other XT1926 suffixes.

## What the test phone reported

The evidence comes from the running Android system, its selected device tree, boot logs and native Linux tests. A controller named by a driver can represent a family of parts. A line in this table does not imply that the feature works in Debian.

| Part | Manufacturer and model or interface | Evidence and limits |
| --- | --- | --- |
| Product | Motorola Moto G6 Plus, XT1926-8, `evert`, Brazilian retail `retbr` | Android properties and boot configuration. PVT1 board, hardware revision `0xC100`, A/B layout, Motorola MBM 3.0 bootloader family. |
| Processor | Qualcomm Snapdragon 630, SDM630, ARM64, eight Arm Cortex-A53 cores | Board DT and Android CPU inventory. Only two cores were online during the recorded native sessions. |
| Graphics | Qualcomm Adreno 508 | Android renderer and native FD508 compositor. A shared SDM660 software tree also covers SDM630. |
| RAM | 4 GB class | Linux saw 3,662,104 KiB usable. The device family lists LPDDR4X. The chip vendor and package number are unconfirmed. |
| Internal storage | Samsung DH6DMB eMMC, 64 GB class | Storage description and MMC enumeration, 58.2 GiB visible. DH6DMB is a product name shared by many chips. |
| Removable storage | microSD, second SD host | Read-only detection. Card model, identifiers and contents are immaterial. |
| Screen | Tianma 5.93-inch LCD, Himax HX8399 controller family, MIPI DSI video mode, 1080 × 2160 at 60 Hz | Selected panel `mipi_mot_vid_tianma_1080p_593` and [panel driver](../kernel/panel-motorola-evert-tianma.c). Other panels require their own initialization. |
| Touch | Goodix GT917D, GT9xx family, I²C, ten slots | Input device and runtime controller report. The factory tree also describes a FocalTech alternative. That option was inactive on this unit. |
| Power and display voltage | Qualcomm PM660 and PM660L, QPNP SMB2 charger and Gen3 fuel gauge | Device tree and telemetry. [PM660L LCD bias driver](../kernel/evert-pm660l-lcdb.c). Charging limits and thermal policy need further validation. |
| Battery profile | JT40, ATL, 3,200 mAh | The installed OS selected the JT40-ATL battery profile. A software profile cannot authenticate the installed cell or measure its present capacity. |
| Camera modules | Samsung S5K2L7SA, [OmniVision OV5675](https://www.ovt.com/products/ov5675/), Samsung S5K4H7 | Three registered sensor subdevices in the installed vendor kernel, each with a successful probe. No image was collected. Native Debian camera capture remains unavailable. |
| Audio | Cirrus Logic CS47L35 Madera codec over SPI, CS35L35 speaker amplifier | Selected tree and Android interrupts. The lab uses Qualcomm DSP and SLIMbus audio paths. Codec presence alone does not demonstrate sound. |
| Motion | Bosch BMI160 accelerometer and gyroscope | Android sensor HAL. Qualcomm sensor services mediate access. |
| Compass | AKM AK09918 magnetometer | Android sensor HAL. |
| Light and proximity | Eminent EPL259x family | Android sensor HAL. The last digit was not reported. |
| Wi-Fi | Qualcomm WCN3990, native `ath10k_snoc` | Android platform description and native network tests. |
| Bluetooth | Qualcomm UART controller, APACHE firmware family | Android firmware and transport trace. The native driver mapping is under investigation. A Wi-Fi chip label alone cannot select the Bluetooth firmware. |
| Fingerprint | FPC, `fpc1020` driver family | Android binding and interrupt name. Exact die and native operation remain unverified. |
| NFC | NCI controller, `qcom,nq-nci` binding | Enabled in the factory hardware description. The binding does not establish a precise chip number. |
| USB | USB-C connector, Qualcomm QUSB2 PHY and Synopsys DWC3 controller | [Board source](../kernel/sdm630-motorola-evert.dts) selects USB 2.0 high-speed peripheral mode. |

## Family information and missing part numbers

The [LineageOS Evert device record](https://github.com/LineageOS/lineage_wiki/blob/main/_data/devices/evert.yml) covers several regional variants. It lists a 3,200 mAh battery, 12 MP rear camera, 5 MP depth camera and 8 MP front camera. These are family ratings. The device tree includes more than one battery supplier profile. The camera sensor names above come from the selected drivers on this phone. Lens and actuator part numbers, cellular components, GNSS and haptics remain unverified.

Component product names, shared IDs and board revisions help identify compatibility. Individual serials, storage CIDs, IMEIs, radio addresses, unlock strings, biometric data, calibration and private file fingerprints are excluded. No teardown or public dump is needed. See the [private checks](prerequisites.md) and [reporting guidelines](../CONTRIBUTING.md).
