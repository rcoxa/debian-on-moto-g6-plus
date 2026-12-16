# SPDX-License-Identifier: GPL-2.0-only
"""Use the two local playback channels on the CS47L35 Slim2 DAI."""
from pathlib import Path
import sys

DRIVER = Path("sound/soc/codecs/cs47l35.c")


def transform(source):
    # dapm_update_dai_chan() compares the AIF index with params_channels().
    # Hardware port numbers and enable bits belong to the physical SLIMbus.
    for token in (
        '.name = "cs47l35-slim2",',
        '{ "SLIMRX5", NULL, "Slim2 Playback" },',
        '{ "SLIMRX6", NULL, "Slim2 Playback" },',
    ):
        if source.count(token) != 1:
            raise ValueError("Unexpected codec or route")
    playback = source.split('.name = "cs47l35-slim2",', 1)[1].split(".capture =", 1)[0]
    if '.stream_name = "Slim2 Playback",' not in playback or ".channels_max = 2," not in playback:
        raise ValueError("Expected a two-channel Slim2 playback interface")
    new = source
    for rx in (5, 6):
        start = f'SND_SOC_DAPM_AIF_IN("SLIMRX{rx}", NULL, '
        old = start + str(rx - 1) + ","
        if source.count(start) != 1 or source.count(old) != 1:
            raise ValueError("Unknown or already patched SLIMbus RX channel")
        parts = source.split(old, 1)[1].split("),", 1)[0].split()
        if parts != ["MADERA_SLIMBUS_RX_CHANNEL_ENABLE,", f"MADERA_SLIMRX{rx}_ENA_SHIFT,", "0"]:
            raise ValueError("Unexpected hardware register mapping")
        new = new.replace(old, start + str(rx - 5) + ",", 1)
    if len(source) != len(new) or sum(a != b for a, b in zip(source, new)) != 2:
        raise ValueError("Unexpected source delta")
    return new


def apply(root):
    path = root / DRIVER
    if not path.is_file() or path.resolve() != root.resolve() / DRIVER:
        raise ValueError("Expected an ordinary codec source")
    src = path.read_bytes()
    updated = transform(src.decode("utf-8")).encode("utf-8")
    if path.read_bytes() != src:
        raise RuntimeError("Source changed during import")
    path.write_bytes(updated)
    print("CS47L35 Slim2 playback indices 0/1, physical SLIMRX5/6 retained")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Supply the path of a disposable kernel source tree")
    apply(Path(sys.argv[1]))
