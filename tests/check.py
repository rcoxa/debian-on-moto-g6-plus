#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run offline checks of the public Evert snapshot with the standard library."""

import hashlib
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / "kernel"
MOBILE = ROOT / "mobile"


def read(path):
    return path.read_text(encoding="utf-8")


class Snapshot(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix" and shutil.which("aarch64-linux-gnu-gcc")
                         and shutil.which("qemu-aarch64"), "ARM64 toolchain and QEMU required")
    def test_packed_texture_boundaries_on_arm64(self):
        source = MOBILE / "display" / "test-evert-equal.c"
        with tempfile.TemporaryDirectory() as d:
            binary = Path(d) / "check"
            subprocess.run(["aarch64-linux-gnu-gcc", "-O2", "-std=gnu11", "-Wall",
                            "-Wextra", "-Werror", "-pthread", "-static", str(source),
                            "-o", str(binary)], check=True, timeout=30)
            subprocess.run(["qemu-aarch64", str(binary)], check=True, timeout=30)

    def test_layer_counters_and_accounting(self):
        tool = MOBILE / "display" / "check-staging.py"
        analyze = runpy.run_path(str(tool))["analyze"]
        rows = [[i, 100, 3000, 0, 100, 50, 50, 0, 0] for i in range(1, 7)]
        rows[4][3:8] = [800, 100, 50, 48, 1441]
        result = analyze(rows)
        self.assertEqual((result["samples"], result["matches"]), (300, 298))
        self.assertEqual(result["layer_total_mean_us"], 400)
        self.assertEqual(result["compare_basis_points"], 9000)
        for k, v in [(0, 1), (1, -1), (2, 2**32), (3, 1), (4, False),
                     (5, 51), (6, 49), (6, 51), (7, 1), (8, 51)]:
            invalid = [row.copy() for row in rows]
            invalid[2][k] = v
            with self.assertRaises(ValueError):
                analyze(invalid)
        for count in (0, 1, 2881):
            rows[4][7] = count
            with self.assertRaises(ValueError):
                analyze(rows)
        for invalid in (rows[:5], rows + rows, [row[:-1] for row in rows]):
            with self.assertRaises(ValueError):
                analyze(invalid)

    def test_layer_cli_rejects_trailing_data_privately(self):
        tool = MOBILE / "display" / "check-staging.py"
        data = ",".join(runpy.run_path(str(tool))["FIELDS"]) + "\n"
        data += "".join(f"{i},100,3000,0,100,50,50,0,0\n" for i in range(1, 7))
        for suffix in ("", "private-example\n", "7,100,3000,0,100,50,50,0,0\n"):
            result = subprocess.run([sys.executable, "-IB", str(tool)], input=data + suffix,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, int(bool(suffix)))
            self.assertNotIn("private-example", result.stdout + result.stderr)
            self.assertEqual("matches=300" in result.stdout, not suffix)

    def test_worker_full_minute_and_terminal_window(self):
        worker = MOBILE / "check-worker.py"
        analyze = runpy.run_path(str(worker))["analyze"]
        rows = [[i, 900, 590, 2000] for i in range(1, 61)]
        rows[0][1] = rows[1][1] = 2208
        rows[57][1] = rows[58][1] = rows[59][1] = 2208
        rows[-1][3] = 1500
        result = analyze(rows)
        self.assertEqual(result["mean_active_mhz"], 1009)
        self.assertEqual(result["longest_2208_run"], 3)
        self.assertEqual(result["total_cpu_ms"], 35400)
        self.assertEqual(result["total_batches"], 119500)
        self.assertEqual(result["last_40s_batches"], 79500)
        self.assertEqual(result["slowest_10s_batches"], 19500)
        for short in (rows[:-1], rows * 2):
            with self.assertRaises(ValueError):
                analyze(short)
        for col, value in ((0, 2), (1, 2400), (2, 0), (3, True), (3, 0)):
            bad = [r[:] for r in rows]
            bad[0][col] = value
            with self.assertRaises(ValueError):
                analyze(bad)

    def test_paired_minima_stay_in_their_own_window(self):
        paired = runpy.run_path(str(MOBILE / "check-worker.py"))["paired"]
        rows = [[i, 1450, 605, 500 if i <= 10 else 1000, 0 if i > 50 else 12]
                for i in range(1, 61)]
        r = paired(rows)
        self.assertEqual((r["slowest_cpu_window_start"], r["slowest_10s_batches"],
                          r["frames_in_slowest_cpu_window"]), (1, 5000, 120))
        self.assertEqual((r["slowest_frame_window_start"], r["slowest_10s_frames"],
                          r["batches_in_slowest_frame_window"]), (51, 0, 10000))
        self.assertEqual((r["total_frames"], r["last_40s_frames"], r["zero_frame_seconds"]),
                         (600, 360, 10))
        for bad in (rows[:-1], rows + [rows[-1]], [r[:4] for r in rows],
                    [r[:4] + [0] for r in rows], [r[:4] + [26] for r in rows]):
            with self.assertRaises(ValueError):
                paired(bad)
        for field, value in [(0, 3), (4, -1), (4, True), (4, 121), (4, 1.5)]:
            bad = [r.copy() for r in rows]
            bad[3][field] = value
            with self.assertRaises(ValueError):
                paired(bad)

    def test_paired_cli_requires_explicit_mode_and_exact_header(self):
        worker = MOBILE / "check-worker.py"
        lines = ["second,active_mhz,cpu_ms,batches,frames"]
        lines.extend(f"{i},900,590,2000,10" for i in range(1, 61))
        data = "\n".join(lines) + "\n"
        for args, sample in [([], data), (["--paired"], data.replace(",frames", "")),
                             (["--paired"], data + "private-input"),
                             (["--unknown"], data), (["--paired"], data)]:
            proc = subprocess.run([sys.executable, "-IB", str(worker), *args],
                                  input=sample, text=True, capture_output=True, timeout=15)
            if sample == data and args == ["--paired"]:
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn("total_frames=600", proc.stdout.splitlines())
                self.assertIn("slowest_frame_window_start=1", proc.stdout.splitlines())
            else:
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(proc.stdout, "")
                self.assertNotIn("private-input", proc.stderr)

    def test_worker_cli_handles_only_anonymous_complete_rows(self):
        worker = MOBILE / "check-worker.py"
        lines = ["second,active_mhz,cpu_ms,batches"]
        lines.extend(f"{i},900,590,2000" for i in range(1, 61))
        for extra in ("", "61,900,590,2000", "private-input"):
            proc = subprocess.run([sys.executable, "-IB", str(worker)],
                                  input="\n".join(lines) + "\n" + extra,
                                  text=True, capture_output=True, timeout=15)
            if extra:
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(proc.stdout, "")
                self.assertNotIn(extra, proc.stderr)
            else:
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn("longest_2208_run=0", proc.stdout.splitlines())
                self.assertIn("total_batches=120000", proc.stdout.splitlines())

    def test_continuous_timing_requires_a_minute_without_gaps(self):
        analyze = runpy.run_path(str(MOBILE / "display" / "check-scene.py"))["analyze"]
        rows = [[i + 1, 1, 28000, 26000, 300, 11500, 0, 0, 12600, 410,
                 6200, 1700, 76000, 1, 49000, i * 200] for i in range(301)]
        result = analyze(rows, stream=True)
        self.assertEqual((result["elapsed_ms"], result["rate_millihz"]), (60000, 5000))
        self.assertEqual(result["max_gap_ms"], 200)
        self.assertEqual(result["max_gap_after_seq"], 1)
        self.assertEqual(result["gap_p95_ms"], 200)
        self.assertEqual(result["min_frames_10s"], 50)
        self.assertEqual(result["frames"], 301)
        self.assertEqual(result["decision_mean_us"], 21000)
        self.assertEqual(result["decision_p95_us"], 21000)
        for bad in (rows[:-1], rows[:48], rows * 6, [row[:-1] for row in rows]):
            with self.assertRaises(ValueError):
                analyze(bad, stream=True)
        for i, k, value in [(0, -1, -1), (250, -1, 49800), (300, -1, 61050),
                            (300, -1, True), (218, 0, 217), (299, 13, 2)]:
            bad = [r.copy() for r in rows]
            bad[i][k] = value
            with self.assertRaises(ValueError):
                analyze(bad, stream=True)
        with self.assertRaises(ValueError):
            analyze(rows)

    def test_slowest_complete_window_tracks_variable_cadence(self):
        analyze = runpy.run_path(str(MOBILE / "display" / "check-scene.py"))["analyze"]
        gaps = [160] * 180 + [300] * 40 + [150] * 160
        stamps = [0]
        for gap in gaps:
            stamps.append(stamps[-1] + gap)
        rows = [[i + 1, 1, 28000, 26000, 300, 11500, 0, 0, 12600, 410,
                 6200, 1700, 76000, 1, 49000, t] for i, t in enumerate(stamps)]
        result = analyze(rows, stream=True)
        self.assertEqual(result["min_frames_10s"], 33)
        self.assertEqual(result["gap_p95_ms"], 300)
        self.assertEqual(result["max_gap_after_seq"], 181)
        # A slow final interval belongs to the last complete window.
        for i, row in enumerate(rows):
            row[-1] = 200 * i
        rows[-1][-1] += 1000
        self.assertEqual(analyze(rows, stream=True)["min_frames_10s"], 45)

    def test_stream_cli_rejects_a_long_handoff_and_hides_input(self):
        checker = MOBILE / "display" / "check-scene.py"
        fields = runpy.run_path(str(checker))["STREAM_FIELDS"]

        def run(pause):
            lines = [",".join(fields)]
            for n in range(1, 302):
                ready = 51000 if n <= 16 else 49000
                elapsed = (n - 1) * 200 + (pause if n > 48 else 0)
                row = [n, 1, 28000, 26000, 300, 11500, 0, 0, 12600, 410,
                       6200, 1700, 76000, 1, ready, elapsed]
                lines.append(",".join(map(str, row)))
            return subprocess.run([sys.executable, "-IB", str(checker), "--stream"],
                                  input="\n".join(lines) + "\n", text=True,
                                  capture_output=True, timeout=15)

        accepted = run(1049)
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertIn("max_gap_after_seq=48", accepted.stdout.splitlines())
        self.assertIn("max_gap_ms=1249", accepted.stdout.splitlines())
        self.assertIn("gap_p95_ms=200", accepted.stdout.splitlines())
        self.assertIn("min_frames_10s=44", accepted.stdout.splitlines())
        self.assertIn("decision_p95_us=23000", accepted.stdout.splitlines())
        for invalid in (1050, 1266, "private-input"):
            rejected = run(invalid) if isinstance(invalid, int) else subprocess.run(
                [sys.executable, "-IB", str(checker), "--stream"],
                input=invalid, text=True, capture_output=True, timeout=15)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertEqual(rejected.stdout, "")
            self.assertNotIn("private-input", rejected.stderr)

    def test_composition_timing_and_decision_budget(self):
        analyze = runpy.run_path(str(MOBILE / "display" / "check-scene.py"))["analyze"]
        row = [1, 1, 28000, 26000, 300, 11500, 0, 0, 12600, 410,
               6200, 1700, 89000, 1, 49000]
        rows = [[n] + row[1:] for n in range(1, 49)]
        rows[2][1], rows[2][6], rows[2][7] = 0, 10000, 9000
        data = analyze(rows)
        self.assertEqual(data["reference_hits"], 47)
        self.assertEqual(data["gpu_mean_us"], 11800)
        self.assertEqual(data["decision_max_us"], 21000)
        self.assertEqual(data["panel_max_us"], 89000)
        for bad in [rows[1:], rows + [row], rows[::-1], [row[:-1]] + rows[1:]]:
            with self.assertRaises(ValueError):
                analyze(bad)
        for k, value in [(0, 2), (1, 0), (2, -1), (3, True), (4, 13000), (5, 0),
                         (6, 1), (7, 1), (8, 11799), (9, 2000000), (10, 0),
                         (11, 0), (12, 48999), (13, 2), (14, 48499)]:
            bad = row.copy()
            bad[k] = value
            with self.subTest(field=k), self.assertRaises(ValueError):
                analyze([bad] + rows[1:])
        late = row.copy()
        late[12] = late[14] = late[2] + 80001
        with self.assertRaises(ValueError):
            analyze([late] + rows[1:])
        late[14] -= 1
        self.assertEqual(analyze([late] + rows[1:])["decision_max_us"], 80000)

    def test_usb_distinguishes_startup_settled_limits_and_sensor_peaks(self):
        analyze = runpy.run_path(str(MOBILE / "check-usb-input.py"))["analyze"]
        rows = [[0, 0, 500000, 500000]]
        rows += [[i * 2000, 400000, 400000, 429000] for i in range(1, 32)]
        summary = analyze(rows)
        self.assertEqual(summary["peak_ua"], 500000)
        self.assertEqual(summary["peak_after_request_ua"], 429000)
        self.assertFalse(any(v for k, v in summary.items() if "above" in k))
        for index, column, key in ((0, 3, "before_above_500ma"), (1, 3, "after_above_500ma"),
                                   (0, 2, "settled_above_500ma"), (3, 2, "settled_above_request")):
            test = [row[:] for row in rows]
            test[index][column] += 100000
            self.assertEqual(analyze(test)[key], 1)
        for column, value in ((0, 0), (1, 0), (1, 500000), (2, 0), (3, -1)):
            test = [row[:] for row in rows]
            test[4][column] = value
            with self.assertRaises(ValueError):
                analyze(test)
        for bad in ([], rows[:-1], rows[:3] + rows[4:], [[0, 0, 0]], [[0, 0, 1, 0], [1, 0, 1, 0]]):
            with self.assertRaises(ValueError):
                analyze(bad)

    def test_continuous_charge_requires_a_consistent_counter_and_current(self):
        check = runpy.run_path(str(MOBILE / "check-charge-tail.py"))["check_interval"]
        rows = [[i * 2000, 1, 1, -180000, 3000000 + 100 * i, 300, 1, 1]
                for i in range(32)]
        self.assertEqual(check(rows), (62000, 3100, 3100.0))
        for field, value in enumerate((1, 0, 0, 0, 3000001, 375, 0, 0)):
            changed = [row[:] for row in rows]
            changed[8][field] = value
            with self.assertRaises(ValueError):
                check(changed)
        with self.assertRaises(ValueError):
            check(rows[:30])
        with self.assertRaises(ValueError):
            check(rows[:-1] + [[62000, 1, 1, -180000, 3005000, 300, 1, 1]])

    def test_net_gain_accounts_for_discharge_and_rejects_counter_jumps(self):
        checks = runpy.run_path(str(MOBILE / "check-charge-tail.py"))
        rows = [[i * 2000, 1, 1, -180000, 3000000 + 100 * i, 300, 1, 1]
                for i in range(32)]
        rows[9][3] = 180000
        for row in rows[9:]:
            row[4] -= 200
        self.assertEqual(checks["check_net"](rows), (62000, 2900, 2900.0, 1, 1))
        with self.assertRaises(ValueError):
            checks["check_interval"](rows)
        for index, field, value in ((11, 4, 3010000), (31, 4, 3003500), (10, 1, 0),
                                    (3, 7, 0), (4, 6, 0), (1, 0, 0), (8, 5, 375)):
            bad = [r[:] for r in rows]
            bad[index][field] = value
            with self.assertRaises(ValueError):
                checks["check_net"](bad)
        with self.assertRaises(ValueError):
            checks["check_net"](rows[:30])
        with self.assertRaises(ValueError):
            checks["check_net"]([[r[0], 1, 1, 180000, 3000000 - 100 * i, 300, 1, 1]
                                 for i, r in enumerate(rows)])

    def test_charge_tail_excludes_gauge_reset_and_rejects_invalid_samples(self):
        check = runpy.run_path(str(MOBILE / "check-charge-tail.py"))["check"]
        rows = [[i * 2000, 1, 1, -180000, 3000000 + 100 * i, 300, 1, 1]
                for i in range(6)]
        rows += [[i * 2000, 0, 0, -180000 if i == 6 else 8000, 3100000, 300, 1, 1]
                 for i in range(6, 10)]
        self.assertEqual(check(rows), (10000, 500, 500.0, 12000))
        for index, field, value in [(1, 0, 4200), (1, 1, 0), (6, 2, 1),
                                    (3, 3, 1), (5, 4, 3000020), (2, 5, 390),
                                    (1, 6, 0), (4, 7, 0), (9, 3, -1)]:
            invalid = [row[:] for row in rows]
            invalid[index][field] = value
            with self.assertRaises(ValueError):
                check(invalid)

    @unittest.skipUnless(os.name == "posix" and shutil.which("sh"), "POSIX shell required")
    def test_health_report_recognizes_only_verified_ram_layouts(self):
        src = read(MOBILE / "check-ram-health.sh")
        check = src[src.index("ram_layout() {"):src.index("if ! tr ")] + 'ram_layout "$1"\n'
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "ready"

            def accepts(lines):
                marker.write_text("\n".join(lines) + "\n", encoding="ascii")
                return not subprocess.run(
                    ["sh", "-eu", "-c", check, "test", str(marker)],
                    capture_output=True, timeout=5, check=False,
                ).returncode

            internal = "transport=userdata-ram-squashfs-read-only"
            usb = "transport=usb-ram-squashfs-read-only"
            ram = "overlay=tmpfs"
            for transport in (internal, usb):
                self.assertTrue(accepts([transport, ram]))
                self.assertTrue(accepts([ram, "mode=test", transport]))
            for invalid in ([], [ram], [usb], [internal, usb, ram], [usb, usb, ram],
                            [usb, ram, ram], [usb, ram, "overlay=disk"], [usb, "overlay=disk"],
                            ["transport=usb", ram], [usb + "-extra", ram]):
                self.assertFalse(accepts(invalid), invalid)

    @unittest.skipUnless(os.name == "posix" and shutil.which("sh"), "POSIX shell required")
    def test_usb_and_battery_report_separate_states(self):
        src = read(MOBILE / "check-ram-health.sh")
        snippet = src[src.index("number() {"):src.index("number backlight_raw")]
        snippet = snippet.replace("/sys/class/power_supply/", '"$1"/')
        self.assertNotIn("/sys/", snippet)
        with tempfile.TemporaryDirectory() as tmp:
            usb = Path(tmp) / "evert-usb"
            battery = Path(tmp) / "evert-battery"
            usb.mkdir()
            battery.mkdir()

            def collect():
                result = subprocess.run(["sh", "-eu", "-c", snippet, "test", tmp],
                                        text=True, capture_output=True, timeout=5, check=True)
                return dict(line.split("=", 1) for line in result.stdout.splitlines())

            self.assertEqual(collect()["usb_online"], "unknown")
            (usb / "present").write_text("1\n")
            (usb / "online").write_text("1\n")
            (battery / "capacity").write_text("100\n")
            for state, expected in (("Not charging", "not_charging"), ("Charging", "charging"),
                                    ("Discharging", "discharging"), ("Full", "full"),
                                    ("unrecognized value", "unknown")):
                (battery / "status").write_text(state + "\n")
                report = collect()
                self.assertEqual(report["battery_status"], expected)
                self.assertEqual(report["usb_online"], "1")
            (usb / "online").write_text("0\n")
            self.assertEqual(collect()["usb_online"], "0")
            self.assertEqual(collect()["usb_present"], "1")
            snapshot = battery / "evert_observation"
            self.assertEqual(collect()["estimated_cpu_target_khz"], "unknown")
            sample = ("v=1 passive=1 online=1 decic=305 soc=96 uv=4100000 ua=-5000 "
                      "stage=7 faults=0 limited=0 command=0 enabled=0 hard=1 soft=15 "
                      "wd=2 fcc_raw=80 fv_raw=121 icl_raw=20 step=1 busy=99 estimate_khz=2150400\n")
            (battery / "status").write_text("Not charging\n")
            snapshot.write_text(sample)
            state = collect()
            self.assertEqual(state["estimated_cpu_target_khz"], "2150400")
            self.assertEqual(state["battery_status"], "not_charging")
            self.assertEqual(state["charge_enabled"], "0")
            self.assertEqual(state["charge_stage"], "7")
            snapshot.write_text(sample.replace("busy=99", "busy=-1").replace("2150400", "-1"))
            state = collect()
            self.assertEqual(state["estimated_cpu_target_khz"], "unknown")
            self.assertEqual(state["charge_command"], "0")
            for bad in (sample + sample, sample.replace("passive=1", "passive=0"),
                        sample.replace("busy=99", "busy=101"), sample.strip() + " extra",
                        sample.replace("2150400", "2515200"), sample.replace("stage=", "busy="),
                        sample.replace("enabled=0", "enabled=foo"), sample.replace("busy=99", "busy=-1")):
                snapshot.write_text(bad)
                state = collect()
                self.assertEqual(state["charge_enabled"], "unknown")
                self.assertEqual(state["estimated_cpu_target_khz"], "unknown")

    @unittest.skipUnless(os.name == "posix" and shutil.which("sh"), "POSIX shell required")
    def test_storage_counter_failures(self):
        src = read(MOBILE / "check-ram-health.sh")
        fragment = src[src.index("n=0\nfor disk in "):]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            body = fragment.replace("/sys/block/", '"$1"/')
            self.assertNotIn("/sys/", body)

            def snapshot():
                return subprocess.run(
                    ["sh", "-eu", "-c", body, "test", tmp], text=True,
                    capture_output=True, timeout=5, check=False,
                )

            def make_disk(index):
                path = base / ("mmcblk" + str(index))
                path.mkdir()
                (path / "ro").write_text("1\n")
                (path / "stat").write_text("0 " * 17 + "\n")
                return path

            make_disk(0)
            self.assertNotEqual(snapshot().returncode, 0)
            other = make_disk(1)
            result = snapshot()
            self.assertEqual(result.returncode, 0)
            self.assertIn("storage_guard=passed", result.stdout)
            for field in (5, 7, 12, 14):
                fields = ["0"] * 17
                fields[field - 1] = "1"
                (other / "stat").write_text(" ".join(fields) + "\n")
                self.assertNotEqual(snapshot().returncode, 0)
            for invalid in ("", "0 0 0\n", "0 " * 17 + "\n" + "0 " * 17 + "\n"):
                (other / "stat").write_text(invalid)
                self.assertNotEqual(snapshot().returncode, 0)
            (other / "stat").write_text("0 " * 17 + "\n")
            (other / "ro").write_text("0\n")
            self.assertNotEqual(snapshot().returncode, 0)
            (other / "ro").write_text("1\n")
            make_disk(2)
            self.assertNotEqual(snapshot().returncode, 0)

    def test_ram_report_is_passive_and_scoped(self):
        src = read(MOBILE / "check-ram-health.sh")
        self.assertIn("motorola,evert", src)
        self.assertIn("overlay=tmpfs", src)
        self.assertIn("storage_guard=failed", src)
        self.assertIn("storage_guard=passed", src)
        self.assertIn('"$n" -eq 2', src)
        for key in ("battery_percent", "battery_decidegrees_c", "wifi_carrier",
                    "ntp_sync", "frequency_policies", "peak_millidegrees_c"):
            self.assertIn(key, src)
        for line in src.splitlines():
            if line.lstrip().startswith("#"):
                continue
            self.assertNotRegex(line, r"\b(?:sudo|tee|rm|reboot|mount|nmcli|journalctl|dmesg|ssh|ip)\b")
            self.assertNotRegex(line, r"(?:^|\s)>{1,2}\s*/")
            if "systemctl " in line:
                self.assertIn("systemctl is-active", line)
            if "timedatectl " in line:
                self.assertIn("timedatectl show -p NTPSynchronized --value", line)

    def test_package_inventory(self):
        data = (MOBILE / "packages-2026-12-15.tsv").read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        self.assertEqual(digest, "cde45cac486080839d7e7e0aeb5b71e7f4904f1d640b3d60808a222c945a959d")
        self.assertIn(digest, read(ROOT / "docs/validation.md"))
        packages = set()
        for row in data.decode().splitlines():
            name, version, status = row.split("\t")
            self.assertRegex(name, r"^[a-z0-9][a-z0-9+.:-]+$")
            self.assertTrue(version)
            self.assertEqual(status, "installed")
            self.assertNotIn(name, packages)
            packages.add(name)
        self.assertEqual(len(packages), 946)
        requests = read(MOBILE / "apps.txt").splitlines()
        self.assertEqual(len(requests), len(set(requests)))
        self.assertFalse(set(requests) - {name.partition(":")[0] for name in packages})
        for name in ("phosh", "phoc", "epiphany-browser", "gnome-text-editor",
                     "network-manager", "systemd-timesyncd", "wpasupplicant"):
            self.assertIn(name, packages)

    def test_board(self):
        prefix = "sdm630-motorola-evert"
        board = read(KERNEL / (prefix + ".dts"))
        self.assertIn('compatible = "motorola,evert", "qcom,sdm630"', board)
        self.assertIn("0xc100", board)
        for part in ("panel", "lcdb", "gpu", "touch", "wlan", "sdhc2"):
            self.assertTrue((KERNEL / f"{prefix}-{part}-probe.dtsi").is_file())
        for part, driver, compatible in (
            ("panel", "panel-motorola-evert-tianma.c", "motorola,evert-tianma-hx8399"),
            ("lcdb", "evert-pm660l-lcdb.c", "motorola,evert-pm660l-lcdb"),
        ):
            self.assertIn(compatible, read(KERNEL / driver))
            self.assertIn(compatible, read(KERNEL / f"{prefix}-{part}-probe.dtsi"))
        self.assertIn("goodix,gt917d", read(KERNEL / f"{prefix}-touch-probe.dtsi"))

    def test_peripheral_packages(self):
        base = {line.split("\t")[0] for line in read(MOBILE / "packages-2026-12-15.tsv").splitlines()}
        rows = read(MOBILE / "peripheral-packages.tsv").splitlines()
        self.assertEqual(len(rows), 5)
        extra = set()
        for line in rows:
            name, version, status = line.split("\t")
            self.assertRegex(version, r"^[0-9][A-Za-z0-9.+~:-]*$")
            self.assertEqual(status, "installed")
            extra.add(name)
        self.assertEqual(extra, {"bluez", "iio-sensor-proxy", "libdw1t64:arm64",
                                 "libv4l2rds0t64:arm64", "v4l-utils"})
        self.assertEqual(len(base | extra), 951)

    def test_kernel_revision(self):
        pinned = re.search(r"^rev=([0-9a-f]{40})$", read(KERNEL / "check-build.sh"), re.M)
        self.assertIsNotNone(pinned)
        for doc in ("README.md", "docs/build.md", "LICENSING.md"):
            self.assertIn(pinned[1], read(ROOT / doc))

    def test_relative_links(self):
        for path in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md")]:
            for href in re.findall(r"\]\(([^)]+)\)", read(path)):
                if href.startswith(("https://", "#")):
                    continue
                target = (path.parent / href.split("#")[0]).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.exists(), (path, href))

    def test_launcher(self):
        launcher = read(MOBILE / "evert-web")
        self.assertIn("GSK_RENDERER=cairo", launcher)
        self.assertIn("WEBKIT_DISABLE_DMABUF_RENDERER=1", launcher)
        self.assertIn('exec /usr/bin/epiphany "$@"', launcher)

    def test_headphone_route(self):
        audio = MOBILE / "audio"
        ucm = audio / "ucm2/conf.d/Moto_G6_Plus_He"
        self.assertIn('File "HiFi.conf"', read(ucm / "Moto G6 Plus Headset.conf"))
        hifi = read(ucm / "HiFi.conf")
        self.assertIn('SectionDevice."Headphones"', hifi)
        self.assertIn('PlaybackPCM "hw:${CardId},0"', hifi)
        self.assertIn('PlaybackRate 48000', hifi)
        self.assertIn('PlaybackChannels 2', hifi)
        self.assertNotIn("CapturePCM", hifi)
        rule = read(audio / "99-evert-headphones-rw-probe.conf")
        self.assertIn('node.name = "alsa_output.platform-sound.HiFi__Headphones__sink"', rule)
        self.assertIn('api.alsa.disable-mmap = true', rule)

    def test_peripheral_build(self):
        script = read(KERNEL / "check-peripheral-build.sh")
        options = read(KERNEL / "peripheral-compile.config").splitlines()
        for opt in ("BT_HCIUART_QCA", "VIDEO_QCOM_CAMSS", "VIDEO_OV5675",
                    "QCOM_SNS_REG", "IIO_QCOM_SMGR", "SND_SOC_CS35L35"):
            self.assertIn(f"CONFIG_{opt}=y", options)
        objects = script.split("\nobjects=(\n", 1)[1].split("\n)", 1)[0].split()
        self.assertEqual(len(set(objects)), 17)
        self.assertIn("drivers/power/supply/pmi8998_fg.o", objects)
        self.assertIn("sound/soc/codecs/cs47l35.o", objects)
        self.assertTrue(all(item.endswith(".o") for item in objects))
        self.assertIn("drivers/slimbus/qcom-ngd-ctrl.o", objects)
        self.assertIn("drivers/media/platform/qcom/camss/camss.o", objects)
        self.assertIn("drivers/bluetooth/hci_qca.o", objects)
        for script_name in ("import-evert-sns-layout.py", "import-evert-smgr-accel.py",
                            "import-evert-slim2-playback.py"):
            self.assertIn(script_name, script)
            self.assertTrue((KERNEL / script_name).is_file())

    def test_slim2_channel_indices(self):
        transform = runpy.run_path(str(KERNEL / "import-evert-slim2-playback.py"))["transform"]
        fixture = """.name = "cs47l35-slim2",
        .stream_name = "Slim2 Playback",
        .channels_max = 2,
        .capture = {
        SND_SOC_DAPM_AIF_OUT("SLIMTX5", NULL, 4, TX_ENABLE, TX5_SHIFT, 0),
        """
        for rx in (5, 6):
            fixture += f'''{{ "SLIMRX{rx}", NULL, "Slim2 Playback" }},
SND_SOC_DAPM_AIF_IN("SLIMRX{rx}", NULL, {rx - 1},
                    MADERA_SLIMBUS_RX_CHANNEL_ENABLE, MADERA_SLIMRX{rx}_ENA_SHIFT, 0),
'''
        expected = fixture.replace('"SLIMRX5", NULL, 4,', '"SLIMRX5", NULL, 0,')
        expected = expected.replace('"SLIMRX6", NULL, 5,', '"SLIMRX6", NULL, 1,')
        self.assertEqual(transform(fixture), expected)
        for invalid in (expected, fixture * 2, fixture.replace("max = 2", "max = 4"),
                        fixture.replace("SLIMRX5_ENA_SHIFT", "OTHER_SHIFT"),
                        fixture.replace("Slim2 Playback", "Slim1 Playback")):
            with self.assertRaises(ValueError):
                transform(invalid)

    def test_observer_has_no_charger_control(self):
        module = runpy.run_path(str(KERNEL / "import-evert-pm660-input.py"))
        src = module["CODE"]
        self.assertEqual(set(re.findall(r"\bregmap_(\w+)\(", src)), {"read"})
        self.assertEqual(src.count("regmap_read("), 5)
        self.assertNotRegex(src, r"set_property|update_bits|writel|enable_irq")
        self.assertIn("POWER_SUPPLY_STATUS_NOT_CHARGING", module["test_source"]())
        self.assertIn("# CONFIG_CHARGER_QCOM_SMB2 is not set", read(KERNEL / "peripheral-compile.config"))

    def test_optional_estimates_are_read_only(self):
        inc = read(KERNEL / "evert-live.inc")
        policy = read(KERNEL / "evert-decisions.inc")
        self.assertIn("static DEVICE_ATTR_RO(evert_observation);", inc)
        self.assertEqual(inc.count("regmap_read("), 10)
        self.assertNotRegex(inc + policy, r"regmap_(?!read)|_store\(|_set_rate|write[lb]|cpufreq_register|vote\(")
        self.assertIn("CONFIG_CPU_FREQ=y", read(KERNEL / "peripheral-compile.config"))
        self.assertIn("evert_observation_show", read(KERNEL / "check-peripheral-build.sh"))

    def test_sensor_bounds(self):
        layout = runpy.run_path(str(KERNEL / "import-evert-sns-layout.py"))
        groups = layout["SPECIAL"]
        self.assertEqual(len(groups), 9)
        self.assertEqual({k: groups[k][1] for k in layout["MISSING"]},
                         {10000: 24, 10002: 2, 10003: 8, 10004: 30, 10007: 34})
        self.assertEqual(sum(groups[10007]), layout["SIZE"])
        end = 0
        for offset, size in sorted(groups.values()):
            self.assertLessEqual(end, offset)
            self.assertTrue(0 < size <= 256)
            end = offset + size
            self.assertLessEqual(end, layout["SIZE"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
