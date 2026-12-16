// SPDX-License-Identifier: GPL-2.0-only
/* Included in pmi8998_fg.c for the Evert telemetry branch only.
 * This observer owns no regulator, interrupt, charger setting or GPIO.
 */
static bool evert_usb_online(unsigned int plug, unsigned int path)
{
	return (plug & BIT(4)) && !(path & BIT(6)) &&
		(path & (BIT(4) | BIT(0))) == (BIT(4) | BIT(0));
}

static int evert_sample_status(bool online, unsigned int stage,
			       unsigned int flags, unsigned int control,
			       int ua, int soc)
{
	if (!online)
		return ua < 0 ? POWER_SUPPLY_STATUS_DISCHARGING :
				POWER_SUPPLY_STATUS_UNKNOWN;

	/* Refuse to infer charging from USB, a full gauge or a soft limit. */
	if (flags & (BIT(6) | BIT(5) | BIT(4) | BIT(1) | BIT(0)))
		return POWER_SUPPLY_STATUS_NOT_CHARGING;
	if ((stage & 7) == 5 && soc == 100 && ua >= 0)
		return POWER_SUPPLY_STATUS_FULL;
	if ((stage & 7) >= 5 || !(control & BIT(7)) || !(control & BIT(4)) ||
	    (control & (BIT(6) | BIT(5))))
		return POWER_SUPPLY_STATUS_NOT_CHARGING;
	if (ua > 0)
		return POWER_SUPPLY_STATUS_CHARGING;
	return ua < 0 ? POWER_SUPPLY_STATUS_DISCHARGING :
				POWER_SUPPLY_STATUS_NOT_CHARGING;
}

static int evert_input(struct pmi8998_fg_chip *chip, int *present, int *online)
{
	unsigned int plug, path;
	int ret;

	ret = regmap_read(chip->regmap, 0x1310, &plug);
	if (ret)
		return ret;
	ret = regmap_read(chip->regmap, 0x160b, &path);
	if (ret)
		return ret;
	*present = !!(plug & BIT(4));
	*online = evert_usb_online(plug, path);
	return 0;
}

static int evert_status(struct pmi8998_fg_chip *chip, int online, int *status)
{
	unsigned int stage, flags, control;
	int ret, ua, soc;

	ret = regmap_read(chip->regmap, 0x1006, &stage);
	if (ret)
		return ret;
	ret = regmap_read(chip->regmap, 0x1007, &flags);
	if (ret)
		return ret;
	ret = regmap_read(chip->regmap, 0x100b, &control);
	if (ret)
		return ret;
	ret = pmi8998_fg_get_current(chip, &ua);
	if (ret)
		return ret;
	ret = pmi8998_fg_get_capacity(chip, &soc);
	if (ret)
		return ret;
	*status = evert_sample_status(online, stage, flags, control, ua, soc);
	return 0;
}

static int evert_usb_property(struct power_supply *psy,
			      enum power_supply_property psp,
			      union power_supply_propval *val)
{
	struct pmi8998_fg_chip *chip = power_supply_get_drvdata(psy);
	int present, online, ret;

	if (psp != POWER_SUPPLY_PROP_ONLINE && psp != POWER_SUPPLY_PROP_PRESENT)
		return -EINVAL;
	ret = evert_input(chip, &present, &online);
	if (!ret)
		val->intval = psp == POWER_SUPPLY_PROP_PRESENT ? present : online;
	return ret;
}

static int evert_battery_property(struct power_supply *psy,
				  enum power_supply_property psp,
				  union power_supply_propval *val)
{
	struct pmi8998_fg_chip *chip = power_supply_get_drvdata(psy);
	int present, online, ret;

	if (psp != POWER_SUPPLY_PROP_STATUS)
		return pmi8998_fg_get_property(psy, psp, val);
	ret = evert_input(chip, &present, &online);
	if (ret)
		return ret;
	return evert_status(chip, online, &val->intval);
}

static const enum power_supply_property evert_usb_props[] = {
	POWER_SUPPLY_PROP_PRESENT, POWER_SUPPLY_PROP_ONLINE,
};

static const struct power_supply_desc evert_usb_desc = {
	.name = "evert-usb",
	.type = POWER_SUPPLY_TYPE_USB,
	.properties = evert_usb_props,
	.num_properties = ARRAY_SIZE(evert_usb_props),
	.get_property = evert_usb_property,
};

static void evert_poll_power(struct work_struct *work)
{
	struct pmi8998_fg_chip *chip = container_of(to_delayed_work(work),
					struct pmi8998_fg_chip, evert_poll);
	int present, online, status, soc;

	if (!evert_input(chip, &present, &online) &&
	    !evert_status(chip, online, &status) &&
	    !pmi8998_fg_get_capacity(chip, &soc)) {
		if (present != chip->evert_present || online != chip->evert_online) {
			chip->evert_present = present;
			chip->evert_online = online;
			power_supply_changed(chip->evert_usb);
		}
		if (status != chip->evert_status || soc != chip->evert_soc) {
			chip->evert_status = status;
			chip->evert_soc = soc;
			power_supply_changed(chip->batt_psy);
		}
	}
	queue_delayed_work(system_freezable_wq, &chip->evert_poll, 15 * HZ);
}
