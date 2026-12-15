#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Synthetic detection checks. No input from a real device or account."""

import unittest

from privacy import PUBLIC_DIGESTS, SENSITIVE_PATH, findings


class Privacy(unittest.TestCase):
    def test_synthetic_values(self):
        examples = [
            ("device identifier", "7" * 15),
            ("hardware address", ":".join(["ab"] * 6)),
            ("network address", ".".join(["192", "0", "2", "7"])),
            ("network address", ":".join(["2001", "db8", "", "1"])),
            ("unique identifier", "-".join("b" * n for n in (8, 4, 4, 4, 12))),
            ("sensitive field", "user" + "name=" + "sample"),
            ("sensitive field", "pass" + "word=" + "x" * 12),
            ("sensitive field", "ss" + "id=" + "sample"),
            ("account path", "/ho" + "me/" + "sample" + "/documents"),
            ("email address", "example" + "@" + "example.invalid"),
            ("private material", "github_" + "pat_" + "x" * 36),
            ("ADB device list", "7" * 10 + "\t" + "device"),
        ]
        for expected, value in examples:
            with self.subTest(kind=expected):
                self.assertIn(expected, findings(value))

    def test_paths(self):
        for name in [".env", ".env.local", "private/file", "key.pem",
                     "dump-root/file", "backup/private.txt", "test.img", "test.nmconnection",
                     "checksums.private"]:
            self.assertIsNotNone(SENSITIVE_PATH.search(name))

    def test_public_information(self):
        self.assertFalse(findings("XT1926-8 evert PVT1 retbr SDM630 7.3.6-evert-probe"))
        for value in PUBLIC_DIGESTS:
            self.assertFalse(findings(value))

    def test_unknown_digests(self):
        for size in (12, 16, 24, 32, 40, 64, 96, 128):
            self.assertIn("unreviewed digest or identifier", findings("a" * size))


if __name__ == "__main__":
    unittest.main(verbosity=2)
