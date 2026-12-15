# Working in a fork or reporting a problem

This public repository is maintained by its owner. You can clone it or fork it and make changes in your own copy. Pull requests are disabled. Issues are open for sanitized hardware reports and technical questions.

## Hardware reports

Share only the fields relevant to the issue.

- Model, SKU, region and hardware revision. Use the four [read-only property queries](README.md#which-phone) when available.
- Display and touch controller, if known.
- Git commit, kernel release, Debian release and active CPU count.
- What you tested, what you expected, what happened and whether the result survived a restart.
- A brief description in your own words of how the phone returned to its original OS.

Please omit IMEI, serial numbers, MAC and IP addresses, usernames, hostnames, home directory paths, network names, email addresses, passwords and tokens. Keep logs, screenshots, boot images, partition dumps, firmware and calibration files private. The project has no public installation procedure. A build-only report is useful.

## Checks for your own copy

Run `python3 tests/check.py` and review the staged changes before committing. From a Git checkout, `python3 tests/privacy.py --staged` scans staged files and `python3 tests/privacy.py --history HEAD` checks reachable history. The scanner reports categories only. It never prints the matched text, private file names or object IDs. It can miss data, so review the files and your Git author settings yourself. Omit fingerprints of private images and logs even when their contents are absent. Only pinned public sources and the tracked package inventory have approved digests.

For board and display changes, follow the [cross-build check](docs/build.md). Distinguish compilation, emulation and hardware tests. Keep upstream source attribution and SPDX identifiers intact and share only material you have the right to publish.
