#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Passive snapshot. Do not start services, read samples or print identifiers.
set -eu
export LC_ALL=C
count() {
    label=$1
    shift
    n=0
    for file do
        if [ -e "$file" ]; then n=$((n+1)); fi
    done
    printf '%s=%s\n' "$label" "$n"
}
for service in phosh bluetooth iio-sensor-proxy systemd-timesyncd; do
    state=$(systemctl is-active "$service.service" 2>/dev/null || :)
    case "$state" in
        active|inactive|failed|activating|deactivating) ;;
        *) state=unknown ;;
    esac
    printf '%s=%s\n' "$service" "$state"
done
count sound_cards /sys/class/sound/card[0-9]*
count headset_ucm /usr/share/alsa/ucm2/conf.d/Moto_G6_Plus_He/HiFi.conf
count headset_policy /etc/wireplumber/wireplumber.conf.d/99-evert-headphones-rw-probe.conf
count bt_controllers /sys/class/bluetooth/hci[0-9]*
count media_nodes /dev/media[0-9]*
count video_nodes /dev/video[0-9]*
count subdevices /dev/v4l-subdev[0-9]*
count iio_devices /sys/bus/iio/devices/iio:device*
for channel in accel anglvel magn illuminance proximity; do
    count "${channel}_raw_channels" /sys/bus/iio/devices/iio:device*/in_"$channel"*_raw
    count "${channel}_scan_channels" /sys/bus/iio/devices/iio:device*/scan_elements/in_"$channel"*_en
done
