"""Install the Moto G6 Plus PM660L LCD bias driver into a separate kernel tree."""

import argparse
from pathlib import Path


KCONFIG = b'''
config REGULATOR_EVERT_PM660L_LCDB
\ttristate "Moto G6 Plus PM660L LCD bias supply"
\tdepends on MFD_SPMI_PMIC
\thelp
\t  Enable the fixed 5.5 V positive and negative LCD bias outputs on
\t  the Moto G6 Plus with the revision 2 Qualcomm PM660L.

'''
MAKEFILE = b"obj-$(CONFIG_REGULATOR_EVERT_PM660L_LCDB) += evert-pm660l-lcdb.o\n"


def insert_before(path, anchor, addition):
    source = path.read_bytes()
    if b"\r\n" in source:
        anchor = anchor.replace(b"\n", b"\r\n")
        addition = addition.replace(b"\n", b"\r\n")
    if source.count(anchor) != 1:
        raise ValueError(f"missing unique anchor for {path}")
    if addition + anchor in source:
        return source
    return source.replace(anchor, addition + anchor, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    tree = parser.parse_args().tree
    here = Path(__file__).resolve().parent
    regulator = tree / "drivers/regulator"
    dts = tree / "arch/arm64/boot/dts/qcom"
    dtsi = "sdm630-motorola-evert-lcdb-probe.dtsi"
    driver = "evert-pm660l-lcdb.c"

    try:
        files = {
            regulator / "Kconfig": insert_before(
                regulator / "Kconfig", b"config REGULATOR_QCOM_LABIBB\n", KCONFIG),
            regulator / "Makefile": insert_before(
                regulator / "Makefile",
                b"obj-$(CONFIG_REGULATOR_QCOM_LABIBB) += qcom-labibb-regulator.o\n", MAKEFILE),
            regulator / driver: (here / driver).read_text(encoding="utf-8").encode(),
            dts / dtsi: (here / dtsi).read_text(encoding="utf-8").encode(),
        }
        for path, content in files.items():
            if not path.exists() or path.read_bytes() != content:
                temporary = path.with_suffix(path.suffix + ".evert-tmp")
                temporary.write_bytes(content)
                temporary.replace(path)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
