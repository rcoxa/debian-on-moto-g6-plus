# Contributing

Current priorities include testing other Evert hardware variants, documenting the boot chain, getting a working ALSA UCM profile and measuring power use.

## Hardware reports

Share only the fields relevant to the issue.

- Model, SKU, region and hardware revision. Use the four [read-only property queries](README.md#which-phone) when available.
- Display and touch controller, if known.
- Git commit, kernel release, Debian release and active CPU count.
- What you tested, what you expected, what happened and whether the result survived a restart.
- A short sanitized excerpt if it helps reproduce the problem. State how the phone returned to its original OS.

Please omit serial numbers, IMEI, account details, personal paths, network addresses, SSIDs, credentials, full logs, boot images, partition dumps, firmware and calibration files. The project has no public installation procedure. A build-only report is useful.

## Changes

Keep a change focused on one subsystem. Run `python3 tests/check.py` before committing. For board and display changes, follow the [cross-build check](docs/build.md). Include host versions and whether the change was compiled, emulated or tested on hardware. Record failures as well as successes. A successful build alone cannot establish hardware support.

Preserve upstream source attribution and SPDX identifiers. Submit only material you have the right to share.
