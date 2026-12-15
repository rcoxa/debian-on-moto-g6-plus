#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generate the two review files for the Evert IIO accelerometer test."""
import argparse
from pathlib import Path


CORE = Path("drivers/iio/common/qcom_smgr/qcom_smgr.c")
ACCEL = Path("drivers/iio/accel/qcom_smgr_accel.c")
ACCEL_PROBE = "static int qcom_smgr_accel_probe(struct platform_device *pdev)\n"
TIMESTAMP = """	{
		.type = IIO_TIMESTAMP,
		.channel = -1,
		.scan_index = 3,
		.scan_type = {
			.sign = 'u',
			.realbits = 32,
			.storagebits = 64,
			.endianness = IIO_LE,
		},
	},
"""
HANDLER = "static void qcom_smgr_buffering_report_handler(struct qmi_handle *hdl,\n"
ACCEL_SCAN = """static void qcom_smgr_push_accel(struct iio_dev *iio_dev,
				  const struct sns_smgr_buffering_report_ind *ind,
				  u8 sensor_id)
{
	struct {
		__le32 values[3];
		u32 padding;
		aligned_s64 timestamp;
	} scan = {};
	u32 index = ind->metadata.val1;
	unsigned int start = index >> 24;
	unsigned int count = ind->metadata.sample_count;
	u32 ticks_behind = 0;
	s64 received_ns;
	unsigned int i;

	/* The primary accelerometer request has exactly one report index. */
	if ((u8)index != 1 || (u8)(index >> 8) != sensor_id ||
	    (u8)(index >> 16) != SNS_SMGR_DATA_TYPE_PRIMARY ||
	    !count || start + count > ind->samples_len)
		return;

	/* Anchor the newest sample at reception in the selected IIO clock.
	 * Earlier samples retain the ADSP's relative timing within this batch.
	 */
	received_ns = iio_get_time_ns(iio_dev);
	for (i = 1; i < count; i++)
		ticks_behind += ind->samples[start + i].val3;

	for (i = 0; i < count; i++) {
		const struct sns_smgr_buffering_report_sample *sample = &ind->samples[start + i];
		s64 lag_ns = div_u64((u64)ticks_behind * NSEC_PER_SEC, SMGR_TICKS_PER_SECOND);

		if (lag_ns <= received_ns) {
			scan.values[0] = cpu_to_le32(sample->values[0]);
			scan.values[1] = cpu_to_le32(sample->values[1]);
			scan.values[2] = cpu_to_le32(sample->values[2]);
			iio_push_to_buffers_with_ts(iio_dev, &scan, sizeof(scan),
						    received_ns - lag_ns);
		}
		if (i + 1 < count)
			ticks_behind -= ind->samples[start + i + 1].val3;
	}
}

"""
OLD_PUSH = """		if (!sensor->iio_dev)
			/* Corresponding driver was unloaded. Ignore remaining reports. */
			return;
"""


def replace_once(source, before, after):
    if source.count(after) == 1:
        return source
    if source.count(before) != 1:
        raise ValueError(f"unexpected SMGR source near {before.splitlines()[0]!r}")
    return source.replace(before, after, 1)


def update_core(source):
    source = replace_once(source, "#include <linux/types.h>\n",
                          "#include <linux/time64.h>\n#include <linux/types.h>\n")
    source = replace_once(source, HANDLER, ACCEL_SCAN + HANDLER)
    return replace_once(source, OLD_PUSH, OLD_PUSH + """
		if (sensor->type == SNS_SMGR_SENSOR_TYPE_ACCEL) {
			qcom_smgr_push_accel(sensor->iio_dev, ind, sensor->id);
			break;
		}
""")


def update_accel(source):
    source = replace_once(source, TIMESTAMP, "\tIIO_CHAN_SOFT_TIMESTAMP(3),\n")
    source = replace_once(source, ACCEL_PROBE,
                          "/* Always push full XYZ; the IIO core demultiplexes subsets. */\n"
                          "static const unsigned long qcom_smgr_accel_scan_masks[] = { GENMASK(2, 0), 0 };\n\n"
                          + ACCEL_PROBE)
    probe_channels = "\tiio_dev->num_channels = ARRAY_SIZE(qcom_smgr_accel_iio_channels);\n"
    return replace_once(source, probe_channels,
                        probe_channels + "\tiio_dev->available_scan_masks = qcom_smgr_accel_scan_masks;\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path, help="Directory with the pinned Linux source")
    parser.add_argument("output", type=Path, help="Create a new output directory")
    args = parser.parse_args()
    files = {}
    for name, transform in ((CORE, update_core), (ACCEL, update_accel)):
        source = (args.tree / name).read_text(encoding="utf-8")
        files[name.name] = transform(source)
    args.output.mkdir(mode=0o700)
    for name, result in files.items():
        with (args.output / name).open("x", encoding="utf-8", newline="\n") as target:
            target.write(result)


if __name__ == "__main__":
    main()
