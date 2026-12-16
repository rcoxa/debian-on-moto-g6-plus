#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Measure this task's active CPU cycles. No control of clocks or CPU policy."""
import ctypes
import fcntl
import os
from pathlib import Path
import platform
import statistics
import struct
import time


def check(ok):
    if not ok:
        raise RuntimeError("Unexpected Evert configuration or invalid measurement")


def thermal():
    fg = Path("/sys/class/power_supply/evert-battery")
    check(0 <= int((fg / "temp").read_text()) < 380 and int((fg / "capacity").read_text()) >= 55)
    temps = [int(p.read_text()) for p in Path("/sys/class/thermal").glob("thermal_zone*/temp")]
    check(len(temps) >= 10 and max(temps) < 58000)


def run():
    check(platform.machine() == "aarch64")
    check(b"motorola,evert" in Path("/proc/device-tree/compatible").read_bytes().split(b"\0"))
    check("overlay=tmpfs" in Path("/run/evert-native-netroot/ready").read_text().splitlines())
    check(Path("/sys/devices/system/cpu/online").read_text().strip() == "0-1")
    allowed = os.sched_getaffinity(0)
    check({0, 1}.issubset(allowed))
    # perf_event_attr v0, hardware CPU cycles with total enabled/running time.
    # Only this thread, initially disabled. Count userspace plus its own kernel time.
    attr = ctypes.create_string_buffer(64)
    struct.pack_into("<IIQQQQQ", attr, 0, 0, 64, 0, 0, 0, 3, 1)
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    try:
        for cpu in (0, 1):
            os.sched_setaffinity(0, {cpu})
            samples = []
            for _ in range(5):
                thermal()
                fd = libc.syscall(241, ctypes.byref(attr), 0, -1, -1, 8)
                if fd < 0:
                    print("perf_errno=" + str(ctypes.get_errno()))
                    raise RuntimeError("CPU cycle counter unavailable")
                try:
                    fcntl.ioctl(fd, 0x2400, 0)
                    start = time.thread_time_ns()
                    while time.thread_time_ns() - start < 24_000_000:
                        sum(range(500))
                    elapsed = time.thread_time_ns() - start
                    fcntl.ioctl(fd, 0x2401, 0)
                    cycles, enabled, running = struct.unpack("<QQQ", os.read(fd, 24))
                    check(0 < running <= enabled and running * 100 >= enabled * 98)
                    check(abs(elapsed - running) < elapsed * 0.08)
                    rate = round(cycles * 1000 / running)
                    check(100 < rate < 3000)
                    samples.append(rate)
                finally:
                    os.close(fd)
                time.sleep(0.12)
            print(f"cpu{cpu}_active_mhz={statistics.median(samples)} min={min(samples)} max={max(samples)} samples=5")
    finally:
        os.sched_setaffinity(0, allowed)
    thermal()


if __name__ == "__main__":
    run()
