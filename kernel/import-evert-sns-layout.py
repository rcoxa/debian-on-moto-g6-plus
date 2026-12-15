#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build a review copy with Evert group-size and end-of-file checks."""
import argparse
from pathlib import Path
import re

SIZE = 27426
SPECIAL = {
    20: (0x3000, 126), 1000: (0x0a00, 15), 1001: (0x0b00, 15), 2980: (0x2a00, 126),
    10000: (0x6400, 24), 10002: (0x6600, 2), 10003: (0x6700, 8),
    10004: (0x6800, 30), 10007: (0x6b00, 34),
}
MISSING = {10000, 10002, 10003, 10004, 10007}
MARKER = "evert-sns-v1"
DRIVER = Path("drivers/soc/qcom/qcom_sns_reg.c")


def base_groups(source):
    part = source.split("group_map[] = {", 1)[1].split("};", 1)[0]
    rows = re.findall(r"\{\s*(\d+), (0x\w+), (0x\w+) \}", part)
    base = {int(g): (int(o, 16), int(n, 16)) for g, o, n in rows}
    assert len(rows) == len(base) == 97
    assert MISSING == SPECIAL.keys() - base.keys()
    assert all(0 < n <= 256 and o + n <= SIZE for o, n in base.values())
    return base


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unexpected registry source")
    return text.replace(old, new)


def transform(source):
    base_groups(source)
    assert MARKER not in source
    entries = ''.join(f"\t{{ {g}, 0x{o:04x}, {n} }},\n" for g, (o, n) in SPECIAL.items())
    hook = """/* Evert diagnostic. No calibration is embedded in the kernel. */
#define EVERT_SNS_REG_SIZE 27426U
static const struct group_map_entry evert_sns_overrides[] = {
""" + entries + """};

static const struct group_map_entry *evert_sns_match(u16 id, size_t bytes, bool evert)
{
	int i;

	if (!evert || bytes != EVERT_SNS_REG_SIZE)
		return NULL;
	for (i = 0; i < ARRAY_SIZE(evert_sns_overrides); i++)
		if (evert_sns_overrides[i].group_id == id)
			return &evert_sns_overrides[i];
	return NULL;
}

static bool evert_sns_fits(const struct group_map_entry *group, size_t bytes)
{
	return group->size && group->size <= SNS_REG_GROUP_DATA_MAX_LEN &&
	       group->offset < bytes && group->size <= bytes - group->offset;
}

"""
    anchor = 'static const struct group_map_entry *group_map_entry_by_id(short gid)'
    source = once(source, anchor, hook + anchor)
    a = source.index("static void qcom_sns_reg_get_group_req_handler(")
    z = source.index("static const struct qmi_msg_handler", a)
    before, source, after = source[:a], source[a:z], source[z:]
    source = once(source, '\tint ret;\n\n\tgroup = group_map_entry_by_id(req->id);',
                  '\tconst struct firmware *fw;\n\tbool override;\n\tint ret;')
    key = '\tmutex_lock(&qcom_sns_reg_mutex);'
    source = once(source, key, key + """
	fw = __qcom_sns_reg_data->fw;
	group = evert_sns_match(req->id, fw ? fw->size : 0,
				of_machine_is_compatible("motorola,evert"));
	override = !!group;
	if (!override)
		group = group_map_entry_by_id(req->id);
""")
    source = once(source, """if (!__qcom_sns_reg_data->fw
			|| group->offset >= __qcom_sns_reg_data->fw->size
			|| (group->offset + group->size) >= __qcom_sns_reg_data->fw->size)""",
                  """if (!fw || (override ? !evert_sns_fits(group, fw->size) :
			    group->offset + group->size >= fw->size))""")
    key = '\tmutex_unlock(&qcom_sns_reg_mutex);'
    source = once(source, key, """	if (override)
		pr_info_ratelimited("evert-sns-v1 id=%u bytes=%u result=%u sent=%d\\n",
				    req->id, rsp->data_len, rsp->result, ret);
""" + key)
    return before + source + after


def native_check(source):
    # Compile the actual C lookup and bounds test with a host compiler.
    import subprocess
    import tempfile
    import os
    body = transform(source)
    helper = body[body.index("#define EVERT_SNS_REG_SIZE"):body.index("static const struct group_map_entry *group_map_entry_by_id")]
    program = """#include <stddef.h>
#include <stdbool.h>
#include <assert.h>
#include <stdint.h>
typedef uint16_t u16;
#define ARRAY_SIZE(a) (sizeof(a)/sizeof(*a))
#define SNS_REG_GROUP_DATA_MAX_LEN 256
struct group_map_entry { u16 group_id; u16 offset; size_t size; };
""" + helper + """
int main(void) {
    unsigned hits = 0;
    for (unsigned id=0; id<=65535; id++) {
        assert(!evert_sns_match(id, 27426, false));
        assert(!evert_sns_match(id, 27425, true));
        assert(!evert_sns_match(id, 27427, true));
        const struct group_map_entry *p=evert_sns_match(id, 27426, true);
        if (!p) continue;
        hits++;
        assert(p->group_id == id && evert_sns_fits(p, 27426));
        assert(!evert_sns_fits(p, p->offset + p->size - 1));
        assert(!evert_sns_fits(p, 0));
        assert(evert_sns_fits(p, p->offset + p->size));
    }
    struct group_map_entry bad = {0,0,257};
    assert(!evert_sns_fits(&bad, 27426));
    bad.size=0;
    assert(!evert_sns_fits(&bad, 27426));
    assert(hits==9);
    assert(evert_sns_match(10007, 27426, true)->size==34);
}
"""
    with tempfile.TemporaryDirectory(dir=os.getcwd()) as work:
        target = Path(work) / "check"
        subprocess.run(["cc","-std=c11","-Wall","-Werror","-x","c","-","-o",str(target)],
                       input=program,text=True,check=True)
        subprocess.run([str(target)],check=True)
    print("Lookup, isolation and EOF checks passed for all 65536 IDs")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Unmodified qcom_sns_reg.c")
    parser.add_argument("--output", type=Path, help="Create a new file. Existing files are refused.")
    args = parser.parse_args()
    if args.source.name != DRIVER.name or args.source.is_symlink() or not args.source.is_file():
        parser.error("Supply the original kernel C file.")
    source = args.source.read_text(encoding="utf-8")
    native_check(source)
    if args.output:
        patched = transform(source)
        with args.output.open("x", encoding="utf-8", newline="\n") as out:
            out.write(patched)
