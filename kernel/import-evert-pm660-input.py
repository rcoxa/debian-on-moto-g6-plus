#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generate only a modified fuel gauge translation unit for a disposable build."""
import argparse
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CODE = (HERE / "evert-pm660-input.inc").read_text(encoding="ascii")


COMPATIBLE = "motorola,evert-pm660-fg-telemetry"

TELEMETRY_DESC = r'''static enum power_supply_property evert_fg_telemetry_props[] = {
	POWER_SUPPLY_PROP_CAPACITY,
	POWER_SUPPLY_PROP_CURRENT_NOW,
	POWER_SUPPLY_PROP_VOLTAGE_NOW,
	POWER_SUPPLY_PROP_TEMP,
};

static const struct power_supply_desc evert_fg_telemetry_desc = {
	.name = "evert-battery",
	.type = POWER_SUPPLY_TYPE_BATTERY,
	.properties = evert_fg_telemetry_props,
	.num_properties = ARRAY_SIZE(evert_fg_telemetry_props),
	.get_property = pmi8998_fg_get_property,
};

'''


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"unexpected source near {old.strip()!r}")
    return source.replace(old, new, 1)


def transform_driver(source):
    match = f'\t{{ .compatible = "{COMPATIBLE}" }},\n'
    if match in source:
        return source

    if "#include <linux/of.h>\n" not in source:
        source = replace_once(source, "#include <linux/of_address.h>\n",
                              "#include <linux/of.h>\n#include <linux/of_address.h>\n")
    descriptor = "static const struct power_supply_desc batt_psy_desc = {\n"
    source = replace_once(source, descriptor, TELEMETRY_DESC + descriptor)

    base_assignment = "\tchip->base = be32_to_cpu(*prop_addr);\n"
    probe = r'''
	/* The Evert telemetry path uses only direct measurement reads. */
	if (of_device_is_compatible(pdev->dev.of_node, "COMPATIBLE")) {
		if (!of_machine_is_compatible("motorola,evert") ||
		    chip->base != 0x4000)
			return -ENODEV;

		supply_config.drv_data = chip;
		chip->batt_psy = devm_power_supply_register(chip->dev,
							    &evert_fg_telemetry_desc,
							    &supply_config);
		return PTR_ERR_OR_ZERO(chip->batt_psy);
	}
'''.replace("COMPATIBLE", COMPATIBLE)
    source = replace_once(source, base_assignment, base_assignment + probe)

    generic_match = '\t{ .compatible = "qcom,pmi8998-fg" },\n'
    return replace_once(source, generic_match, generic_match + match)


def transform(src):
    assert __debug__ and "evert_fg_telemetry_desc" in src
    assert "chip->base != 0x4000" in src and 'of_machine_is_compatible("motorola,evert")' in src
    assert set(re.findall(r'\bregmap_(\w+)\(', CODE)) == {"read"}
    assert re.findall(r'regmap_read\(chip->regmap, (0x\w+),', CODE) == [
        "0x1310", "0x160b", "0x1006", "0x1007", "0x100b"]
    assert not any(k in CODE for k in ("set_property", "regmap_write", "update_bits", "irq_request", "writel"))
    if CODE in src:
        assert src.count(CODE) == 1 and src.count("devm_delayed_work_autocancel") == 1
        return src
    assert "evert_poll" not in src
    def once(s, old, new):
        assert s.count(old) == 1
        return s.replace(old, new)
    src = once(src, "#include <linux/device.h>", "#include <linux/device.h>\n#include <linux/devm-helpers.h>")
    decl = "struct pmi8998_fg_chip {\n"
    src = once(src, decl, decl + """\tstruct power_supply *evert_usb;
\tstruct delayed_work evert_poll;
\tint evert_present, evert_online, evert_soc, evert_status;
""")
    props = "static enum power_supply_property evert_fg_telemetry_props[] = {\n"
    src = once(src, props, CODE + "\n\n" + props + "\tPOWER_SUPPLY_PROP_STATUS,\n")
    a = src.index("static const struct power_supply_desc evert_fg_telemetry_desc")
    b = src.index("\n};",a)
    src = src[:a] + once(src[a:b], "pmi8998_fg_get_property", "evert_battery_property") + src[b:]
    start = src.index('if (of_device_is_compatible(pdev->dev.of_node, "motorola,evert-pm660-fg-telemetry"))')
    end = src.index("\n\t}",start)
    src = src[:start] + once(src[start:end], "\t\treturn PTR_ERR_OR_ZERO(chip->batt_psy);", """\t\tif (IS_ERR(chip->batt_psy))
\t\t\treturn PTR_ERR(chip->batt_psy);
\t\tchip->evert_usb = devm_power_supply_register(chip->dev,
\t\t\t\t\t\t\t    &evert_usb_desc,
\t\t\t\t\t\t\t    &supply_config);
\t\tif (IS_ERR(chip->evert_usb))
\t\t\treturn PTR_ERR(chip->evert_usb);
\t\tchip->evert_online = chip->evert_present = -1;
\t\tchip->evert_soc = chip->evert_status = -1;
\t\tret = devm_delayed_work_autocancel(chip->dev, &chip->evert_poll,
\t\t\t\t\t\t   evert_poll_power);
\t\tif (ret)
\t\t\treturn ret;
\t\tqueue_delayed_work(system_freezable_wq, &chip->evert_poll, 15 * HZ);
\t\treturn 0;""") + src[end:]
    assert src.count(".get_property = pmi8998_fg_get_property,") == 1
    return src


def test_source():
    prefix = CODE[:CODE.index("static int evert_input(")]
    return """#include <stdbool.h>
#include <assert.h>
#define BIT(n) (1u<<(n))
enum { POWER_SUPPLY_STATUS_UNKNOWN, POWER_SUPPLY_STATUS_CHARGING,
       POWER_SUPPLY_STATUS_DISCHARGING, POWER_SUPPLY_STATUS_NOT_CHARGING, POWER_SUPPLY_STATUS_FULL };
""" + prefix + """
int main(void) {
 for(int plug=0;plug<256;plug++) for(int path=0;path<256;path++)
  assert(evert_usb_online(plug,path) == ((plug&16) && (path&81)==17));
 int currents[]={-2929,0,400000};
 for(int online=0; online<=1; online++) for(int s=0;s<8;s++)
 for(int f=0;f<256;f++) for(int c=0;c<256;c++) for(int i=0;i<3;i++) {
    int ua=currents[i], r=evert_sample_status(online,s,f,c,ua,94);
    bool allow=online && s<5 && !(f & 115) && (c & 240)==144 && ua>0;
    assert((r==POWER_SUPPLY_STATUS_CHARGING)==allow);
    assert(r!=POWER_SUPPLY_STATUS_FULL);
    if (!online && ua<0) assert(r==POWER_SUPPLY_STATUS_DISCHARGING);
 }
 assert(evert_sample_status(1,7,0,128,-2929,91)==POWER_SUPPLY_STATUS_NOT_CHARGING);
 assert(evert_sample_status(1,5,0,128,0,100)==POWER_SUPPLY_STATUS_FULL);
 assert(evert_sample_status(1,7,0,128,0,100)==POWER_SUPPLY_STATUS_NOT_CHARGING);
 return 0;
}
"""


def integrate_live(source,inc,decisions):
    assert __debug__ and source.count("static void evert_poll_power(")==1
    assert re.findall(r'\bregmap_(\w+)\(',inc)==["read"]*10
    assert re.findall(r'regmap_read\(chip->regmap, (0x\w+),',inc)==[
        "0x1006","0x1007","0x100b","0x100c","0x1042","0x1061","0x1070","0x1090","0x1607","0x1651"]
    assert all(t not in inc+decisions for t in (
        "regmap_write","update_bits","set_property","request_irq","writel","writeb","ioremap","wrmsr",
        "cpufreq_register","cpufreq_driver","clk_set","regulator_","vote(","_store(","__initcall","DEVICE_ATTR_RW"))
    assert "static DEVICE_ATTR_RO(evert_observation);" in inc
    assert "static int evert_index(" in decisions and "static int evert_classify(" in decisions
    assert "evert-live" not in source and "attr_grp" not in source
    def unique(needle,new):
        nonlocal source
        assert source.count(needle)==1
        source=source.replace(needle,new)
    hdr="struct pmi8998_fg_chip {\n"
    unique(hdr,hdr+"\tstruct mutex ev_lock;\n\tu64 ev_wall[2], ev_idle[2];\n")
    start="static enum power_supply_property evert_fg_telemetry_props[] = {"
    unique(start,'#include "evert-live.inc"\n\n'+start)
    first="\t\tsupply_config.drv_data = chip;\n\t\tchip->batt_psy = "
    unique(first,"\t\tmutex_init(&chip->ev_lock);\n\t\tsupply_config.attr_grp = evert_snapshot_groups;\n"+first)
    usb="\t\tchip->evert_usb = devm_power_supply_register("
    unique(usb,"\t\tsupply_config.attr_grp = NULL;\n"+usb)
    return source


def main():
    if not __debug__:
        raise SystemExit("Run with normal Python checks enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Include the optional read-only estimates")
    parser.add_argument("--test-source", action="store_true")
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    if args.test_source and args.source is None and args.output is None:
        print(test_source())
        return
    if args.test_source or not args.source or not args.output:
        parser.error("provide the original source and a fresh output path")
    patched = transform(transform_driver(args.source.read_text()))
    if transform(patched) != patched:
        raise ValueError("Inconsistent observer patch")
    if args.live:
        patched = integrate_live(patched, (HERE / "evert-live.inc").read_text(encoding="ascii"),
                                 (HERE / "evert-decisions.inc").read_text(encoding="ascii"))
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(patched)


if __name__ == "__main__":
    main()
