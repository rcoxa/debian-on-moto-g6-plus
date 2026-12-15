// SPDX-License-Identifier: GPL-2.0-only
/* Fixed LCD bias supply on the Moto G6 Plus with PM660L revision 2. */

#include <linux/bits.h>
#include <linux/interrupt.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/regmap.h>
#include <linux/regulator/driver.h>
#include <soc/qcom/qcom-spmi-pmic.h>

#define LCDB_RT_STATUS		0x10
#define LCDB_BOOST_VOUT		0x41
#define LCDB_MODULE_READY	0x45
#define LCDB_MODULE_ENABLE	0x46
#define LCDB_MISC_CONTROL	0x60
#define LCDB_LDO_VOUT		0x71
#define LCDB_NCP_VOUT		0x81

#define LCDB_POWER_GOOD		BIT(0)
#define LCDB_SHORT_CIRCUIT	BIT(1)
#define LCDB_MODULE_ON		BIT(7)
#define LCDB_MODULE_ARMED	BIT(7)
#define LCDB_PROTECTION_OFF	BIT(0)
#define LCDB_SELECTOR_MASK	GENMASK(4, 0)
#define LCDB_BOOST_5600_MV	18
#define LCDB_BIAS_5500_MV	21

struct evert_lcdb {
	struct device *dev;
	struct regmap *regmap;
	struct regulator_dev *rdev;
	struct mutex lock;
	unsigned int base;
	bool faulted;
};

static int evert_lcdb_check_selector(struct evert_lcdb *lcdb, unsigned int reg,
				     unsigned int selector)
{
	unsigned int value;
	int ret;

	ret = regmap_read(lcdb->regmap, lcdb->base + reg, &value);
	if (ret)
		return ret;
	return (value & LCDB_SELECTOR_MASK) == selector ? 0 : -EINVAL;
}

static int evert_lcdb_is_enabled(struct regulator_dev *rdev)
{
	struct evert_lcdb *lcdb = rdev_get_drvdata(rdev);
	unsigned int value;
	int ret;

	ret = regmap_read(lcdb->regmap, lcdb->base + LCDB_MODULE_ENABLE, &value);
	return ret ?: !!(value & LCDB_MODULE_ON);
}

static int evert_lcdb_enable_locked(struct evert_lcdb *lcdb)
{
	struct regmap *map = lcdb->regmap;
	unsigned int base = lcdb->base;
	unsigned int value;
	int ret;

	if (lcdb->faulted)
		return -EIO;
	ret = regmap_read(map, base + LCDB_MISC_CONTROL, &value);
	if (ret)
		return ret;
	if (value & LCDB_PROTECTION_OFF)
		return -EIO;

	/* Both bias rails are set together while the module is off. */
	ret = regmap_update_bits(map, base + LCDB_BOOST_VOUT,
				 LCDB_SELECTOR_MASK, LCDB_BOOST_5600_MV);
	if (ret)
		return ret;
	ret = regmap_update_bits(map, base + LCDB_LDO_VOUT,
				 LCDB_SELECTOR_MASK, LCDB_BIAS_5500_MV);
	if (ret)
		return ret;
	ret = regmap_update_bits(map, base + LCDB_NCP_VOUT,
				 LCDB_SELECTOR_MASK, LCDB_BIAS_5500_MV);
	if (ret)
		return ret;
	ret = regmap_set_bits(map, base + LCDB_MODULE_READY, LCDB_MODULE_ARMED);
	if (ret)
		return ret;

	/* PM660L needs an enable/disable cycle before enabling the module. */
	ret = regmap_write(map, base + LCDB_MODULE_ENABLE, LCDB_MODULE_ON);
	if (ret)
		return ret;
	ret = regmap_write(map, base + LCDB_MODULE_ENABLE, 0);
	if (ret)
		goto disable;
	ret = regmap_read(map, base + LCDB_RT_STATUS, &value);
	if (ret)
		return ret;
	if (value & LCDB_SHORT_CIRCUIT)
		return -EIO;
	ret = regmap_write(map, base + LCDB_MODULE_ENABLE, LCDB_MODULE_ON);
	if (ret)
		goto disable;
	ret = regmap_read_poll_timeout(map, base + LCDB_RT_STATUS, value,
			(value & (LCDB_SHORT_CIRCUIT | LCDB_POWER_GOOD)), 500, 25000);
	if (!ret && (value & LCDB_SHORT_CIRCUIT))
		ret = -EIO;
	if (!ret)
		return 0;

disable:
	if (regmap_write(map, base + LCDB_MODULE_ENABLE, 0))
		dev_err(lcdb->dev, "failed to turn LCD bias off after enable error\n");
	return ret;
}

static int evert_lcdb_enable(struct regulator_dev *rdev)
{
	struct evert_lcdb *lcdb = rdev_get_drvdata(rdev);
	int ret;

	mutex_lock(&lcdb->lock);
	ret = evert_lcdb_is_enabled(rdev);
	if (ret == 0)
		ret = evert_lcdb_enable_locked(lcdb);
	else if (ret > 0)
		ret = 0;
	mutex_unlock(&lcdb->lock);
	return ret;
}

static int evert_lcdb_disable(struct regulator_dev *rdev)
{
	struct evert_lcdb *lcdb = rdev_get_drvdata(rdev);
	int ret;

	mutex_lock(&lcdb->lock);
	ret = regmap_write(lcdb->regmap, lcdb->base + LCDB_MODULE_ENABLE, 0);
	mutex_unlock(&lcdb->lock);
	return ret;
}

static irqreturn_t evert_lcdb_short_irq(int irq, void *data)
{
	struct evert_lcdb *lcdb = data;

	mutex_lock(&lcdb->lock);
	lcdb->faulted = true;
	if (regmap_write(lcdb->regmap, lcdb->base + LCDB_MODULE_ENABLE, 0))
		dev_err(lcdb->dev, "failed to turn off LCD bias after short circuit\n");
	mutex_unlock(&lcdb->lock);

	dev_err_ratelimited(lcdb->dev, "LCD bias short circuit\n");
	regulator_notifier_call_chain(lcdb->rdev, REGULATOR_EVENT_OVER_CURRENT, NULL);
	return IRQ_HANDLED;
}

static const struct regulator_ops evert_lcdb_ops = {
	.enable = evert_lcdb_enable,
	.disable = evert_lcdb_disable,
	.is_enabled = evert_lcdb_is_enabled,
};

static const struct regulator_desc evert_lcdb_desc = {
	.name = "evert-lcd-bias",
	.type = REGULATOR_VOLTAGE,
	.owner = THIS_MODULE,
	.ops = &evert_lcdb_ops,
	.n_voltages = 1,
	.fixed_uV = 5500000,
};

static int evert_lcdb_check_handoff(struct evert_lcdb *lcdb)
{
	unsigned int value;
	int ret;

	ret = regmap_read(lcdb->regmap, lcdb->base + LCDB_MODULE_ENABLE, &value);
	if (ret || !(value & LCDB_MODULE_ON))
		return ret;
	ret = regmap_read(lcdb->regmap, lcdb->base + LCDB_RT_STATUS, &value);
	if (ret)
		return ret;
	if ((value & (LCDB_POWER_GOOD | LCDB_SHORT_CIRCUIT)) != LCDB_POWER_GOOD)
		return -EIO;
	ret = evert_lcdb_check_selector(lcdb, LCDB_BOOST_VOUT, LCDB_BOOST_5600_MV);
	if (ret)
		return ret;
	ret = evert_lcdb_check_selector(lcdb, LCDB_LDO_VOUT, LCDB_BIAS_5500_MV);
	if (ret)
		return ret;
	return evert_lcdb_check_selector(lcdb, LCDB_NCP_VOUT, LCDB_BIAS_5500_MV);
}

static int evert_lcdb_probe(struct platform_device *pdev)
{
	struct regulator_config config = {};
	struct device *dev = &pdev->dev;
	const struct qcom_spmi_pmic *pmic;
	struct evert_lcdb *lcdb;
	int irq, ret;

	pmic = qcom_pmic_get(dev);
	if (IS_ERR(pmic))
		return dev_err_probe(dev, PTR_ERR(pmic), "PMIC revision unavailable\n");
	if (pmic->subtype != PM660L_SUBTYPE || pmic->major != 2)
		return dev_err_probe(dev, -ENODEV, "expected PM660L revision 2\n");

	lcdb = devm_kzalloc(dev, sizeof(*lcdb), GFP_KERNEL);
	if (!lcdb)
		return -ENOMEM;
	lcdb->dev = dev;
	lcdb->regmap = dev_get_regmap(dev->parent, NULL);
	if (!lcdb->regmap)
		return -ENODEV;
	mutex_init(&lcdb->lock);
	ret = of_property_read_u32(dev->of_node, "reg", &lcdb->base);
	if (ret)
		return ret;
	ret = evert_lcdb_check_handoff(lcdb);
	if (ret)
		return dev_err_probe(dev, ret, "unexpected LCD bias boot state\n");
	irq = platform_get_irq(pdev, 0);
	if (irq < 0)
		return irq;

	config.dev = dev;
	config.of_node = dev->of_node;
	config.driver_data = lcdb;
	lcdb->rdev = devm_regulator_register(dev, &evert_lcdb_desc, &config);
	if (IS_ERR(lcdb->rdev))
		return dev_err_probe(dev, PTR_ERR(lcdb->rdev), "regulator registration failed\n");

	return devm_request_threaded_irq(dev, irq, NULL, evert_lcdb_short_irq,
					 IRQF_ONESHOT, dev_name(dev), lcdb);
}

static const struct of_device_id evert_lcdb_of_match[] = {
	{ .compatible = "motorola,evert-pm660l-lcdb" },
	{}
};
MODULE_DEVICE_TABLE(of, evert_lcdb_of_match);

static struct platform_driver evert_lcdb_driver = {
	.probe = evert_lcdb_probe,
	.driver = {
		.name = "evert-pm660l-lcdb",
		.of_match_table = evert_lcdb_of_match,
	},
};
module_platform_driver(evert_lcdb_driver);

MODULE_DESCRIPTION("Moto G6 Plus PM660L LCD bias supply");
MODULE_LICENSE("GPL");
