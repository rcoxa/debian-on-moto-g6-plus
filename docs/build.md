# Check the board build

This is a host-side compilation test. It builds the Evert device tree and the ARM64 objects for the Tianma panel and the PM660L LCD bias driver. The test uses no USB connection, phone credentials, Android images or firmware.

## 1. Choose a build host

| Host | Tools verified | Result |
| --- | --- | --- |
| Native Debian 13 x86-64 | GCC 14.2.0 for AArch64, Python 3.13.5, GNU Make 4.4.1, device-tree-compiler 1.7.2 | ARM64 board and driver compilation |
| Windows 11 Pro x64 with WSL2, Ubuntu 24.04.4 LTS x86-64 | AArch64 GCC 13.3.0, Python 3.12.3, device-tree-compiler 1.7.0 | Same three targets via the batch launcher, using a local verified archive |
| Windows 11 Pro x64 directly | Python 3.14.7 | Offline checks only |

The target is ARM64. The lab ran Debian 13.8 arm64 with a separate experimental Linux 7.3.6 build. These instructions build three components. They do not reconstruct the complete lab kernel, root filesystem or a boot image. No phone, ADB, driver, USB cable or bootloader change is needed. Allow several GiB of free Linux disk space for the expanded kernel and temporary build files. Ensure the temporary filesystem allows execution.

## 2. Install dependencies in Linux

Use a normal Linux account with Python 3.10 or later. On Debian or Ubuntu, including inside WSL, run the following commands in a Linux shell.

```sh
sudo apt-get update
sudo apt-get install git make gcc gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu \
    build-essential python3 flex bison bc libssl-dev libelf-dev \
    device-tree-compiler pkg-config tar curl ca-certificates
```

## 3. Run the build

### Native Linux

Copy the HTTPS clone URL from the repository's **Code** menu. Replace the quoted placeholder below with that URL. Use a clean checkout. Do not run the build as root.

```sh
git clone "REPLACE_WITH_HTTPS_CLONE_URL" evert
cd evert
bash build.sh
```

[build.sh](../build.sh) runs the offline tests, fetches the pinned kernel archive over HTTPS, checks its SHA-256 before extraction and builds the targets in a temporary directory. It never invokes a USB tool. By default the results are checked and discarded. To keep a local copy, choose a **new** directory with an existing parent.

```sh
EVERT_OUT="$HOME/evert-objects" JOBS=2 bash build.sh
(cd "$HOME/evert-objects" && sha256sum -c SHA256SUMS)
```

The outputs are `sdm630-motorola-evert.dtb`, `panel-motorola-evert-tianma.o`, `evert-pm660l-lcdb.o` and a local checksum list. Never flash any of them.

### Windows

1. Clone the repository using Git for Windows or extract the source ZIP on a local drive. Enter the directory containing [build.bat](../build.bat). Keep the shell scripts in LF format.
2. For offline checks only, install [Python for Windows](https://www.python.org/downloads/windows/) 3.10 or newer. Run `.\build.bat check` in PowerShell. This path works without WSL.
3. For ARM64 compilation, use an existing Debian or Ubuntu WSL2 distribution. Check its name with `wsl --list --verbose`. If needed, follow [Microsoft's WSL setup](https://learn.microsoft.com/en-us/windows/wsl/install), for example `wsl --install -d Ubuntu-24.04` from an administrator terminal, then restart if prompted. Create a normal Linux account on first launch. Run step 2 of this guide inside the Linux distribution.
4. Return to PowerShell in the project directory and choose **one** of the following commands according to the installed distribution.

```powershell
.\build.bat Ubuntu-24.04
.\build.bat Debian
```

Double-clicking the batch file also opens a menu. If the distribution defaults to root, select an existing unprivileged account with the `EVERT_WSL_USER` environment variable. The launcher does not create accounts, install distributions or forward USB. To reuse a local archive, give its absolute **Linux** path as a second argument, for example `.\build.bat Ubuntu-24.04 /tmp/kernel.tar.gz`. The WSL build uses a Linux temporary directory. To keep outputs, use the Linux command with `EVERT_OUT` inside WSL.

## 4. Reuse sources or troubleshoot

Pass a verified archive or a clean, pinned checkout as the first argument to `bash build.sh` to skip downloading. Choose a temporary directory outside that checkout. To download and verify the archive manually, run the following commands in Linux.

The public upstream archive used for the check was 270,494,044 bytes. Choose a new destination outside this repository.

```sh
rev=0118400a8373373d698f86f4a123f190d423a7ca
archive="$HOME/linux-$rev.tar.gz"
test ! -e "$archive" && curl -fL "https://codeload.github.com/sdm660-mainline/linux/tar.gz/$rev" -o "$archive"
printf '%s  %s\n' b7f3dffed22bff1a801d38901c61bc8943d6e5a6564ff299a7df97ef839fed6e "$archive" | sha256sum -c -
JOBS=4 bash build.sh "$archive"
```

The build script checks the compressed archive hash before extracting it. If a regenerated archive has different bytes, use the Git path below. Keep the pinned revision unchanged.

### Alternative for an existing or new Git checkout

Set `LINUX` to a directory outside this repository. Skip the clone and checkout steps if a clean copy of this revision already exists.

```sh
export LINUX="$HOME/src/linux-evert"
git clone --filter=blob:none --single-branch --branch sdm660-7.3.y --no-checkout https://github.com/sdm660-mainline/linux.git "$LINUX"
git -C "$LINUX" checkout --detach 0118400a8373373d698f86f4a123f190d423a7ca
python3 tests/check.py
JOBS=4 bash kernel/check-build.sh "$LINUX"
```

The script checks the revision and copies the source into a unique temporary directory. It integrates the two drivers, assembles the board description and asks Kbuild for just three targets. It verifies the DTB compatible strings and the object architecture before removing its temporary directory. You can select the build volume by setting `TMPDIR`.

Successful output ends with

```text
Board: Motorola Moto G6 Plus (evert PVT1)
OK: device tree, Tianma HX8399 panel and PM660L display bias objects.
```

The Git path checks the commit and working tree and builds a separate export. The archive path was tested on the Debian host.

## 5. Interpret the result

The selected device tree fragments and C drivers compile together against the pinned community source. The fragments cover LCD bias, display, touch, GPU, Wi-Fi and microSD. The base board file was originally written for early headless work. This check does not build the entire kernel, initialize radios, package a boot image or reproduce the [full hardware run](validation.md). No output from this check should be flashed.

The [mobile package list](../mobile/apps.txt) contains direct APT requests on top of an existing Debian arm64 Phosh base. The [inventory](../mobile/packages-2026-12-15.tsv) includes dependencies and versions from the test. It is a record of a particular installation. Repositories change and a fresh APT transaction can resolve different versions.

## 6. Optional peripheral build

The test includes the [buffered accelerometer changes](../kernel/import-evert-smgr-accel.py). The gyroscope Makefile in the pinned source uses the accelerometer option. An object build alone cannot verify which sensors work on the handset.

On Debian, run this independent check from the repository root with the verified archive from step 4. It needs a fresh temporary source copy and several GiB of free space. The first three targets are tested separately by `build.sh`.

```sh
bash kernel/check-peripheral-build.sh "$archive"
```

The [peripheral script](../kernel/check-peripheral-build.sh) applies the SLIMbus, [CS47L35 playback](../kernel/import-evert-slim2-playback.py) and sensor changes to a disposable copy, checks the [configuration](../kernel/peripheral-compile.config) and verifies 17 AArch64 objects. The [PM660 observer](../kernel/evert-pm660-input.inc) is built into the fuel gauge object for this check. The script also compiles the USB and battery state functions for the host and exercises them with synthetic inputs. The board configuration stays unchanged. The [sensor checker](../kernel/import-evert-sns-layout.py) also uses the host C compiler for synthetic bounds and device selection tests. It requires an executable temporary directory. No calibration or phone is needed. The final line is `ARM64 object validation passed.` This check does not link or package a kernel. See [what the phone actually ran](peripherals.md) before interpreting this check. Do not use this fragment as a phone configuration.

## 7. Build the optional interface probe

The [read-only probe](../kernel/evert-read-graph.c) checks whether the kernel answers a Bluetooth management request for the controller count and whether the Qualcomm media graph can be enumerated. It prints counts, never controller addresses or camera frames. To cross-compile it on Debian with the ARM64 C library development files installed, run the following from the repository root.

```sh
work=$(mktemp -d)
aarch64-linux-gnu-gcc -std=c11 -O2 -Wall -Wextra -Werror -static \
  kernel/evert-read-graph.c -o "$work/evert-read-graph"
aarch64-linux-gnu-readelf -h "$work/evert-read-graph" | grep AArch64
```

This step ends at compilation. The resulting program requires an ARM64 Linux session with permission to open the HCI control socket and read the media graph. A successful query with zero controllers or sensors only confirms that the kernel interface responded.
