#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run offline checks of the public Evert snapshot with the standard library."""

import hashlib
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / "kernel"
MOBILE = ROOT / "mobile"


def read(path):
    return path.read_text(encoding="utf-8")


class Snapshot(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
