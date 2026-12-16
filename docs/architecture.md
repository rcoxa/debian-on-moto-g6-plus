# How the phone boots in the lab

The phone runs Debian arm64 directly on the Snapdragon 630. The native session uses Linux drivers, systemd, NetworkManager, Phoc and Phosh. A separate Droidian installation provides the current recovery path and a saved Wi-Fi profile. Its Android compatibility services are outside the native Debian runtime.

## Temporary path with a separate application layer

1. A Linux host checks the target and the size and SHA-256 of the reviewed selector. The test unit already has an unlocked Motorola bootloader and a prepared internal layout.
2. A temporary U-Boot selector starts the device-specific kernel and initramfs. The lab uses a [community U-Boot tree](https://github.com/sdm660-mainline/u-boot/commit/608a227567373f0274617e8829398fb0c1f1c1a5) with local changes.
3. Early userspace copies a verified SquashFS from internal storage to RAM, releases the storage mount and uses a tmpfs-backed overlay. The storage devices remain read-only in native Linux. The root filesystem needs no NBD server.
4. USB NCM provides a connection to the host. The host checks the pinned SSH identity and the storage state, then supplies the verified application package. The running system extracts files into the RAM overlay.
5. The original lab helper opened the installed system image to import a Wi-Fi profile. The later power tests used an encrypted profile in the temporary boot and a separate native unlocking record on internal storage. A private service opens the profile in RAM. The system can connect before the host supplies extra applications. Both experiments discard network changes at reboot.
6. Once online, `systemd-timesyncd` sets the system clock. The test checks DNS, TLS, the watchdog, the RTC alarm and the monotonic return timer.
7. A controlled reboot discards the overlay and returns the test unit to its installed system. The host compares the boot partition hashes before and after.

## Full root over USB

The [later test](server.md#full-debian-root) uses a different path. The Linux host sends a temporary boot image. Early userspace starts USB networking, checks storage protection and accepts one compressed root over authenticated SSH. The receiver checks the length and digest before mounting the SquashFS in RAM with a temporary writable overlay. Applications are already present. The host can stop serving files after the transfer.

The handset still needs a host for the next boot and a working installed system for recovery and charging. The lab also depends on board-specific files and a local record used to unlock the encrypted network profile. Changes in the overlay disappear at reboot.

## Reproducibility boundary

The [host build](build.md) covers selected kernel components. The lab also uses a custom selector, additional kernel changes, a tailored initramfs, private authentication material, GPU and radio firmware, device-specific calibration and a particular storage layout. These inputs are absent from this snapshot. A stock handset cannot follow the temporary boot path by cloning this repository alone.

A self-contained release still needs persistent storage for user data and Wi-Fi settings, a tested recovery procedure and verified firmware sourcing.

## Rendering

Phoc uses the Adreno 508. The original GNOME Web launch crashed with SIGSEGV on the test build. The [launcher](../mobile/evert-web) sets `GSK_RENDERER=cairo` and `WEBKIT_DISABLE_DMABUF_RENDERER=1` only for GNOME Web. The window stayed open and a local page reported a visible, focused document and an animation frame. This observation does not isolate the underlying cause or establish compatibility with all sites.
