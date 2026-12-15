// SPDX-License-Identifier: GPL-2.0-only
/*
 * Motorola Evert Tianma 5.93-inch HX8399 MIPI-DSI panel.
 * Timings and DCS commands from Motorola's
 * dsi-panel-mot-tianma-593-1080p-vid-common.dtsi.
 * Copyright (c) 2017, The Linux Foundation. All rights reserved.
 */

#include <linux/delay.h>
#include <linux/gpio/consumer.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>

#include <drm/drm_mipi_dsi.h>
#include <drm/drm_modes.h>
#include <drm/drm_panel.h>
#include <drm/drm_probe_helper.h>
#include <video/mipi_display.h>

static const struct {
	const char *name;
	int min_uv;
	int max_uv;
} tianma_rails[] = {
	{ "vddio", 1880000, 1950000 },
	{ "lcd-ldo", 4600000, 6000000 },
	{ "lcd-ncp", 4600000, 6000000 },
};

struct evert_tianma {
	struct drm_panel panel;
	struct mipi_dsi_device *dsi;
	struct gpio_desc *reset;
	struct regulator *supplies[ARRAY_SIZE(tianma_rails)];
};

static int tianma_on(struct mipi_dsi_device *dsi)
{
	struct mipi_dsi_multi_context ctx = { .dsi = dsi };

	mipi_dsi_dcs_write_seq_multi(&ctx, 0xb9, 0xff, 0x83, 0x99);
	mipi_dsi_dcs_write_seq_multi(&ctx, MIPI_DCS_SET_DISPLAY_BRIGHTNESS, 0x0c, 0xcc);
	mipi_dsi_dcs_write_seq_multi(&ctx, MIPI_DCS_WRITE_CONTROL_DISPLAY, 0x2c);
	mipi_dsi_dcs_write_seq_multi(&ctx, MIPI_DCS_WRITE_POWER_SAVE, 0x01);
	mipi_dsi_msleep(&ctx, 5);
	mipi_dsi_dcs_write_seq_multi(&ctx, 0xca, 0x23, 0x23, 0x23, 0x23, 0x23,
				     0x23, 0x22, 0x20, 0x20);
	mipi_dsi_dcs_exit_sleep_mode_multi(&ctx);
	mipi_dsi_msleep(&ctx, 120);
	mipi_dsi_dcs_write_seq_multi(&ctx, 0xc9, 0x03, 0x00, 0x14, 0x1e, 0x93,
				     0x1e, 0x00, 0x91);
	mipi_dsi_dcs_write_seq_multi(&ctx, 0xb4,
				     0x00, 0xff, 0x00, 0x14, 0x04, 0xa9, 0x00, 0x00, 0x0c,
				     0x00, 0x00, 0x02, 0x00, 0x28, 0x05, 0x0b, 0x0d, 0x21,
				     0x03, 0x01, 0x00, 0x01, 0xb2, 0x87, 0x00, 0x14, 0x04,
				     0xa9, 0x00, 0x00, 0x0c, 0x00, 0x00, 0x02, 0x00, 0x28,
				     0x05, 0x0b, 0x0d, 0x01, 0x00, 0x01, 0xb2, 0x01);
	mipi_dsi_usleep_range(&ctx, 1000, 2000);
	mipi_dsi_dcs_set_display_on_multi(&ctx);
	mipi_dsi_msleep(&ctx, 20);

	return ctx.accum_err;
}

static int tianma_off(struct mipi_dsi_device *dsi)
{
	struct mipi_dsi_multi_context ctx = { .dsi = dsi };

	mipi_dsi_dcs_write_seq_multi(&ctx, 0xb9, 0xff, 0x83, 0x99);
	mipi_dsi_dcs_write_seq_multi(&ctx, 0xb1, 0x00);
	mipi_dsi_dcs_set_display_off_multi(&ctx);
	mipi_dsi_dcs_enter_sleep_mode_multi(&ctx);
	mipi_dsi_msleep(&ctx, 60);
	mipi_dsi_dcs_write_seq_multi(&ctx, 0x4f);

	return ctx.accum_err;
}

static void tianma_power_off(struct evert_tianma *ctx, unsigned int enabled)
{
	while (enabled) {
		unsigned int index = --enabled;
		int ret;

		/* The panel needs at least 15 ms before the I/O rail is cut. */
		if (index == 0)
			msleep(15);
		ret = regulator_disable(ctx->supplies[index]);
		if (ret)
			dev_err(&ctx->dsi->dev, "Failed to disable %s: %d\n",
				tianma_rails[index].name, ret);
	}
}

static int tianma_prepare(struct drm_panel *panel)
{
	struct evert_tianma *ctx = container_of(panel, struct evert_tianma, panel);
	struct device *dev = &ctx->dsi->dev;
	unsigned int enabled;
	int ret;

	for (unsigned int i = 0; i < ARRAY_SIZE(tianma_rails); i++) {
		ret = regulator_set_voltage(ctx->supplies[i], tianma_rails[i].min_uv,
					    tianma_rails[i].max_uv);
		if (ret)
			return dev_err_probe(dev, ret, "Cannot request %s voltage\n",
					     tianma_rails[i].name);
	}

	for (enabled = 0; enabled < ARRAY_SIZE(tianma_rails); enabled++) {
		ret = regulator_enable(ctx->supplies[enabled]);
		if (ret) {
			dev_err(dev, "Failed to enable %s: %d\n",
				tianma_rails[enabled].name, ret);
			goto err_power_off;
		}
	}

	/* Active-low reset: the factory sequence is high, low, high. */
	ret = gpiod_direction_output(ctx->reset, 0);
	if (ret) {
		dev_err(dev, "Failed to configure reset GPIO: %d\n", ret);
		goto err_power_off;
	}
	usleep_range(10000, 11000);
	gpiod_set_value_cansleep(ctx->reset, 1);
	usleep_range(5000, 6000);
	gpiod_set_value_cansleep(ctx->reset, 0);
	msleep(35);

	ret = tianma_on(ctx->dsi);
	if (!ret)
		return 0;

	dev_err(dev, "Failed to initialize panel: %d\n", ret);
	gpiod_set_value_cansleep(ctx->reset, 1);
err_power_off:
	tianma_power_off(ctx, enabled);
	return ret;
}

static int tianma_unprepare(struct drm_panel *panel)
{
	struct evert_tianma *ctx = container_of(panel, struct evert_tianma, panel);
	int ret;

	ret = tianma_off(ctx->dsi);
	if (ret)
		dev_err(&ctx->dsi->dev, "Failed to put panel to sleep: %d\n", ret);
	gpiod_set_value_cansleep(ctx->reset, 1);
	tianma_power_off(ctx, ARRAY_SIZE(tianma_rails));

	return 0;
}

static const struct drm_display_mode tianma_mode = {
	.clock = 151205,
	.hdisplay = 1080,
	.hsync_start = 1096,
	.hsync_end = 1112,
	.htotal = 1156,
	.vdisplay = 2160,
	.vsync_start = 2168,
	.vsync_end = 2172,
	.vtotal = 2180,
	.width_mm = 68,
	.height_mm = 135,
	.type = DRM_MODE_TYPE_DRIVER,
};

static int tianma_get_modes(struct drm_panel *panel, struct drm_connector *connector)
{
	return drm_connector_helper_get_modes_fixed(connector, &tianma_mode);
}

static const struct drm_panel_funcs tianma_panel_funcs = {
	.prepare = tianma_prepare,
	.unprepare = tianma_unprepare,
	.get_modes = tianma_get_modes,
};

static int tianma_probe(struct mipi_dsi_device *dsi)
{
	struct device *dev = &dsi->dev;
	struct evert_tianma *ctx;
	unsigned int i;
	int ret;

	ctx = devm_drm_panel_alloc(dev, struct evert_tianma, panel,
				   &tianma_panel_funcs, DRM_MODE_CONNECTOR_DSI);
	if (IS_ERR(ctx))
		return PTR_ERR(ctx);

	/*
	 * Require the real regulators. This variant must defer until its
	 * PM660L bias provider is ready.
	 */
	for (i = 0; i < ARRAY_SIZE(tianma_rails); i++) {
		ctx->supplies[i] = devm_regulator_get_optional(dev, tianma_rails[i].name);
		if (IS_ERR(ctx->supplies[i]))
			return dev_err_probe(dev, PTR_ERR(ctx->supplies[i]),
					     "Cannot get %s supply\n", tianma_rails[i].name);
	}

	ctx->reset = devm_gpiod_get(dev, "reset", GPIOD_ASIS);
	if (IS_ERR(ctx->reset))
		return dev_err_probe(dev, PTR_ERR(ctx->reset), "Cannot get reset GPIO\n");
	ctx->dsi = dsi;

	dsi->lanes = 4;
	dsi->format = MIPI_DSI_FMT_RGB888;
	dsi->mode_flags = MIPI_DSI_MODE_VIDEO | MIPI_DSI_MODE_VIDEO_BURST | MIPI_DSI_MODE_LPM;

	/* The host must place the link in LP-11 before the reset sequence. */
	ctx->panel.prepare_prev_first = true;
	ret = drm_panel_of_backlight(&ctx->panel);
	if (ret)
		return dev_err_probe(dev, ret, "Cannot get WLED backlight\n");

	ret = devm_drm_panel_add(dev, &ctx->panel);
	if (ret)
		return ret;

	return devm_mipi_dsi_attach(dev, dsi);
}

static const struct of_device_id tianma_of_match[] = {
	{ .compatible = "motorola,evert-tianma-hx8399" },
	{ }
};
MODULE_DEVICE_TABLE(of, tianma_of_match);

static struct mipi_dsi_driver tianma_driver = {
	.probe = tianma_probe,
	.driver = {
		.name = "panel-motorola-evert-tianma",
		.of_match_table = tianma_of_match,
	},
};
module_mipi_dsi_driver(tianma_driver);

MODULE_DESCRIPTION("Motorola Evert Tianma HX8399 panel");
MODULE_LICENSE("GPL");
