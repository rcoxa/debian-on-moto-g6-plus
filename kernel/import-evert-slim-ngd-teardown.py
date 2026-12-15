# SPDX-License-Identifier: GPL-2.0-only
"""Trace Evert audio teardown or test the Motorola NGD remove transaction."""

import argparse
from pathlib import Path
import subprocess


BASE = "0118400a8373373d698f86f4a123f190d423a7ca"
AFE = "sound/soc/qcom/qdsp6/q6afe.c"
STREAM = "drivers/slimbus/stream.c"
NGD = "drivers/slimbus/qcom-ngd-ctrl.c"

AFE_MARK = r"""err:
	mutex_unlock(&afe->lock);

	return ret;
}

static int q6afe_set_param("""
AFE_TRACE = r"""err:
	if (port && (port->id == AFE_PORT_ID_SLIMBUS_MULTI_CHAN_5_RX ||
		     port->id == AFE_PORT_ID_SLIMBUS_MULTI_CHAN_0_TX) &&
	    of_machine_is_compatible("motorola,evert"))
		dev_info(afe->dev,
			 "evert-afe: port=%#x op=%#x response=%#x dsp=%#x ret=%d\n",
			 port->id, pkt->hdr.opcode, result->opcode,
			 result->status, ret);
	mutex_unlock(&afe->lock);

	return ret;
}

static int q6afe_set_param("""

STREAM_TRACE = r"""static bool evert_codec_stream(const struct slim_stream_runtime *stream)
{
	const struct slim_eaddr *id = &stream->dev->e_addr;

	return id->manf_id == 0x01fa && id->prod_code == 0x6360 &&
	       id->dev_index == 0 && id->instance == 0 &&
	       of_machine_is_compatible("motorola,evert");
}

static int evert_slim_trace(struct slim_stream_runtime *stream,
			   struct slim_msg_txn *txn, u8 channel, u8 port)
{
	u8 mc = txn->mc;
	int ret = slim_do_transfer(stream->dev->ctrl, txn);

	if (evert_codec_stream(stream))
		dev_info(&stream->dev->dev,
			 "evert-slim: msg=%#x wire=%#x channel=%u port=%u ret=%d\n",
			 mc, txn->mc, channel, port, ret);
	return ret;
}

"""
DISCONNECT = r"""	port->state = SLIM_PORT_DISCONNECTED;

	return slim_do_transfer(sdev->ctrl, &txn);
}

static int slim_deactivate_remove_channel"""
REMOVE = r"""	wbuf[0] = port->ch.id;
	ret = slim_do_transfer(sdev->ctrl, &txn);
	if (ret)
		return ret;

	txn.mc = SLIM_MSG_MC_NEXT_REMOVE_CHANNEL;
	port->ch.state = SLIM_CH_STATE_REMOVED;

	return slim_do_transfer(sdev->ctrl, &txn);"""
ENABLE_TX = r"""	ret = qcom_slim_ngd_xfer_msg_sync(ctrl, &txn);
	if (ret) {
		slim_free_txn_tid(ctrl, &txn);
		dev_err(&sdev->dev, "TX timed out:MC:0x%x,mt:0x%x", txn.mc,"""
NGD_TRACE = r"""	if (qcom_slim_ngd_evert_codec(sdev))
		dev_info(&sdev->dev, "evert-ngd: enable msg=%#x tid=%u ack=%#x ret=%d\n",
			 txn.mc, txn.tid, rbuf[0], ret);
"""
CODEC_CHECK = r"""static bool qcom_slim_ngd_evert_codec(const struct slim_device *sdev)
{
	const struct slim_eaddr *id = &sdev->e_addr;

	return id->manf_id == 0x01fa && id->prod_code == 0x6360 &&
	       id->dev_index == 0 && id->instance == 0 &&
	       of_machine_is_compatible("motorola,evert");
}

"""
NGD_DISABLE = r"""/*
 * The NGD transport consumes core reconfiguration messages locally.
 * Release these channels through the manager as on Motorola SDM630.
 */
static int qcom_slim_ngd_disable_evert_stream(struct slim_stream_runtime *rt)
{
	struct slim_device *sdev = rt->dev;
	struct slim_controller *ctrl = sdev->ctrl;
	u8 wbuf[4];
	u8 rbuf[SLIM_MSGQ_BUF_LEN] = {};
	struct slim_val_inf msg = { .wbuf = wbuf, .rbuf = rbuf };
	struct slim_msg_txn txn = {
		.mt = SLIM_MSG_MT_DEST_REFERRED_USER,
		.dt = SLIM_MSG_DEST_LOGICALADDR,
		.la = SLIM_LA_MGR,
		.mc = SLIM_USR_MC_CHAN_CTRL,
		.msg = &msg,
	};
	int i, ret;

	if (!qcom_slim_ngd_evert_codec(sdev))
		return -EOPNOTSUPP;
	if (!READ_ONCE(sdev->is_laddr_valid))
		return -ENODEV;
	if (rt->num_ports < 1 || rt->num_ports > ARRAY_SIZE(wbuf) - 2)
		return -EINVAL;

	ret = slim_alloc_txn_tid(ctrl, &txn);
	if (ret)
		return ret;
	wbuf[0] = (SLIM_USR_CHAN_REMOVE << 6) | (sdev->laddr & 0x1f);
	wbuf[1] = txn.tid;
	for (i = 0; i < rt->num_ports; i++)
		wbuf[2 + i] = rt->ports[i].ch.id;
	msg.num_bytes = 2 + rt->num_ports;
	txn.rl = msg.num_bytes + 4;
	ret = qcom_slim_ngd_xfer_msg_sync(ctrl, &txn);
	if (ret)
		slim_free_txn_tid(ctrl, &txn);
	else if (!(rbuf[0] & SLIM_USR_ACK_SUCCESS))
		ret = -EIO;
	dev_info(&sdev->dev, "evert-ngd: remove msg=%#x tid=%u ack=%#x ret=%d\n",
		 txn.mc, txn.tid, rbuf[0], ret);
	if (ret)
		return ret;

	ret = slim_alloc_txn_tid(ctrl, &txn);
	if (ret)
		return ret;
	txn.mc = SLIM_USR_MC_RECONFIG_NOW;
	wbuf[0] = txn.tid;
	wbuf[1] = sdev->laddr;
	msg.num_bytes = 2;
	txn.rl = msg.num_bytes + 4;
	rbuf[0] = 0;
	ret = qcom_slim_ngd_xfer_msg_sync(ctrl, &txn);
	if (ret)
		slim_free_txn_tid(ctrl, &txn);
	else if (!(rbuf[0] & SLIM_USR_ACK_SUCCESS))
		ret = -EIO;
	dev_info(&sdev->dev, "evert-ngd: remove commit msg=%#x tid=%u ack=%#x ret=%d\n",
		 txn.mc, txn.tid, rbuf[0], ret);

	return ret;
}

"""
DISABLE = r"""	if (ctrl->disable_stream)
		ctrl->disable_stream(stream);"""
DISABLE_WITH_REMOVE = r"""	if (ctrl->disable_stream) {
		ret = ctrl->disable_stream(stream);
		if (ret != -EOPNOTSUPP) {
			if (!ret)
				for (i = 0; i < stream->num_ports; i++)
					stream->ports[i].ch.state = SLIM_CH_STATE_REMOVED;
			return ret;
		}
	}"""
GET_LADDR = "static int qcom_slim_ngd_get_laddr("


def substitute(text, old, new, expected=1):
    if text.count(old) != expected:
        raise ValueError(f"unexpected count for anchor {old[:80]!r}")
    return text.replace(old, new)


def add_afe_trace(text):
    return substitute(text, AFE_MARK, AFE_TRACE)


def add_stream_trace(text, manager_remove):
    text = substitute(text, "#include <linux/list.h>\n",
                      "#include <linux/list.h>\n#include <linux/of.h>\n")
    disconnect = "static int slim_disconnect_port("
    text = substitute(text, disconnect, STREAM_TRACE + disconnect)
    keep = DISCONNECT.replace("return slim_do_transfer(sdev->ctrl, &txn);",
                              "return evert_slim_trace(stream, &txn, port->ch.id, port->id);")
    text = substitute(text, DISCONNECT, keep)
    text = substitute(text, REMOVE, REMOVE.replace("slim_do_transfer(sdev->ctrl, &txn)",
                                                   "evert_slim_trace(stream, &txn, port->ch.id, port->id)"))
    for name in ("slim_disconnect_port", "slim_deactivate_remove_channel"):
        start = text.index(f"static int {name}(")
        end = text.index("\n}", start)
        section = text[start:end]
        text = text[:start] + substitute(section, "\tstruct slim_device *sdev = stream->dev;\n", "") + text[end:]
    if manager_remove:
        text = substitute(text, DISABLE, DISABLE_WITH_REMOVE)
    return text


def add_ngd_trace(text, manager_remove):
    marker = "static int qcom_slim_ngd_enable_stream("
    text = substitute(text, marker, CODEC_CHECK + marker)
    start = text.index(marker)
    end = text.index(GET_LADDR, start)
    enable = text[start:end]
    enable = substitute(enable, "u8 rbuf[SLIM_MSGQ_BUF_LEN];", "u8 rbuf[SLIM_MSGQ_BUF_LEN] = {};")
    enable = substitute(enable, "\twbuf[0] = txn.tid;\n", "\twbuf[0] = txn.tid;\n\trbuf[0] = 0;\n")
    enable = substitute(enable, ENABLE_TX, ENABLE_TX.replace("\tif (ret) {", NGD_TRACE + "\tif (ret) {"), 2)
    text = text[:start] + enable + text[end:]
    if manager_remove:
        macro = "#define SLIM_USR_MC_RECONFIG_NOW\t0x24\n"
        text = substitute(text, macro, macro + "#define SLIM_USR_CHAN_REMOVE\t\t2\n"
                          "#define SLIM_USR_ACK_SUCCESS\t\tBIT(5)\n")
        text = substitute(text, GET_LADDR, NGD_DISABLE + GET_LADDR)
        enable_callback = "\tctrl->ctrl.enable_stream = qcom_slim_ngd_enable_stream;\n"
        text = substitute(text, enable_callback, enable_callback +
                          "\tctrl->ctrl.disable_stream = qcom_slim_ngd_disable_evert_stream;\n")
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path, help="private copy or writable overlay of the kernel")
    parser.add_argument("--manager-remove", action="store_true",
                        help="also send Motorola NGD remove and reconfigure messages")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="validate all anchors without writing")
    group.add_argument("--diff", action="store_true", help="print the proposed changes without writing")
    args = parser.parse_args()
    tree = args.tree.resolve()
    try:
        if (tree / ".git").exists():
            commit = subprocess.check_output(["git", "-C", str(tree), "rev-parse", "HEAD"], text=True).strip()
        else:
            commit = (tree / ".evert-commit").read_text().strip()
        if commit != BASE:
            raise ValueError(f"expected {BASE}, got {commit}")
        results = {}
        for name, transform in (
            (AFE, add_afe_trace),
            (STREAM, lambda text: add_stream_trace(text, args.manager_remove)),
            (NGD, lambda text: add_ngd_trace(text, args.manager_remove)),
        ):
            before = (tree / name).read_text(encoding="utf-8")
            try:
                results[name] = before, transform(before)
            except ValueError as exc:
                raise ValueError(f"{name}: {exc} (use a clean isolated baseline)") from exc
        if args.diff:
            from difflib import unified_diff

            for name, (before, after) in results.items():
                print("".join(unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
                                           fromfile=f"a/{name}", tofile=f"b/{name}")), end="")
        elif not args.check:
            for name, (_, after) in results.items():
                (tree / name).write_text(after, encoding="utf-8", newline="\n")
        if not args.diff:
            mode = "Motorola manager remove" if args.manager_remove else "trace only"
            print(f"Evert SLIMbus teardown: {mode}")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
