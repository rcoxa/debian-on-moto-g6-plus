/* SPDX-License-Identifier: GPL-2.0-only */
/* Read-only Evert snapshot. Exposed on the battery device only.
 * The index starts from the last measured boot plateau, not a prior prediction.
 * Skip ambiguous samples. Never register a cpufreq or charger controller.
 */
#include "evert-decisions.inc"

static void evert_observe_busy(struct pmi8998_fg_chip *chip, int *load, int *khz)
{
	static const unsigned int perf[] = {
		787200, 1113600, 1344000, 1516800, 1670400,
		1881600, 2016000, 2150400, 2208000
	};
	u64 idle, wall, delta, slept;
	int c, idx, peak = 0;
	bool valid = true;

	*load = *khz = -1;
	cpus_read_lock();
	if (num_online_cpus() != 2 || !cpu_online(0) || !cpu_online(1)) {
		chip->ev_wall[0] = chip->ev_wall[1] = 0;
		goto done;
	}
	for (c = 0; c < 2; ++c) {
		wall = 0;
		idle = get_cpu_idle_time(c, &wall, 0);
		delta = wall - chip->ev_wall[c];
		slept = idle - chip->ev_idle[c];
		if (!chip->ev_wall[c] || delta < 200000 || delta > 30000000 ||
		    slept > delta || idle == U64_MAX)
			valid = false;
		else
			peak = max(peak, (int)div64_u64((delta - slept) * 100, delta));
		chip->ev_wall[c] = idle == U64_MAX ? 0 : wall;
		chip->ev_idle[c] = idle;
	}
	if (valid) {
		idx = evert_index(perf, ARRAY_SIZE(perf), 4, peak, 1, ARRAY_SIZE(perf) - 1);
		if (idx >= 0 && idx < ARRAY_SIZE(perf)) {
			*load = peak;
			*khz = perf[idx];
		}
	}
done:
	cpus_read_unlock();
}

static ssize_t evert_observation_show(struct device *dev,
				     struct device_attribute *attr, char *buf)
{
	struct power_supply *psy = dev_get_drvdata(dev);
	struct pmi8998_fg_chip *chip = power_supply_get_drvdata(psy);
	unsigned int stage, flags, control, cmd, jeita, wd, fcc, fv, icl, ext;
	int present, online, temp, uv, ua, soc, step, busy, predicted;
	bool reject;

	if (evert_input(chip, &present, &online) ||
	    pmi8998_fg_get_temperature(chip, &temp) ||
	    pmi8998_fg_get_voltage(chip, &uv) ||
	    pmi8998_fg_get_current(chip, &ua) ||
	    pmi8998_fg_get_capacity(chip, &soc) ||
	    regmap_read(chip->regmap, 0x1006, &stage) ||
	    regmap_read(chip->regmap, 0x1007, &flags) ||
	    regmap_read(chip->regmap, 0x100b, &control) ||
	    regmap_read(chip->regmap, 0x100c, &ext) ||
	    regmap_read(chip->regmap, 0x1042, &cmd) ||
	    regmap_read(chip->regmap, 0x1061, &fcc) ||
	    regmap_read(chip->regmap, 0x1070, &fv) ||
	    regmap_read(chip->regmap, 0x1090, &jeita) ||
	    regmap_read(chip->regmap, 0x1607, &icl) ||
	    regmap_read(chip->regmap, 0x1651, &wd))
		return -EIO;

	reject = !present || !online || !(control & BIT(7)) ||
		 (flags & 127) || (ext & BIT(7));
	step = evert_classify(temp, soc, uv, ua, present, 15, 0, reject);
	mutex_lock(&chip->ev_lock);
	evert_observe_busy(chip, &busy, &predicted);
	mutex_unlock(&chip->ev_lock);

	return sysfs_emit(buf, "v=1 passive=1 online=%d decic=%d soc=%d uv=%d ua=%d "
			  "stage=%u faults=%u limited=%u command=%u enabled=%u "
			  "hard=%u soft=%u wd=%u fcc_raw=%u fv_raw=%u icl_raw=%u "
			  "step=%d busy=%d estimate_khz=%d\n",
			  online, temp, soc, uv, ua, stage & 7, flags & 127,
			  (flags >> 7) & 1, cmd & 1, (control >> 4) & 1,
			  (jeita >> 4) & 1, jeita & 15, wd & 3, fcc, fv, icl,
			  step, busy, predicted);
}
static DEVICE_ATTR_RO(evert_observation);
static struct attribute *evert_snapshot_attrs[] = {
	&dev_attr_evert_observation.attr, NULL
};
ATTRIBUTE_GROUPS(evert_snapshot);
