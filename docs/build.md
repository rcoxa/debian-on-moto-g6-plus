# Check the board build

This is a host-side compilation test. It builds the Evert device tree and the ARM64 objects for the Tianma panel and the PM660L LCD bias driver. The test uses no USB connection, phone credentials, Android images or firmware.

## Requirements

The verified host ran Debian 13 on x86-64 with GCC 14.2.0 for AArch64, Python 3.13.5 and device-tree-compiler 1.7.2. Allow room for the kernel checkout, one temporary source copy and the object directory. Choose a scratch directory outside the kernel checkout.

On Debian, install the build dependencies with your usual package manager.

```sh
sudo apt-get install git make gcc gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu \
    build-essential python3 flex bison bc libssl-dev libelf-dev \
    device-tree-compiler pkg-config tar curl
```

## Run the check

Run from the project root as an ordinary user. The archive used for the build check was 270,494,044 bytes. Save it outside this repository.

```sh
rev=0118400a8373373d698f86f4a123f190d423a7ca
archive="$HOME/linux-$rev.tar.gz"
curl -fL "https://codeload.github.com/sdm660-mainline/linux/tar.gz/$rev" -o "$archive"
printf '%s  %s\n' b7f3dffed22bff1a801d38901c61bc8943d6e5a6564ff299a7df97ef839fed6e "$archive" | sha256sum -c -
python3 tests/check.py
JOBS=4 bash kernel/check-build.sh "$archive"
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

## What this proves

The selected device tree fragments and C drivers compile together against the pinned community source. The fragments cover LCD bias, display, touch, GPU, Wi-Fi and microSD. The base board file was originally written for early headless work. This check does not build the entire kernel, initialize radios, package a boot image or reproduce the [full hardware run](validation.md). No output from this check should be flashed.

The [mobile package list](../mobile/apps.txt) contains direct APT requests on top of an existing Debian arm64 Phosh base. The [inventory](../mobile/packages-2026-12-15.tsv) includes dependencies and versions from the test. It is a record of a particular installation. Repositories change and a fresh APT transaction can resolve different versions.
