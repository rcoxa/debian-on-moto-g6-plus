"""Install the Evert Tianma panel driver and binding into a kernel source copy."""

import argparse
from pathlib import Path


KCONFIG = (
    "config DRM_PANEL_MOTOROLA_EVERT_TIANMA\n"
    '\ttristate "Motorola Evert Tianma HX8399 DSI panel"\n'
    "\tdepends on OF && DRM_MIPI_DSI && BACKLIGHT_CLASS_DEVICE\n"
    "\tdepends on REGULATOR\n"
    "\thelp\n"
    "\t  Support the Tianma 1080 x 2160 panel fitted to some Moto G6 Plus\n"
    "\t  variants. The panel requires external LCD bias and backlight.\n"
)
MAKEFILE = (
    "obj-$(CONFIG_DRM_PANEL_MOTOROLA_EVERT_TIANMA) += panel-motorola-evert-tianma.o\n"
)


def insert_before(path, anchor, addition):
    source = path.read_bytes()
    newline = b"\r\n" if b"\r\n" in source else b"\n"
    anchor = anchor.encode().replace(b"\n", newline)
    addition = addition.encode().replace(b"\n", newline)
    if source.count(addition) == 1:
        return source
    if source.count(anchor) != 1 or addition in source:
        raise ValueError(f"{path}: unexpected content near insertion point")
    return source.replace(anchor, addition + anchor, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path, help="isolated SDM660 kernel source copy")
    args = parser.parse_args()
    panel = args.tree / "drivers/gpu/drm/panel"
    board = args.tree / "arch/arm64/boot/dts/qcom"
    bindings = args.tree / "Documentation/devicetree/bindings/display/panel"
    here = Path(__file__).resolve().parent

    try:
        changes = {}
        for destination, name in (
            (panel, "panel-motorola-evert-tianma.c"),
            (board, "sdm630-motorola-evert-panel-probe.dtsi"),
            (bindings, "motorola,evert-tianma-hx8399.yaml"),
        ):
            target = destination / name
            contents = (here / name).read_bytes()
            if not target.exists():
                changes[target] = contents
            elif target.read_bytes() != contents:
                raise ValueError(f"{target}: refusing to overwrite an existing source file")

        for path, anchor, addition in (
            (panel / "Kconfig", "config DRM_PANEL_NEWVISION_NV3052C\n", KCONFIG + "\n"),
            (panel / "Makefile", "obj-$(CONFIG_DRM_PANEL_NEWVISION_NV3052C)", MAKEFILE),
        ):
            contents = insert_before(path, anchor, addition)
            if contents != path.read_bytes():
                changes[path] = contents
    except (OSError, ValueError) as error:
        parser.error(str(error))

    for path, contents in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)
        print(path)
    if not changes:
        print("Evert Tianma panel support already installed")


if __name__ == "__main__":
    main()
